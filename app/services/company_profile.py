import json
import logging
import re
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

DOMAIN_COLUMNS = (
    "domain",
    "company_domain",
    "website",
    "company_website",
    "url",
    "email",
)
COMPANY_COLUMNS = (
    "company",
    "company_name",
    "organization",
    "org_name",
    "brand",
)


def normalize_domain(value: str | None) -> str | None:
    if not value or not isinstance(value, str):
        return None
    raw = value.strip().lower()
    if not raw:
        return None
    if "@" in raw and "://" not in raw:
        raw = raw.split("@", 1)[1]
    if "://" not in raw:
        raw = f"https://{raw}"
    parsed = urlparse(raw)
    host = (parsed.netloc or parsed.path.split("/")[0]).strip().lower()
    if host.startswith("www."):
        host = host[4:]
    if "." not in host or " " in host:
        return None
    return host


def _parse_content_range_total(header_value: str | None) -> int | None:
    if not header_value or "/" not in header_value:
        return None
    total_part = header_value.rsplit("/", 1)[-1].strip()
    if total_part == "*" or not total_part.isdigit():
        return None
    return int(total_part)


def _detect_supabase_columns(base_url: str, table: str, headers: dict[str, str]) -> set[str]:
    """Inspect table columns via a 1-row PostgREST select or OpenAPI schema."""
    try:
        sample = httpx.get(
            f"{base_url}/rest/v1/{table}",
            headers=headers,
            params={"select": "*", "limit": "1"},
            timeout=10,
        )
        if sample.status_code == 200:
            rows = sample.json()
            if isinstance(rows, list) and rows and isinstance(rows[0], dict):
                return set(rows[0].keys())
    except Exception:
        pass

    try:
        spec = httpx.get(f"{base_url}/rest/v1/", headers=headers, timeout=10)
        if spec.status_code == 200:
            definitions = spec.json().get("definitions", {})
            props = (definitions.get(table) or {}).get("properties", {})
            if isinstance(props, dict):
                return set(props.keys())
    except Exception:
        pass

    return set()


def count_supabase_contacts(
    domain: str | None,
    company_name: str | None = None,
) -> dict[str, Any]:
    """Return the number of contacts in Supabase matching the company domain or name."""
    clean_domain = normalize_domain(domain)
    if not (settings.supabase_url and settings.supabase_key):
        return {
            "status": "not_configured",
            "contact_count": None,
            "domain": clean_domain,
            "table": settings.supabase_contacts_table,
            "matched_column": None,
            "reason": "Set SUPABASE_URL and SUPABASE_KEY to check contacts.",
        }

    if not clean_domain and not company_name:
        return {
            "status": "skipped",
            "contact_count": None,
            "domain": None,
            "table": settings.supabase_contacts_table,
            "matched_column": None,
            "reason": "No company domain was identified.",
        }

    base_url = settings.supabase_url.rstrip("/")
    table = settings.supabase_contacts_table.strip() or "contacts"
    headers = {
        "apikey": settings.supabase_key,
        "Authorization": f"Bearer {settings.supabase_key}",
    }

    columns = _detect_supabase_columns(base_url, table, headers)
    filter_column = None
    filter_value = None

    if clean_domain:
        for col in DOMAIN_COLUMNS:
            if not columns or col in columns:
                filter_column = col
                filter_value = clean_domain
                break
    if not filter_column and company_name:
        for col in COMPANY_COLUMNS:
            if not columns or col in columns:
                filter_column = col
                filter_value = company_name.strip()
                break

    if not filter_column or not filter_value:
        return {
            "status": "error",
            "contact_count": None,
            "domain": clean_domain,
            "table": table,
            "matched_column": None,
            "reason": f"No matching domain or company column found in Supabase table '{table}'.",
        }

    try:
        operator = "eq" if filter_column in {"domain", "match_domain", "company_domain"} else "ilike"
        query_val = f"{operator}.{filter_value}" if operator == "eq" else f"ilike.*{filter_value}*"
        response = httpx.get(
            f"{base_url}/rest/v1/{table}",
            headers={**headers, "Prefer": "count=exact", "Range": "0-0"},
            params={"select": filter_column, filter_column: query_val},
            timeout=25,
        )
        if response.status_code not in {200, 206}:
            return {
                "status": "error",
                "contact_count": None,
                "domain": clean_domain,
                "table": table,
                "matched_column": filter_column,
                "reason": f"Supabase returned HTTP {response.status_code}.",
            }
        total = _parse_content_range_total(response.headers.get("Content-Range"))
        if total is None:
            rows = response.json()
            total = len(rows) if isinstance(rows, list) else 0
        if total == 0 and filter_column == "domain" and "match_domain" in columns:
            alt = httpx.get(
                f"{base_url}/rest/v1/{table}",
                headers={**headers, "Prefer": "count=exact", "Range": "0-0"},
                params={"select": "match_domain", "match_domain": f"eq.{filter_value}"},
                timeout=25,
            )
            if alt.status_code in {200, 206}:
                alt_total = _parse_content_range_total(alt.headers.get("Content-Range"))
                if alt_total:
                    total = alt_total
                    filter_column = "match_domain"
        return {
            "status": "connected",
            "contact_count": total,
            "domain": clean_domain,
            "table": table,
            "matched_column": filter_column,
            "reason": None,
        }
    except httpx.HTTPError as exc:
        return {
            "status": "error",
            "contact_count": None,
            "domain": clean_domain,
            "table": table,
            "matched_column": filter_column,
            "reason": f"Supabase request failed ({type(exc).__name__}).",
        }


def _fallback_company_intelligence(entity: str, reason: str | None = None) -> dict[str, Any]:
    """Best-effort free fallback using Clearbit autocomplete + Wikipedia summary when OpenAI is unavailable."""
    company_name = entity.strip()
    domain = normalize_domain(entity)
    overview = ""

    if not domain:
        try:
            cb = httpx.get(
                "https://autocomplete.clearbit.com/v1/companies/suggest",
                params={"query": company_name},
                timeout=8.0,
            )
            if cb.status_code == 200:
                matches = cb.json()
                if isinstance(matches, list) and matches:
                    first = matches[0]
                    domain = normalize_domain(first.get("domain"))
                    company_name = (first.get("name") or company_name).strip()
        except Exception:
            pass

    try:
        wiki = httpx.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{company_name.replace(' ', '_')}",
            headers={"User-Agent": "UniversalSocialIntelligenceAgent/1.0"},
            timeout=8.0,
        )
        if wiki.status_code == 200:
            data = wiki.json()
            extract = (data.get("extract") or "").strip()
            if extract:
                overview = extract
    except Exception:
        pass

    lower_ov = overview.lower()
    if any(k in lower_ov for k in ("b2b", "enterprise", "businesses", "merchants", "developers")) and any(
        k in lower_ov for k in ("b2c", "consumers", "individuals", "retail")
    ):
        business_model = "Both"
    elif any(k in lower_ov for k in ("b2b", "enterprise", "businesses", "merchants", "saas", "software company")):
        business_model = "B2B"
    elif any(k in lower_ov for k in ("b2c", "consumers", "retail", "ecommerce")):
        business_model = "B2C"
    else:
        business_model = "Unknown"

    hq_match = re.search(r"headquartered in ([^.,;]+(?:,\s*[^.,;]+)?)", overview, re.I)
    headquarters = hq_match.group(1).strip() if hq_match else ""

    is_company = bool(domain or overview)
    website = f"https://{domain}" if domain else None
    supabase_contacts = count_supabase_contacts(domain, company_name)

    return {
        "status": "fallback" if is_company else "error",
        "is_company_or_brand": is_company,
        "company_name": company_name,
        "domain": domain,
        "website": website,
        "overview": overview,
        "products_services": [],
        "business_model": business_model,
        "headquarters": headquarters,
        "supabase_contacts": supabase_contacts,
        "reason": reason,
    }


def build_company_intelligence(
    entity: str,
    collected_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Generate structured company intelligence and look up Supabase contact count."""
    if not settings.openai_api_key:
        return _fallback_company_intelligence(
            entity,
            reason="Set OPENAI_API_KEY for full AI company intelligence.",
        )

    snippets = []
    for item in (collected_items or [])[:8]:
        text = (item.get("content") or "").strip()
        url = (item.get("url") or "").strip()
        if text:
            snippets.append(f"- {text[:220]}" + (f" ({url})" if url else ""))
    context_block = "\n".join(snippets) if snippets else "No external snippets collected."

    prompt = (
        "Analyze the user's search entity and determine if it refers to a company or brand.\n"
        "Return a valid JSON object with these exact keys:\n"
        '- "is_company_or_brand": boolean\n'
        '- "company_name": string (official company/brand name, or the entity itself)\n'
        '- "domain": string or null (primary corporate domain like "stripe.com", no protocol/www)\n'
        '- "website": string or null (official website URL like "https://stripe.com")\n'
        '- "overview": string (2-3 sentence overview of the company and what it does)\n'
        '- "products_services": array of strings (key products or services offered)\n'
        '- "business_model": one of "B2B", "B2C", "Both", or "Unknown"\n'
        '- "headquarters": string (exact city, state/region, country headquarters location; empty string if unknown)\n\n'
        f"Entity: {entity}\n"
        f"Context snippets:\n{context_block}"
    )

    try:
        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.openai_model,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a precise corporate intelligence analyst. Always respond with valid JSON only.",
                    },
                    {"role": "user", "content": prompt},
                ],
                "response_format": {"type": "json_object"},
                "max_tokens": 500,
                "temperature": 0.1,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        raw_content = response.json()["choices"][0]["message"]["content"] or "{}"
        parsed = json.loads(raw_content)
    except Exception as exc:
        logger.warning("Company intelligence generation failed (%s)", type(exc).__name__)
        return _fallback_company_intelligence(
            entity,
            reason=f"OpenAI unavailable ({type(exc).__name__}); used public fallback.",
        )

    domain = normalize_domain(parsed.get("domain") or parsed.get("website"))
    website = parsed.get("website")
    if not website and domain:
        website = f"https://{domain}"

    products = parsed.get("products_services") or []
    if not isinstance(products, list):
        products = [str(products)]
    products = [str(item).strip() for item in products if str(item).strip()][:10]

    business_model = str(parsed.get("business_model") or "Unknown").strip()
    if business_model not in {"B2B", "B2C", "Both", "Unknown"}:
        business_model = "Unknown"

    company_name = str(parsed.get("company_name") or entity).strip()
    is_company = bool(parsed.get("is_company_or_brand"))

    supabase_contacts = (
        count_supabase_contacts(domain, company_name)
        if is_company or domain
        else {
            "status": "skipped",
            "contact_count": None,
            "domain": None,
            "table": settings.supabase_contacts_table,
            "matched_column": None,
            "reason": "Query was not identified as a company or brand.",
        }
    )

    return {
        "status": "connected",
        "is_company_or_brand": is_company,
        "company_name": company_name,
        "domain": domain,
        "website": website,
        "overview": str(parsed.get("overview") or "").strip(),
        "products_services": products,
        "business_model": business_model,
        "headquarters": str(parsed.get("headquarters") or "").strip(),
        "supabase_contacts": supabase_contacts,
        "reason": None,
    }
