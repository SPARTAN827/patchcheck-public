"""Frozen text normalizer and provisional fix extraction, trimmed to the S1 fields."""
import hashlib
import html
import json
import re

def plain_text(value):
    """Preserve paragraph/list boundaries; original source is never rewritten."""
    html_blocks = r'p|div|li|h[1-6]|ul|ol|table|tr|blockquote|pre'
    value = re.sub(r'(?i)<\s*(?:br|hr)\b[^>]*>|<\s*/?\s*(?:' + html_blocks + r')\b[^>]*>', '\n', value)
    value = re.sub(r'(?i)<\s*/?\s*(?:td|th)\b[^>]*>', '\t', value)
    value = re.sub(r'<[^>]*>', '', value)
    blocks = r'p|div|li|h[1-6]|list|olist|ul|ol|table|tr|quote|code|hr'
    value = re.sub(r'(?i)\[/?(?:' + blocks + r')(?:[ =][^\]]*)?\]|\[\*\]', '\n', value)
    value = re.sub(r'(?i)\[/?(?:td|th)(?:[ =][^\]]*)?\]', '\t', value)
    value = re.sub(r'(?i)\[/?(?:b|i|u|s|strike|url|img|previewyoutube)(?:[ =][^\]]*)?\]', '', value)
    return html.unescape(value)


CATEGORIES = [
    ("crash", re.compile(r"\bcrash(?:es|ed|ing)?\b", re.I)),
    ("freeze", re.compile(r"\b(?:freez(?:e|es|ing)|frozen|froze|hang(?:s|ing)?)\b", re.I)),
    ("stutter", re.compile(r"\bstutter(?:s|ed|ing)?\b", re.I)),
    ("performance", re.compile(r"\b(?:performance|FPS|frame\s?rate|frame[- ]time|memory leak)\b", re.I)),
]
FIX_VERB = re.compile(r"\b(?:fix(?:ed|es)?|resolv(?:ed|es)|address(?:ed|es)|prevent(?:ed|s)|improv(?:ed|es|ements?)|optimi[sz](?:ed|es|ations?))\b", re.I)
NEGATED = re.compile(r"\b(?:not (?:yet )?fixed|known issue|will (?:be )?fix|plan(?:ning)? to fix|investigat(?:ing|ion)|work(?:ing)? on (?:a )?fix)\b", re.I)
TRIGGER = re.compile(r"\b(?:when|while|after|before|during|caused by|due to|on (?:start|launch|load|exit)|at (?:start|launch|load)|in (?:the |a )?\w+|with (?:the |a )?\w+|startup|launching|loading|saving|joining|shader|inventory|multiplayer|NVIDIA|AMD|Intel|DirectX|Vulkan|DX1[12])\b", re.I)
def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def quote_candidates(update):
    """Extract exact contiguous sentence/line spans; classifications are provisional."""
    body = update.get("body_plain", "")
    result = []
    for match in re.finditer(r"[^\n.!?]+(?:[.!?](?=\s|$)|(?=\n|$))", body):
        segment = match.group()
        quote = segment.strip()
        if not quote or not FIX_VERB.search(quote):
            continue
        categories = [category for category, pattern in CATEGORIES if pattern.search(quote)]
        if not categories:
            continue
        start = match.start() + len(segment) - len(segment.lstrip())
        end = start + len(quote)
        trigger = TRIGGER.search(quote)
        negative = bool(NEGATED.search(quote))
        specific = bool(trigger) and len(quote.split()) >= 6 and not negative
        fix_id = "fix_" + digest([update["update_snapshot_id"], start, end])[:24]
        result.append({
            "fix_id": fix_id, "update_snapshot_id": update["update_snapshot_id"],
            "claim_quote": quote, "quote_start": start, "quote_end_exclusive": end,
            "claim_specificity": "specific" if specific else "vague",
        })
    return result
