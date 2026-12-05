"""Walk through a short day with no model: fake replies, real mood state."""
from moodebb import MoodEbb

HOUR = 3600
ebb = MoodEbb(lang="zh")
t = 1_800_000_000
state = ebb.initial(t)

print("== 放进系统提示的固定说明 ==")
print(ebb.protocol(user="小雨"), "\n")

fake_replies = [
    "今天加班到这么晚，先喝口热水再说。\n<心情>心疼</心情>",
    "嗯，我在呢。",
    "哈哈哈你这个比喻太好笑了\n<心情>俏皮</心情>",
]
for reply in fake_replies:
    t += 60
    shown, event = ebb.strip(reply)
    state = ebb.settle(state, event, t)
    print(f"用户看到：{shown!r}  标记：{event}  -> {state.mood} {state.intensity:.0f}")

print("\n== 下一轮放进当前消息前的背景 ==")
print(ebb.background(state, t, user="小雨") or "（平静，不写）")

t += 5 * HOUR
print("\n== 五小时后 ==")
print(ebb.background(state, t, user="小雨") or "（平静，不写）")

print("\n== 存进数据库的一小段 JSON ==")
print(state.to_json())
