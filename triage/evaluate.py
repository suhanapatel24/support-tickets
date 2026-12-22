"""Usage: python -m triage.evaluate triage/eval_set.json llama3.2:1b llama3.2:3b"""
import argparse
import json
import re
import statistics
import urllib.error
from pathlib import Path

from .extract import extract, ollama_chat
from .schema import FIELDS


def score(cases: list[dict], model: str, chat=ollama_chat) -> dict:
    rows = []
    for case in cases:
        result = extract(case["message"], model, chat)
        got = result.extraction.model_dump() if result.extraction else {}
        rows.append({
            "id": case["id"], "ambiguous": case["ambiguous"], "valid": bool(got),
            "expected": case["expected"], "got": got or result.raw,
            "correct": {f: got.get(f) == case["expected"][f] for f in FIELDS},
            "seconds": round(result.seconds, 3),
            "prompt_tokens": result.prompt_tokens, "output_tokens": result.output_tokens,
        })
    ambiguous = [r for r in rows if r["ambiguous"]]
    return {
        "model": model,
        "cases": len(rows),
        "schema_valid": sum(r["valid"] for r in rows),
        "correct": {f: sum(r["correct"][f] for r in rows) for f in FIELDS},
        "all_fields_correct": sum(all(r["correct"].values()) for r in rows),
        "ambiguous_cases": len(ambiguous),
        "ambiguous_all_correct": sum(all(r["correct"].values()) for r in ambiguous),
        "median_seconds": round(statistics.median(r["seconds"] for r in rows), 3),
        "max_seconds": max(r["seconds"] for r in rows),
        "prompt_tokens": sum(r["prompt_tokens"] for r in rows),
        "output_tokens": sum(r["output_tokens"] for r in rows),
        "rows": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare models on labeled tickets.")
    parser.add_argument("dataset")
    parser.add_argument("models", nargs="+")
    parser.add_argument("--out", default="triage/results")
    args = parser.parse_args(argv)
    cases = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for model in args.models:
        try:
            ollama_chat(model, "hello")  # load the model so loading time is not measured
            report = score(cases, model)
        except urllib.error.URLError as error:
            print(f"Cannot reach Ollama or model {model}: {error}")
            return 1
        name = f"{Path(args.dataset).stem}-{re.sub(r'[^a-z0-9.]+', '-', model)}.json"
        (out / name).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: v for k, v in report.items() if k != "rows"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
