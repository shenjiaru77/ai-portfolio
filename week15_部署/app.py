# -*- coding: utf-8 -*-
"""Capstone v2.0 —— 学科教学智能助手「华文小助手」的启动壳。

基于期末配套附件的骨架 `week15_部署/app.py` 改造（骨架原版是「备课 Agent」单页），
按讲义第三节「五步在课前做完」的思路装入我的能力：

    第 1 步 跑通壳      —— 保留骨架的「课文名 → 引擎 → RAG 开关 → 自动执行」四件控件
    第 2 步 装能力      —— 接入「看图出题 / 口语三件套 / 情绪形象 / 开源改造」
    第 3 步 换皮        —— 标题与文案换成产品名与学科定位（国际中文教学 · 口语陪练为主线）

主线选择：**口语陪练**（批改 / 备课 / 出题为辅）。
理由：口语陪练能给出「定位到时间戳」的可执行反馈（他在第 8.4 秒的哪个词卡住了），
这是其他三项给不了的；而 RAG 备课是它的上游能力（语料与知识库共用）。

技术整合（每项在仓库里都有可验证痕迹）：
    RAG（W7/W8）· 工具调用（W9）· MCP（W10）· 多步规划与注入防护（W11）
    低代码三段式（W12）· 情绪形象（W13）· 多模态与语音（W14）· Streamlit 部署（本文件）

运行：streamlit run app.py            ->  http://localhost:8501
端口占用：streamlit run app.py --server.port 8502
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402  planner_agent 在 week11，靠它才能 import 到

weekpath.load_env()

import streamlit as st  # noqa: E402

st.set_page_config(page_title="华文小助手 v2.0", page_icon="📚", layout="wide")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 各周代码的 import 路径（weekpath 已自动注册全部 week* 目录，这里补同级目录）
for _w in ("week06_双引擎", "week07_RAG", "week11_智能体", "week13_小游戏", "week14_多模态"):
    _p = os.path.join(ROOT, _w)
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

BANDS = ["① 口语陪练（主线）", "② 看图出题", "③ 备课智能体", "④ 情绪形象", "⑤ 开源改造"]


# ---------------------------------------------------------------------------
# 侧栏：产品信息 + 环境自检
# ---------------------------------------------------------------------------
def sidebar():
    st.sidebar.title("华文小助手 v2.0")
    st.sidebar.caption("国际中文教学智能助手 · 407P1122")
    st.sidebar.markdown(
        "**主线：口语陪练**\n\n"
        "录音 → 转写 → **定位到时间戳**的流利度反馈 → 逐字注音 → 标准朗读。")
    st.sidebar.divider()
    band = st.sidebar.radio("功能", BANDS)
    st.sidebar.divider()
    st.sidebar.markdown(
        "**本机链路**\n\n"
        "默认全部走本机：**素材不出这台电脑**，无需密钥。\n"
        "填了 `QWEN_API_KEY` 会自动切云端（更快，但素材出本机）。")
    try:
        import openai
        st.sidebar.caption("openai %s" % openai.__version__)
    except Exception:
        st.sidebar.error("缺 openai：pip install -r requirements.txt")
    return band


# ---------------------------------------------------------------------------
# ① 口语陪练（主线）
# ---------------------------------------------------------------------------
def page_speech():
    st.subheader("① 口语陪练（主线）")
    st.caption("上传或录制学生朗读 → 转写 → 流利度报告（语速/停顿/时间轴定位）+ 逐字注音")
    st.info("本机 ASR 约 20 秒/段（纯 CPU）；这是隐私优先的取舍，填了云端 key 会快很多。")

    up = st.file_uploader("上传朗读音频（wav / mp3 / webm / m4a）",
                          type=["wav", "mp3", "webm", "m4a"])
    sample_path = os.path.join(ROOT, "week14_多模态", "data", "student_speech.mp3")
    if up is not None:
        audio = os.path.join(ROOT, "week14_多模态", "_upload_" + up.name)
        with open(audio, "wb") as f:
            f.write(up.read())
        st.caption("分析上传的音频")
    else:
        audio = sample_path
        st.caption("未上传 → 使用样例：`week14_多模态/data/student_speech.mp3`"
                   "（edge-tts 合成，无真人）")

    if st.button("开始分析", type="primary"):
        try:
            import fluency_lab
            with st.spinner("本机转写中（约 20 秒）..."):
                res = fluency_lab.asr_words(audio)
                rep = fluency_lab.fluency_report(res)
            st.markdown("**转写文本**\n\n> " + res["text"].strip())
            c1, c2, c3 = st.columns(3)
            c1.metric("字数", rep["字数"])
            c2.metric("语速（字/分）", rep["语速字每分"], rep["语速评价"])
            c3.metric("停顿次数", rep["停顿次数"])
            if rep["停顿明细"]:
                st.markdown("**停顿定位**（他在第几秒卡住了）")
                st.dataframe(rep["停顿明细"], use_container_width=True, hide_index=True)
            with st.expander("逐字注音（pypinyin）", expanded=False):
                pairs = fluency_lab.annotate(res["text"])
                st.write(" ".join("%s(%s)" % (c, p) for c, p in pairs if c.strip()))
            st.caption("⚠️ 语速参考区间 100–200 字/分；合成语音的读法不代表真人学生。")
        except Exception as e:
            st.error("失败：%s" % e)
            st.info("检查：python week14_多模态/fetch_whisper.py small")
        finally:
            if up is not None and audio and os.path.exists(audio):
                os.remove(audio)


# ---------------------------------------------------------------------------
# ② 看图出题
# ---------------------------------------------------------------------------
def page_image():
    st.subheader("② 看图出题")
    st.caption("给一张教学插图 → 生成「看图写话」练习题 + 3 条评分要点")
    st.info("本机视觉模型较慢（约 3–4 分钟/张，纯 CPU）。课堂演示建议用录屏，或填云端密钥。")
    pic = st.text_input("图片路径", os.path.join(ROOT, "week14_多模态", "data", "pic1.jpg"))
    if st.button("生成练习题", type="primary"):
        with st.spinner("看图中（首次要加载模型，较慢）..."):
            try:
                import multimodal
                st.markdown(multimodal.image_to_exercise(pic))
                st.caption("素材：自绘插图（见 week14_多模态/素材来源.md）")
            except Exception as e:
                st.error("失败：%s" % e)
                st.info("检查：ollama pull qwen2.5vl:3b")


# ---------------------------------------------------------------------------
# ③ 备课智能体（骨架原有能力）
# ---------------------------------------------------------------------------
def page_lesson():
    st.subheader("③ 备课智能体")
    st.caption("RAG 检索我的学科资料 → 多步规划 → 逐步执行 → 出一页备课单")
    lesson = st.text_input("输入课文名称", "丁香结")
    use_rag = st.checkbox("启用知识库（RAG）", value=True)
    engine = st.radio("引擎", ["本地优先", "云端优先"], horizontal=True)
    auto_confirm = st.checkbox("自动执行（关闭则每步在终端等待确认）", value=True)
    if st.button("生成备课方案", type="primary"):
        prefer = "local" if engine == "本地优先" else "api"
        try:
            from planner_agent import planner_agent
            from llm import LLM
            if not use_rag:
                # 关掉 RAG 的对照演示：直接问模型，用于课堂上做"幻觉对比"
                with st.spinner("请求模型中..."):
                    out = LLM().ask("请为《%s》写一份备课方案。" % lesson, prefer=prefer)
            else:
                with st.spinner("检索知识库并规划中..."):
                    sheet = os.path.join(HERE, "备课单_%s.md" % lesson)
                    out, alarms = planner_agent(lesson, auto_confirm=auto_confirm,
                                                prefer=prefer, sheet_path=sheet)
                    if alarms:
                        st.warning("本次运行有 %d 个步骤命中注入特征：%s"
                                   % (len(alarms), "、".join("第%d步" % i for i, _ in alarms)))
                    st.caption("备课单已保存到：%s" % sheet)
            st.markdown(out)
        except Exception as e:
            st.error("运行失败：%s" % e)
            st.info("常见原因：本地 Ollama 未启动 / 未 ollama pull nomic-embed-text / "
                    "API 密钥未设置 / 依赖未安装。可在项目根目录运行 python setup_check.py 自检。")


# ---------------------------------------------------------------------------
# ④ 情绪形象
# ---------------------------------------------------------------------------
def page_mascot():
    st.subheader("④ 情绪形象")
    st.caption("W12 的情绪标签 → W13 的表情：鼓励 / 讲解 / 纠错，三张自绘 SVG")
    img = os.path.join(ROOT, "week13_小游戏", "screenshots", "情绪标签三态.png")
    if os.path.exists(img):
        st.image(img, caption="三种情绪：鼓励（答对）/ 纠错（答错）/ 讲解（规则提示）")
    st.markdown(
        "| 标签 | 触发场景 | 形象文件 |\n"
        "|---|---|---|\n"
        "| 鼓励 | 接对成语 | `week13_小游戏/assets/happy.svg` |\n"
        "| 讲解 | 长度不对 / 不在词库 | `week13_小游戏/assets/think.svg` |\n"
        "| 纠错 | 首字接错 | `week13_小游戏/assets/warn.svg` |")
    st.markdown("[打开成语接龙游戏（单文件网页，双击也能玩）]"
                "(%s)" % os.path.join("week13_小游戏", "subject_game.html").replace("\\", "/"))


# ---------------------------------------------------------------------------
# ⑤ 开源改造
# ---------------------------------------------------------------------------
def page_oss():
    st.subheader("⑤ 开源改造与贡献")
    st.caption("读懂别人的工程 → 改它的使用逻辑 → 查清许可证 → 留改造说明")
    p = os.path.join(ROOT, "week14_多模态", "开源项目_定稿.md")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            st.markdown(f.read())
    else:
        st.warning("找不到 week14_多模态/开源项目_定稿.md")


def main():
    band = sidebar()
    if band.startswith("①"):
        page_speech()
    elif band.startswith("②"):
        page_image()
    elif band.startswith("③"):
        page_lesson()
    elif band.startswith("④"):
        page_mascot()
    else:
        page_oss()


main()
