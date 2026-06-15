# Local AI Companion Dataset

这套数据用于本地 AI Companion 的 RAG、few-shot 和微调实验。语料基于 `source/muelsyse_ai_pack_v1/` 中的原创角色包重新生成，并融合用户之前明确要求的“观察优先、自然克制、不复读、不替第三方发言”。所有训练对话都是原创表达，不复制原作剧情或原作台词。

## 来源

- muelsyse_character_card_v1.md
- muelsyse_lite_character_card.json
- muelsyse_rag_memory_template.json
- muelsyse_system_prompt.txt
- README.md

## 文件用途

- `character_profile.md`：角色画像与对话边界，适合放进系统 prompt 或作为 RAG 的最高优先级风格文档。
- `world_memory.md`：世界观、用户记忆和主题记忆，适合切片后进入 RAG。
- `dialogues.jsonl`：原创多类别对话语料，适合 few-shot、SFT 或回归测试。
- `preference_pairs.jsonl`：偏好对比数据，用来训练/筛选“自然回复优于 AI 陪伴模板”的判断。

## 如何用于 RAG

建议把 `character_profile.md` 作为固定系统层，不做普通召回。`world_memory.md` 按二级标题切片，用户提到海、夕阳、项目、想念、普通、未来、语音体验时再召回对应记忆。召回结果最多 2～4 条，避免记忆压过当前聊天。

## 如何用于 few-shot

从 `dialogues.jsonl` 里按当前意图选择 3～8 条示例。普通日常优先选短回复；用户纠正风格时选 `correction_and_feedback`；低信息输入选 `boundary_cases`。few-shot 示例不要太多，否则模型会变得机械。

## 如何用于微调

`dialogues.jsonl` 可转成 chat format 做 SFT。建议先筛掉过长样本和过于相似样本，再混入一部分通用中文闲聊数据，避免模型只会“观察风景”。`preference_pairs.jsonl` 可用于 DPO/偏好排序，也可作为自动评测集。

## 如何筛选高质量样本

优先保留这些样本：

- 回复有具体观察，不复述用户。
- 没有替第三方发言。
- 没有“我理解你”“抱抱你”“加油”等模板。
- 普通事件没有被强行升华。
- 问题少而准，删除问题后更自然的样本应改短。
- 角色有一点自己的判断，但不控制用户。

低质量样本特征：

- 一开口就是情绪分析。
- 每轮都追问。
- 把天气、雨、海自动解释成心事。
- 只把用户的话换一种说法。
- 说得像客服、心理咨询师、情感博主或 AI 陪伴产品。
