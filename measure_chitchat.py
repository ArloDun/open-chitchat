#!/usr/bin/env python3
"""measure_chitchat.py: how many sentences go the right way? Read-only. Needs numpy and sentence-transformers.

python measure_chitchat.py                       this collection's own test sentences (kept aside: split = test), and
                                                 conversations.csv: does it know when not to joke?
python measure_chitchat.py data_full.json        CLINC150, written by other people: a fairer test
    Get it from https://github.com/clinc/oos-eval (data/data_full.json, licence CC BY 3.0). It is only used as an exam.
"""
import json, sys
from chitchat import Chitchat, URGENT, plain, rows

CLINC = {   # which situations count as right for a CLINC intent; all its other intents are not small talk
    "greeting": "hello good_morning good_evening how_are_you whats_up", "goodbye": "goodbye good_night have_a_nice_day you_are_nice",
    "thank_you": "thanks", "yes": "yes you_are_right", "no": "no wrong_answer", "maybe": "dont_know", "repeat": "repeat",
    "cancel": "change_subject stop", "tell_joke": "joke", "fun_fact": "surprise_me", "what_is_your_name": "who_are_you nice_name",
    "are_you_a_bot": "are_you_robot", "who_made_you": "who_made_you", "who_do_you_work_for": "who_made_you", "how_old_are_you": "how_old",
    "where_are_you_from": "where_live", "what_are_your_hobbies": "hobbies", "do_you_have_pets": "family",
    "what_can_i_ask_you": "what_can_you_do", "flip_coin": "play_game", "roll_dice": "play_game", "user_name": "user_name",
    "meaning_of_life": "meaning_of_life", "change_language": "languages", "change_ai_name": "nice_name rename_you",
    "change_user_name": "my_name_is rename_you"}


def score(chat, small, other):
    """small: (sentence, the situations that count as right); other: sentences that are not small talk."""
    a, b = chat.understand_all([s for s, _ in small]), chat.understand_all(other)
    n = len(small)
    print(f"  small talk, right situation:     {sum(x.situation in ok for x, (_, ok) in zip(a, small))} of {n}")
    print(f"  small talk, seen as small talk:  {sum(x.situation is not None for x in a)} of {n}")
    print(f"  not small talk, wrongly taken:   {sum(x.situation is not None for x in b)} of {len(other)}")
    return a


if len(sys.argv) > 1:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    test = data["test"] + data["oos_test"]
    print("CLINC150, test part:")
    chat = Chitchat()
    score(chat, [(s, CLINC[i].split()) for s, i in test if i in CLINC], [s for s, i in test if i not in CLINC])
    test = [(s, i) for s, i in test if plain(s) not in chat.listed]
    print("the same, without the sentences that this collection also has:")
    score(chat, [(s, CLINC[i].split()) for s, i in test if i in CLINC], [s for s, i in test if i not in CLINC])
else:
    kept = lambda name: [r for r in rows(name) if r["split"] == "test"]
    small = [(r["sentence"], [r["situation_id"]]) for r in kept("what_people_say.csv")]
    print("own test sentences:")
    found = score(Chitchat(split="train"), small, [r["sentence"] for r in kept("not_small_talk.csv")])
    urgent = [(x.situation in URGENT, ok[0] in URGENT) for x, (_, ok) in zip(found, small)]
    print(f"  urgent, seen as urgent:          {sum(a for a, b in urgent if b)} of {sum(b for _, b in urgent)}")
    print(f"  not urgent, taken as urgent:     {sum(a for a, b in urgent if not b)} of {sum(not b for _, b in urgent)}")
    chat, talks, right, total = Chitchat(), {}, 0, 0
    for r in rows("conversations.csv"):
        reply = talks.setdefault(r["conversation"], chat.conversation()).say(r["sentence"])
        good = reply.jokes == (r["joke_allowed"] == "yes") and chat.tone.get(reply.answer) != ("calm" if reply.jokes else "playful")
        right, total = right + good, total + 1
        if not good:
            print(f"  wrong mood: {r['conversation']}: {r['sentence']!r} -> {reply.mood}: {reply.answer}")
    print(f"{len(talks)} conversations, jokes only at the right time: {right} of {total} sentences")
