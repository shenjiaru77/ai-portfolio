# -*- coding: utf-8 -*-
"""local_replica.py —— 在本地复刻扣子（Coze）上的那条工作流。

为什么要有这个文件：扣子上的机器人只能在我的浏览器里跑，我拿不到它的原始输出；
但作业要求「试跑一次作文反馈」的**证据**。所以我按**完全相同的三步**
在本地跑一遍，产出可复现、可核对的真实输出：

    ① 读 system_prompt.md 的正文（和粘进扣子的是同一份，一个字没改）
    ② 从知识库检索（和扣子里上传的是同两个文件）
    ③ 按提示词生成「优点 / 问题 / 修改建议」三段反馈

扣子上的截图另存为 `coze_trial.png`；两份输出放在一起对照，
正好能看出「同一套提示词 + 同一份知识库，换个执行环境差在哪」。

用法：
    python local_replica.py                      # 用内置的试跑作文
    python local_replica.py "要批改的学生作文"     # 自己贴一段
    python local_replica.py --cloud              # 走云端
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

# 知识库：和扣子里上传的同两个文件
KB_DIR = os.path.join(ROOT, "week11_智能体", "data")
os.environ.setdefault("RAG_CORPUS_DIR", KB_DIR)

import weekpath  # noqa: E402  跨周导入 + 加载 .env

weekpath.load_env()

from llm import LLM  # noqa: E402  W6 双引擎
from rag_qa import retrieve, format_context  # noqa: E402  W7 知识库

llm = LLM()

PROMPT_FILE = os.path.join(HERE, "system_prompt.md")

# 试跑作文（和 preview.md 里给的是同一段，故意留了两个可改点：
# 中英混写 playing + 语序偏误「不是难的事情」）
DEMO_ESSAY = """今天我去公园了。我很高兴，因为天气非常好。我和朋友一起playing了很多游戏，
然后我们去了图书馆。我喜欢学习中文，因为中文很有意思。我的朋友也很喜欢中文，
他说学中文不是难的事情。"""


def load_system_prompt():
    """读 system_prompt.md 的正文部分（第一个 --- 之前），一个字不改。"""
    with open(PROMPT_FILE, encoding="utf-8") as f:
        text = f.read()
    body = text.split("\n---")[0]
    # 去掉 markdown 标题行（平台里没有这个标题）
    body = "\n".join(l for l in body.splitlines() if not l.startswith("# "))
    return body.strip()


def main(argv):
    prefer = "api" if "--cloud" in argv else "local"
    words = [a for a in argv[1:] if not a.startswith("--")]
    essay = " ".join(words) if words else DEMO_ESSAY

    system_prompt = load_system_prompt()
    print("=" * 62)
    print(" 本地复刻 Coze 工作流 · 国际中文教学助教")
    print(" 引擎 prefer=%s ｜ 知识库 %s" % (prefer, KB_DIR))
    print("=" * 62)

    # 第 2 步 · 检索知识库（对应扣子里的「知识库检索」节点）
    docs = retrieve("HSK4 作文反馈：语言点要求与课文例句")
    ctx = format_context(docs)
    print("\n[检索片段 %d 段]" % len(docs))
    for d in docs:
        meta = getattr(d, "metadata", None) or {}
        src = meta.get("source") or getattr(d, "source", "?")
        print("  · %s" % src)

    # 第 3 步 · 按提示词生成三段反馈
    prompt = ("%s\n\n"
              "【知识库检索到的资料】\n%s\n\n"
              "【学生作文】\n%s\n\n"
              "请按「优点 / 问题 / 修改建议」三段输出反馈，"
              "每段给出至少一个课文中的例句作为支撑。"
              % (system_prompt, ctx, essay))
    print("\n" + "=" * 62)
    print(" 机器人输出（三段反馈）")
    print("=" * 62)
    answer = llm.ask(prompt, prefer=prefer, max_tokens=600)
    print(answer)
    print("=" * 62)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
