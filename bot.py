
import logging #втроенный модуль для логов (сообщений в консоль) предупреждает/ошибки пишет/инфо
import os #доступ к переменным окружения и функциям, тут нужен чтобы взять токем .env

from dotenv import load_dotenv #позволяет загрузить переменные файла .env в окружение 
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup #классы питона из пайтон телеграм бот, апдейт это обьект от тг сообщение команда пользователь/ кнопка в сообщении / разметка клавиатуры набор кнопок 
from telegram.ext import ( # 1-собирает приложение боты(аналог создать бот сервер/ 2- обработчик команд/ 3- типы контекстом подается вторым аргуметом / 4- фильтры сообщений текст, команды,фото 
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

from kino_client import extract_kp_id, get_movie_info # достает айди фильма из ссылки кинопоиска/ инициализация базы данных / сохраняет запрос пользователя в базу данных 
from storage import init_db, save_request # сохраняет запрос в базу данных 

logging.basicConfig( # задает глобальные настройки логирования 
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", #как будет выглядеть сообщение / время/имя логгера/ уровень инфо эрор/ текст 
    level=logging.INFO, #показывать инфо и выше 
)
logger = logging.getLogger(__name__)#создаем логгер для текущего файла / нейм обычно равен имени модуля если файл запускается напрямую, то нейм равно мейн 


load_dotenv() # читает .env и добавляет переменные в окружение 
BOT_TOKEN = os.getenv("BOT_TOKEN") # вытаскивает токен/ если переменной нет вернет none


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None: #асинхронная функция/ фпдейт- что пришло от тг/ служебный контекст/ типизацияфункция ничего не возвращает 
    text = (
        "Привет! Я бот, который показывает рейтинг фильма на Кинопоиске.\n\n" 
        "Пришли мне ссылку вида:\n"
        "https://www.kinopoisk.ru/film/535341/\n\n"
        "Команды:\n"
        "/start — начать\n"
        "/help — справка\n"
        "/stats — статистика запросов"
    )
    await update.message.reply_text(text) # потому что отправка сообщения асинхронная операция/ объект сообщения которое пришло/ отправить текст в тот же чат 


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None: #просто вызывает/ показывает теже инструкции/ это экономит код и дублирует текст безменя 
    await start(update, context) # 


def format_movie_message(movie: dict) -> str: # просто собирает строку/ ожидается словарь данных о фильме 
    title = movie.get("title") or "Фильм" # берет значение поключу иначе none/ если title пустой none поставиль фильм 
    year = movie.get("year") 
    rating = movie.get("rating")

    lines = [f"🎬 {title}" + (f" ({year})" if year else "")] # строка фильма год 
    if rating is not None: 
        lines.append(f"⭐ Рейтинг Кинопоиска: {rating}") # рейтинг фильма 
        if rating >= 8.0:
            lines.append("🔥 Обязателен к просмотру")
        elif rating >= 6.0:
            lines.append("👍 Крепкий фильм")
        else:
            lines.append("🤷‍♂️ На любителя")
    else:
        lines.append("Рейтинг недоступен") #рейтинг недоступен 

    return "\n".join(lines) # склеиваем список строк через переносы/ возвращаем готовый текст 


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None: # сообщение пользователя 
    message = update.message #текст сообщения 
    url = message.text.strip() # убирает пробелы по краям 

    await message.reply_text("⏳ Ищу информацию о фильме...")# быстрый ответ пользователю чтобы он видел что бот думает 

    movie_id = extract_kp_id(url) #вызываем функцию достаем айди фильма 
    if not movie_id: 
        await message.reply_text( # если айди извлечен значит ссылка не подходит / отправляем подсказку и ретерн - прекращает обработку 
            "❌ Похоже, это не ссылка на фильм Кинопоиска.\n"
            "Пришли, пожалуйста, полную ссылку вида:\n"
            "https://www.kinopoisk.ru/film/326/"
        )
        return

    movie = get_movie_info(movie_id) #
    if not movie: # если данные не пришли сообщаем об ошибке 
        await message.reply_text( #причины сеть блокировка лимиты ошибка парсинга 
            "⚠️ Не удалось получить информацию о фильме.\n"
            "Возможно, сервис временно недоступен."
        )
        return

    # сохраняем статистику
    save_request( #
        user_id=message.from_user.id,# уникальный айди пользователя 
        username=message.from_user.username,# может быть ноне 
        movie_id=movie_id, #айди фильма на кп 
        rating=movie.get("rating"), #рейтинг 
    )

    text = format_movie_message(movie) #собирает красивое сообщение 

    keyboard = [
        [
            InlineKeyboardButton( # клавиатура список рядов каждый ряд список кнопок 
                "🔗 Открыть на Кинопоиске", url=movie.get("url") # при нажатии тг откроет ссылку 
            )
        ]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard) 

    await message.reply_text(text, reply_markup=reply_markup) #отправляем екст и кнопку 


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None: # импорт внутри функции допустими 
    from storage import get_stats #делают чтобы не создавать циклические импорты/ чтобы загрузить модуль только когда нужно 

    total, top_movies = get_stats() # возвращает 
    lines = [f"Всего запросов: {total}"] # тотал всего запросов 
    if top_movies: # список популярных фильмов 
        lines.append("\nТоп фильмов по запросам:") # если топ то показываем список 
        for title, count in top_movies: # если нет дружелюбное сообщение 
            lines.append(f"• {title} — {count}")
    else:
        lines.append("Пока статистики нет — сделайте первые запросы 🙂")

    await update.message.reply_text("\n".join(lines)) #отправляем итоговый текст 


def main() -> None: # главная функция приложения собирает и запускает приложение 
    if not BOT_TOKEN: #если токена нет прекращаем работы с ошибкой 
        raise RuntimeError("BOT_TOKEN не задан в .env") # так лучше чем запускать бота пустым и ловить непонятные ошибки позжа 

    init_db() # инициализируем базу создаем таблицы/ обычно делается один раз при старте чтбы бот мог сохранить статистику 

    application = ( #
        ApplicationBuilder() # сздаем строитель 
        .token(BOT_TOKEN) #задаем токен 
        .build() #получаем объектприложения который будет принимать апдейты и вызывать хендлеры 
    )

    application.add_handler(CommandHandler("start", start))# если команда старт вызываем функцию старт 
    application.add_handler(CommandHandler("help", help_command)) #аналогично для хэлп и статус 
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link) #ловит не команды а обычный текст / сообщение содержит текст / не команда то есть начинатеся с/...  
    )

    application.run_polling() #запуск поллинг режима бот сам регулярно спрашивает сервер тг есть ли новые сообщения/ альтернатива webhook  но проще 


if __name__ == "__main__": #нейм специальная переменная питон/ если нейм не запускается напрямую то нейм = мейн/ если импортируется как модуль нейм обычно нет будет нейм эрор при запуске 
    main()
