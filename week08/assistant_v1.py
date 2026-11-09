# -*- coding: utf-8 -*-
"""
assistant_v1.py —— 学科智能问答助手 v1.0（粘合层）

把前三周的积木接到一起（讲义第三节「组装 ≠ 重写」）：

    W2 提示词库  prompts.py     → 定人设：你是谁、面向谁、要求什么
    W6 双引擎    llm.py         → 写答案：本地优先、云端兜底、双向回退
    W7 知识库    rag_qa.py       → 找资料：先检索再作答，答案可附出处

本文件只做「接线」：
    answer() 里先 retrieve() 拿资料、build_prompt() 拼提示词，
    再交给 llm.ask() 生成；一个 use_rag 开关就能在
    「纯对话」与「基于资料」两种模式之间切换。

用法：
    python assistant_v1.py                                  # 三问三答（默认演示）
    python assistant_v1.py --build                          # 先建索引
    python assistant_v1.py "把字句的教学难点有哪些"          # 单次提问（基于资料）
    python assistant_v1.py --no-rag "HSK4 词汇量要求是多少"  # 纯对话模式
    python assistant_v1.py --prefer api "HSK4 词汇量要求是多少"
    python assistant_v1.py --chat                           # 交互模式
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 固定两行：把仓库根目录塞进 sys.path，跨周 import 才生效；
# 把本目录也塞进去，prompts.py 无论从哪个目录运行都找得到。
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

# 让第七周的 rag_qa.py 用本周自己的资料目录（组件可替换：同一套代码，换语料就换知识库）
os.environ.setdefault("RAG_CORPUS_DIR", os.path.join(HERE, "knowledge"))

import weekpath            # 仓库根的路径工具 + 加载 .env

weekpath.load_env()

from llm import LLM                    # 第六周：双引擎统一入口
from rag_qa import retrieve, build_prompt, format_context   # 第七周：知识库检索
from prompts import build_system       # 第二周：提示词库落地为人设与场景要求


llm = LLM()

# 三问三答：故意选三种类型——语法难点 / 数字指标 / 活动设计
DEMO_QUESTIONS = [
    "把字句的教学难点有哪些",
    "HSK4 词汇量要求是多少",
    "《愚公移山》可以设计什么课堂活动",
]


def answer(question, use_rag=True, prefer="local"):
    """助手主入口。

    use_rag=True  → 基于资料（先检索再作答，答案带【依据N】）
    use_rag=False → 纯对话（直接问模型，不查资料）
    prefer="local"|"api" → 透传给第六周的双引擎（本地优先 / 云端兜底）
    """
    if use_rag:
        docs = retrieve(question)
        ctx = format_context(docs)
        prompt = build_system(question, use_rag=True) + "\n" + build_prompt(question, ctx)
    else:
        prompt = build_system(question, use_rag=False) + "\n" + question
    return llm.ask(prompt, prefer=prefer)


def _run(question, use_rag, prefer):
    """跑一个问题并打印；任何异常都兜住，不让整场演示崩掉。"""
    print("Q: %s" % question)
    print("   模式：use_rag=%s ｜ 引擎：prefer=%s" % (use_rag, prefer))
    try:
        print("A: %s" % answer(question, use_rag=use_rag, prefer=prefer))
    except Exception as e:
        # 常见：Ollama 没启动 / 没 pull nomic-embed-text / 没配云端密钥
        print("A: [运行失败] %s: %s" % (type(e).__name__, e))
    print("-" * 60)


def demo(prefer="local"):
    """三问三答：默认演示流程。"""
    print("=" * 60)
    print(" 学科智能问答助手 v1.0 · 三问三答（prefer=%s）" % prefer)
    print("=" * 60)
    for q in DEMO_QUESTIONS:
        _run(q, True, prefer)


def chat(prefer="local"):
    """交互模式。"""
    print("=" * 60)
    print(" 学科智能问答助手 v1.0 · 交互模式")
    print(" 输入问题回车提问；/rag 开关检索；/prefer 切引擎；/exit 退出")
    print("=" * 60)
    use_rag = True
    while True:
        try:
            q = input("\n你> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break
        if not q:
            continue
        if q in ("/exit", "/quit"):
            print("再见。")
            break
        if q == "/rag":
            use_rag = not use_rag
            print("已切换：use_rag=%s" % use_rag)
            continue
        if q.startswith("/prefer"):
            parts = q.split()
            if len(parts) > 1 and parts[1] in ("local", "api"):
                prefer = parts[1]
                print("已切换到 %s 引擎。" % prefer)
            else:
                print("当前引擎：%s" % prefer)
            continue
        _run(q, use_rag, prefer)


def main(argv):
    prefer = "local"
    use_rag = True
    build = False
    mode_chat = False
    args = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--prefer" and i + 1 < len(argv):
            prefer = argv[i + 1]
            i += 2
            continue
        if a == "--no-rag":
            use_rag = False
            i += 1
            continue
        if a == "--rag":
            use_rag = True
            i += 1
            continue
        if a == "--build":
            build = True
            i += 1
            continue
        if a == "--chat":
            mode_chat = True
            i += 1
            continue
        args.append(a)
        i += 1

    if build:
        import rag_qa
        rag_qa.cmd_build(rebuild=True)

    if mode_chat:
        chat(prefer)
        return

    if args:
        _run(" ".join(args), use_rag, prefer)
        return

    demo(prefer)


if __name__ == "__main__":
    main(sys.argv[1:])
