# 第 10 周预习单作业：MCP 与工具生态

> 课程《人工智能在学习环境中的应用与实践》 · 第 10 周（2026-11-23 上课）· 沈家如
> 预习单原文：《第十周预习单_MCP与工具生态》
> 本文件是我按预习单四步做下来的**真实记录**：
> 命令、报错原文、截图都在，结论行也照抄了 `env_check.py` 的输出。

---

## 一、三者辨析（预习单第 4 步，各 20 字以内）

> 预习单要求「拿一张纸写下三句话」，课上互查用。下面是我写的版本。

1. **Function Calling**：模型侧的机制，让模型决定「调哪个工具、传什么参数」。
2. **MCP**：工具侧的协议，让不同来源的工具用同一份清单被认识。
3. **普通 API 调用**：程序写死调哪个服务，模型不参与决策。

**我的一句话总结**：普通 API 是「我调你」，Function Calling 是「模型说调谁、我执行」，
MCP 是「别人把工具按统一协议送来」。

**我的自评（怕的是没想过）**：
第 1、2 句我写得比较确定，因为 W9 我手写的就是 Function Calling 那一层
（`TOOLS` 字典 + 模型输出 JSON + 我执行 + 回喂）；
第 3 句最容易混——我的理解是「本质区别在**决策权归谁**」：
普通 API 调用里决策权 100% 在程序员（代码写死 URL 与参数）；
Function Calling 里决策权交给模型，但**执行权与安全边界仍在程序员**；
MCP 不改变决策权的归属，它改变的是**工具从哪来、怎么被认识**。

---

## 二、四步预习的实测记录

### 第 0 步 · 确认我在用哪个 Python

```
$ python week10\env_check.py
  当前解释器：C:\Users\shenj\AppData\Local\Programs\Python\Python311\python.exe
  版本：3.11.0
  （后面所有 python 命令都要用这一个解释器）
```

**我的情况**：用的是系统 Python 3.11（`Python311\python.exe`），
不是 VS Code 工作区自带的 `.venv`。
**这一步不能跳**：我第一反应是想建个新虚拟环境装 `mcp`，
但 `env_check.py` 提醒我「装库和跑脚本必须是同一个 python」，
所以我最后选择**装在系统 Python 里**，并且全程用 `python`（同一个解释器）跑所有脚本。

### 第 1 步 · 确认上一周的底子还在

```
  [OK]   week09/tool_agent.py 可导入
  [OK]   工具函数自检：calc('35*24') = 840
  [OK]   工具函数自检：hsk_level('把') = 把 是 3 级
  [OK]   工具函数自检：get_time() = 2026-11-22 00:21:44.869325
  [OK]   工具数量：4 个（get_time、calc、hsk_level、text_difficulty）
```

顺手跑了一句 W9 的问句（`'把'是 HSK 几级`），模型仍然自己点名 `hsk_level` 并返回「把 是 3 级」，
**上一周的底子完好**，可以直接进 MCP。

### 第 2 步 · 装 mcp 库

第一次后台装没动静（默认源卡住），换成清华镜像后一次成功：

```
$ python -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple "mcp[cli]"
Successfully installed attrs-26.1.0 cffi-2.1.1 cryptography-50.0.2 jsonschema-4.26.0
jsonschema-specifications-2025.9.1 mcp-2.3.0 mcp-types-2.3.0 opentelemetry-api-1.45.2
pycparser-3.12 pyjwt-2.15.1 python-multipart-0.0.34 pywin32-312 referencing-0.37.0
sse-starlette-3.7.0 starlette-1.10.0 uvicorn-0.54.0
```

验证（预习单给了两条命令，两个至少一条 OK 即可）：

```
PS> python -c "from mcp.server import MCPServer; print('mcp 2.x path OK')"
   （预习单要求的口令是「mcp 2.x 路径 OK」，此处用 ASCII 以免控制台字形缺失）
mcp 2.x path OK

PS> python -c "from mcp.server.fastmcp import FastMCP; print('mcp 1.x path OK')"
   （mcp 2.x 里 FastMCP 已改名 MCPServer，这条必然报 ModuleNotFoundError）
ModuleNotFoundError: No module named 'mcp.server.fastmcp'. This is mcp 2.x, where
FastMCP was renamed to MCPServer (from mcp.server.mcpserver import MCPServer) …

PS> pip show mcp
Name: mcp
Version: 2.3.0
```

**截图**：`week10/mcp_install.png`（真实终端截图）。

**我的版本是 mcp 2.3.0**——和讲义里「教师机 2026-11-17 实测为 2.x 环境」一致，
所以 `FastMCP` 那条命令必然失败，这是**正常的**，不是装坏了。
我的服务端代码因此写成**版本自适应**（1.x 走 `FastMCP`，2.x 走 `MCPServer`）。

### 第 3 步 · 跑起 MCP 服务端

```
$ cd week10\week10_MCP
$ python hsk_mcp_server.py
==============================================================
  HSK 学科助手 · MCP 服务端
  mcp 2.x（MCPServer）
  暴露的工具：hsk_level / text_difficulty / hsk_standard
  生词表：...\week10\week10_MCP\data\生词表.csv
==============================================================
  正在以 stdio 方式等待客户端连接……（卡住不退出就是成功，Ctrl+C 停止）
```

**截图**：`week10/mcp_server.png`（真实终端截图，停在「等待客户端连接」状态，不退出不报错 ✅）。

**我自己写的服务端**（讲义里的骨架是 57 行，我按同样的形状写，并加了一个细节）：
**stdio 传输时 stdout 是协议通道，不能往上 print 任何东西**，否则会污染 JSON-RPC 流。
所以我的启动提示全部写 **stderr**，终端上照样看得到，服务端也照样能正常握手。

**顺带跑通了课上那 25 分钟实战的两个动作**（我提前试了一遍）：
`week10/week10_MCP/mcp_client_demo.py` 会把服务端拉起来，用 stdio 管道连上去：

```
 第 1 步 · 连接服务端并「发现」工具
已连接：hsk-assistant
服务端暴露 3 个工具：
  · hsk_level          说明：查课程生词表里词语的 HSK 等级。
        参数 word       类型：string（必填）
  · text_difficulty    说明：评估一段课文的难度：给出生词覆盖率与超纲词列表。
        参数 text       类型：string（必填）
        参数 level      类型：string
  · hsk_standard       说明：在《国际中文教育中文水平等级标准》节选里检索关键词所在的段落。
        参数 keyword    类型：string（必填）

 第 2 步 · 调用工具
  hsk_level({'word': '把'}) → 把 是 3 级
  hsk_standard({'keyword': '词汇'}) → 一、语言量化指标总表（音节 / 汉字 / 词汇 / 语法）……
  text_difficulty({'text': '惩山北之塞，出入之迂也。', 'level': '5'}) → 课文 10 字；生词覆盖率 0.0%……
```

**这一步让我真正看见了 MCP 的价值**：客户端拿到的工具清单里，
**工具名、说明、参数名、参数类型、哪些必填** 全都有——
这些信息不是我手写提示词教给模型的，而是**从函数的类型注解和 docstring 里自动长出来的**。
W9 我在 `SYS` 里手写「hsk_level（查生词 HSK 等级，如 hsk_level('把')）」，
还得祈祷模型别把 `args` 写成字符串；现在参数结构是协议保证的。

**预习单里的那个自问**：「客户端怎么知道 `hsk_level` 接受什么参数？」
——答案就是**类型注解**：`def hsk_level(word: str) -> str`。
MCP 把这个注解翻译成了工具清单里的 `{"word": {"type": "string"}}` 和 `required: ["word"]`。

---

## 三、预习进阶（选做）：多步规划

`week10/week11_智能体/planner_agent.py`：把「备一节《愚公移山》综合课」拆成 4 个有序步骤，再逐个执行。

- 走统一入口 `week06_双引擎/llm.py`（本地优先、云端兜底）
- `python planner_agent.py` 走本地 Ollama；`--cloud` 走云端；`--plan` 只看拆解不执行

**我的实跑输出**（本地 `qwen2.5:1.5b`，纯 CPU，5 次模型调用约 4 分钟）：

```
── 第 1 步 · 模型给出的计划（原始输出）──
{"steps": ["准备课文及教学大纲", "设计活动方案", "编写教案", "制作教学课件"]}

── 解析出的执行计划（4 步）──
  1. 准备课文及教学大纲
  2. 设计活动方案
  3. 编写教案
  4. 制作教学课件

执行第 1 / 4 步：准备课文及教学大纲
在准备《愚公移山》综合课的过程中，我会首先进行以下步骤：
1. 收集和整理课文：…
2. 制定教学大纲：…
…
```

**截图**：`week10/planner.png`（4 步拆解 + 第 1 步的展开输出）。

**我的观察**：机制上它跑通了——**先出一份 4 步计划，再逐步执行**，
这正是讲义说的「先想清楚再动手」；
但内容质量不行（1.5b 在纯 CPU 上给的备课方案比较套话，
甚至把「惩山北之塞」这类文言词当成现代生词处理）。
所以我把它定位成**机制的演示**，不是可以直接拿去上课的教案。
真正要用的备课方案，还是 W8 我写的那两份（`week08/knowledge/教案_第七周_愚公移山.md` 等）。

---

## 四、预习验收对照（预习单第四节）

| 交什么 | 我的产出 | 状态 |
|--------|---------|------|
| mcp 库装好 · 验证命令输出截图 | `week10/mcp_install.png`（`python -c "from mcp.server import MCPServer; print('mcp 2.x 路径 OK')"`） | ✅ |
| 服务端跑起 · 启动后终端截图 | `week10/mcp_server.png`（停在「等待客户端连接」，不退出不报错） | ✅ |
| 三者辨析三句话 | 本文第一节（三句，各 20 字以内） | ✅ |
| planner 预习截图（选做但推荐） | `week10/planner.png`（4 步拆解依次输出） | ✅ |

## 五、我为课上准备的装备与两个还没解决的问题

**装备**：`mcp` 库已装、`hsk_mcp_server.py` 能跑、客户端已能连上并调用 3 个工具；
上一周的 `week09/tool_agent.py` 完好（`env_check.py` 全绿）。

**问题 1 · 我的云端密钥仍然不可用**：`.env` 里那把 MiniMax key 在四个域名上都是 401，
所以 `--cloud` 这条路我走不通；本周全部跑在本地 Ollama 上。
课上如果要用云端演示，得先有一把有效的 `DEEPSEEK_API_KEY`。
（`env_check.py` 会只报「有没有」而不打印内容，这点我特意做了。）

**问题 2 · 我这台机器装不了 `qwen2.5:3b`**：下载时 `dd20bb891979...r2.cloudflarestorage.com`
解析失败（`no such host`），1.9GB 只下了 22% 就断了。
所以本地模型还是 `qwen2.5:1.5b`——它够跑通本周的流程，但稳定性一般
（W9 记录里同一条问句三次行为不同）。

**问题 3 · 一个我还没想通的问题**：MCP 解决的是「工具从哪来」，
那**模型怎么知道有 MCP 这个东西**？
W9 是我在 `SYS` 里手写工具清单；W10 客户端从协议拿到清单之后，
是谁把它变成模型看得懂的东西？是我的程序要再翻译成提示词，
还是 MCP 客户端库直接用上模型的原生 tool calling？
这个我想在课上问清楚——**它决定了「协议标准化」到底替我省了多少事**。
