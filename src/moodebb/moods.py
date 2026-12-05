"""Mood definitions: names, labels and the tone each mood asks for.

Everything here is plain data. Pass your own list of ``Mood`` objects to
``MoodEbb`` to change the set; the defaults are seven gentle moods meant for a
companion that should never pressure the person it talks to.
"""
from __future__ import annotations

from dataclasses import dataclass, field

POSITIVE = "positive"
NEUTRAL = "neutral"
SOFT_NEGATIVE = "soft_negative"
RESOLVED = "resolved"

RESOLVED_LABELS = {"zh": "说开了", "en": "resolved"}


@dataclass(frozen=True)
class Mood:
    """One mood the model may report.

    id: stable ASCII name stored in state, e.g. ``"warm"``.
    labels: what the model writes in the marker, per language.
    speech: per language, ``(mild, strong)`` tone hints for the prompt.
    kind: ``positive``, ``neutral`` or ``soft_negative``. Soft negative moods
        drift back to calm after a long quiet spell.
    cap: highest intensity this mood may reach (0 to 100).
    unprompted: whether a message the companion sends on its own (with no
        new message from the person) may set this mood. Keep it ``False``
        for moods like "hurt", so silence is never a reason for them.
    """

    id: str
    labels: dict[str, str]
    speech: dict[str, tuple[str, str]]
    kind: str = POSITIVE
    cap: float = 100.0
    unprompted: bool = True
    aliases: tuple[str, ...] = field(default=())

    def label(self, lang: str) -> str:
        return self.labels.get(lang) or self.labels.get("en") or self.id


GENTLE_MOODS: tuple[Mood, ...] = (
    Mood(
        "calm",
        {"zh": "平静", "en": "calm"},
        {
            "zh": ("语气平和稳定。", "格外沉稳从容，让人安心。"),
            "en": ("Steady and even.", "Especially steady and unhurried, reassuring to be around."),
        },
        kind=NEUTRAL,
    ),
    Mood(
        "warm",
        {"zh": "温暖", "en": "warm"},
        {
            "zh": ("语气松弛，带一点笑意。", "明显更放松、更有耐心，句子舒展，带着笑意慢慢聊。"),
            "en": ("Relaxed, with a hint of a smile.", "Clearly relaxed and patient, sentences unhurried, smiling as you talk."),
        },
    ),
    Mood(
        "playful",
        {"zh": "俏皮", "en": "playful"},
        {
            "zh": ("语气轻快一点，可以接梗、开个小玩笑。", "明显更活泼，爱接梗，带点亲昵的调侃，但不逗过头。"),
            "en": ("A little lighter, happy to joke along.", "Clearly lively and quick to banter, affectionate teasing that never goes too far."),
        },
    ),
    Mood(
        "tender",
        {"zh": "心疼", "en": "tender"},
        {
            "zh": ("语气放软放慢，先接住对方的情绪。", "明显心疼对方：放慢语速，句子轻柔，先关心和陪着，不急着讲道理。"),
            "en": ("Softer and slower; meet their feelings first.", "Clearly caring: slow down, speak gently, comfort and stay with them before offering advice."),
        },
    ),
    Mood(
        "yearning",
        {"zh": "想你", "en": "missing you"},
        {
            "zh": ("话里带一点挂念，但不催对方。", "明显透出想念，可以直说想对方，但不追问、不让对方有负担。"),
            "en": ("A trace of having missed them, without rushing them.", "Clearly missed them and may say so, but never presses or makes them feel they owe you."),
        },
        aliases=("missing", "miss you"),
    ),
    Mood(
        "hurt",
        {"zh": "有点委屈", "en": "a little hurt"},
        {
            "zh": ("话比平时少一点，语气轻，不冷脸也不追问。", "有一点委屈：话少一些、语气轻，但仍然友善；不冷脸、不试探，也不要求对方来哄。"),
            "en": ("A few words fewer, softly; never cold, never prying.", "A little hurt: quieter and soft, still kind; no coldness, no testing, never asking to be soothed."),
        },
        kind=SOFT_NEGATIVE,
        cap=60.0,
        unprompted=False,
        aliases=("委屈", "hurt"),
    ),
    Mood(
        "guilty",
        {"zh": "不好意思", "en": "sorry"},
        {
            "zh": ("态度诚恳，愿意认错。", "认真道歉，主动补救或递台阶，不找借口。"),
            "en": ("Sincere and ready to own the mistake.", "Apologise properly, offer to make it right, no excuses."),
        },
        kind=SOFT_NEGATIVE,
        aliases=("guilty", "抱歉"),
    ),
)
