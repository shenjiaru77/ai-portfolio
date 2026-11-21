# -*- coding: utf-8 -*-
"""hsk_mcp_server.py —— 第 10 周预习第 3 步：跑起一个 MCP 服务端。

这是一个 **stdio** 服务端：启动后它会「卡住」不退出，
那是成功状态——它在等客户端通过 stdin/stdout 连上来。Ctrl+C 可以停。

工具是怎么变成「客户端能看见的东西」的：
    @mcp.tool() 装饰器 + 函数的**类型注解** + **docstring**
    → 客户端拿到的工具清单里，每个工具都带着「名字、参数类型、参数说明」
    → 客户端不用问「这个函数要传什么」，照着清单填参数就行

这正是 Function Calling 那一层在本周的变化：
W9 的工具清单是我手写的 `TOOLS` 字典 + 手写 `SYS` 提示词教模型 JSON 格式；
W10 有了协议之后，工具清单、参数类型、说明都由**协议本身**定义好，
模型和客户端都不必再靠提示词去猜。

版本自适应（讲义里说骨架已做）：
    mcp 1.x → from mcp.server.fastmcp import FastMCP
    mcp 2.x → from mcp.server import MCPServer

运行：
    cd week10/week10_MCP
    python hsk_mcp_server.py
"""
import os
import sys
import csv

# 把仓库根目录塞进 sys.path：跨周 import（weekpath / week09 的工具函数）要用
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "week09"))

import weekpath  # noqa: E402  数据路径 + 加载 .env

weekpath.load_env()

# ---- 版本自适应：1.x 用 FastMCP，2.x 改名 MCPServer ----
try:                                    # mcp 1.x
    from mcp.server.fastmcp import FastMCP
    mcp = FastMCP("hsk-assistant")
    SERVER_FLAVOR = "mcp 1.x（FastMCP）"
except ImportError:                     # mcp 2.x
    from mcp.server import MCPServer
    mcp = MCPServer("hsk-assistant")
    SERVER_FLAVOR = "mcp 2.x（MCPServer）"

VOCAB = weekpath.data_path("生词表.csv", base="week10/week10_MCP/data")
STANDARD = weekpath.data_path("等级标准节选.txt", base="week10/week10_MCP/data")

# 复用上一周的工具实现（W9 的 tool_agent.py），不重复写一遍查表逻辑
import tool_agent as w9  # noqa: E402  week09/tool_agent.py


@mcp.tool()
def hsk_level(word: str) -> str:
    """查课程生词表里词语的 HSK 等级。

    Args:
        word: 要查询的汉字或词语，例如「把」「商量」
    """
    return w9.hsk_level(word)


@mcp.tool()
def text_difficulty(text: str, level: str = "4") -> str:
    """评估一段课文的难度：给出生词覆盖率与超纲词列表。

    Args:
        text: 课文原文（可以是《愚公移山》那样的古文节选）
        level: 目标级别，纯数字即可，例如 4 表示 HSK 4
    """
    return w9.text_difficulty(text, level)


@mcp.tool()
def hsk_standard(keyword: str) -> str:
    """在《国际中文教育中文水平等级标准》节选里检索关键词所在的段落。

    Args:
        keyword: 要检索的关键词，例如「词汇量」「汉字」「笔试」
    """
    try:
        with open(STANDARD, encoding="utf-8") as f:
            paras = [p.strip() for p in f.read().split("\n") if p.strip()]
    except Exception as e:
        return "读取等级标准节选失败：%s" % e
    kw = str(keyword).strip()
    hits = [p for p in paras if kw in p]
    if not hits:
        return "未找到「%s」相关内容" % kw
    return "\n".join(hits[:3])


if __name__ == "__main__":
    # 注意：stdio 传输时 **stdout 是协议通道**，不能往这里 print 任何东西，
    # 否则会污染 JSON-RPC 流。所以启动提示一律写 stderr。
    def _say(*a):
        print(*a, file=sys.stderr, flush=True)

    _say("=" * 62)
    _say("  HSK 学科助手 · MCP 服务端")
    _say("  %s" % SERVER_FLAVOR)
    _say("  暴露的工具：hsk_level / text_difficulty / hsk_standard")
    _say("  生词表：%s" % VOCAB)
    _say("=" * 62)
    _say("  正在以 stdio 方式等待客户端连接……（卡住不退出就是成功，Ctrl+C 停止）")
    # stdio 传输：客户端把 JSON-RPC 写进 stdin，服务端把响应写进 stdout
    mcp.run(transport="stdio")
