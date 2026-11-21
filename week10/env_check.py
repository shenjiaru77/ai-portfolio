# -*- coding: utf-8 -*-
"""env_check.py —— 第 10 周预习第 0/1 步：把「我这台机器到底行不行」一次查清楚。

用法：
    python env_check.py

打印四类信息，最后给一行结论：
    ✔ 结论：可运行          （本机环境合格，可以直接进第 2 步）
    ✖ 结论：缺 <若干项>     （按提示逐条修）

检查项：
    1. 当前解释器（路径 + 版本）—— 第 0 步要求的「记住它」
    2. mcp 库（1.x / 2.x 两种导入路径都试）
    3. 上一周的底子：week09/tool_agent.py 能不能 import、三个工具能不能跑
    4. Ollama 服务与本地模型
    5. .env 里的云端密钥（只报「有没有」，不打印内容）
"""
import os
import sys
import subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
problems = []
notes = []


def ok(msg):
    print("  [OK]   %s" % msg)


def bad(msg, fix=""):
    problems.append(msg)
    print("  [缺失] %s" % msg)
    if fix:
        print("         → %s" % fix)


def note(msg):
    notes.append(msg)
    print("  [提示] %s" % msg)


# ---------------------------------------------------------------- 0. 解释器
print("=" * 62)
print("第 0 步 · 当前解释器")
print("=" * 62)
print("  当前解释器：%s" % sys.executable)
print("  版本：%s" % sys.version.split()[0])
print("  （后面所有 python 命令都要用这一个解释器）")

# ---------------------------------------------------------------- 1. mcp
print()
print("=" * 62)
print("第 2 步 · mcp 库")
print("=" * 62)
mcp_ver = None
try:
    import mcp  # noqa: F401
    try:
        from importlib.metadata import version as _v
        mcp_ver = _v("mcp")
    except Exception:
        mcp_ver = "已安装"
    from mcp.server.fastmcp import FastMCP
    ok("mcp 1.x 路径 OK（FastMCP 可用）· 版本 %s" % mcp_ver)
except Exception as e1:
    try:
        from mcp.server import MCPServer
        ok("mcp 2.x 路径 OK（MCPServer 可用）· 版本 %s" % mcp_ver)
    except Exception as e2:
        bad("mcp 库不可用",
            'python -m pip install "mcp[cli]"'
            '（国内网络慢可加 -i https://pypi.tuna.tsinghua.edu.cn/simple）')
        print("         1.x 导入失败：%s" % type(e1).__name__)
        print("         2.x 导入失败：%s" % type(e2).__name__)

# ---------------------------------------------------------------- 2. W9 底子
print()
print("=" * 62)
print("第 1 步 · 上一周的底子（W9 tool_agent.py）")
print("=" * 62)
w9 = os.path.join(ROOT, "week09")
if os.path.isdir(w9):
    sys.path.insert(0, w9)
    try:
        import tool_agent as t
        ok("week09/tool_agent.py 可导入")
        ok("工具函数自检：calc('35*24') = %s" % t.calc("35*24"))
        ok("工具函数自检：hsk_level('把') = %s" % t.hsk_level("把"))
        ok("工具函数自检：get_time() = %s" % t.get_time())
        if len(t.TOOLS) >= 3:
            ok("工具数量：%d 个（%s）" % (len(t.TOOLS), "、".join(t.TOOLS)))
    except Exception as e:
        bad("week09/tool_agent.py 导入失败：%s: %s" % (type(e).__name__, e))
else:
    bad("找不到 week09 目录", "请在作品集仓库根目录下运行本脚本")

# ---------------------------------------------------------------- 3. Ollama
print()
print("=" * 62)
print("本地模型（Ollama）")
print("=" * 62)
try:
    import requests
    s = requests.Session()
    s.trust_env = False
    r = s.get("http://127.0.0.1:11434/api/tags", timeout=5)
    names = [m.get("name") for m in r.json().get("models", [])]
    if names:
        ok("Ollama 服务正常，已装模型：%s" % "、".join(names))
    else:
        note("Ollama 服务正常，但一个模型都没装（ollama pull qwen2.5:1.5b）")
except Exception as e:
    note("Ollama 没连上（%s）：本地模型不可用，云端也一样跑不动" % type(e).__name__)

# ---------------------------------------------------------------- 4. 密钥
print()
print("=" * 62)
print("云端密钥（只查有没有，不打印内容）")
print("=" * 62)
env_path = os.path.join(ROOT, ".env")
found = []
if os.path.exists(env_path):
    try:
        from dotenv import dotenv_values
        vals = dotenv_values(env_path)
        for k in ("DEEPSEEK_API_KEY", "QWEN_API_KEY", "MINIMAX_API_KEY"):
            v = (vals.get(k) or "").strip()
            if v and not v.startswith(("your_", "sk-xxxx")):
                found.append(k)
    except Exception:
        pass
if found:
    ok("已配置的云端密钥：%s" % "、".join(found))
else:
    note(".env 里没有可用的云端密钥（DEEPSEEK_API_KEY / QWEN_API_KEY）"
         "——不影响本地跑，只是 --cloud 用不了")

# ---------------------------------------------------------------- 结论
print()
print("=" * 62)
if problems:
    print("✖ 结论：缺 %s" % "；".join(problems))
    print("  按上面每条的「→」修好再跑一次本脚本。")
else:
    print("✔ 结论：可运行")
    if notes:
        print("  （%d 条提示见上，不影响本周预习）" % len(notes))
print("=" * 62)
