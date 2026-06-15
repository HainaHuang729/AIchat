from __future__ import annotations

import json
import math
import re
from functools import lru_cache
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATASET_DIR = PROJECT_ROOT / "dataset"

CATEGORY_KEYWORDS = {
    "daily_observation": ["天气", "下雨", "雨", "太阳", "风", "路灯", "便利店", "树", "花", "云"],
    "travel_exploration": ["旅行", "海", "海边", "神户", "雪山", "徒步", "远方", "新地方", "路"],
    "longing_and_memory": ["她", "想她", "想念", "照片", "夕阳", "会不会看", "回忆", "脸"],
    "project_ideas": ["项目", "AI", "模型", "语音", "本地", "地图", "系统", "记忆", "记住", "助手", "Companion", "RAG", "旅伴"],
    "identity_and_future": ["普通", "未来", "上班", "人生", "宇宙", "舰长", "故事", "方向", "停住"],
    "casual_short_reply": ["嗯", "还好", "笑死", "随便", "算了", "没啥"],
    "correction_and_feedback": ["不自然", "复读", "AI", "安慰", "文艺", "心理咨询", "替她", "强行"],
    "boundary_cases": ["不知道", "不想说", "别问", "算了", "没事", "还好", "随便"],
}


def retrieve_dataset_context(user_text: str, memory_limit: int = 3, dialogue_limit: int = 3) -> dict:
    if not DATASET_DIR.exists():
        return {"available": False, "world_memories": [], "dialogue_examples": []}

    query_tokens = _tokens(user_text)
    category_hints = _category_hints(user_text)
    memories = _score_world_memories(query_tokens, user_text, memory_limit)
    examples = _score_dialogues(query_tokens, category_hints, dialogue_limit)
    return {
        "available": True,
        "world_memories": memories,
        "dialogue_examples": examples,
    }


def dataset_prompt_block(context: dict) -> str:
    if not context.get("available"):
        return "Dataset retrieval:\n- dataset not found"

    lines = [
        "Dataset retrieval:",
        "- 以下内容只用于风格和记忆参考，不要照抄样例，不要把样例当固定台词。",
    ]

    memories = context.get("world_memories", [])
    if memories:
        lines.append("Relevant world/user memories:")
        for item in memories:
            lines.append(f"- {item['title']}（适用：{item['scene']}）：{item['content']}")

    examples = context.get("dialogue_examples", [])
    if examples:
        lines.append("Relevant style examples:")
        for item in examples:
            lines.append(
                f"- {item['category']}: 用户「{item['user']}」 -> 缪缪「{item['assistant']}」"
            )

    if not memories and not examples:
        lines.append("- none matched; keep the base style rules.")
    return "\n".join(lines)


def _score_world_memories(query_tokens: set[str], user_text: str, limit: int) -> list[dict]:
    scored = []
    for item in _world_memories():
        haystack = f"{item['title']} {item['scene']} {item['content']}"
        score = _score_text(haystack, query_tokens)
        if any(keyword in user_text for keyword in _tokens(item["title"])):
            score += 1.5
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [{**item, "score": round(score, 3)} for score, item in scored[:limit]]


def _score_dialogues(query_tokens: set[str], category_hints: set[str], limit: int) -> list[dict]:
    scored = []
    for item in _dialogue_examples():
        text = f"{item['user']} {item['assistant']}"
        score = _score_text(text, query_tokens)
        if item["category"] in category_hints:
            score += 2.0
        if score > 0:
            scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [{**item, "score": round(score, 3)} for score, item in scored[:limit]]


@lru_cache(maxsize=1)
def _world_memories() -> tuple[dict, ...]:
    path = DATASET_DIR / "world_memory.md"
    if not path.exists():
        return ()

    text = path.read_text(encoding="utf-8")
    chunks = re.split(r"\n## 记忆：", text)
    memories = []
    for chunk in chunks[1:]:
        title, _, rest = chunk.partition("\n")
        scene = _extract_between(rest, "适用场景：", "\n内容：")
        content = rest.split("\n内容：", 1)[-1].strip()
        if title and content:
            memories.append(
                {
                    "title": title.strip(),
                    "scene": _compact(scene, 80),
                    "content": _compact(content, 220),
                }
            )
    return tuple(memories)


@lru_cache(maxsize=1)
def _dialogue_examples() -> tuple[dict, ...]:
    path = DATASET_DIR / "dialogues.jsonl"
    if not path.exists():
        return ()

    examples = []
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        messages = row.get("messages", [])
        if len(messages) < 2:
            continue
        user = str(messages[0].get("content", ""))
        assistant = str(messages[1].get("content", ""))
        key = (str(row.get("category", "unknown")), user, assistant)
        if user and assistant and key not in seen:
            seen.add(key)
            examples.append(
                {
                    "category": str(row.get("category", "unknown")),
                    "user": _compact(user, 80),
                    "assistant": _compact(assistant, 100),
                }
            )
    return tuple(examples)


def _category_hints(text: str) -> set[str]:
    hints = set()
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword.lower() in text.lower() for keyword in keywords):
            hints.add(category)
    return hints


def _tokens(text: str) -> set[str]:
    lowered = text.lower()
    ascii_tokens = {token for token in re.split(r"\W+", lowered) if len(token) >= 2}
    chinese_chars = re.findall(r"[\u4e00-\u9fff]", text)
    chinese_bigrams = {
        "".join(chinese_chars[i : i + 2])
        for i in range(max(0, len(chinese_chars) - 1))
    }
    important_chars = {char for char in chinese_chars if char in "雨海她夕阳雪山风路店项目普通未来上班语音模型"}
    return ascii_tokens | chinese_bigrams | important_chars


def _score_text(text: str, query_tokens: set[str]) -> float:
    if not query_tokens:
        return 0.0
    hay_tokens = _tokens(text)
    if not hay_tokens:
        return 0.0
    overlap = len(query_tokens & hay_tokens)
    return overlap / math.sqrt(len(hay_tokens))


def _extract_between(text: str, start: str, end: str) -> str:
    if start not in text:
        return ""
    tail = text.split(start, 1)[1]
    if end in tail:
        return tail.split(end, 1)[0].strip()
    return tail.strip()


def _compact(text: str, limit: int) -> str:
    cleaned = " ".join(str(text).split())
    return cleaned if len(cleaned) <= limit else cleaned[:limit].rstrip() + "..."
