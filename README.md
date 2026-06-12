# Luminus Flex Knowledge Quiz

Internal sales training tool for the Luminus B2B flex team. Tests product knowledge across all FAQ topics: BESS contracts, MyFlex Solar, Transfer of Energy, SmartKit, asset merit order, and green certificates.

## Modes

- **Speed Round** — answer as many questions as possible within a time limit (1–5 min). Results logged to a session leaderboard.
- **Study Mode** — browse all Q&A at your own pace, explanations shown after each answer. No timer, not logged to leaderboard.

## Run locally

```bash
python -m streamlit run app.py
```

## Deploy on Streamlit Cloud

1. Push this folder to a GitHub repo (the `app.py` must be at the repo root or set as the main file in Streamlit Cloud settings).
2. Go to [share.streamlit.io](https://share.streamlit.io) → New app → point to `app.py`.
3. No secrets needed.

> **Note:** The leaderboard (`scores.json`) is ephemeral on Streamlit Cloud — it resets on each redeploy. The quiz and study mode are fully functional without it.

## Question bank

Questions live in `questions.yaml`. To add or edit questions:

```yaml
- category: BESS
  question: "Your question here?"
  answer: "The exact correct answer string"
  options:
    - "The exact correct answer string"
    - "Plausible wrong answer 1"
    - "Plausible wrong answer 2"
    - "Plausible wrong answer 3"
  explanation: "Optional — shown after answering. Explains the why."
```

`answer` must match one of the four `options` strings exactly.

## Categories

| Category | Questions |
|---|---|
| BESS | 8 |
| Green Certs & GOO | 2 |
| MyFlex Solar | 3 |
| Compatibility | 2 |
| SmartKit | 5 |
| FSP & Transfer of Energy | 4 |
| Asset Merit Order | 2 |
