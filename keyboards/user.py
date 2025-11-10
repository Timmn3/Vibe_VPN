"""Модуль `user` содержит фабрики клавиатур и callback-датаклассы для Telegram-бота VibeVPN.

Здесь собраны все inline/reply клавиатуры, которые используются в:
- главном меню;
- покупке и продлении VPN;
- партнёрской программе;
- инструкциях по установке;
- управлении устройствами;
- выводе средств;
- корпоративных тарифах.

Важно: весь закомментированный код сохранён как есть.
"""

from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
)
from aiogram.utils.callback_data import CallbackData

from core.config_parser import CHANNEL_URL, corporate_tariffs, SUPPORT_BOT_URL

# ===== CALLBACK DATA =====
top_up_amount_data = CallbackData("top_up_amount", "amount")
buy_vpn_period_data = CallbackData("buy_vpn_period", "days", "price")
extend_period_data = CallbackData("extend_period", "days", "price")
instruction_after_buy_data = CallbackData("instruction_after_buy", "device_id", "os")
instruction_data = CallbackData("instruction", "os")
my_device_data = CallbackData("my_device", "device_id", "delete")
change_country_data = CallbackData("change_country", "device_id")
select_change_country_data = CallbackData("select_change_country_data", "device_id", "country_id")
update_key_data = CallbackData("update_key", "device_id", "os")
change_auto_renewal_data = CallbackData("change_auto_renewal", "device_id")
approve_change_auto_renewal_data = CallbackData("approve_change_auto_renewal", "device_id")
cancel_auto_pay = CallbackData("cancel_auto_pay", "step")
get_urls_data = CallbackData("get_urls", "device_id")
help_instruction_protocol_data = CallbackData("help_instruction_protocol", "protocol")
help_instruction_os_data = CallbackData("help_instruction_os", "protocol", "os")
withdraw_to_data = CallbackData("withdraw_to", "deposit")
use_vpn_data = CallbackData("use_vpn", "device_id")
use_vpn_os_data = CallbackData("use_vpn_os", "device_id", "os")
corporate_tariff_period_data = CallbackData("corporate_tariff_period", "period")
corporate_tariff_type_data = CallbackData("corporate_tariff_type", "type", "days", "price")

# ===== ГОТОВЫЕ КЛАВИАТУРЫ =====

our_channel = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("👣Перейти в канал", url=CHANNEL_URL),
    InlineKeyboardButton("☑️Продолжить", callback_data="show_menu"),
)

approve_rules = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("✅Принимаю", callback_data="approve_rules"),
)

menu = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2).add(
    KeyboardButton("🚀 VPN"),
    KeyboardButton("👨‍💻Помощь"),
    KeyboardButton("🤝Партнерская программа"),
)

back_to_my_devices = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("🔙Назад", callback_data="back_to_my_devices")
)


def get_inline_menu() -> InlineKeyboardMarkup:
    """
    Главная inline-меню бота.

    Содержит ссылки на:
      - аккаунт (мои устройства/подписки),
      - подключение VPN,
      - партнёрскую программу,
      - активацию промокода,
      - помощь.

    :return: Объект InlineKeyboardMarkup с кнопками главного меню.
    """
    kb = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("🚀 VPN", callback_data="my_account")
    )

    kb.add(InlineKeyboardButton("🛡Подключить VPN", callback_data="buy_vpn"))
    kb.add(
        InlineKeyboardButton("🤝Партнерская программа", callback_data="back_to_partner"),
        InlineKeyboardButton("🆓Активировать промокод", callback_data="use_promo"),
        InlineKeyboardButton("👨‍💻Помощь", callback_data="back_to_help"),
    )
    return kb


withdraw = InlineKeyboardMarkup(row_width=1).add(
    # InlineKeyboardButton("💳Банковская карта", callback_data=withdraw_to_data.new("card")),
    InlineKeyboardButton("💸Криптовалюта", callback_data=withdraw_to_data.new("crypto")),
    InlineKeyboardButton("💵На счёт в боте", callback_data=withdraw_to_data.new("balance")),
    InlineKeyboardButton("🔙Назад", callback_data="back_to_partner"),
)

# ===== КРИПТО ВЫВОД =====

cryptocurrencies = ["USDT", "BTC", "ETH", "TON", "BNB", "DAI", "TRX", "AVAX"]
crypto_keyboard = InlineKeyboardMarkup(row_width=3)
buttons = []
for crypto in cryptocurrencies:
    buttons.append(
        InlineKeyboardButton(crypto, callback_data=f"select_crypto:{crypto.lower()}")
    )
crypto_keyboard.add(*buttons)

networks = ["TRON", "TON", "BTC", "BSC", "ETH"]
network_keyboard = InlineKeyboardMarkup(row_width=3)
buttons = []
for network in networks:
    buttons.append(
        InlineKeyboardButton(network, callback_data=f"select_network:{network.lower()}")
    )
network_keyboard.add(*buttons)

approve_withdraw_to_crypto = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("☑️Подтвердить вывод", callback_data="approve_withdraw_to_crypto"),
    InlineKeyboardButton("🔙Отменить", callback_data="withdraw"),
)

approve_withdraw_to_balance = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("☑️Подтвердить вывод", callback_data="approve_withdraw_to_balance"),
    InlineKeyboardButton("🔙Отменить", callback_data="withdraw"),
)

approve_withdraw_to_phone = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("☑️Подтвердить вывод", callback_data="approve_withdraw_to_phone"),
    InlineKeyboardButton("🔙Отменить", callback_data="withdraw"),
)

withdraw_to_card_state = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("🔙Отменить", callback_data="withdraw")
)

back_to_menu = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("🔙Назад", callback_data="back_to_menu")
)

banks = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("Сбер", callback_data="bank:1enc00000111:Сбер"),
    InlineKeyboardButton("Т-Банк", callback_data="bank:1enc00000004:Т-Банк"),
    InlineKeyboardButton("Альфа Банк", callback_data="bank:1enc00000008:Альфа Банк"),
    InlineKeyboardButton("ВТБ", callback_data="bank:1enc00000005:ВТБ"),
)

app_urls = InlineKeyboardMarkup(row_width=2).add(
    InlineKeyboardButton(
        "🤖Android",
        url="https://github.com/hiddify/HiddifyNG/releases/download/v6.0.4/HiddifyNG.apk",
    ),
    InlineKeyboardButton("🍏iPhone", url="https://apps.apple.com/us/app/streisand/id6450534064"),
    InlineKeyboardButton("💻Mac", url="https://apps.apple.com/us/app/v2box-v2ray-client/id6446814690"),
    InlineKeyboardButton(
        "🖥Windows",
        url="https://apps.microsoft.com/detail/9n39w0chlgb9?hl=ru-ru&gl=RU",
    ),
    InlineKeyboardButton("🔙Назад", callback_data="back_to_help"),
)


def get_partner(share_url: str) -> InlineKeyboardMarkup:
    """
    Клавиатура партнёрского раздела.

    Содержит:
      - кнопку для шаринга реферальной ссылки;
      - кнопку вывода средств;
      - возврат в меню.

    :param share_url: Сгенерированная реферальная ссылка.
    :return: Inline-клавиатура партнёрского меню.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("📲Поделиться ссылкой", url=share_url),
        InlineKeyboardButton("💳Вывод средств", callback_data="withdraw"),
        InlineKeyboardButton("🔙Назад", callback_data="show_menu"),
    )
    return kb


buy_vpn = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("🚀Подключить VPN", callback_data="buy_vpn")
)


def get_account(has_auto_renewal: bool) -> InlineKeyboardMarkup:
    """
    Клавиатура для раздела «Мой VPN / Мой аккаунт».

    Показывает инструкции и кнопку отключения автопродления (если оно есть).

    :param has_auto_renewal: Признак того, что у устройства включено автопродление.
    :return: Inline-клавиатура аккаунта.
    """
    kb = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("📝Инструкция для подключения", callback_data="instructions:from_my_account"),
    )
    if has_auto_renewal:
        kb.add(
            InlineKeyboardButton("Отключить автопродление", callback_data="change_auto_renewal")
        )

    return kb


# help_kb = InlineKeyboardMarkup(row_width=2).add(
#     InlineKeyboardButton("ℹ️О нас", url="https://t.me/green_vpn/30"),
#     InlineKeyboardButton("👤Отзывы", url="https://t.me/vpreviews")
# ).add(
#     InlineKeyboardButton("📄Инструкции", callback_data="instructions")
# ).add(
#     InlineKeyboardButton("💬Связаться с нами", url=SUPPORT_BOT_URL)
# ).add(
#     # InlineKeyboardButton("🔙Назад", callback_data="show_menu")
# )
#
# cancel_other_top_up = InlineKeyboardMarkup(row_width=1).add(InlineKeyboardButton("🔙Отменить", callback_data="top_up"))
#
# back_to_instructions = InlineKeyboardMarkup(row_width=1).add(
#     InlineKeyboardButton("🔙Назад", callback_data="instructions")
# )

help_kb = InlineKeyboardMarkup(row_width=2).add(
    InlineKeyboardButton("💬Связаться с нами", url=SUPPORT_BOT_URL)
)

androidtv = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton(
        "📱Пульт для Android",
        url="https://play.google.com/store/apps/details?id=tech.simha.androidtvremote&hl=en_US",
    ),
    InlineKeyboardButton(
        "📱Пульт для iPhone",
        url="https://apps.apple.com/ru/app/remote-for-android-tv/id1668755298",
    ),
    InlineKeyboardButton("🔙Назад", callback_data="instructions"),
)


def get_help_instruction_os(protocol: str) -> InlineKeyboardMarkup:
    """
    Клавиатура выбора ОС для инструкций по конкретному протоколу.

    :param protocol: Протокол/тип подключения (например, 'hiddify', 'xray').
    :return: Inline-клавиатура с выбором ОС.
    """
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🤖Android", callback_data=help_instruction_os_data.new(protocol, "android")),
        InlineKeyboardButton("🍏iPhone", callback_data=help_instruction_os_data.new(protocol, "ios")),
        InlineKeyboardButton("💻Mac", callback_data=help_instruction_os_data.new(protocol, "macos")),
        InlineKeyboardButton("🖥Windows", callback_data=help_instruction_os_data.new(protocol, "windows")),
        InlineKeyboardButton("🔙Назад", callback_data="instructions"),
    )
    return kb


top_up = (
    InlineKeyboardMarkup(row_width=3)
    .add(
        InlineKeyboardButton("5$", callback_data=top_up_amount_data.new(5)),
        InlineKeyboardButton("10$", callback_data=top_up_amount_data.new(10)),
        InlineKeyboardButton("15$", callback_data=top_up_amount_data.new(15)),
        InlineKeyboardButton("30$", callback_data=top_up_amount_data.new(30)),
        InlineKeyboardButton("50$", callback_data=top_up_amount_data.new(50)),
        InlineKeyboardButton("100$", callback_data=top_up_amount_data.new(100)),
    )
    .add(InlineKeyboardButton("Другая сумма", callback_data="other_top_up"))
    .add(InlineKeyboardButton("🔙Назад", callback_data="my_account"))
)


def get_instruction(app_url: str, sub_url: str, os: str) -> InlineKeyboardMarkup:
    """
    Возвращает пошаговую клавиатуру «1. Установи → 2. Добавь конфиг → 3. Автообновление».

    :param app_url: Ссылка на приложение под ОС пользователя.
    :param sub_url: Ссылка подписки (XRAY/VLESS и т.п.).
    :param os: ОС пользователя (android, ios, macos, windows).
    :return: Inline-клавиатура с шагами.
    """
    auto_update_link = (
        "https://teletype.in/@greenvpn/4zj3iah5m7V"
        if os in ["android", "huawei"]
        else "https://teletype.in/@greenvpn/T0vXXKK7QLV"
    )
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("1️⃣ Нажмите для установки приложения", url=app_url),
        InlineKeyboardButton("2️⃣ Нажмите для добавления VPN", url=sub_url),
        InlineKeyboardButton("3️⃣ Автообновление", url=auto_update_link),
        InlineKeyboardButton("🔙Назад", callback_data="instructions"),
    )
    return kb


def get_extend() -> InlineKeyboardMarkup:
    """
    Клавиатура продления подписки с фиксированными периодами и ценами.

    :return: Inline-клавиатура с вариантами продления.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("Месяц, 4$ » 4$ (-20%)", callback_data=extend_period_data.new(30, 4)),
        InlineKeyboardButton("Полгода, 25$ » 18$ (-25%)", callback_data=extend_period_data.new(182, 18)),
        InlineKeyboardButton("Год, 45$ » 30$ (-30%)", callback_data=extend_period_data.new(365, 30)),
        InlineKeyboardButton("3 года, 100$ » 60$ (-40%)", callback_data=extend_period_data.new(1095, 60)),
    )
    return kb


def get_vpn(has_trial: bool = False) -> InlineKeyboardMarkup:
    """
    Клавиатура для экрана «VPN», показывает кнопку бесплатного получения, если доступно.

    :param has_trial: Признак доступности пробного периода.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    if has_trial:
        kb.add(InlineKeyboardButton("Получить VPN", callback_data=buy_vpn_period_data.new(7, 0)))
    return kb


def get_buy_vpn(has_trial: bool = False) -> InlineKeyboardMarkup:
    """
    Клавиатура покупки VPN с периодами и кнопкой корпоративного тарифа.

    :param has_trial: Если True — показываем бесплатную неделю.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    if has_trial:
        kb.add(InlineKeyboardButton("Неделя (Бесплатно)", callback_data=buy_vpn_period_data.new(7, 0)))
    kb.add(
        # InlineKeyboardButton("День, 5$", callback_data=buy_vpn_period_data.new(1, 5)),
        InlineKeyboardButton("🔥Месяц, 4$", callback_data=buy_vpn_period_data.new(30, 4)),
        InlineKeyboardButton("Полгода, 20$ (-17%)", callback_data=buy_vpn_period_data.new(182, 20)),
        InlineKeyboardButton("Год, 36$ (-25%)", callback_data=buy_vpn_period_data.new(365, 36)),
        InlineKeyboardButton("♾️Корпоративный тариф", callback_data="corporate_tariffs"),
        InlineKeyboardButton("🔙Назад", callback_data="show_menu"),
    )
    return kb


corporate_tariffs_periods = InlineKeyboardMarkup(row_width=1).add(
    InlineKeyboardButton("Месяц, от 30$", callback_data=corporate_tariff_period_data.new("month")),
    InlineKeyboardButton("Полгода, от 180$", callback_data=corporate_tariff_period_data.new("half_year")),
    InlineKeyboardButton("Год, от 360$", callback_data=corporate_tariff_period_data.new("year")),
)


def get_corporate_tariffs(period: str) -> InlineKeyboardMarkup:
    """
    Возвращает список корпоративных тарифов для выбранного периода.

    :param period: 'month' | 'half_year' | 'year'
    :return: Inline-клавиатура с вариантами на 10 / 50 / 100 пользователей.
    """
    tariffs = corporate_tariffs[period]
    kb = InlineKeyboardMarkup(row_width=1)
    for i in (10, 50, 100):
        kb.add(
            InlineKeyboardButton(
                f"{i} пользователей, {tariffs['price'][i]}$",
                callback_data=corporate_tariff_type_data.new(i, tariffs["days"], tariffs["price"][i]),
            )
        )
    kb.add(InlineKeyboardButton("🔙Назад", callback_data="corporate_tariffs"))
    return kb


def get_buy_vpn_limit_promo_discount() -> InlineKeyboardMarkup:
    """
    Клавиатура покупки VPN со скидкой по лимитному промо.

    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("Месяц, 5$ > 3$ (-40%)", callback_data=buy_vpn_period_data.new(30, 3)),
        InlineKeyboardButton("Полгода, 25$ > 15$ (-40%)", callback_data=buy_vpn_period_data.new(182, 15)),
        InlineKeyboardButton("Год, 45$ > 27$ (-40%)", callback_data=buy_vpn_period_data.new(365, 27)),
        InlineKeyboardButton("3 года, 100$ > 75$ (-40%)", callback_data=buy_vpn_period_data.new(1095, 75)),
    )
    return kb


def get_pay(pay_methods: list[dict], order_type: str, order_id: int) -> InlineKeyboardMarkup:
    """
    Формирует клавиатуру оплаты по доступным платёжным методам.

    Особенности:
      - для крипты — открываем в браузере;
      - для остальных — web_app, если не указано иное;
      - добавляется кнопка Telegram Stars для ордера.

    :param pay_methods: Список методов оплаты с полями name, url, in_browser.
    :param order_type: Тип заказа (для логики, если нужно).
    :param order_id: ID заказа — нужен для callback по звёздам.
    :return: Inline-клавиатура оплаты.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    for pay_method in pay_methods:
        if pay_method["url"] is None:
            continue
        if pay_method["name"] == "Криптовалюта":
            # Кнопка для криптовалюты, открывающая ссылку в браузере
            kb.add(InlineKeyboardButton("Криптовалюта", url=pay_method["url"]))
            kb.add(InlineKeyboardButton("Telegram Stars", callback_data=f"tg_stars:{order_id}"))
        else:
            # Остальные методы оплаты остаются с web_app
            if "in_browser" in pay_method:
                kb.add(InlineKeyboardButton(pay_method["name"], url=pay_method["url"]))
            else:
                kb.add(
                    InlineKeyboardButton(
                        pay_method["name"],
                        web_app=WebAppInfo(url=pay_method["url"]),
                    )
                )
    return kb


def get_tg_stars_pay() -> InlineKeyboardMarkup:
    """
    Клавиатура для оплаты через Telegram Stars.

    :return: Inline-клавиатура с кнопкой «Telegram Stars».
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("Telegram Stars", pay=True))
    kb.add(InlineKeyboardButton("Назад", callback_data="delete_msg"))
    return kb


def get_instructions_after_buy(device_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура выбора ОС после покупки подписки.

    :param device_id: ID устройства/подписки пользователя.
    :return: Inline-клавиатура с ОС.
    """
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🤖Android", callback_data=instruction_after_buy_data.new(device_id, "android")),
        InlineKeyboardButton("🍏iPhone", callback_data=instruction_after_buy_data.new(device_id, "ios")),
        InlineKeyboardButton("💻Mac", callback_data=instruction_after_buy_data.new(device_id, "macos")),
        InlineKeyboardButton("🖥Windows", callback_data=instruction_after_buy_data.new(device_id, "windows")),
    )
    return kb


def get_os(from_msg: str | None):
    """
    Клавиатура выбора ОС для раздела «Инструкции».

    :param from_msg: callback, к которому вернуться назад (или None).
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1).add(
        InlineKeyboardButton("🍏iOS(iPhone, iPad, macOS)", callback_data=instruction_data.new("ios")),
        InlineKeyboardButton("🤖Android", callback_data=instruction_data.new("android")),
        InlineKeyboardButton("📺AndroidTV", callback_data=instruction_data.new("androidtv")),
        InlineKeyboardButton("🖥Windows", url="https://teletype.in/@greenvpn/ccBEX7FazgJ"),
    )
    if from_msg:
        kb.add(InlineKeyboardButton("🔙Назад", callback_data=from_msg))
    return kb


def get_help_instruction(url: str, protocol: str) -> InlineKeyboardMarkup:
    """
    Клавиатура для конкретной инструкции: «скачать приложение» + назад.

    :param url: Ссылка на установку приложения.
    :param protocol: Протокол, к которому вернуться назад.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("Скачать приложение", url=url),
        InlineKeyboardButton("🔙Назад", callback_data=help_instruction_protocol_data.new(protocol)),
    )
    return kb


def get_use_vpn(app_url: str, device_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура после создания устройства: скачать приложение / использовать VPN / назад.

    :param app_url: Ссылка на приложение.
    :param device_id: ID устройства.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("📥Скачать приложение", url=app_url),
        InlineKeyboardButton("🛡Использовать VPN", callback_data=use_vpn_data.new(device_id)),
        InlineKeyboardButton("🚀 VPN", callback_data="my_account"),
    )
    return kb


def get_my_devices(devices: list[dict]) -> InlineKeyboardMarkup:
    """
    Возвращает список устройств пользователя в виде кнопок.

    :param devices: Список словарей устройств (ожидаются ключи device_id, country_name).
    :return: Inline-клавиатура с устройствами.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    for device in devices:
        if device["country_name"] is None:
            country_name = "❌ ERROR"
        else:
            country_name = device["country_name"]
        kb.add(InlineKeyboardButton(country_name, callback_data=my_device_data.new(device["device_id"], 0)))
    kb.add(InlineKeyboardButton("🔙Назад", callback_data="my_account"))
    return kb


def get_error_change(device_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура для случая, когда сменить страну не удалось.

    :param device_id: ID устройства.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🔄Получить ключ", callback_data=change_country_data.new(device_id)),
        InlineKeyboardButton("🔙Назад", callback_data="my_devices"),
    )
    return kb


def get_my_device(device_id: int, has_auto_renewal: bool) -> InlineKeyboardMarkup:
    """
    Клавиатура для конкретного устройства.

    Показывает:
      - использовать VPN,
      - сменить страну,
      - статус автопродления,
      - назад.

    :param device_id: ID устройства.
    :param has_auto_renewal: Признак включённого автопродления.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    auto_renewal_text = "✅Автопродление" if has_auto_renewal else "❌Автопродление"
    kb.add(
        InlineKeyboardButton("🚀Использовать VPN", callback_data=use_vpn_data.new(device_id)),
        InlineKeyboardButton("🔄Изменить страну", callback_data=change_country_data.new(device_id)),
        InlineKeyboardButton(auto_renewal_text, callback_data=change_auto_renewal_data.new(device_id)),
        InlineKeyboardButton("🔙Назад", callback_data="my_devices"),
    )
    return kb


def get_urls(urls: dict, device_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура со списком ссылок (например, разные протоколы или клиенты).

    :param urls: Словарь вида {key: {"name": ..., "url": ...}}.
    :param device_id: ID устройства, чтобы вернуться к нему назад.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=2)
    for url in urls.values():
        kb.insert(InlineKeyboardButton(url["name"], url=url["url"]))
    kb.add(InlineKeyboardButton("🔙Назад", callback_data=my_device_data.new(device_id, "0")))
    return kb


def get_change_countries(device_id: int, countries: list[dict]) -> InlineKeyboardMarkup:
    """
    Возвращает клавиатуру выбора новой страны/локации для устройства.

    :param device_id: ID устройства.
    :param countries: Список стран с полями country_id, country_name.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=2)
    for country in countries:
        kb.insert(
            InlineKeyboardButton(
                country["country_name"],
                callback_data=select_change_country_data.new(device_id, country["country_id"]),
            )
        )
    kb.add(InlineKeyboardButton("🏴Нужна другая локация", url="https://t.me/GreenVpnSupportBot"))
    kb.add(InlineKeyboardButton("🔙Назад", callback_data=my_device_data.new(device_id, "0")))
    return kb


def get_change_server(device_id: int) -> InlineKeyboardMarkup:
    """
    Клавиатура после смены сервера/страны.

    :param device_id: ID устройства.
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🚀Использовать VPN", callback_data=use_vpn_data.new(device_id)),
        InlineKeyboardButton("📥Скачать приложение", callback_data=get_urls_data.new(device_id)),
        InlineKeyboardButton("🔙Назад", callback_data=my_device_data.new(device_id, "0")),
    )
    return kb


def get_change_auto_renewal() -> InlineKeyboardMarkup:
    """
    Клавиатура-подтверждение отключения автопродления.

    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("Да, отключить", callback_data="approve_change_auto_renewal"),
        InlineKeyboardButton("🔙Нет, вернуться назад", callback_data="delete_msg"),
    )
    return kb


def get_change_auto_renewal_step_1() -> InlineKeyboardMarkup:
    """
    Первый шаг отключения автопродления — показывает кнопку «отключить».

    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("Отключить автопродление", callback_data=cancel_auto_pay.new("1")),
        InlineKeyboardButton("🔙Нет, вернуться назад", callback_data="delete_msg"),
    )
    return kb


def get_change_auto_renewal_step_2() -> InlineKeyboardMarkup:
    """
    Второй шаг отключения автопродления — предлагает скидку или окончательное отключение.

    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("🎁Получить скидку", callback_data=cancel_auto_pay.new("2")),
        InlineKeyboardButton("Отключить автопродление", callback_data="approve_change_auto_renewal"),
    )
    return kb


def get_app_and_back(app_url: str) -> InlineKeyboardMarkup:
    """
    Клавиатура «назад» для инструкций по приложению.

    Сейчас содержит только кнопку «назад», но оставлен параметр app_url для совместимости.

    :param app_url: Ссылка на приложение (может использоваться в будущем).
    :return: Inline-клавиатура.
    """
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("🔙Назад", callback_data="instructions"))
    return kb
