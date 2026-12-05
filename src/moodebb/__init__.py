"""moodebb: a tiny, gentle mood state for AI companions.

Ideas adapted from affect-desire-engine in suki052/unspoken-heart (MIT).
"""
from .engine import MoodEbb, MoodState
from .moods import GENTLE_MOODS, NEUTRAL, POSITIVE, RESOLVED, SOFT_NEGATIVE, Mood

__all__ = [
    "MoodEbb", "MoodState", "Mood", "GENTLE_MOODS",
    "POSITIVE", "NEUTRAL", "SOFT_NEGATIVE", "RESOLVED",
]
__version__ = "0.1.0"
