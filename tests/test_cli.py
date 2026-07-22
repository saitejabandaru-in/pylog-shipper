"""Unit tests for pylog-shipper CLI format modes."""
from pylog_shipper.cli import _parse_record, main


def test_parse_record_auto_mode():
    json_rec = _parse_record('{"level":"WARNING","message":"test auto","ts":123.4}', format_mode="auto")
    assert json_rec is not None
    assert json_rec.level == "WARNING"
    assert json_rec.message == "test auto"
    assert json_rec.timestamp == 123.4

    text_rec = _parse_record("plain log text line", format_mode="auto")
    assert text_rec is not None
    assert text_rec.level == "INFO"
    assert text_rec.message == "plain log text line"


def test_parse_record_json_mode():
    json_rec = _parse_record('{"level":"ERROR","message":"boom","user":"alice"}', format_mode="json")
    assert json_rec is not None
    assert json_rec.level == "ERROR"
    assert json_rec.message == "boom"
    assert json_rec.extra == {"user": "alice"}

    non_json_rec = _parse_record("plain text in json mode", format_mode="json")
    assert non_json_rec is None

    invalid_json_rec = _parse_record("{invalid json", format_mode="json")
    assert invalid_json_rec is None


def test_parse_record_text_mode():
    text_rec = _parse_record("plain log text line", format_mode="text")
    assert text_rec is not None
    assert text_rec.level == "INFO"
    assert text_rec.message == "plain log text line"

    # In text mode, even JSON strings are treated as raw text message
    json_as_text = _parse_record('{"level":"INFO","message":"hi"}', format_mode="text")
    assert json_as_text is not None
    assert json_as_text.message == '{"level":"INFO","message":"hi"}'
