import json
import os

import config

DEFAULTS = {
    "active": True,
    "min_discount": 15.0,   # %
    "min_profit": 0.5,      # TON
    "max_price": 0.0,       # 0 = без лимита
    "collections": [],      # пусто = все
    "markets": ["portals", "mrkt", "tonnel"],
    # редкие атрибуты по флору
    "floor_tol": 10.0,      # насколько % выше флора коллекции ещё считаем «по флору»
    "black": True,          # чёрный фон
    "mono": True,           # монохром (цвет фона = цвет модели)
    "rare_model": 1.0,      # модель с редкостью <= X% (0 — выкл)
    "combos": [],           # свои сочетания {collection, model, backdrop, symbol}
}


class Storage:
    def __init__(self, path=config.STATE_FILE):
        self.path = path
        self.users: dict[str, dict] = {}
        self.seen: dict[str, float] = {}   # lot key -> цена, о которой уже сообщили
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            self.users, self.seen = d.get("users", {}), d.get("seen", {})

    def save(self):
        if len(self.seen) > 20000:
            self.seen = dict(list(self.seen.items())[-10000:])
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"users": self.users, "seen": self.seen}, f, ensure_ascii=False)
        os.replace(tmp, self.path)

    def user(self, uid: int) -> dict:
        u = self.users.setdefault(str(uid), {})
        for k, v in DEFAULTS.items():
            u.setdefault(k, list(v) if isinstance(v, list) else v)
        return u
