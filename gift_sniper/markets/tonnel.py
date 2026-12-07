"""Tonnel market (market.tonnel.network). Авторизация: initData в поле user_auth."""
import json
import logging

from curl_cffi.requests import AsyncSession

from . import Listing, split_rarity

log = logging.getLogger(__name__)
API = "https://gifts2.tonnel.network/api/pageGifts"


async def fetch(auth: str, limit: int, buy_fee: float, collections: list[str] | None = None) -> list[Listing]:
    flt = {"price": {"$exists": True}, "buyer": {"$exists": False}, "asset": "TON"}
    if collections and len(collections) == 1:
        flt["gift_name"] = collections[0]
    body = {
        "page": 1,
        "limit": min(limit, 30) if limit else 30,
        "sort": json.dumps({"price": 1, "gift_id": -1}),
        "filter": json.dumps(flt),
        "ref": 0,
        "price_range": None,
        "user_auth": auth,
    }
    headers = {"Origin": "https://market.tonnel.network", "Referer": "https://market.tonnel.network/"}
    out: list[Listing] = []
    pages = max(1, (limit + 29) // 30)
    async with AsyncSession(impersonate="chrome", timeout=20) as s:
        for page in range(1, pages + 1):
            body["page"] = page
            r = await s.post(API, json=body, headers=headers)
            if r.status_code != 200:
                log.warning("tonnel HTTP %s: %s", r.status_code, r.text[:200])
                break
            data = r.json()
            if not isinstance(data, list) or not data:
                break
            for it in data:
                try:
                    name = it.get("name", "")
                    if collections and name not in collections:
                        continue
                    model, mr = split_rarity(it.get("model"))
                    backdrop, br = split_rarity(it.get("backdrop"))
                    symbol, sr = split_rarity(it.get("symbol"))
                    out.append(Listing(
                        market="tonnel",
                        lot_id=str(it["gift_id"]),
                        collection=name,
                        number=it.get("gift_num"),
                        model=model, backdrop=backdrop, symbol=symbol,
                        model_rarity=mr, backdrop_rarity=br, symbol_rarity=sr,
                        price=round(float(it["price"]) * (1 + buy_fee), 3),
                    ))
                except (KeyError, TypeError, ValueError):
                    continue
    return out
