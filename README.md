# Ask My Portfolio (Kestrel take-home A)

An agent that answers plain-English questions about the Kestrel portfolio. Claude writes DuckDB SQL; the
SQL does all the arithmetic; the answer shows the SQL and the rows it used, and says so when the data
can't answer. Live demo: https://atrean.vercel.app (the free backend sleeps when idle, so the first
question can take about a minute).

**Layout:** `backend/app/db` loads the CSVs into in-memory DuckDB and adds cleaned views plus
`account_returns` / `portfolio_return` Modified Dietz macros · `backend/app/agent` question → SQL →
rows → answer (read-only SQL guard, one retry on a SQL error) · `backend/app/api` FastAPI · `frontend`
React + Vite · `backend/evals` eval harness, with expected answers computed in plain Python
(`evals/truth`, no SQL and no model) · `backend/tests` 45 pytest tests, no API key needed · `ai-logs`.

## Setup (Python 3.11+, Node 20+)

```bash
npm run setup     # Python venv + backend packages, frontend packages, and backend/.env from .env.example
                  # then paste your ANTHROPIC_API_KEY into backend/.env
npm run dev       # backend on http://localhost:8000 and web app on http://localhost:5173, Ctrl+C stops both
npm test          # 45 backend tests, no API key needed
npm run evals     # both prompt versions, all questions (~$1.30, about 10 minutes)
```

The root scripts (`scripts/*.mjs`) use only Node, and work on Windows, macOS and Linux.

## Evals

25 questions (the six from the brief plus 19 more, including 3 the data can't answer), each graded
against the SQL rows, not the model's sentence. Two configs, same model (`claude-opus-5-5`): **v1** sees
only the raw tables; **v2** adds cleaned views, the return macros, data notes and worked examples (none
of them eval questions). Full per-question table: `backend/evals/results/results.md`.

| Config | Correct | Accuracy | Median latency | Max latency | Cost / question | Total |
|---|---|---|---|---|---|---|
| v1 (raw tables) | 15/25 | 60% | 16.8 s | 32.3 s | $0.037 | $0.92 |
| v2 (views + notes) | 25/25 | 100% | 6.6 s | 20.8 s | $0.014 | $0.34 |

v2 is more accurate, and also faster and cheaper, because the model writes short SQL against the views
instead of rebuilding positions, FX and returns from scratch each time.

## Written analysis

**1. Hand-check: which account had the highest Q3 2026 return?** The agent says ACC-3, +1.76%
(the others are −3.20%, −6.51%, −8.17%). Q3 runs from the close of 30 Jun to the close of 30 Sep, D = 92
days. ACC-3 (EUR) had V_start = $203,197.82 and V_end = $245,623.53 (EU1 $97,651.67 + EU2 $44,368.50 +
EUBF $28,189.99 + cash $75,413.37, each at its date's EUR→USD rate). One flow: a deposit on 14 Jul worth
$38,271.60, d = 14, so w = (92 − 14) / 92 = 0.8478 and w·F = $32,447.66.
R = (245,623.53 − 203,197.82 − 38,271.60) / (203,197.82 + 32,447.66) = 4,154.11 / 235,645.48 = **+1.763%**. ✓

**2. A $50,000 deposit the day before quarter end.** Start with $100,000; the investments gain $2,000;
$50,000 arrives on 29 Sep (d = 91 of D = 92, so w = 1/92). End value = $152,000.
Naive: 152,000 / 100,000 − 1 = **+52.0%**. Modified Dietz: (152,000 − 100,000 − 50,000) /
(100,000 + 50,000 × 1/92) = 2,000 / 100,543.48 = **+1.99%**. The deposit counts as money added, not as
gain, and it barely changes the denominator because it was invested for only one day. The real data
shows the same trap: the whole portfolio went from $892,806.65 to $1,011,411.53 in Q3, which naively
looks like +13.28%, but $156,755.44 of that was deposits; Modified Dietz gives **−4.05%**.

**3. What the agent gets wrong most often.** Valuation questions on raw data: anything whose answer
includes the value of Marlow Engineering (GB1). With v1, 9 of the 10 failures come from this one issue:
total value, asset-class shares, Q2 and Q3 returns (Q2 came out as +1,443%), unrealized gain, and the
largest position (right name, wrong value). The model multiplies GB1's pence price as if it were pounds,
so the portfolio looks like $11.6m instead of $1.01m. Three times it said the price looked like pence,
but it never corrected it. The tenth failure is a realized-gain cost method that differs from mine. The fix is
in v2: it moves data cleaning out of the model and into SQL views (`prices_clean`), gives one tested
macro for Modified Dietz, and writes the data quirks into the prompt. v2 got 25/25. What it would still
get wrong is a new quirk that nobody has written down yet, which is why the evals check answers against
independently computed numbers.

**4. Data and brief issues, and my assumptions.**
- **GB1 prices are in pence** (e.g. 1354) while its trade T0046 is priced in pounds. I divide GB1 prices
  by 100. Without that, GB1 is worth 100× too much, and every value and share that includes it is wrong.
- **Fee T0127 is 31.47 CHF on a EUR account**, and there is no CHF rate. I leave it out of cash and USD
  totals, and fee answers mention it.
- **"The bond fund's dividend yield in 2025"** can't be answered: the data starts on 2 Jan 2026, and
  there are two bond funds (USBF and EUBF). The agent says so instead of guessing.
- **Total market value includes cash.** Returns and gains are in USD, so FX moves count as performance.
  A quarter runs from the previous quarter's last close; d_i counts calendar days from the start, with
  flows at the end of their day.
- **Realized gain:** average cost per account and security, with each buy converted at its own date's
  FX and proceeds at the sale date's FX.

## With another week

- **Charts in the answer:** a line chart for values over time, bars for fees or returns by account, and
  a pie for the asset mix, chosen from the shape of the result rows. The numbers still come from SQL.
- **Conversation history:** store each user's questions and answers, so they can come back to them and
  ask follow-ups like "and in Q2?".
- **Caching common questions:** many users ask the same things ("value on 30 Sep"). Cache the SQL and the
  result by normalized question, so repeat questions are instant and free. The data is read-only, so
  the cache only needs clearing when the data changes.
- **Voice:** voice typing in the question box (the browser's speech recognition), and later a voice
  mode that reads the one-line answer aloud.
- Run the second config as an open-source model (e.g. Qwen or Llama through an OpenAI-compatible
  endpoint), and repeat each eval several times to measure how much the results vary between runs.
- Add more questions and paraphrases of the same question, multi-step questions, and follow-ups that
  refer to the previous answer.
- Check that every number in the model's sentence appears in the result rows, as a second guard
  against the model doing arithmetic.
- Make the backend survive an idle period without a 1-minute wake-up, and scope data per user with auth.
