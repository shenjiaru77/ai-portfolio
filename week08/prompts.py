# -*- coding: utf-8 -*-
"""
prompts.py —— 第二周积木（提示词库）在本项目里的落地

讲义第三节说：三块积木里，W2 的提示词库负责定「人设」——
SYSTEM_HINT 一句话说明「你是谁、面向谁、要求什么」。

这一版把 W2 模板库里的三件事抽出来复用：
  1. 人设（SYSTEM_HINT）——对应 W2《教案设计模板》的「角色」段；
  2. 出处要求（REQUIRE_CITATION）——对应 W2《生词筛查模板》《作业批改模板》的
     「强制输出板块 + 分点排版」思路；
  3. 场景提示词——对应 W2《文化小短文模板》《句子改写练习模板》的写法，
     让不同类型的问题自动切到不同的说话方式。

原模板在 prompt-library/ 目录下（8 个 .md），改写提示词时以那边的为准，这里只做调用。
"""

# 人设：你是谁 / 面向谁 / 要求什么（讲义第三节的 SYSTEM_HINT）
SYSTEM_HINT = "你是国际中文教学助手，面向 HSK3–4 学习者，回答需给出依据。"

# 出处要求：有资料就标出处，没资料就直说，不许编
REQUIRE_CITATION = (
    "回答要求：\n"
    "1. 引用了资料里的内容，就在对应位置标注【依据N】；\n"
    "2. 资料里没有的内容，如实说「资料中未提及」，不要替模型补一个答案；\n"
    "3. 涉及具体数字时，只写资料里出现过的数字。\n"
)

# 场景提示词：按问题类型切换说话方式（来自 W2 模板库的场景化写法）
SCENE_PROMPTS = {
    "fact": (
        "先给出结论，再列依据。结论一句话，依据分条列出。"
        "语言控制在 HSK 4 以内，专业术语第一次出现时用一句话解释。"
    ),
    "creative": (
        "给出可直接用的方案：先给一个成品示例，再给 2-3 条操作建议。"
        "不需要引用资料的部分不要硬塞出处。"
    ),
    "grammar": (
        "按「结构 → 条件 → 例子 → 学生常见错 → 怎么改」的顺序讲，"
        "每一步都配一个具体例子。"
    ),
}

# 关键词 → 场景（供 assistant_v1.py 判断用）
SCENE_KEYWORDS = {
    "grammar": ["语法", "句型", "把字句", "被字句", "难点", "容易错", "怎么讲"],
    "creative": ["设计", "活动", "教案", "编一个", "写一个", "续写", "方案"],
}


def scene_of(question):
    """按问题里的关键词判断场景，取对应提示词；默认 fact。"""
    q = question or ""
    for scene, words in SCENE_KEYWORDS.items():
        if any(w in q for w in words):
            return scene
    return "fact"


def build_system(question, use_rag=True):
    """拼出「人设 + 场景要求 +（有资料时的）出处要求」。

    这是「粘合层」里唯一属于 W2 的部分：它不生成答案，只规定答案长什么样。
    """
    parts = [SYSTEM_HINT]
    scene = scene_of(question)
    parts.append(SCENE_PROMPTS[scene])
    if use_rag:
        parts.append(REQUIRE_CITATION)
    return "\n".join(parts)
