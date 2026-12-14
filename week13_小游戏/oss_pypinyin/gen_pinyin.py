# -*- coding: utf-8 -*-
"""gen_pinyin.py —— 用 pypinyin（MIT）核对并生成成语接龙的注音数据。

【这是什么】
  这是「开源项目自选作业」的改造产物：
  底层用 mozillazg/python-pinyin（MIT），改造点是——
   ① 把「单个成语 → 带声调拼音串」封成一个可复用的函数；
   ② 加一层**成语多音字校正表**（pypinyin 的通用词库对成语不总是准，
      比如「长驱直入」的「长」必须读 cháng，不能读 zhǎng）；
   ③ 把 pypinyin 的输出和我游戏词库里**手写的拼音**逐条比对，
      不一致的列出来，让人工判断是「我写错了」还是「pypinyin 判断错了」。

【为什么要做这个改造】
  游戏里的拼音是我一个个手写的（104 条），手写最容易出错；
  而 HSK 学习者的注音错一个声调就是教学事故。
  用 pypinyin 批量化核对，能把「人工核 104 条」变成「人工核 有分歧的那几条」。

【怎么用】
  python gen_pinyin.py             # 核对模式：比对并报告分歧
  python gen_pinyin.py --emit      # 生成模式：输出一份新的拼音对照表
  python gen_pinyin.py --json      # 输出 JSON（可被网页直接引用）
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(os.path.dirname(HERE), "subject_game.html")

from pypinyin import Style, lazy_pinyin, load_phrases_dict, pinyin  # noqa: E402

# ---------------------------------------------------------------------------
# 改造点 ②：成语里的多音字校正表
# pypinyin 的确会读「长」的多音，但在四字成语里没有上下文线索时它按常用读音走，
# 于是「长驱直入」会被读成 zhǎng qū zhí rù（错），必须显式指定。
# 这张表是我对着《现代汉语词典》的读音逐条核的，只收「pypinyin 会读错」的。
# ---------------------------------------------------------------------------
IDIOM_FIX = {
    "长驱直入": [["cháng"], ["qū"], ["zhí"], ["rù"]],
    "山高水长": [["shān"], ["gāo"], ["shuǐ"], ["cháng"]],
    "来日方长": [["lái"], ["rì"], ["fāng"], ["cháng"]],
    "情长纸短": [["qíng"], ["cháng"], ["zhǐ"], ["duǎn"]],
    "华而不实": [["huá"], ["ér"], ["bù"], ["shí"]],
    "人参": [["rén"], ["shēn"]],          # 反例：不注音会读 rén cān
    "行行出状元": [["háng"], ["háng"], ["chū"], ["zhuàng"], ["yuán"]],
    # ↓ 这条是「pypinyin 也会错」的证据：「风筝」的「筝」读轻声 zheng，
    #    pypinyin 默认给 zhēng。所以这张表是双向的——既能纠正它，也能被它纠正。
    "线断风筝": [["xiàn"], ["duàn"], ["fēng"], ["zheng"]],
}


def init_fixes():
    """把校正表注册进 pypinyin 的短语词典（这是它官方支持的扩展点）。"""
    load_phrases_dict(IDIOM_FIX)


def py_of(idiom):
    """改造点 ①：单个成语 → 带声调、空格分隔的拼音串。

    pypinyin 原始返回是嵌套列表 [['yú'], ['gōng']]，这里拍平成 'yú gōng'，
    因为游戏里要直接拼进 HTML，扁平字符串最好用。
    """
    parts = pinyin(idiom, style=Style.TONE, heteronym=False,
                   errors=lambda x: [""] * len(x))
    return " ".join(p[0] for p in parts)


def parse_lib(html):
    """从游戏 HTML 里抽出词库（LIB 数组里的每条 {w, py, m, t, c}）。"""
    m = re.search(r"const LIB = \[(.*?)\n\];", html, re.S)
    if not m:
        raise SystemExit("在 subject_game.html 里找不到 LIB 数组")
    body = m.group(1)
    items = []
    for line in body.splitlines():
        w = re.search(r'w:"([^"]+)"', line)
        py = re.search(r'py:"([^"]+)"', line)
        if w:
            items.append({"w": w.group(1), "py": py.group(1) if py else ""})
    return items


def main():
    args = sys.argv[1:]
    init_fixes()

    with open(GAME, encoding="utf-8") as f:
        html = f.read()
    items = parse_lib(html)
    print("词库条目：%d 条" % len(items))

    rows = []
    diff = []
    for it in items:
        generated = py_of(it["w"])
        rows.append({"w": it["w"], "hand": it["py"], "auto": generated})
        if it["py"] and it["py"].strip() != generated.strip():
            diff.append((it["w"], it["py"], generated))

    print("与手写拼音不一致：%d 条" % len(diff))
    for w, hand, auto in diff:
        print("  %-8s 手写=%-28s pypinyin=%s" % (w, hand, auto))

    if "--json" in args:
        out = os.path.join(HERE, "idiom_pinyin.json")
        with open(out, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
        print("已写出", out)

    if "--emit" in args:
        out = os.path.join(HERE, "idiom_pinyin.tsv")
        with open(out, "w", encoding="utf-8") as f:
            f.write("成语\t手写拼音\tpypinyin\n")
            for r in rows:
                f.write("%s\t%s\t%s\n" % (r["w"], r["hand"], r["auto"]))
        print("已写出", out)

    return 0


if __name__ == "__main__":
    sys.exit(main())
