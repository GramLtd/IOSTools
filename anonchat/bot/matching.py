"""Очередь поиска и активные диалоги (в памяти одного процесса)."""
from dataclasses import dataclass


@dataclass
class Waiter:
    uid: int
    gender: str | None
    want_gender: str | None   # None = любой
    room: str                 # 'any' | 'adult'
    premium: bool


class Matcher:
    def __init__(self) -> None:
        self.queue: list[Waiter] = []
        self.partners: dict[int, int] = {}
        self.last_search: dict[int, tuple[str | None, str]] = {}
        self.last_partner: dict[int, int] = {}

    @staticmethod
    def _fits(a: Waiter, b: Waiter) -> bool:
        return a.want_gender is None or a.want_gender == b.gender

    def in_queue(self, uid: int) -> bool:
        return any(w.uid == uid for w in self.queue)

    def leave_queue(self, uid: int) -> bool:
        before = len(self.queue)
        self.queue = [w for w in self.queue if w.uid != uid]
        return len(self.queue) != before

    def partner(self, uid: int) -> int | None:
        return self.partners.get(uid)

    def pair(self, a: int, b: int) -> None:
        self.leave_queue(a)
        self.leave_queue(b)
        self.partners[a] = b
        self.partners[b] = a

    def find(self, me: Waiter) -> int | None:
        """Ищет пару; если нет — ставит в очередь (Premium — вперёд)."""
        self.leave_queue(me.uid)
        self.last_search[me.uid] = (me.want_gender, me.room)
        for other in self.queue:
            if other.room == me.room and self._fits(me, other) and self._fits(other, me):
                self.pair(me.uid, other.uid)
                return other.uid
        if me.premium:
            idx = next((i for i, w in enumerate(self.queue) if not w.premium), len(self.queue))
            self.queue.insert(idx, me)
        else:
            self.queue.append(me)
        return None

    def end(self, uid: int) -> int | None:
        pid = self.partners.pop(uid, None)
        if pid is not None:
            self.partners.pop(pid, None)
            self.last_partner[uid] = pid
            self.last_partner[pid] = uid
        return pid


matcher = Matcher()
