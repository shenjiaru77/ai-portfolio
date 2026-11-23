# -*- coding: utf-8 -*-
"""planner_agent.py —— 第 10 周预习进阶（选做）：看一眼下周的多步规划。

它做的事：**先想清楚，再动手**。
    第 1 步：把「备一节《愚公移山》课」拆成 4 个有序步骤（一次模型调用，输出 JSON 计划）
    第 2 步：按计划逐个执行，每步一次模型调用，打印这一步的产出
    第 3 步：汇总成一份备课提纲

模型走统一入口 `week06_双引擎/llm.py`（本地优先、云端兜底）：
    本地：python planner_agent.py            （需要 Ollama 已装好模型）
    云端：python planner_agent.py --cloud     （需要 .env 里有 DEEPSEEK_API_KEY / QWEN_API_KEY）

注意：本地小模型在纯 CPU 上很慢（我这台 7.9GB 无独显），一步可能要几十秒；
跑不动就加 --cloud，或者先只用 --plan 只看拆解、不执行。
"""
import os
import sys
import json
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "week06_双引擎"))

import weekpath  # noqa: E402  加载 .env + 注册各周目录

weekpath.load_env()

from llm import LLM  # noqa: E402  第六周双引擎（统一入口）

TASK = "备一节《愚公移山》综合课（HSK4，45 分钟）"

PLAN_SYS = (
    "你是国际中文教学备课助手。把任务拆成 4 个有序步骤，"
    '只输出一行 JSON，格式：{"steps": ["步骤1", "步骤2", "步骤3", "步骤4"]}；'
    "每个步骤不超过 30 字；不要输出别的内容。"
)

STEP_SYS = (
    "你是国际中文教学备课助手。正在执行备课计划中的某一步，"
    "请给出这一步的具体产出（可直接上课用的内容，300 字以内）。"
)


def only_json(txt):
    """从模型输出里抠出 JSON（和 W9 的 parse_calls 同样的思路）。"""
    s = (txt or "").strip().replace("```json", "").replace("```", "")
    try:
        return json.loads(s)
    except Exception:
        m = re.search(r"\{.*\}", s, re.S)
        if m:
            try:
                return json.loads(m.group())
            except Exception:
                return None
    return None


def main(argv):
    prefer = "api" if "--cloud" in argv else "local"
    only_plan = "--plan" in argv
    llm = LLM()

    print("=" * 62)
    print(" 多步规划 · %s" % TASK)
    print(" 引擎：prefer=%s" % prefer)
    print("=" * 62)

    # ---- 第 1 步：先规划 ----
    plan_txt = llm.ask(PLAN_SYS + "\n\n任务：" + TASK, prefer=prefer)
    print("\n── 第 1 步 · 模型给出的计划（原始输出）──")
    print(plan_txt)
    obj = only_json(plan_txt) or {}
    steps = obj.get("steps") or []
    if not steps:
        print("\n（没有解析出步骤，退回用固定的 4 步模板继续）")
        steps = ["读懂关键句与文言词", "设计三层练习", "准备导入与板书", "设计迁移说话与作业"]
    print("\n── 解析出的执行计划（%d 步）──" % len(steps))
    for i, s in enumerate(steps, 1):
        print("  %d. %s" % (i, s))

    if only_plan:
        print("\n（--plan 模式：只规划不执行）")
        return

    # ---- 第 2 步：按计划逐个执行 ----
    outputs = []
    for i, step in enumerate(steps, 1):
        print("\n" + "-" * 62)
        print("执行第 %d / %d 步：%s" % (i, len(steps), step))
        print("-" * 62)
        out = llm.ask(STEP_SYS + "\n\n备课任务：%s\n当前步骤：%s" % (TASK, step), prefer=prefer)
        print(out)
        outputs.append((step, out))

    # ---- 第 3 步：汇总 ----
    print("\n" + "=" * 62)
    print(" 备课提纲汇总")
    print("=" * 62)
    for i, (step, out) in enumerate(outputs, 1):
        head = out.strip().splitlines()[0] if out.strip() else ""
        print("%d. %s —— %s" % (i, step, head[:40]))


if __name__ == "__main__":
    main(sys.argv[1:])
