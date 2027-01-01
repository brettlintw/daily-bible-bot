import re
from datetime import datetime

import bible_core

LAYOUT_ORDER = ["A", "B", "C", "D", "E"]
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
    override = (override or "").strip().upper()
    if override in LAYOUT_ORDER:
        return override
    today = today or datetime.now(bible_core.TZ_TW)
    return LAYOUT_ORDER[today.date().toordinal() % len(LAYOUT_ORDER)]


def _text(text, **kw):
    return {"type": "text", "text": text, "wrap": True, **kw}


def _chip(label, bg, fg):
    return {
        "type": "box", "layout": "horizontal",
        "contents": [{
            "type": "box", "layout": "vertical", "flex": 0, "backgroundColor": bg,
            "cornerRadius": "20px", "paddingTop": "2px", "paddingBottom": "2px",
            "paddingStart": "10px", "paddingEnd": "10px",
            "contents": [{"type": "text", "text": label, "size": "xs", "weight": "bold", "color": fg}],
        }],
    }


def _bubble(contents, bg, header=None, padding="18px"):
    bubble = {
        "type": "bubble", "size": "mega",
        "body": {"type": "box", "layout": "vertical", "paddingAll": padding, "spacing": "md", "contents": contents},
        "styles": {"body": {"backgroundColor": bg}},
    }
    if header:
        bubble["header"] = header
        bubble["styles"]["header"] = {"backgroundColor": header["backgroundColor"]}
    return bubble


def layout_b(data, theme, date_str):
    bar = {"type": "box", "layout": "vertical", "height": "6px", "backgroundColor": "#3B82C4",
           "paddingAll": "0px", "contents": [{"type": "filler"}]}
    return _bubble([
        _chip(theme, "#E4F1FB", "#1F6AA8"),
        _text(f"「{data['verse']}」", size="lg", weight="bold", color="#222222", margin="md"),
        _text(data["ref"], size="sm", align="end", color="#1F6AA8"),
        {"type": "separator", "color": "#E6E8EB"},
        _text("今日領受", size="xs", weight="bold", color="#1F6AA8"),
        _text(data["reflection"], size="sm", color="#444444"),
    ], "#FFFFFF", header=bar)


def layout_c(data, theme, date_str):
    return _bubble([
        _text(f"每日靈修・{date_str}", size="xs", align="center", color="#8A6A35"),
        _text(data["verse"], size="lg", weight="bold", align="center", color="#3D2E17", margin="md"),
        _text(f"— {data['ref']} —", size="sm", align="center", color="#8A6A35"),
        {"type": "separator", "color": "#DCC9A0"},
        _text("領受", size="xs", weight="bold", color="#8A6A35"),
        _text(data["reflection"], size="sm", color="#5A4627"),
    ], "#F7EFDC")


def layout_d(data, theme, date_str):
    return _bubble([
        _text(f"{theme} ・ {date_str}", size="xs", color="#E3B865"),
        _text(f"「{data['verse']}」", size="lg", weight="bold", color="#FFFFFF", margin="md"),
        _text(data["ref"], size="sm", align="end", color="#E3B865"),
        {"type": "separator", "color": "#2F3F6B"},
        _text("領受", size="xs", weight="bold", color="#E3B865"),
        _text(data["reflection"], size="sm", color="#C7CFE4"),
    ], "#14204A")


def layout_e(data, theme, date_str):
    verse_card = _bubble([
        _chip(theme, "#E9F6EE", "#1F7A45"),
        _text(f"「{data['verse']}」", size="lg", weight="bold", color="#222222", margin="md"),
        _text(data["ref"], size="sm", align="end", color="#1F7A45"),
        _text("向左滑看領受 →", size="xs", align="end", color="#8A9099", margin="lg"),
    ], "#FFFFFF")
    reflection_card = _bubble([
        _text("今日領受", size="sm", weight="bold", color="#BFE8CF"),
        _text(data["reflection"], size="sm", color="#F1FBF5"),
    ], "#1F7A45")
    return {"type": "carousel", "contents": [verse_card, reflection_card]}


def layout_a_text(data, theme, date_str):
    return (f"📖 每日靈修・{theme}\n\n「{data['verse']}」\n— {data['ref']}\n\n"
            f"💡 領受\n{data['reflection']}")


FLEX_BUILDERS = {"B": layout_b, "C": layout_c, "D": layout_d, "E": layout_e}


def send_daily(line_token, target_id, payload, theme, layout=""):
    """依日期輪流選版面推播；拆不出欄位或卡片送失敗時，退回原本的純文字格式。"""
    fallback_text = f"【每日靈修】\n\n{payload}"
    data = parse_payload(payload)
    if not data:
        bible_core.send_line_message(line_token, target_id, fallback_text)
        return "fallback-unparsed"

    chosen = pick_layout(override=layout)
    date_str = datetime.now(bible_core.TZ_TW).strftime("%Y.%m.%d")

    if chosen == "A":
        bible_core.send_line_message(line_token, target_id, layout_a_text(data, theme, date_str))
        return "A"

    try:
        alt_text = f"📖 {theme}｜{data['verse']} {data['ref']}"[:390]
        bible_core.send_line_flex(line_token, target_id, alt_text, FLEX_BUILDERS[chosen](data, theme, date_str))
        return chosen
    except Exception as e:
        bible_core.logger.error(f"版面 {chosen} 送出失敗，改送純文字: {e}")
        bible_core.send_line_message(line_token, target_id, layout_a_text(data, theme, date_str))
        return "A(fallback)"
