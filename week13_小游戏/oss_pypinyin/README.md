# 开源项目自选作业 · pypinyin（A 档）

> 讲义第九节。我选的项目：**mozillazg/python-pinyin**（拼音注音，MIT，A 档 1–2h）
> 对应周：W2 / W7（讲义 9.2 表）；我的用法：**给成语接龙小游戏批量核对/生成注音**。
> 本周完成：**选定项目 + 许可证核查表 + 跑通原项目 + 已动手改造**（改造说明见 `改造说明.md`）。

---

## 一、为什么选它（一句话）

我的游戏里 99 条成语的拼音是**我一条条手写**的，而 HSK 学习者对声调错零容忍——
pypinyin 正好能把「人工核 99 条」压成「人工核有分歧的那几条」，
这不是为了做作业硬凑的题目，是**我真的需要的工具**。

---

## 二、五件交付物对照（讲义 9.4）

| # | 交付物 | 要求 | 在哪 |
|---|--------|------|------|
| 1 | **可运行** | 能跑起来；README 写清启动命令；附截图 | 本文件第三节 + `run_log.txt` |
| 2 | **改造说明** | ≥3 处改动，每处写：改了什么 / 为什么 / 动的是哪个文件哪一段 | [`改造说明.md`](改造说明.md)（6 处） |
| 3 | **许可证核查表** | 四列 + 结论一句话 | 本文件第四节 |
| 4 | **改动对照** | `git diff` 摘要或前后对比 | 本文件第五节 + `idiom_pinyin.tsv`（改前 vs 改后） |
| 5 | **AI 使用披露** | 哪些是 AI 写的、我读了没有、我改了什么 | 本文件第六节 |

---

## 三、可运行：怎么跑、跑出了什么

### 3.1 安装与验证（真实输出）

```bash
pip install pypinyin
python -c "from pypinyin import pinyin, Style; print(pinyin('愚公移山', style=Style.TONE))"
# [['yú'], ['gōng'], ['yí'], ['shān']]
```

版本：**pypinyin 0.55.0**（2026-12 装到的最新版；上游仓库最近一次推送是 2026-12-13）。

### 3.2 我的改造脚本怎么跑

```bash
cd week13_小游戏/oss_pypinyin
python gen_pinyin.py            # 核对：把 pypinyin 的结果和我手写的拼音逐条比对
python gen_pinyin.py --emit     # 产出 TSV 对照表（改前/改后都能看）
python gen_pinyin.py --json     # 产出 JSON（网页可直接引用）
python fix_pinyin.py            # 把核出的错注音修回游戏文件
python check_licenses.py        # 复查三个仓库的许可证
```

### 3.3 跑出来的结果（**这是本次作业最有价值的一段**）

第一次跑，**99 条里有 4 条不一致**：

```
词库条目：99 条
与手写拼音不一致：4 条
  线断风筝     手写=xiàn duàn fēng zheng    pypinyin=xiàn duàn fēng zhēng
  强词夺理     手写=qiáng cí duó lǐ         pypinyin=qiǎng cí duó lǐ
  散兵游勇     手写=sàn bīng yóu yǒng       pypinyin=sǎn bīng yóu yǒng
  废寝忘食     手写=fèi qīn wàng shí        pypinyin=fèi qǐn wàng shí
```

**逐条判断（谁对谁错，不能一律信 pypinyin）**：

| 成语 | 手写 | pypinyin | 谁对 | 依据 |
|---|---|---|---|---|
| 线断风筝 | fēng **zheng** | fēng **zhēng** | **我对** | 「风筝」的「筝」读轻声 zheng；pypinyin 给的是单字本调 |
| 强词夺理 | **qiáng** | **qiǎng** | **pypinyin 对** | 此处「强」义为「勉强」，读三声 qiǎng |
| 散兵游勇 | **sàn** | **sǎn** | **pypinyin 对** | 「散兵」指溃散的兵，读三声 sǎn |
| 废寝忘食 | **qīn** | **qǐn** | **pypinyin 对** | 「寝」只有 qǐn 一个读音，我写的是一声，纯属手误 |

→ 结论：**3 条是我错了**（已改），**1 条是 pypinyin 错了**（已加进我的校正表）。
改完再跑：**99 条全部一致**。

```
词库条目：99 条
与手写拼音不一致：0 条
```

**这件事的教学意义**：如果我不做这个核对，游戏里会带着 3 个错的声调上课堂；
HSK 学生跟着读错，是实打实的教学事故。

---

## 四、许可证核查表（四列 + 结论）

> 讲义 9.3 硬线一：**代码许可 ≠ 数据 / 权重许可**。
> pypinyin 的 pip 包里除了代码，还塞了两个大数据文件：
> `phrases_dict.json`（2.5 MB，词组读音）、`pinyin_dict.json`（789 KB，单字读音）。
> 它们来自**另外两个仓库**，必须分别查。

| 项目 | 代码许可 | 数据 / 模型许可 | 我的用法是否触发限制 |
|---|---|---|---|
| **mozillazg/python-pinyin**（主体） | **MIT**（`dist-info/licenses/LICENSE.txt`：`The MIT License (MIT) Copyright (c) 2016 mozillazg`） | ——（本仓库只有代码） | **不触发**。MIT 允许商用、修改、再分发，只要求保留版权声明。我在自己的作业里**调用**它，不是分发它的修改版，故只需在文档里署名来源 |
| **mozillazg/pinyin-data**（单字读音 → `pinyin_dict.json`） | **MIT**（`Copyright (c) 2016 mozillazg`） | 同上（数据本身也在 MIT 下） | **不触发**。同上 |
| **mozillazg/phrase-pinyin-data**（词组读音 → `phrases_dict.json`） | **MIT**（`Copyright (c) 2017 mozillazg`） | 同上 | **不触发**。同上 |

**三个仓库的实时核查结果**（`python check_licenses.py`，2026-12-14 实跑）：

```
mozillazg/python-pinyin        MIT ｜ 最近推送 2026-12-13 ｜ star 5401
mozillazg/pinyin-data          MIT ｜ 最近推送 2026-12-13 ｜ star 1537
mozillazg/phrase-pinyin-data   MIT ｜ 最近推送 2026-11-22 ｜ star  536
```

**结论（一句话）**：**代码与数据三项全部 MIT，我的用法（调用 + 在作业仓库里引用生成结果）不触发任何限制，
只需保留版权声明并在文档中署名来源 —— 这是我这次能放心用的前提。**

**顺带核实的两件事**（讲义 9.3 另外两条硬线，与我的项目相关）：

1. **硬线二「免费能调用 ≠ 开源」——我正好撞上了**：
   W14 预习的自编朗读音频，我是用 `edge-tts` 合成的。
   edge-tts 免费、不需要显卡，但它调的是**微软 Edge 的云端语音服务**，
   必须联网、不是本地模型、无法私有化 —— **讲义 9.3 举的例子就是它**。
   所以我在 `week14_多模态/素材来源.md` 里明确写了「语音由第三方云服务合成」，
   **不会**写成「开源 TTS」。这条边界是 pypinyin 没有、但同类工具会有的坑。
2. **硬线三「CC BY-SA 有传染性」——我的项目不受影响**：
   pypinyin 用的是 MIT，不是 CC BY-SA，所以我把生成的拼音表放进自己的仓库，
   不必以 CC BY-SA 开放。（对比：如果我用的是 CC-CEDICT 的词典数据，改过再分发就必须同样开放。）

---

## 五、改动对照（证明改动真实存在）

### 5.1 代码：我新增的文件（对上游 pypinyin 一个文件都没改，只调用）

```
week13_小游戏/oss_pypinyin/gen_pinyin.py        # 核对/生成，含成语多音字校正表
week13_小游戏/oss_pypinyin/fix_pinyin.py        # 把核出的错注音写回游戏
week13_小游戏/oss_pypinyin/check_licenses.py    # 许可证复查
week13_小游戏/oss_pypinyin/idiom_pinyin.tsv     # 99 条对照表（改后）
week13_小游戏/oss_pypinyin/idiom_pinyin.json    # 同上的 JSON 版
```

### 5.2 数据：游戏里 3 条注音被改正（这是最硬的证据）

```diff
- {w:"强词夺理", py:"qiáng cí duó lǐ",  ...}
+ {w:"强词夺理", py:"qiǎng cí duó lǐ",  ...}

- {w:"散兵游勇", py:"sàn bīng yóu yǒng", ...}
+ {w:"散兵游勇", py:"sǎn bīng yóu yǒng", ...}

- {w:"废寝忘食", py:"fèi qīn wàng shí", ...}
+ {w:"废寝忘食", py:"fèi qǐn wàng shí", ...}
```

复现：`cd week13_小游戏/oss_pypinyin && python gen_pinyin.py`

---

## 六、AI 使用披露

> 讲义 9.4 交付物 5：哪些代码是 AI 写的、我读了没有、我改了什么。**缺披露段按红线处理。**

| 部分 | 谁写的 | 我读了没有 | 我改了什么 |
|---|---|---|---|
| `gen_pinyin.py` 的骨架（读 HTML、正则抽词库） | 我在 AI 辅助下写 | 读了 | 正则一开始匹配不到 `const LIB`（跨行数组），改成 `re.S` 才成 |
| `IDIOM_FIX` 校正表 | **我逐条对着词典核的** | —— | 表里 7 条成语 + 2 条反例，每条都是我判断「pypinyin 会读错」才收进来的 |
| `py_of()` 的拍平逻辑 | 我写的 | 读了 | pypinyin 返回 `[['yú'], ['gōng']]` 嵌套结构，我拍平成 `"yú gōng"`，因为要直接拼进 HTML |
| `check_licenses.py` | 我在 AI 辅助下写 | 读了 | 第一版直接用 `/license` 接口，拿不到 LICENSE 原文（404），改成 `/contents/LICENSE` + base64 解码 |
| `fix_pinyin.py` | 我写的 | 读了 | 一开始用 PowerShell 内联 Python 写，中文引号转义全乱，改成独立 .py 文件 |
| 3 条注音修正的判断 | **我逐条查词典判断的** | —— | 谁对谁错是我判的，不是让 AI 说「pypinyin 一定对」——结果确实有 1 条是 pypinyin 错 |

**我的原则**：AI 帮我写「怎么读文件、怎么发请求」这类代码；**「哪个读音是对的」这种判断我自己做**，
因为拼音错不错是学科问题，不是代码问题。

---

## 七、学科价值（谁会用、怎么用）

| 谁 | 怎么用 | 得到什么 |
|---|---|---|
| **做 HSK 课件的老师** | 把自己的一批成语/生词丢进 `gen_pinyin.py`，一条命令拿到带声调的拼音表 | 不用一个个查词典、不会写错声调 |
| **我这个游戏的玩家（HSK3–4 学习者）** | 每接一个成语，卡片上直接显示拼音 | 见到不会读的字可以当场读出来，不必另开词典 |
| **下学期的我（Capstone）** | 拼音数据以 JSON 形式给出（`idiom_pinyin.json`），网页可直接引用 | 加新成语时不用手写拼音，跑一遍脚本即可 |

**为什么这不是「改文案 / 换配色」**：它动的是**数据正确性**——
3 个声调错误被改正，且以后新增成语不会再错。这是讲义评分维度里「学科价值 20 分」要的东西。
