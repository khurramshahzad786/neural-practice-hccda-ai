# HCCDA-AI Practice Portal

A free practice app for the Huawei **HCCDA-AI** certification, by **Neural ThinkPad**. Built with Streamlit.

- **291 unique questions in labelled sections.** Every question shows where it comes from:

  | Section | Questions | Answers |
  |---|---|---|
  | Huawei Practice Exam | 30 (100 points) | Official Huawei answers |
  | Online Practice Portal | 98 | Portal answers, each with an explanation and a course-day reference |
  | Scribd Practice Set | 80 | Unofficial: three answer keys compared (one written blind and checked against Huawei Cloud docs); disputed items are flagged |
  | HCCDA-AI Preparation Guide | 40 | Unofficial: the guide's own answers and explanations, reviewed by Neural ThinkPad |
  | CSDN Community Question Bank | 43 (+1 shared with Huawei) | Unofficial: from two public CSDN posts, translated from Chinese; one clear error corrected and flagged |
  | Teacher Practice Set | 30 (its own section; the same questions as the Huawei exam) | Official Huawei answers. The teacher key matched on 29 of 30 |

- **Instant feedback.** The correct answer and an explanation appear as soon as you answer.
- **Real exam order.** Single-answer questions come first, then multiple-answer, then true/false. Each attempt shuffles the questions within each group and the option positions (A/B/C/D).
- **Final score.** Shown with a breakdown by question type and by source, plus a review of every mistake.
- **Dark and light themes.** Use the 🌙 / ☀️ button at the top.
- **Colour-coded question map.** Answered questions show green (correct) or red (wrong).
- **Private sessions.** Each student's progress stays in their own browser session.
- **Works on phones.**

## Project layout

| Path | Purpose |
|---|---|
| `app.py` | Streamlit screens (home, exam, results) |
| `logic.py` | Exam state, shuffling and scoring |
| `assets/style.css`, `assets/dark.css` | Light theme and dark theme |
| `assets/logo.png`, `assets/logo_mark.png` | Neural ThinkPad logo and the "N" mark cropped from it (used in the app header and browser tab) |
| `questions.json` | The question bank the app loads |
| `QUESTIONS.md` | Human-readable list of every question, grouped by source |
| `tools/sources.json` | Source names, descriptions and trust order (official answers always win) |
| `tools/transcriptions/<source>/` | Per-source question records (screenshots transcribed, PDFs parsed) |
| `tools/build_questions.py` | Merges all sources, removes duplicates and resolves answers |
| `tools/parse_scribd.py`, `tools/parse_teacher.py`, `tools/resolve_scribd.py` | PDF parsers and the 3-way answer vote for the Scribd set |
| `tools/parse_guide.py` | Parser for the Preparation Guide practice bank (.docx) |
| `tools/translate_csdn.py`, `tools/web_sources/` | English translations of the CSDN question banks, plus the original Chinese transcriptions |
| `tools/build_report.md` | Latest build report: duplicates, disagreements and disputed answers |
| `tests/test_app.py` | Behaviour tests (Streamlit `AppTest`) |

Raw source material (`Questions/`, `New source data/`) is git-ignored and never published.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

To run the tests:

```bash
pip install pytest
python -m pytest tests
```

## Deploy free on Streamlit Community Cloud

1. Go to <https://share.streamlit.io> and click **Create app**.
2. Choose this repository, branch `main`, and main file `app.py`. Then click **Deploy**.
3. Every push to `main` redeploys the app automatically.

## Rebuilding the question bank

```bash
python tools/resolve_scribd.py       # only when Scribd answers change
python tools/build_questions.py      # regenerates questions.json, QUESTIONS.md, tools/build_report.md
```

To add a new source:

1. Add an entry to `tools/sources.json`.
2. Put its records in `tools/transcriptions/<key>/*.json`, using the same record format as the existing sources.
3. Rebuild.

When a question appears in several sources, it belongs to the most trusted one. The others are listed under "also in".
