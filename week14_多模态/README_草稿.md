# Capstone v2.0 · README 草稿

> 讲义作业 3 第 ③ 项：起草 README 骨架（**安装 / 启动 / 已知限制**三节，各写一行草稿）。
> 这是**草稿**，最后一周按实际演示再定稿。

---

## 一、一行草稿（三节各一行，先写清楚再展开）

| 节 | 一行草稿 |
|---|---|
| **安装** | `pip install -r requirements.txt && ollama pull qwen2.5:3b && ollama pull nomic-embed-text && python week14_多模态/fetch_whisper.py small` |
| **启动** | `streamlit run app.py` → 浏览器打开 `http://localhost:8501`（不联网也能跑，除图像/朗读外） |
| **已知限制** | 本机视觉模型慢（209 秒/张）；ASR 20 秒；没有云端密钥所以**所有素材不出本机**；TTS 用第三方云服务（已披露） |

---

## 二、安装

### 依赖

```bash
pip install -r requirements.txt
```

包含：`streamlit`、`openai`、`python-dotenv`、`faster-whisper`、`edge-tts`、`pillow`、`pypinyin`

### 模型（三样，都不联网下载，除最后一项）

```bash
ollama pull qwen2.5:3b           # 文本引擎（W6 双引擎的本地一路）
ollama pull nomic-embed-text     # 向量模型（W7 RAG 检索）
ollama pull qwen2.5vl:3b         # 视觉模型（W14 看图）
```

### ASR 权重（第一次要下，**不入库**）

```bash
python week14_多模态/fetch_whisper.py small     # 约 460 MB，下到 week14_多模态/models/
```

> 走 `https://hf-mirror.com` 镜像（国内可达）；模型文件不进 Git，
> `.gitignore` 里已经排除了 `models/` 与 `*.bin`。

### 密钥（可选）

```bash
copy .env.example .env     # Windows
# 填 QWEN_API_KEY（或 DASHSCOPE_API_KEY / OPENAI_API_KEY）
```

**没有密钥也能跑**：所有链路都有本机兜底（讲义 11.1「两条都留」）。
有密钥就自动切云端（更快），没有就走本机（更慢但素材不出本机）。

---

## 三、启动

```bash
streamlit run app.py
```

- 本机：<http://localhost:8501>
- 端口被占：`streamlit run app.py --server.port 8502`

### 五个页签

| 页签 | 做什么 | 依赖 |
|---|---|---|
| **① 学科问答** | RAG 检索 + 双引擎作答，答案带【依据N】 | Ollama + 嵌入模型 |
| **② 看图出题** | 上传/选择教学图片 → 生成「看图写话」题 + 3 条评分要点 | 视觉模型（慢） |
| **③ 口语练习** | 录音 → 转写 → 流利度报告（语速/停顿）+ 逐字注音 | ASR 模型 |
| **④ 成语接龙** | 打开 W13 的单文件游戏（iframe 或链接） | 无（纯前端） |
| **⑤ 开源改造** | 展示注音核对结果、组合式链路、许可证核查表 | 无（读文件） |

### 单独跑各周作品（不经过 Streamlit）

```bash
python week08/assistant_v1.py                      # W8 助手 v1.0
python week09/tool_agent.py --trace                # W9 工具调用
python week10_MCP/demo_client.py                   # W10 MCP 客户端
python week11_智能体/planner_agent.py              # W11 备课智能体
python week12_低代码/local_replica.py              # W12 三段式反馈
python week14_多模态/multimodal.py --local         # W14 图像 + 语音
python week14_多模态/voice_demo.py --port 8766     # W14 语音三段链路
python week14_多模态/fluency_lab.py                # W14 口语三件套
```

---

## 四、已知限制（**这是最该写清楚的一节**）

| # | 限制 | 影响 | 缓解 |
|---|------|------|------|
| 1 | **本地视觉模型 209 秒/张** | 现场演示会超时 | 路演用录屏；或填云端密钥切 `qwen4-max` |
| 2 | **本地 ASR 20 秒**（云端基线 1.2 秒） | 不适合课堂实时口语练习 | 本机链路定位是「隐私 + 断网兜底」，不是「快」 |
| 3 | **本机 3b 的点评质量一般** | 会说「拼写正确」（口语里没这回事）、建议重复 | 正式教学用云端；本机只做演示 |
| 4 | **没有云端密钥** | 图像/转写/点评全走本机 | README 写清申请步骤；`.env` 不入库 |
| 5 | **TTS 是第三方云服务**（edge-tts → 微软 Edge） | 合成时数据出本机 | 已在界面和文档披露；如需完全本机可换 Kokoro-82M（Apache-2.0） |
| 6 | **多端同步未做** | 只能在讲台这台机器演示 | 明确写「未做 + 原因」，不假装有 |
| 7 | **麦克风需 HTTPS 或 localhost** | 手机跨端测不了 | 讲义说手机跨端要隧道，属于部署课内容 |
| 8 | **回声消除未做** | TTS 播放时可能被自己的声音触发打断 | 真实产品需 AEC；这是已知缺陷，不是 bug |
| 9 | **未验证「连续 30 轮无崩溃」** | 讲义 L2 基线之一 | 无头浏览器没有麦克风，真机连续测试需人在场 |
| 10 | **模型权重不入库** | clone 后要重新下载（约 460MB + 3.2GB） | `fetch_whisper.py` 与 `ollama pull` 两条命令写进安装节 |

---

## 五、素材与隐私（路演时可能被问，先写好）

- 本仓库所有教学素材**均为自绘 / 自编**：`pic1.jpg` 是 PIL 画的，
  `student_speech.mp3` 是 edge-tts 合成的，**没有任何真人录音或照片**
- `data/private/` 已在 `.gitignore` 中排除
- 本机链路的素材**不出这台电脑**；TTS 合成时会出（第三方云服务，已披露）
- 真实学生素材的规矩：授权 → 脱敏 → 优先本机 → 上云前写明用途与保留期

---

## 六、致谢与引用

- RAG 流水线：LangChain 官方 Retrieval 文档（docs.langchain.com）
- 知识库助手结构：Datawhale llm-universe C3/C4（仅参考思路）
- 开源项目：pypinyin (MIT)、faster-whisper (MIT)、edge-tts (非开源·云服务)
- 形象素材：本人自绘 SVG
