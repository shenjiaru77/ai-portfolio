# -*- coding: utf-8 -*-
"""
tool_agent.py —— W9 手写最小工具调用循环（不用任何框架）

把第三讲义的四步接力手写出来：
    1. 用户提问
    2. 模型决定：只输出 {"tool": 工具名, "args": [参数]}，它并不执行任何东西
    3. 程序执行：真正碰数据、碰时间的是我写的 Python 函数
    4. 结果回喂：把工具返回值塞回消息，模型据此写最终回答

四个工具（TOOLS 字典是「名字 → 函数」）：
    get_time()          查当前时间，无参数
    calc(expr)          白名单 AST 安全四则运算，**绝不裸 eval**
    hsk_level(word)     查生词表 CSV，返回 HSK 等级
    text_difficulty(txt, level)   第 4 个工具（课后作业 2）：课文难度评估
                        输入课文与目标等级，输出生词覆盖率与超纲词列表

运行：
    python tool_agent.py                       # 复合问句（查等级 + 查时间）
    python tool_agent.py 帮我算一下 35*24 等于多少
    python tool_agent.py --trace "把字是HSK几级"   # 打印完整调用轨迹
    python tool_agent.py --demo                # 跑 3 条轨迹用的问句

模型端点：默认 DeepSeek 云端；本机演示可用 OpenAI 兼容的 Ollama 端点：
    set DEEPSEEK_BASE_URL=http://localhost:11434/v1
    set DEEPSEEK_MODEL=qwen2.5:1.5b
（此时不需要真实密钥，客户端用占位 key 连本机 Ollama。）
"""
import os
import sys
import ast
import csv
import json
import re
import operator
import datetime

# 固定两行：把仓库根目录塞进 sys.path，跨周 import 才找得到（weekpath 在根目录）
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import weekpath  # noqa: E402  数据路径 + 加载 .env

weekpath.load_env()

import openai  # noqa: E402

# 数据路径不写死相对路径（讲义第九节常见坑）：由 weekpath 按调用者目录解析
VOCAB = weekpath.data_path("生词表.csv")

# 默认走 DeepSeek 云端；教师机演示可通过环境变量切到本机 Ollama
# （OpenAI 兼容端点），例如 DEEPSEEK_BASE_URL=http://localhost:11434/v1
# DEEPSEEK_MODEL=llama3.1:8b-local。不设置时行为与云端口径完全一致。
MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")

_client = None


def get_client():
    """按需创建客户端：本机 Ollama 端点不需要真实密钥，用占位 key 即可。"""
    global _client
    if _client is None:
        key = os.getenv("DEEPSEEK_API_KEY")
        if not key:
            if "localhost" in BASE_URL or "127.0.0.1" in BASE_URL:
                key = "ollama-local"          # 本机端点不校验 key
            else:
                raise RuntimeError("未配置 DEEPSEEK_API_KEY，请先在 .env 中填写")
        _client = openai.OpenAI(base_url=BASE_URL, api_key=key)
    return _client


# ---------------------------------------------------------------- 工具

def get_time():
    """当前时间。让模型「知道现在」，人答不了、只能查。"""
    return str(datetime.datetime.now())


# ---- 安全计算：白名单 AST，绝不使用裸 eval ----
_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _eval_node(node):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError("只允许数字与 + - * / ** % 运算")


def calc(expr):
    """教学演示用：只做四则运算。为什么不用 eval？
    因为 eval 会执行任意 Python 代码，是典型的安全反模式（本课程伦理红线之一）。"""
    try:
        return str(_eval_node(ast.parse(str(expr), mode="eval")))
    except ZeroDivisionError:
        return "错误：除数为 0"
    except Exception as e:
        return "拒绝计算：%s" % e


def hsk_level(word):
    """查生词表：确定数据靠查表，不靠模型记。"""
    with open(VOCAB, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["词汇"].strip() == str(word).strip():
                return "%s 是 %s 级" % (word, row["HSK等级"])
    return "未找到 %s" % word


def text_difficulty(text, level="4"):
    """第 4 个工具（课后作业 2）：课文难度评估。

    输入：课文原文 + 目标级别（如 4 表示 HSK 4）
    输出：生词覆盖率 + 超纲词列表 + 覆盖率百分比
    规则：生词表里等级 <= 目标级别的词算「已掌握」；等级更高的算超纲；
          生词表里没有的汉字按「表外词」单列（教师可再判断）。
    """
    level = int(str(level).strip() or 4)
    known, beyond, outside = set(), set(), set()
    with open(VOCAB, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            known.add(row["词汇"].strip())
            try:
                if int(row["HSK等级"]) > level:
                    beyond.add(row["词汇"].strip())
            except (ValueError, KeyError):
                pass
    chars = [c for c in str(text) if "一" <= c <= "鿿"]
    total = len(chars)
    hit = sum(1 for c in chars if c in known or c in beyond)
    cover = round(hit * 100.0 / total, 1) if total else 0.0
    over = sorted(w for w in beyond if w and any(c in str(text) for c in w))
    miss = sorted({c for c in chars if c not in known and c not in beyond})
    return ("课文 %d 字；生词覆盖率 %.1f%%（HSK%d 及以下算已掌握）；"
            "超纲词：%s；表外字（生词表未收录）%d 个：%s"
            % (total, cover, level,
               "、".join(over) if over else "无",
               len(miss), "".join(miss[:40])))


TOOLS = {
    "get_time": get_time,
    "calc": calc,
    "hsk_level": hsk_level,
    "text_difficulty": text_difficulty,
}

TOOL_DOC = {
    "get_time": "查当前时间，无参数",
    "calc": "四则运算，如 calc('35*24')",
    "hsk_level": "查生词 HSK 等级，如 hsk_level('把')",
    "text_difficulty": "课文难度评估，如 text_difficulty('课文原文', '4')",
}

SYS = ("你是国际中文助教。可用工具只有这 4 个："
       "get_time（查当前时间，无参数）、"
       "calc（四则运算，如 calc('35*24')）、"
       "hsk_level（查生词 HSK 等级，如 hsk_level('把')）、"
       "text_difficulty（课文难度评估，如 text_difficulty('课文原文', '4')）。"
       '如需调用，只输出一行 JSON，格式：{"tool": "工具名", "args": [参数]}；'
       "**每条消息只输出一个 JSON 对象**（要查两件事就分两轮问，我会把第一次的结果回喂给你）；"
       "绝不编造不存在的工具名；无需工具时直接回答。"
       "收到「工具返回：…」之后，请直接用自然语言给出最终回答，不要再输出 JSON。")


def parse_calls(txt):
    """容错解析：剥掉 ```json 围栏与前后客套话，返回全部工具调用（0/1/多个）。

    模型不一定老实输出一个 JSON：可能带围栏、可能一段自然语言里夹着 JSON、
    也可能把多个工具调用并列输出成多行——这里全部兜住。"""
    s = (txt or "").strip()
    s = s.replace("```json", "").replace("```", "").strip()
    try:
        obj = json.loads(s)
        return [obj] if isinstance(obj, dict) else []
    except Exception:
        m = re.search(r"\{.*\}", s, re.S)  # re.S：跨行也能匹配到 JSON 块
        if m:
            try:
                obj = json.loads(m.group())
                if isinstance(obj, dict):
                    return [obj]
            except Exception:
                pass
        # 多个工具调用并列输出（小模型常态）：逐块全部解析，一轮依次执行
        calls = []
        for blk in re.findall(r"\{[^{}]*\}", s):
            try:
                obj = json.loads(blk)
            except Exception:
                continue
            if isinstance(obj, dict):
                calls.append(obj)
        return calls


def run(user_msg, max_calls=2, trace=None):
    """跑一轮「决定 → 执行 → 回喂 → 再生成」。

    trace 不为空时，把每一步的原始内容都记进去（原始模型输出 / 解析结果 /
    工具返回值），这是讲义第九节要求的「会诊三段」：先复现再改提示词。"""
    msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": user_msg}]
    steps = trace if trace is not None else []
    for _ in range(max_calls):
        txt = get_client().chat.completions.create(
            model=MODEL, messages=msgs).choices[0].message.content
        parsed = parse_calls(txt)
        calls = [c for c in parsed
                 if isinstance(c.get("tool"), str) and c.get("tool") in TOOLS]
        steps.append({
            "round": len(steps) + 1,
            "raw": txt,
            "parsed": parsed,
            "valid_calls": calls,
            "dropped": [c for c in parsed if c not in calls],
        })
        if not calls:
            steps.append({"round": len(steps) + 1, "final": txt})
            return txt                                   # 没调用工具 → 直接回答
        # 一轮内依次执行模型请求的全部工具，结果合并回喂
        results = []
        for call in calls:
            args = call.get("args") or []
            if not isinstance(args, list):
                results.append("工具参数格式错误：%r" % (args,))
                continue
            try:
                results.append("%s%r → %s" % (call["tool"], args, TOOLS[call["tool"]](*args)))
            except Exception as e:
                results.append("工具执行失败：%s" % e)
        steps[-1]["results"] = results
        msgs += [{"role": "assistant", "content": txt},
                 {"role": "user", "content": "工具返回：%s。请据此作答。" % "；".join(results)}]
    # 达到上限后强制收口，避免无限循环烧 token
    final = get_client().chat.completions.create(
        model=MODEL, messages=msgs).choices[0].message.content
    steps.append({"round": len(steps) + 1, "final": final})
    return final


def show_trace(trace):
    """把轨迹打印成可直接贴进记录文件的格式。"""
    for st in trace:
        if "final" in st and "raw" not in st:
            print("── 最终回答 ──")
            print(st["final"])
            continue
        print("── 第 %d 轮 · 模型原始输出 ──" % st["round"])
        print(st["raw"])
        print("── 解析结果 ──")
        print("解析到的调用：%r" % (st.get("valid_calls"),))
        if st.get("dropped"):
            print("被丢弃的调用（工具名不在 TOOLS 里）：%r" % (st["dropped"],))
        if "results" in st:
            print("── 工具返回 ──")
            for r in st["results"]:
                print(r)


DEMO_QUESTIONS = [
    "请依次查询两件事：1. '把'字的 HSK 等级是多少？2. 现在的时间是多少？",
    "帮我算一下 35*24 等于多少",
    "'把'字是 HSK 几级词汇？",
]


if __name__ == "__main__":
    argv = sys.argv[1:]
    if argv and argv[0] == "--demo":
        for q in DEMO_QUESTIONS:
            print("=" * 60)
            print("用户输入：", q)
            tr = []
            print("助手：", run(q, trace=tr))
            show_trace(tr)
    elif argv and argv[0] == "--trace":
        q = " ".join(argv[1:])
        tr = []
        print("用户输入：", q)
        print("助手：", run(q, trace=tr))
        show_trace(tr)
    else:
        q = " ".join(argv) or DEMO_QUESTIONS[0]
        print("用户输入：", q)
        print("助手：", run(q))
