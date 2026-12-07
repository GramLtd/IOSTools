"""MRKT market (tgmrkt.io). Авторизация: initData -> POST /auth -> token в заголовке Authorization."""
import logging

from curl_cffi.requests import AsyncSession

from . import Listing

log = logging.getLogger(__name__)
API = "https://api.tgmrkt.io/api/v1"
HEADERS = {"Origin": "https://cdn.tgmrkt.io", "Referer": "https://cdn.tgmrkt.io/"}
_token: str | None = None


def _rar(it, kind):
    for k in (f"{kind}RarityPerMille", f"{kind}Rarity"):
        v = it.get(k)
        if isinstance(v, (int, float)):
            return v / 10 if k.endswith("PerMille") else float(v)
    return None


async def _auth(s, init_data: str) -> str | None:
    r = await s.post(f"{API}/auth", json={"data": init_data}, headers=HEADERS)
    if r.status_code != 200:
        log.warning("mrkt auth HTTP %s: %s", r.status_code, r.text[:200])
        return None
    return r.json().get("token")


async def fetch(auth: str, limit: int, collections: list[str] | None = None) -> list[Listing]:
    global _token
    out: list[Listing] = []
    cursor = ""
    async with AsyncSession(impersonate="chrome", timeout=20) as s:
        if not _token:
            _token = await _auth(s, auth)
            if not _token:
                return []
        while len(out) < limit:
            body = {
                "count": min(20, limit - len(out)), "cursor": cursor,
                "collectionNames": collections or [], "modelNames": [], "backdropNames": [], "symbolNames": [],
                "ordering": "Price", "lowToHigh": True, "maxPrice": None, "minPrice": None,
                "mintable": None, "number": None, "query": None, "promotedFirst": False,
            }
            r = await s.post(f"{API}/gifts/saling", json=body, headers={**HEADERS, "Authorization": _token})
            if r.status_code == 401:          # токен протух — переавторизуемся один раз
                _token = await _auth(s, auth)
                if not _token:
                    break
                continue
            if r.status_code != 200:
                log.warning("mrkt HTTP %s: %s", r.status_code, r.text[:200])
                break
            data = r.json()
            gifts = data.get("gifts") or []
            for it in gifts:
                try:
                    out.append(Listing(
                        market="mrkt",
                        lot_id=str(it["id"]),
                        collection=it.get("collectionTitle") or it.get("collectionName", ""),
                        number=it.get("number"),
                        model=it.get("modelTitle") or it.get("modelName", ""),
                        backdrop=it.get("backdropName", ""),
                        symbol=it.get("symbolName", ""),
                        price=round(float(it["salePrice"]) / 1e9, 3),   # nanoTON -> TON
                        model_rarity=_rar(it, "model"),
                        backdrop_rarity=_rar(it, "backdrop"),
                        symbol_rarity=_rar(it, "symbol"),
                    ))
                except (KeyError, TypeError, ValueError):
                    continue
            cursor = data.get("cursor") or ""
            if not gifts or not cursor:
                break
    return out
