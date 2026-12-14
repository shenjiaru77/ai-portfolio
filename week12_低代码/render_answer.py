# -*- coding: utf-8 -*-
"""render_answer.py —— 把一次真实运行的输出渲染成「对话留档图」。

用途：证据图要和 `coze_trial.png` 同一个观感（机器人名 + 提问 + 回答），
这样老师一眼能看出「这是同一个智能体的输出」，而不是一段没有上下文的文字。

用法：python render_answer.py <输出txt> <输出png> [标题]
（输出txt 里先问后答，用一行 '---' 或空行分隔两段）
"""
import os
import sys


def render(text, title, out_png, width=1180):
    from PIL import Image, ImageDraw, ImageFont
    lines = [title, ""]
    for raw in text.splitlines():
        lines.append(raw.rstrip())
    while lines and not lines[-1]:
        lines.pop()
    lh, fs, pad = 22, 15, 16
    h = pad * 2 + lh * len(lines)
    img = Image.new("RGB", (width, h), (12, 12, 12))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", fs)
    except Exception:
        font = ImageFont.load_default()
    for i, line in enumerate(lines):
        color = (235, 235, 235)
        s = line.strip()
        if s.startswith("### "):
            color = (120, 200, 255)
        elif s.startswith("情绪："):
            color = (120, 230, 140)
        elif "需教师复核" in s or "【需教师复核】" in s:
            color = (255, 210, 120)
        elif s.startswith("自检："):
            color = (150, 150, 150)
        d.text((pad, pad + i * lh), line[:72], fill=color, font=font)
    img.save(out_png)
    return out_png


def main(argv):
    if len(argv) < 3:
        print("用法：python render_answer.py <输出txt> <输出png> [标题]")
        return 1
    src, dst = argv[1], argv[2]
    title = argv[3] if len(argv) > 3 else "助手输出"
    with open(src, encoding="utf-8") as f:
        text = f.read()
    print("已生成 %s（%s）" % (render(text, title, dst), src))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
