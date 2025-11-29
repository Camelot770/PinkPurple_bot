# Конфигурация бота Pink Purple
import os

# Токен бота
BOT_TOKEN = os.getenv("BOT_TOKEN", "7731397363:AAE7-L0anyBwzFmbYP_fYQnE2pP4SilBLPs")

# ID чата куда отправлять заказы
ORDERS_CHAT_ID = int(os.getenv("ORDERS_CHAT_ID", "736051965"))

# Название кафе
CAFE_NAME = "Pink Purple"

# Адрес
CAFE_ADDRESS = "г. Казань, ул. Бутлерова 45"

# Контактный телефон
CAFE_PHONE = os.getenv("CAFE_PHONE", "+7 (XXX) XXX-XX-XX")

# Рабочие часы
WORKING_HOURS = "10:00 - 22:00"

# Ссылка на оплату Тинькофф
PAYMENT_LINK = os.getenv("PAYMENT_LINK", "https://www.tinkoff.ru/rm/ВАША_ССЫЛКА")

# Номер телефона для перевода
PAYMENT_PHONE = os.getenv("PAYMENT_PHONE", "+7XXXXXXXXXX")
