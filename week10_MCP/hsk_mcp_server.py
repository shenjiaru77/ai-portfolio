# -*- coding: utf-8 -*-
"""hsk_mcp_server.py —— 第 10 周 MCP 服务端（作业交付版）

把「查 HSK 等级」这件事做成一个 **MCP 工具服务**：
它不关心客户端是谁、也不关心模型是怎么想的，只负责按协议暴露工具、等客户端来调。

三个工具（三件缺一不可：@mcp.tool() 装饰器 + 类型注解 + docstring）：
    hsk_level(word)        查某个词属于 HSK 几级          →  「把 -> 3 级」
    list_by_level(level)   列出某一等级的全部词汇          →  「把、决定、商量…」/「该等级暂无词汇」
    count_by_level(level)  【作业 2 · 第 3 个工具】统计某等级词数 → 「HSK 4 级共 5 个词」

为什么 docstring 和类型注解不能省：
    协议靠它们自动生成「工具清单」里的参数表——客户端和模型看到的
    参数名、参数类型、工具说明，全是从这两样东西长出来的。

数据：只读本地 data/生词表.csv，完全离线（讲义第七节：服务端不等于可信端，
      我们这个示范服务端只碰该碰的文件，不发任何网络请求）。

运行：
    cd week10_MCP
    python hsk_mcp_server.py
    → 会挂起不退出，这就是成功：stdio 服务端在等客户端连接。Ctrl+C 停止。

版本自适应（讲义片段 1）：mcp 2.x 起 FastMCP 改名 MCPServer，
照旧教程写 `from mcp.server.fastmcp import FastMCP` 会直接 ImportError。
下面用两级 try 把 1.x / 2.x 都接住，学生无感知。
"""
import os
import sys

# 数据文件按「脚本所在目录/data/生词表.csv」定位，不依赖当前工作目录
HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB = os.path.join(HERE, "data", "生词表.csv")

# ---------------------------------------------------------------- 版本自适应导入
try:
    from mcp.server.fastmcp import FastMCP          # mcp 1.x
except ImportError:
    try:
        from mcp.server import MCPServer as FastMCP  # mcp 2.x
    except ImportError:
        raise SystemExit(
            "未找到 MCP 服务端库。请先安装：pip install \"mcp[cli]\"\n"
            "（若使用 mcp 2.x，本文件会自动改用 MCPServer，无需改代码。）"
        )

import csv  # noqa: E402

mcp = FastMCP("hsk-tools")


def _rows():
    """读生词表，返回每行是一个 dict（词汇 / HSK等级 / 词性 / 释义 / 备注）。"""
    with open(VOCAB, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------------------- 工具 1 与 2（讲义骨架）
@mcp.tool()
def hsk_level(word: str) -> str:
    """查询某个词属于 HSK 几级。"""
    for row in _rows():
        if row["词汇"].strip() == str(word).strip():
            return "%s -> %s 级" % (word, row["HSK等级"])
    return "未找到 %s" % word


@mcp.tool()
def list_by_level(level: str) -> str:
    """列出某一 HSK 等级的全部词汇。"""
    out = [row["词汇"] for row in _rows() if row["HSK等级"] == str(level).strip()]
    return "、".join(out) if out else "该等级暂无词汇"


# ---------------------------------------------------------------- 工具 3（作业 2）
@mcp.tool()
def count_by_level(level: str) -> str:
    """统计某一 HSK 等级在生词表里有多少个词。

    Args:
        level: HSK 等级，纯数字，例如 3 表示 HSK 3 级
    """
    words = [row["词汇"] for row in _rows() if row["HSK等级"] == str(level).strip()]
    if not words:
        return "HSK %s 级共 0 个词（生词表里没有该等级的词）" % level
    return "HSK %s 级共 %d 个词：%s" % (level, len(words), "、".join(words))


if __name__ == "__main__":
    # 注意：stdio 传输时 stdout 是协议通道，不能往上 print（会污染 JSON-RPC 流），
    # 所以启动提示一律写 stderr——终端上看得到，协议不受影响。
    print("=" * 58, file=sys.stderr, flush=True)
    print("  HSK 学科工具 · MCP 服务端（%s）" % mcp.__class__.__name__, file=sys.stderr, flush=True)
    print("  工具：hsk_level / list_by_level / count_by_level", file=sys.stderr, flush=True)
    print("  数据：%s（只读，离线）" % VOCAB, file=sys.stderr, flush=True)
    print("=" * 58, file=sys.stderr, flush=True)
    print("  已启动，正在等客户端连接……（挂起不退出就是成功，Ctrl+C 停止）",
          file=sys.stderr, flush=True)
    mcp.run()
