"""
Golden dataset file upload parser.

V0.2-SEC-3: Validates JSON/CSV uploads with size + depth + count caps.
- JSON: stdlib json.loads(); max 10,000 cases; per-case string length <= 50,000 chars
- CSV: csv.reader with csv.field_size_limit(100_000) set per-call (not globally)
- Never use user-provided filename for identity; dataset_id is always UUID
- Surface human-readable errors via ValueError (caller uses st.error)
- Total file size capped at _MAX_FILE_BYTES (1 MiB) via early-exit check in
  parse_golden_upload() before any per-field parsing.

V0.2-F5 — Thread-safety caveat (single-user MVP only):
``_parse_csv`` modifies ``csv.field_size_limit``, which is a process-global
setting. The original value is saved and restored in a ``finally:`` block, but
between the save and restore another thread could observe the modified value.
For concurrent use (multi-user Streamlit deployments) this must be wrapped
with ``threading.Lock``. Not required for V0.2 (localhost, single-user).
"""
from __future__ import annotations

import csv
import io
import json
from typing import IO, Any

from llm_eval.types import GoldenCase

_MAX_CASES = 10_000
_MAX_FIELD_CHARS = 50_000
_CSV_FIELD_SIZE_LIMIT = 100_000
_MAX_FILE_BYTES = 1_048_576  # 1 MiB — V0.2-SEC-3 / V0.2-R-1


def parse_golden_upload(uploaded_file: Any) -> list[GoldenCase]:
    """Parse a golden dataset from a Streamlit uploaded file (JSON or CSV).

    V0.2-SEC-3: All validation is applied before returning.

    Validation order (applied before any field-level checks):
      1. Empty file guard.
      2. Total file size cap: must be <= _MAX_FILE_BYTES (1 MiB).
         Checked FIRST so oversized files are rejected cheaply before JSON/CSV
         parsing. Individual per-field caps (50k chars) are applied after this.
      3. File type check (.json or .csv).
      4. Per-format validation (case count, field lengths).

    Args:
        uploaded_file: Streamlit UploadedFile object with .name and .read().

    Returns:
        List of GoldenCase objects.

    Raises:
        ValueError: With human-readable message on validation failure.
    """
    filename = getattr(uploaded_file, "name", "")
    content = uploaded_file.read()

    if not content:
        raise ValueError("Uploaded file is empty.")

    # V0.2-R-1: Total file size cap — must be BEFORE per-field parsing
    if len(content) > _MAX_FILE_BYTES:
        raise ValueError(
            f"Upload exceeds {_MAX_FILE_BYTES} bytes limit "
            f"(got {len(content)} bytes). "
            "Split the dataset into smaller files or reduce case count."
        )

    if filename.lower().endswith(".json"):
        return _parse_json(content)
    elif filename.lower().endswith(".csv"):
        return _parse_csv(content)
    else:
        raise ValueError(
            f"Unsupported file type: '{filename}'. Upload a .json or .csv file."
        )


def _parse_json(content: bytes) -> list[GoldenCase]:
    """Parse JSON golden dataset.

    V0.2-SEC-3: stdlib json.loads; validate count and per-case field lengths.
    """
    try:
        text = content.decode("utf-8", errors="replace")
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON: {e}") from e

    if not isinstance(data, list):
        raise ValueError("JSON golden dataset must be a top-level array: [{...}, ...]")

    if len(data) == 0:
        raise ValueError("JSON golden dataset is empty (no cases found).")

    if len(data) > _MAX_CASES:
        raise ValueError(
            f"Too many cases: {len(data)} exceeds the maximum of {_MAX_CASES}."
        )

    cases: list[GoldenCase] = []
    for i, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"Case {i+1} must be a JSON object, got {type(item).__name__}.")

        if "input" not in item:
            raise ValueError(f"Case {i+1} is missing required field 'input'.")
        if "expected_output" not in item:
            raise ValueError(f"Case {i+1} is missing required field 'expected_output'.")

        inp = str(item["input"])
        exp = str(item["expected_output"])

        if len(inp) > _MAX_FIELD_CHARS:
            raise ValueError(
                f"Case {i+1} 'input' exceeds {_MAX_FIELD_CHARS} characters "
                f"(got {len(inp)})."
            )
        if len(exp) > _MAX_FIELD_CHARS:
            raise ValueError(
                f"Case {i+1} 'expected_output' exceeds {_MAX_FIELD_CHARS} characters "
                f"(got {len(exp)})."
            )

        cases.append(GoldenCase(input=inp, expected_output=exp))

    return cases


def _parse_csv(content: bytes) -> list[GoldenCase]:
    """Parse CSV golden dataset.

    V0.2-SEC-3: csv.reader with csv.field_size_limit(100_000) set per-call.
    Required columns: input, expected_output (header row).
    """
    import csv as _csv_mod

    # V0.2-SEC-3: Set field size limit per-call (not globally)
    original_limit = _csv_mod.field_size_limit()
    _csv_mod.field_size_limit(_CSV_FIELD_SIZE_LIMIT)

    try:
        text = content.decode("utf-8", errors="replace")
        reader = _csv_mod.DictReader(io.StringIO(text))

        if reader.fieldnames is None:
            raise ValueError("CSV file appears to be empty or has no header row.")

        fieldnames_lower = [f.strip().lower() for f in reader.fieldnames]

        if "input" not in fieldnames_lower:
            raise ValueError(
                f"CSV missing required column 'input'. Found: {list(reader.fieldnames)}"
            )
        if "expected_output" not in fieldnames_lower:
            raise ValueError(
                f"CSV missing required column 'expected_output'. "
                f"Found: {list(reader.fieldnames)}"
            )

        # Map lowercased fieldnames back to original
        fn_map = {f.strip().lower(): f.strip() for f in (reader.fieldnames or [])}
        input_col = fn_map["input"]
        expected_col = fn_map["expected_output"]

        cases: list[GoldenCase] = []
        try:
            for i, row in enumerate(reader):
                inp = str(row.get(input_col, ""))
                exp = str(row.get(expected_col, ""))

                if not inp and not exp:
                    continue  # Skip empty rows

                if len(inp) > _MAX_FIELD_CHARS:
                    raise ValueError(
                        f"Row {i+2} 'input' exceeds {_MAX_FIELD_CHARS} characters."
                    )
                if len(exp) > _MAX_FIELD_CHARS:
                    raise ValueError(
                        f"Row {i+2} 'expected_output' exceeds {_MAX_FIELD_CHARS} characters."
                    )

                cases.append(GoldenCase(input=inp, expected_output=exp))
        except csv.Error as e:
            raise ValueError(f"CSV parse error: {e}") from e

        if not cases:
            raise ValueError("CSV golden dataset is empty (no data rows found).")

        if len(cases) > _MAX_CASES:
            raise ValueError(
                f"Too many cases: {len(cases)} exceeds the maximum of {_MAX_CASES}."
            )

        return cases

    except _csv_mod.Error as e:
        # V0.2-F7: csv.Error from header parsing (reader.fieldnames access)
        # leaks past the inner for-loop try/except. Catch at outer scope so
        # any csv.Error from any csv-module access is normalized to ValueError.
        raise ValueError(f"CSV parse error: {e}") from e

    finally:
        # Restore original field size limit
        _csv_mod.field_size_limit(original_limit)
