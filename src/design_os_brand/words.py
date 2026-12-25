"""Words as people read them: folded so that two ways of writing one word compare as one, and numbers with what they count."""
import re
import unicodedata

NUMBER = re.compile(r"(?:(us\$|(?<!\w)(?:usd|eur|gbp|jpy|vnd)(?=[\s\d])|[$€£¥₫])\s?)?(\d+(?:[.,:/]\d+)*)\s*(%|‰|°\s*[a-z]|[$€£¥₫]|per\s?cent(?!\w)|phần\s+trăm(?!\w)|[^\W\d_]+)?")
SAME = {"percent": "%", "phầntrăm": "%", "us$": "$", "usd": "$", "eur": "€", "gbp": "£", "jpy": "¥", "đ": "₫", "đồng": "₫", "vnd": "₫"}    # one sign, written several ways
MEASURES = {"%", "‰", "$", "€", "£", "¥", "₫", "°c", "°f", "g", "gram", "kg", "mg", "oz", "lb", "ml", "cl", "l", "lít", "mm", "cm", "m", "km", "inch", "h", "px"}
COUNTED = re.compile(r"(?<!\w)("
                     r"(?:two|three|four|five|six|seven|eight|nine|ten|twenty|fifty|hundred|thousand)\s+times|(?:one|two|three|four|five|six|seven|eight|nine)\s+(?:out\s+of|in)\s+(?:two|three|four|five|six|seven|eight|nine|ten|twenty)"
                     r"|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-\w+)?|(?:hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+sao|hundreds?|thousands?|millions?|billions?|dozens?|half|twice|thrice|doubled?|tripled?"
                     r"|(?:hàng|vài|mấy|cả|gần|hơn|một|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+(?:chục|trăm)|gấp\s+(?:đôi|ba|bốn|năm|sáu|mười|rưỡi|nhiều\s+lần)|(?:hai|ba|bốn|năm|sáu|bảy|tám|chín|mười)\s+lần|nghìn|ngàn|triệu|tỷ|tỉ|nửa"
                     r")(?!\w)")
TONES = "\u0300\u0301\u0303\u0309\u0323"
SYLLABLE = re.compile(r"[^\W\d_][^\W\d_\u0300-\u036f]*(?:[\u0300-\u036f]+[^\W\d_]*)*")
JOINED = r"[\w\u0300-\u036f]"


def plain(text):
    """Small letters, one space, a space for each hyphen, nothing invisible, and the tone at the end of its syllable: `khoẻ` and `khỏe` are one word."""
    seen = (one for one in unicodedata.normalize("NFD", text.casefold()) if unicodedata.category(one) != "Cf")
    text = " ".join("".join(" " if unicodedata.category(one) == "Pd" else one for one in seen).split())
    return SYLLABLE.sub(lambda found: "".join(sorted(found[0], key=lambda one: one in TONES)), text)


def holds(text, phrase):
    """Whether a phrase stands in a text as whole words."""
    return bool(re.search(rf"(?<!{JOINED}){re.escape(plain(phrase))}(?!{JOINED})", plain(text)))


def refused(voice, text):
    """The phrases the brand never writes that stand in this text."""
    return [phrase for phrase in [*voice["never"], *(pair["instead_of"] for pair in voice["pairs"])] if holds(text, phrase)]


def numbers(text):
    """Each number with its sign or the word right after it: 50 g, $50, 80 °C, 3 people. A date or a time stands alone."""
    found = []
    for before, number, after in NUMBER.findall(unicodedata.normalize("NFC", text).casefold()):
        unit = "" if "/" in number or ":" in number else "".join((before or after).split())
        found.append((number, SAME.get(unit, unit)))
    return list(dict.fromkeys(found))


def number_words(text):
    """The common ways to write a number as words, not every one: `năm` is five and also a year. No check can match them with a fact."""
    return list(dict.fromkeys(" ".join(found.split()) for found in COUNTED.findall(unicodedata.normalize("NFC", text).casefold())))
