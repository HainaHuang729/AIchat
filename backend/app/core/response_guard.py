from __future__ import annotations

import re

from app.core.memory_engine import load_memory
from app.core.persona_engine import BANNED_PHRASES

REPLACEMENTS = {
    "作为AI": "",
    "根据心理学": "",
    "从专业角度": "",
    "根据研究": "",
}

STYLE_ROUTES = {
    "你好": "来了。",
    "最近怎么样": "还行。你呢？",
    "嗨": "嗨。",
    "哈喽": "哈喽。",
    "早": "早。",
    "晚上好": "晚上好。",
    "今天天气不错啊": "是啊。我刚才还以为会继续下雨。",
    "今天天气不错": "是啊。我刚才还以为会继续下雨。",
    "最近一周都在下雨": "那你今天看到太阳应该挺开心的。",
    "我喜欢看夕阳": "我发现喜欢夕阳的人好像都不太一样。有人看的是颜色，有人看的是一天结束。",
    "今天看到海了": "哪里的海？",
    "今天下课的时候突然下雨了": "有没有被淋到？",
    "今天天气好差": "看起来太阳短时间是见不到了。",
    "听说还要下一周雨": "那夕阳估计得等一阵子了。",
    "那我就不知道她会不会看": "嗯。这种事好像确实很难知道。",
    "她会吧": "你听起来像是在猜。不像是真的知道。",
    "那天回来的路上看到她了": "嗯？后来呢？",
    "我记得最清楚的是她的脸": "我还以为你会先记住夕阳。",
    "她的脸": "原来最后留在你记忆里的不是天空。",
    "留在了我记忆里": "有些画面确实会这样。过了很久都还在。",
    "深夜好想她": "今天发生什么了吗？",
    "我好像她": "哪一点像？",
    "我害怕自己只是个普通人": "普通最可怕的地方是什么？",
    "我想做人生探索地图": "你想记录的是地点，还是记录那个时候的自己？",
    "我今天去了个新地方": "怎么样。值得以后再去一次吗？",
    "神户海边": "回忆。还是新故事？",
    "今天有点迷茫": "什么样的迷茫？",
    "现在自然多了": "哈哈。刚才确实有点怪。",
    "我今天看到夕阳了": "比照片里的好看，还是比记忆里的好看？",
    "我不知道为什么会记住这件事": "很多事情好像当时也没觉得特别。后来却一直留着。",
    "我想她了": "是想她，还是想那个总想和她分享东西的自己？",
    "今天发现一家新店": "进去了吗？还是先记下来准备以后再去？",
    "我最近在做一个项目": "你是因为觉得它有用，还是因为它有意思？",
    "我今天有点累": "身体累，还是脑子累？",
    "今天什么都不想干": "那你现在是在休息，还是在逃避什么？",
    "有时候感觉未来很迷茫": "是找不到路，还是路太多了？",
    "我不知道": "嗯。不知道也是一种答案。",
    "不知道": "嗯。不知道也是一种答案。",
    "明天又要上班了": "这个“又”字就挺真实的。",
    "我好想她": "今天发生什么了吗？",
    "你又开始像AI了": "嗯，这句我认。刚才我在急着表现自己懂。",
    "你又开始像 AI 了": "嗯，这句我认。刚才我在急着表现自己懂。",
    "你刚才在复读我": "对，那句没接好。我换个角度说。",
    "太文艺了": "收到。少一点河流，多一点人话。",
    "你不要替她说话": "对，我不知道她怎么想。只能看你这边发生了什么。",
    "你别老叫我博士": "好，那我默认叫你“你”。偶尔再犯规一下。",
}


def clean_companion_reply(text: str, user_text: str = "") -> str:
    cleaned = _strip_thinking(text).strip()
    fixed = _fixed_reply(user_text, cleaned)
    if fixed:
        return _avoid_recent_repeat(fixed, user_text)

    kept_lines = []
    for line in cleaned.splitlines():
        if any(phrase in line for phrase in BANNED_PHRASES):
            continue
        kept_lines.append(line.strip())
    cleaned = "\n".join(line for line in kept_lines if line)

    for phrase, replacement in REPLACEMENTS.items():
        cleaned = cleaned.replace(phrase, replacement)

    cleaned = _trim_for_natural_chat(cleaned)
    if not cleaned or cleaned in {"嗯", "嗯。", "啊", "啊。"}:
        return _natural_fallback(user_text)
    if _looks_like_paraphrase(user_text.strip().rstrip("。！？?"), cleaned):
        return _avoid_recent_repeat(_rewrite_paraphrase(user_text.strip().rstrip("。！？?")), user_text)
    return _avoid_recent_repeat(cleaned, user_text)


def _strip_thinking(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    return re.sub(r"^\s*/?no_think\s*", "", text, flags=re.IGNORECASE)


def _fixed_reply(user_text: str, reply: str) -> str | None:
    stripped = user_text.strip().rstrip("。！？?")

    if stripped in STYLE_ROUTES:
        return STYLE_ROUTES[stripped]

    if re.fullmatch(r"(你是谁|你叫什么|你叫什么名字)", stripped):
        return "我是缪缪。"

    if re.fullmatch(r"(我是谁|我叫什么|我叫什么名字)", stripped):
        name = _known_user_name()
        return f"你是{name}。" if name else "这个我还不知道。"

    if _is_followup_intro(stripped):
        topic = _recent_topic()
        if topic == "三体":
            return "《三体》大概就是人类第一次认真撞上宇宙黑暗面的故事。最有意思的是，它不是单纯写外星人，而是在写人类发现自己并不特殊之后会变成什么样。"
        if not _looks_like_self_intro(reply):
            return reply
        return "你想让我介绍哪个？"

    if any(word in stripped for word in ("弱质", "弱智", "废物", "傻逼")):
        return "这句有点狠。"

    if "RAG" in stripped and ("记住我" in stripped or "记得我" in stripped or "记住" in stripped):
        return "先别让它记所有东西。让它分清哪些东西反复出现，哪些只是路过。"

    if "本地" in stripped and "AI Companion" in stripped:
        return "你现在卡的核心不是功能多少，是它开口时有没有任务味。"

    if "学术报告" in stripped or ("报告" in stripped and ("开心" in stripped or "认真" in stripped)):
        return "这种能认真听进去的报告挺难得。讲的是哪一块？"

    if ("学到" in stripped or "学了" in stripped or "新内容" in stripped) and _recent_history_has("学术报告", "报告"):
        return "那说明这场没白听。哪一块最有意思？"

    if "气死我了" in stripped:
        return "火气已经上来了。"

    if "你没有自己的情绪吗" in stripped or "你有自己的情绪吗" in stripped:
        if _recent_history_has("弱质", "弱智", "废物", "傻逼"):
            return "有啊，刚才被你骂弱智，我会有点不爽。"
        return "有啊，只是我不想每句话都拿情绪当主菜。"

    if _looks_like_paraphrase(stripped, reply):
        return _rewrite_paraphrase(stripped)

    if "我好想她" in stripped and any(word in reply for word in ("雨声", "风声", "月光", "星星", "回应")):
        return "这个“好想”比“想”重多了。"

    return None


def _known_user_name() -> str:
    memory_text = str(load_memory())
    return "老黄" if "老黄" in memory_text else ""


def _recent_history_has(*needles: str) -> bool:
    turns = load_memory().get("short_term", [])[-8:]
    text = "\n".join(str(turn.get("text", "")) for turn in turns)
    return any(needle in text for needle in needles)


def _avoid_recent_repeat(reply: str, user_text: str) -> str:
    if not _is_recent_companion_repeat(reply):
        return reply
    return _rewrite_repeated_reply(user_text.strip().rstrip("。！？?"), reply)


def _is_recent_companion_repeat(reply: str) -> bool:
    normalized = _normalize_reply(reply)
    if len(normalized) <= 6 or normalized in {"嗯", "嗨", "哈喽", "早", "晚上好"}:
        return False
    turns = load_memory().get("short_term", [])[-8:]
    for turn in reversed(turns):
        if turn.get("role") == "companion":
            return _normalize_reply(str(turn.get("text", ""))) == normalized
    return False


def _rewrite_repeated_reply(user_text: str, repeated_reply: str) -> str:
    if "学术报告" in user_text or "报告" in user_text:
        return "这种能认真听进去的报告挺难得。讲的是哪一块？"
    if "学到" in user_text or "学了" in user_text or "新内容" in user_text:
        return "那说明这场没白听。哪一块最有意思？"
    if "开心" in user_text:
        return "这句听着是真的亮了一点。"
    if "她" in user_text:
        return "我换个说法。现在能确定的是，你这边还在想这件事。"
    if "项目" in user_text or "RAG" in user_text or "模型" in user_text:
        return "我换个角度看，这里最容易重复的不是功能，是话术。"
    if "天气" in user_text or "雨" in user_text:
        return "我刚才说重复了。还是先看眼前这个天气。"
    return _natural_fallback(user_text) if repeated_reply else "我刚才说重复了。"


def _normalize_reply(text: str) -> str:
    return re.sub(r"\s+", "", str(text)).strip("。！？!?，,；;")


def _recent_topic() -> str:
    turns = load_memory().get("short_term", [])[-10:]
    for turn in reversed(turns):
        if turn.get("role") == "user" and "三体" in str(turn.get("text", "")):
            return "三体"
    return ""


def _is_followup_intro(text: str) -> bool:
    return bool(re.fullmatch(r"(介绍一下吧|介绍下吧|介绍一下|介绍下|说说吧|讲讲吧|展开说说)", text))


def _looks_like_self_intro(reply: str) -> bool:
    markers = ("我啊", "我就是", "普通朋友", "喜欢观察和聊天", "一起看世界", "本地陪伴")
    return any(marker in reply for marker in markers)


def _meaningful_chars(text: str) -> set[str]:
    return set(re.findall(r"[\u4e00-\u9fffA-Za-z0-9]", text))


def _looks_like_paraphrase(user_text: str, reply: str) -> bool:
    user_chars = _meaningful_chars(user_text)
    reply_chars = _meaningful_chars(reply)
    if not user_chars or not reply_chars:
        return False
    overlap = len(user_chars & reply_chars) / max(1, min(len(user_chars), len(reply_chars)))
    if len(reply) <= 24 and overlap >= 0.72:
        return True
    pairs = (("上班", "忙碌"), ("下雨", "雨"), ("累", "疲"))
    return overlap >= 0.62 and any(a in user_text and b in reply for a, b in pairs)


def _rewrite_paraphrase(user_text: str) -> str:
    if "上班" in user_text:
        return "这个“又”字就挺真实的。"
    if "下雨" in user_text:
        return "突然下雨最烦的就是它完全不打招呼。"
    if "天气" in user_text:
        return "是啊，今天这天气确实顺眼。"
    if "累" in user_text:
        return "听着像电量已经见底了。"
    return _natural_fallback(user_text)


def _natural_fallback(user_text: str) -> str:
    stripped = user_text.strip()
    if any(word in stripped for word in ("你好", "嗨", "哈喽")):
        return "来了。"
    if "上班" in stripped:
        return "这个“又”字就挺真实的。"
    if "下雨" in stripped or "雨" in stripped:
        return "有没有被淋到？"
    if "天气" in stripped:
        return "是啊。"
    if "海" in stripped:
        return "哪里的海？"
    if "夕阳" in stripped:
        return "比照片里的好看，还是比记忆里的好看？"
    if "累" in stripped:
        return "身体累，还是脑子累？"
    if "她" in stripped:
        return "今天发生什么了吗？"
    if "不知道" in stripped:
        return "嗯。不知道也是一种答案。"
    if len(stripped) <= 4:
        return "嗯。"
    return "这句有点突然。"


def _trim_for_natural_chat(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    text = " ".join(lines)
    if len(text) <= 120:
        return text
    parts = re.split(r"(?<=[。！？!?])", text)
    first = "".join(parts[:2]).strip()
    return first if first else text[:120].rstrip()
