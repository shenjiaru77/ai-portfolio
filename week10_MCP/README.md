# 第 10 周 · MCP 与工具生态

> 407P1122《人工智能在学习环境中的应用与实践》 · 第 10 周（2026-11-23）· 沈家如
> 本周把工具从「自己家的函数」搬到「标准化的服务」：
> W9 的 `TOOLS` 字典是我手写的点名簿，W10 的 MCP 服务端是工具侧的 USB-C 接口。

## 功能

- **MCP 服务端** [`hsk_mcp_server.py`](hsk_mcp_server.py)：用 `@mcp.tool()` 暴露三个学科工具
  - `hsk_level(word)` 查某个词属于 HSK 几级 → `把 -> 3 级`
  - `list_by_level(level)` 列出某一等级的全部词汇 → `把字句、商量、感动、坚持` / `该等级暂无词汇`
  - `count_by_level(level)` 统计某等级词数（作业 2 的第 3 个工具）→ `HSK 4 级共 4 个词：…`
- **最小客户端** [`demo_client.py`](demo_client.py)：把服务端当子进程拉起，走一遍「发现 → 调用」，
  并打印每个工具的**参数名、类型、是否必填**；带 `--interactive` 交互模式。
- **环境自检** [`env_check.py`](env_check.py)：一次查清解释器、mcp 库、W9 底子、Ollama、云端密钥，
  最后给一行结论（`✔ 结论：可运行` / `✖ 结论：缺 …`）。
- **版本自适应**：mcp 1.x 走 `FastMCP`、2.x 走 `MCPServer`，代码一份不改两边都能跑。

## 怎么装

```bash
python -m pip install "mcp[cli]"
# 国内网络慢就加镜像：
python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple "mcp[cli]"
```

验证（两条至少一条 OK 即可）：

```bash
python -c "from mcp.server import MCPServer; print('mcp 2.x 路径 OK')"
python -c "from mcp.server.fastmcp import FastMCP; print('mcp 1.x 路径 OK')"
```

> 我这台机器装的是 **mcp 2.3.0**，所以第一条输出 `mcp 2.x 路径 OK`，
> 第二条会报 `No module named 'mcp.server.fastmcp'. This is mcp 2.x, where FastMCP was renamed`——
> 这是正常的，不是装坏了。

## 怎么用

```bash
# 1) 先自检
python week10_MCP\env_check.py

# 2) 起服务端（会挂起不退出 = 成功，stdio 服务端在等客户端；Ctrl+C 停）
cd week10_MCP
python hsk_mcp_server.py

# 3) 另开一个终端，跑客户端：发现工具 → 调用
python demo_client.py
python demo_client.py --interactive      # 交互模式：输入「把」「3」「3级有哪些词」

# 4) 作业 4：多步规划预览（在 week11_智能体 目录）
cd ..\week11_智能体
python planner_agent.py                  # 本地 Ollama
python planner_agent.py --cloud          # 走云端（需 .env 里有 DEEPSEEK_API_KEY）
```

## 已知问题

- **stdio 传输时 stdout 是协议通道**，服务端不能往上 `print` 任何东西（会污染 JSON-RPC 流）；
  我的启动提示全部写 **stderr**。若照抄别人的示例在 `mcp.run()` 之前 print，客户端会握手失败。
- **mcp 1.x / 2.x 的 API 名字不一样**：`FastMCP` 在 2.x 改名 `MCPServer`；
  工具清单字段也从 `inputSchema` 变成 `input_schema`（客户端要兼容两种写法）。
- **工具的输出格式由服务端决定**：`hsk_level` 返回 `把 -> 3 级` 而不是 `把 是 3 级`，
  客户端和模型都改不了——这正是「能力边界在服务端」的体现，不是 bug。
- **生词表只有 13 个词**（课程 W9 学生代码包的 `data/生词表.csv`），
  所以 `list_by_level("1")` 返回「该等级暂无词汇」是正确行为，不是查询失败。
- **`env_check.py` 只报密钥「有没有」，绝不打印内容**（红线：密钥不入仓、不外传）。

---

## 文件说明

| 文件 | 作用 |
|------|------|
| [`hsk_mcp_server.py`](hsk_mcp_server.py) | MCP 服务端：三个 `@mcp.tool()` 工具 + 版本自适应 |
| [`demo_client.py`](demo_client.py) | 最小客户端：发现 → 调用（含 `--interactive`） |
| [`mcp_practice.md`](mcp_practice.md) | **实验 3 交付物**：配置记录 + 调用证据 + 三者辨析 |
| [`m1_protocol_draft.md`](m1_protocol_draft.md) | 作业 3：M1 会话协议草案（事件字段 / 状态机 / 权威与幂等 / 断线语义） |
| [`preview.md`](preview.md) | 课前预习记录：四步实测 + 三者辨析 + 验收对照 |
| [`env_check.py`](env_check.py) | 环境自检脚本 |
| [`data/生词表.csv`](data/生词表.csv) | 服务端只读的数据源（13 词，含「把」= HSK 3 级） |
| `mcp_install.png` | 验收截图①：mcp 库验证命令输出 |
| `mcp_server.png` | 验收截图②：服务端启动后停在等待连接 |
| `mcp_client.png` | 验收截图③：客户端列出的工具清单与四次调用结果 |

多步规划（作业 4）在 [`../week11_智能体/`](../week11_智能体/)：

| 文件 | 作用 |
|------|------|
| [`planner_agent.py`](../week11_智能体/planner_agent.py) | 把「备一节《愚公移山》」拆成 4 步并逐步执行 |
| [`planner.png`](../week11_智能体/planner.png) | 4 步拆解 + 第 1 步展开的真实运行截图 |

## 本周产出对照离场验收单（讲义第九节）

| 验收项 | 在哪 |
|--------|------|
| mcp 库装好，服务端能启动（挂起等待连接即为成功） | `mcp_install.png` + `mcp_server.png` |
| 客户端能列出 `hsk_level` / `list_by_level` 两个工具 | `mcp_client.png`（工具列表：`['hsk_level', 'list_by_level', 'count_by_level']`） |
| `hsk_level("把")` 返回「把 -> 3 级」，`list_by_level` 能按等级查询 | `mcp_client.png` 第 2 步四行输出 |
| `mcp_practice.md` 三样齐全：配置记录、调用证据、三者辨析 | [`mcp_practice.md`](mcp_practice.md) 三节 |
| git status 无 .env；commit + push，远端可见 week10_MCP/ 下的文件 | 远端 `week10_MCP/` |

## 课后作业对照（讲义第十节）

| 作业 | 要求 | 在哪 |
|------|------|------|
| 作业 1 | 补全 `mcp_practice.md`：配置记录 + 调用证据 + 三者辨析 | [`mcp_practice.md`](mcp_practice.md) |
| 作业 2 | 加第 3 个工具并写清输入输出 | `count_by_level`，见 [`mcp_practice.md`](mcp_practice.md) 第四节 |
| 作业 3 | M1 会话协议草案（四小节，一页） | [`m1_protocol_draft.md`](m1_protocol_draft.md) |
| 作业 4 | 跑通 `planner_agent.py`，留运行截图 | [`../week11_智能体/planner.png`](../week11_智能体/planner.png) |

## 安全红线（讲义第七节）

- 本周服务端**只读本地 `data/生词表.csv`**，不发任何网络请求——自己写工具只碰该碰的数据
- `.env` / 任何真实密钥都没有出现在代码、文档和截图里
- **MCP 服务端是别人写的代码，跑在你机器上就能读你的文件、发网络请求**：
  接第三方 MCP 服务之前先看它要干什么，这是本周新增的红线
