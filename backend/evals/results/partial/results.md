# Eval results

Run on 2026-12-20 19:09. Rerun with `python -m evals.run_evals` from the backend folder.
Numbers are graded against the SQL result rows, not the model's sentence.

## Summary

| Config | Model | Prompt | Correct | Accuracy | Median latency | Max latency | Cost / question | Total cost |
|---|---|---|---|---|---|---|---|---|
| v1 | claude-opus-5-5 | v1 | 1/1 | 100% | 15.1 s | 15.1 s | $0.0403 | $0.04 |
| v2 | claude-opus-5-5 | v2 | 1/1 | 100% | 6.2 s | 6.2 s | $0.0248 | $0.02 |

## Per question

| Id | Kind | Question | v1 | v1 s | v1 $ | v2 | v2 s | v2 $ |
|---|---|---|---|---|---|---|---|---|
| q12 | label | Which single position (one security in one account) had the largest market value on 2026-09-30? | ✅ | 15.1 | 0.0403 | ✅ | 6.2 | 0.0248 |

## Failures

### v1: 0 failed

### v2: 0 failed
