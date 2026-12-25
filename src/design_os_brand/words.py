"""Words as people read them: folded so that two ways of writing one word compare as one, and numbers with what they count."""
import re
import unicodedata

NUMBER = re.compile(r"(\d+(?:[.,:/]\d+)*)\s*(%|°\s*[a-z]|[^\W\d_]+)?")
COUNTED = re.compile(r"(?<!\w)(nghìn|ngàn|triệu|tỷ|tỉ|nửa|thousand|million|billion|half|dozen|double)(?!\w)")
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
    """Each number with the word right after it: 50 g, 80 °C, 3 people. A date or a time stands alone."""
    found = NUMBER.findall(unicodedata.normalize("NFC", text).casefold())
    return list(dict.fromkeys((number, "" if "/" in number or ":" in number else "".join(unit.split())) for number, unit in found))


def number_words(text):
    """Numbers written as words. No check can match them with a fact."""
    return list(dict.fromkeys(COUNTED.findall(unicodedata.normalize("NFC", text).casefold())))
