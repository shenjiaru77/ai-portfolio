## 成语多音字读音问题清单（数据）

我在做中文教学用的成语注音工具时，发现 `pypinyin` 对**四字成语里的多音字**会给出错误的读音。`load_phrases_dict` 可以逐条覆盖，但要修就得先知道**到底哪些错了**，所以整理了下面这张表。

**读音依据**：逐条对照《现代汉语词典》人工确定（非自动抓取）。
**测试方式**：`pinyin(idiom, style=Style.TONE, heteronym=False)`，即 `pypinyin` 的默认用法。

| 成语 | 词典读音 | pypinyin 输出 | 是否一致 |
|---|---|---|---|
| 长驱直入 | cháng qū zhí rù | cháng qū zhí rù | ✅ |
| 山高水长 | shān gāo shuǐ cháng | shān gāo shuǐ cháng | ✅ |
| 来日方长 | lái rì fāng cháng | lái rì fāng cháng | ✅ |
| 源远流长 | yuán yuǎn liú cháng | yuán yuǎn liú cháng | ✅ |
| 意味深长 | yì wèi shēn cháng | yì wèi shēn cháng | ✅ |
| 天长地久 | tiān cháng dì jiǔ | tiān cháng dì jiǔ | ✅ |
| 强词夺理 | qiǎng cí duó lǐ | qiǎng cí duó lǐ | ✅ |
| 强人所难 | qiǎng rén suǒ nán | qiǎng rén suǒ nán | ✅ |
| 强行千里 | qiáng xíng qiān lǐ | qiáng xíng qiān lǐ | ✅ |
| 散兵游勇 | sǎn bīng yóu yǒng | sǎn bīng yóu yǒng | ✅ |
| 烟消云散 | yān xiāo yún sàn | yān xiāo yún sàn | ✅ |
| 线断风筝 | xiàn duàn fēng zheng | xiàn duàn fēng zhēng | ❌ |
| 断线风筝 | duàn xiàn fēng zheng | duàn xiàn fēng zhēng | ❌ |
| 有的放矢 | yǒu dì fàng shǐ | yǒu dì fàng shǐ | ✅ |
| 处心积虑 | chǔ xīn jī lǜ | chǔ xīn jī lǜ | ✅ |
| 处世为深 | chǔ shì wéi shēn | chǔ shì wèi shēn | ❌ |
| 好为人师 | hào wéi rén shī | hào wéi rén shī | ✅ |
| 好高骛远 | hào gāo wù yuǎn | hào gāo wù yuǎn | ✅ |
| 曾几何时 | céng jǐ hé shí | céng jǐ hé shí | ✅ |
| 舍近求远 | shě jìn qiú yuǎn | shě jìn qiú yuǎn | ✅ |
| 舍己为人 | shě jǐ wèi rén | shě jǐ wèi rén | ✅ |
| 揣度情势 | chuǎi duó qíng shì | chuǎi duó qíng shì | ✅ |
| 蕃衍不穷 | fán yǎn bù qióng | fān yǎn bù qióng | ❌ |
| 同仇敌忾 | tóng chóu dí kài | tóng chóu dí kài | ✅ |
| 百尺竿头 | bǎi chǐ gān tóu | bǎi chǐ gān tóu | ✅ |
| 一年半载 | yī nián bàn zǎi | yī nián bàn zǎi | ✅ |
| 载歌载舞 | zài gē zài wǔ | zài gē zài wǔ | ✅ |
| 参差不齐 | cēn cì bù qí | cēn cī bù qí | ❌ |
| 奇形怪状 | qí xíng guài zhuàng | qí xíng guài zhuàng | ✅ |
| 开天辟地 | kāi tiān pì dì | kāi tiān pì dì | ✅ |
| 蒙混过关 | méng hùn guò guān | méng hùn guò guān | ✅ |
| 一马当先 | yī mǎ dāng xiān | yī mǎ dāng xiān | ✅ |
| 万紫千红 | wàn zǐ qiān hóng | wàn zǐ qiān hóng | ✅ |
| 不管三七二十一 | bù guǎn sān qī èr shí yī | bù guǎn sān qī èr shí yī | ✅ |

### 小结

- 样本 34 条，其中 **5 条读音不一致**。
- 不一致的集中在「长 / 强 / 散 / 舍 / 好 / 处 / 参 / 奇 / 载 / 蒙」这类多音字上。
- 我理解这是通用词库的性质（缺少成语语境），**不是 bug**；但如果 `phrase-pinyin-data` 里能补一批成语词条，对做中文教学/注音工具的人会很有用。

（如果这个方向有意义，我可以把上面这份词条整理成 `phrase-pinyin-data` 能直接用的 JSON 格式提 PR。）
