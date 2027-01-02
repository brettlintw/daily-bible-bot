import re
from datetime import date, datetime

import bible_core
import line_cards

LAYOUT_ORDER = [f"{i:02d}" for i in range(1, line_cards.CARD_COUNT + 1)]
ROTATION_START = date(2027, 1, 3)  # 這天推第 01 款，之後每天換下一款
MAX_VERSE_CHARS = 300
MAX_REFLECTION_CHARS = 360


def parse_payload(payload):
    """把 Gemini 的輸出拆成經文 / 出處 / 領受；任何一項拆不出來就回傳 None（呼叫端改送純文字）。"""
    clean = payload.replace("**", "")
    ref = bible_core.extract_reference(clean)
    verse_match = re.search(r'【(?:經文)?內容】\s*(.*?)\s*(?=【|《)', clean, re.S)
    if not (ref and verse_match):
        return None

    reflection_match = re.search(r'【領受[^】]*】[：:]?\s*(.*)', clean, re.S)
    if reflection_match:
        reflection_raw = reflection_match.group(1)
    else:
        # Gemini 有時省略【領受】標籤，直接在出處後面接領受文字
        ref_match = bible_core.REFERENCE_PATTERN.search(clean) or bible_core.BOOK_REFERENCE_PATTERN.search(clean)
        reflection_raw = clean[ref_match.end():].lstrip("；;】 \n") if ref_match else ""

    verse = verse_match.group(1).strip().rstrip("；;").strip()
    reflection = re.sub(r'\s*\n\s*', ' ', reflection_raw).strip()
    if not verse or not reflection or len(verse) > MAX_VERSE_CHARS:
        return None
    if len(reflection) > MAX_REFLECTION_CHARS:
        reflection = reflection[:MAX_REFLECTION_CHARS].rstrip("，、；。 ") + "…"
    return {
        "verse": verse.strip("「」"),
        "ref": bible_core.normalize_reference(ref),
        "reflection": reflection,
    }


def pick_layout(today=None, override=""):
    """回傳 "01"～"20"。override 可填 1～20 指定版面。"""
    override = (override or "").strip().zfill(2)
    if override in LAYOUT_ORDER:
        return override
    today = today or datetime.now(bible_core.TZ_TW)
    return LAYOUT_ORDER[(today.date() - ROTATION_START).days % len(LAYOUT_ORDER)]


def plain_text(data, theme):
    return (f"📖 每日靈修・{theme}\n\n「{data['verse']}」\n— {data['ref']}\n\n"
            f"💡 領受\n{data['reflection']}")


def send_daily(line_token, target_id, payload, theme, layout=""):
    """依日期輪流推 20 款卡片；拆不出欄位或卡片送失敗時，退回純文字，不漏推。"""
    data = parse_payload(payload)
    if not data:
        bible_core.send_line_message(line_token, target_id, f"【每日靈修】\n\n{payload}")
        return "fallback-unparsed"

    now = datetime.now(bible_core.TZ_TW)
    chosen = pick_layout(now, layout)
    try:
        alt_text = f"📖 {theme}｜{data['verse']} {data['ref']}"[:390]
        card = line_cards.build(int(chosen), data, theme, now)
        bible_core.send_line_flex(line_token, target_id, alt_text, card)
        return chosen
    except Exception as e:
        bible_core.logger.error(f"版面 {chosen} 送出失敗，改送純文字: {e}")
        bible_core.send_line_message(line_token, target_id, plain_text(data, theme))
        return f"text(fallback from {chosen})"
