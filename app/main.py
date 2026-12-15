import csv
import io
import json
import logging
from datetime import datetime, timezone

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.models import (
    CollectedContent,
    HistoricalSnapshot,
    PlatformMetadata,
    Report,
    SearchQuery,
    SearchSession,
)
from app.schemas import ChatRequest, ChatResponse, SearchAccepted, SearchRequest
from app.security import (
    check_rate_limit,
    rate_limit_identity,
)
from app.services.chat import generate_reply
from app.services.intelligence import aggregate, verify_and_enrich
from app.services.query import parse_query
from app.connectors import CONNECTORS

logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Universal Social Intelligence Agent",
    version="1.0.0",
    description="Authorized public social and web intelligence collection platform.",
)
cors_origins = [
    origin.strip()
    for origin in settings.cors_origins.split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)

@app.middleware("http")
async def protect_api_and_limit_requests(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and request.method != "OPTIONS":
        limit_rule = None
        if request.method == "POST" and path == "/api/search":
            limit_rule = ("search", settings.search_requests_per_minute, 60)
        elif request.method == "POST" and path == "/api/chat":
            limit_rule = ("chat", settings.chat_requests_per_minute, 60)

        if limit_rule:
            route, limit, window_seconds = limit_rule
            retry_after = check_rate_limit(
                rate_limit_identity(request),
                route,
                limit=max(1, limit),
                window_seconds=window_seconds,
            )
            if retry_after is not None:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Request limit reached. Try again shortly."},
                    headers={"Retry-After": str(retry_after)},
                )

    return await call_next(request)


app.mount("/static", StaticFiles(directory="app/public"), name="static")
app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")


@app.get("/")
def dashboard():
    return FileResponse("app/public/index.html")

CONNECTOR_MAP = {connector.name: connector for connector in (cls() for cls in CONNECTORS)}


def run_search(search_id: str):
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        session = db.get(SearchSession, search_id)
        if not session:
            return
        session.status = "running"
        session.started_at = datetime.now(timezone.utc)
        db.commit()

        query = db.get(SearchQuery, session.query_id)
        interpretation = json.loads(query.interpretation_json)
        requested = interpretation["platforms"]

        all_items = []
        platform_status = {}
        for index, platform in enumerate(requested, start=1):
            connector = CONNECTOR_MAP.get(platform)
            if not connector:
                result = {
                    "items": [],
                    "status": "unavailable",
                    "reason": "No connector is registered for this platform.",
                }
            else:
                try:
                    result = connector.search(interpretation["entity"], interpretation)
                    if not isinstance(result, dict) or not isinstance(result.get("items"), list):
                        raise TypeError("Connector returned an invalid result")
                except Exception as exc:
                    logger.error(
                        "Connector %s failed for search %s (%s)",
                        platform,
                        search_id,
                        type(exc).__name__,
                    )
                    result = {
                        "items": [],
                        "status": "error",
                        "reason": f"Connector failed ({type(exc).__name__}).",
                    }
            platform_status[platform] = {
                "status": result.get("status", "error"),
                "reason": result.get("reason"),
            }
            all_items.extend(result["items"])

            db.add(PlatformMetadata(
                search_id=search_id,
                platform=platform,
                status=platform_status[platform]["status"],
                reason=platform_status[platform]["reason"],
            ))
            session.progress = min(90, int(index / max(len(requested), 1) * 90))
            db.commit()

        items = verify_and_enrich(all_items, interpretation["entity"], interpretation["sentiment_filter"])
        for item in items:
            db.add(CollectedContent(
                search_id=search_id,
                platform=item["platform"],
                entity=item["entity"],
                author=item["author"],
                content=item["content"],
                url=item["url"],
                published_at=item["published_at"],
                collected_at=item["collected_at"],
                likes=item["likes"],
                comments=item["comments"],
                shares=item["shares"],
                sentiment=item["sentiment"],
                sentiment_confidence=item["sentiment_confidence"],
                topics_json=json.dumps(item["topics"]),
                relevance_score=item["relevance_score"],
                source_type=item["source_type"],
                verification_status=item["verification_status"],
                platform_metadata_json=json.dumps(item["platform_metadata"]),
            ))

        report = aggregate(items)
        db.add(Report(
            search_id=search_id,
            report_json=json.dumps(report),
            platform_status_json=json.dumps(platform_status),
        ))
        db.add(HistoricalSnapshot(
            search_id=search_id,
            snapshot_json=json.dumps({
                "entity": interpretation["entity"],
                "total_mentions": report["total_mentions"],
                "sentiment_breakdown": report["sentiment_breakdown"],
                "trending_topics": report["trending_topics"],
                "captured_at": datetime.now(timezone.utc).isoformat(),
            }),
        ))
        session.status = "completed"
        session.progress = 100
        session.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        logger.error("Search %s failed (%s)", search_id, type(exc).__name__)
        db.rollback()
        failed_session = db.get(SearchSession, search_id)
        if failed_session:
            failed_session.status = "failed"
            failed_session.error = "Search failed due to an internal error. Check server logs for details."
            db.commit()
    finally:
        db.close()


@app.post("/api/search", response_model=SearchAccepted)
def create_search(
    request: SearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    overrides = {
        "platforms": request.platforms,
        "date_range": request.date_range,
        "language": request.language,
        "sentiment_filter": request.sentiment,
    }
    interpretation = parse_query(request.query, overrides)
    query = SearchQuery(query=request.query, interpretation_json=json.dumps(interpretation))
    db.add(query)
    db.commit()
    db.refresh(query)

    session = SearchSession(query_id=query.id)
    db.add(session)
    db.commit()
    db.refresh(session)
    background_tasks.add_task(run_search, session.id)
    return SearchAccepted(search_id=session.id, status=session.status, interpretation=interpretation)


@app.get("/api/search/{search_id}")
def get_search(search_id: str, db: Session = Depends(get_db)):
    session = db.get(SearchSession, search_id)
    if not session:
        raise HTTPException(status_code=404, detail="Search session not found")
    query = db.get(SearchQuery, session.query_id)
    return {
        "search_id": session.id,
        "query": query.query if query else None,
        "interpretation": json.loads(query.interpretation_json) if query else {},
        "status": session.status,
        "progress": session.progress,
        "error": session.error,
        "started_at": session.started_at,
        "completed_at": session.completed_at,
    }


@app.get("/api/results/{search_id}")
def get_results(search_id: str, db: Session = Depends(get_db)):
    if not db.get(SearchSession, search_id):
        raise HTTPException(status_code=404, detail="Search session not found")
    items = db.query(CollectedContent).filter_by(search_id=search_id).all()
    platform_rows = db.query(PlatformMetadata).filter_by(search_id=search_id).all()
    report = db.query(Report).filter_by(search_id=search_id).first()
    return {
        "search_id": search_id,
        "items": [item.to_dict() for item in items],
        "report": json.loads(report.report_json) if report else aggregate([]),
        "platform_status": json.loads(report.platform_status_json) if report else {
            row.platform: {"status": row.status, "reason": row.reason} for row in platform_rows
        },
    }


@app.get("/api/reports/{search_id}")
def get_report(search_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter_by(search_id=search_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not ready")
    return {
        "search_id": search_id,
        "report": json.loads(report.report_json),
        "platform_status": json.loads(report.platform_status_json),
        "created_at": report.created_at,
    }


@app.get("/api/reports/{search_id}/json")
def export_report_json(search_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter_by(search_id=search_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not ready")
    payload = {"search_id": search_id, "report": json.loads(report.report_json)}
    return payload


@app.get("/api/reports/{search_id}/csv")
def export_report_csv(search_id: str, db: Session = Depends(get_db)):
    items = db.query(CollectedContent).filter_by(search_id=search_id).all()
    output = io.StringIO()
    fieldnames = [
        "platform", "entity", "author", "content", "url", "published_at", "collected_at",
        "likes", "comments", "shares", "sentiment", "sentiment_confidence",
        "relevance_score", "source_type", "verification_status",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for item in items:
        writer.writerow({key: safe_csv_cell(getattr(item, key)) for key in fieldnames})
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="search-{search_id}.csv"'},
    )


def safe_csv_cell(value):
    if value is None:
        return ""
    text_value = str(value)
    if text_value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + text_value
    return text_value


@app.get("/api/reports/{search_id}/pdf")
def export_report_pdf(search_id: str, db: Session = Depends(get_db)):
    report = db.query(Report).filter_by(search_id=search_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not ready")
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas
    except ImportError:
        raise HTTPException(status_code=503, detail="PDF support is not installed")

    payload = json.loads(report.report_json)
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=letter)
    width, height = letter
    pdf.setTitle(f"Social Intelligence Report {search_id}")
    pdf.drawString(50, height - 50, "Universal Social Intelligence Report")
    y = height - 90
    pdf.drawString(50, y, f"Search ID: {search_id}")
    y -= 30
    pdf.drawString(50, y, f"Total mentions: {payload['total_mentions']}")
    y -= 20
    pdf.drawString(50, y, f"Summary: {payload['summary'][:110]}")
    y -= 30
    for item in payload["most_relevant"][:12]:
        text = f"- [{item['platform']}] {item['content'][:130]}"
        pdf.drawString(50, y, text)
        y -= 18
        if y < 50:
            pdf.showPage()
            y = height - 50
    pdf.save()
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="search-{search_id}.pdf"'},
    )


@app.get("/api/platforms")
def platform_status():
    configured = {
        "reddit": bool(settings.reddit_client_id and settings.reddit_client_secret),
        "x": bool(settings.x_bearer_token),
        "instagram": bool(settings.instagram_access_token and settings.instagram_user_id),
        "linkedin": bool(settings.linkedin_access_token),
        "youtube": bool(settings.youtube_api_key),
        "google": True,
        "web": bool(
            (settings.google_api_key and settings.google_cse_id) or settings.newsapi_key
        ),
    }
    coverage = {"google": "public_rss"}
    return {
        "platforms": [
            {
                "name": name,
                "configured": configured[name],
                "coverage": coverage.get(
                    name, "authorized" if configured[name] else "not_configured"
                ),
            }
            for name in configured
        ]
    }


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Health check could not connect to the database (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {
        "status": "ok",
        "database": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/chat/status")
def chat_status():
    return {
        "configured": bool(settings.openai_api_key),
        "model": settings.openai_model,
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    reply = await generate_reply(request.messages)
    return ChatResponse(reply=reply, model=settings.openai_model)
