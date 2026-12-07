"""Portals market (portal-market.com). Авторизация: заголовок `Authorization: tma <initData>`."""
import logging
from urllib.parse import quote_plus

from curl_cffi.requests import AsyncSession

from . import Listing

log = logging.getLogger(__name__)
API = "https://portal-market.com/api"


def _attr(item, kind):
    for a in item.get("attributes") or []:
        if a.get("type") == kind:
            return a.get("value", "")
    return ""


def _rar(item, kind):
    for a in item.get("attributes") or []:
        if a.get("type") == kind and a.get("rarity_per_mille") is not None:
            return float(a["rarity_per_mille"]) / 10
    return None


async def fetch(auth: str, limit: int, collections: list[str] | None = None) -> list[Listing]:
    url = f"{API}/nfts/search?offset=0&limit={limit}&sort_by=price+asc&status=listed"
    if collections:
        url += "&filter_by_collections=" + quote_plus(",".join(collections))
    headers = {
        "Authorization": auth if auth.startswith("tma ") else f"tma {auth}",
        "Origin": "https://portal-market.com",
        "Referer": "https://portal-market.com/",
    }
    async with AsyncSession(impersonate="chrome", timeout=20) as s:
        r = await s.get(url, headers=headers)
    if r.status_code != 200:
        log.warning("portals HTTP %s: %s", r.status_code, r.text[:200])
        return []
    out = []
    for it in r.json().get("results", []):
        try:
            out.append(Listing(
                market="portals",
                lot_id=str(it["id"]),
                collection=it.get("name", ""),
                number=it.get("external_collection_number"),
                model=_attr(it, "model"),
                backdrop=_attr(it, "backdrop"),
                symbol=_attr(it, "symbol"),
                price=float(it["price"]),
                model_rarity=_rar(it, "model"),
                backdrop_rarity=_rar(it, "backdrop"),
                symbol_rarity=_rar(it, "symbol"),
            ))
        except (KeyError, TypeError, ValueError):
            continue
    return out
