"""Поиск выгодных лотов: цена заметно ниже следующего по дешевизне лота той же модели/коллекции."""
from collections import defaultdict
from dataclasses import dataclass

import config
from markets import Listing

SELL_FEE = {"portals": config.PORTALS_SELL_FEE, "tonnel": config.TONNEL_SELL_FEE}


@dataclass
class Deal:
    listing: Listing
    ref: Listing          # следующий по цене лот, с которым сравниваем
    level: str            # "модель" | "коллекция"
    discount: float       # доля ниже ref
    profit: float         # TON при перепродаже чуть ниже ref с учётом комиссии продажи


def _scan(groups, level) -> dict[str, Deal]:
    res = {}
    for items in groups.values():
        if len(items) < 2:
            continue
        items.sort(key=lambda x: x.price)
        cheapest, ref = items[0], items[1]
        if ref.price <= 0:
            continue
        resale = ref.price * 0.99 * (1 - SELL_FEE.get(ref.market, 0.05))
        res[cheapest.key] = Deal(cheapest, ref, level, 1 - cheapest.price / ref.price, resale - cheapest.price)
    return res


def find_deals(listings: list[Listing]) -> list[Deal]:
    by_model, by_col = defaultdict(list), defaultdict(list)
    for l in listings:
        by_col[l.collection].append(l)
        if l.model:
            by_model[(l.collection, l.model)].append(l)
    deals = _scan(by_col, "коллекция")
    deals.update(_scan(by_model, "модель"))   # модельное сравнение точнее — перекрывает
    return sorted(deals.values(), key=lambda d: -d.discount)


def matches(deal: Deal, s: dict) -> bool:
    l = deal.listing
    return (
        deal.discount * 100 >= s["min_discount"]
        and deal.profit >= s["min_profit"]
        and (not s["max_price"] or l.price <= s["max_price"])
        and (not s["collections"] or l.collection.lower() in {c.lower() for c in s["collections"]})
        and l.market in s["markets"]
    )


def fmt(deal: Deal) -> str:
    l, r = deal.listing, deal.ref
    mk = {"portals": "Portals", "tonnel": "Tonnel"}
    lines = [
        f"🔥 <b>{l.collection} #{l.number or '?'}</b> — {mk[l.market]}",
        f"Модель: {l.model or '—'} | Фон: {l.backdrop or '—'} | Узор: {l.symbol or '—'}",
        f"💎 Цена: <b>{l.price:g} TON</b>",
        f"📊 След. лот ({deal.level}): {r.price:g} TON на {mk[r.market]} → дешевле на <b>{deal.discount*100:.1f}%</b>",
        f"💰 Профит при перепродаже: ~<b>{deal.profit:.2f} TON</b>",
    ]
    links = [f'<a href="{l.market_link}">Открыть {mk[l.market]}</a>']
    if l.nft_link:
        links.append(f'<a href="{l.nft_link}">NFT</a>')
    lines.append(" · ".join(links))
    return "\n".join(lines)
