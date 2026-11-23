# -*- coding: utf-8 -*-
"""demo_client.py —— 第 10 周最小客户端：亲眼看到「发现 → 调用」两步。

讲义第五节的脚本，我把它补成完整可运行版（加了 --interactive 交互模式，
和讲义里「课堂互动」那段对应）。

用法：
    cd week10_MCP
    python demo_client.py                # 跑一遍：发现工具 → 调用 hsk_level → 调用 list_by_level
    python demo_client.py --interactive  # 跑完之后进入循环，自己随便问

交互模式支持的问法：
    把 / 决定 / 商量      → 查等级
    3 / 3级有哪些词        → 列该等级的词
    把是几级 / 列出5级的词  → 同上（会从话里抠出关键词）
    q                    → 退出
"""
import asyncio
import os
import re
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = os.path.dirname(os.path.abspath(__file__))


def _server_params():
    """把服务端当子进程拉起：command + args，就是讲义片段 3 那份客户端配置的等价物。"""
    return StdioServerParameters(
        command=sys.executable,
        args=[os.path.join(HERE, "hsk_mcp_server.py")],
        env=dict(os.environ),
    )


async def main(interactive=False):
    params = _server_params()
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()

            # 第一步：发现 —— 列出服务端暴露的工具
            tools = await s.list_tools()
            print("=" * 60)
            print("第 1 步 · 发现工具")
            print("=" * 60)
            print("工具列表：", [t.name for t in tools.tools])
            for t in tools.tools:
                schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {}
                props = schema.get("properties", {}) or {}
                required = schema.get("required") or []
                desc = (t.description or "").splitlines()[0]
                print("  · %-16s %s" % (t.name, desc))
                for pname, ps in props.items():
                    print("      %-8s %-6s %s" % (
                        pname, ps.get("type", "?"),
                        "必填" if pname in required else "可选"))

            # 第二步：调用 —— 传参数，拿返回值
            print()
            print("=" * 60)
            print("第 2 步 · 调用工具")
            print("=" * 60)
            for name, args in (
                ("hsk_level", {"word": "把"}),
                ("list_by_level", {"level": "4"}),
                ("list_by_level", {"level": "1"}),
                ("count_by_level", {"level": "4"}),
            ):
                res = await s.call_tool(name, args)
                text = "".join(getattr(c, "text", "") for c in res.content)
                print("%s(%r) -> %s" % (name, args, text))

            if not interactive:
                return
            print()
            print("=" * 60)
            print("交互模式：输入词语查等级 / 输入等级列词汇 / q 退出")
            print("=" * 60)
            vocab = [t for t in tools.tools if t.name == "hsk_level"]
            while True:
                try:
                    q = input("\n你> ").strip()
                except (EOFError, KeyboardInterrupt):
                    print("\n再见。")
                    break
                if not q:
                    continue
                if q in ("q", "quit", "exit"):
                    print("再见。")
                    break
                await _answer(s, q, vocab)


async def _answer(session, q, _vocab_tools):
    """把一句自然提问翻译成一次工具调用（只做最简单的关键词判断）。"""
    # 「3」「3级」「列出5级的词」→ 列词汇
    m = re.search(r"(\d)\s*级", q) or re.fullmatch(r"(\d)", q)
    if m and ("级" in q or len(q) == 1):
        level = m.group(1)
        res = await session.call_tool("list_by_level", {"level": level})
        print("→ list_by_level(%r)：%s" % (level, res.content[0].text))
        return
    # 「把是几级」「查一下商量」→ 查等级
    word = None
    for cand in ("把字句", "愚公移山", "子子孙孙", "无穷无尽", "叩石垦壤", "寒暑易节",
                 "把", "决定", "商量", "感动", "坚持", "智叟", "愚公"):
        if cand in q:
            word = cand
            break
    if word:
        res = await session.call_tool("hsk_level", {"word": word})
        print("→ hsk_level(%r)：%s" % (word, res.content[0].text))
        return
    print("→ 没听懂要调哪个工具（服务端只暴露 hsk_level / list_by_level / count_by_level）")


if __name__ == "__main__":
    asyncio.run(main(interactive="--interactive" in sys.argv))
