import json

import pytest

from tickets.cli import main
from tickets.loader import TicketFileError, load_tickets

GOOD = {
    "id": 1,
    "customer": {"name": "Ana", "email": "ana@example.com"},
    "subject": "Help",
    "category": "billing",
    "priority": "low",
    "status": "open",
}


def write(tmp_path, text):
    path = tmp_path / "tickets.json"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_summary_counts(capsys):
    assert main(["data/tickets.json"]) == 0
    out = capsys.readouterr().out
    assert "Total tickets: 5" in out
    assert "billing: 2" in out


def test_empty_list_is_valid(tmp_path):
    assert load_tickets(write(tmp_path, "[]")) == []


def test_missing_file(capsys):
    assert main(["nope.json"]) == 1
    assert "File not found" in capsys.readouterr().err


def test_malformed_json(tmp_path, capsys):
    assert main([write(tmp_path, "[{oops")]) == 1
    assert "Invalid JSON at line 1" in capsys.readouterr().err


@pytest.mark.parametrize(
    "records, message",
    [
        ({"not": "a list"}, "JSON list"),
        ([{k: v for k, v in GOOD.items() if k != "subject"}], "missing field 'subject'"),
        ([{**GOOD, "status": "lost"}], "status must be one of"),
        ([{**GOOD, "id": True}], "positive whole number"),
        ([{**GOOD, "id": 2**70}], "positive whole number"),
        (["just text"], "wrong data type"),
        ([GOOD, GOOD], "duplicate id 1"),
    ],
)
def test_invalid_records(tmp_path, records, message):
    with pytest.raises(TicketFileError, match=message):
        load_tickets(write(tmp_path, json.dumps(records)))
