# 第 8 周互评记录（peer_review.md）

| 项目 | 内容 |
|---|---|
| 评阅对象 | 魏恩彤 |
| 对象仓库 | https://github.com/sayo0305/ai-portfolio |
| 评阅人 | 沈家如 |
| 评阅日期 | 2026-11-09 |
| 复现方式 | 把对象仓库克隆到本地，按对方仓库里的目录结构逐条执行命令 |

> **本文只记录「我照着做时看到了什么」，不评分、不评价人。**
>
> **观察时点（两次）**
> - 第一次：2026-11-09 14:05 之前 —— 仓库当时还没有 `week08_助手v1.0/` 目录，最新提交是 2026-11-02 的 `Add files via upload`。
> - 第二次：2026-11-09 20:30 重新克隆 —— 仓库已新增 `week08_助手v1.0/`（2026-11-09 14:03:37 那次 `Add files via upload` 提交），提交数 25 → 28。
>
> 下面以**第二次**的观察为准（互评是课后做的，按对方最终交付的状态复现更有意义）；
> 第一次的观察作为「交付过程」记在最后一节。
>
> 环境：Windows / git 2.55.0 / Python 3.11.0（`python` 在 PATH 中）/ 本机 Ollama 0.40.6 已装 `qwen2.5:0.5b` 与 `nomic-embed-text`。

---

## 维度 1 · 能不能跑

### 1.1 按对方 README 指定的目录运行三问三答

```
$ cd week08_助手v1.0
$ python assistant_v1.py

Traceback (most recent call last):
  File "C:\Users\shenj\Desktop\AI Workspace\ai-portfolio\_peer_check\week08_助手v1.0\assistant_v1.py", line 7, in <module>
    import weekpath  # noqa: E402  让跨周 import 生效（llm 在 week06、rag_qa 在 week07）
    ^^^^^^^^^^^^^^^
ModuleNotFoundError: No module named 'weekpath'
（退出码 1）
```

**看到的现象**：脚本第 5 行把**仓库根目录**插进 `sys.path`，第 7 行 `import weekpath`；
但仓库根目录（`ai-portfolio/`）下**没有 `weekpath.py` 这个文件**。
所以按 README「怎么用」写的 `python assistant_v1.py`（从 `week08_助手v1.0` 目录运行）
这一条命令，在这份仓库里是跑不起来的，**三问三答一步都没执行到**。

### 1.2 仓库里其他脚本也是同一个报错

```
$ python week07_RAG/rag_qa.py "HSK4 需要掌握多少词汇？"
  File "...\week07_RAG\rag_qa.py", line 8, in <module>
    import weekpath  # noqa: E402  数据路径 + 加载 .env
ModuleNotFoundError: No module named 'weekpath'

$ python week06_双引擎/llm.py
  File "...\week06_双引擎\llm.py", line 8, in <module>
    import weekpath  # noqa: E402  跨周导入 + 加载 .env
ModuleNotFoundError: No module named 'weekpath'

$ python week03_Python/vocab_tool.py
  File "...\week03_Python\vocab_tool.py", line 11, in <module>
    import weekpath  # noqa: E402  统一解析 data/ 路径，换目录也不会找不到文件
ModuleNotFoundError: No module named 'weekpath'

$ python week04_API-/week4_api_bot.py "你好"
  File "...\week04_API-\week4_api_bot.py", line 8, in <module>
    import weekpath  # noqa: E402  加载 .env
ModuleNotFoundError: No module named 'weekpath'
```

**看到的现象**：四个脚本的报错原文一样，原因也一样——都到仓库根目录找 `weekpath`，
而根目录没有这个模块。全仓库唯一同名的文件是
`week04_API-\__pycache__\weekpath.cpython-310.pyc`（2,883 字节，只有字节码、没有源码）。

---

## 维度 2 · README 能复现吗

**根目录 README**：

```
$ cat README.md
# ai-portfolio
```
（文件共 14 字节，无换行符）

**`week08_助手v1.0/README.md`（472 字节）** 的四段式齐全：功能 / 怎么装 / 怎么用 / 已知问题，
内容是：

```
## 怎么装
- pip install -r requirements.txt
- ollama pull qwen2.5:0.5b && ollama pull nomic-embed-text
- 复制 .env.example 为 .env，填入 DEEPSEEK_API_KEY

## 怎么用
- python assistant_v1.py（从 week08_助手v1.0 目录运行）
```

**看到的现象**：

1. **「怎么装」的第 3 步在仓库里没有对应文件**。我检查了 `week08_助手v1.0/` 和仓库根目录，
   都没有 `.env.example`（全仓库 `.env*` 文件数为 0）。照着做这一步会停住。
2. **「怎么用」的那条命令跑不起来**（见维度 1.1），报错是 `ModuleNotFoundError: No module named 'weekpath'`。
3. **根目录 README 只有 14 字节的标题**，没有「怎么装」「怎么用」两段，
   也没有指向 `week08_助手v1.0/` 的入口链接。从仓库首页进，看不到「怎么装」。
4. `requirements.txt`（109 字节）列了 8 个依赖：langchain、langchain-community、langchain-chroma、
   chromadb、langchain-ollama、openai、requests、python-dotenv —— 这一行一个的格式是对的，
   但它是从 `week08_助手v1.0/` 目录执行 `pip install -r requirements.txt` 才生效，
   README 里没有把这一步和运行目录写在一起。
5. 仓库里**没有 `.gitignore`**（遍历 main 分支全部 blob 都没找到），
   而 `week04_API-/__pycache__/` 与 `week07_RAG/__pycache__/` 里的 `.pyc` 缓存文件在库中。

---

## 维度 3 · Release 发了吗

```
$ git tag
（输出为空，标签数 0）

GET https://api.github.com/repos/sayo0305/ai-portfolio/releases  →  []
```

**看到的现象**：远端既没有 `v1.0` 标签，也没有 Release 页面。
提交数 28 条，最近三条是：

```
51842b1 2026-11-09 14:03:37 +0800  Add files via upload
4a83f8b 2026-11-09 14:02:46 +0800  Delete week08_助手v1.0 directory
f9f3852 2026-11-09 13:47:49 +0800  Add files via upload
```

即 13:47 上传了 `week08_助手v1.0/`，14:02 又删掉该目录，14:03 再重新上传回来。
远端分支三个：`main`、`第一周`、`第六周作业`；`git status --short` 为空。

---

## 维度 4 · 有没有已知限制

**看到的现象**：

- `week08_助手v1.0/README.md` 的「已知问题」有一段，一行：
  「未启动 Ollama 时本地模式会报错；可设 prefer="api" 走云端。」
- 根目录 README（14 字节）里没有「已知问题」段落，全仓库也没有别的文件专门记录 v1.0 的限制。
  （`week05_本地部署/ollama_notes.md` 里有排错记录，但那是 W5 的内容。）
- 另外，从我复现的情况看，「已知问题」这一段没有覆盖我实际遇到的两个卡点：
  ① `weekpath` 模块找不到，导致程序在第一步就退出；② README 第 3 步要用的 `.env.example` 在仓库里不存在。

---

## 我照着做时看到的其他事实（只记录现象）

| 观察项 | 看到的情况 |
|---|---|
| `week07_RAG/data/等级标准节选.txt.txt` | **0 字节空文件**（git blob sha = `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391`，git 的空 blob）。文件名是「等级标准节选.txt.txt」（两重后缀），而 `rag_qa.py` 里读的是 `weekpath.data_path("等级标准节选.txt")`，两者对不上 |
| `week08_助手v1.0/answer_log.md` 的问题 2 | 记录写的是 RAG 回答「累计 3245 个词，其中本级新增 1000 个词」，点评写「RAG 检索非常精准，准确提取了数字指标」。我全仓 `git grep 3245`，只命中两处：`week07_RAG/hallucination_log.md` 和这份 answer_log 自己，**语料文件本身是 0 字节** |
| `week07_RAG/hallucination_log.md` 的同一问题 | 那一行写的是「……并未单独说明 HSK4 需要掌握多少词汇。因此，资料中未提及 HSK4 具体需要的词汇量」，并把「裸答 800 个」标为「靠瞎猜」。与上面 W8 记录的「精准提取了数字指标」是两种结论 |
| `week08_助手v1.0/互评作业.py` | 与同目录 `assistant_v1.py` **内容完全相同**（两者 git blob hash 相同，1,420 字节） |
| `week08_助手v1.0/peer_review.md.txt` | 用 `.txt` 后缀装 Markdown 内容（1,105 字节） |
| `week08_助手v1.0/运行截图.png` | 235,629 字节；`answer_log.md` 里的「截图显示本地失败，自动切换云端兜底」指的应该是这张图 |
| `week08_助手v1.0/requirements.txt` | 依赖清单本身是齐的，但仓库里没有 `.env.example`，README 第 3 步无文件可复制 |
| `week08_助手v1.0/W8_反思说明.md`（627 字节）与 `reflect.md`（977 字节） | 两份反思类文档并存，标题分别是「第8周开源项目拆解反思（C 路径）」等 |
| `__pycache__` | `week04_API-/` 与 `week07_RAG/` 下的 `.pyc` 缓存文件都在仓库里（仓库没有 `.gitignore`） |
| `week02_提示词/prompt-library/` | 只有 `出题.md`（763 字节）、`教案扩展.md`（636 字节）两个 `.md`，没有 `prompt_iteration_log.md` |
| 两份模板的「最佳示例」段 | 都还是占位文字：「（把你实测效果最好的一次输出粘贴在这里）」「（粘贴你实测最好的一次输出）」 |
| `week06_双引擎/` | 测试记录的文件名是 `week06_test_log.md.txt`（用 `.txt` 后缀装 Markdown 内容） |
| `ollama_notes.md` | 有一处笔误：「0.5b模型体积仅有986python llm.pyMB」（同一文件第 5 节另有正常的「约986MB」） |

---

## 我复现时用的步骤

```bash
git clone https://github.com/sayo0305/ai-portfolio.git _peer_check
cd _peer_check
cd week08_助手v1.0 && python assistant_v1.py     # 维度 1
cd .. && python week07_RAG/rag_qa.py "HSK4 需要掌握多少词汇？"
python week06_双引擎/llm.py
python week03_Python/vocab_tool.py
python week04_API-/week4_api_bot.py "你好"
git tag                                            # 维度 3
git log --oneline
```

补充说明：第一次 `git clone` 在我这台机器上报
`schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS (0x8009030e)`，
改用 `git -c http.proxy= -c http.sslBackend=openssl clone` 后克隆成功——
这是我本机的 TLS/代理环境问题，与对象仓库无关。

---

## 第一次观察（14:05 之前，仓库还没有 week08 目录时）

留个记录，因为差异本身就是交付过程的一部分：

| 观察项 | 14:05 之前 | 20:30 重新克隆 |
|---|---|---|
| 提交数 | 25 | 28 |
| 最新提交 | 2026-11-02 14:05:57 `Add files via upload` | 2026-11-09 14:03:37 `Add files via upload` |
| `assistant_v1.py` | 递归查找无此文件 | 在 `week08_助手v1.0/` 下（跑不通，报 `ModuleNotFoundError`） |
| 根目录 README | 14 字节 | 14 字节（未变） |
| 标签 / Release | 0 / 无 | 0 / 无 |

两次观察里**没变**的三项：根目录 README 仍是 14 字节；仍无标签与 Release；
仍缺 `weekpath.py`，所以 `import weekpath` 相关的四个脚本（含新的 `assistant_v1.py`）都停在同一行。
