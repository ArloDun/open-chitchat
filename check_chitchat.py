#!/usr/bin/env python3
"""check_chitchat.py: read-only check of this folder's files. Needs only Python. Run it after every change.

It checks: every situation has sentences and answers; no sentence stands in two places; no real question or request is also small talk;
answers are short and hold no numbers, years or links that could be facts; serious situations name an emergency number or
a person who can help, and never joke; every situation has an answer that fits a heavy mood. It exits with 1 if something is wrong.

Usage: python check_chitchat.py [personality_file.csv]
"""
import collections, csv, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ALLOWED_NUMBERS = {"112"}          # the emergency number in Europe
AFTER = "_after_urgent"            # added to the next answers after an urgent sentence
LONGEST_ANSWER = 200               # characters; serious answers may be longer
GO_TO = {"knowledge", "action", "account", "clock", "weather"}


def rows(name):
    with open(HERE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def plain(text):
    return " ".join(re.findall(r"[\w']+", text.lower()))


def main():
    personality = sys.argv[1] if len(sys.argv) > 1 else "personality_friendly.csv"
    situations, says = rows("situations.csv"), rows("what_people_say.csv")
    answers, other = rows(personality), rows("not_small_talk.csv")
    wrong = []
    ids = [s["situation_id"] for s in situations]
    serious = {s["situation_id"] for s in situations if s["group"] == "serious"}
    wrong += [f"situation listed twice: {i}" for i, n in collections.Counter(ids).items() if n > 1]
    for table, name in ((says, "what_people_say.csv"), (answers, personality)):
        wrong += [f"{name}: unknown situation {i}" for i in sorted({r["situation_id"] for r in table} - set(ids) - {AFTER})]
    wrong += [f"not_small_talk.csv: goes_to {r['goes_to']!r} is not one of {sorted(GO_TO)}" for r in other if r["goes_to"] not in GO_TO]
    n_says, n_ans = (collections.Counter(r["situation_id"] for r in t) for t in (says, answers))
    wrong += [f"{i}: only {n_says[i]} sentences" for i in ids if n_says[i] < 15]
    wrong += [f"{i}: only {n_ans[i]} answers" for i in ids if n_ans[i] < 2]
    where = collections.defaultdict(list)
    for r in says:
        where[plain(r["sentence"])].append(r["situation_id"])
    wrong += [f"sentence in more than one place: {s!r} in {w}" for s, w in where.items() if len(w) > 1]
    wrong += [f"also listed as small talk: {r['sentence']!r}" for r in other if plain(r["sentence"]) in where]
    wrong += [f"not_small_talk.csv lists twice: {s!r}" for s, n in collections.Counter(plain(r["sentence"]) for r in other).items() if n > 1]
    wrong += [f"answer used twice: {a!r}" for a, n in collections.Counter(plain(r["answer"]) for r in answers).items() if n > 1]
    for r in answers:
        i, a = r["situation_id"], r["answer"]
        if i in serious:
            if not re.search(r"112|doctor|pharmacist|advice centre|knows the law", a):
                wrong.append(f"{i}: a serious answer must name who can help: {a!r}")
        elif len(a) > LONGEST_ANSWER:
            wrong.append(f"{i}: {len(a)} characters, too long: {a!r}")
        if set(re.findall(r"\d+", a)) - ALLOWED_NUMBERS or "http" in a:
            wrong.append(f"{i}: a number or a link could be a fact: {a!r}")
    wrong += [f"unknown placeholder: {t!r}" for t in [r["sentence"] for r in says + other] + [r["answer"] for r in answers]
              if re.search(r"[{}]", t.replace("{name}", ""))]
    moods = {s["situation_id"]: s["mood"] for s in situations}
    wrong += [f"{i}: unknown mood {m!r}" for i, m in moods.items() if m not in ("light", "neutral", "heavy", "urgent")]
    wrong += [f"{r['situation_id']}: unknown tone {r['tone']!r}" for r in answers if r["tone"] not in ("playful", "warm", "plain", "calm")]
    calm = {r["situation_id"] for r in answers if r["tone"] != "playful"}
    wrong += [f"{i}: no answer for a heavy mood (all are playful)" for i in ids if i not in calm]
    wrong += [f"{r['situation_id']}: a playful answer to bad news: {r['answer']!r}" for r in answers
              if r["tone"] == "playful" and moods.get(r["situation_id"]) == "urgent"]
    usual = {r["situation_id"] for r in answers if r["tone"] != "calm"}
    wrong += [f"{i}: no answer for a normal mood (all are calm)" for i in ids if i not in usual]
    if AFTER not in calm:
        wrong.append(f"{personality}: no answers for {AFTER}")
    print(f"{len(ids)} situations, {len(says)} sentences, {len(answers)} answers, {len(other)} questions and requests that are not small talk")
    for w in wrong:
        print("  ✗", w)
    print("✓ all checks passed" if not wrong else f"✗ {len(wrong)} things to repair")
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
