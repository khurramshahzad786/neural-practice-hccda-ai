# HCCDA-AI Practice Portal

A free practice app for the Huawei **HCCDA-AI** certification, by **Neural ThinkPad**. Built with Streamlit.

- **513 unique questions in labelled sections.** Every question shows where it comes from:

  | Section | Questions | Answers |
  |---|---|---|
  | Huawei Practice Exam | 30 (100 points) | Official Huawei answers |
  | Online Practice Portal | 98 | Portal answers, each with an explanation and a course-day reference |
  | Scribd Practice Set | 80 | Unofficial: three answer keys compared (one written blind and checked against Huawei Cloud docs); disputed items are flagged |
  | HCCDA-AI Preparation Guide | 40 | Unofficial: the guide's own answers and explanations, reviewed by Neural ThinkPad |
  | CSDN Community Question Bank | 43 (+1 shared with Huawei) | Unofficial: from two public CSDN posts, translated from Chinese; one clear error corrected and flagged |
  | Teacher Practice Set | 30 (its own section; the same questions as the Huawei exam) | Official Huawei answers. The teacher key matched on 29 of 30 |
  | Huawei Course Material | 152 (62 single, 47 multiple, 43 true/false) | Unofficial: written by Neural ThinkPad from the 12 HCCDA-AI course chapters; every answer comes from the chapter text and was confirmed by a second, blind reviewer. Each question names its chapter |
  | Corvit Shared Question Bank | 70 (41 single, 14 multiple, 15 true/false) | Unofficial: shared by Corvit (training institute) with explanations and why the other options are wrong. A blind reviewer agreed with all 70 answers; four lab-specific items carry a note that the course chapters do not cover them |

## Features

- **Dashboard** with your key numbers, quick actions and the question sources.
- **Practice Exams:** pick a source (or all sources), then a mode.
  - **Practice mode** shows the correct answer and explanation immediately, and the answer locks.
  - **Mock mode** is timed (default 60 minutes, editable). Answers can be changed and are only marked when you submit.
- **Mock Exams** follow the real exam format: 30 questions, made up of 12 single-answer, 9 multiple-answer and 9 true/false.
- **Exam screen**
  - Questions come in the real exam order: single-answer, then multiple-answer, then true/false. Each attempt shuffles the questions within each group and the positions of the options.
  - A question navigator with filters (All / Answered / Flagged / Left).
  - Flags, a larger-text option, a timer and bookmarks.
- **Results** show a score ring, a breakdown by question type, and a full answer review with filters (All / Correct / Incorrect / Unanswered).
- **My Progress** has a score trend chart and mastery by source and by question type.
- **Mistake Notebook** and **Bookmarks** let you practise just those questions.
- **Question Bank** lets you search every question, with its answer and explanation.
- **Quick Revision**: the whole exam on one page (cheat sheet, exam weighting, common traps, lab exam drill and a final-week plan), based on Corvit's revision guide.
- **Study Plan** uses the official exam weighting, your weakest areas and a 7-day plan.
- **AI Tutor** is a study chat that works with Google Gemini, OpenAI or Anthropic Claude, using the student's own API key.
  - "Ask AI Tutor about this question" is available after you answer, or after you submit a mock exam.
  - During a mock exam the tutor never sees the exam questions.
- **Settings:** default source, exam mode, questions per session, mock timer, explanations on or off, theme (light, dark or system), and the AI provider and key.
- **Works on phones.** The sidebar menu closes automatically after you choose a page.

## Privacy

There are no accounts and no database. A student's progress, bookmarks, mistakes, chat and API key are kept in the app server's memory for that browser session only.

- **Closing or refreshing the tab deletes all of it.**
- **The API key** is entered in a password field and is never displayed, logged, cached across users or saved to disk.
- **The key is sent only to the provider the student chose.** Changing provider deletes the key.

## Project layout

| Path | Purpose |
|---|---|
| `app.py` | Entry point: page setup, sidebar navigation and the logo |
| `views/` | One module per area: dashboard, practice/mock, exam, results, bank (bank, bookmarks, mistakes), progress (progress, study plan), tutor_page, settings |
| `ui.py` | Shared UI: theme, page header, cards, question rendering |
| `logic.py` | Exam state, shuffling, scoring, history, bookmarks and mistakes (all session-only) |
| `tutor.py` | AI Tutor providers (Gemini, OpenAI, Claude): streaming chat, model list and friendly errors |
| `assets/style.css`, `assets/dark.css` | Light theme and dark theme |
| `assets/logo.png`, `assets/logo_mark.png`, `assets/logo_wide.png` | Neural ThinkPad logo, the "N" mark and the wide sidebar logo |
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
