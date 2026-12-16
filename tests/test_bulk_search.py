import io

from fastapi.testclient import TestClient
from openpyxl import Workbook
import pytest

from app.main import app
from app.services.bulk_search import parse_bulk_queries


client = TestClient(app)


def test_parse_bulk_queries_csv_with_named_column_and_deduplication():
    queries = parse_bulk_queries(
        "queries.csv",
        b"query,notes\nOpenAI,first\nTCS,second\nopenai,duplicate\n",
    )

    assert queries == ["OpenAI", "TCS"]


def test_parse_bulk_queries_prefers_query_column_when_not_first():
    queries = parse_bulk_queries(
        "queries.csv",
        b"label,query\nCompany A,OpenAI\nCompany B,TCS\n",
    )

    assert queries == ["OpenAI", "TCS"]


def test_parse_bulk_queries_txt_one_query_per_line():
    assert parse_bulk_queries("queries.txt", b"OpenAI\n\nTCS\n") == ["OpenAI", "TCS"]


def test_parse_bulk_queries_enforces_batch_limit():
    content = "\n".join(f"Query {index}" for index in range(26)).encode()

    with pytest.raises(ValueError, match="at most 25"):
        parse_bulk_queries("queries.txt", content)


def test_parse_bulk_queries_xlsx_first_column():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["Query", "Notes"])
    sheet.append(["OpenAI", "first"])
    sheet.append(["TCS", "second"])
    output = io.BytesIO()
    workbook.save(output)

    assert parse_bulk_queries("queries.xlsx", output.getvalue()) == ["OpenAI", "TCS"]


def test_bulk_upload_creates_per_query_searches(monkeypatch):
    monkeypatch.setattr("app.main.run_bulk_search", lambda batch_id: None)
    response = client.post(
        "/api/bulk-search",
        files={"upload": ("queries.csv", b"query\nOpenAI\nTCS\n", "text/csv")},
        data={"platforms": '["google"]'},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total_queries"] == 2
    batch = client.get(f"/api/bulk-search/{payload['batch_id']}")
    assert batch.status_code == 200
    assert [item["query"] for item in batch.json()["items"]] == ["OpenAI", "TCS"]
    assert [item["status"] for item in batch.json()["items"]] == ["queued", "queued"]


def test_bulk_upload_rejects_unsupported_file():
    response = client.post(
        "/api/bulk-search",
        files={"upload": ("queries.pdf", b"not supported", "application/pdf")},
    )

    assert response.status_code == 422
