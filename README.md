# Vibe VPN

VPN-сервис в Telegram: подписки, управление ключами через панель, уведомления о продлении

## Стек

- **Python 3**
- `aiofiles` · `aiogram` · `aiohttp` · `aiosignal` · `annotated-types` · `anyio` · `APScheduler` · `aspose-words` · `async-timeout` · `asyncpg` · `attrs` · `Babel`

## Структура

```text
LICENSE
core
database
filters
handlers
keyboards
main.py
middlewares
requirements.txt
states
tools
utils
workers
```

## Установка

```bash
git clone https://github.com/Timmn3/Vibe_VPN.git
cd Vibe_VPN
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scriptsctivate
pip install -r requirements.txt
```

## Запуск

```bash
python3 main.py
```

## Лицензия

MIT
