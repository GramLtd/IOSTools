# Gift Sniper — Telegram-бот для поиска выгодных NFT-подарков на Portals и Tonnel

Каждые `POLL_INTERVAL` секунд бот берёт самые дешёвые лоты с обоих маркетов, сравнивает каждый
с **следующим по цене лотом той же модели** (или коллекции, если модель не с чем сравнить),
и присылает уведомление, если скидка и профит после перепродажи выше ваших порогов.
Цены Tonnel пересчитываются с учётом комиссии покупателя (+10%), профит — за вычетом комиссии продажи.

## Запуск
```bash
cd gift_sniper
pip install -r requirements.txt
cp .env.example .env   # заполнить BOT_TOKEN, PORTALS_AUTH, TONNEL_AUTH
python bot.py
```

## Где взять PORTALS_AUTH / TONNEL_AUTH
Оба маркета требуют `initData` Telegram WebApp:
1. Откройте Telegram Desktop / web.telegram.org, запустите мини-апп маркета (@portals или @Tonnel_Network_bot).
2. В DevTools (для Desktop: Настройки → Продвинутые → Experimental → Enable webview inspecting) выполните в консоли
   `Telegram.WebApp.initData` и скопируйте строку `query_id=...&user=...&auth_date=...&hash=...`.
3. Вставьте её в `.env`. initData со временем протухает — если в `/status` 0 лотов, обновите её.

Без `curl_cffi` Tonnel часто отдаёт 403 от Cloudflare, поэтому он используется для запросов.

## Команды
`/settings`, `/discount 15`, `/profit 0.5`, `/maxprice 50`, `/collections Plush Pepe, Durov's Cap`,
`/markets portals tonnel`, `/top`, `/pause`, `/resume`, `/status`.

Доступ можно ограничить через `ALLOWED_USERS`. Бот только уведомляет — покупку вы делаете сами.
API маркетов неофициальные и могут меняться; парсеры — в `markets/portals.py` и `markets/tonnel.py`.
