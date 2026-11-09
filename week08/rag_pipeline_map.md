# 官方 RAG 流水线 ↔ 我的代码（5 行映射表）

> 讲义第六节第 3 条：全员最低要求一张 5 行映射表，放进 week08/ 目录。
> 对照对象：LangChain 官方 RAG 教程（https://docs.langchain.com/oss/python/langchain/rag）
> 与 2-Step RAG 专页（https://docs.langchain.com/oss/python/deepagents/retrieval）、
> 中文对照 Datawhale llm-universe（https://github.com/datawhalechina/llm-universe ，C3 数据处理 / C4 检索问答链）。
> **只做「读数 + 迁移思路」，没有复制官方示例代码。**

| 官方流水线 | llm-universe 对应章节 | 我的 rag_qa.py / assistant_v1.py |
|-----------|------------------|----------------------------|
| **Load + Split** 加载与分块 | C3 数据处理：读取、清洗与切片 | `rag_qa.py` 的 `load_documents()` + `split_documents()`：按 500 字切、段间重叠 50 字，每段记住来自哪个文件（等级标准节选 / 把字句讲义 / 两份教案 / 生词表） |
| **Embed + Store** 向量化入库 | C3 词向量及向量数据库 | `embed_texts()` 调本地 Ollama 的 `nomic-embed-text`，数据不出本机；`SimpleRetriever` 用 JSON 持久化（装了 `langchain-chroma` 则自动切到 `OllamaEmbeddings + Chroma`） |
| **Retrieve** 检索 | C4 基于 LangChain 搭建检索问答链 | `retrieve(question)` 取 top-k；`format_context()` 给每段编号，答案里用【依据N】回引；`use_rag=True` 才走这一步 |
| **Prompt + Generate** 拼词与生成 | C4 将 LLM 接入 LangChain | `build_prompt()` 拼「资料 + 问题」，`prompts.build_system()` 拼「人设 + 场景要求 + 出处要求」，最后交第六周 `LLM().ask(prefer=...)` 生成 |
| **Deploy + Evaluate** 部署与评估 | C4 Streamlit 部署知识库助手；C5 系统评估与优化 | 第七周的 `hallucination_log.md` 是最朴素的评估（同一问题裸答 vs RAG 答逐条留痕）；W15 再用 Streamlit 发布 |

## 三条读出来的结论

1. **官方把 2-Step RAG 定义成「检索总在生成之前」**，我的 v1.0 正是这个形状：
   `use_rag=True` 先 `retrieve()` 再 `ask()`，`use_rag=False` 直接问。
   差别只在顺序，不在模型——这跟官方文档说的一致。
2. **组件可替换是官方反复强调的**：loaders / splitters / embeddings / vector stores 都能单独换，
   不用改应用逻辑。本周最直接的体现是：`RAG_CORPUS_DIR` 环境变量换掉，第七周的
   `rag_qa.py` 一行代码不改，就从「只读等级标准节选」变成「读本周这 5 份资料」。
3. **评估要拆成两半看**：官方 C5 分别评估「生成部分」和「检索部分」。
   我现在的做法是分开留痕——`hallucination_log.md` 记的是生成质量，
   `answer_log.md` 里同一问题开/关 RAG 的对比记的是检索有没有把资料送到模型面前。

## 迁移到我的学科资料时改了什么

| 官方示例 | 我的 v1.0 | 为什么要改 |
|---------|-----------|-----------|
| 英文 Wiki 语料 | 《等级标准》节选 + 我的讲义与教案 | 我的学生问的是 HSK 词汇量、把字句、课文活动，语料必须是我的教学材料 |
| 云端 embeddings | 本地 `nomic-embed-text` | 学生作文与成绩不能出本机（W5 的隐私红线） |
| Streamlit 网页 | 命令行 + `--chat` 交互模式 | W15 再上 Streamlit，本周先把「能演示」做扎实 |

## 许可证

- LangChain 官方文档：注明出处即可引用。
- Datawhale `llm-universe` 仓库**未附 LICENSE 文件**，按默认规则保留所有权利——
  可以阅读、学思路、署名引用，**不可把它的代码复制进我的仓库**。本表只写了我自己代码的对应关系，没有搬运代码。
