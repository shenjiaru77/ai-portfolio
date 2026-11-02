# 第七周 · RAG 入门 —— 让 AI 基于你的资料回答

> 课程：407P1122《人工智能在学习环境中的应用与实践》 · 第 7 周（2026-11-02）
> 本周文件夹：`week07_RAG/`，与往周完全独立，不混放。

## 一、本周一句话

> 大模型不知道你的课本。《等级标准》里 HSK4 到底要多少词，模型只能「合成」一个最顺口的答案（幻觉）；
> RAG 的思路是：先到你的资料里**检索**出原文，再让模型**照着资料说**。

## 二、离场验收单对照（讲义第七节）

| 讲义验收项 | 本周落点 | 状态 |
|---|---|---|
| `rag_qa.py` 四步齐全：加载 → 分块 → 向量化 → 检索 → 生成 | `rag_qa.py`：`load_documents()` → `split_documents()` → `embed_texts()` → `retrieve()` → `rag_qa()` | ✅ |
| 生成环节确实复用了 `llm.ask()`（不是新写一套调模型） | `rag_qa.py` 只 `from llm import LLM`，生成走 `llm.ask(prompt, prefer=...)`；prefer 与双向回退全部继承 | ✅ |
| 幻觉对照表 ≥3 组，裸答与 RAG 答差距肉眼可见 | `hallucination_log.md` 共 6 组，四列齐全 | ✅ |
| 检索到的段落与问题真的相关（不是随便 top-k） | `hallucination_log.md` 每组附检索片段原文与相似度；`rag_qa.py retrieve` 可复现 | ✅ |
| 提示词写了「资料中没有的内容就如实说」 | `rag_qa.py` 的 `PROMPT_TEMPLATE` 第 1 句就是这一句 | ✅ |
| `git status` 无 `.env`；已 commit 并 push | `.env` 在仓库根目录且被 `.gitignore` 排除；提交记录见课程群 | ✅ |

## 三、文件清单

| 文件 | 作用 |
|---|---|
| `rag_qa.py` | 本周主程序：RAG 四步 + 命令行（build / retrieve / ask / compare） |
| `data/等级标准节选.txt` | 知识库语料：把《国际中文教育中文水平等级标准》(GF 0025—2021) 的关键数字整理成 7 节 |
| `hallucination_log.md` | **幻觉对照表**：6 组「裸答 vs RAG 答」四列对照 + 小模型/大模型裸答对比 + 200 字反思 |
| `homework_w8_preview.md` | 作业 3：第 8 周阶段项目「学科智能问答助手 v1.0」的目录结构与待补功能清单 |
| `chroma_db/` | 向量库产物（**已 gitignore**，可 `build` 重建，不入库） |

## 四、怎么跑（4 条命令）

```bash
# 0) 准备：在仓库根目录确认 .env 里有密钥（云端引擎要用）；本地引擎不需要
ollama pull nomic-embed-text        # 拉嵌入模型（讲义第 2 步，最容易忘的一步）

# 1) 建库：加载 → 分块 → 向量化 → 入库
python week07_RAG/rag_qa.py build
python week07_RAG/rag_qa.py build --rebuild   # 换过语料文本时必须 rebuild

# 2) 检索：先看看召回来的片段对不对
python week07_RAG/rag_qa.py retrieve "HSK4 需要掌握多少词汇？"

# 3) 问答：检索 + 生成（prefer 决定先走哪个引擎）
python week07_RAG/rag_qa.py ask "HSK4 需要掌握多少词汇？" local
python week07_RAG/rag_qa.py ask "HSK4 需要掌握多少词汇？" api

# 4) 对照：一次产出幻觉对照表的一组素材（裸答 + 片段 + RAG 答）
python week07_RAG/rag_qa.py compare "HSK4 需要掌握多少词汇？" api
```

> 所有命令都从**仓库根目录**运行；`week07_RAG/rag_qa.py` 自己会把根目录塞进 `sys.path`，
> 所以在 `week07_RAG/` 目录里运行也一样能找到 `weekpath` 和 `llm`。

## 五、RAG 四步 ↔ 代码位置

| 步骤 | 讲义要求 | 本周代码 | 说明 |
|---|---|---|---|
| ① 加载 | 把学科文本读进程序 | `load_documents()` | 读 `data/等级标准节选.txt`（`weekpath.data_path` 定位，不依赖当前目录） |
| ② 分块 | 约 500 字、重叠 50 字、记来源 | `split_documents()` | 切分逻辑与 `RecursiveCharacterTextSplitter` 同思路：先按段、再按行、最后按字数硬切并保留重叠 |
| ③ 向量化 | `nomic-embed-text` 本地嵌入 | `embed_texts()` | 调 Ollama `/api/embed`；nomic 是检索模型，入库加 `search_document:` 前缀、提问加 `search_query:` 前缀 |
| ④ 检索 | top-k 相似片段 | `retrieve()` | 余弦相似度排序取 top-3；讲义用 Chroma 自动完成 |
| ④ 生成 | 拼进提示词交给 `llm.ask()` | `rag_qa()` | `build_prompt()` 强制写明「资料中没有的内容就如实说『资料中未提及』」 |

## 六、两种向量库后端（自动选择，接口一致）

| 后端 | 依赖 | 什么时候用 |
|---|---|---|
| **LangChain 后端**（讲义标准形态） | `langchain-community` `langchain-text-splitters` `langchain-ollama` `langchain-chroma` | 装上了就自动用它：`TextLoader` + `RecursiveCharacterTextSplitter` + `OllamaEmbeddings` + `Chroma` |
| **轻量后端**（降级方案） | 只需 `requests` + `numpy`（本机已有） | 装不上 chromadb（包体大、本机 8GB 内存）时自动接管：JSON 存向量 + 手动余弦相似度 |

两条路径用的是**同一个嵌入模型 `nomic-embed-text`、同一套分块参数（500/50）、同一个 top-k**，
所以检索思路完全一致；`get_retriever()` 先 `import langchain_chroma`，
ImportError 或任何异常都自动退回轻量后端并打印原因——**换机器、换机房都不会卡在装包上**。

> 本机实测：`pip install langchain-community langchain-text-splitters langchain-ollama langchain-chroma`
> 因 chromadb 依赖体量大、网络慢，**在本周实验期间未装完**，因此本周全部实验数据都跑在**轻量后端**上。
> 老师/同学的机器如果装齐了，`rag_qa.py` 会自动切到 LangChain 后端，命令不用改。

## 七、讲义第六节的五个坑（逐条对照）

| 坑 | 我怎么解决的 | 证据 |
|---|---|---|
| 嵌入模型没 pull 下来 | `ollama pull nomic-embed-text`（274 MB，本机已拉好）；`embed_texts()` 超时 120 秒并打印明确错误 | `ollama list` 可见 `nomic-embed-text:latest` |
| `from llm import LLM` 找不到 | 靠根目录 `weekpath.py` 注册各周目录进 `sys.path`（固定三行），**不手写相对路径** | `rag_qa.py` 第 24–28 行 |
| 检索段落不相关 | `k=3`、`chunk_size=500`；嵌入模型与语料都是中文 | `hallucination_log.md` 每组都贴了片段原文与相似度（0.63–0.69） |
| `chroma_db` 残留旧数据 | 换文本必须 `build --rebuild`；`get_retriever(rebuild=True)` 强制重建 | `rag_qa.py` 的 `cmd_build` |
| 答案还像裸答 | 提示词第一句就限定「资料中没有的内容就如实说『资料中未提及』」，并要求标注【依据N】 | `PROMPT_TEMPLATE` |

## 八、本周踩过的额外坑（不在讲义里）

1. **`data_path()` 一开始解析错了目录**：`sys._getframe(1)` 取的是「调用 `data_path` 的那一帧」，
   如果再多包一层函数就会拿错 `__file__`，语料路径跑到仓库根目录去。已改成在 `data_path` 内部直接取帧。
2. **本地 0.5b 模型连检索都救不回来**：裸答把 HSK 说成「英语水平测试」，RAG 答竟然说「资料中未提及」——
   明明片段里有「四级 1200 词」。结论：**RAG 能压幻觉，但压不动模型本身的理解能力**，
   所以本周的对照表主表用云端模型，本地模型的结果单列一组，正好说明「RAG 不是万能药」。
3. **云端 max_tokens 给不够就返回空字符串**（W5 就踩过）：MiniMax-M2.7 的 `<think>` 会吃掉额度，
   `rag_qa.py` 的 `default_max_tokens()` 给 api 引擎默认 2000。

## 九、作业

| 作业 | 要求 | 本周做到哪 |
|---|---|---|
| 作业 1 | 补全 `rag_qa.py` 并跑通；进阶二选一：每段记来源并让答案附出处 / 支持多轮追问 | 两项都做了：`split_documents()` 给每段记 `source`+`chunk_id`，提示词要求标注【依据N】，答案后附引用片段；`build_prompt(..., history=)` 支持把上一轮拼进上下文 |
| 作业 2 | 幻觉对照表扩到 ≥5 组；补「裸答小模型 vs 裸答云端大模型」对比；写 200 字「什么情况必须用 RAG、什么情况裸答就够」 | `hallucination_log.md`：6 组 + 小模型/大模型裸答对比表 + 200 字反思 |
| 作业 3 | 预习阶段项目 v1.0：列出项目目录结构与要补齐的功能 | `homework_w8_preview.md` |

## 十、密钥与安全

- 云端引擎读仓库根目录 `.env` 的 `MINIMAX_API_KEY`；**`.env` 已被 `.gitignore` 排除，永远不入库**。
- 嵌入模型走本地 Ollama，**语料文本不出本机**——这是选本地嵌入而不是云端嵌入的直接理由。
- 本周不新增任何密钥文件；`git status` 里没有 `.env`。
