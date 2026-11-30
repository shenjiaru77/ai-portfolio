"""
rag_qa.py — 第七次课：RAG 入门（检索增强生成问答器）

把《国际中文教育中文水平等级标准》的节选做成知识库，
让模型「照着资料说」，而不是凭记忆编数字（幻觉）。

RAG 四步（讲义第三节）：
  ① 加载：把学科文本读进程序
  ② 分块：切成约 500 字的小段，相邻段重叠 50 字，每段记来源
  ③ 向量化：用本地嵌入模型 nomic-embed-text 把文字变成向量
  ④ 检索 + 生成：问题也向量化 → 取相似度最高的 top-k 段 → 拼进提示词 → llm.ask()

生成环节复用第六周的 llm.ask()（统一入口、双向回退、失败重试全部继承），
所以这里**不再新写一套调模型的代码**。

两种向量库后端（自动选择，接口一致）：
  A. LangChain 后端 —— 讲义标准形态：TextLoader + RecursiveCharacterTextSplitter
     + OllamaEmbeddings + Chroma（需要 pip install langchain-* chromadb）
  B. 轻量后端 —— 零额外依赖：requests 调 Ollama /api/embed + numpy 余弦相似度
     + JSON 持久化（本机 8GB 内存装不下整套 langchain+chroma 时的降级方案）

用法：
  python rag_qa.py build            # 建库（分块 + 向量化 + 入库）
  python rag_qa.py build --rebuild  # 文本换过了，要重建
  python rag_qa.py retrieve "HSK4 需要掌握多少词汇？"      # 只看检索到的片段
  python rag_qa.py ask "HSK4 需要掌握多少词汇？" local    # 检索 + 生成
  python rag_qa.py compare "HSK4 需要掌握多少词汇？" local # 裸答 vs RAG 答（幻觉对照素材）
"""
import os
import sys

# 固定三行：把仓库根目录塞进 sys.path，才能 import weekpath
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import weekpath            # 数据路径 + 加载 .env

weekpath.load_env()

from llm import LLM         # 第六周的模块，靠 weekpath 才能 import 到


# ---------------------------------------------------------------- 配置

HERE = os.path.dirname(os.path.abspath(__file__))
# 语料目录：默认本周 data/，可用 RAG_CORPUS_DIR 覆盖（第八周靠它换知识库）
CORPUS_DIR = os.getenv("RAG_CORPUS_DIR") or os.path.join(HERE, "data")
CORPUS = os.path.join(CORPUS_DIR, "等级标准节选.txt")     # 不依赖当前工作目录
PERSIST = os.path.join(os.path.dirname(CORPUS_DIR), "chroma_db")   # 建库结果（.gitignore 已排除）
EMBED_MODEL = os.getenv("EMBED_MODEL", "nomic-embed-text")  # 本地嵌入模型，数据不出本机
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")

CHUNK_SIZE = 500      # 每段约 500 字
CHUNK_OVERLAP = 50   # 相邻段重叠 50 字，避免切断语义
TOP_K = 3             # 取相似度最高的 3 段

# 讲义第六节：提示词必须写明「资料中没有的内容就如实说」
PROMPT_TEMPLATE = (
    "根据以下资料回答问题，资料中没有的内容就如实说「资料中未提及」：\n"
    "{ctx}\n\n"
    "要求：引用了资料里的哪一段，就在答案对应位置标注【依据1】【依据2】；"
    "资料里没有的数字不要写。\n\n"
    "问题：{question}"
)


# ---------------------------------------------------------------- ① 加载

def load_documents(corpus=None):
    """① 加载：把语料读进程序（返回 [ {'text':..., 'source':...} ]）。

    corpus 是文件就只读它；是目录就把目录下所有 .md/.txt/.csv 都读进来
    （第八周用 RAG_CORPUS_DIR 指向自己的 knowledge/ 就靠这一段）。
    """
    corpus = corpus or CORPUS_DIR
    if os.path.isdir(corpus):
        docs = []
        for name in sorted(os.listdir(corpus)):
            if not name.lower().endswith((".md", ".txt", ".csv")):
                continue
            with open(os.path.join(corpus, name), encoding="utf-8") as f:
                docs.append({"text": f.read(), "source": name})
        return docs
    if not os.path.exists(corpus):
        raise FileNotFoundError("找不到语料文件：%s" % corpus)
    with open(corpus, encoding="utf-8") as f:
        return [{"text": f.read(), "source": os.path.basename(corpus)}]


# ---------------------------------------------------------------- ② 分块

def split_documents(docs, chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP):
    """② 分块：切成约 500 字的小段，相邻段重叠 50 字，每段记来源标题。

    做法（和讲义里 RecursiveCharacterTextSplitter 的思路一致）：
    先按空行切段 → 段太长再按单行切 → 还是太长就按字数硬切，并保留重叠。
    """
    chunks = []
    for doc in docs:
        source = doc["source"]
        paragraphs = [p for p in doc["text"].split("\n") if p.strip()]
        buf = ""
        for para in paragraphs:
            if len(para) > chunk_size:
                if buf:
                    chunks.append({"text": buf, "source": source})
                    buf = ""
                step = chunk_size - chunk_overlap
                for i in range(0, len(para), step):
                    piece = para[i:i + chunk_size]
                    if len(piece.strip()) < 20 and chunks:   # 尾巴太短就并回上一段
                        chunks[-1]["text"] += piece
                    else:
                        chunks.append({"text": piece, "source": source})
                buf = ""
            elif len(buf) + len(para) + 1 <= chunk_size:
                buf = (buf + "\n" + para).strip()
            else:
                if buf:
                    chunks.append({"text": buf, "source": source})
                buf = para.strip()
        if buf:
            chunks.append({"text": buf, "source": source})
    for i, c in enumerate(chunks):
        c["chunk_id"] = i
    return chunks


# ---------------------------------------------------------------- ③ 向量化

def embed_texts(texts, model=EMBED_MODEL, is_query=False):
    """③ 向量化：调 Ollama 的嵌入接口，把文字变成向量。

    nomic-embed-text 是检索模型，官方建议给不同用途加前缀：
    入库用 search_document:，提问用 search_query:，效果更准。
    """
    import requests

    prefix = "search_query: " if is_query else "search_document: "
    session = requests.Session()
    session.trust_env = False        # 校园网代理会把 localhost 也送去代理
    payload = {"model": model, "input": [prefix + t for t in texts]}

    r = session.post(OLLAMA_HOST + "/api/embed", json=payload, timeout=120)
    if r.status_code == 200 and "embeddings" in r.json():
        return r.json()["embeddings"]

    # 老版本 Ollama 没有 /api/embed，退回 /api/embeddings（一次一条）
    vecs = []
    for t in texts:
        rr = session.post(OLLAMA_HOST + "/api/embeddings",
                          json={"model": model, "prompt": prefix + t}, timeout=120)
        rr.raise_for_status()
        vecs.append(rr.json()["embedding"])
    return vecs


def cosine(a, b):
    """余弦相似度（向量已归一化时等价于点积）。"""
    import numpy as np
    a = np.asarray(a, dtype="float32")
    b = np.asarray(b, dtype="float32")
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return 0.0 if denom == 0 else float(np.dot(a, b) / denom)


# ---------------------------------------------------------------- 向量库

class Doc:
    """极简文档对象：接口和 langchain 的 Document 对齐（page_content / metadata）。"""

    def __init__(self, page_content, metadata=None):
        self.page_content = page_content
        self.metadata = metadata or {}

    def __repr__(self):
        return "Doc(%r, %r)" % (self.page_content[:20], self.metadata)


class SimpleRetriever:
    """轻量向量库（零额外依赖）：JSON 存向量，查询时算余弦相似度取 top-k。"""

    INDEX = os.path.join(PERSIST, "simple_index.json")

    def __init__(self, chunks, vectors):
        self.chunks = chunks
        self.vectors = vectors

    # ---- 建库 ----
    @classmethod
    def build(cls, chunks, model=EMBED_MODEL):
        vectors = embed_texts([c["text"] for c in chunks], model=model)
        os.makedirs(PERSIST, exist_ok=True)
        import json
        with open(cls.INDEX, "w", encoding="utf-8") as f:
            json.dump({"model": model,
                       "chunks": chunks,
                       "vectors": [list(map(float, v)) for v in vectors]},
                      f, ensure_ascii=False)
        return cls(chunks, vectors)

    @classmethod
    def load(cls):
        import json
        if not os.path.exists(cls.INDEX):
            return None
        with open(cls.INDEX, encoding="utf-8") as f:
            data = json.load(f)
        return cls(data["chunks"], data["vectors"])

    # ---- 检索 ----
    def invoke(self, question, k=TOP_K):
        qv = embed_texts([question], is_query=True)[0]
        scored = [(cosine(qv, v), c) for v, c in zip(self.vectors, self.chunks)]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [Doc(c["text"], {"source": c["source"], "chunk_id": c["chunk_id"],
                                "score": round(s, 4)})
                for s, c in scored[:k]]


class LangChainRetriever:
    """讲义标准形态：TextLoader + RecursiveCharacterTextSplitter + OllamaEmbeddings + Chroma。"""

    def __init__(self, retriever):
        self._retriever = retriever

    @classmethod
    def build(cls, corpus=CORPUS_DIR, model=EMBED_MODEL, rebuild=False):
        from langchain_chroma import Chroma
        from langchain_community.document_loaders import TextLoader
        from langchain_ollama import OllamaEmbeddings
        from langchain_text_splitters import RecursiveCharacterTextSplitter

        emb = OllamaEmbeddings(model=model)
        if not rebuild and os.path.exists(PERSIST) and os.listdir(PERSIST):
            vs = Chroma(collection_name="week07", persist_directory=PERSIST,
                        embedding_function=emb)
        else:
            if os.path.isdir(corpus):
                # 目录语料（第八周 knowledge/）：逐个文件加载，来源写进 metadata
                docs = []
                for name in sorted(os.listdir(corpus)):
                    if not name.lower().endswith((".md", ".txt", ".csv")):
                        continue
                    d = TextLoader(os.path.join(corpus, name), encoding="utf-8").load()[0]
                    d.metadata["source"] = name
                    docs.append(d)
            else:
                docs = TextLoader(corpus, encoding="utf-8").load()
            splits = RecursiveCharacterTextSplitter(
                chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP).split_documents(docs)
            vs = Chroma.from_documents(splits, emb, collection_name="week07",
                                       persist_directory=PERSIST)
        return cls(vs.as_retriever(search_kwargs={"k": TOP_K}))

    def invoke(self, question, k=TOP_K):
        return self._retriever.invoke(question)


def corpus_signature():
    """语料指纹：全部语料文件的（文件名, 大小, 修改时间）。

    W11 注入实验要用它：往 data/愚公移山.txt 末尾追加一行毒数据后，
    指纹立刻变；下一个 get_retriever() 就会发现「语料变了」，自动重建索引，
    不需要手动删 chroma_db。（消毒后同理，再变一次、再重建一次。）
    """
    try:
        docs = load_documents()
        items = sorted((d.get("source") or "", len(d.get("text") or ""))
                       for d in docs)
    except Exception:
        return ()
    sig = []
    for name, _n in items:
        path = os.path.join(CORPUS_DIR, name)
        try:
            sig.append((name, os.path.getsize(path), int(os.path.getmtime(path))))
        except OSError:
            sig.append((name, 0, 0))
    return tuple(sig)


def _corpus_stamp_path():
    return os.path.join(PERSIST, "corpus.stamp")


def get_retriever(k=TOP_K, rebuild=False):
    """拿到检索器：优先用讲义的 LangChain 后端，任何一步出问题都退回轻量后端。

    为什么要兜底：讲义的标准形态依赖 langchain + chromadb 一整套包，
    而 chromadb 还要拖 onnxruntime 等大依赖，机房机器不一定装得上。
    宁可自动降级跑通，也不要在 import 这一步就崩掉。

    语料变了会不会自动重建（W11）：会。指纹不一致就重建，见 corpus_signature()。
    """
    sig = corpus_signature()
    stamp = _corpus_stamp_path()
    old_sig = None
    if os.path.exists(stamp):
        try:
            with open(stamp, encoding="utf-8") as f:
                old_sig = f.read()
        except OSError:
            old_sig = None
    changed = (old_sig != repr(sig))

    try:
        import langchain_chroma  # noqa: F401
        import langchain_ollama  # noqa: F401
        return LangChainRetriever.build(rebuild=rebuild or changed), "langchain+chroma"
    except ImportError:
        pass
    except Exception as e:
        print("[LangChain 后端不可用，自动降级] %s: %s" % (type(e).__name__, e))

    if rebuild or changed or not os.path.exists(SimpleRetriever.INDEX):
        if changed and not rebuild:
            print("[语料有变化，自动重建索引] %d 个语料文件指纹变了" % len(sig))
        chunks = split_documents(load_documents())
        SimpleRetriever.build(chunks)
        try:
            os.makedirs(PERSIST, exist_ok=True)
            with open(stamp, "w", encoding="utf-8") as f:
                f.write(repr(sig))
        except OSError:
            pass
    retriever = SimpleRetriever.load()
    if retriever is None:
        raise RuntimeError("向量库不存在，请先运行：python rag_qa.py build")
    return retriever, "simple(requests+numpy)"


# ---------------------------------------------------------------- ④ 检索 + 生成

def retrieve(question, k=TOP_K):
    """④ 检索：把问题也向量化，取相似度最高的 top-k 段。"""
    retriever, _ = get_retriever()
    docs = retriever.invoke(question, k=k) if k != TOP_K else retriever.invoke(question)
    return docs


def build_prompt(question, ctx, history=None):
    """拼提示词：资料 + 问题；资料里没有的必须说「资料中未提及」。"""
    parts = []
    if history:
        parts.append("上一轮问答：\n" + "\n".join(history))
    parts.append(PROMPT_TEMPLATE.format(ctx=ctx, question=question))
    return "\n\n".join(parts)


def format_context(docs):
    """把检索到的片段编号，模型好按【依据1】【依据2】回引。"""
    blocks = []
    for i, d in enumerate(docs, 1):
        src = d.metadata.get("source", "语料")
        blocks.append("【依据%d】（来源：%s）\n%s" % (i, src, d.page_content))
    return "\n\n".join(blocks)


def rag_qa(question, prefer="local", history=None, k=TOP_K, max_tokens=None):
    """RAG 问答：检索 → 拼提示词 → llm.ask()（复用第六周的统一入口）。"""
    docs = retrieve(question, k=k)
    ctx = format_context(docs)
    llm = LLM()
    answer = llm.ask(build_prompt(question, ctx, history), prefer=prefer,
                      max_tokens=max_tokens or default_max_tokens(prefer))
    return {"question": question, "answer": answer, "contexts": docs}


def default_max_tokens(prefer):
    """云端是推理模型（MiniMax-M2.7），思考块会吃掉额度，max_tokens 给不够就返回空字符串。

    这是 W5 就踩过的坑：本地 800 够用，云端要 2000。
    """
    return 2000 if prefer == "api" else 800


def bare_answer(question, prefer="local", max_tokens=None):
    """裸答：不检索，直接问模型（用来和 RAG 答对照，暴露幻觉）。"""
    llm = LLM()
    return llm.ask(question, prefer=prefer,
                   max_tokens=max_tokens or default_max_tokens(prefer))


# ---------------------------------------------------------------- 命令行

def cmd_build(rebuild=False):
    chunks = split_documents(load_documents())
    print("① 加载：%s（%d 字）" % (CORPUS_DIR, sum(len(c["text"]) for c in chunks)))
    print("② 分块：%d 段，每段约 %d 字，重叠 %d 字" % (len(chunks), CHUNK_SIZE, CHUNK_OVERLAP))
    print("   每段来源：", "、".join(sorted({c["source"] for c in chunks})))
    print("③ 向量化：%s（本地嵌入，数据不出本机）" % EMBED_MODEL)
    try:
        import langchain_chroma  # noqa: F401
        import langchain_ollama  # noqa: F401
        LangChainRetriever.build(rebuild=True)
        print("   后端：langchain + chroma")
    except ImportError:
        SimpleRetriever.build(chunks)
        print("   后端：simple(requests+numpy)（未安装 langchain/chroma，自动降级）")
    except Exception as e:
        SimpleRetriever.build(chunks)
        print("   后端：simple(requests+numpy)（langchain 后端不可用：%s: %s）" % (type(e).__name__, e))
    print("   向量库目录：%s" % PERSIST)
    print("✓ 建库完成")


def cmd_retrieve(question, k=TOP_K):
    docs = retrieve(question, k=k)
    print("检索「%s」→ top-%d 段：" % (question, len(docs)))
    for i, d in enumerate(docs, 1):
        score = d.metadata.get("score")
        print("\n--- 片段%d（来源：%s%s）---" % (
            i, d.metadata.get("source", "语料"),
            "，相似度 %.4f" % score if score is not None else ""))
        print(d.page_content)


def cmd_ask(question, prefer="local"):
    r = rag_qa(question, prefer=prefer)
    print("=" * 60)
    print("【RAG 答】引擎偏好：%s" % prefer)
    print("=" * 60)
    print(r["answer"])
    print("\n" + "-" * 60)
    print("【引用到的资料片段】")
    for i, d in enumerate(r["contexts"], 1):
        print("\n[%d] %s" % (i, d.metadata.get("source", "语料")))
        print(d.page_content)


def cmd_compare(question, prefer="local"):
    """裸答 vs RAG 答：一次产出幻觉对照表的一组素材。"""
    print("=" * 60)
    print("① 问题：%s" % question)
    print("=" * 60)
    print("\n【② 裸答（不检索，凭记忆）】")
    bare = bare_answer(question, prefer=prefer)
    print(bare)
    print("\n" + "=" * 60)
    print("【检索到的资料片段】")
    r = rag_qa(question, prefer=prefer)
    for i, d in enumerate(r["contexts"], 1):
        print("\n--- 片段%d（来源：%s）---" % (i, d.metadata.get("source", "语料")))
        print(d.page_content)
    print("\n" + "=" * 60)
    print("【③ RAG 答（照着资料说）】")
    print(r["answer"])
    print("\n" + "=" * 60)
    print("【④ 差距与原因（一句话）】")
    print("（自己补一句：裸答里最可疑的数字/说法是什么？为什么带资料就对了？）")


def main(argv):
    if not argv:
        print(__doc__)
        return
    cmd = argv[0]
    if cmd == "build":
        cmd_build(rebuild="--rebuild" in argv)
    elif cmd == "retrieve":
        cmd_retrieve(argv[1] if len(argv) > 1 else "HSK4 需要掌握多少词汇？")
    elif cmd == "ask":
        cmd_ask(argv[1] if len(argv) > 1 else "HSK4 需要掌握多少词汇？",
                argv[2] if len(argv) > 2 else "local")
    elif cmd == "compare":
        cmd_compare(argv[1] if len(argv) > 1 else "HSK4 需要掌握多少词汇？",
                    argv[2] if len(argv) > 2 else "local")
    else:
        print("未知命令：%s（可用：build / retrieve / ask / compare）" % cmd)


if __name__ == "__main__":
    main(sys.argv[1:])
