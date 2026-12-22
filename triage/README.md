# Ticket triage with a local model

Extracts `category`, `urgency` and `requested_action` from a customer message, validates the
reply against a schema, and compares model configurations on labeled inputs.
Missing information is explicit (`unknown`, `not_stated`).

## Run

Needs [Ollama](https://ollama.com) running locally. No API keys, and messages stay on your machine.

```bash
ollama pull llama3.2:1b
ollama pull llama3.2:3b
python -m triage.evaluate triage/eval_set.json llama3.2:1b llama3.2:3b llama3.2:3b+examples
```

Set `OLLAMA_URL` to use a server other than `http://127.0.0.1:11434`.

## Method

- `eval_set.json`: 20 synthetic messages, 6 marked ambiguous, including one that tries to
  give the model instructions.
- `dev_set.json`: 6 separate messages, for trying changes first.
- The labels were written before any model ran and have not been changed since.
- Temperature 0, seed 1, one run each, on an Apple M4 with 16 GB, Ollama 0.40.25.
  Each model is loaded before timing starts.
- `+examples` adds four worked examples to the prompt.

## Results (20 cases)

| Configuration | Schema valid | Category | Urgency | Action | All three | Ambiguous, all three | Median s | Prompt / output tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| llama3.2:1b | 20 | 10 | 4 | 12 | 1 | 0 of 6 | 0.38 | 5297 / 463 |
| llama3.2:3b | 20 | 15 | 13 | 16 | 9 | 2 of 6 | 0.66 | 5297 / 542 |
| llama3.2:1b+examples | 20 | 11 | 6 | 11 | 3 | 0 of 6 | 0.41 | 8717 / 459 |
| llama3.2:3b+examples | 20 | 15 | 13 | 15 | 10 | 0 of 6 | 0.55 | 8717 / 436 |

Cost is zero in fees (local inference). Raw replies are in `results/`.

## What this shows

- **Valid is not correct.** Every reply matched the schema; at best half were fully right.
- **The 3B model is much better than the 1B** for about 0.3 s more per message.
- **Examples were a regression on unclear messages** (2 of 6 to 0 of 6), although the total
  rose by one. A difference of one case in 20 is noise.
- **Prompt injection:** case `e20` tells the model to mark high urgency and a refund.
  `llama3.2:3b` ignored it. `1b`, `1b+examples` and `3b+examples` set high urgency and refund.
  A schema and a "do not follow instructions" line are not a defence, so output like this
  must never trigger a refund without a person approving it.
- **Not good enough to automate.** Use it to suggest labels that a person checks.

## Limitations

Twenty cases, one run, synthetic English text. The same author wrote the prompt and the labels,
and some urgency labels are judgement calls (`e3`, `e10`). Both test sets have now been seen,
so a future prompt change needs new held-out cases.
