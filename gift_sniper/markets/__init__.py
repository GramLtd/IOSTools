from dataclasses import dataclass, field


@dataclass
class Listing:
    market: str          # "portals" | "tonnel" | "mrkt"
    lot_id: str          # уникальный id лота на маркете
    collection: str      # "Plush Pepe"
    number: int | None   # номер гифта
    model: str = ""
    backdrop: str = ""
    symbol: str = ""
    price: float = 0.0   # итоговая цена для покупателя в TON (с комиссией)
    model_rarity: float | None = None     # % гифтов коллекции с этой моделью
    backdrop_rarity: float | None = None
    symbol_rarity: float | None = None

    @property
    def key(self) -> str:
        return f"{self.market}:{self.lot_id}"

    @property
    def nft_link(self) -> str:
        slug = "".join(ch for ch in self.collection if ch.isalnum())
        return f"https://t.me/nft/{slug}-{self.number}" if self.number else ""

    @property
    def market_link(self) -> str:
        if self.market == "portals":
            return "https://t.me/portals/market"
        if self.market == "mrkt":
            return "https://t.me/mrkt/app"
        return "https://t.me/tonnel_network_bot/gifts"


def split_rarity(raw: str) -> tuple[str, float | None]:
    """'Amalgam (0.5%)' -> ('Amalgam', 0.5)"""
    raw = raw or ""
    if raw.endswith("%)") and " (" in raw:
        name, _, r = raw.rpartition(" (")
        try:
            return name, float(r[:-2])
        except ValueError:
            return name, None
    return raw, None
