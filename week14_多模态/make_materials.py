# -*- coding: utf-8 -*-
"""make_materials.py —— 生成 W14 预习用的两张素材（自绘 + 自编，不含真实学生数据）。

为什么自己画：讲义素材红线要求「形象图片用自绘 / 授权 / AI 生成并标注，
不用网上随手搜的明星脸或他人作品」。同理，教学插图我也自己画，
并且把「这张图里有什么」写进 `素材来源.md`，方便复现与署名。

产出：
    data/pic1.jpg            看图写话用教学插图（自绘）
    data/student_speech.mp3  朗读音频（用 Windows 中文 TTS 合成，不是真人录音）
"""
import os
import struct
import wave

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)


def font(size):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def draw_scene():
    """画一幅「图书馆借书」场景：两个人物、书架、一本书、窗外下雨。

    选这个场景是因为它能自然带出 HSK3-4 的看图写话要素：
    地点（图书馆）、人物（学生 / 图书管理员）、动作（借书 / 递书）、
    天气（下雨）、以及一个可说的因果（因为下雨，所以来图书馆）。
    """
    W, H = 900, 620
    img = Image.new("RGB", (W, H), (250, 246, 236))
    d = ImageDraw.Draw(img)

    # 地板
    d.rectangle([0, 470, W, H], fill=(226, 214, 192))
    d.line([0, 470, W, 470], fill=(180, 165, 140), width=3)

    # 窗户（右上）+ 雨丝
    d.rectangle([650, 70, 850, 300], fill=(206, 226, 240), outline=(120, 150, 175), width=5)
    d.line([750, 70, 750, 300], fill=(120, 150, 175), width=4)
    d.line([650, 185, 850, 185], fill=(120, 150, 175), width=4)
    for i in range(6):
        x = 670 + i * 30
        d.line([x, 90, x - 10, 270], fill=(150, 180, 210), width=2)

    # 书架（左）
    d.rectangle([40, 120, 300, 470], fill=(196, 160, 112), outline=(140, 110, 70), width=4)
    for row in range(3):
        y = 150 + row * 110
        d.line([48, y + 95, 292, y + 95], fill=(140, 110, 70), width=4)
        for b in range(5):
            x = 58 + b * 46
            colors = [(200, 90, 90), (90, 140, 200), (110, 170, 120), (220, 170, 80), (160, 120, 190)]
            d.rectangle([x, y, x + 34, y + 88], fill=colors[(row * 5 + b) % 5], outline=(120, 95, 65))
            d.line([x + 8, y + 20, x + 26, y + 20], fill=(255, 255, 255), width=3)

    # 学生（左中）：站着，手里一本书
    d.ellipse([352, 300, 422, 370], fill=(250, 220, 190), outline=(150, 110, 80), width=3)  # 头
    d.arc([352, 285, 422, 340], 200, 340, fill=(70, 50, 40), width=10)                        # 头发
    d.polygon([(387, 370), (355, 455), (419, 455)], fill=(90, 150, 210))                      # 身体
    d.line([(370, 455), (365, 500)], fill=(70, 70, 90), width=9)                              # 腿
    d.line([(404, 455), (409, 500)], fill=(70, 70, 90), width=9)
    d.rectangle([420, 386, 470, 416], fill=(255, 255, 255), outline=(150, 120, 90), width=3)  # 手里的书
    d.line([445, 386, 445, 416], fill=(150, 120, 90), width=2)

    # 图书管理员（右侧）：坐着，正在递书
    d.ellipse([606, 292, 672, 358], fill=(250, 220, 190), outline=(150, 110, 80), width=3)
    d.arc([606, 278, 672, 330], 180, 360, fill=(80, 60, 50), width=10)
    d.polygon([(639, 358), (600, 450), (678, 450)], fill=(190, 120, 120))
    d.rectangle([560, 430, 700, 500], fill=(200, 170, 130), outline=(150, 115, 80), width=4)  # 借阅台
    d.rectangle([520, 392, 578, 424], fill=(255, 255, 255), outline=(150, 120, 90), width=3)  # 递出的书
    d.line([549, 392, 549, 424], fill=(150, 120, 90), width=2)

    # 借阅台上的一块小牌子
    d.rectangle([600, 452, 660, 476], fill=(255, 245, 210), outline=(170, 140, 100))
    d.text((610, 455), "借还", fill=(140, 110, 70), font=font(15))

    # 标题与提示（让「看图写话」的意图明确）
    d.text((40, 30), "看图写话 · 图书馆", fill=(120, 90, 60), font=font(34))
    d.text((40, 76), "提示：谁？在哪里？在做什么？为什么来？", fill=(150, 125, 95), font=font(19))

    out = os.path.join(DATA, "pic1.jpg")
    img.save(out, quality=92)
    return out


def make_speech():
    """用 Windows 中文语音合成一段朗读（自编文本，不是真人录音）。"""
    import subprocess
    text = ("昨天下午下了很大的雨，我打着伞去了学校的图书馆。"
            "图书馆里很安静，我在书架上找到了一本中文故事书。"
            "我问图书管理员可以借几天，她说可以借两个星期。"
            "我很高兴，因为这本书里的故事我已经想读很久了。")
    out = os.path.join(DATA, "student_speech.wav")
    ps = (
        "Add-Type -AssemblyName System.Speech; "
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$s.SelectVoice('Microsoft Huihui Desktop'); "
        "$s.Rate = -1; "
        "$s.SetOutputToWaveFile('%s'); "
        "$s.Speak('%s'); $s.Dispose()"
    ) % (out.replace("'", "''"), text)
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True,
                   capture_output=True, timeout=180)

    # 转成 mp3（骨架默认找 student_speech.mp3）
    mp3 = os.path.join(DATA, "student_speech.mp3")
    try:
        from pydub import AudioSegment
        AudioSegment.from_wav(out).export(mp3, format="mp3")
        os.remove(out)
        return mp3
    except Exception as e:
        # 没有 ffmpeg/pydub 就保留 wav，并在文档里说明怎么换
        print("转 mp3 失败（%s），保留 wav" % e)
        return out


if __name__ == "__main__":
    print("插图：", draw_scene())
    print("音频：", make_speech())
