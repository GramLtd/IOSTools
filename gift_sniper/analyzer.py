"""Поиск выгодных лотов:
- undercut: цена заметно ниже следующего лота той же модели/коллекции;
- редкие атрибуты (чёрный фон, монохром, редкая модель, свои комбо) по цене около флора коллекции.
"""
from collections import defaultdict
from dataclasses import dataclass, field

import config
import traits
from markets import Listing

SELL_FEE = {"portals": config.PORTALS_SELL_FEE, "tonnel": config.TONNEL_SELL_FEE, "mrkt": config.MRKT_SELL_FEE}
MK = {"portals": "Portals", "tonnel": "Tonnel", "mrkt": "MRKT"}


@dataclass
class Deal:
    listing: Listing
    floor: float                       # флор коллекции (оба маркета)
    ref: Listing | None = None         # следующий лот (для undercut)
    level: str = ""
    discount: float = 0.0
    profit: float = 0.0
    black: bool = False
    mono: tuple | None = None          # (цвет, полный)
    rare_model: bool = False

    @property
    def over_floor(self) -> float:     # % выше флора
        return (self.listing.price / self.floor - 1) * 100 if self.floor else 0.0


def _undercut(groups, level, out):
    for items in groups.values():
        if len(items) < 2:
            continue
        items.sort(key=lambda x: x.price)
        c, ref = items[0], items[1]
        if ref.price <= 0:
            continue
        d = out[c.key]
        resale = ref.price * 0.99 * (1 - SELL_FEE.get(ref.market, 0.05))
        d.ref, d.level, d.discount, d.profit = ref, level, 1 - c.price / ref.price, resale - c.price


def find_deals(listings: list[Listing]) -> list[Deal]:
    uniq = {l.key: l for l in listings}.values()
    by_model, by_col = defaultdict(list), defaultdict(list)
    for l in uniq:
        by_col[l.collection].append(l)
        if l.model:
            by_model[(l.collection, l.model)].append(l)
    floors = {c: min(x.price for x in items) for c, items in by_col.items()}
    out = {}
    for l in uniq:
        out[l.key] = Deal(
            listing=l, floor=floors[l.collection],
            black=traits.is_black(l.backdrop),
            mono=traits.monochrome(l.model, l.backdrop, l.symbol),
        )
    _undercut(by_col, "коллекция", out)
    _undercut(by_model, "модель", out)   # модельное сравнение точнее — перекрывает
    return list(out.values())


def reasons(d: Deal, s: dict) -> list[str]:
    """Почему лот интересен пользователю s. Пусто — не интересен."""
    l = d.listing
    if s["max_price"] and l.price > s["max_price"]:
        return []
    if s["collections"] and l.collection.lower() not in {c.lower() for c in s["collections"]}:
        return []
    if l.market not in s["markets"]:
        return []
    r = []
    near_floor = d.over_floor <= s["floor_tol"]
    if d.ref and d.discount * 100 >= s["min_discount"] and d.profit >= s["min_profit"]:
        r.append(f"📉 дешевле след. лота ({d.level}) на {d.discount*100:.1f}%")
    if near_floor:
        if s["black"] and d.black:
            r.append("🖤 чёрный фон по флору")
        if s["mono"] and d.mono:
            col, full = d.mono
            r.append(f"🎨 {'полный ' if full else ''}монохром ({traits.NAMES[col]}) по флору")
        if s["rare_model"] and l.model_rarity is not None and l.model_rarity <= s["rare_model"]:
            r.append(f"💠 редкая модель {l.model_rarity:g}% по флору")
        for c in s["combos"]:
            if traits.combo_match(c, l):
                r.append("⭐ комбо: " + " | ".join(c.get(k) or "*" for k in ("collection", "model", "backdrop", "symbol")))
    return r


def _r(x):
    return f" ({x:g}%)" if x is not None else ""


def fmt(d: Deal, why: list[str]) -> str:
    l = d.listing
    lines = [
        f"🔥 <b>{l.collection} #{l.number or '?'}</b> — {MK[l.market]}",
        *why,
        f"Модель: {l.model or '—'}{_r(l.model_rarity)}",
        f"Фон: {l.backdrop or '—'}{_r(l.backdrop_rarity)} | Узор: {l.symbol or '—'}{_r(l.symbol_rarity)}",
        f"💎 Цена: <b>{l.price:g} TON</b> | флор коллекции: {d.floor:g} TON ({d.over_floor:+.1f}%)",
    ]
    if d.ref:
        lines.append(f"📊 След. лот ({d.level}): {d.ref.price:g} TON на {MK[d.ref.market]}, профит ~{d.profit:.2f} TON")
    links = [f'<a href="{l.market_link}">Открыть {MK[l.market]}</a>']
    if l.nft_link:
        links.append(f'<a href="{l.nft_link}">NFT</a>')
    lines.append(" · ".join(links))
    return "\n".join(lines)
