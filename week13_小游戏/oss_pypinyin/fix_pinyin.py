# -*- coding: utf-8 -*-
"""fix_pinyin.py —— 把 pypinyin 核出的注音错误修回游戏词库。

这 3 条是 `gen_pinyin.py` 逐条比对后发现的**我自己手写错的**：
    强词夺理   qiáng -> qiǎng （「强」此处义为勉强，读三声）
    散兵游勇   sàn   -> sǎn   （「散兵」指溃散的兵，读三声）
    废寝忘食   qīn   -> qǐn   （「寝」只有 qǐn 一个音）
"""
import io
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(os.path.dirname(HERE), "subject_game.html")

FIXES = [
    ('w:"强词夺理", py:"qiáng cí duó lǐ"', 'w:"强词夺理", py:"qiǎng cí duó lǐ"'),
    ('w:"散兵游勇", py:"sàn bīng yóu yǒng"', 'w:"散兵游勇", py:"sǎn bīng yóu yǒng"'),
    ('w:"废寝忘食", py:"fèi qīn wàng shí"', 'w:"废寝忘食", py:"fèi qǐn wàng shí"'),
]

with io.open(GAME, encoding="utf-8") as f:
    text = f.read()

for old, new in FIXES:
    if old in text:
        text = text.replace(old, new)
        print("已修正：%s" % old.split(",")[0][2:].strip('"'))
    else:
        print("未找到：%s" % old.split(",")[0][2:].strip('"'))

with io.open(GAME, "w", encoding="utf-8") as f:
    f.write(text)
print("写回", GAME)
