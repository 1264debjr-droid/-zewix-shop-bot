# ZEWIX Shop bot

## Перед деплоем (Railway, сервис worker)

1. В @BotFather: `/revoke`, выбрать бота, скопировать **новый** токен. Старый был в коде и остаётся в истории git.
2. Сервис worker → Variables:
   - `BOT_TOKEN` — новый токен из @BotFather;
   - `ADMIN_ID` — числовой Telegram ID, куда слать заказы (раньше в коде: `8571180681`).
3. Подключить к worker volume с mount path `/data`. Бот сам сохранит `shop.db` на нём (`RAILWAY_VOLUME_MOUNT_PATH`).

Токен не хранить в коде и не присылать в чат. Без `ADMIN_ID` бот работает, но уведомления о заказах не отправляются.
