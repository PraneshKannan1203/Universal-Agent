from types import SimpleNamespace

import httpx

from app.config import settings
from app.services import company_profile


def test_normalize_domain():
    assert company_profile.normalize_domain("https://www.Stripe.com/payments") == "stripe.com"
    assert company_profile.normalize_domain("alice@openai.com") == "openai.com"
    assert company_profile.normalize_domain("not a domain") is None
    assert company_profile.normalize_domain("") is None


def test_count_supabase_contacts_not_configured(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "")
    monkeypatch.setattr(settings, "supabase_key", "")
    result = company_profile.count_supabase_contacts("stripe.com", "Stripe")
    assert result["status"] == "not_configured"
    assert result["contact_count"] is None


def test_count_supabase_contacts_connected(monkeypatch):
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_key", "test-key")
    monkeypatch.setattr(settings, "supabase_contacts_table", "contacts")

    def fake_get(url, headers=None, params=None, timeout=15):
        if params and params.get("limit") == "1":
            return httpx.Response(200, json=[{"id": 1, "domain": "stripe.com"}])
        return httpx.Response(
            200,
            json=[{"domain": "stripe.com"}],
            headers={"Content-Range": "0-0/42"},
        )

    monkeypatch.setattr(company_profile.httpx, "get", fake_get)
    result = company_profile.count_supabase_contacts("https://www.stripe.com", "Stripe")
    assert result["status"] == "connected"
    assert result["contact_count"] == 42
    assert result["domain"] == "stripe.com"
    assert result["matched_column"] == "domain"


def test_build_company_intelligence_connected(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    monkeypatch.setattr(settings, "supabase_url", "https://example.supabase.co")
    monkeypatch.setattr(settings, "supabase_key", "test-key")

    content = (
        '{"is_company_or_brand": true, "company_name": "Stripe", '
        '"domain": "stripe.com", "website": "https://stripe.com", '
        '"overview": "Stripe builds financial infrastructure for the internet.", '
        '"products_services": ["Payments", "Billing", "Connect"], '
        '"business_model": "B2B", '
        '"headquarters": "South San Francisco, California, United States"}'
    )
    monkeypatch.setattr(
        company_profile.httpx,
        "post",
        lambda url, headers=None, json=None, timeout=30.0: httpx.Response(
            200,
            json={"choices": [{"message": {"content": content}}]},
            request=httpx.Request("POST", url),
        ),
    )
    monkeypatch.setattr(
        company_profile,
        "count_supabase_contacts",
        lambda domain, company_name=None: {
            "status": "connected",
            "contact_count": 15,
            "domain": domain,
            "table": "contacts",
            "matched_column": "domain",
            "reason": None,
        },
    )

    result = company_profile.build_company_intelligence("Stripe")
    assert result["status"] == "connected"
    assert result["is_company_or_brand"] is True
    assert result["business_model"] == "B2B"
    assert result["headquarters"] == "South San Francisco, California, United States"
    assert result["products_services"] == ["Payments", "Billing", "Connect"]
    assert result["supabase_contacts"]["contact_count"] == 15
