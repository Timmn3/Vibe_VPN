"""Модуль notify_server содержит служебные функции приложения."""

from fastapi import FastAPI
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.jobstores.base import ConflictingIdError
from datetime import datetime, timedelta

from core.create_bot import bot
import uvicorn

app = FastAPI()
scheduler = AsyncIOScheduler()


async def hint_notify(user_id):
    """Описание функции hint_notify."""
    await bot.send_message(chat_id=user_id,
                           text="""
✅<b>Полезные советы</b>

🔄<i>Изменить локацию VPN на другую вы сможете в разделе «🛡 Мой VPN»

❗️ Один ключ <u>одновременно</u> работает только на одном устройстве, <u>поочередно - можно</u>.

❗️ Не передавайте никому свой ключ, это отразится на скорости соединения.

💰 Для приглашения друзей перешлите свою партнерскую ссылку - ещё и заработаете на этом.</i>
""")


@app.on_event('startup')
def init_scheduler():
    """Описание функции init_scheduler."""
    scheduler.start()


@app.post('/hint/{user_id}')
async def hint_notify_request(user_id: int):
    """Описание функции hint_notify_request."""
    run_date = datetime.now() + timedelta(minutes=20)
    # run_date = datetime.now() + timedelta(seconds=20)
    try:
        scheduler.add_job(hint_notify, "date", run_date=run_date, args=[user_id], id=str(user_id))
    except ConflictingIdError:
        scheduler.remove_job(str(user_id))
        scheduler.add_job(hint_notify, "date", run_date=run_date, args=[user_id], id=str(user_id))


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9102, log_level="info")
