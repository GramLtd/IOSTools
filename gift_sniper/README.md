# Gift Sniper — Telegram-бот для поиска выгодных NFT-подарков на Portals, MRKT и Tonnel

Каждые `POLL_INTERVAL` секунд бот берёт самые дешёвые лоты с обоих маркетов, сравнивает каждый
с **следующим по цене лотом той же модели** (или коллекции, если модель не с чем сравнить),
и присылает уведомление, если скидка и профит после перепродажи выше ваших порогов.
Цены Tonnel пересчитываются с учётом комиссии покупателя (+10%), профит — за вычетом комиссии продажи.

## Редкие атрибуты по флору
Для каждой коллекции считается флор (минимальная цена на обоих маркетах). Лот считается
«по флору», если он не дороже флора больше чем на `/tol` % (по умолчанию 10%). Такие лоты проверяются на:
- 🖤 **чёрный фон** (Black, Onyx Black и т. п.) — `/black on|off`;
- 🎨 **монохром** — цвет фона совпадает с цветом модели, «полный» — ещё и узора (цвет определяется
  по словам в названии, словарь в `traits.py`) — `/mono on|off`;
- 💠 **редкая модель** — редкость модели ≤ X% — `/rare 1`;
- ⭐ **свои сочетания** — `/combo add Plush Pepe | * | Onyx Black | *` (коллекция | модель | фон | узор, `*` — любое).

Чтобы флор был точным, коллекции парсятся отдельно: из `WATCH_COLLECTIONS` в `.env`, из `/collections`
и из коллекций в комбо.

## Запуск
```bash
cd gift_sniper
pip install -r requirements.txt
cp .env.example .env   # заполнить BOT_TOKEN, PORTALS_AUTH, TONNEL_AUTH
python bot.py
```

## Где взять PORTALS_AUTH / MRKT_AUTH / TONNEL_AUTH
Все маркеты требуют `initData` Telegram WebApp:
1. Откройте Telegram Desktop / web.telegram.org, запустите мини-апп маркета (@portals, @mrkt или @Tonnel_Network_bot).
2. В DevTools (для Desktop: Настройки → Продвинутые → Experimental → Enable webview inspecting) выполните в консоли
   `Telegram.WebApp.initData` и скопируйте строку `query_id=...&user=...&auth_date=...&hash=...`.
3. Вставьте её в `.env`. Для MRKT бот сам обменивает initData на токен и обновляет его при 401.
   Маркет без данных просто отключён — например, оставьте только PORTALS_AUTH и MRKT_AUTH. initData со временем протухает — если в `/status` 0 лотов, обновите её.

Без `curl_cffi` Tonnel часто отдаёт 403 от Cloudflare, поэтому он используется для запросов.

## Команды
`/settings`, `/discount 15`, `/profit 0.5`, `/maxprice 50`, `/collections Plush Pepe, Durov's Cap`,
`/markets portals mrkt`, `/tol`, `/black`, `/mono`, `/rare`, `/combo`, `/top`, `/pause`, `/resume`, `/status`.

Доступ можно ограничить через `ALLOWED_USERS`. Бот только уведомляет — покупку вы делаете сами.
API маркетов неофициальные и могут меняться; парсеры — в `markets/portals.py` и `markets/tonnel.py`.
