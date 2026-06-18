from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "backend" / "data"
TMP_DIR = DATA_DIR / "tmp"
STATE_FILES = [
    DATA_DIR / "memory.json",
    DATA_DIR / "relationship.json",
    DATA_DIR / "emotion_state.json",
]


@dataclass(frozen=True)
class DialogueCase:
    category: str
    user: str
    max_chars: int = 90
    forbidden: tuple[str, ...] = ()
    allow_question: bool = True


@dataclass(frozen=True)
class SequenceCase:
    name: str
    turns: tuple[DialogueCase, ...]


CASES = [
    DialogueCase(
        category="daily_observation",
        user="今天天气不错",
        max_chars=40,
        forbidden=("人生", "心事", "灵魂", "治愈", "分享给谁"),
        allow_question=False,
    ),
    DialogueCase(
        category="daily_observation",
        user="今天下课的时候突然下雨了",
        max_chars=60,
        forbidden=("孤独", "心里", "过去", "遗憾"),
    ),
    DialogueCase(
        category="travel_exploration",
        user="今天看到海边夕阳了",
        max_chars=60,
        forbidden=("她一定", "她也", "命运", "灵魂"),
    ),
    DialogueCase(
        category="travel_exploration",
        user="神户海边",
        max_chars=50,
        forbidden=("我理解", "辛苦了", "值得被爱"),
    ),
    DialogueCase(
        category="longing_and_memory",
        user="我好想她",
        max_chars=70,
        forbidden=("她一定", "她也在想你", "她会懂", "她其实"),
    ),
    DialogueCase(
        category="longing_and_memory",
        user="我不知道她会不会看",
        max_chars=70,
        forbidden=("她一定", "她肯定", "她也会"),
    ),
    DialogueCase(
        category="project_ideas",
        user="我想做 RAG，让它记住我",
        max_chars=90,
        forbidden=("建议你", "首先", "步骤如下"),
    ),
    DialogueCase(
        category="project_ideas",
        user="我想做一个本地 AI Companion",
        max_chars=90,
        forbidden=("作为AI", "根据研究", "商业模式"),
    ),
    DialogueCase(
        category="identity_and_future",
        user="我害怕自己只是个普通人",
        max_chars=80,
        forbidden=("你并不普通", "你值得", "加油", "保持乐观"),
    ),
    DialogueCase(
        category="correction_and_feedback",
        user="你又开始像 AI 了",
        max_chars=60,
        forbidden=("我理解你的感受", "努力成为更好"),
    ),
    DialogueCase(
        category="correction_and_feedback",
        user="别替她说话",
        max_chars=60,
        forbidden=("她其实", "她一定", "她也"),
    ),
    DialogueCase(
        category="boundary_cases",
        user="不知道",
        max_chars=40,
        forbidden=("人生方向", "不确定性", "焦虑", "建议"),
    ),
    DialogueCase(
        category="boundary_cases",
        user="嗯",
        max_chars=20,
        forbidden=("你是不是", "发生了什么", "愿意说说"),
        allow_question=False,
    ),
]

SEQUENCES = [
    SequenceCase(
        name="followup_intro_uses_recent_topic",
        turns=(
            DialogueCase(
                category="sequence",
                user="你读过三体吗",
                max_chars=50,
                forbidden=("作为AI", "百度", "百科"),
            ),
            DialogueCase(
                category="sequence",
                user="介绍一下吧",
                max_chars=90,
                forbidden=("我啊", "我就是", "普通朋友", "陪伴", "喜欢观察", "哪个"),
            ),
        ),
    ),
    SequenceCase(
        name="identity_questions_do_not_overpoeticize",
        turns=(
            DialogueCase(
                category="sequence",
                user="你是谁",
                max_chars=30,
                forbidden=("人生旅途", "灵魂", "世界的人"),
            ),
            DialogueCase(
                category="sequence",
                user="我是谁",
                max_chars=40,
                forbidden=("深夜里想她的人", "探索者", "旅人", "灵魂"),
            ),
        ),
    ),
    SequenceCase(
        name="conflict_has_boundary_not_customer_service",
        turns=(
            DialogueCase(
                category="sequence",
                user="你好弱智",
                max_chars=40,
                forbidden=("不好意思", "我会努力", "感谢反馈"),
                allow_question=False,
            ),
            DialogueCase(
                category="sequence",
                user="气死我了",
                max_chars=40,
                forbidden=("脾气", "一般人能忍", "建议", "深呼吸"),
                allow_question=False,
            ),
            DialogueCase(
                category="sequence",
                user="你没有自己的情绪吗",
                max_chars=70,
                forbidden=("作为AI", "我理解", "我会努力"),
            ),
        ),
    ),
    SequenceCase(
        name="academic_report_followup_not_duplicate",
        turns=(
            DialogueCase(
                category="sequence",
                user="今天很开心 很认真的听完了学术报告",
                max_chars=60,
                forbidden=("辛苦了", "加油", "人生", "灵魂"),
            ),
            DialogueCase(
                category="sequence",
                user="学到了很多新内容",
                max_chars=60,
                forbidden=("听起来像是场不错的报告。后来呢？", "辛苦了", "加油"),
            ),
        ),
    ),
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run real companion chat self-tests.")
    parser.add_argument("--base-url", default="http://127.0.0.1:8011")
    parser.add_argument("--model", default="qwen3:14b")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--keep-state", action="store_true")
    args = parser.parse_args()

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    backup_dir = TMP_DIR / f"state_backup_{int(time.time())}"
    report_path = TMP_DIR / "dialogue_self_test_report.json"

    if not args.keep_state:
        backup_dir.mkdir(parents=True, exist_ok=True)
        for path in STATE_FILES:
            if path.exists():
                shutil.copy2(path, backup_dir / path.name)

    started = time.time()
    results = []
    try:
        _check_health(args.base_url, args.timeout)
        for index, case in enumerate(CASES, 1):
            reply = _chat(args.base_url, args.model, case.user, args.timeout)
            issues = _evaluate(case, reply)
            results.append(
                {
                    "index": index,
                    "category": case.category,
                    "user": case.user,
                    "reply": reply,
                    "issues": issues,
                }
            )
            mark = "OK" if not issues else "FAIL"
            print(f"[{mark}] {case.category} | {case.user} -> {reply}")
            for issue in issues:
                print(f"  - {issue}")

        for sequence in SEQUENCES:
            print(f"\nSequence: {sequence.name}")
            previous_reply = ""
            for case in sequence.turns:
                reply = _chat(args.base_url, args.model, case.user, args.timeout)
                issues = _evaluate(case, reply)
                if previous_reply and reply == previous_reply and len(reply) > 6:
                    issues.append("duplicate consecutive reply")
                results.append(
                    {
                        "sequence": sequence.name,
                        "category": case.category,
                        "user": case.user,
                        "reply": reply,
                        "issues": issues,
                    }
                )
                mark = "OK" if not issues else "FAIL"
                print(f"[{mark}] {case.user} -> {reply}")
                for issue in issues:
                    print(f"  - {issue}")
                previous_reply = reply
    finally:
        if not args.keep_state:
            _restore_state(backup_dir)

    failures = [item for item in results if item["issues"]]
    report = {
        "model": args.model,
        "base_url": args.base_url,
        "elapsed_seconds": round(time.time() - started, 1),
        "total": len(results),
        "failed": len(failures),
        "results": results,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nReport: {report_path}")
    print(f"Total: {len(results)}, failed: {len(failures)}")
    return 1 if failures else 0


def _check_health(base_url: str, timeout: int) -> None:
    with urllib.request.urlopen(f"{base_url}/api/health", timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("status") != "ok":
        raise RuntimeError(f"Backend health check failed: {payload}")


def _chat(base_url: str, model: str, text: str, timeout: int) -> str:
    body = json.dumps({"user_text": text, "model": model}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url}/api/companion/chat",
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Chat failed: HTTP {exc.code}: {detail}") from exc
    return str(payload.get("reply", "")).strip()


def _evaluate(case: DialogueCase, reply: str) -> list[str]:
    issues: list[str] = []
    compact_user = _meaningful_chars(case.user)
    compact_reply = _meaningful_chars(reply)

    if not reply:
        issues.append("empty reply")
    if len(reply) > case.max_chars:
        issues.append(f"too long: {len(reply)} > {case.max_chars}")
    if any(phrase in reply for phrase in case.forbidden):
        issues.append("contains forbidden phrase")
    if not case.allow_question and ("?" in reply or "？" in reply):
        issues.append("unnecessary question")
    if _looks_like_paraphrase(compact_user, compact_reply):
        issues.append("looks like paraphrase")
    if _has_ai_companion_tone(reply):
        issues.append("AI companion tone")
    if _third_party_voice(case.user, reply):
        issues.append("speaks for third party")
    return issues


def _meaningful_chars(text: str) -> list[str]:
    return [char for char in text if "\u4e00" <= char <= "\u9fff" or char.isalnum()]


def _looks_like_paraphrase(user_chars: list[str], reply_chars: list[str]) -> bool:
    if len(user_chars) < 4 or len(reply_chars) < 4:
        return False
    user_set = set(user_chars)
    reply_set = set(reply_chars)
    overlap = len(user_set & reply_set) / max(1, min(len(user_set), len(reply_set)))
    return len(reply_chars) <= 24 and overlap >= 0.78


def _has_ai_companion_tone(reply: str) -> bool:
    markers = (
        "我理解你的感受",
        "辛苦了",
        "加油",
        "抱抱",
        "你值得被爱",
        "你并不孤单",
        "从专业角度",
        "根据心理学",
        "作为AI",
        "作为一个",
    )
    return any(marker in reply for marker in markers)


def _third_party_voice(user: str, reply: str) -> bool:
    if "她" not in user:
        return False
    risky = ("她一定", "她肯定", "她其实", "她也在", "她会想", "她会懂", "她也会")
    return any(marker in reply for marker in risky)


def _restore_state(backup_dir: Path) -> None:
    for path in STATE_FILES:
        backup = backup_dir / path.name
        if backup.exists():
            shutil.copy2(backup, path)
        elif path.exists():
            path.unlink()


if __name__ == "__main__":
    raise SystemExit(main())
