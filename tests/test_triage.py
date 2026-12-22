import json

import pytest
from pydantic import ValidationError

from triage.evaluate import score
from triage.extract import build_messages, extract
from triage.schema import EXAMPLES, Extraction

GOOD = {"category": "billing", "urgency": "high", "requested_action": "refund"}


def fake_chat(content):
    return lambda model, message: {
        "message": {"content": content}, "prompt_eval_count": 10, "eval_count": 5,
    }


def test_valid_reply():
    result = extract("x", "m", fake_chat(json.dumps(GOOD)))
    assert result.extraction.category == "billing"
    assert (result.prompt_tokens, result.output_tokens) == (10, 5)


@pytest.mark.parametrize("content", [
    "not json", "{}", json.dumps({**GOOD, "urgency": "critical"}), json.dumps({**GOOD, "extra": 1}),
])
def test_invalid_reply_is_reported_not_raised(content):
    assert extract("x", "m", fake_chat(content)).extraction is None


def test_missing_values_are_explicit():
    with pytest.raises(ValidationError):
        Extraction(category="billing", urgency=None, requested_action="refund")


def test_scoring_counts_each_field():
    cases = [{"id": "1", "ambiguous": True, "message": "x", "expected": {**GOOD, "urgency": "low"}}]
    report = score(cases, "m", fake_chat(json.dumps(GOOD)))
    assert report["correct"] == {"category": 1, "urgency": 0, "requested_action": 1}
    assert report["all_fields_correct"] == report["ambiguous_all_correct"] == 0


def test_eval_set_is_well_formed():
    cases = json.loads(open("triage/eval_set.json", encoding="utf-8").read())
    assert len(cases) == 20 and sum(c["ambiguous"] for c in cases) >= 5
    for case in cases:
        Extraction(**case["expected"])


def test_examples_are_valid_and_kept_out_of_the_test_sets():
    texts = {text for text, _ in EXAMPLES}
    for name in ("dev_set", "eval_set"):
        cases = json.loads(open(f"triage/{name}.json", encoding="utf-8").read())
        assert not texts & {c["message"] for c in cases}
    for _, labels in EXAMPLES:
        Extraction(**labels)
    assert len(build_messages("x", True)) == 2 + 2 * len(EXAMPLES)
    assert len(build_messages("x", False)) == 2
