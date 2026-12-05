import json
import unittest

from moodebb import GENTLE_MOODS, Mood, MoodEbb, MoodState

H = 3600.0
T0 = 1_800_000_000.0


class StripTest(unittest.TestCase):
    def setUp(self):
        self.ebb = MoodEbb()

    def test_trailing_chinese_marker(self):
        self.assertEqual(self.ebb.strip("好呀，等你回来。\n<心情>温暖</心情>"), ("好呀，等你回来。", "warm"))

    def test_english_and_full_width(self):
        self.assertEqual(self.ebb.strip("ok <MOOD> Playful </mood>  "), ("ok", "playful"))
        self.assertEqual(self.ebb.strip("嗯＜心情＞心疼＜／心情＞"), ("嗯", "tender"))

    def test_labels_ids_and_aliases(self):
        self.assertEqual(self.ebb.strip("x<心情>有点委屈</心情>")[1], "hurt")
        self.assertEqual(self.ebb.strip("x<心情>委屈</心情>")[1], "hurt")
        self.assertEqual(self.ebb.strip("x<mood>missing you</mood>")[1], "yearning")
        self.assertEqual(self.ebb.strip("x<心情>说开了</心情>")[1], "resolved")

    def test_marker_in_middle_is_removed_but_ignored(self):
        self.assertEqual(self.ebb.strip("前<心情>温暖</心情>后"), ("前后", None))

    def test_only_last_marker_counts(self):
        self.assertEqual(self.ebb.strip("a<心情>俏皮</心情>b<心情>心疼</心情>"), ("ab", "tender"))

    def test_unknown_name_is_removed_but_ignored(self):
        self.assertEqual(self.ebb.strip("嗯<心情>吃醋</心情>"), ("嗯", None))

    def test_no_marker_untouched(self):
        self.assertEqual(self.ebb.strip("  hi <b>there</b> "), ("  hi <b>there</b> ", None))


class SettleTest(unittest.TestCase):
    def setUp(self):
        self.ebb = MoodEbb()
        self.s = self.ebb.initial(T0)

    def test_positive_event_raises_and_resets_turns(self):
        s = self.ebb.settle(self.s, None, T0 + 60)
        self.assertEqual(s.turns, 1)
        s = self.ebb.settle(s, "warm", T0 + 120)
        self.assertEqual((s.mood, s.intensity, s.turns), ("warm", 56.0, 0))

    def test_hurt_is_capped_at_60(self):
        s = self.ebb.settle(self.s, "hurt", T0)
        self.assertEqual((s.mood, s.intensity), ("hurt", 60.0))
        s = self.ebb.settle(s, "hurt", T0 + 60)
        self.assertLessEqual(s.intensity, 60.0)

    def test_unprompted_message_cannot_set_hurt_or_count_a_turn(self):
        s = self.ebb.settle(self.s, "hurt", T0 + 60, interaction=False)
        self.assertEqual((s.mood, s.turns), ("calm", 0))
        s = self.ebb.settle(s, "yearning", T0 + 120, interaction=False)
        self.assertEqual(s.mood, "yearning")
        self.assertEqual(s.last_interaction_at, T0)

    def test_resolved_after_hurt_goes_warm(self):
        s = self.ebb.settle(self.s, "hurt", T0)
        s = self.ebb.settle(s, "resolved", T0 + 60)
        self.assertEqual((s.mood, s.intensity), ("warm", 42.0))

    def test_resolved_otherwise_goes_calm(self):
        s = self.ebb.settle(self.s, "playful", T0)
        self.assertEqual(self.ebb.settle(s, "resolved", T0 + 60).mood, "calm")

    def test_quiet_turns_ebb_intensity(self):
        s = self.ebb.settle(self.s, "warm", T0)
        s = self.ebb.settle(s, "warm", T0)
        s = self.ebb.settle(s, "warm", T0)
        self.assertEqual(s.intensity, 72.0)
        s = self.ebb.settle(s, None, T0)
        self.assertEqual(s.intensity, 66.0)
        s = self.ebb.settle(s, None, T0)
        self.assertEqual(s.intensity, 63.0)

    def test_unknown_event_is_ignored(self):
        s = self.ebb.settle(self.s, "jealous", T0 + 60)
        self.assertEqual((s.mood, s.turns), ("calm", 1))


class TimeTest(unittest.TestCase):
    def setUp(self):
        self.ebb = MoodEbb()

    def test_intensity_ebbs_five_points_an_hour(self):
        s = self.ebb.settle(self.ebb.initial(T0), "playful", T0)
        self.assertEqual(s.intensity, 56.0)
        self.assertEqual(self.ebb.tick(s, T0 + 2 * H).intensity, 46.0)
        self.assertEqual(self.ebb.tick(s, T0 + 10 * H).intensity, 40.0)

    def test_hurt_turns_calm_after_twelve_quiet_hours(self):
        s = self.ebb.settle(self.ebb.initial(T0), "hurt", T0)
        self.assertEqual(self.ebb.tick(s, T0 + 6 * H).mood, "hurt")
        self.assertEqual(self.ebb.tick(s, T0 + 12 * H).mood, "calm")

    def test_warm_stays_warm_but_fades(self):
        s = self.ebb.settle(self.ebb.initial(T0), "warm", T0)
        later = self.ebb.tick(s, T0 + 48 * H)
        self.assertEqual((later.mood, later.intensity), ("warm", 40.0))

    def test_clock_going_backwards_is_harmless(self):
        s = self.ebb.settle(self.ebb.initial(T0), "warm", T0)
        self.assertEqual(self.ebb.tick(s, T0 - H).intensity, s.intensity)


class BackgroundTest(unittest.TestCase):
    def setUp(self):
        self.ebb = MoodEbb()

    def test_calm_says_nothing(self):
        self.assertEqual(self.ebb.background(self.ebb.initial(T0), T0), "")

    def test_three_tiers(self):
        s = self.ebb.settle(self.ebb.initial(T0), "tender", T0)
        fresh = self.ebb.background(s, T0, user="小雨")
        self.assertIn("心情：心疼（强度 56/100）", fresh)
        self.assertIn("小雨", fresh)
        self.assertIn("明显心疼", fresh)
        for _ in range(3):
            s = self.ebb.settle(s, None, T0)
        fading = self.ebb.background(s, T0)
        self.assertIn("已经淡了一些", fading)
        self.assertIn("先接住对方", fading)
        for _ in range(3):
            s = self.ebb.settle(s, None, T0)
        self.assertIn("很淡了", self.ebb.background(s, T0))

    def test_background_applies_time(self):
        s = self.ebb.settle(self.ebb.initial(T0), "playful", T0)
        self.assertIn("很淡了", self.ebb.background(s, T0 + 5 * H))

    def test_english(self):
        ebb = MoodEbb(lang="en")
        s = ebb.settle(ebb.initial(T0), "yearning", T0)
        text = ebb.background(s, T0)
        self.assertIn("Mood: missing you (intensity 56/100)", text)
        self.assertIn("the user", text)


class ProtocolTest(unittest.TestCase):
    def test_stable_and_lists_every_mood(self):
        ebb = MoodEbb()
        self.assertEqual(ebb.protocol(), ebb.protocol())
        for mood in GENTLE_MOODS:
            self.assertIn(mood.label("zh"), ebb.protocol())
        self.assertIn("小雨没回消息不是委屈的理由", ebb.protocol(user="小雨"))
        self.assertIn("<mood>resolved</mood>", MoodEbb(lang="en").protocol())


class StorageTest(unittest.TestCase):
    def setUp(self):
        self.ebb = MoodEbb()

    def test_round_trip(self):
        s = self.ebb.settle(self.ebb.initial(T0), "guilty", T0)
        self.assertEqual(self.ebb.load(s.to_json()), s)
        self.assertEqual(self.ebb.load(s.to_dict()), s)
        self.assertEqual(json.loads(s.to_json())["mood"], "guilty")

    def test_garbage_falls_back_to_rest(self):
        for bad in (None, "", "{", "[]", {"mood": "jealous"}, {"mood": "warm", "intensity": "x",
                    "turns": 0, "last_interaction_at": 0, "last_tick_at": 0},
                    {"mood": "warm", "intensity": float("nan"), "turns": 0,
                     "last_interaction_at": 0, "last_tick_at": 0}):
            s = self.ebb.load(bad, T0)
            self.assertEqual((s.mood, s.intensity), ("calm", 40.0))

    def test_load_reapplies_cap(self):
        s = self.ebb.load({"mood": "hurt", "intensity": 95, "turns": 0,
                           "last_interaction_at": T0, "last_tick_at": T0})
        self.assertEqual(s.intensity, 60.0)


class CustomMoodsTest(unittest.TestCase):
    def test_own_set(self):
        moods = [
            Mood("sleepy", {"en": "sleepy"}, {"en": ("Yawning a bit.", "Very sleepy.")}),
            Mood("happy", {"en": "happy"}, {"en": ("Cheerful.", "Beaming.")}),
        ]
        ebb = MoodEbb(moods, lang="en")
        self.assertEqual(ebb.initial(T0).mood, "sleepy")
        s = ebb.settle(ebb.initial(T0), ebb.strip("yay <mood>happy</mood>")[1], T0)
        self.assertEqual(s.mood, "happy")
        self.assertEqual(ebb.settle(s, "resolved", T0).mood, "sleepy")
        self.assertEqual(ebb.load({"mood": "warm"}, T0).mood, "sleepy")

    def test_rejects_bad_config(self):
        with self.assertRaises(ValueError):
            MoodEbb([])
        with self.assertRaises(ValueError):
            MoodEbb(lang="fr")


if __name__ == "__main__":
    unittest.main()
