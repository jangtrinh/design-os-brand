"""Named blanks: a word in square brackets that holds the place of a fact nobody has given yet, such as [SỐ CÔNG BỐ]."""
import re

BLANK = re.compile(r"\[[^\[\]]*\]")


def in_record(value):
    """The named blanks written into any text of the record, or of one part of it."""
    if isinstance(value, str):
        return BLANK.findall(value)
    inside = value.values() if isinstance(value, dict) else value if isinstance(value, (list, tuple)) else ()
    return list(dict.fromkeys(blank for one in inside for blank in in_record(one)))


def of(art):
    """The named blanks on one surface, each once, in the order they are drawn."""
    words = (shape.data["text"] for shapes in art.content.values() for shape in shapes if "text" in shape.data)
    return list(dict.fromkeys(blank for text in words for blank in BLANK.findall(text)))
