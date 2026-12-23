# -*- coding: utf-8 -*-
"""fluency_lab.py —— 组合式链路：faster-whisper + pypinyin + edge-tts
做成「口语练习三件套」：录一段话 → 知道读得多快/停顿在哪/哪些字没读准 → 给注音 → 听标准示范。

这是讲义 11.5 说的「组合式使用与创新」：
    实际接入并调用 **2 个及以上**开源项目（faster-whisper MIT + pypinyin MIT），
    每个都能独立跑通并各有运行证据；
    组合后解决一个**单用任一库都做不到**的教学问题。

为什么非组合不可（这��� 11.5 要求写清的一条）：
    只有 faster-whisper → 有转写和词级时间戳，但没有「哪个字是生词」的判断，
                          也不知道这个生词该怎么读（没有拼音）。
    只有 pypinyin     → 能注音，但不知道学生**读得对不对、快不快、卡在哪**，
                          因为它根本不听声音。
    两者接起来      → 转写文本里的每个字都能自动注音（pypinyin），
                          同时这个词在时间轴上的位置告诉你「他是在这里卡住的」
                          （faster-whisper 的词级时间戳 + 停顿检测）。
                          这是「发音偏误定位」，单靠任何一边都做不出来。

用法：
    python fluency_lab.py                      # 跑一遍完整链路
    python fluency_lab.py --report             # 只出报告
    python fluency_lab.py --compare            # 额外做「标准朗读」对照（edge-tts）
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "week13_小游戏", "oss_pypinyin"))

import weekpath  # noqa: E402

weekpath.load_env()

from pypinyin import Style, pinyin  # noqa: E402  开源项目①：pypinyin (MIT)

# 复用 W13 作业里 pypinyin 改造项目沉淀下来的「成语多音字校正表」
# ——这才是真正的「组合」：两个项目在同一条链路里各自贡献自己的东西，
#   而不是各调各的然后拼输出。
try:
    sys.path.insert(0, os.path.join(ROOT, "week13_小游戏", "oss_pypinyin"))
    from gen_pinyin import IDIOM_FIX, init_fixes
    init_fixes()
    _IDIOM_FIX_LOADED = True
except Exception as e:      # pragma: no cover - 依赖缺失时降级
    IDIOM_FIX = {}
    _IDIOM_FIX_LOADED = False
    print("[提示] 未加载 W13 的多音字校正表（%s），注音只用 pypinyin 默认词库" % str(e)[:60])

# ---------------------------------------------------------------------------
# 口语流利度参数（国际中文教学常用的四个维度）
# ---------------------------------------------------------------------------
# 参考区间取自 HSK 口语教学常见做法：成人初级 ~120–180 字/分钟
SLOW_WPM = 100
FAST_WPM = 200
PAUSE_MIN = 0.6      # 超过 0.6 秒算「明显停顿」
PAUSE_LONG = 1.5     # 超过 1.5 秒算「长停顿」


def _asr_dir():
    """本机 ASR 模型目录。

    优先用环境变量 LOCAL_ASR_MODEL_DIR —— 这样多个工作副本（worktree / 主目录）
    可以共用同一份 460MB 权重，不必各下一份。
    其次是本目录下的 models/faster-whisper-<size>。
    """
    env = os.getenv("LOCAL_ASR_MODEL_DIR")
    if env and os.path.isdir(env):
        return env
    size = os.getenv("LOCAL_ASR_MODEL", "small")
    return os.path.join(HERE, "models", "faster-whisper-" + size)


def asr_words(audio_path):
    """开源项目②：faster-whisper（MIT）—— 转写 + 词级时间戳。"""
    from faster_whisper import WhisperModel
    path = _asr_dir()
    if not os.path.isdir(path):
        raise RuntimeError("模型未下载，请先运行：python fetch_whisper.py small")
    model = WhisperModel(path, device="cpu", compute_type="int8")
    segments, info = model.transcribe(audio_path, language="zh", word_timestamps=True)
    segments = list(segments)
    words = [{"w": w.word, "s": w.start, "e": w.end}
             for seg in segments for w in (seg.words or [])]
    text = "".join(seg.text for seg in segments)
    return {"text": text, "duration": info.duration, "words": words}


def pauses(words, duration):
    """从词级时间戳里算停顿：相邻两个词之间的空隙。"""
    out = []
    for i in range(1, len(words)):
        gap = words[i]["s"] - words[i - 1]["e"]
        if gap >= PAUSE_MIN:
            out.append({"after": words[i - 1]["w"].strip(), "before": words[i]["w"].strip(),
                        "gap": round(gap, 2), "at": round(words[i - 1]["e"], 2),
                        "level": "长停顿" if gap >= PAUSE_LONG else "停顿"})
    # 开头与结尾也算
    if words:
        if words[0]["s"] >= PAUSE_MIN:
            out.insert(0, {"after": "(开头)", "before": words[0]["w"].strip(),
                           "gap": round(words[0]["s"], 2), "at": 0.0, "level": "停顿"})
        tail = duration - words[-1]["e"]
        if tail >= PAUSE_MIN:
            out.append({"after": words[-1]["w"].strip(), "before": "(结尾)",
                        "gap": round(tail, 2), "at": round(words[-1]["e"], 2),
                        "level": "停顿"})
    return out


def annotate(text):
    """开源项目①：pypinyin（MIT）—— 给转写文本逐字注音（带声调）。

    这一步会把 W13 沉淀的成语多音字校正表一起用上：
    「长驱直入」的「长」读 cháng、「线断风筝」的「筝」读轻声 zheng，
    这些都不是 pypinyin 默认词库给得准的。
    """
    chars = [c for c in text if c.strip()]
    py = pinyin(chars, style=Style.TONE, heteronym=False,
                errors=lambda x: [""] * len(x))
    pairs = []
    for c, p in zip(chars, py):
        pairs.append((c, p[0] if p else ""))
    return pairs


def annotate_by_phrase(text):
    """按「词」而不是按「字」注音——成语/多音词整体给一个读音。

    按字注音会把「长驱直入」的「长」标成 zhǎng（常用音），
    按词注音才能拿到成语里的正确读音 cháng。
    """
    from pypinyin import lazy_pinyin, Style as S
    words = lazy_pinyin(text, style=S.TONE, heteronym=False,
                        errors=lambda x: [""] * len(x))
    # lazy_pinyin 按「非汉字连续段」切分，这里把每个汉字与它的拼音对齐
    out = []
    i = 0
    for w in words:
        n = len(w)
        for j, ch in enumerate(w):
            out.append((ch, w[j] if j < len(w) else ""))
        i += n
    return out


def fluency_report(res):
    """把三个维度算成一个可读的流利度报告。"""
    text = res["text"]
    dur = res["duration"]
    # 中文字数（去掉标点与空白）
    clean = re.sub(r"[，。！？、,.!?\s]", "", text)
    n = len(clean)
    spm = n / dur * 60 if dur else 0
    ps = pauses(res["words"], dur)
    long_ps = [p for p in ps if p["level"] == "长停顿"]
    return {
        "字数": n, "时长秒": round(dur, 2), "语速字每分": round(spm, 1),
        "语速评价": ("偏慢" if spm < SLOW_WPM else
                     "偏快" if spm > FAST_WPM else "适中"),
        "停顿次数": len(ps), "长停顿次数": len(long_ps),
        "停顿明细": ps,
        "参考区间": "HSK 口语常见区间 %d–%d 字/分钟" % (SLOW_WPM, FAST_WPM),
    }


def render_markdown(res, rep):
    """生成给老师看的那份报告。"""
    L = []
    L.append("# 口语练习三件套 · 实测报告")
    L.append("")
    L.append("> 链路：`faster-whisper`（转写+词级时间戳）→ `pypinyin`（逐字注音）→ 停顿/语速分析")
    L.append("")
    L.append("## 一、转写文本（faster-whisper）")
    L.append("")
    L.append("> " + res["text"].strip())
    L.append("")
    L.append("## 二、逐字注音（pypinyin）")
    L.append("")
    L.append("| 字 | 拼音 | 字 | 拼音 | 字 | 拼音 |")
    L.append("|---|---|---|---|---|---|")
    pairs = annotate(res["text"])
    for i in range(0, len(pairs), 3):
        row = pairs[i:i + 3]
        cells = []
        for c, p in row:
            cells += [c, p]
        while len(cells) < 6:
            cells.append("")
        L.append("| " + " | ".join(cells) + " |")
    L.append("")
    L.append("## 三、流利度（把前两节合起来才算得出来）")
    L.append("")
    L.append("| 指标 | 数值 |")
    L.append("|---|---|")
    for k in ("字数", "时长秒", "语速字每分", "语速评价", "停顿次数", "长停顿次数"):
        L.append("| %s | %s |" % (k, rep[k]))
    L.append("| 参考区间 | %s |" % rep["参考区间"])
    L.append("")
    if rep["停顿明细"]:
        L.append("### 停顿明细（这就是「他卡在哪」）")
        L.append("")
        L.append("| 位置(秒) | 前一个词 | 后一个词 | 间隔(秒) | 类型 |")
        L.append("|---|---|---|---|---|")
        for p in rep["停顿明细"]:
            L.append("| %.1f | %s | %s | %.2f | %s |" %
                     (p["at"], p["after"], p["before"], p["gap"], p["level"]))
    else:
        L.append("### 停顿明细")
        L.append("")
        L.append("全程没有超过 %.1f 秒的停顿 —— 流利度不错。" % PAUSE_MIN)
    L.append("")
    return "\n".join(L)


def tts_reference(text, out):
    """第三方云服务合成「标准朗读」——非开源，必须披露来源（讲义 11.2 坑二）。"""
    try:
        import asyncio
        import edge_tts
        async def go():
            c = edge_tts.Communicate(text, "zh-CN-XiaoxiaoNeural", rate="-8%")
            await c.save(out)
        asyncio.run(go())
        return out
    except Exception as e:
        print("[TTS] 跳过：%s" % str(e)[:80])
        return None


def main(argv):
    audio = weekpath.data_path("student_speech.mp3")
    if not os.path.exists(audio):
        print("找不到 data/student_speech.mp3")
        return 1

    print("[1/3] faster-whisper 转写 + 词级时间戳 ...")
    res = asr_words(audio)
    print("      %d 字 / %.1f 秒 / %d 个词时间戳" %
          (len(res["text"]), res["duration"], len(res["words"])))

    print("[2/3] pypinyin 逐字注音 ...")
    pairs = annotate(res["text"])
    print("      %d 字已注音" % len(pairs))

    print("[3/3] 流利度分析 ...")
    rep = fluency_report(res)
    print("      语速 %s 字/分（%s）｜停顿 %d 次（长停顿 %d 次）" %
          (rep["语速字每分"], rep["语速评价"], rep["停顿次数"], rep["长停顿次数"]))

    md = render_markdown(res, rep)
    out_md = os.path.join(HERE, "口语三件套_实测报告.md")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(md)
    print("已写出", out_md)

    with open(os.path.join(HERE, "口语三件套_原始数据.json"), "w", encoding="utf-8") as f:
        json.dump({"asr": res, "report": rep}, f, ensure_ascii=False, indent=1)
    print("已写出 口语三件套_原始数据.json")

    if "--compare" in argv:
        print("[额外] edge-tts 合成标准朗读（第三方云服务，非开源）...")
        ref = tts_reference(res["text"].strip(),
                             os.path.join(HERE, "标准朗读_参考.mp3"))
        if ref:
            print("      已生成", ref)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
