# 学科智能问答助手 v1.0

> 第 8 周 · 阶段项目一 ｜ 课程：407P1122《人工智能在学习环境中的应用与实践》
> 把前三周的积木装成一个能交付、能复现、能演示的助手。

## 功能

- 基于 RAG 的学科问答：先查我的学科资料，再照着资料作答，答案带【依据N】出处。
- 一个 `use_rag` 开关就能切换两种模式：`True` 基于资料（查了再答）、`False` 纯对话（直接问）。
- 一个 `prefer` 参数就能切换引擎：`local` 走本地 Ollama，`api` 走云端；本地挂了会自动回退云端。
- 知识库 5 份：等级标准节选 / 第四级生词表 / 把字句讲义 / 《愚公移山》教案 / 购物教案。

## 怎么装

```bash
# 1) 装依赖（在仓库根目录执行）
pip install -r requirements.txt

# 2) 拉两个本地模型（对话模型 + 嵌入模型）
ollama pull qwen2.5:0.5b
ollama pull nomic-embed-text

# 3) 配置密钥：把 .env.example 复制成 .env，填入自己的密钥
#    Windows PowerShell：Copy-Item .env.example .env 后用记事本编辑
#    仓库根目录已经有 .env 的话这一步跳过（.env 不会被提交）

# 4) 建索引（分块 → 向量化 → 入库），只需做一次
cd week08
python assistant_v1.py --build
```

## 怎么用

```bash
cd week08

python assistant_v1.py                                    # 三问三答（默认演示）
python assistant_v1.py "把字句的教学难点有哪些"             # 单次提问（基于资料）
python assistant_v1.py --no-rag "HSK4 词汇量要求是多少"     # 纯对话模式（不查资料）
python assistant_v1.py --prefer api "HSK4 词汇量要求是多少"  # 走云端引擎
python assistant_v1.py --chat                              # 交互模式
```

交互模式里：`/rag` 开关检索、`/prefer` 切引擎、`/exit` 退出。

## 已知问题

- **没启动 Ollama 或没拉嵌入模型时，基于资料的模式会报错**；可加 `--prefer api` 走云端，
  但云端只负责生成答案，**检索仍在本地**，所以 `nomic-embed-text` 还是要先拉下来。
- **本地 0.5b 模型的答案质量有限**：涉及推理的句子可能不准确，课堂演示建议用 `--prefer api`，
  或按讲义把 `LOCAL_MODEL` 环境变量换成本地更大的模型。
- **知识库目前只有 5 份资料**，问不到的内容会明确说「资料中未提及」，不会瞎编——
  这是刻意的行为，不是缺陷。
- **索引是一次性建好的**：改了 `knowledge/` 下的文件要重新 `python assistant_v1.py --build`，
  否则检索到的还是旧内容。
- 本机是 8GB 内存无独显，走的是轻量向量库（requests + numpy 手算余弦相似度）；
  装了 langchain + chromadb 会自动切换到官方那套（`rag_qa.py` 里两个后端接口一致）。
- **云端额度用完会报 429**（`已达到 Token Plan 用量上限`）：这时 `--prefer api` 会被双引擎
  自动回退到本地模型，答案质量随之下降；换一个有效的 `MINIMAX_API_KEY` 或在额度内使用即可。
  检索始终在本地做，云端只负责「写答案」这一步。
- **langchain + chroma 那条后端原来只支持单个语料文件**（`TextLoader` 一次读一个）；
  本周知识库是 5 个文件，所以第七周的 `rag_qa.py` 补了目录加载：`RAG_CORPUS_DIR`
  指向 `knowledge/` 时逐个文件读入、来源写进 metadata。装齐 langchain 也不会再退回轻量后端。

---

## 这是怎么组装的（讲义第三节：三块积木 + 一层粘合）

| 积木 | 来自 | 在本项目里负责 |
|------|------|--------------|
| 提示词库 | 第二周 `prompt-library/`（8 个模板） | `prompts.py`：定人设（你是谁 / 面向谁 / 要求什么）+ 分场景说话方式 + 出处要求 |
| 双引擎 | 第六周 `week06_双引擎/llm.py` | `LLM().ask()`：本地优先、云端兜底、双向回退、失败重试 |
| 知识库 | 第七周 `week07_RAG/rag_qa.py` | `retrieve()` 找资料 + `build_prompt()` 拼提示词，答案可附出处 |
| **粘合层** | **本周 `assistant_v1.py`** | **只做接线：一个 `answer()` 把上面三块串起来，外加 `use_rag` 与 `prefer` 两个开关** |

关键点：**组装 ≠ 重写**。`assistant_v1.py` 里没有一行检索代码，也没有一行调用模型代码，
它只负责「先 retrieve → 再 build_prompt → 最后 ask」这个顺序。

## 文件说明

| 文件 | 作用 |
|------|------|
| `assistant_v1.py` | 粘合层：主程序，三问三答 + 交互模式 |
| `prompts.py` | 第二周积木的落地：人设与场景提示词 |
| `knowledge/` | 知识库 5 份学科资料 |
| `answer_log.md` | 演示记录：≥3 个学科问题，含问题 / 模式 / 引擎 / 输出摘要 / 点评 |
| `rag_pipeline_map.md` | 官方 RAG 流水线 ↔ 我的代码 5 行映射表（讲义全员最低要求） |
| `requirements.txt` | 依赖清单 |
| `.env.example` | 密钥模板（真实 .env 不入库） |

## 知识库说明

| 文件 | 内容 | 覆盖的问题类型 |
|------|------|--------------|
| `等级标准节选.txt` | 等级与级别、分级词汇量、汉字表、听说读写、HSK 口语听力级别、笔试结构与时长 | 数字指标类（如 HSK4 词汇量 1200） |
| `语法点_把字句.md` | 结构、构成条件、与被字句对应、四个常见错误、教学建议、练习题 | 语法难点类 |
| `教案_第七周_愚公移山.md` | 教学目标、关键句、三层练习、常见误解 | 课文活动设计类 |
| `教案_第八周_购物.md` | 45 分钟完整教案 | 教案生成类 |
| `生词表_第四级.csv` | 30 个 HSK 4 级词 + 教学提示 | 词汇讲解类 |

资料来源：《国际中文教育中文水平等级标准》(GF 0025—2021) 课堂节选 + 本人自编讲义与教案。

## 本周产出清单（对照讲义第十节离场验收单）

| 验收项 | 在哪 |
|--------|------|
| assistant_v1.py 可运行，三问三答都有回答 | `answer_log.md` 三条记录，每条含一次成功输出 |
| use_rag 开关、prefer 引擎参数都有效 | `answer_log.md` 里同一问题开/关 RAG 的对比记录 |
| README 四段式齐全 | 本文「功能 / 怎么装 / 怎么用 / 已知问题」 |
| requirements.txt 列齐依赖 | `requirements.txt` |
| git tag v1.0 已打并 push --tags | 远端标签页可见 v1.0 |
| 网页端 Release 已发布 | 远端 Releases 页可见 v1.0 |
| git status 无 .env；全程 commit + push | `.env` 在 `.gitignore` 里，未入库 |
| 官方 RAG 流水线 5 行映射表已记下 | `rag_pipeline_map.md` |
