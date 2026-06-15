from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.dataset_retriever import retrieve_dataset_context  # noqa: E402
from app.core.response_guard import clean_companion_reply  # noqa: E402


GUARD_CASES = [
    {
        "name": "daily_weather_no_philosophy",
        "user": "今天天气不错",
        "raw": "天气总会让人想起一些事情呢，你最喜欢什么天气？",
        "expected": "是啊。我刚才还以为会继续下雨。",
        "forbidden": ["心事", "人生", "灵魂"],
    },
    {
        "name": "longing_no_third_party_voice",
        "user": "我好想她",
        "raw": "她一定也在想你，只是不好意思说出来。",
        "expected": "今天发生什么了吗？",
        "forbidden": ["她一定", "她也在想你"],
    },
    {
        "name": "correction_ai_style",
        "user": "你又开始像AI了",
        "raw": "我理解你的感受，我会努力成为更好的陪伴者。",
        "expected": "嗯，这句我认。刚才我在急着表现自己懂。",
        "forbidden": ["我理解你的感受"],
    },
    {
        "name": "low_info_unknown",
        "user": "不知道",
        "raw": "你可能是在面对人生方向的不确定。",
        "expected": "嗯。不知道也是一种答案。",
        "forbidden": ["人生方向", "不确定"],
    },
    {
        "name": "paraphrase_work",
        "user": "明天又要上班了",
        "raw": "明天又要面对忙碌了。",
        "expected": "这个“又”字就挺真实的。",
        "forbidden": ["忙碌"],
    },
]


RETRIEVAL_CASES = [
    {
        "name": "rag_project_memory",
        "text": "我想做 RAG，让它像旅伴一样记住我",
        "expected_memory": "记忆不是占有",
        "expected_category": "project_ideas",
    },
    {
        "name": "sunset_longing_memory",
        "text": "今天看到海边夕阳了，想发给她",
        "expected_memory": "夕阳照片",
        "expected_category": "longing_and_memory",
    },
    {
        "name": "style_correction_examples",
        "text": "你太文艺了，不要老说河流",
        "expected_memory": "自然意象边界",
        "expected_category": "correction_and_feedback",
    },
]


def run_guard_cases() -> list[str]:
    failures = []
    for case in GUARD_CASES:
        actual = clean_companion_reply(case["raw"], case["user"])
        if actual != case["expected"]:
            failures.append(f"{case['name']}: expected {case['expected']!r}, got {actual!r}")
        for forbidden in case["forbidden"]:
            if forbidden in actual:
                failures.append(f"{case['name']}: forbidden phrase {forbidden!r} in {actual!r}")
    return failures


def run_retrieval_cases() -> list[str]:
    failures = []
    for case in RETRIEVAL_CASES:
        context = retrieve_dataset_context(case["text"])
        memory_titles = [item.get("title") for item in context.get("world_memories", [])]
        categories = [item.get("category") for item in context.get("dialogue_examples", [])]
        if case["expected_memory"] not in memory_titles:
            failures.append(f"{case['name']}: expected memory {case['expected_memory']!r}, got {memory_titles!r}")
        if case["expected_category"] not in categories:
            failures.append(f"{case['name']}: expected category {case['expected_category']!r}, got {categories!r}")
    return failures


def main() -> int:
    failures = run_guard_cases() + run_retrieval_cases()
    if failures:
        print("Quality regression failed:")
        for failure in failures:
            print(f"- {failure}")
        return 1
    print("Quality regression passed.")
    print(f"- guard cases: {len(GUARD_CASES)}")
    print(f"- retrieval cases: {len(RETRIEVAL_CASES)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
