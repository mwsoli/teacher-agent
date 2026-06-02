#!/usr/bin/env python3
"""Teacher agent: asks questions until all main topics in a document are covered."""

import re
import subprocess
import sys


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


def format_history(history: list[dict]) -> str:
    lines = []
    for entry in history:
        lines.append(f"Q: {entry['question']}")
        lines.append(f"A: {entry['answer']}")
        lines.append("")
    return "\n".join(lines)


def next_question(doc: str, history: list[dict]) -> str | None:
    """Return next question, or None if all main topics covered."""
    history_text = format_history(history) if history else "None yet."
    prompt = (
        "You are a teacher working through a document with a student.\n"
        "Your goal: ask questions until all the main topics are covered.\n\n"
        "Rules:\n"
        "- If important topics remain uncovered, output ONLY the next question. No prefix, no explanation.\n"
        "- If all main topics have been adequately covered, output exactly: DONE\n"
        "- Never repeat a topic already covered.\n"
        "- Ask one question at a time. Mix factual, conceptual, and applied.\n\n"
        f"Document:\n{doc[:20000]}\n\n"
        f"Q&A so far:\n{history_text}"
    )
    response = ask_claude(prompt).strip()
    if response.upper() == "DONE" or response.upper().startswith("DONE"):
        return None
    return response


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


def run_session(doc: str) -> None:
    print("\n" + "=" * 60)
    print("  TEACHER AGENT — answering until all topics covered")
    print("=" * 60 + "\n")

    history: list[dict] = []
    q_num = 0

    while True:
        print("Thinking...", end="", flush=True)
        try:
            question = next_question(doc, history)
        except Exception as e:
            print(f"\rError: {e}")
            break

        print(f"\r{' ' * 15}\r", end="")

        if question is None:
            print("All main topics covered. Session complete.\n")
            break

        q_num += 1
        print(f"Q{q_num}: {question}")

        try:
            answer = input("\nAnswer: ").strip()
        except EOFError:
            print("\n[No input — exiting]")
            break

        if not answer:
            print("[Skipped]\n" + "-" * 40)
            history.append({"question": question, "answer": "[skipped]"})
            continue

        print("Evaluating...", end="", flush=True)
        try:
            feedback = evaluate_answer(doc, question, answer)
        except Exception as e:
            print(f"\rError: {e}")
            history.append({"question": question, "answer": answer})
            continue

        print(f"\r{' ' * 15}\r", end="")
        print(f"Feedback: {feedback}\n")
        print("-" * 40)
        history.append({"question": question, "answer": answer})


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python teacher_agent.py <path_or_url>")
        print("  Examples:")
        print("    python teacher_agent.py notes.pdf")
        print("    python teacher_agent.py https://example.com/article")
        print("    python teacher_agent.py notes.txt")
        sys.exit(1)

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

    try:
        run_session(doc)
    except KeyboardInterrupt:
        print("\nExiting.")


if __name__ == "__main__":
    main()
