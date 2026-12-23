# 华文小助手 v2.0 · 国际中文教学智能助手

> 407P1122《人工智能在学习环境中的应用与实践》· 沈家如 · 学号 f25210218
> **期末考核交付物 Capstone v2.0**：把一学期的产出（助手 v1.0、工具调用、MCP、多步规划、低代码智能体、
> 小游戏与形象、多模态与语音）装进一个**能演示、能上线、能复现**的产品。
>
> 主线：**口语陪练** —— 录音 → 转写 → **定位到时间戳**的流利度反馈 → 逐字注音。
> 默认**全本机运行，素材不出这台电脑**。

---

## 一、安装

### 1.1 依赖

```bash
pip install -r requirements.txt
```

核心：`streamlit`（壳）、`openai`（OpenAI 兼容客户端）、`python-dotenv`（读 .env）、
`faster-whisper`（本机 ASR）、`edge-tts`（朗读合成）、`pypinyin`（注音）、`Pillow`（图像）。

### 1.2 模型（三样）

```bash
ollama pull qwen2.5:3b         # 文本引擎（备课智能体、点评）
ollama pull nomic-embed-text   # 向量模型（RAG 检索）
ollama pull qwen2.5vl:3b       # 视觉模型（看图出题）
```

### 1.3 ASR 权重（第一次要下，**不入库**）

```bash
python week14_多模态/fetch_whisper.py small     # 约 460 MB → week14_多模态/models/
```

> 走 `https://hf-mirror.com` 镜像（国内可达）。
> 权重不进 Git（`.gitignore` 已排除 `models/` 与 `*.bin`），`fetch_whisper.py` 负责复现。
> 多个工作副本共用一份权重：设环境变量 `LOCAL_ASR_MODEL_DIR=<权重目录>`。

### 1.4 密钥（**可选**）

```bash
copy .env.example .env       # Windows
# 填 QWEN_API_KEY（或 DASHSCOPE_API_KEY / OPENAI_API_KEY）
```

> **没有密钥也能完整跑**：所有链路都有本机兜底（讲义 11.1「两条都留」）。
> 填了密钥自动切云端（更快，但素材出本机）。
> `.env` 已在 `.gitignore` 里，**绝不提交**。

---

## 二、启动

```bash
cd week15_部署
python -m streamlit run app.py            # → http://localhost:8501
```

端口被占：`python -m streamlit run app.py --server.port 8502`

### 五个页签

| 页签 | 做什么 | 依赖 | 证据 |
|---|---|---|---|
| **① 口语陪练**（主线） | 上传/用样例朗读 → 转写 → 语速 + 停顿次数 + **停顿定位（秒级）** + 逐字注音 | ASR 权重 | `week15_部署/screenshots/capstone_02_口语陪练.png` |
| **② 看图出题** | 教学插图 → 「看图写话」练习题 + 3 条评分要点 | 视觉模型 | `screenshots/capstone_03_看图出题.png` |
| **③ 备课智能体** | RAG 检索学科资料 → 多步规划 → 逐步执行 → 一页备课单 | Ollama + 嵌入模型 | `screenshots/capstone_04_备课智能体.png` |
| **④ 情绪形象** | 答对=鼓励 / 答错=纠错 / 规则提示=讲解，三张自绘 SVG | 无（纯前端） | `screenshots/capstone_05_情绪形象.png` |
| **⑤ 开源改造** | 许可证核查表 + 改造说明 + 组合式链路 | 无（读文件） | `screenshots/capstone_06_开源改造.png` |

### 单独跑各周作品（不经过壳）

```bash
python week08/assistant_v1.py                      # W8 助手 v1.0（RAG + 双引擎）
python week09/tool_agent.py --trace                # W9 手写工具调用
python week10_MCP/demo_client.py                   # W10 MCP 客户端
python week11_智能体/planner_agent.py              # W11 备课智能体（含注入防护）
python week12_低代码/local_replica.py              # W12 三段式反馈 + 情绪标签
python week14_多模态/multimodal.py --local         # W14 图像 + 语音
python week14_多模态/voice_demo.py --port 8766     # W14 语音三段链路（L0/L1/L2 + 打断）
python week14_多模态/fluency_lab.py                # W14 口语三件套（组合式链路）
node week13_小游戏/verify_logic.js week13_小游戏/subject_game.html   # W13 游戏 27 条断言
```

### 演示视频

`week15_部署/演示视频.mp4`（约 100 秒，真实录屏 + 烧录字幕）。
逐字稿见 [`week15_部署/演示视频_逐字稿.md`](week15_部署/演示视频_逐字稿.md)。

---

## 三、已知限制

> 「已知限制」不是丢分项，是诚实项（讲义第三节第 5 步：优秀档要求写已知限制）。

| # | 限制 | 影响 | 缓解 |
|---|---|---|---|
| 1 | **本地视觉模型 209 秒/张**（纯 CPU 3b） | 现场演示会超时 | 课堂用录屏；或填云端密钥切 `qwen4-max` |
| 2 | **本地 ASR 20 秒/段**（云端基线 1.2 秒） | 不适合课堂实时口语练习 | 本机链路定位是「隐私 + 断网兜底」，不是「快」 |
| 3 | **本地 3b 的点评质量一般** | 会说「拼写正确」（口语里没这回事）、建议重复 | 正式教学用云端；本机只做演示 |
| 4 | **没有云端密钥** | 图像/转写/点评全走本机 | README 写清申请步骤；`.env` 不入库 |
| 5 | **TTS 是第三方云服务**（edge-tts → 微软 Edge） | 合成时数据出本机 | 已在界面与文档披露；如需全本机可换 Kokoro-82M（Apache-2.0） |
| 6 | **语音流式识别未做** | 是「录完一段一次性转写」，不是边说边出字 | 真流式要 WebSocket（教师机的 `qwen-audio-3.0-realtime-plus`），无 key 走不了 |
| 7 | **回声消除未做** | TTS 播放时可能被自己的声音触发打断 | 真实产品需 AEC；这是已知缺陷不是 bug |
| 8 | **未验证「连续 30 轮无崩溃」** | 讲义 L2 基线之一 | 无头浏览器没有麦克风，真机连续测试需人在场 |
| 9 | **多端同步（M4）未做** | 只能在讲台这台机器演示 | 明确写「未做 + 原因」，不假装有 |
| 10 | **模型权重不入库** | clone 后要重新下载（约 460 MB + 3.2 GB） | `fetch_whisper.py` 与 `ollama pull` 两条命令写进安装节 |
| 11 | **仅在 Windows 11 + Python 3.11 验证** | 其他系统可能有路径/编码差异 | `weekpath.py` 用 `os.path` 相对定位，不依赖 cwd |

---

## 四、技术整合（≥3 项学期技术，每项有可验证痕迹）

| 技术 | 周 | 在哪 | 可验证痕迹 |
|---|---|---|---|
| **RAG 检索** | W7/W8 | `week07_RAG/rag_qa.py` | 答案带【依据N】；语料指纹变了自动重建索引 |
| **工具调用** | W9 | `week09/tool_agent.py` | 手写 Function Calling 循环 + 白名单 AST 计算器（不用 `eval`） |
| **MCP 协议** | W10 | `week10_MCP/hsk_mcp_server.py` | 标准 MCP 服务端 3 工具 + 最小客户端 |
| **多步规划 + 安全** | W11 | `week11_智能体/planner_agent.py` | Plan-then-Execute 四步；**提示注入实验**：1.5b 被劫持 → 加入口拦截后恢复 |
| **低代码 + 选型反思** | W12 | `week12_低代码/` | 三段式反馈 + 需教师复核 + 情绪标签；300 字三维度选型反思 |
| **情绪形象** | W13 | `week13_小游戏/` | 标签 → 表情映射 + 降级路径；Node 27 条断言 |
| **多模态 + 语音** | W14 | `week14_多模态/` | 看图出题 + ASR + 流利度报告；**打断实测 1 ms** |
| **开源改造** | W13/W14 | `week13_小游戏/oss_pypinyin/` | pypinyin × faster-whisper 组合；**已提上游 issue #398** |
| **部署** | W15 | `week15_部署/app.py` | Streamlit 壳（本文件） |

---

## 五、交付物清单（期末考核 6 件）

| # | 交付物 | 在哪 | 可运行 |
|---|---|---|---|
| ① | **Capstone v2.0 源码** | 本仓库，tag `v2.0` | ✅ `streamlit run week15_部署/app.py` |
| ② | **README** | 本文件 | ✅ 三节齐全可复现 |
| ③ | **2 分钟演示视频** | [`week15_部署/演示视频.mp4`](week15_部署/演示视频.mp4)（+ [逐字稿](week15_部署/演示视频_逐字稿.md)） | ✅ 真实录屏 |
| ④ | **项目报告**（1000 字五段） | [`项目报告.md`](项目报告.md) | 📄 文档 |
| ⑤ | **路演材料**（3 分钟现场） | [`week15_部署/路演材料_3分钟.md`](week15_部署/路演材料_3分钟.md)（+ 2 页 PPT 草稿） | ✅ 脚本可照跑 |
| ⑥ | **开源贡献记录** | [`开源贡献记录.md`](开源贡献记录.md) | 📄 文档 |

**另附**（不计入 6 件，是过程证据）：
[`week15_部署/交付物盘点.md`](week15_部署/交付物盘点.md)（P2 盘点表）、
[`week15_部署/密钥自查记录.md`](week15_部署/密钥自查记录.md)（P4 两行命令输出）。

---

## 六、隐私与红线

- **所有教学素材均为自编/自绘**：`pic1.jpg` 是我用 PIL 画的、`student_speech.mp3` 是 edge-tts 合成的，
  **没有任何真人录音或照片**；来源与披露见 `week14_多模态/素材来源.md`
- **`.env` 从未入仓**（含历史提交）；提交前跑过 `git status` 与 `git log --all -- .env`，输出见
  [`week15_部署/密钥自查记录.md`](week15_部署/密钥自查记录.md)
- **模型权重不入库**；`data/private/` 已排除
- 本机链路素材**不出这台电脑**；TTS 合成时会出（第三方云服务，已披露）

---

## 七、致谢与引用

- RAG 流水线：LangChain 官方 Retrieval 文档
- 知识库助手结构：Datawhale llm-universe C3/C4（仅参考思路）
- 开源项目：**pypinyin**（MIT）、**faster-whisper**（MIT）、edge-tts（**LGPL v3 · 第三方云服务**）
- 形象素材：本人自绘 SVG
- 参考文档：课程《收官讲义》《期末考核作业要求（正式版）》与周周讲义
