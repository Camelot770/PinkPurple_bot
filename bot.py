import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile, InputMediaPhoto
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN, ORDERS_CHAT_ID, CAFE_NAME, CAFE_ADDRESS, CAFE_PHONE, WORKING_HOURS, PAYMENT_LINK, PAYMENT_PHONE
from menu_data import MENU, CATEGORY_ORDER

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = Router()

# Состояния FSM
class OrderStates(StatesGroup):
    browsing = State()
    viewing_category = State()
    entering_time = State()
    entering_name = State()
    entering_phone = State()
    choosing_payment = State()
    confirming = State()


# Хранилище корзин пользователей
user_carts: dict[int, list[dict]] = {}


def get_cart(user_id: int) -> list[dict]:
    """Получить корзину пользователя"""
    if user_id not in user_carts:
        user_carts[user_id] = []
    return user_carts[user_id]


def clear_cart(user_id: int):
    """Очистить корзину"""
    user_carts[user_id] = []


def get_cart_total(user_id: int) -> int:
    """Получить сумму корзины"""
    return sum(item["price"] * item["qty"] for item in get_cart(user_id))


def get_cart_text(user_id: int) -> str:
    """Получить текстовое представление корзины"""
    cart = get_cart(user_id)
    if not cart:
        return "Корзина пуста"
    
    lines = []
    for item in cart:
        lines.append(f"• {item['name']} x{item['qty']} — {item['price'] * item['qty']}₽")
    
    lines.append(f"\n💰 Итого: {get_cart_total(user_id)}₽")
    return "\n".join(lines)


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Главное меню"""
    buttons = [
        [InlineKeyboardButton(text="📋 Меню", callback_data="menu")],
        [InlineKeyboardButton(text="🖼 Фото меню", callback_data="photo_menu")],
        [InlineKeyboardButton(text="🛒 Корзина", callback_data="cart")],
        [InlineKeyboardButton(text="📍 О нас", callback_data="about")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def categories_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура категорий меню"""
    buttons = []
    for cat_id in CATEGORY_ORDER:
        cat = MENU[cat_id]
        buttons.append([InlineKeyboardButton(text=cat["name"], callback_data=f"cat_{cat_id}")])
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def category_items_keyboard(category_id: str) -> InlineKeyboardMarkup:
    """Клавиатура позиций в категории"""
    category = MENU[category_id]
    buttons = []
    
    for item_id, item in category["items"].items():
        price = item["price"]
        name = item["name"]
        buttons.append([InlineKeyboardButton(
            text=f"{name} — {price}₽",
            callback_data=f"item_{category_id}_{item_id}"
        )])
    
    buttons.append([InlineKeyboardButton(text="◀️ К категориям", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def item_keyboard(category_id: str, item_id: str) -> InlineKeyboardMarkup:
    """Клавиатура для добавления товара"""
    buttons = [
        [
            InlineKeyboardButton(text="➕ Добавить в корзину", callback_data=f"add_{category_id}_{item_id}")
        ],
        [InlineKeyboardButton(text="◀️ Назад", callback_data=f"cat_{category_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def cart_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура корзины"""
    buttons = [
        [InlineKeyboardButton(text="✅ Оформить заказ", callback_data="checkout")],
        [InlineKeyboardButton(text="🗑 Очистить корзину", callback_data="clear_cart")],
        [InlineKeyboardButton(text="📋 Добавить ещё", callback_data="menu")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def empty_cart_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура пустой корзины"""
    buttons = [
        [InlineKeyboardButton(text="📋 Перейти в меню", callback_data="menu")],
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def back_to_main_keyboard() -> InlineKeyboardMarkup:
    """Кнопка назад в главное меню"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Главное меню", callback_data="main")]
    ])


def cancel_keyboard() -> InlineKeyboardMarkup:
    """Кнопка отмены"""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отменить заказ", callback_data="cancel_order")]
    ])


# === Хендлеры ===

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Обработка команды /start"""
    await state.clear()
    welcome_text = f"""
🧋 Добро пожаловать в *{CAFE_NAME}*!

Здесь вы можете выбрать напитки и вафли, 
добавить их в корзину и оформить заказ.

Выберите действие:
"""
    await message.answer(welcome_text, parse_mode="Markdown", reply_markup=main_menu_keyboard())


@router.callback_query(F.data == "main")
async def show_main_menu(callback: CallbackQuery, state: FSMContext):
    """Показать главное меню"""
    await state.clear()
    text = f"🧋 *{CAFE_NAME}*\n\nВыберите действие:"
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=main_menu_keyboard())
    await callback.answer()


@router.callback_query(F.data == "menu")
async def show_menu(callback: CallbackQuery):
    """Показать категории меню"""
    text = "📋 *Меню*\n\nВыберите категорию:"
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=categories_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("cat_"))
async def show_category(callback: CallbackQuery):
    """Показать позиции категории"""
    category_id = callback.data.replace("cat_", "")
    
    if category_id not in MENU:
        await callback.answer("Категория не найдена", show_alert=True)
        return
    
    category = MENU[category_id]
    text = f"*{category['name']}*\n\n{category['description']}\n\nВыберите позицию:"
    
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=category_items_keyboard(category_id))
    await callback.answer()


@router.callback_query(F.data.startswith("item_"))
async def show_item(callback: CallbackQuery):
    """Показать детали позиции"""
    _, category_id, item_id = callback.data.split("_", 2)
    
    if category_id not in MENU or item_id not in MENU[category_id]["items"]:
        await callback.answer("Позиция не найдена", show_alert=True)
        return
    
    item = MENU[category_id]["items"][item_id]
    
    text = f"*{item['name']}*\n\n"
    if "desc" in item:
        text += f"_{item['desc']}_\n\n"
    if "volume" in item:
        text += f"📏 Объём: {item['volume']}\n"
    text += f"💰 Цена: *{item['price']}₽*"
    
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=item_keyboard(category_id, item_id))
    await callback.answer()


@router.callback_query(F.data.startswith("add_"))
async def add_to_cart(callback: CallbackQuery):
    """Добавить позицию в корзину"""
    _, category_id, item_id = callback.data.split("_", 2)
    
    if category_id not in MENU or item_id not in MENU[category_id]["items"]:
        await callback.answer("Позиция не найдена", show_alert=True)
        return
    
    item = MENU[category_id]["items"][item_id]
    cart = get_cart(callback.from_user.id)
    
    # Проверяем, есть ли уже такой товар в корзине
    for cart_item in cart:
        if cart_item["item_id"] == item_id:
            cart_item["qty"] += 1
            await callback.answer()
            await callback.message.answer(
                f"✅ *{item['name']}* — количество: {cart_item['qty']} шт.\n\n💰 Корзина: {get_cart_total(callback.from_user.id)}₽",
                parse_mode="Markdown"
            )
            return
    
    # Добавляем новый товар
    cart.append({
        "item_id": item_id,
        "name": item["name"],
        "price": item["price"],
        "qty": 1
    })
    
    await callback.answer()
    await callback.message.answer(
        f"✅ *{item['name']}* добавлен в корзину!\n\n💰 Корзина: {get_cart_total(callback.from_user.id)}₽",
        parse_mode="Markdown"
    )


@router.callback_query(F.data == "cart")
async def show_cart(callback: CallbackQuery):
    """Показать корзину"""
    cart = get_cart(callback.from_user.id)
    
    if not cart:
        text = "🛒 *Корзина пуста*\n\nДобавьте что-нибудь из меню!"
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=empty_cart_keyboard())
    else:
        text = f"🛒 *Ваша корзина:*\n\n{get_cart_text(callback.from_user.id)}"
        await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=cart_keyboard())
    
    await callback.answer()


@router.callback_query(F.data == "clear_cart")
async def clear_cart_handler(callback: CallbackQuery):
    """Очистить корзину"""
    clear_cart(callback.from_user.id)
    text = "🛒 *Корзина очищена*\n\nДобавьте что-нибудь из меню!"
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=empty_cart_keyboard())
    await callback.answer("Корзина очищена")


@router.callback_query(F.data == "checkout")
async def checkout_start(callback: CallbackQuery, state: FSMContext):
    """Начало оформления заказа"""
    cart = get_cart(callback.from_user.id)
    
    if not cart:
        await callback.answer("Корзина пуста!", show_alert=True)
        return
    
    await state.set_state(OrderStates.entering_time)
    
    text = f"""
🛒 *Оформление заказа*

{get_cart_text(callback.from_user.id)}

⏰ *К какому времени вы подойдёте?*

Напишите время в формате ЧЧ:ММ (например, 14:30)
или напишите "сейчас", если уже на месте.

🕐 Мы работаем: {WORKING_HOURS}
"""
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=cancel_keyboard())
    await callback.answer()


@router.message(OrderStates.entering_time)
async def process_time(message: Message, state: FSMContext):
    """Обработка времени заказа"""
    time_text = message.text.strip().lower()
    
    if time_text == "сейчас":
        pickup_time = "Как можно скорее"
    else:
        # Простая валидация формата времени
        try:
            if ":" in time_text:
                hours, minutes = time_text.split(":")
                hours = int(hours)
                minutes = int(minutes)
                if not (0 <= hours <= 23 and 0 <= minutes <= 59):
                    raise ValueError
                pickup_time = f"{hours:02d}:{minutes:02d}"
            else:
                raise ValueError
        except ValueError:
            await message.answer(
                "❌ Неверный формат времени.\n\nПожалуйста, введите время в формате ЧЧ:ММ (например, 14:30) или напишите \"сейчас\".",
                reply_markup=cancel_keyboard()
            )
            return
    
    await state.update_data(pickup_time=pickup_time)
    await state.set_state(OrderStates.entering_name)
    
    await message.answer(
        "👤 *Как вас зовут?*\n\nВведите ваше имя:",
        parse_mode="Markdown",
        reply_markup=cancel_keyboard()
    )


@router.message(OrderStates.entering_name)
async def process_name(message: Message, state: FSMContext):
    """Обработка имени"""
    name = message.text.strip()
    
    if len(name) < 2:
        await message.answer("❌ Имя слишком короткое. Введите ваше имя:", reply_markup=cancel_keyboard())
        return
    
    await state.update_data(customer_name=name)
    await state.set_state(OrderStates.entering_phone)
    
    await message.answer(
        "📱 *Введите ваш номер телефона:*\n\n(для связи, если возникнут вопросы)",
        parse_mode="Markdown",
        reply_markup=cancel_keyboard()
    )


@router.message(OrderStates.entering_phone)
async def process_phone(message: Message, state: FSMContext):
    """Обработка телефона и выбор способа оплаты"""
    phone = message.text.strip()
    
    # Простая валидация телефона
    phone_digits = "".join(c for c in phone if c.isdigit())
    if len(phone_digits) < 10:
        await message.answer("❌ Введите корректный номер телефона:", reply_markup=cancel_keyboard())
        return
    
    await state.update_data(customer_phone=phone)
    await state.set_state(OrderStates.choosing_payment)
    
    payment_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💵 Оплата на месте", callback_data="pay_onsite")],
        [InlineKeyboardButton(text="💳 Оплата онлайн", callback_data="pay_online")],
        [InlineKeyboardButton(text="❌ Отменить заказ", callback_data="cancel_order")]
    ])
    
    await message.answer(
        "💳 *Выберите способ оплаты:*",
        parse_mode="Markdown",
        reply_markup=payment_keyboard
    )


@router.callback_query(F.data.startswith("pay_"), OrderStates.choosing_payment)
async def process_payment_choice(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора оплаты и подтверждение заказа"""
    payment_method = callback.data
    
    if payment_method == "pay_onsite":
        payment_text = "💵 На месте"
    else:
        payment_text = "💳 Онлайн"
    
    await state.update_data(payment_method=payment_text)
    data = await state.get_data()
    
    # Формируем подтверждение заказа
    text = f"""
📋 *Подтвердите заказ:*

{get_cart_text(callback.from_user.id)}

👤 Имя: {data['customer_name']}
📱 Телефон: {data['customer_phone']}
⏰ Время: {data['pickup_time']}
💳 Оплата: {payment_text}

Всё верно?
"""
    
    confirm_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить заказ", callback_data="confirm_order")],
        [InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_order")]
    ])
    
    await state.set_state(OrderStates.confirming)
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=confirm_keyboard)
    await callback.answer()


@router.callback_query(F.data == "confirm_order", OrderStates.confirming)
async def confirm_order(callback: CallbackQuery, state: FSMContext, bot: Bot):
    """Подтверждение и отправка заказа"""
    data = await state.get_data()
    cart = get_cart(callback.from_user.id)
    
    if not cart:
        await callback.answer("Корзина пуста!", show_alert=True)
        await state.clear()
        return
    
    order_total = get_cart_total(callback.from_user.id)
    
    # Формируем сообщение о заказе для кафе
    order_time = datetime.now().strftime("%d.%m.%Y %H:%M")
    
    order_text = f"""
🆕 *НОВЫЙ ЗАКАЗ!*

📅 Время заказа: {order_time}
⏰ Время получения: {data['pickup_time']}

👤 Клиент: {data['customer_name']}
📱 Телефон: {data['customer_phone']}
💳 Оплата: {data['payment_method']}
🆔 Telegram ID: `{callback.from_user.id}`
"""
    
    if callback.from_user.username:
        order_text += f"📨 Username: @{callback.from_user.username}\n"
    
    order_text += f"\n*Заказ:*\n{get_cart_text(callback.from_user.id)}"
    
    # Отправляем заказ в канал/чат
    try:
        await bot.send_message(
            ORDERS_CHAT_ID,
            order_text,
            parse_mode="Markdown"
        )
    except Exception as e:
        logger.error(f"Ошибка отправки заказа: {e}")
        await callback.message.edit_text(
            "❌ Произошла ошибка при отправке заказа. Пожалуйста, попробуйте позже или позвоните нам.",
            reply_markup=back_to_main_keyboard()
        )
        await state.clear()
        await callback.answer()
        return
    
    # Очищаем корзину и состояние
    clear_cart(callback.from_user.id)
    await state.clear()
    
    # Подтверждение клиенту - разное для онлайн и офлайн оплаты
    if data['payment_method'] == "💳 Онлайн":
        success_text = f"""
✅ *Заказ принят!*

Спасибо за заказ, {data['customer_name']}! 

💰 *К оплате: {order_total}₽*

💳 *Оплатите заказ:*
• [Оплатить через Тинькофф]({PAYMENT_LINK})
• Или переводом на номер: `{PAYMENT_PHONE}`

⚠️ После оплаты мы начнём готовить ваш заказ!

⏰ Ждём вас к {data['pickup_time']}
📍 Адрес: {CAFE_ADDRESS}

Если возникнут вопросы, звоните: {CAFE_PHONE}

До встречи! 🧋💜
"""
    else:
        success_text = f"""
✅ *Заказ принят!*

Спасибо за заказ, {data['customer_name']}! 

💰 *К оплате: {order_total}₽* (на месте)

⏰ Ждём вас к {data['pickup_time']}
📍 Адрес: {CAFE_ADDRESS}

Если возникнут вопросы, звоните: {CAFE_PHONE}

До встречи! 🧋💜
"""
    
    await callback.message.edit_text(success_text, parse_mode="Markdown", reply_markup=back_to_main_keyboard())
    await callback.answer("Заказ отправлен!")


@router.callback_query(F.data == "cancel_order")
async def cancel_order(callback: CallbackQuery, state: FSMContext):
    """Отмена заказа"""
    await state.clear()
    text = "❌ Заказ отменён.\n\nВаша корзина сохранена. Можете продолжить покупки."
    await callback.message.edit_text(text, reply_markup=main_menu_keyboard())
    await callback.answer("Заказ отменён")


@router.callback_query(F.data == "about")
async def show_about(callback: CallbackQuery):
    """О кафе"""
    text = f"""
*{CAFE_NAME}* 🧋💜

📍 *Адрес:* {CAFE_ADDRESS}
📱 *Телефон:* {CAFE_PHONE}
🕐 *Режим работы:* {WORKING_HOURS}

Мы готовим натуральные смузи, освежающие блумы,
молочные милки с тапиокой, гонконгские вафли
и многое другое!

100% натуральности! 💜
"""
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=back_to_main_keyboard())
    await callback.answer()


@router.callback_query(F.data == "photo_menu")
async def show_photo_menu(callback: CallbackQuery):
    """Отправить фото меню"""
    await callback.answer()
    
    import os
    # Определяем путь к фото относительно скрипта
    script_dir = os.path.dirname(os.path.abspath(__file__))
    menu1_path = os.path.join(script_dir, "menu1.png")
    menu2_path = os.path.join(script_dir, "menu2.png")
    
    photos = []
    if os.path.exists(menu1_path):
        photos.append(InputMediaPhoto(media=FSInputFile(menu1_path), caption="📋 Меню Pink Purple (1/2)"))
    if os.path.exists(menu2_path):
        photos.append(InputMediaPhoto(media=FSInputFile(menu2_path)))
    
    if photos:
        await callback.message.answer_media_group(photos)
        await callback.message.answer("👆 Наше меню!\n\nВыбирайте в боте или покажите фото на кассе 💜", reply_markup=main_menu_keyboard())
    else:
        await callback.message.answer("Фото меню временно недоступны", reply_markup=main_menu_keyboard())


async def main():
    """Запуск бота"""
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("❌ Ошибка: укажите BOT_TOKEN в файле config.py")
        print("   Получите токен у @BotFather в Telegram")
        return
    
    if ORDERS_CHAT_ID == 0:
        print("❌ Ошибка: укажите ORDERS_CHAT_ID в файле config.py")
        print("   Узнайте свой ID через @userinfobot в Telegram")
        return
    
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    
    print(f"🤖 Бот {CAFE_NAME} запущен!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
