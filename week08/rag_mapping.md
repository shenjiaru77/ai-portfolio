# 官方 RAG 流水线 ↔ 我的代码（5 行映射表）

> 讲义《第 8 周开源对照 · 学生动手任务单》第 2 步：一张 5 行映射表，放进 `week08/rag_mapping.md`。
> **第三列写的是我自己仓库里真实存在的函数名 / 类名 / 参数值**，
> 不是从讲义表格里抄的——每一条都能在下面指到的文件里搜到。
> 对照对象：LangChain 官方 Retrieval 文档（读数见 `read_notes.md`）
> 与 Datawhale llm-universe 第一部分 C3「搭建向量知识库」/ C4「构建 RAG 应用」。
> **只迁移思路，未复制任何一行官方或 llm-universe 的代码。**

| # | 官方流水线 | llm-universe 对应章节 | 我的代码（第三列 = 真实函数名与参数） |
|---|-----------|------------------|----------------------------|
| 1 | **Load + Split** 加载与分块 | C3「3.3 数据处理：源文档选取 / 数据读取 / 数据清洗 / 文档分割」 | `week07_RAG/rag_qa.py` 的 `load_documents(corpus=None)`（我自己的 loader：传目录就把 `week08/knowledge/` 下 5 个文件全部读进来并记录来源；装了 langchain 时改走 `TextLoader`）＋ `split_documents(docs, chunk_size=CHUNK_SIZE=500, chunk_overlap=CHUNK_OVERLAP=50)`（对应官方 `Text splitters` 的 `RecursiveCharacterTextSplitter`）。语料文件 5 份：`等级标准节选.txt`（4028 B）、`语法点_把字句.md`（3452 B）、`教案_第七周_愚公移山.md`（4783 B）、`教案_第八周_购物.md`（4719 B）、`生词表_第四级.csv`（2022 B），共 7851 字 → 切 19 段 |
| 2 | **Embed + Store** 向量化入库 | C3「3.1 向量及向量数据库」＋「3.4 搭建并使用向量数据库」 | `embed_texts(texts, model=EMBED_MODEL, is_query=False)`，模型 `nomic-embed-text`，走本机 Ollama（`OLLAMA_HOST` 默认 `http://localhost:11434`，`is_query` 决定加 `search_document:` 还是 `search_query:` 前缀）。向量库两套后端同一接口：`SimpleRetriever`（requests+numpy 手算余弦，JSON 持久化）与 `LangChainRetriever`（`OllamaEmbeddings` + `Chroma`，`persist_directory=week08/chroma_db`）。**索引落在 `week08/chroma_db/`，已被 `.gitignore` 排除，数据不出本机**；入口是 `cmd_build(rebuild)` |
| 3 | **Retrieve** 检索 | C4「4.2.2 创建检索链」＋「4.2.1 加载向量数据库」 | `retrieve(question, k=TOP_K=3)` → 内部 `get_retriever(k=3)`；`format_context(docs)` 给每段编号，回答里用【依据N】回引。**`use_rag=True` 时的调用顺序**：`week08/assistant_v1.py` 的 `answer()` 里 `docs = retrieve(question)` → `ctx = format_context(docs)` → `build_prompt(...)` → `llm.ask(...)`，先查后答 |
| 4 | **Prompt + Generate** 拼词与生成 | C4「4.1 将 LLM 接入 LangChain」＋「4.2.4 构建检索问答链」 | `build_prompt(question, ctx, history=None)` 拼四段：检索到的资料 + 提问 + 「引用了哪一段就标【依据N】」+ 「资料里没有的数字不要写」；`week08/prompts.py` 的 `build_system(question, use_rag)` 拼人设与场景要求（`SCENE_PROMPTS` 按 fact / creative / grammar 分场景）。**最后调的是第六周 `week06_双引擎/llm.py` 的 `LLM().ask(prompt, prefer="local"|"api")`**，本地优先、云端兜底、双向回退 |
| 5 | **Deploy + Evaluate** 部署与评估 | C4「4.3 部署知识库助手（Streamlit）」；C5「系统评估与优化」（选读） | 评估证据在 `week07_RAG/hallucination_log.md`（15,269 B，同一问题「裸答 vs RAG 答」逐条留痕）与本周 `week08/answer_log.md`（同一问题开/关 RAG 的对比 + 换模型对照）。**W15 用 Streamlit 发布**，结构参照 llm-universe C4.3 的做法 |

## 三条读出来的结论

1. **官方把 2-Step 定义成「检索总在生成之前」**，我的 v1.0 正是这个形状：
   `use_rag=True` 先 `retrieve()` 再 `ask()`，`use_rag=False` 直接问——
   差别只在顺序，不在模型，与官方文档一致。
2. **组件可替换是官方反复强调的**：loaders / splitters / embeddings / vector stores 都能单独换，
   不用改应用逻辑。本周最直接的体现是：`RAG_CORPUS_DIR` 环境变量换掉，
   第七周的 `rag_qa.py` 一行不改，就从「只读等级标准节选」变成「读本周这 5 份资料」。
3. **评估要拆成两半看**：官方 C5 分别评估「生成部分」和「检索部分」。
   我的做法也是分开留痕——`hallucination_log.md` 记生成质量，
   `answer_log.md` 里同一问题开/关 RAG 的对比记检索有没有把资料送到模型面前。

## 迁移到我的学科资料时改了什么

| 官方 / llm-universe 的做法 | 我的 v1.0 | 为什么要改 |
|---------|-----------|-----------|
| llm-universe C3 用 PyMuPDFLoader 读 PDF | `load_documents()` 读 `.txt/.md/.csv` | 我的资料是讲义与教案文本，不是 PDF；而且要能一次读五份 |
| llm-universe C3 用各家云端 Embedding API | 本地 `nomic-embed-text` | 学生作文与成绩不出本机（W5 隐私红线） |
| llm-universe C3.4 用 FAISS / Chroma 持久化 | `SimpleRetriever`（轻量）+ 装了 langchain 时 `Chroma` | 本机 8GB 无独显，两套后端同一接口，装不装都行 |
| llm-universe C4.3 用 Streamlit 部署 | 命令行 + `--chat` 交互模式 | W15 再上 Streamlit，本周先把「能演示」做扎实 |

## 许可证与引用规范

- **LangChain 官方文档**：注明出处与链接即可引用其思路；
  本表引用的是文档里的流水线定义与「组件可替换」那句话，没有复制示例代码。
- **Datawhale `llm-universe` 仓库未附 LICENSE 文件**，按默认规则「保留所有权利」——
  可以阅读、学思路、署名引用，**不可把它的代码复制进我的仓库**。
  本表第三列写的全是我自己代码的对应关系，一行都没有搬。
- 引用格式（已写进 `week08/README.md`）：
  「RAG 流水线设计参考 LangChain 官方 Retrieval 文档；知识库助手结构参考
  Datawhale llm-universe C3/C4（仅参考思路，未复制代码）」。
