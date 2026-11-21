# -*- coding: utf-8 -*-
"""mcp_client_demo.py —— 用一个客户端连上 hsk_mcp_server.py，走一遍「发现 → 调用」。

这是课上实战（25 分钟）我提前跑过的那两步，先自己确认一遍：

    第 1 步 · 发现：list_tools() 拿到服务端暴露的工具清单
                  （名字、说明、参数类型都来自 @mcp.tool() 的注解与 docstring）
    第 2 步 · 调用：call_tool() 传参数，服务端执行后回传结果

跑法（会自动把服务端拉起来，用 stdio 管道连过去）：
    python mcp_client_demo.py
"""
import asyncio
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "week09"))

from mcp import ClientSession, StdioServerParameters  # noqa: E402
from mcp.client.stdio import stdio_client  # noqa: E402


async def main():
    params = StdioServerParameters(
        command=sys.executable,
        args=[os.path.join(HERE, "hsk_mcp_server.py")],
        env=dict(os.environ),
    )
    print("=" * 62)
    print(" 第 1 步 · 连接服务端并「发现」工具")
    print("=" * 62)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            init = await session.initialize()
            # 2.x 用 snake_case（server_info / input_schema），1.x 用 camelCase，两边都兼容
            info = getattr(init, "server_info", None) or getattr(init, "serverInfo", None)
            print("已连接：%s %s" % (getattr(info, "name", "?"), getattr(info, "version", "?")))
            tools = await session.list_tools()
            print("服务端暴露 %d 个工具：" % len(tools.tools))
            for t in tools.tools:
                schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {}
                args = schema.get("properties", {}) if schema else {}
                print("  · %-18s 说明：%s" % (t.name, (t.description or "").splitlines()[0]))
                for pname, pschema in args.items():
                    print("        参数 %-10s 类型：%s%s" % (
                        pname, pschema.get("type", "?"),
                        ("（必填）" if pname in (schema.get("required") or []) else "")))

            print()
            print("=" * 62)
            print(" 第 2 步 · 调用工具")
            print("=" * 62)
            calls = [
                ("hsk_level", {"word": "把"}),
                ("hsk_standard", {"keyword": "词汇"}),
                ("text_difficulty", {"text": "惩山北之塞，出入之迂也。", "level": "5"}),
            ]
            for name, arguments in calls:
                res = await session.call_tool(name, arguments)
                text = "".join(getattr(c, "text", "") for c in res.content)
                print("  %s(%s) → %s" % (name, arguments, text.strip()[:160]))
                print()


if __name__ == "__main__":
    asyncio.run(main())
