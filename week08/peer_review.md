# 第 8 周互评记录（peer_review.md）

| 项目 | 内容 |
|---|---|
| 评阅对象 | 魏恩彤 |
| 对象仓库 | https://github.com/sayo0305/ai-portfolio |
| 评阅人 | 沈家如 |
| 评阅日期 | 2026-11-09 |
| 复现方式 | 把对象仓库克隆到本地，按对方仓库里的目录结构逐条执行命令 |

> **本文只记录「我照着做时看到了什么」，不评分、不评价人。**
> 观察时点：2026-11-09 14:05（对象仓库最后一次提交为 2026-11-02 14:05:57 +0800）。
> 环境：Windows / git 2.55.0 / Python 3.11.0（`python` 在 PATH 中）。

---

## 维度 1 · 能不能跑

### 1.1 三问三答主程序

```
$ python assistant_v1.py
python: can't open file 'C:\Users\shenj\AppData\Local\Temp\...\peer_sayo0305\assistant_v1.py': [Errno 2] No such file or directory
```
（stdout 0 字节；stderr 147 字节；退出码 2；耗时 931 ms）

**看到的现象**：仓库里没有 `assistant_v1.py`，也没有 `week08/` 目录；
递归查找名称匹配 `assistant_v1*` 的文件没有任何结果。
所以不是「跑起来报错」，而是这个文件目前还不存在，三问三答无从执行。

### 1.2 仓库里已有的四个脚本

四条命令的 stdout 都是 0 字节，退出码 1，耗时 230–279 ms，报错原文如下：

```
$ python week07_RAG/rag_qa.py "HSK4 需要掌握多少词汇？"
Traceback (most recent call last):
  File "...\peer_sayo0305\week07_RAG\rag_qa.py", line 8, in <module>
    import weekpath  # noqa: E402  数据路径 + 加载 .env
    ^^^^^^^^^^^^^^^
ModuleNotFoundError: No module named 'weekpath'

$ python week06_双引擎/llm.py
  File "...\peer_sayo0305\week06_双引擎\llm.py", line 8, in <module>
    import weekpath  # noqa: E402  跨周导入 + 加载 .env
ModuleNotFoundError: No module named 'weekpath'

$ python week03_Python/vocab_tool.py
  File "...\peer_sayo0305\week03_Python\vocab_tool.py", line 11, in <module>
    import weekpath  # 统一解析 data/ 路径，换目录也不会找不到文件
ModuleNotFoundError: No module named 'weekpath'

$ python week04_API-/week4_api_bot.py "你好"
  File "...\peer_sayo0305\week04_API-\week4_api_bot.py", line 8, in <module>
    import weekpath  # noqa: E402  加载 .env
ModuleNotFoundError: No module named 'weekpath'
```

**看到的现象**：这四个脚本在 `import weekpath` 之前都写了
`sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))`，
也就是都到**仓库根目录**去找 `weekpath` 模块；而仓库根目录没有 `weekpath.py`。
全仓库唯一同名的文件是 `week04_API-\__pycache__\weekpath.cpython-310.pyc`（2,883 字节，只有字节码、没有源码）。
`grep "weekpath"` 全仓 19 处命中，都在这几个脚本里。

---

## 维度 2 · README 能复现吗

```
$ cat README.md
# ai-portfolio
```
（文件共 14 字节，无换行符）

**看到的现象**：README 里只有一个标题，没有「怎么装」「怎么用」两段。
所以照着 README 走，第一步就没有可执行的动作：没有依赖清单、没有拉模型的命令、没有 `.env` 的说明、没有运行命令。
另外，仓库里**没有 `.gitignore`**（遍历 main 分支全部 27 个 blob 都没找到），
但 `week4_api_bot.py` 和 `llm.py` 的注释都写着「.gitignore 已排除」。

---

## 维度 3 · Release 发了吗

```
$ git tag
（输出为空，标签数 0）

GET https://api.github.com/repos/sayo0305/ai-portfolio/releases  →  []
```

**看到的现象**：远端既没有 `v1.0` 标签，也没有 Release 页面。
提交历史共 25 条，最后一条是 `2026-11-02 14:05:57 +0800` 的 `Add files via upload`。
远端现有分支三个：`main`、`第一周`、`第六周作业`；`git status --short` 为空。

---

## 维度 4 · 有没有已知限制

**看到的现象**：README 只有 14 字节的标题，里面没有「已知问题」段落；
仓库里也没有别的文件在记录限制（例如 `week05_本地部署/ollama_notes.md` 里有排错记录，
但没有针对 v1.0 助手的限制说明）。

---

## 我照着做时看到的其他事实（只记录现象）

| 观察项 | 看到的情况 |
|---|---|
| `week07_RAG/data/等级标准节选.txt.txt` | **0 字节空文件**（git blob sha = `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391`，即 git 的空 blob）；而 `rag_qa.py` 第 18 行读的是 `weekpath.data_path("等级标准节选.txt")`，与仓库里的文件名「等级标准节选.txt.txt」对不上 |
| `week04_API-/` | 没有 `weekpath.py` 源文件，只有 `__pycache__\weekpath.cpython-310.pyc` 与 `__pycache__\week4_api_bot.cpython-310.pyc` 两个字节码文件 |
| `__pycache__` | `week04_API-/` 与 `week07_RAG/` 下的 `.pyc` 缓存文件都在仓库里 |
| `chat_log.txt` | `week03_Python/` 与 `week04_API-/` 各有一份，内容完全相同（同一个 git blob） |
| `week02_提示词/prompt-library/` | 只有 `出题.md`（763 字节）、`教案扩展.md`（636 字节）两个 `.md`，没有 `prompt_iteration_log.md` |
| 两份模板的「最佳示例」段 | 都还是占位文字：「（把你实测效果最好的一次输出粘贴在这里）」「（粘贴你实测最好的一次输出）」 |
| `week06_双引擎/` | 测试记录的文件名是 `week06_test_log.md.txt`（用 `.txt` 后缀装 Markdown 内容） |
| `ollama_notes.md` | 有一处笔误：「0.5b模型体积仅有986python llm.pyMB」（同一文件第 5 节另有正常的「约986MB」） |
| 提交信息 | 25 条里大量是 `Add files via upload` / `Delete ...`，其中 2026-10-26 连续删除了 `week06`、`test_params.py`、`填空题练习.txt`、`练习.txt`、`练习实录` 等文件 |

---

## 我复现时用的步骤

```bash
git clone https://github.com/sayo0305/ai-portfolio peer_sayo0305
cd peer_sayo0305
python assistant_v1.py
python week07_RAG/rag_qa.py "HSK4 需要掌握多少词汇？"
python week06_双引擎/llm.py
python week03_Python/vocab_tool.py
python week04_API-/week4_api_bot.py "你好"
git tag
git log --oneline
```

补充说明：第一次 `git clone` 在我这台机器上报
`schannel: AcquireCredentialsHandle failed: SEC_E_NO_CREDENTIALS (0x8009030e)`，
改用 `git -c http.proxy= -c http.sslBackend=openssl clone` 后克隆成功——
这是我本机的 TLS/代理环境问题，与对象仓库无关。
