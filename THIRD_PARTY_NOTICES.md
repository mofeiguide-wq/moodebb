# Third-party notices

moodebb is written from scratch, but its design adapts ideas from
**affect-desire-engine**, part of
[suki052/unspoken-heart](https://github.com/suki052/unspoken-heart)
(read at commit f43d100, 2026-11-30): a single trailing marker the model may add
when its mood changes, server-side settling with clamped numbers, intensity
that ebbs toward a baseline over time (5 points an hour toward 40), a soft
negative mood turning calm after 12 quiet hours, three tiers of fading by
turns since the last marker, unprompted messages not counting as turns, a
"resolved" event, and keeping the per-turn mood note out of the cached prompt.
Several of those numbers are reused. Its license follows.

---

MIT License

Copyright (c) 2026 Affect Desire Engine contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

