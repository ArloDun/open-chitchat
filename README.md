# Open Chitchat (version 0.4.2, draft)

Free small talk for programs that people talk to. English, 103 situations, ready to use.

We made it because words matter: a program should notice what a person says, answer honestly, and know when not to joke.

- **It knows when to keep quiet.** Besides small talk it holds 546 real questions and requests, so "What is a secret?" or "Pay my bill" are not answered with a joke.
- **It knows when not to joke.** After bad news it stays gentle for a while, even when the next sentence is only "Thanks".
- **You can swap the personality.** What people say and how the assistant answers are in separate files. Keep the first, write your own second one.
- **Its score can be checked.** The exam below was written by other people, and you can repeat it with one command.

## Try it

```
pip install numpy sentence-transformers
python chitchat.py                                   # in the Terminal
python chat_window.py                                # in a window in your browser
python chat_window.py personality_friendly.csv Robin   # give your bot a name
```

In your own program:

```python
from chitchat import Chitchat
chat = Chitchat()                        # or Chitchat("my_personality.csv", name="Robin")
talk = chat.conversation()               # one for each person; it remembers the mood
reply = talk.say("I'm bored")
if reply.situation:
    print(reply.answer)
else:
    ...                                  # not small talk: ask your own knowledge
print(reply.mood, reply.jokes, reply.face)   # reply.jokes: may your own answer be playful now?
```

## The mood memory

1. Every situation has a mood: `light`, `neutral`, `heavy` or `urgent`. Every answer has a tone: `playful`, `warm`, `plain` or `calm` (only for a heavy mood).
2. After a heavy sentence, playful answers are off for the next 4 sentences; after an urgent one for 8, and then 4 more.
3. The person brings the humour back: by asking for a joke or a game, or by saying they feel better. A "haha" right after bad news doesn't count, it can be bitter.
4. After an urgent sentence, the next answers also ask whether someone is there, and name the emergency number.
5. When in doubt, no joke. The program sees only words, no face and no voice, so irony will fool it.

## The files

| File | What it holds |
|---|---|
| `chitchat.py` | The program: recognises the situation and picks an answer. About 200 lines |
| `chat_window.py` | A chat window. It runs on your own computer only. Add your own eight pictures and it shows a face that follows the mood |
| `situations.csv` | 103 situations in 9 groups, from "Hello" to "I'm in danger", with their mood. `needs` says when code or a person is needed |
| `what_people_say.csv` | 4,121 sentences, 309 of them with a spelling mistake. `split` keeps some aside for testing, `{name}` stands for your bot's name |
| `not_small_talk.csv` | 546 questions and requests that must go somewhere else. `goes_to` says where |
| `personality_friendly.csv` | 217 answers in one voice: friendly, plain and short, with their tone. `status` is `draft` until a person has read the answer |
| `conversations.csv` | 24 short conversations that test the mood memory |
| `check_chitchat.py` | Checks the files after a change. Needs only Python |
| `measure_chitchat.py` | Repeats the exam |
| `LICENSE`, `LICENSE-TEXTS` | The licences of the programs and of the texts |

## How good is it?

The fairest test is [CLINC150](https://github.com/clinc/oos-eval) (CC BY 3.0): sentences written by paid volunteers, not by us.

| CLINC150, test part | All sentences | Without the ones we also have |
|---|---|---|
| Small talk, exactly the right situation | **75% (587 of 780)** | 74% (539 of 728) |
| Small talk, seen as small talk | **83% (650 of 780)** | 82% (598 of 728) |
| Other requests, wrongly taken as small talk | **3% (148 of 4,720)** | 3% (146 of 4,709) |

On 4,000 requests to a home assistant from a [second public set](https://github.com/xliuhw/NLU-Evaluation-Data) (CC BY 4.0), 7% were wrongly taken, mostly "play some music".

We used CLINC150's practice part to find weak spots, and its test part for the score. After a first look at that score we made two small repairs, which changed it by about one point. Some everyday sentences stand in both collections ("Do you know my name?"), so the last column leaves them out.

The mood memory was right in all 81 sentences of our 24 test conversations. We wrote those ourselves, so expect less in real life.

## Rules of this collection

1. Small talk states no facts. A question about the world goes to the knowledge.
2. When it isn't clear which of the two is meant, the knowledge comes first.
3. The assistant never pretends to be a person, and never promises what it can't do.
4. Urgent sentences get no jokes, and always the name of someone who can help.

## Please note

- **This is not a safety system.** In our own test it missed 7 of 40 urgent sentences and took 8 of 710 harmless ones as urgent. Don't rely on it where people may be in danger. Put your own country's emergency number and a crisis line into the serious answers; 112 works in Europe.
- English only. Strong spelling mistakes and slang are still a weak spot.
- "Why?" and "Tell me more" only work well if your program remembers its last answer (`needs` = `last answer`).
- An AI (Claude) wrote the sentences, the answers and the program. A person reviews the answers group by group; `status` shows how far that is.
- We wrote this collection ourselves and copied no other one. Still, about 6 in 100 of our sentences also stand word for word in CLINC150, mostly everyday questions. Because we had read its practice part, we reworded the longer phrases that may have stuck with us. Our thanks go to its authors: Larson et al., 2019, "An Evaluation Dataset for Intent Classification and Out-of-Scope Prediction".
- The jokes and riddles are old ones that everybody tells.

## Your own personality

Copy `personality_friendly.csv`, change the answers (write `{name}` where the bot says its name), then run `python check_chitchat.py my_personality.csv`.

## Licence

- **Texts** (all `.csv` files and this README): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), full text in `LICENSE-TEXTS`. Use and change them freely, also in paid products. Please give credit, for example: "Small talk from Open Chitchat by Arlo Dun, CC BY 4.0", with a link to this page, and say if you changed something.
- **Programs** (all `.py` files): MIT, full text in `LICENSE`.

Copyright 2026 Arlo Dun. The licences cover the files in this package, not the author's name as a brand or the author's picture.
