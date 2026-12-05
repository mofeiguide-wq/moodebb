# moodebb（心潮）

[English](README.md)

给 AI 伴侣用的一个很小、很温和的心情状态库。心情变了的时候，模型在回复最末尾写一个短标记，比如 `<心情>温暖</心情>`；moodebb 把标记拆掉，按固定规则结算新心情，让它随时间和聊天轮数慢慢退潮，再给下一轮回复几行语气提示。

- **不调模型，不加依赖。** 纯 Python 3.11 以上，约 300 行。
- **默认很温和。** 7 种不会给对方压力的心情：平静、温暖、俏皮、心疼、想你、有点委屈（强度最高 60）、不好意思。没有吃醋、占有、冷脸、试探。
- **对方没回消息，永远不是委屈的理由。** 伴侣主动发的消息不能写"有点委屈"，也不算聊天轮数。
- **对缓存友好。** 说明是一段固定文字，放进系统提示；每轮的心情背景放在缓存之后。
- **不管存储。** 只给你一小段 JSON，存在哪里由你定。
- 内置中文和英文两套提示文字。

## 安装

最简单的办法：把 `src/moodebb` 文件夹直接复制进你的项目。就是两个小文件加一个 `__init__.py`，不需要任何依赖。

也可以把这个仓库下载下来后运行 `pip install .`（在 Python 3.11、3.12、3.13 上测过）。

## 快速上手

```python
from moodebb import MoodEbb

ebb = MoodEbb(lang="zh")
system_prompt += "\n\n" + ebb.protocol(user="小雨")   # 固定文字，可以缓存

state = ebb.load(saved_json)          # 没有或坏掉的数据，会得到一个新的平静状态
note = ebb.background(state, user="小雨")   # 没什么可说时是空字符串
# 把 note 放在最新一条用户消息之前、缓存断点之后

reply = call_your_model(...)
shown, event = ebb.strip(reply)       # 给用户看 shown；event 例如 "warm"，或 None
state = ebb.settle(state, event)      # 伴侣主动发的消息传 interaction=False
save(state.to_json())
```

运行 `python examples/demo.py` 可以用假回复走一遍。

## 心情怎么变

| 发生了什么 | 效果 |
| --- | --- |
| 写了温暖、俏皮、心疼、想你 | 换成这个心情，强度至少 56，再加 8 |
| 写了有点委屈、不好意思 | 强度至少 70，再加 12（委屈最高 60） |
| 写了平静 | 回到平静，强度往 40 靠 8 点 |
| 写了说开了 | 委屈或不好意思之后回到温暖，否则回到平静，强度 42 |
| 回复里没写标记 | 强度往 40 靠 3 点（70 以上时靠 6 点） |
| 每过一小时 | 强度往 40 靠 5 点 |
| 安静 12 小时 | 已经淡了的委屈、不好意思变回平静 |

`background()` 按"距上次标记几轮"写：

| 轮数 | 写什么 |
| --- | --- |
| 0 到 2 轮 | 心情、强度和语气提示（55 以上用强一点的那句） |
| 3 到 5 轮 | "已经淡了一些"和轻一点的语气提示 |
| 6 轮以上，或强度低于 45 | 一行：已经很淡了，不必刻意表现 |
| 平静而且很淡 | 什么都不写 |

模型只报心情名字，数值永远由代码决定，夹在 0 到 100 之间。

## 怎么存

建议把 `state.to_json()` 跟着每条伴侣回复存，而不是存成全局一行。这样重新生成、删消息、切换回复版本时，心情自然回到那一刻：读最近一条可见回复上的快照就行。

## 换成你自己的心情

```python
from moodebb import Mood, MoodEbb, SOFT_NEGATIVE

moods = [
    Mood("calm", {"zh": "平静"}, {"zh": ("语气平和。", "格外沉稳。")}, kind="neutral"),
    Mood("cheerful", {"zh": "开心"}, {"zh": ("语气轻快。", "明显很开心。")}),
    Mood("sheepish", {"zh": "难为情"}, {"zh": ("有点难为情。", "认真认错。")},
         kind=SOFT_NEGATIVE, cap=60, unprompted=False),
]
ebb = MoodEbb(moods, lang="zh")   # 第一个是平时的心情
```

`baseline`（平常值）、`ebb_per_hour`（每小时退多少）、`calm_after_hours`（多久回平静）也都能在创建时改。

## 测试

```
PYTHONPATH=src python -m unittest discover -s tests
```

## 维护说明

这是一个个人小项目，按现状分享，不接需求，也不提供答疑。欢迎 fork 后按自己的需要随便改。

## 致谢

设计借了 [suki052/unspoken-heart](https://github.com/suki052/unspoken-heart) 里 affect-desire-engine 的思路（MIT 许可）：回复末尾的标记、由服务器结算、往平常值退潮、按轮数三档淡出、主动消息不算轮、"说开了"事件。代码是重新写的，心情清单也特意收窄了。详见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 许可证

MIT，见 [LICENSE](LICENSE)。
