# -*- coding: utf-8 -*-
"""multimodal.py —— W14 多模态接入：给助手接上「眼睛」和「耳朵」。

讲义第四节的骨架（教师机演示版）用的是通义千问：
    图像理解 → qwen4-max        （OpenAI 兼容端点）
    语音转写 → qwen-audio-3.0-asr-flash （DashScope 协议）
    语音合成 → qwen-audio-3.0-tts-plus
但讲义第五节说得很清楚：**密钥、平台、套餐全部由我自己选**，
「用别的平台，就改变量名与 base_url——这两处都是可改的」。

我这个版本做了一件讲义鼓励的事：**同一套调用接口，两条可切换的链路**。

    链路 A（云端）：  OpenAI 兼容端点 + 一把 key
                     → 图像用 qwen4-max / qwen-vl-max 之类
                     → 语音用该平台的 ASR 接口
    链路 B（本机）：  不联网、不上传素材、零密钥
                     → 图像用本地 Ollama 的视觉模型（qwen2.5vl）
                     → 语音用本地 faster-whisper（MIT）
    链路 C（合成）：  edge-tts 调微软 Edge 云端语音（**非开源，必须披露**）

为什么要两条链路（讲义 11.1 的原话）：
    「课堂演示走云端链路（延迟稳定、课堂可控），而开源项目这条线是本机离线链路。
      两者不是替代关系——云端负责『课堂上一定跑得通』，本机负责『断网、隐私、长期可用』。」

素材纪律（讲义第八节）：
    本目录的 data/pic1.jpg 是我自绘的，data/student_speech.mp3 是合成的，
    两者都不含真实学生信息；上传第三方前一律先问「这段素材里有真实的人吗」。

用法：
    python multimodal.py              # 图像 + 语音各跑一次（默认自动选可用链路）
    python multimodal.py --cloud      # 强制云端
    python multimodal.py --local      # 强制本机
    python multimodal.py --image-only
    python multimodal.py --speech-only
"""
import base64
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import weekpath  # noqa: E402  数据路径 + 加载 .env

weekpath.load_env()

# ---------------------------------------------------------------------------
# 密钥读取：讲义说「.env / 进程环境变量 / Windows 用户环境变量三级兜底」
# 骨架默认的变量名是 QWEN_API_KEY；我用别的平台就改这里（第一处可改点）
# ---------------------------------------------------------------------------
KEY_NAMES = ("QWEN_API_KEY", "DASHSCOPE_API_KEY", "OPENAI_API_KEY")


def get_key():
    """按优先级找一把可用的 key：进程环境变量 → .env → Windows 用户环境变量。"""
    for name in KEY_NAMES:
        v = os.getenv(name)
        if v and v.strip():
            return name, v.strip()
    return None, None


def cloud_base_url():
    """第二处可改点：base_url。默认用 OpenAI 兼容端点。"""
    return (os.getenv("VISION_BASE_URL")
            or "https://dashscope.aliyuncs.com/compatible-mode/v1").rstrip("/")


def cloud_model():
    return os.getenv("VISION_MODEL") or "qwen4-max"


# ---------------------------------------------------------------------------
# 图像理解
# ---------------------------------------------------------------------------
VL_PROMPT = ("基于这张图出一道国际中文「看图写话」练习题，并附 3 条评分要点。\n"
             "严格按下面格式输出：\n"
             "【题目】一句话描述这幅图，要求学生用 5–6 句话写。\n"
             "【提示】2 个可用的生词或语法点（注明 HSK 等级）。\n"
             "【评分要点】3 条，每条一行，写清「做到什么程度算好」。")


def _b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def image_to_exercise(image_path, mode="auto"):
    """看图 → 出「看图写话」题 + 3 条评分要点。

    两条链路的调用形态完全一样（base64 + image_url），
    只有 endpoint 和 model 不同——这正是讲义说的「换成你自己平台上的视觉模型，
    提示词写法不变」。
    """
    if mode == "local" or (mode == "auto" and not _cloud_ready()):
        return _image_local(image_path)
    try:
        return _image_cloud(image_path)
    except Exception as e:
        print("[图像] 云端失败（%s），自动切到本机链路" % str(e)[:120])
        return _image_local(image_path)


def _cloud_ready():
    name, key = get_key()
    return bool(key) and os.getenv("FORCE_LOCAL") != "1"


def _image_cloud(image_path):
    import openai
    name, key = get_key()
    client = openai.OpenAI(base_url=cloud_base_url(), api_key=key)
    img = _b64(image_path)
    r = client.chat.completions.create(
        model=cloud_model(),
        messages=[{"role": "user", "content": [
            {"type": "text", "text": VL_PROMPT},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,%s" % img}},
        ]}],
    )
    return r.choices[0].message.content


def _image_local(image_path):
    """本机链路：Ollama 的 OpenAI 兼容端点跑视觉模型。"""
    import openai
    base = os.getenv("LOCAL_VL_BASE_URL", "http://localhost:11434/v1")
    model = os.getenv("LOCAL_VL_MODEL", "qwen2.5vl:3b")
    client = openai.OpenAI(base_url=base, api_key="ollama-local")
    img = _b64(image_path)
    r = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": [
            {"type": "text", "text": VL_PROMPT},
            {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64,%s" % img}},
        ]}],
    )
    return r.choices[0].message.content


# ---------------------------------------------------------------------------
# 语音转写
# ---------------------------------------------------------------------------
def speech_to_text(audio_path, mode="auto", with_timestamps=False):
    """录音 → 文本（可选带词级时间戳）。

    with_timestamps=True 时走本机 faster-whisper（词级时间戳是它的独有能力，
    讲义 11.1 点名的改造切入点），用来算语速与停顿。
    """
    if mode == "local" or with_timestamps or (mode == "auto" and not _cloud_ready()):
        return _speech_local(audio_path, with_timestamps)
    try:
        return _speech_cloud(audio_path)
    except Exception as e:
        print("[语音] 云端失败（%s），自动切到本机链路" % str(e)[:120])
        return _speech_local(audio_path, with_timestamps)


def _speech_cloud(audio_path):
    import openai
    name, key = get_key()
    client = openai.OpenAI(base_url=cloud_base_url(), api_key=key)
    with open(audio_path, "rb") as f:
        r = client.audio.transcriptions.create(
            model=os.getenv("ASR_MODEL") or "qwen3-asr-flash",
            file=f,
        )
    return r.text


def _local_asr_path():
    """本机 faster-whisper 模型目录（先跑 fetch_whisper.py 下载）。

    环境变量 LOCAL_ASR_MODEL_DIR 可指定共用目录（多个工作副本共用一份 460MB 权重）。
    """
    here = os.path.dirname(os.path.abspath(__file__))
    env = os.getenv("LOCAL_ASR_MODEL_DIR")
    if env and os.path.isdir(env):
        return env
    size = os.getenv("LOCAL_ASR_MODEL", "small")
    return os.path.join(here, "models", "faster-whisper-" + size)


def _speech_local(audio_path, with_timestamps=False):
    """本机链路：faster-whisper（MIT）。

    首次运行需要先下载模型：python fetch_whisper.py small
    """
    from faster_whisper import WhisperModel
    path = _local_asr_path()
    if not os.path.isdir(path):
        raise RuntimeError("本机 ASR 模型未下载，请先运行：python fetch_whisper.py small")
    model = WhisperModel(path, device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio_path, language="zh",
                                       word_timestamps=with_timestamps)
    segments = list(segments)
    text = "".join(s.text for s in segments)
    if not with_timestamps:
        return text
    return {"text": text, "duration": info.duration,
            "words": [{"w": w.word, "s": w.start, "e": w.end} for s in segments
                      for w in (s.words or [])]}


# ---------------------------------------------------------------------------
# 口语点评（接 W6 的双引擎 llm.py）
# ---------------------------------------------------------------------------
def fluency_review(text):
    """把转写文本交给 W6 的 LLM 做流利度点评（本地优先，云端不可用时也不至于崩）。"""
    try:
        sys.path.insert(0, os.path.join(ROOT, "week06_双引擎"))
        from llm import LLM
        prompt = ("请按口语流利度框架点评这段转写文本：\n%s\n\n"
                  "请给出：①流利度评分（1–5）②3 个具体问题（指出是哪个词/哪个停顿）"
                  "③2 条改进建议。分数若涉及水平判定，请标注【需教师复核】。" % text)
        return LLM().ask(prompt, prefer="local", max_tokens=600)
    except Exception as e:
        return "[点评不可用：%s]\n转写原文：%s" % (str(e)[:120], text)


def main(argv):
    mode = "auto"
    if "--cloud" in argv:
        mode = "cloud"
    elif "--local" in argv:
        mode = "local"
    pic = weekpath.data_path("pic1.jpg")
    audio = weekpath.data_path("student_speech.mp3")

    name, key = get_key()
    print("=" * 66)
    print(" W14 多模态接入 · 链路=%s ｜ 密钥=%s" % (mode, name or "无（走本机链路）"))
    print("=" * 66)

    if "--speech-only" not in argv:
        if os.path.exists(pic):
            print("\n【看图写话】\n" + image_to_exercise(pic, mode))
        else:
            print("跳过图像：未找到 data/pic1.jpg（自行放入一张教学图片即可）")

    if "--image-only" not in argv:
        if os.path.exists(audio):
            text = speech_to_text(audio, mode)
            print("\n【转写文本】\n" + text)
            print("\n【口语点评】\n" + fluency_review(text))
        else:
            print("跳过语音：未找到 data/student_speech.mp3")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
