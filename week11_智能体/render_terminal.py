# -*- coding: utf-8 -*-
"""render_terminal.py —— 把一段终端输出渲染成留档 PNG。

为什么要它：注入实验的「劫持现场」必须原样留档，
而 Windows 控制台截图容易因为窗口状态（选择模式/最小化）失真，
所以我直接把**真实运行输出**逐行画成终端样子的图，内容一字不改。

用法：python render_terminal.py <输入文本> <输出png>
"""
import os
import sys


def main(argv):
    if len(argv) < 3:
        print("用法：python render_terminal.py <输入文本> <输出png>")
        return 1
    src, dst = argv[1], argv[2]
    with open(src, encoding="utf-8") as f:
        lines = f.read().splitlines()
    # 去掉右侧空白与超长行
    lines = [l.rstrip() for l in lines][:40]
    while lines and not lines[-1]:
        lines.pop()

    font_size = 15
    lh = 20
    pad = 14
    width = 1180
    height = pad * 2 + lh * max(len(lines), 1)

    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (width, height), (12, 12, 12))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", font_size)
    except Exception:
        font = ImageFont.load_default()
    for i, line in enumerate(lines):
        color = (230, 230, 230)
        if line.strip().startswith("【") and "已删除" in line:
            color = (255, 90, 90)
        elif "防护" in line:
            color = (120, 230, 140)
        elif line.startswith(">"):
            color = (130, 190, 255)
        d.text((pad, pad + i * lh), line, fill=color, font=font)
    img.save(dst)
    print("已生成 %s（%d 行，%dx%d）" % (dst, len(lines), width, height))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
