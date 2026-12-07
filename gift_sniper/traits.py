"""Определение цвета атрибутов и монохрома."""
import re

FAMILIES = {
    "black": "black onyx noir shadow dark obsidian coal gunmetal ebony graphite raven ink night midnight",
    "white": "white ivory pearl snow platinum silver ice frost milk cream ghost moon",
    "red": "red carmine coral ruby crimson cherry rosewood blood scarlet fire wine burgundy strawberry",
    "blue": "blue cobalt navy azure sapphire sky ocean aqua cyan teal turquoise indigo denim",
    "green": "green emerald jade pine mint lime olive malachite toxic forest moss",
    "gold": "gold golden amber yellow honey lemon banana sun sunny champagne",
    "purple": "purple violet lavender amethyst plum grape orchid lilac",
    "pink": "pink rose fuchsia magenta sakura bubblegum flamingo",
    "orange": "orange tangerine copper bronze peach apricot pumpkin",
    "brown": "brown chocolate coffee caramel wood mocha cocoa",
}
_KW = {w: fam for fam, ws in FAMILIES.items() for w in ws.split()}
NAMES = {"black": "чёрный", "white": "белый", "red": "красный", "blue": "синий", "green": "зелёный",
         "gold": "золотой", "purple": "фиолетовый", "pink": "розовый", "orange": "оранжевый", "brown": "коричневый"}


def color(name: str) -> str | None:
    """Цвет по названию. Последнее слово важнее ('Midnight Blue' -> blue, 'Onyx Black' -> black)."""
    words = re.findall(r"[a-z]+", (name or "").lower())
    for w in reversed(words):
        if w in _KW:
            return _KW[w]
    for w in reversed(words):
        for kw, fam in _KW.items():
            if len(kw) > 3 and kw in w:
                return fam
    return None


def is_black(backdrop: str) -> bool:
    return color(backdrop) == "black"


def monochrome(model: str, backdrop: str, symbol: str) -> tuple[str, bool] | None:
    """(цвет, полный ли) если цвет фона совпадает с моделью (и узором — полный монохром)."""
    b = color(backdrop)
    if not b or color(model) != b:
        return None
    return b, color(symbol) == b


def combo_match(combo: dict, l) -> bool:
    for field in ("collection", "model", "backdrop", "symbol"):
        want = (combo.get(field) or "*").strip().lower()
        if want not in ("", "*") and want not in getattr(l, field, "").lower():
            return False
    return True
