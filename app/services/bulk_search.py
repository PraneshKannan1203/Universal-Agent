import csv
import io
from itertools import chain
import zipfile

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException


MAX_BULK_FILE_BYTES = 2 * 1024 * 1024
MAX_BULK_SEARCHES = 25
QUERY_HEADERS = {"query", "search", "entity", "topic"}


def _queries_from_rows(rows) -> list[str]:
    rows = iter(rows)
    first_row = next(rows, None)
    if first_row is None:
        return []

    first_row = list(first_row)
    column_index = 0
    header_values = [
        str(value).strip().casefold() if value is not None else ""
        for value in first_row
    ]
    if "query" in header_values:
        column_index = header_values.index("query")
        data_rows = rows
    elif header_values and header_values[0] in QUERY_HEADERS:
        column_index = next(
            (index for index, value in enumerate(header_values) if value in QUERY_HEADERS),
            0,
        )
        data_rows = rows
    else:
        data_rows = chain([first_row], rows)

    queries = []
    seen = set()
    for row in data_rows:
        if row is None or column_index >= len(row) or row[column_index] is None:
            continue
        query = str(row[column_index]).strip()
        if len(query) < 2:
            continue
        if len(query) > 2000:
            raise ValueError("Each query must be 2,000 characters or fewer.")
        key = query.casefold()
        if key not in seen:
            queries.append(query)
            seen.add(key)
    return queries


def parse_bulk_queries(filename: str, content: bytes) -> list[str]:
    if len(content) > MAX_BULK_FILE_BYTES:
        raise ValueError("Upload must be 2 MB or smaller.")

    extension = filename.rsplit(".", 1)[-1].casefold() if "." in filename else ""
    try:
        if extension == "txt":
            rows = ([line] for line in content.decode("utf-8-sig").splitlines())
        elif extension == "csv":
            text = content.decode("utf-8-sig")
            rows = csv.reader(io.StringIO(text))
        elif extension == "xlsx":
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if len(archive.infolist()) > 1000 or sum(
                    entry.file_size for entry in archive.infolist()
                ) > 10 * 1024 * 1024:
                    raise ValueError("Excel workbook expands beyond the 10 MB safety limit.")
            workbook = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
            try:
                rows = workbook.active.iter_rows(values_only=True)
                queries = _queries_from_rows(rows)
            finally:
                workbook.close()
        else:
            raise ValueError("Upload a .csv, .txt, or .xlsx file.")
    except (UnicodeDecodeError, csv.Error, zipfile.BadZipFile, InvalidFileException, OSError) as exc:
        raise ValueError("The uploaded file could not be read. Check its format and encoding.") from exc

    if extension != "xlsx":
        queries = _queries_from_rows(rows)
    if not queries:
        raise ValueError("The upload contains no valid queries.")
    if len(queries) > MAX_BULK_SEARCHES:
        raise ValueError(f"Upload at most {MAX_BULK_SEARCHES} unique queries at a time.")
    return queries
