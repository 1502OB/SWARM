"""Crash rule (Jeremy, 2026-12-23; LESSONS J28): a reviewer who says a script would crash holds the run.

In the 12-23 test three of six reviewers wrote that R48-T1 "throws IndexOutOfRange" on a blank cell and still let it
run; that was the failure. So a note that predicts a crash may not sit among the minor notes: either it becomes a
finding that holds the run, or it says where the script handles it ("handled": "line 142: try/catch, reported as SKIP").

crash_notes(notes) is used by validate.py (precheck.json) and review_gate.py (reviews).
"""
import re

CRASH_RE = re.compile(r"\b(throws?|thrown|crash(?:es|ed)?|(?:[A-Z]\w+)?Exception|null\s?reference\w*|"
                      r"index\s?out\s?of\s?range\w*|out of (?:range|bounds)|divide by zero)\b", re.IGNORECASE)
SAFE_RE = re.compile(r"\b(?:cannot|can't|never|does not|doesn't|will not|won't|no longer|not)\s+(?:\w+\s+)?"
                     r"(?:throws?|crash(?:es)?)\b|\bno exceptions?\b", re.IGNORECASE)
HANDLED_RE = re.compile(r"\bline\s*\d+", re.IGNORECASE)
# The catch-all at the end of every script ends the run as FAILED: that is the crash, not its handling. A read-only
# export has nothing to carry on with, so there it is accepted.
OUTER_RE = re.compile(r"\b(?:outer|top-level|outermost|final|global)\s+(?:try|catch)\b|\bFAILED\s*@|\breturns? FAILED\b",
                      re.IGNORECASE)
READ_ONLY_RE = re.compile(r"\bread-only\b", re.IGNORECASE)


def predicts_crash(text):
    text = str(text or "")
    return bool(CRASH_RE.search(SAFE_RE.sub(" ", text)))


def crash_notes(notes):
    """Notes (dicts with "what", or strings) that predict a crash without saying at which line it is handled."""
    out = []
    for note in notes or []:
        what, handled = (note.get("what"), note.get("handled")) if isinstance(note, dict) else (note, None)
        handled = str(handled or "")
        caught = HANDLED_RE.search(handled) and (not OUTER_RE.search(handled) or READ_ONLY_RE.search(handled))
        if predicts_crash(what) and not caught:
            out.append(str(what))
    return out


def problem(notes, where):
    return [f"{where}: predicts a crash but does not hold the run: \"{w[:140]}\". Make it a finding that holds the run, "
            "or add \"handled\": \"line <n>: <how the script skips or catches that case and carries on>\" (the outer "
            "catch does not count, J28)" for w in crash_notes(notes)]
