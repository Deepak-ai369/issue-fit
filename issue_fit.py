#!/usr/bin/env python3
"""issue_fit - which open issues are actually worth handing to a developer.

An issue list sorted by "good first issue" is not sorted by anything useful: the
label is applied by maintainers who mean different things by it, half the issues
have no reproduction, and the thread with forty comments is either a friendly
discussion or a fight. This scores issues against a developer's skills and reads
the issue body for the things that decide whether the fix is reachable.

Usage:
    python3 issue_fit.py issues.json profile.json
    python3 issue_fit.py --selftest
"""
import argparse
import json
import re
import sys

FRIENDLY_LABELS = {"good first issue", "good-first-issue", "beginner", "help wanted",
                   "help-wanted", "easy", "starter", "first-timers-only"}
HARD_LABELS = {"breaking-change", "needs-design", "discussion", "rfc", "epic", "tracking"}
REPRO_HINTS = ("steps to reproduce", "to reproduce", "repro", "expected behavior",
               "actual behavior", "stack trace", "traceback", "error message")
CODE_HINTS = (".py", ".js", ".ts", ".go", ".java", ".rs", ".rb", ".php", ".css", ".html")


def words(text):
    return set(re.findall(r"[a-z0-9+#.-]+", (text or "").lower()))


def body_quality(body):
    """Signals that the issue says enough to start on, as (score, notes)."""
    lowered = (body or "").lower()
    score = 0
    notes = []
    if any(hint in lowered for hint in REPRO_HINTS):
        score += 2
        notes.append("has reproduction detail")
    if any(hint in body or "" for hint in CODE_HINTS):
        score += 1
        notes.append("names files or paths")
    if re.search(r"```", body or ""):
        score += 1
        notes.append("includes code or logs")
    if len(body or "") < 120:
        score -= 2
        notes.append("very short body")
    if not notes:
        notes.append("no reproduction or file pointers")
    return score, notes


def score_issue(issue, profile):
    """A score and the reasons behind it."""
    reasons = []
    score = 0

    languages = {language.lower() for language in profile.get("languages", [])}
    topics = {topic.lower() for topic in profile.get("topics", [])}
    repo_language = (issue.get("repo_language") or "").lower()
    if repo_language and repo_language in languages:
        score += 3
        reasons.append("written in %s" % repo_language)

    labels = {str(label).lower() for label in issue.get("labels", [])}
    friendly = labels & FRIENDLY_LABELS
    hard = labels & HARD_LABELS
    if friendly:
        score += 2
        reasons.append("labelled %s" % ", ".join(sorted(friendly)))
    if hard:
        score -= 3
        reasons.append("labelled %s, which is a decision before it is a task" % ", ".join(sorted(hard)))

    title_words = words(issue.get("title"))
    topic_hits = title_words & topics
    if topic_hits:
        score += 2
        reasons.append("matches %s" % ", ".join(sorted(topic_hits)))

    quality, quality_notes = body_quality(issue.get("body"))
    score += quality
    reasons.extend(quality_notes)

    comments = int(issue.get("comments") or 0)
    if comments > 15:
        score -= 2
        reasons.append("%d comments, so the thread is a discussion" % comments)
    elif comments <= 2:
        score += 1
        reasons.append("barely discussed")

    if issue.get("assignee"):
        score -= 4
        reasons.append("already assigned to %s" % issue["assignee"])

    return score, reasons


def rank(issues, profile):
    scored = []
    for issue in issues:
        score, reasons = score_issue(issue, profile)
        scored.append({"number": issue.get("number"), "title": issue.get("title") or "?",
                       "score": score, "reasons": reasons})
    scored.sort(key=lambda row: (-row["score"], str(row["number"])))
    return scored


def report(issues, profile):
    rows = rank(issues, profile)
    if not rows:
        return "no issues to rank."
    lines = ["%d issue(s), best fit first." % len(rows)]
    for row in rows:
        lines.append("")
        lines.append("  %3s  %s  (#%s)" % (row["score"], row["title"], row["number"]))
        for reason in row["reasons"]:
            lines.append("        %s" % reason)
    return "\n".join(lines)


PROFILE = {"languages": ["Python", "TypeScript"], "topics": ["cli", "parser", "cache"]}

ISSUES = [
    {"number": 41, "title": "CLI crashes when config file is empty", "repo_language": "Python",
     "labels": ["good first issue", "bug"], "comments": 1,
     "body": "Steps to reproduce: run `tool --config empty.yml`.\nExpected behavior: it starts with defaults.\n"
             "Actual behavior: traceback in cli.py line 88.\n```\nKeyError: 'version'\n```"},
    {"number": 42, "title": "Rethink the caching layer", "repo_language": "Python",
     "labels": ["discussion", "needs-design"], "comments": 34, "body": "We should talk about this."},
    {"number": 43, "title": "Parser drops nested quotes", "repo_language": "Rust",
     "labels": ["bug"], "comments": 2, "body": "Input `a\"b\"c` returns the wrong tokens."},
    {"number": 44, "title": "Add TypeScript types for the cache API", "repo_language": "TypeScript",
     "labels": ["help wanted"], "comments": 0, "body": "Short."},
    {"number": 45, "title": "Docs: fix typo in parser guide", "repo_language": "Python",
     "labels": ["good first issue"], "comments": 3, "assignee": "someone",
     "body": "The parser guide says recieve instead of receive. Steps to reproduce: open the page."},
]


def selftest():
    rows = rank(ISSUES, PROFILE)
    by_number = {row["number"]: row for row in rows}

    # The reproducible Python CLI bug with a friendly label comes first.
    assert rows[0]["number"] == 41, rows[0]
    # The discussion is pushed down hard.
    assert by_number[42]["score"] < by_number[43]["score"], (by_number[42], by_number[43])
    # A wrong-language issue with no repro scores below a matching-language one.
    assert by_number[41]["score"] > by_number[43]["score"], (by_number[41], by_number[43])
    # An assigned issue is pulled down even with a friendly label.
    assert by_number[45]["score"] < by_number[41]["score"], (by_number[45], by_number[41])
    assert any("already assigned" in reason for reason in by_number[45]["reasons"]), by_number[45]

    text = report(ISSUES, PROFILE)
    assert text.startswith("5 issue(s), best fit first."), text
    assert "#41" in text, text
    print("all checks passed")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    parser = argparse.ArgumentParser(description="Rank open issues against a developer's skills.")
    parser.add_argument("issues")
    parser.add_argument("profile")
    args = parser.parse_args(argv[1:])
    with open(args.issues, encoding="utf-8") as handle:
        issues = json.load(handle)
    with open(args.profile, encoding="utf-8") as handle:
        profile = json.load(handle)
    print(report(issues, profile))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
