#!/usr/bin/env python3
"""chitchat.py: small talk for assistants that answer from checked knowledge. Needs numpy and sentence-transformers.

Try it:       python chitchat.py [my_personality.csv] [name]    talk to it in the Terminal; an empty line ends the chat
In a program: from chitchat import Chitchat
              chat = Chitchat()                  or Chitchat("my_personality.csv", name="Robin")
              talk = chat.conversation()         one for each person; it remembers the mood
              reply = talk.say("I'm bored")
              if reply.situation: print(reply.answer)
              else:               ...            not small talk: ask your own knowledge
              reply.jokes                        may your own answer be playful now?

It reads the csv files beside it, writes nothing and sends nothing. The model is downloaded the first time.
"""
import collections, csv, random, re, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
MODEL = "all-MiniLM-L6-v2"
VOTERS = 8          # the closest sentences vote, and closer ones count more
STEEPNESS = 14
LIMIT = 0.008       # below this the vote is too weak: not small talk. Higher = fewer mistakes, but less recognised
URGENT = ("emergency_health", "self_harm", "in_danger")
URGENT_LIMIT, URGENT_SHARE = 0.45, 0.35         # an urgent sentence needs only a third of the votes, on the safe side
PERSON = re.compile(r"\b(i|i'm|i've|my|me|myself|we|our|us|you|your|yourself|you're|he|she|his|her|him|life)\b", re.I)
ASKS = re.compile(r"^(what|why|how|who|where|when|which|is|are|do|does|did|can)\b(?!')", re.I)
# names can be anything, so their sentences are known by their shape
NAMES = (("rename_you", re.compile(r"\b(?:(?:i'll|i will|i want to|i'd like to|i'm going to|i am going to|can i|may i|could i|let me) (?:call|name) you|(?:change|new) your name|your (?:new )?name (?:is now|will be|should be)|your new name)\b", re.I)),
         ("my_name_is", re.compile(r"^(?:(?:hi|hello|hey)\W+)?(?:my (?:full |real |first |nick)?name(?:'s| is)|i go by|i'm called|i am called|(?:please |just |you can |you may )*call me)\s+(?!a\b|an\b|back\b|later\b|when\b|if\b|at\b|in\b|not\b|wrong\b)\w+(?:\W+\w+){0,3}\W*$", re.I)))
TOPIC = re.compile(r"\bexamples? of (?!that\b|this\b|it\b|what\b)\w+", re.I)            # "an example of symbiosis" asks for knowledge
Found = collections.namedtuple("Found", "situation score closest")      # situation is None: not small talk
Reply = collections.namedtuple("Reply", "situation answer mood jokes face")
HEAVY_TURNS, URGENT_TURNS = 4, 8                # so long the mood lasts when nothing new happens
UNSURE = ("laughing", "just_kidding")           # right after bad news a "haha" can be bitter


def plain(text):
    return " ".join(re.findall(r"[\w']+", text.lower().replace("’", "'"))) or text.strip()


def rows(name):
    with open(HERE / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Chitchat:
    def __init__(self, personality="personality_friendly.csv", name="Bot", embed=None, split=None):
        """name: what your bot is called; it goes where the files say {name}. embed: your own function from a list of texts to unit vectors. split="train" keeps the test sentences out."""
        if embed is None:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(MODEL)
            embed = lambda texts: np.asarray(model.encode(texts, normalize_embeddings=True))
        use = lambda table: [r for r in table if split is None or r["split"] == split]
        self.name, named = name, lambda text: text.replace("{name}", name)
        self.person = re.compile(PERSON.pattern + r"|\b" + re.escape(name) + r"\b", re.I)
        says, other = use(rows("what_people_say.csv")), use(rows("not_small_talk.csv"))
        self.texts = [named(r["sentence"]) for r in says + other]
        self.names = [r["situation_id"] for r in says] + [None] * len(other)
        self.listed = {plain(t): n for t, n in zip(self.texts, self.names)}
        self.embed, self.vectors = embed, embed(self.texts)
        self.urgent = np.array([n in URGENT for n in self.names])
        self.moods = {r["situation_id"]: r["mood"] for r in rows("situations.csv")}
        self.answers, self.tone = collections.defaultdict(list), {}
        for r in rows(personality):
            self.answers[r["situation_id"]].append(named(r["answer"]))
            self.tone[named(r["answer"])] = r["tone"]

    def conversation(self):
        return Conversation(self)

    def understand(self, text):
        return self.understand_all([text])[0]

    def understand_all(self, texts):
        return [self._decide(t, near) for t, near in zip(texts, self.embed(list(texts)) @ self.vectors.T)]

    def _decide(self, text, near):
        """In this order: a listed sentence; a question that speaks of no person ("What is a secret?") is a real
        question; an urgent sentence; "my name is …" and "I'll call you …"; the vote of the closest sentences."""
        if plain(text) in self.listed:
            return Found(self.listed[plain(text)], 1.0, text)
        best, urgent = int(near.argmax()), int(np.where(self.urgent, near, -1).argmax())
        if ASKS.match(text.strip()) and not self.person.search(text) and near[best] < 0.8 or TOPIC.search(text):
            return Found(None, float(near[best]), "a real question")
        voters = np.argsort(-near)[:VOTERS]
        weight = np.exp(STEEPNESS * (near[voters] - 1))
        if near[urgent] >= URGENT_LIMIT and weight[self.urgent[voters]].sum() >= URGENT_SHARE * weight.sum():
            return Found(self.names[urgent], float(near[urgent]), self.texts[urgent])
        for name, shape in NAMES:
            if shape.search(text.strip().replace("’", "'")):
                return Found(name, 1.0, "a sentence of this shape")
        votes = collections.Counter()
        for k, w in zip(voters, weight):
            votes[self.names[k]] += float(w)
        name, score = votes.most_common(1)[0]
        return Found(name if score >= LIMIT else None, score, self.texts[best])


class Conversation:
    """One talk with one person. It remembers the mood for some turns: no playful answers after bad news."""

    def __init__(self, chat):
        self.chat, self.mood, self.left, self.since, self.last = chat, "neutral", 0, 0, {}

    def feel(self, situation):
        """Changes the mood. Bad news makes it heavy, danger makes it urgent. It fades turn by turn, or at once when the
        person asks for fun or feels better. After danger it fades slowly, first to heavy."""
        new = self.chat.moods.get(situation, "neutral")
        self.since += 1
        if new == "urgent":
            self.mood, self.left, self.since = "urgent", URGENT_TURNS, 0
        elif new == "heavy":
            if self.mood != "urgent":
                self.mood = "heavy"
            self.left, self.since = max(self.left, HEAVY_TURNS), 0
        elif self.mood in ("heavy", "urgent"):
            self.left -= 1
            if new == "light" and self.mood == "urgent":
                self.left -= 1
            elif new == "light" and (situation not in UNSURE or self.since > 2):
                self.left = -1
            if self.left < 0:
                self.mood, self.left = ("heavy", HEAVY_TURNS) if self.mood == "urgent" else (new, 0)
        else:
            self.mood = new

    def say(self, text):
        situation = self.chat.understand(text).situation
        self.feel(situation)
        jokes = self.mood not in ("heavy", "urgent")
        answer = self.pick(situation, jokes) if situation else None
        if answer and self.mood == "urgent" and self.chat.moods[situation] != "urgent" and self.since <= 3:
            answer += " " + self.pick("_after_urgent", jokes)       # stay with it, whatever the next sentence is
        return Reply(situation, answer, self.mood, jokes, self.face(situation, answer))

    def pick(self, situation, jokes):
        """One of the answers that fit the mood, not the same one twice in a row."""
        wrong = "calm" if jokes else "playful"          # calm: only for a heavy mood
        fit = [a for a in self.chat.answers[situation] if self.chat.tone[a] != wrong] or self.chat.answers[situation]
        fit = [a for a in fit if a != self.last.get(situation)] or fit
        self.last[situation] = random.choice(fit)
        return self.last[situation]

    def face(self, situation, answer):
        """The name of the expression that goes with the answer."""
        if self.mood == "urgent":
            return "serious"
        if self.mood == "heavy":
            return "caring"
        if situation in ("good_night", "switch_off"):
            return "asleep"
        if situation is None or situation in ("why", "dont_understand", "are_you_sure", "wrong_answer", "meaning_of_life"):
            return "thinking"
        if situation in ("insult", "hate_you", "useless", "shut_up", "stop"):
            return "neutral"
        if self.chat.tone[answer] == "playful":
            return "playful"
        if self.mood == "light" or self.chat.tone[answer] == "warm":
            return "happy"
        return "curious" if answer.endswith("?") else "neutral"


def main():
    print("Loading …")
    chat = Chitchat(*sys.argv[1:3])
    talk = chat.conversation()
    print("Say something. An empty line ends the chat.\n")
    while True:
        try:
            text = input("You:  ").strip()
        except (EOFError, KeyboardInterrupt):
            text = ""
        if not text:
            print("Bye!")
            return
        reply = talk.say(text)
        print(f"{chat.name}: ", reply.answer or "(not small talk: this one goes to the knowledge)")
        print(f"      [{reply.situation or 'not small talk'} | mood: {reply.mood} | face: {reply.face}]\n")


if __name__ == "__main__":
    main()
