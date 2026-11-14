# 第 8 周互评记录（peer_review.md）

| 项目 | 内容 |
|---|---|
| 评阅对象 | 陈梓仪 |
| 对象仓库 | https://gitee.com/chen_19eee/ai-portfolio1 |
| 评阅人 | 沈家如 |
| 评阅日期 | 2026-11-11（复现）/ 2026-11-14（补记运行结果） |
| 复现方式 | 把对象仓库克隆到本地，按对方 README 的「怎么装 / 怎么用」逐条执行命令 |

> **本文只记录「我照着做时看到了什么」，不评分、不评价人。**
> 观察时点：2026-11-11 16:43 克隆（远端最新提交 `4b8d680`，2026-11-09 14:02 +0800；
> 仓库共 85 次提交、44 个文件）。
> 环境：Windows / git 2.55.0 / Python 3.11.0 / 本机 Ollama 0.40.6（已装 `qwen2.5:0.5b`、`qwen2.5:1.5b`、`nomic-embed-text`）。

---

## 维度 1 · 能不能跑

### 1.1 第一步 `git clone` 在 Windows 上就失败

```
$ git clone https://gitee.com/chen_19eee/ai-portfolio1.git peer_chen_19eee
error: invalid path 'week6/ llm.py '
fatal: unable to checkout working tree
warning: Clone succeeded, but checkout failed.
You can inspect what was checked out with 'git status' and retry with 'git restore --source=HEAD :/'
```

**看到的现象**：仓库里有 5 个**文件名带空格**的路径：

```
week08/ README.md
week08/ answer_log.md
week08/ mapping.md
week08/ requirements.txt
week6/ llm.py        ← 尾部还有一个空格
```

Git for Windows 拒绝检出这类路径，所以**工作区没有生成**，
`cd peer_chen_19eee && python assistant_v1.py` 这一步根本无从开始。
（同样的仓库在 Linux / macOS 上应该能正常检出——这是文件名本身的问题，不是仓库损坏。）

为了继续往下看，我改用 `git show HEAD:<路径>` 把文件内容取出来（**内容一字未改**），
放进一个空目录、把带空格的文件名改成正常名字，再按对方的 README 步骤跑。

### 1.2 按 README 装完依赖后运行——三问全部报错

我在一个干净的虚拟环境里按对方 `week08/ requirements.txt` 的 7 个包装齐
（`langchain 1.5.0`、`langchain-community`、`langchain-chroma 1.1.0`、`langchain-ollama 1.1.0`、
`chromadb 1.5.9`、`ollama 0.6.3`、`python-dotenv`、`openai 3.51.0`），
`import` 全部正常（`langchain_text_splitters` 由 `langchain-community` 间接带出来，够用）。
然后运行：

```
$ cd week08
$ python assistant_v1.py
========================================
问题：把字句的教学难点有哪些

【use_rag=True 开启知识库】
【运行失败】 model 'llama3' not found (status code: 404)
========================================
问题：HSK4词汇量要求是多少

【use_rag=True 开启知识库】
【运行失败】 model 'llama3' not found (status code: 404)
========================================
问题：《愚公移山》可以设计什么课堂活动

【use_rag=True 开启知识库】
【运行失败】 model 'llama3' not found (status code: 404)

（退出码 0）
```

**看到的现象**：

- **三个问题都出了答案吗？没有——三问全部失败**，报错原文是
  `model 'llama3' not found (status code: 404)`：
  代码里写的是 `ChatOllama(model="llama3")`，而 README 与 Release 都让拉 `qwen2.5:0.5b`，
  两者对不上；`llama3` 我本机没有，README 也没让拉。
- 每题只出现了一行「【use_rag=True 开启知识库】」和一行失败信息，
  **「【use_rag=False 纯对话】」那一行一次都没有出现**：
  `try/except` 包在循环里，第一个调用抛错后这一轮就跳到下一题了。
- 退出码是 **0**：程序本身没有崩，但**三问三答一个回答都没有**。
  如果只看「程序跑完了、退出码 0」，会以为它成功了——实际输出里三行都是【运行失败】。

### 1.3 检索这一半单独跑起来是什么样

我把他们的代码当模块导入（不进入 `__main__`），只调检索部分：

```
代码里指定的模型: llama3
知识库文本长度: 140 字
切出的段数: 1
  检索片段: HSK4要求学生掌握1200个常用词语，能够比较流利地用汉语进行日常和学习相关交流。
            把字句是对外汉语教学里的难点，学生经常容易出现语序错误，主要难点包括处置语义理解、动词限制、否…
```

**看到的现象**：嵌入与检索这两步本身能跑（`nomic-embed-text` + `Chroma` 都正常），
但**知识库就是代码里写死的 140 字三句话**，切分后只有 **1 段**；
所以「检索」取回来的永远是同一整段话，不存在按问题挑片段的过程。
这也印证了 §1.4 里的观察：没有 loader、没有资料文件。

### 1.4 三问与两个开关的实际情况

对方 `week08/assistant_v1.py`（1,905 字节）里与「三问 / 开关」有关的代码是：

```python
if __name__ == "__main__":
    q_list = ["把字句的教学难点有哪些", "HSK4词汇量要求是多少", "《愚公移山》可以设计什么课堂活动"]
    for q in q_list:
        ...
        print("\n【use_rag=True 开启知识库】")
        print("A：", rag_answer(q))
        print("\n【use_rag=False 纯对话】")
        print("A：", normal_answer(q))
```

**看到的现象**：

- 三个问题**都会跑**，每题固定跑两遍（`rag_answer()` 与 `normal_answer()`），输出标题是
  「【use_rag=True 开启知识库】」「【use_rag=False 纯对话】」。
- 但**代码里没有 `use_rag` 参数，也没有 `prefer` 参数**——
  `rag_answer()` / `normal_answer()` 是两个写死的函数，各自直接调
  `ChatOllama(model="llama3")`，没有布尔开关，也没有本地/云端切换。
  README 与 Release 正文都写了「use_rag 切换模式，prefer 参数支持本地 Ollama 模型 / 云端 API 切换」，
  代码里这两个参数都不存在。
- **知识库是写死在代码里的三句话**（`text_content` 变量：HSK4 词汇量一句、把字句一句、愚公移山一句），
  没有 loader，也没有读任何学科资料文件；`Chroma.from_texts(splits, emb)` 没有 `persist_directory`，
  每次运行重建索引。
- 代码没有 import 第六周的 `llm.py`（仓库里有 `week6/ llm.py `），也没有 import `weekpath.py`
  （根目录有 `weekpath.py`，2547 字节），是自己另起了一套调用模型的代码。

---

## 维度 2 · README 能复现吗

**对方 README 在 `week08/ README.md`（文件名带前导空格）；仓库根目录没有 README.md**
（根目录只有 `week1/README.md` 等周目录文件）。

四段式是齐的（功能 / 怎么安装 / 怎么使用 / 已知问题），逐条照做的结果如下：

| README 的步骤 | 我做到哪一步 | 看到的现象 |
|---|---|---|
| 1. `pip install -r requirements.txt` | ✅ 做完了 | 7 个包装齐后 `import` 全部正常，依赖清单本身够用；但文件真名是 `week08/ requirements.txt`（带前导空格），在 Windows 上要写成 `pip install -r " requirements.txt"` 才能找到 |
| 2. `ollama pull qwen2.5:0.5b` + `ollama pull nomic-embed-text` | ✅ 两个模型本机都有 | 但**代码里写的是 `ChatOllama(model="llama3")`**，不是 `qwen2.5:0.5b`；`llama3`（约 4.7 GB）README 与 Release 都没让拉，于是运行时三问全部 404（见 §1.2） |
| 3. 在项目根目录新建 `.env`，写入 `DEEPSEEK_API_KEY=你的密钥` | —— | 代码里**没有任何地方读 `.env`**：没有 `load_dotenv()`，也没有出现 `DEEPSEEK_API_KEY`；而且 Release 正文写的是「复制 `.env.example` 为 `.env`」，**仓库里没有 `.env.example` 这个文件** |
| 4. 进入 week08 目录运行 `python assistant_v1.py` | ❌ 停在上面的 import | 见 1.2 |

**看到的现象（小结）**：README 的四段式写全了，依赖清单也够用；
但「怎么安装」与代码对不上——**模型名不一致**（README 让拉 `qwen2.5:0.5b`，代码要 `llama3`，
这一条直接导致三问全部 404）、密钥那一步指向的 `.env.example` 不存在、而且代码根本不读密钥；
再加上 §1.1 的检出失败，**照着 README 从头到尾走一遍，在 Windows 上到不了「三问有回答」这一步**。
（如果本机恰好有 `llama3`，代码应该能出答案——`llama3` 是讲义里教师演示机用的模型名。）

---

## 维度 3 · Release 发了吗

```
$ git tag
v1.0

$ git rev-parse v1.0
aae678259048f9e1cf2d105e5869695b559f42cf
```

```
GET https://gitee.com/api/v5/repos/chen_19eee/ai-portfolio1/releases
→ 1 条：tag_name=v1.0，name=学科智能问答助手 v1.0，created_at=2026-11-09T13:49:49+08:00，正文 659 字符
```

**看到的现象**：**远端有 `v1.0` 标签，也已经发布了 Release 页面** ✅，
正文分了「功能 / 怎么安装 / 怎么用 / 已知问题」四段，功能、安装、用法齐全 ✅。
两点观察：

1. 标签指向的提交 `aae6782`（2026-11-09 13:37「add week08/ mapping.md」）**不是最新提交**——
   最新是 `4b8d680`（14:02「删除文件 week08/ llm.py」），标签之后还有 4 次提交。
2. Release 正文里的「怎么安装」与 README 一样写着「复制 `.env.example` 为 `.env`」与
   `ollama pull qwen2.5:0.5b`，而仓库里没有 `.env.example`、代码要的是 `llama3`。

---

## 维度 4 · 有没有已知限制

**看到的现象**：**有写，而且是诚实的** ✅

`week08/ README.md` 的「已知问题」段：

> Mac ARM架构下Chroma向量库存在sqlite版本兼容问题，部分本地环境运行会报错。
> 代码接口规范完整，可切换云端环境完成演示。

**没有覆盖到的**（我复现时撞到的、但「已知问题」里没写的）：

| 我撞到的情况 | 「已知问题」里有没有 |
|------------|------------------|
| Windows 上 `git clone` 因带空格的文件名检出失败 | ❌ 没写 |
| 代码要的模型是 `llama3`，README 让拉的是 `qwen2.5:0.5b` → 三问全部 404 | ❌ 没写 |
| README / Release 让复制 `.env.example`，但仓库里没有这个文件 | ❌ 没写 |
| 代码里没有 `use_rag` / `prefer` 参数（README 与 Release 都写了有） | ❌ 没写 |

---

## 我照着做时看到的其他事实（只记录现象）

| 观察项 | 看到的情况 |
|---|---|
| 仓库结构 | 44 个文件；周目录 `week1` `week3` `week4` `week5` `week6` `week7` `week08`；根目录有 `weekpath.py`（2547 B）与 `rag_qa.py`（1861 B） |
| `week08/` 里的两套文件 | 带前导空格的旧版（` README.md`、` answer_log.md`、` mapping.md`、` requirements.txt`）与正常名的新版（`assistant_v1.py`、`answer_shturl`、`review.md`）并存 |
| `week08/ llm.py`、`week08/rag_qa.py` | 2026-11-09 13:34–13:35 加入（提交 `5ec44e3`、`e5f9dfc`），13:37 前后又被删除（提交 `18daaad`、`4b8d680`） |
| `week08/ mapping.md`（357 B） | 五行写的是「rag_qa.py 内置 knowledge_text 知识库文本」「rag_qa.py retrieve() 函数」；但 `week08/rag_qa.py` 已删除，根目录的 `rag_qa.py` 里是 `doc_content` 硬编码文本 + `ask()` 函数，没有 `knowledge_text`，也没有 `retrieve()` |
| `week08/answer_shturl`（1355 B） | 三问三答记录，每题含 use_rag=True / False 两版输出（文件没有 .md 后缀） |
| 知识库的实际规模 | `text_content` 共 140 字，切分后 **1 段**；`retriever.invoke('HSK4词汇量要求是多少')` 返回的就是这同一整段（见 §1.3） |
| `week08/review.md`（1313 B） | 两段反思：RAG 流水线反思（含「我没有做文件加载器，直接把文本写在代码里」「向量库没有持久化保存」）与「README 里『已知问题』为什么要诚实写」 |
| 《开源对照任务单》要求的三个文件 | `week08/` 下**没有** `read_notes.md`；映射表叫 ` mapping.md`（且文件名带前导空格，不是任务单写的 `rag_mapping.md`）；反思叫 `review.md`，内容是课后作业 1/2 的那两问，不是任务单第 4 步要的三问反思（也没有 `reflect.md`） |
| `.gitignore` | 仓库里**没有** `.gitignore`；`.env*` 文件在库里查不到（`git ls-tree` 遍历 44 个 blob 无命中），但也没有用来挡住后续提交 |
| 根目录 `rag_qa.py`（1861 B） | 是 W7 时期的脚本：`doc_content` 硬编码「被字句」资料，`MODEL = "llama3"`，走 Ollama `/api/generate` |
| `IMG_5102.PNG` / `IMG_5103.PNG` / `IMG_5104.PNG` | 根目录三张图片（各一张课程笔记/截图） |

---

## 我复现时用的步骤

```bash
git clone https://gitee.com/chen_19eee/ai-portfolio1.git peer_chen_19eee
cd peer_chen_19eee                     # ← 在 Windows 上这里就失败了（invalid path）
# 改用 git show 把文件取出来，文件名改成正常名字后：
python -m venv venv
venv\Scripts\pip install -r "week08/ requirements.txt"
cd week08 && python assistant_v1.py
git tag ; git rev-parse v1.0 ; git log --oneline -14
```

补充说明（我本机环境问题，与对象仓库无关）：

- 第一次 `git clone` 在我这台机器上报
  `schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS (0x8009030e)`，
  改用 `git -c http.proxy= -c http.sslBackend=openssl clone` 后克隆成功；
- `pip install` 我用了清华镜像 `-i https://pypi.tuna.tsinghua.edu.cn/simple`，
  默认源在我这台机器上很慢。
