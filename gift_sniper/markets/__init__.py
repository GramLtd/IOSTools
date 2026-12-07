from dataclasses import dataclass, field


@dataclass
class Listing:
    market: str          # "portals" | "tonnel"
    lot_id: str          # уникальный id лота на маркете
    collection: str      # "Plush Pepe"
    number: int | None   # номер гифта
    model: str = ""
    backdrop: str = ""
    symbol: str = ""
    price: float = 0.0   # итоговая цена для покупателя в TON (с комиссией)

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
        return "https://t.me/tonnel_network_bot/gifts"
