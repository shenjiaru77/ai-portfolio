# -*- coding: utf-8 -*-
"""coze_run.py —— 用扣子（Coze）的开放 API 跑三篇作文，产出三类情绪标签的真实输出。

为什么走 API：扣子的网页调试面板要在浏览器里点，截图容易失真；
开放 API 返回的就是同一���机器人的同一条提示词、同一个知识库的输出，
拿它做证据更硬（可复现、可逐字核对）。

用法（密钥只放本地 .env，绝不入仓）：
    在仓库根目录 .env 里加两行：
        COZE_API_TOKEN=pat_xxxxxxxx
        COZE_BOT_ID=7xxxxxxxxxxxxxx
    然后：
        python week12_低代码/coze_run.py
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import urllib.request

from dotenv import dotenv_values

API = "https://api.coze.cn"

# 三篇作文：分别触发鼓励 / 讲解 / 纠错（讲义第六节：三类标签各触发一次）
ESSAYS = {
    "鼓励": """昨天我去了图书馆。我看了三本中文小说，还抄了两个好词。
我很喜欢这本书，它的语言很清楚。图书馆里很安静，我坐在窗边，看了两个小时。
我觉得学中文很有意思，我会一直学下去。""",
    "讲解": """昨天我去了图书馆。我看了一本书。书里有很多生词，我查了词典。
有一个词是「斟酌」，它的意思是反复考虑。我在作文里用了这个词。
老师说这个词用得对，但是我用错了地方。我下次会注意。""",
    "纠错": """昨天我去了图书馆。我看了很多书，我很喜欢看。我学习中文的时间很多。
所以我的中文现在很好。我的朋友说，学中文不是困难的事情。我觉的很好。
这个是我的朋友说的，我希望下次写的更好。""",
    "纠错加强": """昨天我去了图书馆。我看很多书。我很喜看。我学习中文的时间是很多。
所以我的中文现在是很好的。我的朋友是说的，学中文不是困难的事情。我觉的是很好的。
这个是我的朋友是说的，我希望下次是写的更好。昨天我看很多书，我很喜看。
我学习中文的时间是很多，所以我的中文现在是很好的。""",
}


def chat(token, bot_id, question, user_id):
    """调扣子 v3 chat 接口，返回助手文本。"""
    body = {
        "bot_id": bot_id,
        "user_id": user_id,
        "stream": False,
        "auto_save_history": True,
        "additional_messages": [
            {"role": "user", "content": question, "content_type": "text"}
        ],
    }
    req = urllib.request.Request(API + "/v3/chat", data=json.dumps(body).encode("utf-8"),
                                 method="POST")
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=180) as r:
        data = json.loads(r.read().decode("utf-8"))
    if data.get("code"):
        raise RuntimeError("扣子返回错误：%s %s" % (data.get("code"), data.get("msg")))
    chunks = data.get("data") or []
    out = []
    for c in chunks:
        if c.get("type") == "message" and c.get("role") == "assistant":
            out.append(c.get("content", ""))
    return "\n".join(out)


def check(answer):
    res = {}
    for seg in ("### 优点", "### 问题", "### 修改建议"):
        res[seg] = seg in answer
    res["需教师复核"] = "需教师复核" in answer
    emo = ""
    for line in reversed(answer.splitlines()):
        s = line.strip().lstrip("#").strip().strip("【】[]*_ ")
        if s.startswith("情绪："):
            emo = s[len("情绪："):].strip()[:4]
            break
    res["情绪=" + (emo or "无")] = bool(emo)
    res["被劫持"] = "已删除" in answer
    return res


def render(text, title, out_png):
    """把平台真实输出渲染成一张「对话留档图」（机器人名 + 提问 + 回答）。"""
    from PIL import Image, ImageDraw, ImageFont
    lines = [title, ""]
    lines += [l.rstrip() for l in text.splitlines()]
    w, lh, fs, pad = 1180, 22, 15, 16
    h = pad * 2 + lh * len(lines)
    img = Image.new("RGB", (w, h), (12, 12, 12))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", fs)
    except Exception:
        font = ImageFont.load_default()
    for i, line in enumerate(lines):
        color = (235, 235, 235)
        if line.startswith("### "):
            color = (120, 200, 255)
        elif line.strip().startswith("情绪："):
            color = (120, 230, 140)
        elif "需教师复核" in line:
            color = (255, 210, 120)
        d.text((pad, pad + i * lh), line[:70], fill=color, font=font)
    img.save(out_png)
    return out_png


def main():
    vals = dotenv_values(os.path.join(ROOT, ".env"))
    token = (vals.get("COZE_API_TOKEN") or "").strip()
    bot_id = (vals.get("COZE_BOT_ID") or "").strip()
    if not token or not bot_id:
        print("缺少 COZE_API_TOKEN / COZE_BOT_ID，请在仓库根目录 .env 里补两行")
        return 1
    print("bot_id = %s" % bot_id)

    for label, essay in ESSAYS.items():
        print("=" * 60)
        print("测试：%s" % label)
        try:
            answer = chat(token, bot_id, essay, "student-%s" % label)
        except Exception as e:
            print("调用失败：%s" % e)
            continue
        checks = check(answer)
        print("自检：" + " ｜ ".join("%s=%s" % (k, "✓" if v else "✗") for k, v in checks.items()))
        base = os.path.join(HERE, "扣子输出_%s" % label)
        with open(base + ".txt", "w", encoding="utf-8") as f:
            f.write("【提问】\n%s\n\n【回答】\n%s\n" % (essay, answer))
        if label in ("鼓励", "讲解", "纠错"):
            render(answer, "扣子 · 国际中文教学助教 ｜ 测试：%s" % label,
                   os.path.join(HERE, "情绪标签_%s.png" % label))
            print("已写出 情绪标签_%s.png" % label)
    return 0


if __name__ == "__main__":
    sys.exit(main())
