import unicodedata
from enum import Enum
from .nodes import descendants


class SearchMode(Enum):
    FILTER = "Filtrar"
    HIGHLIGHT = "Resaltar"
    FILTER_HIGHLIGHT = "Filtrar y resaltar"


def fold(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if not unicodedata.combining(c))


def ranges(text, query):
    """Map normalized matches back to Qt UTF-16 offsets."""
    offsets = []
    offset = 0
    for char in text:
        offsets.extend([offset] * len(fold(char)))
        offset += 2 if ord(char) > 65535 else 1
    offsets.append(offset)
    normalized = fold(text)
    start = normalized.find(query)
    while query and start >= 0:
        yield offsets[start], offsets[start + len(query)] - offsets[start]
        start = normalized.find(query, start + len(query))


class TreeSearch:
    def find(self, model, query):
        matches = [n for root in model.roots for n in descendants(root)
                   if query in fold(n.text) or query in fold(n.id)]
        visible = set(matches)
        for n in model.nodes.values():
            if model.parents[n] in visible:
                visible.add(n)
        for n in reversed(list(model.nodes.values())):
            if n in visible:
                visible.add(model.parents[n])
        return matches, visible
