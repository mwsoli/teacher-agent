#!/usr/bin/env python3
"""Teacher agent: quizzes you on a document every 30 minutes. Uses Claude Code CLI."""

import re
import subprocess
import sys
import time


def load_url(url: str) -> str:
    import requests
    from bs4 import BeautifulSoup
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


def load_pdf(path: str) -> str:
    import pdfplumber
    pages = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)
    return "\n".join(pages)


def load_document(source: str) -> str:
    if source.startswith("http://") or source.startswith("https://"):
        return load_url(source)
    elif source.lower().endswith(".pdf"):
        return load_pdf(source)
    else:
        with open(source, "r", encoding="utf-8") as f:
            return f.read()


def ask_claude(prompt: str) -> str:
    result = subprocess.run(
        ["claude", "-p", prompt],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "claude CLI failed")
    return result.stdout.strip()


def generate_questions(doc: str) -> list[str]:
    prompt = (
        "You are a teacher. Based on this document, generate exactly 5 questions "
        "to test deep understanding — mix factual, conceptual, and applied questions.\n"
        "Output ONLY the questions, one per line, numbered 1-5. No intro, no explanation.\n\n"
        f"Document:\n{doc[:20000]}"
    )
    raw = ask_claude(prompt)
    questions = []
    for line in raw.split("\n"):
        line = line.strip()
        if not line:
            continue
        q = re.sub(r"^\d+[\.\)]\s*", "", line)
        if q:
            questions.append(q)
    return questions[:5]


def evaluate_answer(doc: str, question: str, answer: str) -> str:
    prompt = (
        "You are a teacher evaluating a student's answer. Be direct and concise.\n\n"
        f"Document:\n{doc[:20000]}\n\n"
        f"Question: {question}\n"
        f"Student answer: {answer}\n\n"
        "Is the answer correct? What did they get right or wrong? "
        "If wrong, give the correct answer. Max 3 sentences."
    )
    return ask_claude(prompt)


def run_quiz(doc: str, session: int) -> None:
    print(f"\n{'=' * 60}")
    print(f"  QUIZ SESSION #{session}")
    print(f"{'=' * 60}\n")
    print("Generating questions...\n")

    try:
        questions = generate_questions(doc)
    except Exception as e:
        print(f"Error generating questions: {e}")
        return

    for i, question in enumerate(questions, 1):
        print(f"Q{i}/5: {question}")
        try:
            answer = input("\nAnswer: ").strip()
        except EOFError:
            print("\n[No input — skipped]")
            continue

        if not answer:
            print("[Skipped]\n")
            print("-" * 40)
            continue

        print("Evaluating...", end="", flush=True)
        try:
            feedback = evaluate_answer(doc, question, answer)
        except Exception as e:
            print(f"\rError: {e}")
            continue
        print(f"\r{' ' * 15}\r", end="")
        print(f"Feedback: {feedback}\n")
        print("-" * 40)

    print(f"\nSession #{session} done. Next quiz in 30 minutes.")
    print("Ctrl+C to exit.\n")


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python teacher_agent.py <path_or_url>")
        print("  Examples:")
        print("    python teacher_agent.py notes.pdf")
        print("    python teacher_agent.py https://example.com/article")
        print("    python teacher_agent.py notes.txt")
        sys.exit(1)

    # Verify claude CLI available
    check = subprocess.run(["claude", "--version"], capture_output=True)
    if check.returncode != 0:
        print("Error: 'claude' CLI not found in PATH. Install Claude Code first.")
        sys.exit(1)

    source = sys.argv[1]
    print(f"Loading: {source}")

    try:
        doc = load_document(source)
    except Exception as e:
        print(f"Failed to load document: {e}")
        sys.exit(1)

    print(f"Loaded {len(doc):,} characters.\n")

    session = 1
    try:
        while True:
            run_quiz(doc, session)
            session += 1
            for remaining in range(30 * 60, 0, -60):
                mins = remaining // 60
                print(f"\rNext quiz in {mins} min...  ", end="", flush=True)
                time.sleep(60)
            print()
    except KeyboardInterrupt:
        print("\nExiting.")


if __name__ == "__main__":
    main()
