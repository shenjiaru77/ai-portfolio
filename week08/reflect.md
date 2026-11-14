# 反思 reflect.md（第 8 周开源对照 · 第 4 步产出）

> 讲义《第 8 周开源对照 · 学生动手任务单》第 4 步：300 字反思，回答三个问题。
> 路径说明：本机 7.9 GB 内存、无独显（Ollama 跑的是 100% CPU），
> 云端密钥当时不可用，所以按 **C 路径**执行（浏览器读文档、不改代码）。
> 但我额外把「若要改造会换哪个组件」真正做了出来（见文末「我的改造点」），
> 产出是真实可跑的代码与运行输出，不是纸面设想。

---

## 一、300 字反思（回答任务单的三个问题）

**① 我的 `rag_qa.py` 与官方 2-Step RAG 差在哪一步？**

差在**第 1 步 Load**：官方与 llm-universe 都是「loader 读文档 → splitter 切片」，
我的 `load_documents()` 原先只会读一个文件 `等级标准节选.txt`；
**第 5 步 Evaluate** 也差：官方 C5 有自动指标，我只有人工留痕。
中间三步（Embed / Retrieve / Prompt+Generate）**做法相同、组件不同**：
嵌入模型换成本地 `nomic-embed-text`，生成换成第六周的 `LLM().ask(prefer=...)`，
检索的 top-k 固定 3 段。顺序上完全一致——检索永远在生成之前，这就是 2-Step。

**② 从 2-Step 走到 Agentic RAG，要先补什么能力？**

要补**工具调用**：让模型自己决定「要不要检索、检索什么、调哪个函数」，
而不是我用一个布尔开关替它决定。这就是 W9 的 Function Calling——
先给模型一份可调用的函数清单（名称、参数、用途），
再让它输出「调用哪个函数、带什么参数」，由我的代码执行后把结果喂回去。
我已经在 `week09_preview.md` 里写好了两个工具的输入输出（查生词表、批改打分），
下周要做的就是把这份清单变成真的可调用的接口。

**③ llm-universe 没有 LICENSE，为什么只能参考思路不能复制代码？这和 `.env` 不入仓有什么共同点？**

没有 LICENSE 文件，按默认规则就是「保留所有权利」：我可以读、可以学思路、可以署名引用，
但没有授权就不能把它的代码搬进我的仓库、也不能当作自己的作业提交。
这和 `.env` 不入仓是同一件事——**都属于「未经授权不外传」**：
一个是别人的劳动成果，一个是我的密钥。
课程把这两条并排放，是在讲同一件事：开源不等于无规则，
署名与授权是使用他人成果的前提；密钥与个人数据则是「合上了就别打开」的红线，
一票否决。

---

## 二、C 路径必须写清的具体组件名（不能只写「我会优化」）

如果只写「以后会优化」等于没写。我具体到组件：

| 环节 | 官方组件 | 我现在的做法 | 下一步会换掉哪个、为什么 |
|------|---------|------------|------------------------|
| Load | `TextLoader` / `PyMuPDFLoader` | `load_documents()`（自己写的，认目录） | 换成 `DirectoryLoader` 或 `TextLoader` 的批量版本：官方 loader 统一返回 `Document` 对象、带 metadata，我的自定义 dict 在换 langchain 后端时要多写一次转换 |
| Split | `RecursiveCharacterTextSplitter` | `split_documents()`（自己实现的滑窗切分） | 换成官方 splitter：它按分隔符递归切，不会把句子从中间劈开，我的实现会 |
| Embed | `OllamaEmbeddings` | `embed_texts()`（自己 http 调 Ollama） | 不换：官方那套要求装 langchain-ollama，我这个轻量后端在 8GB 机器上更省事 |
| Store | `Chroma` / `FAISS` | `SimpleRetriever`（numpy 手算余弦 + JSON 持久化） | 换 Chroma：官方支持持久化与元数据过滤，索引大了以后我这套会慢 |
| Retrieve | `as_retriever(k=3)` | `retrieve(question, k=3)` + `format_context()` | 不换接口，换内部实现；`use_rag` 这个布尔开关在 Agentic 阶段要变成「模型决定」 |
| Generate | `ChatOpenAI` / 统一模型入口 | 第六周 `LLM().ask(prefer="local"\|"api")` | 保留：这就是 llm-universe「统一模型入口」的同款设计 |

---

## 三、我的改造点（超出 C 路径最低要求的部分）

**改造点：把 loader 从「单文件」改成「目录 + 环境变量可切换」**，
对应官方说的「组件可替换、不必重写应用逻辑」。

- 改之前：`CORPUS = weekpath.data_path("等级标准节选.txt")`，只能读一份资料，
  问「把字句」「愚公移山」时检索不到任何东西，模型只能靠自身知识瞎答。
- 改之后：`CORPUS_DIR = os.getenv("RAG_CORPUS_DIR") or os.path.join(HERE, "data")`，
  `load_documents(corpus=None)` 认目录时遍历 `.md/.txt/.csv` 全部读入并记录来源文件名；
  第八周只要设 `RAG_CORPUS_DIR=week08/knowledge` 就换成五份学科资料，**第七周代码一行没改**。
- 顺带把 `LangChainRetriever` 那条后端也补上目录加载，装齐 langchain 不会退回轻量后端。
- 实测：`python assistant_v1.py --build` → 加载 7851 字 → 切 19 段 → 5 个来源全部进索引；
  演示记录见 `answer_log.md`（含同问题开/关 RAG 的对比与换大模型的对照）。

**复用说明**：改造没有另写一套调模型的代码——生成仍然走第六周的
`LLM().ask(prompt, prefer=...)`，与任务单「复用 W6 的 llm.py」的要求一致。

**产出清单**：改造代码 = `week07_RAG/rag_qa.py`；运行输出 = `week08/answer_log.md`；
运行截图 = `week08/运行截图.png`；映射表 = `week08/rag_mapping.md`；
读数笔记 = `week08/read_notes.md`。

---

## 四、一点自省

这周最值得记的不是「我读懂了 2-Step RAG」，而是两个具体的失误：
一是我的《愚公移山》教案里论证链写错了（把「邻家」当成论证的一环），
模型一字不差地替我错下去——**RAG 会把资料里的错一起放大**；
二是我把 8GB 机器当成「8GB 走云端 API」的 B 路径，
结果云端密钥根本不可用，白等了两天。
两条都在 `answer_log.md` 和 README「已知问题」里留着，没删。
