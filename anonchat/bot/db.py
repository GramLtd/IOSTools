from datetime import datetime, timedelta, timezone

from sqlalchemy import BigInteger, Boolean, DateTime, Integer, String, func, select, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from .config import DATABASE_URL


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[str | None] = mapped_column(String(64))
    gender: Mapped[str | None] = mapped_column(String(1))  # 'm' / 'f'
    age: Mapped[int | None] = mapped_column(Integer)
    fire: Mapped[int] = mapped_column(Integer, default=0)
    down: Mapped[int] = mapped_column(Integer, default=0)
    clown: Mapped[int] = mapped_column(Integer, default=0)
    dialogs: Mapped[int] = mapped_column(Integer, default=0)
    premium_until: Mapped[datetime | None] = mapped_column(DateTime)
    trial_used: Mapped[bool] = mapped_column(Boolean, default=False)
    referrer_id: Mapped[int | None] = mapped_column(BigInteger)
    referrals: Mapped[int] = mapped_column(Integer, default=0)
    ref_hours: Mapped[int] = mapped_column(Integer, default=0)
    sponsor_claimed: Mapped[bool] = mapped_column(Boolean, default=False)
    adult_ok: Mapped[bool] = mapped_column(Boolean, default=False)
    banned: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=now)

    @property
    def premium(self) -> bool:
        return self.premium_until is not None and self.premium_until > now()


class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    plan: Mapped[str] = mapped_column(String(16))
    stars: Mapped[int] = mapped_column(Integer)
    charge_id: Mapped[str] = mapped_column(String(128), unique=True)
    refunded: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Sponsor(Base):
    __tablename__ = "sponsors"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    chat_id: Mapped[int] = mapped_column(BigInteger)
    url: Mapped[str] = mapped_column(String(256))
    title: Mapped[str] = mapped_column(String(64))


class Friend(Base):
    __tablename__ = "friends"
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    friend_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)


engine = create_async_engine(DATABASE_URL)
Session = async_sessionmaker(engine, expire_on_commit=False)


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_user(uid: int) -> User | None:
    async with Session() as s:
        return await s.get(User, uid)


async def touch_user(uid: int, username: str | None) -> tuple[User, bool]:
    async with Session() as s:
        user = await s.get(User, uid)
        is_new = user is None
        if is_new:
            user = User(id=uid, username=username)
            s.add(user)
        else:
            user.username = username
            user.last_seen = now()
        await s.commit()
        return user, is_new


async def set_fields(uid: int, **values) -> None:
    async with Session() as s:
        await s.execute(update(User).where(User.id == uid).values(**values))
        await s.commit()


async def inc(uid: int, **deltas: int) -> None:
    values = {k: getattr(User, k) + v for k, v in deltas.items()}
    await set_fields(uid, **values)


async def add_premium(uid: int, delta: timedelta) -> datetime:
    async with Session() as s:
        user = await s.get(User, uid, with_for_update=True)
        base = max(now(), user.premium_until or now())
        user.premium_until = base + delta
        await s.commit()
        return user.premium_until


async def online_counts() -> dict[str, int]:
    from .config import ONLINE_WINDOW_MIN

    since = now() - timedelta(minutes=ONLINE_WINDOW_MIN)
    async with Session() as s:
        rows = await s.execute(
            select(User.gender, func.count()).where(User.last_seen >= since).group_by(User.gender)
        )
        counts = {g: c for g, c in rows.all()}
    return {"m": counts.get("m", 0), "f": counts.get("f", 0)}


async def sponsors() -> list[Sponsor]:
    async with Session() as s:
        return list((await s.scalars(select(Sponsor).order_by(Sponsor.id))).all())


async def friends_of(uid: int) -> list[int]:
    async with Session() as s:
        return list((await s.scalars(select(Friend.friend_id).where(Friend.user_id == uid))).all())


async def add_friends(a: int, b: int) -> None:
    async with Session() as s:
        for x, y in ((a, b), (b, a)):
            if not await s.get(Friend, (x, y)):
                s.add(Friend(user_id=x, friend_id=y))
        await s.commit()


async def remove_friends(a: int, b: int) -> None:
    async with Session() as s:
        for x, y in ((a, b), (b, a)):
            if row := await s.get(Friend, (x, y)):
                await s.delete(row)
        await s.commit()
