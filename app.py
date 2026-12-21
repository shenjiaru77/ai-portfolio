# -*- coding: utf-8 -*-
"""app.py —— Capstone v2.0 的壳：把一学期的产出装进一个能演示的页面。

讲义第十三节：「Capstone v2.0 不是重做一个新东西，
是把一学期的产出装进一个能演示的壳（W15 的 Streamlit 页面就是现成的壳）。」

所以这个文件**不实现任何新能力**，它只做四件事：
    ① 把 W8/W12/W13/W14 的能力接进来（import，不复制）
    ② 给每个能力一个页签，让路演有清晰的动线
    ③ 密钥/素材/依赖缺失时**给出可操作的提示**，而不是崩溃
    ④ 留一个「开源改造」页，把作业 4 的证据也装进作品集

运行：streamlit run app.py   ->  http://localhost:8501
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE
sys.path.insert(0, ROOT)

import weekpath  # noqa: E402

weekpath.load_env()

import streamlit as st  # noqa: E402

st.set_page_config(page_title="华文小助手 v2.0", page_icon="📚", layout="wide")

# 各周代码的 import 路径
sys.path.insert(0, os.path.join(ROOT, "week06_双引擎"))
sys.path.insert(0, os.path.join(ROOT, "week07_RAG"))
sys.path.insert(0, os.path.join(ROOT, "week08"))
sys.path.insert(0, os.path.join(ROOT, "week14_多模态"))

BANDS = ["① 学科问答", "② 看图出题", "③ 口语练习", "④ 成语接龙", "⑤ 开源改造"]


def sidebar():
    st.sidebar.title("华文小助手 v2.0")
    st.sidebar.caption("国际中文教学助手 · 407P1122")
    st.sidebar.markdown("**Capstone v2.0**\n\n一学期产出的一个壳：")
    band = st.sidebar.radio("功能", BANDS)
    st.sidebar.divider()
    st.sidebar.markdown(
        "**本机链路说明**\n\n"
        "所有功能默认走本机：素材不出这台电脑，无需密钥。\n"
        "填了 `QWEN_API_KEY` 会自动切云端（更快，但素材出本机）。")
    # 环境自检
    try:
        import openai
        st.sidebar.caption("openai %s" % openai.__version__)
    except Exception:
        st.sidebar.error("缺 openai：pip install -r requirements.txt")
    return band


def page_qa():
    """① W8 的 RAG 问答 + 双引擎。"""
    st.subheader("① 学科问答（W8 · RAG + 双引擎）")
    st.caption("基于我的学科资料作答，答案带【依据N】出处。")
    q = st.text_input("问题", "把字句的教学难点有哪些")
    engine = st.radio("引擎", ["本地优先", "云端优先"], horizontal=True)
    if st.button("提问", type="primary"):
        with st.spinner("检索知识库并生成中..."):
            try:
                from llm import LLM
                prefer = "local" if engine == "本地优先" else "api"
                out = LLM().ask("请基于我的学科资料回答：" + q, prefer=prefer)
                st.markdown(out)
            except Exception as e:
                st.error("失败：%s" % e)
                st.info("检查：Ollama 是否启动、是否 ollama pull nomic-embed-text")


def page_image():
    """② W14 的图像理解。"""
    st.subheader("② 看图出题（W14 · 图像理解）")
    st.caption("生成「看图写话」练习题 + 3 条评分要点。")
    st.info("本机视觉模型较慢（约 3–4 分钟/张）；路演建议用录屏，或填云端密钥。")
    pic = st.text_input("图片路径", str(weekpath.data_path("pic1.jpg")))
    if st.button("出题", type="primary"):
        with st.spinner("看图中（首次要加载模型，较慢）..."):
            try:
                import multimodal
                st.markdown(multimodal.image_to_exercise(pic))
            except Exception as e:
                st.error("失败：%s" % e)
                st.info("检查：ollama pull qwen2.5vl:3b")


def page_speech():
    """③ W14 的语音链路：转写 + 流利度报告。"""
    st.subheader("③ 口语练习（W14 · 转写 + 流利度）")
    st.caption("录音 → 转写 → 语速/停顿报告 + 逐字注音。")
    up = st.file_uploader("上传录音（wav/mp3/webm）", type=["wav", "mp3", "webm", "m4a"])
    if up is not None and st.button("转写并分析", type="primary"):
        tmp = os.path.join(ROOT, "week14_多模态", "_upload_" + up.name)
        with open(tmp, "wb") as f:
            f.write(up.read())
        try:
            with st.spinner("转写中（本机 ASR 约 20 秒）..."):
                import fluency_lab
                res = fluency_lab.asr_words(tmp)
                rep = fluency_lab.fluency_report(res)
            st.markdown("**转写**\n\n> " + res["text"])
            c1, c2, c3 = st.columns(3)
            c1.metric("字数", rep["字数"])
            c2.metric("语速(字/分)", rep["语速字每分"], rep["语速评价"])
            c3.metric("停顿次数", rep["停顿次数"])
            if rep["停顿明细"]:
                st.dataframe(rep["停顿明细"], use_container_width=True)
        except Exception as e:
            st.error("失败：%s" % e)
            st.info("检查：python week14_多模态/fetch_whisper.py small")
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)


def page_game():
    """④ W13 的成语接龙（单文件网页游戏）。"""
    st.subheader("④ 成语接龙（W13 · 实验 4）")
    st.caption("情境成语接龙：答对/答错/规则提示各对应一张表情（情绪标签驱动）。")
    st.markdown(
        "[打开游戏](%s)　（单文件网页游戏，双击也能玩）"
        % os.path.join("week13_小游戏", "subject_game.html").replace("\\", "/"))
    st.image(os.path.join(ROOT, "week13_小游戏", "screenshots", "情绪标签三态.png"),
             caption="三种情绪：鼓励 / 纠错 / 讲解")


def page_oss():
    """⑤ 开源改造（作业 4 的证据）。"""
    st.subheader("⑤ 开源改造与贡献（W13 / W14 作业 4）")
    st.caption("读懂别人的工程 → 改它的使用逻辑 → 查清许可证 → 留改造说明。")
    p = os.path.join(ROOT, "week13_小游戏", "oss_pypinyin", "README.md")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            st.markdown(f.read())
    else:
        st.warning("找不到 oss_pypinyin/README.md")


def main():
    band = sidebar()
    if band.startswith("①"):
        page_qa()
    elif band.startswith("②"):
        page_image()
    elif band.startswith("③"):
        page_speech()
    elif band.startswith("④"):
        page_game()
    else:
        page_oss()


main()
