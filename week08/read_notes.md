# 读数笔记 read_notes.md（第 8 周开源对照 · 第 1 步产出）

> 讲义《第 8 周开源对照 · 学生动手任务单》第 1 步：只读 LangChain 官方 Retrieval 文档的
> 2-Step RAG 段，与 llm-universe 第一部分 C3、C4 两章；产出三句话笔记。
> 阅读时间：2026-11-11（浏览器直接读，未安装任何依赖、不需要 GPU）。

## 三句话

1. **2-Step RAG 是什么**：官方把 RAG 分成 2-Step / Agentic / Hybrid 三类，
   **2-Step 指「检索永远排在生成之前」**——先把问题变成检索、把检索结果当上下文交给模型，
   再生成答案；官方原话是「Retrieval always happens before generation. Simple and predictable」，
   特点是**可控性高、灵活性低、延迟可预期**（LLM 调用次数已知且有上限），
   适用面是 FAQ 与文档机器人。我的 v1.0 正是这一类：`use_rag=True` 先 `retrieve()` 再 `ask()`。
2. **C3 做了什么**：《搭建向量知识库》，四件事——**词向量与向量数据库的概念**（为什么能把文本变成向量比）、
   **调用 Embedding API 把文本变成向量**（OpenAI / 文心千帆 / 讯飞星火 / 智谱四家都是同一套调用姿势）、
   **数据处理**（选源文档 → `PyMuPDFLoader` 读取 → 清洗 → `RecursiveCharacterTextSplitter` 切片，指定单段长度与相邻段重合长度）、
   **搭建并使用向量数据库**（FAISS 与 Chroma，用 `persist_directory` 把索引持久化下来）。
3. **C4 做了什么**：《构建 RAG 应用》，三件事——**把 LLM 接入 LangChain**
   （`ChatOpenAI` / 文心 / 讯飞 / 智谱，`temperature=0` 降低随机性，密钥从 `.env` 读）、
   **搭建检索问答链**（加载向量库 → `as_retriever()` → 建 LLM → 用 `PromptTemplate` 把检索片段与问题拼成链，
   还能接聊天记录、做信息压缩）、**部署知识库助手**（4.3 用 Streamlit 把助手做成网页应用）。

## 我实际打开的页面（备查）

| 资源 | 我打开的地址 | 读到的内容 |
|------|-------------|-----------|
| LangChain 官方 | `https://docs.langchain.com/oss/python/deepagents/retrieval` | 「Retrieval pipeline」一段：典型检索流程 = Document loaders / Text splitters / Embeddings / Vector stores 四个可替换积木；下面「RAG architectures」表格给出 2-Step / Agentic / Hybrid 三类对比 |
| LangChain 官方（任务单给的旧地址） | `https://docs.langchain.com/oss/python/langchain/rag` | 现在打开是「Retrieval Augmented Generation (RAG) with **Deep Agents**」教程，讲的是 skills-guided retrieval、rubric-checked grounding、todo-driven investigation、retrieve-offload-delegate 四种**编排方式**——已经偏 Agentic 一侧；所以 2-Step 的定义我按上面那个专页读 |
| llm-universe C3 | `https://github.com/datawhalechina/llm-universe/blob/main/docs/C3/C3.md` | 第三章《搭建向量知识库》：3.1 向量及向量知识库 / 3.2 使用 Embedding API / 3.3 数据处理 / 3.4 搭建并使用向量数据库 |
| llm-universe C4 | `https://github.com/datawhalechina/llm-universe/blob/main/docs/C4/C4.md` | 第四章《构建 RAG 应用》：4.1 将 LLM 接入 LangChain / 4.2 构建检索问答链 / 4.3 部署知识库助手（Streamlit） |

> 一个顺手记下的观察：任务单给的官方链接已经变了（官网改版，2-Step 的内容挪到了
> deepagents/retrieval 专页）。这提醒我一件事——**读文档也要留时间戳和地址**，
> 引用别人的资料时写清「哪一天、在哪个地址读到的」，否则过几个月自己都说不清依据从哪来。

## 读完最有用的一句话

官方那句「Each component is modular: you can swap loaders, splitters, embeddings, or vector stores
without rewriting the app's logic」——组件可替换——正是我这周能不改第七周代码、
只靠一个 `RAG_CORPUS_DIR` 环境变量就把知识库从「一份等级标准节选」换成「五份学科资料」的原因。
