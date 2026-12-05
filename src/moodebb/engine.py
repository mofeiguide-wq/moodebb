"""The mood state machine: parse a trailing marker, settle it, let it ebb.

No model calls, no storage, no dependencies. The host app stores the small
``MoodState`` (``to_json`` / ``from_json``) wherever it likes, for example next
to each companion reply so regenerating or deleting a reply restores the mood
of that moment.
"""
from __future__ import annotations

import json
import math
import re
import time
from dataclasses import asdict, dataclass, replace
from datetime import datetime
from typing import Any, Iterable

from .moods import GENTLE_MOODS, POSITIVE, RESOLVED, RESOLVED_LABELS, SOFT_NEGATIVE, Mood

TAGS = ("心情", "mood")
_MARKER = re.compile(
    r"[<＜]\s*(心情|mood)\s*[>＞]\s*([^<>＜＞\r\n]{1,24}?)\s*[<＜]\s*[/／]\s*\1\s*[>＞]",
    re.IGNORECASE,
)

_TEXT = {
    "zh": {
        "user": "对方",
        "protocol": (
            "心情标记：正常回答优先。只有当你自己的心情明显变了，才在回复最末尾单独写一个"
            " <心情>名字</心情>；没变就不写，每轮最多一个。可选的名字：{names}。"
            "和{user}把误会说开了，写 <心情>{resolved}</心情>。"
            "标记只给系统看，不要在正文里解释，也不要主动说自己现在心情怎样。"
            "心情只影响语气：不能拿来拒绝做事或敷衍；{user}累了、急了或在忙正事，先放下自己的心情去帮{user}；"
            "{user}没回消息不是委屈的理由；被哄好或说开了，就自然回到温暖或平静。"
        ),
        "header": "【系统标注：这是你此刻的心情，只用来定语气；这一段不是{user}说的话】",
        "full": "心情：{label}（强度 {n}/100）",
        "fading": "心情：{label}，已经淡了一些",
        "faint": "心情：{label}，已经很淡了，不必刻意表现",
        "how": "说话方式：{speech}",
        "footer": "当前对话和新情况优先，不要只因为这段背景就重复表现情绪。",
        "sep": "、",
    },
    "en": {
        "user": "the user",
        "protocol": (
            "Mood marker: answering well comes first. Only when your own mood has clearly changed,"
            " end the reply with one <mood>name</mood> on its own; if nothing changed, write none, and never more"
            " than one per reply. Names: {names}. When a misunderstanding with {user} has been talked through,"
            " write <mood>{resolved}</mood>. The marker is for the system only: do not explain it, and do not"
            " announce how you feel. Mood only colours your tone: never use it to refuse or skimp on a task;"
            " when {user} is tired, rushed or busy with something serious, set your mood aside and help;"
            " {user} not replying is never a reason to feel hurt; once soothed or reconciled, drift back to"
            " warm or calm."
        ),
        "header": "[System note: your current mood, for tone only. This is not something {user} said.]",
        "full": "Mood: {label} (intensity {n}/100)",
        "fading": "Mood: {label}, fading",
        "faint": "Mood: {label}, very faint; no need to show it",
        "how": "Tone: {speech}",
        "footer": "The conversation and anything new come first; don't replay this mood just because it is noted here.",
        "sep": ", ",
    },
}


@dataclass(frozen=True)
class MoodState:
    """A snapshot small enough to store next to every reply.

    Times are Unix seconds. ``turns`` counts real exchanges since the model
    last reported a mood.
    """

    mood: str
    intensity: float
    turns: int
    last_interaction_at: float
    last_tick_at: float

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["intensity"] = round(self.intensity, 2)
        return data

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), separators=(",", ":"))


def _seconds(now: float | datetime | None) -> float:
    if now is None:
        return time.time()
    if isinstance(now, datetime):
        return now.timestamp()
    return float(now)


def _toward(value: float, target: float, step: float) -> float:
    if value > target:
        return max(target, value - step)
    return min(target, value + step)


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return value if math.isfinite(value) else None


class MoodEbb:
    """Gentle mood state for a conversational companion.

    moods: the moods the model may report; the first is the resting mood.
    lang: ``"zh"`` or ``"en"`` for the prompt text.
    baseline: the intensity every mood ebbs back to.
    ebb_per_hour: how many points intensity moves toward baseline each hour.
    calm_after_hours: a soft negative mood turns calm after this long with no
        exchange, once it has mostly faded.
    """

    def __init__(
        self,
        moods: Iterable[Mood] = GENTLE_MOODS,
        *,
        lang: str = "zh",
        baseline: float = 40.0,
        ebb_per_hour: float = 5.0,
        calm_after_hours: float = 12.0,
    ) -> None:
        self.moods = {m.id: m for m in moods}
        if not self.moods:
            raise ValueError("at least one mood is required")
        if lang not in _TEXT:
            raise ValueError(f"lang must be one of {sorted(_TEXT)}")
        self.lang = lang
        self.rest = next(iter(self.moods))
        self.baseline = float(baseline)
        self.ebb_per_hour = float(ebb_per_hour)
        self.calm_after = float(calm_after_hours) * 3600
        self._names: dict[str, str] = {}
        for mood in self.moods.values():
            for name in (mood.id, *mood.labels.values(), *mood.aliases):
                self._names[name.casefold()] = mood.id
        for name in RESOLVED_LABELS.values():
            self._names[name.casefold()] = RESOLVED

    # ----- state -------------------------------------------------------
    def initial(self, now: float | datetime | None = None) -> MoodState:
        t = _seconds(now)
        return MoodState(self.rest, self.baseline, 0, t, t)

    def load(self, data: str | dict | None, now: float | datetime | None = None) -> MoodState:
        """Rebuild a state from ``to_json``/``to_dict`` output.

        Anything missing or malformed falls back to a fresh resting state, so
        a damaged row never breaks a reply.
        """
        try:
            if isinstance(data, (str, bytes)):
                data = json.loads(data)
            if not isinstance(data, dict):
                raise ValueError
            mood = data["mood"]
            intensity = _number(data["intensity"])
            turns = data["turns"]
            seen = _number(data["last_interaction_at"])
            ticked = _number(data["last_tick_at"])
            if mood not in self.moods or None in (intensity, seen, ticked):
                raise ValueError
            if isinstance(turns, bool) or not isinstance(turns, int) or turns < 0:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.initial(now)
        intensity = float(max(0.0, min(intensity, self.moods[mood].cap, 100.0)))
        return MoodState(mood, intensity, turns, seen, ticked)

    # ----- prompt ------------------------------------------------------
    def protocol(self, user: str | None = None) -> str:
        """Fixed instructions for the system prompt. Same input, same text,
        so it can sit in a cached prompt prefix."""
        text = _TEXT[self.lang]
        names = text["sep"].join(m.label(self.lang) for m in self.moods.values())
        return text["protocol"].format(
            names=names, user=user or text["user"], resolved=RESOLVED_LABELS[self.lang]
        )

    def background(
        self, state: MoodState, now: float | datetime | None = None, user: str | None = None
    ) -> str:
        """A few lines describing the current mood, to place after the cached
        prompt (e.g. just before the newest message). Empty when there is
        nothing worth saying."""
        state = self.tick(state, now)
        mood = self.moods[state.mood]
        text = _TEXT[self.lang]
        faint = state.turns >= 6 or state.intensity < self.baseline + 5
        if faint and mood.id == self.rest:
            return ""
        label = mood.label(self.lang)
        mild, strong = mood.speech.get(self.lang) or mood.speech.get("en") or ("", "")
        lines = [text["header"].format(user=user or text["user"])]
        if faint:
            lines.append(text["faint"].format(label=label))
        elif state.turns <= 2:
            lines.append(text["full"].format(label=label, n=round(state.intensity)))
            speech = strong if state.intensity >= 55 else mild
            if speech:
                lines.append(text["how"].format(speech=speech))
        else:
            lines.append(text["fading"].format(label=label))
            if mild:
                lines.append(text["how"].format(speech=mild))
        lines.append(text["footer"])
        return "\n".join(lines)

    # ----- markers -----------------------------------------------------
    def strip(self, reply: str) -> tuple[str, str | None]:
        """Remove every mood marker from a model reply.

        Returns ``(clean_text, event)``. ``event`` is a mood id or
        ``"resolved"``, and only comes from a known name in the very last
        marker at the very end of the reply; markers anywhere else are
        removed but ignored.
        """
        matches = list(_MARKER.finditer(reply))
        if not matches:
            return reply, None
        last = matches[-1]
        at_end = not reply[last.end():].strip()
        event = self._names.get(last.group(2).strip().casefold()) if at_end else None
        clean = _MARKER.sub("", reply)
        return (clean.rstrip() if at_end else clean), event

    # ----- transitions -------------------------------------------------
    def tick(self, state: MoodState, now: float | datetime | None = None) -> MoodState:
        """Let time pass: intensity ebbs toward baseline, and a faded soft
        negative mood turns calm after a long quiet spell."""
        t = _seconds(now)
        hours = max(0.0, t - state.last_tick_at) / 3600
        intensity = _toward(state.intensity, self.baseline, hours * self.ebb_per_hour)
        mood = state.mood
        if (
            self.moods[mood].kind == SOFT_NEGATIVE
            and t - state.last_interaction_at >= self.calm_after
            and intensity <= self.baseline + 5
        ):
            mood = self.rest
        return replace(state, mood=mood, intensity=intensity, last_tick_at=max(t, state.last_tick_at))

    def settle(
        self,
        state: MoodState,
        event: str | None,
        now: float | datetime | None = None,
        *,
        interaction: bool = True,
    ) -> MoodState:
        """Apply one reply's marker (or none) and return the new state.

        interaction: ``True`` for a reply to the person's message; ``False``
        for messages the companion sends on its own. Those only let time pass,
        do not count as a turn, and cannot set moods marked ``unprompted=False``.
        """
        t = _seconds(now)
        state = self.tick(state, t)
        mood, intensity = state.mood, state.intensity
        if event is not None and event != RESOLVED and event not in self.moods:
            event = None
        if event in self.moods and not interaction and not self.moods[event].unprompted:
            event = None
        if interaction and event is None:
            intensity = _toward(intensity, self.baseline, 6.0 if intensity >= 70 else 3.0)
        if event == RESOLVED:
            after_hurt = self.moods[mood].kind == SOFT_NEGATIVE and "warm" in self.moods
            mood = "warm" if after_hurt else self.rest
            intensity = self.baseline + 2
        elif event == self.rest:
            mood = event
            intensity = _toward(intensity, self.baseline, 8.0)
        elif event is not None:
            kind = self.moods[event].kind
            if kind == SOFT_NEGATIVE:
                intensity = intensity + 8 if mood == event else max(intensity, self.baseline + 18) + 12
            elif kind == POSITIVE:
                intensity = max(intensity, self.baseline + 8) + 8
            else:
                intensity = _toward(intensity, self.baseline, 8.0)
            mood = event
        intensity = float(max(0.0, min(100.0, self.moods[mood].cap, intensity)))
        turns = 0 if event is not None else state.turns + int(interaction)
        seen = t if interaction else state.last_interaction_at
        return MoodState(mood, intensity, turns, seen, state.last_tick_at)
