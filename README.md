# Teacher Agent

CLI agent that quizzes you on a document every 30 minutes. Uses Claude Code (no API key needed).

## Requirements

- [Claude Code](https://claude.ai/code) installed and authenticated
- Python 3.9+

## Install

```bash
pip install -r requirements.txt
```

## Usage

```bash
python teacher_agent.py <path_or_url>
```

**Examples:**

```bash
python teacher_agent.py notes.pdf
python teacher_agent.py lecture.txt
python teacher_agent.py https://example.com/article
```

## How it works

1. Loads document (PDF, URL, or plain text)
2. Generates 5 questions — factual, conceptual, and applied
3. Asks questions one by one, evaluates each answer
4. Waits 30 minutes, repeats
5. `Ctrl+C` to exit
