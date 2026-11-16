# 第 9 周 · 智能体原理 —— 让 AI 决定「下一步做什么」

> 407P1122《人工智能在学习环境中的应用与实践》 · 第 9 周（2026-11-16）
> 本周把 W8 的「会答」升级成「会做」：模型自己决定调哪个工具，程序负责执行与安全边界。

## 功能

- **手写最小工具调用循环**（`tool_agent.py`，不用任何框架）：
  模型只输出「我要调哪个工具、参数是什么」，程序执行后把结果回喂，模型再作答。
- **4 个工具**：`get_time`（查当前时间）、`calc`（白名单 AST 安全四则运算）、
  `hsk_level`（查生词表 CSV 返回 HSK 等级）、`text_difficulty`（课文难度评估，课后作业 2 的第 4 个工具）。
- **安全边界**：工具名白名单（`TOOLS`）、参数类型校验、轮次上限强制收口、
  计算器**白名单 AST、绝不裸 eval**。
- **轨迹可查**：`--trace` 把「原始模型输出 → 解析结果 → 工具返回 → 最终回答」四段都打印出来，
  复现问题时先看这三段再改提示词。

## 怎么装

```bash
# 1) 依赖（本周只要两个）
pip install -r week09/requirements.txt

# 2) 模型端点二选一
#    A. 云端 DeepSeek：复制 week09/.env.example 为仓库根目录的 .env，填入 DEEPSEEK_API_KEY
#    B. 本机 Ollama（我用这条，8GB 无独显也能跑）：
ollama pull qwen2.5:1.5b
#       然后设两个环境变量（Windows）：
#       set DEEPSEEK_BASE_URL=http://localhost:11434/v1
#       set DEEPSEEK_MODEL=qwen2.5:1.5b
#       本机端点不校验密钥，客户端会用占位 key
```

## 怎么用

```bash
cd week09

python tool_agent.py                    # 复合问句：查「把」的等级 + 查当前时间
python tool_agent.py 帮我算一下 35*24 等于多少
python tool_agent.py --trace "把字是HSK几级"   # 打印完整调用轨迹
python tool_agent.py --demo             # 跑 3 条轨迹用的问句
python sec_check.py                     # 安全边界自检：越权表达式是否都被拒绝
```

## 已知问题

- **本机 1.5b 模型会漂**：同一条复合问句我跑了三次，三次行为不一样
  （两次完整、一次漏了 HSK 等级）。讲义说教师机 8B 模型也会「答一半」，
  我这个更小的模型问题更明显——**提示词只能降低概率，不能保证**。
  换云端 DeepSeek 会稳定很多。
- **本机端点不需要密钥**：`DEEPSEEK_BASE_URL` 指向 localhost 时客户端用占位 key，
  所以 `.env` 可以暂时是空的；但**云端必须填 `DEEPSEEK_API_KEY`**。
- **`text_difficulty` 是我自己加的第 4 个工具**（课后作业 2），
  覆盖率按「生词表里等级 ≤ 目标等级的词」算，
  **生词表只有 13 个词**，所以覆盖率偏低是词表小，不是课文难；
  真要评估得用完整生词表（如 W8 的 `week08/knowledge/生词表_第四级.csv`）。
- **计算器只支持数字与 `+ - * / ** %`**，函数、变量、字符串一律拒绝——
  这是安全红线（讲义第五节），不是功能缺失。
- `.env` / 密钥不入仓（红线）；提交前 `git status` 自查。

---

## 文件说明

| 文件 | 作用 |
|------|------|
| `tool_agent.py` | 主程序：4 个工具 + 容错解析 + 最小循环 + 轨迹打印 |
| `sec_check.py` | 安全边界自检（越权表达式是否都被拒绝） |
| `tool_trace.md` | **3 条调用轨迹 + 失败案例会诊 + 安全边界记录**（讲义第十节验收单） |
| `week10_preview.md` | 课后作业 3：W10 预习（Function Calling / MCP / 普通 API 三者辨析 + 期望接的 2 个外部工具） |
| `smolagents_mapping.md` | 课后作业 4（选做加分）：我手写的 60 行 ↔ smolagents 5 行映射表 |
| `data/生词表.csv` | 查等级与难度评估用的词表（13 词，含「把」= 3 级） |
| `data/愚公移山.txt` | 课文难度评估的素材 |
| `data/等级标准节选.txt` | 课程给的等级标准节选 |
| `.env.example` | 密钥模板（真实 .env 不入库） |
| `requirements.txt` | 依赖清单 |

## 本周产出对照验收单

| 验收项 | 在哪 |
|--------|------|
| tool_agent.py 可运行，3 个工具都能被模型自主点名调用 | `tool_trace.md` 轨迹 1/2/3（`hsk_level`、`get_time`、`calc` 三个都由模型自己点名） |
| 3 条调用轨迹记录齐全（问句 / 模型输出 / 工具返回 / 最终回答） | `tool_trace.md` 三节，每节四段俱全 |
| 复合问句能看到模型分别决定调 hsk_level 与 get_time | 轨迹 1（第 1 轮模型一次性点名两个工具，两条都执行了） |
| 计算器用白名单 AST，越权表达式被拒绝且留有记录 | `tool_trace.md`「安全边界记录」＋ `sec_check.py`（三种攻击全部拒绝） |
| git status 无 .env；全程 commit + push | `.env` 在 `.gitignore` 里；远端可见 `week09/` |

## 引用与致谢

- 工具调用循环的框架来自课程《第九次课讲义：智能体原理 —— 让 AI 决定「下一步做什么」》
  与随附的 W9 学生代码包（`tool_agent.py` 骨架）；我在其基础上加了
  第 4 个工具、轨迹打印与本机 Ollama 端点支持。
- 加分项对照的开源项目是 **Hugging Face `smolagents`**（Apache-2.0），
  仅阅读本地包源码对照思路，**未复制其代码**。
