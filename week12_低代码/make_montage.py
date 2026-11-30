# -*- coding: utf-8 -*-
"""make_montage.py —— 把扣子「预览与调试」面板的三张截图拼成一张证据图。

三张截图分别停在「优点」「问题」「修改建议」三段，我把右侧预览面板裁下来纵向拼接，
再在最上面加一行说明（机器人名 + 挂着的知识库），这样一张图就能看全三段反馈。

用法：python make_montage.py <图1> <图2> <图3> <输出png>
"""
import sys

from PIL import Image, ImageDraw, ImageFont

# 预览面板里正文文字的区域（原图 1358 宽；避开右下角吉祥物与输入框）
PANEL_BOX = (948, 118, 1298, 478)


def crop_panel(path):
    im = Image.open(path)
    return im.crop(PANEL_BOX)


def main(argv):
    if len(argv) < 5:
        print("用法：python make_montage.py <图1> <图2> <图3> <输出png>")
        return 1
    out = argv[4]
    panels = [crop_panel(p) for p in argv[1:4]]
    w = max(p.width for p in panels)
    head = 46
    h = head + sum(p.height for p in panels) + 6 * len(panels)
    canvas = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16)
    except Exception:
        font = ImageFont.load_default()
    d.rectangle([0, 0, w, head], fill=(250, 250, 250))
    d.text((10, 12), "扣子 · 国际中文教学助教　｜　知识库：HSK学科知识库（《等级标准》节选 + 《愚公移山》课文）"
              "　｜　预览与调试", fill=(30, 30, 30), font=font)
    y = head
    for p in panels:
        canvas.paste(p, (0, y))
        y += p.height + 6
    # 放大 1.5 倍，便于在仓库里阅读
    canvas = canvas.resize((int(canvas.width * 1.5), int(canvas.height * 1.5)),
                           Image.LANCZOS)
    canvas.save(out)
    print("已生成 %s（%dx%d）" % (out, canvas.width, canvas.height))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
