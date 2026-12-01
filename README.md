# Neural Practice: HCCDA-AI exam practice

Free practice app for the Huawei **HCCDA-AI** certification, by **Neural ThinkPad**. Built with Streamlit.

- **All 30 unique exam questions:** 12 single-answer, 9 multiple-answer and 9 true/false. The real exam total is 100 points.
- **Instant feedback:** a tap shows right or wrong straight away, together with the official correct answer.
- **Fresh shuffle on every attempt:** question order and option positions (A/B/C/D) change with each start or restart.
- **Final score:** a percentage and points out of 100, a breakdown by type, and a review of mistakes.
- **Private sessions:** each student's progress lives only in their own browser session, so students never see each other's answers.
- **Mobile friendly.**

## Project layout

| Path | Purpose |
|---|---|
| `app.py` | Streamlit app |
| `assets/style.css` | UI styling |
| `questions.json` | The question bank the app loads (answers are option indices) |
| `QUESTIONS.md` | Human-readable list of all unique questions and answers |
| `tools/build_questions.py` | Rebuilds `questions.json` from screenshot transcriptions (dedupe + answer vote) |
| `tools/build_report.md` | Last build report: duplicates, conflicts, skipped screenshots |
| `tests/test_app.py` | Behaviour tests (Streamlit `AppTest`) |
| `Questions/` | Source screenshots. Git ignores this folder and it is not needed for deployment |

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Run the tests with `pip install pytest`, then `python -m pytest tests`.

## Deploy free on Streamlit Community Cloud

1. Push this folder to a **GitHub** repository (public, or private on the free plan). `.gitignore` already leaves out the ~120 MB `Questions/` screenshots.
2. Go to <https://share.streamlit.io>, sign in with GitHub and click **Create app**.
3. Choose the repository and branch, and set **Main file path** to `app.py`.
4. Optionally choose a custom subdomain such as `neural-practice`, then click **Deploy**.
5. Share the `https://<your-subdomain>.streamlit.app` link with students.

No secrets or database are required. Apps on the free tier go to sleep after a period of no traffic and wake up when someone opens the link.

## Adding or fixing questions

`tools/transcriptions/*.json` holds the per-screenshot transcriptions, one record per screenshot. To rebuild the bank after adding new transcriptions, run:

```bash
python tools/build_questions.py tools/transcriptions
```

That regenerates `questions.json`, `QUESTIONS.md` and `tools/build_report.md`. It merges duplicates and settles the correct answer by majority vote across screenshots.

You can also edit `questions.json` directly. Each question looks like this:

```json
{ "id": "Q013", "type": "multi", "points": 4,
  "question": "…", "options": ["…", "…", "…", "…"],
  "answer": [0, 1, 2], "shuffle": true, "note": "" }
```

`answer` lists the zero-based indexes of the correct options. Set `"shuffle": false` for questions whose options must stay in order, such as "All of the above".
