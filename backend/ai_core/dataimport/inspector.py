"""
Builds an entity definition from a client's existing data.

Most systems are not replacing nothing. A clinic keeps patients in a
spreadsheet, a school keeps enrolments in one, and the system they want
has to match what they already hold - the same columns, the same codes,
the same spelling of "Dept". Describing that in a sentence and hoping
the planner guesses it is slower and less accurate than reading the file.

Types are inferred from the values rather than the headers, because a
column called "id" can hold anything and a column called "notes" can
hold dates. The inference is deliberately conservative: when a column is
mixed, it falls back to text, since a wrong narrow type breaks on import
while text always loads.

Nothing here calls a model. Parsing a CSV is not a language problem, and
a deterministic reading is one the user can check against their own file.
"""

from __future__ import annotations

import csv
import io
import re
from datetime import datetime

# How many rows to look at. Enough to see the shape of a column without
# holding a large upload in memory.
SAMPLE_ROWS = 200

MAX_COLUMNS = 40

# Below these, a sample cannot support the claim. Both guard against
# reading an accident of a short file as a property of the column.
MIN_ROWS_FOR_UNIQUE = 10
MIN_ROWS_FOR_CATEGORY = 6

_DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%d-%m-%Y",
    "%Y/%m/%d",
    "%d.%m.%Y",
)

_TRUE_WORDS = {"true", "yes", "y", "1", "نعم"}
_FALSE_WORDS = {"false", "no", "n", "0", "لا"}

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_URL = re.compile(r"^https?://\S+$")


def _slug(header: str) -> str:
    """A column heading turned into a usable field name."""
    cleaned = re.sub(r"[^\w\s]", " ", str(header or "")).strip().lower()
    cleaned = re.sub(r"\s+", "_", cleaned)
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    if not cleaned or cleaned[0].isdigit():
        cleaned = f"field_{cleaned}" if cleaned else "field"
    return cleaned[:50]


def _looks_like_date(value: str) -> bool:
    for fmt in _DATE_FORMATS:
        try:
            datetime.strptime(value, fmt)
            return True
        except ValueError:
            continue
    return False


def _infer_type(values: list[str]) -> tuple[str, dict]:
    """
    Returns (type, extras) for one column.

    Order matters: the narrowest type that every value satisfies wins,
    and anything mixed falls back to text.
    """

    present = [v.strip() for v in values if v is not None and str(v).strip() != ""]
    if not present:
        return "string", {}

    unique = {v.lower() for v in present}

    if unique <= (_TRUE_WORDS | _FALSE_WORDS):
        return "boolean", {}

    if all(_EMAIL.match(v) for v in present):
        return "email", {}

    if all(_URL.match(v) for v in present):
        return "url", {}

    if all(re.fullmatch(r"-?\d+", v) for v in present):
        return "integer", {}

    if all(re.fullmatch(r"-?\d+[.,]\d+", v) or re.fullmatch(r"-?\d+", v) for v in present):
        return "decimal", {}

    if all(_looks_like_date(v) for v in present):
        return "date", {}

    # A small fixed vocabulary that actually repeats is a status or
    # category, not free text. Both halves matter: four distinct values
    # in four rows is not evidence of a category, it is just four
    # values, so at least half the rows must be repeats before this
    # narrows a column that text would have handled safely.
    if (
        len(unique) <= 8
        and len(present) >= MIN_ROWS_FOR_CATEGORY
        and len(unique) * 2 <= len(present)
    ):
        ordered = []
        for value in present:
            if value not in ordered:
                ordered.append(value)
        return "choice", {"choices": ordered[:8]}

    longest = max(len(v) for v in present)
    if longest > 255:
        return "text", {}

    return "string", {"max_length": min(max(longest * 2, 50), 500)}


def _is_unique(values: list[str]) -> bool:
    """
    Whether a column looks like a genuine unique key.

    In a four-row sample every date of birth and every score is
    distinct, which says nothing about the column and everything about
    the sample. Generating a unique constraint on that basis produces a
    schema that rejects the client's own data on the second import, so
    a claim of uniqueness needs enough rows to mean something.
    """
    present = [v.strip() for v in values if v is not None and str(v).strip() != ""]
    return len(present) >= MIN_ROWS_FOR_UNIQUE and len(set(present)) == len(present)


def read_table(content: bytes, filename: str = "") -> tuple[list[str], list[list[str]]]:
    """
    Returns (headers, rows) from CSV or TSV bytes.

    Encoding is not something a user should have to know. Spreadsheets
    exported from Excel on a Windows machine are frequently cp1256 or
    latin-1 rather than UTF-8, and failing on a stray byte would reject a
    file that is otherwise perfectly readable.
    """

    text = None
    for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            text = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if text is None:
        raise ValueError("This file could not be read as text.")

    delimiter = "\t" if filename.lower().endswith((".tsv", ".tab")) else None
    if delimiter is None:
        sample = text[:4000]
        # Sniffer throws on ambiguous input, which is not a reason to
        # reject a file that is almost certainly comma separated.
        try:
            delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = ","

    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = []
    for index, row in enumerate(reader):
        if index > SAMPLE_ROWS:
            break
        rows.append(row)

    if not rows:
        raise ValueError("This file has no rows.")

    headers = [str(h).strip() for h in rows[0]][:MAX_COLUMNS]
    if not any(headers):
        raise ValueError("The first row should contain column headings.")

    body = [row[: len(headers)] for row in rows[1:] if any(str(c).strip() for c in row)]
    return headers, body


def infer_entity(content: bytes, filename: str) -> dict:
    """
    Describes one uploaded table as an entity the planner can use.

    The return shape matches what the architecture agent produces, so
    the rest of the pipeline treats an inferred entity and a planned one
    identically.
    """

    headers, rows = read_table(content, filename)

    stem = re.sub(r"\.(csv|tsv|tab|txt)$", "", filename or "data", flags=re.I)
    entity_name = _slug(stem) or "record"

    fields = []
    for position, header in enumerate(headers):
        column = [row[position] if position < len(row) else "" for row in rows]
        kind, extras = _infer_type(column)

        field = {
            "name": _slug(header),
            "type": kind,
            # A column with no blanks in the sample is treated as
            # required; one blank is enough to make it optional.
            "required": all(str(v).strip() for v in column) if column else False,
            "unique": _is_unique(column),
            "description": f"From column \"{header}\"",
        }
        field.update(extras)
        fields.append(field)

    return {
        "name": entity_name,
        "module": entity_name,
        "description": f"Imported from {filename}",
        "fields": fields,
        "business_rules": [],
        "sample_row_count": len(rows),
        "source_headers": headers,
    }


def summarise(entity: dict) -> str:
    """A line the user can check against their own file at a glance."""
    return (
        f"{entity['name']}: {len(entity['fields'])} columns, "
        f"{entity['sample_row_count']} rows read"
    )


def describe_for_planner(entities: list[dict], intro: str = "") -> str:
    """
    Turns inferred columns into an instruction the planning agents read.

    The agents work from the idea text, so the surest way to make a real
    file matter is to state its contents there precisely. Column names
    are given exactly as they will be used, because a system that calls
    it `dept_code` when the client's file says `Dept Code` forces a
    rename during every future import.
    """

    if not entities:
        return ""

    # Two callers need this list with different framing: an uploaded
    # spreadsheet is data the client already holds, while an extension
    # is a system that already exists. The requirement is identical;
    # only the reason differs, and stating the wrong reason misleads
    # anyone reading the prompt back.
    lines = [
        "",
        intro
        or (
            "The client already holds this data. The system MUST include "
            "these exact entities and fields, keeping the field names as "
            "written:"
        ),
    ]

    for entity in entities:
        lines.append("")
        lines.append(f"Entity `{entity.get('name', 'record')}`:")

        for field in entity.get("fields", []) or []:
            parts = [f"  - {field.get('name')} ({field.get('type', 'string')}"]
            if field.get("choices"):
                parts.append(", one of: " + ", ".join(str(c) for c in field["choices"]))
            parts.append(")")
            if field.get("required"):
                parts.append(" required")
            if field.get("unique"):
                parts.append(" unique")
            lines.append("".join(parts))

    lines.append("")
    lines.append(
        "Add any further entities the described system needs, and link them "
        "to these with foreign keys."
    )
    return "\n".join(lines)
