# moodebb

[中文说明](README.zh-CN.md)

A tiny, gentle mood state for AI companions. The model may end a reply with a
short marker such as `<mood>warm</mood>` when its mood changes; moodebb strips
the marker, settles the new mood with fixed rules, lets it ebb with time and
turns, and gives you a few lines of tone guidance for the next reply.

- **No model calls, no dependencies.** Pure Python 3.11+, about 300 lines.
- **Gentle by default.** Seven moods that never pressure the person: calm,
  warm, playful, tender, missing you, a little hurt (capped at 60/100), sorry.
  No jealousy, possessiveness, coldness or guilt-tripping.
- **Silence is never a reason to be hurt.** Messages the companion sends on its
  own cannot set "a little hurt", and do not count as turns.
- **Cache-friendly.** The instructions are fixed text for your system prompt;
  the per-turn note goes after the cached part.
- **Storage-free.** You get a small JSON snapshot to store wherever you like.
- Chinese and English prompt text built in.

## Install

The simplest way: copy the `src/moodebb` folder into your project. It is two
small files plus `__init__.py`, with no dependencies.

Or, from a download of this repository: `pip install .`
(tested on Python 3.11, 3.12 and 3.13).

## Quick start

```python
from moodebb import MoodEbb

ebb = MoodEbb(lang="en")              # or "zh"
system_prompt += "\n\n" + ebb.protocol(user="Sam")   # fixed text, cache it

state = ebb.load(saved_json)          # None or bad data -> a fresh calm state
note = ebb.background(state, user="Sam")  # "" when there is nothing to say
# put `note` just before the newest user message, after your cache breakpoint

reply = call_your_model(...)
shown, event = ebb.strip(reply)       # show `shown`; event is e.g. "warm" or None
state = ebb.settle(state, event)      # interaction=False for unprompted messages
save(state.to_json())
```

Run `python examples/demo.py` for a walk-through with fake replies.

## How the mood moves

| What happens | Effect |
| --- | --- |
| A warm, playful, tender or missing-you marker | Mood switches; intensity goes to at least 56, +8 |
| "A little hurt" or "sorry" marker | Intensity to at least 70, +12 (hurt stops at 60) |
| "calm" marker | Mood calm, intensity 8 points toward 40 |
| `resolved` marker | Back to warm after hurt or sorry, otherwise calm, intensity 42 |
| A reply with no marker | Intensity 3 points toward 40 (6 if 70 or above) |
| Each hour | Intensity 5 points toward 40 |
| 12 quiet hours | Faded hurt or sorry turns calm |

What `background()` writes, by turns since the last marker:

| Turns | Note |
| --- | --- |
| 0 to 2 | Mood, intensity and a tone hint (stronger at 55+) |
| 3 to 5 | "Fading" and the milder tone hint |
| 6+, or intensity under 45 | One line: very faint, no need to show it |
| Calm and faint | Nothing |

The model only names a mood; the numbers are always decided in code and
clamped to 0 to 100.

## Storing the state

Store `state.to_json()` with each companion reply rather than in one global
row. Then regenerating, deleting or switching reply versions brings back the
mood of that moment for free: load the snapshot from the latest visible reply.

## Your own moods

```python
from moodebb import Mood, MoodEbb, SOFT_NEGATIVE

moods = [
    Mood("calm", {"en": "calm"}, {"en": ("Steady.", "Very steady.")}, kind="neutral"),
    Mood("cheerful", {"en": "cheerful"}, {"en": ("Upbeat.", "Beaming.")}),
    Mood("sheepish", {"en": "sheepish"}, {"en": ("A bit sheepish.", "Owns it, apologises.")},
         kind=SOFT_NEGATIVE, cap=60, unprompted=False),
]
ebb = MoodEbb(moods, lang="en")   # the first mood is the resting mood
```

`baseline`, `ebb_per_hour` and `calm_after_hours` are constructor arguments too.

## Tests

```
PYTHONPATH=src python -m unittest discover -s tests
```

## Support

This is a small personal project, shared as is. Feature requests and support
questions are not taken; please fork it and change it however you like.

## Credits

The design adapts ideas from affect-desire-engine in
[suki052/unspoken-heart](https://github.com/suki052/unspoken-heart) (MIT): the
trailing marker, server-side settling, ebbing toward a baseline, three tiers of
fading, unprompted messages not counting as turns, and the resolved event. The
code is new and the mood set is deliberately narrower. See
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## License

MIT, see [LICENSE](LICENSE).
