# 第 10 周 · MCP 与工具生态（预习）

> 407P1122《人工智能在学习环境中的应用与实践》 · 第 10 周（2026-11-23 上课）· 预习
> 本周第一次接触「协议」：MCP 不是又一个库，而是**工具之间怎么互相认识的约定**。

## 功能

- **MCP 服务端**（`week10_MCP/hsk_mcp_server.py`）：用 `@mcp.tool()` 暴露三个学科工具
  （`hsk_level` 查 HSK 等级、`text_difficulty` 课文难度评估、`hsk_standard` 查等级标准节选），
  走 stdio 传输；**版本自适应**（mcp 1.x 用 `FastMCP`，2.x 用 `MCPServer`）。
- **MCP 客户端**（`week10_MCP/mcp_client_demo.py`）：连上服务端，走一遍
  「发现工具 → 调用工具」，并打印每个工具的**参数名、参数类型、是否必填**。
- **环境自检**（`env_check.py`）：一次查清解释器、mcp 库、W9 的底子、Ollama、云端密钥，
  最后给一行结论（`✔ 结论：可运行` / `✖ 结论：缺 …`）。
- **多步规划预览**（`week11_智能体/planner_agent.py`，选做）：把备课任务拆成 4 步再逐个执行。

## 怎么装

```bash
pip install "mcp[cli]"
# 国内网络慢就加镜像：
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple "mcp[cli]"
```

验证（两个至少一条输出 OK 即可）：

```bash
python -c "from mcp.server.fastmcp import FastMCP; print('mcp 1.x 路径 OK')"
python -c "from mcp.server import MCPServer; print('mcp 2.x 路径 OK')"
```

> 我这台机器装的是 **mcp 2.3.0**，所以第一条必然报
> `No module named 'mcp.server.fastmcp'. This is mcp 2.x, where FastMCP was renamed`——
> 这是正常的，第二条会输出 `mcp 2.x 路径 OK`。

## 怎么用

```bash
# 1) 先自检（打印解释器路径与结论行）
python week10\env_check.py

# 2) 起服务端（会「卡住」不退出 = 成功，在等客户端；Ctrl+C 停）
cd week10\week10_MCP
python hsk_mcp_server.py

# 3) 另开一个终端，连上去试一遍「发现 → 调用」
cd week10\week10_MCP
python mcp_client_demo.py

# 4) 选做：多步规划预览
cd week10\week11_智能体
python planner_agent.py            # 本地 Ollama（慢）
python planner_agent.py --plan     # 只看拆解，不执行（快）
python planner_agent.py --cloud    # 走云端（需 .env 里有关键词）
```

## 已知问题

- **stdio 传输时 stdout 是协议通道**，服务端不能往上 `print` 任何东西（会污染 JSON-RPC 流）；
  我的启动提示全部写 stderr。若照抄别人的示例在 `run()` 之前 print，客户端会握手失败。
- **mcp 1.x / 2.x 的 API 名字不一样**：`FastMCP` 在 2.x 改名 `MCPServer`；
  工具清单的字段也从 `inputSchema` 变成 `input_schema`（客户端要兼容两种）。
- **客户端起子进程需要命名管道**，某些受限环境（沙箱、某些 IDE 终端）会报
  `PermissionError: [WinError 5] 拒绝访问`——这是环境限制，不是代码问题，
  在普通 PowerShell 里跑就正常。
- **`env_check.py` 只报密钥「有没有」，绝不打印内容**（红线：密钥不入仓、不外传）。
- **本地模型是 `qwen2.5:1.5b`**：`qwen2.5:3b` 在我这台机器上下不下来
  （`r2.cloudflarestorage.com` 解析失败），1.5b 够跑通流程但稳定性一般。

---

## 文件说明

| 文件 | 作用 |
|------|------|
| `env_check.py` | 环境自检脚本（第 0/1/2 步的产物） |
| `week10_MCP/hsk_mcp_server.py` | MCP 服务端：三个 `@mcp.tool()` 工具 |
| `week10_MCP/mcp_client_demo.py` | MCP 客户端：发现 → 调用 |
| `week10_MCP/data/` | 生词表 / 等级标准节选 / 愚公移山原文（服务端读） |
| `week11_智能体/planner_agent.py` | 多步规划预览（选做） |
| `preview.md` | **预习作业本体**：三者辨析三句话 + 四步实测记录 + 验收对照 |
| `mcp_install.png` | 验收截图①：mcp 库验证命令输出 |
| `mcp_server.png` | 验收截图②：服务端启动后停在等待连接 |
| `planner.png` | 验收截图③（选做）：4 步拆解依次输出 |

## 与上一周的连接

W9 的 `week09/tool_agent.py` 里，工具清单是我手写的 `TOOLS` 字典，
工具怎么用是我在 `SYS` 提示词里手写的——
**模型的参数格式全靠提示词教，工具说明全靠我自己写**。

W10 换成 MCP 之后，工具清单、参数名、参数类型、必填项
**都是从函数的类型注解与 docstring 自动长出来的**，
客户端拿到就能直接用。这就是「协议」这一层替我省下的东西。
