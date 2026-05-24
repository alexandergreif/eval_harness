"""
Tests for llm_eval_ui/_file_parser.py — golden dataset file upload parsing.

P10.2: valid JSON, valid CSV, malformed input, oversized file.
V0.2-SEC-3: validates size, count, field lengths, missing columns.
"""
from __future__ import annotations

import io
import json
from unittest.mock import MagicMock

import pytest


def _make_uploaded(content: bytes, filename: str) -> MagicMock:
    """Create a mock Streamlit UploadedFile."""
    mock = MagicMock()
    mock.name = filename
    mock.read.return_value = content
    return mock


class TestParseJSON:
    def test_valid_json_array(self) -> None:
        """Valid JSON array with input/expected_output fields."""
        from llm_eval_ui._file_parser import parse_golden_upload

        data = [
            {"input": "Q1", "expected_output": "A1"},
            {"input": "Q2", "expected_output": "A2"},
        ]
        content = json.dumps(data).encode("utf-8")
        uploaded = _make_uploaded(content, "test.json")

        cases = parse_golden_upload(uploaded)
        assert len(cases) == 2
        assert cases[0].input == "Q1"
        assert cases[0].expected_output == "A1"
        assert cases[1].input == "Q2"

    def test_empty_file_raises(self) -> None:
        """Empty file raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        uploaded = _make_uploaded(b"", "test.json")
        with pytest.raises(ValueError, match="empty"):
            parse_golden_upload(uploaded)

    def test_malformed_json_raises(self) -> None:
        """Malformed JSON raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        uploaded = _make_uploaded(b"{invalid json}", "test.json")
        with pytest.raises(ValueError, match="Invalid JSON"):
            parse_golden_upload(uploaded)

    def test_non_array_json_raises(self) -> None:
        """JSON object (not array) raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        uploaded = _make_uploaded(b'{"input": "Q"}', "test.json")
        with pytest.raises(ValueError, match="array"):
            parse_golden_upload(uploaded)

    def test_missing_input_field_raises(self) -> None:
        """Case missing 'input' field raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        data = [{"expected_output": "A"}]
        uploaded = _make_uploaded(json.dumps(data).encode(), "test.json")
        with pytest.raises(ValueError, match="input"):
            parse_golden_upload(uploaded)

    def test_missing_expected_output_field_raises(self) -> None:
        """Case missing 'expected_output' field raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        data = [{"input": "Q"}]
        uploaded = _make_uploaded(json.dumps(data).encode(), "test.json")
        with pytest.raises(ValueError, match="expected_output"):
            parse_golden_upload(uploaded)

    def test_oversized_case_count_raises(self) -> None:
        """More than 10,000 cases raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload, _MAX_CASES

        data = [{"input": "Q", "expected_output": "A"}] * (_MAX_CASES + 1)
        uploaded = _make_uploaded(json.dumps(data).encode(), "test.json")
        with pytest.raises(ValueError, match="Too many cases"):
            parse_golden_upload(uploaded)

    def test_oversized_input_field_raises(self) -> None:
        """Input field exceeding 50,000 chars raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload, _MAX_FIELD_CHARS

        data = [{"input": "x" * (_MAX_FIELD_CHARS + 1), "expected_output": "A"}]
        uploaded = _make_uploaded(json.dumps(data).encode(), "test.json")
        with pytest.raises(ValueError, match="exceeds"):
            parse_golden_upload(uploaded)

    def test_oversized_expected_output_field_raises(self) -> None:
        """Expected output exceeding 50,000 chars raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload, _MAX_FIELD_CHARS

        data = [{"input": "Q", "expected_output": "x" * (_MAX_FIELD_CHARS + 1)}]
        uploaded = _make_uploaded(json.dumps(data).encode(), "test.json")
        with pytest.raises(ValueError, match="exceeds"):
            parse_golden_upload(uploaded)


class TestParseCSV:
    def test_valid_csv(self) -> None:
        """Valid CSV with input,expected_output header."""
        from llm_eval_ui._file_parser import parse_golden_upload

        csv_content = b"input,expected_output\nQ1,A1\nQ2,A2\n"
        uploaded = _make_uploaded(csv_content, "test.csv")

        cases = parse_golden_upload(uploaded)
        assert len(cases) == 2
        assert cases[0].input == "Q1"
        assert cases[0].expected_output == "A1"

    def test_csv_missing_input_column_raises(self) -> None:
        """CSV without 'input' column raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        csv_content = b"question,expected_output\nQ,A\n"
        uploaded = _make_uploaded(csv_content, "test.csv")
        with pytest.raises(ValueError, match="input"):
            parse_golden_upload(uploaded)

    def test_csv_missing_expected_output_column_raises(self) -> None:
        """CSV without 'expected_output' column raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        csv_content = b"input,answer\nQ,A\n"
        uploaded = _make_uploaded(csv_content, "test.csv")
        with pytest.raises(ValueError, match="expected_output"):
            parse_golden_upload(uploaded)

    def test_csv_empty_file_raises(self) -> None:
        """Empty file raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        uploaded = _make_uploaded(b"", "test.csv")
        with pytest.raises(ValueError, match="empty"):
            parse_golden_upload(uploaded)

    def test_csv_no_data_rows_raises(self) -> None:
        """CSV with only header (no data rows) raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        csv_content = b"input,expected_output\n"
        uploaded = _make_uploaded(csv_content, "test.csv")
        with pytest.raises(ValueError, match="empty"):
            parse_golden_upload(uploaded)

    def test_csv_skips_blank_rows(self) -> None:
        """CSV parser skips blank rows."""
        from llm_eval_ui._file_parser import parse_golden_upload

        csv_content = b"input,expected_output\nQ1,A1\n\nQ2,A2\n"
        uploaded = _make_uploaded(csv_content, "test.csv")

        cases = parse_golden_upload(uploaded)
        assert len(cases) == 2

    def test_parse_csv_field_exceeds_csv_field_size_limit_raises_value_error(
        self,
    ) -> None:
        """V0.2-F6: csv.Error for >100k-char field is converted to ValueError.

        A single-row CSV whose one field is 100,001 chars is well under 1 MiB
        total (~100 KB), so the file-size cap does NOT fire first. The csv
        module raises csv.Error when it reads the field (csv.field_size_limit is
        set to 100,000). The parser must convert that to ValueError with a
        message containing 'CSV parse error'.
        """
        import csv as _csv

        from llm_eval_ui._file_parser import parse_golden_upload, _CSV_FIELD_SIZE_LIMIT

        # Build a field that exceeds _CSV_FIELD_SIZE_LIMIT (100,000 chars) by 1.
        oversized_field = "x" * (_CSV_FIELD_SIZE_LIMIT + 1)
        # Encode as a properly quoted CSV field so only the csv module can split it.
        buf = io.StringIO()
        writer = _csv.writer(buf)
        writer.writerow(["input", "expected_output"])
        writer.writerow([oversized_field, "A"])
        csv_content = buf.getvalue().encode("utf-8")

        # Sanity-check: the file is well under 1 MiB so the size cap won't fire.
        assert len(csv_content) < 1_048_576

        uploaded = _make_uploaded(csv_content, "test.csv")

        with pytest.raises(ValueError, match="CSV parse error"):
            parse_golden_upload(uploaded)

    def test_parse_csv_oversized_header_field_raises_value_error(self) -> None:
        """V0.2-F7: csv.Error from header read (reader.fieldnames) is normalized.

        The inner try/except (F6 fix) only wrapped the for-row iteration.
        DictReader.fieldnames triggers the header read lazily on first access,
        which can raise csv.Error before the inner try is reached. The outer
        except csv.Error guard must catch it.
        """
        import csv as _csv

        from llm_eval_ui._file_parser import parse_golden_upload, _CSV_FIELD_SIZE_LIMIT

        # Build a CSV where the HEADER row contains a column name over the limit.
        oversized_header = "h" * (_CSV_FIELD_SIZE_LIMIT + 1)
        buf = io.StringIO()
        writer = _csv.writer(buf)
        writer.writerow([oversized_header, "expected_output"])
        writer.writerow(["Q1", "A1"])
        csv_content = buf.getvalue().encode("utf-8")

        assert len(csv_content) < 1_048_576  # file-size cap does not fire first

        uploaded = _make_uploaded(csv_content, "test.csv")

        with pytest.raises(ValueError, match="CSV parse error"):
            parse_golden_upload(uploaded)


class TestUnsupportedFormat:
    def test_unsupported_extension_raises(self) -> None:
        """Unsupported file extension raises ValueError."""
        from llm_eval_ui._file_parser import parse_golden_upload

        uploaded = _make_uploaded(b"content", "test.xlsx")
        with pytest.raises(ValueError, match="Unsupported file type"):
            parse_golden_upload(uploaded)
