
import sqlite3 # Я использую секьюрити патамушта для учебного проекта в Telegram бота она просто и не требует отдельного сервера
from pathlib import Path 
from typing import Tuple, List

DB_PATH = Path("history.db") # база данных хранится в файле history. DB файл создается автоматически при первом подключении


def get_connection():# создает и возвращается объединение с БД если файл БД нет Securit создаст его автоматически
    return sqlite3.connect(DB_PATH) # Я вынесла подключение к базе отдельную функцию чтобы централизовать работу с БД


def init_db() -> None:  # функция вызывается один раз представьте бота создает таблицу если её ещё нет
    conn = get_connection()# соединяется с БД 
    cur = conn.cursor() #объект для выполнения SQL запросов
    cur.execute( 
        """CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            movie_id TEXT,
            rating REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )"""
    )
    conn.commit() # сохраняем изменения
    conn.close() # закрываем соединение Я всегда закрываю соединение с БД чтобы избежать утечек ресурсов


def save_request(user_id: int, username: str, movie_id: str, rating: float) -> None: # сохраняет один запрос типа явно указано
    conn = get_connection() # новое соединение SQLite нормальной работы с частными короткими соединениями
    cur = conn.cursor() # это параметризованных запрос защищает от SQL инъекций SQLite сам корректно подставляет значения
    cur.execute(
        """INSERT INTO requests(user_id, username, movie_id, rating)
        VALUES (?, ?, ?, ?)""", # Я использую параметре рованные SQL запросы для безопасности
        (user_id, username, movie_id, rating),
    )
    conn.commit()
    conn.close()


def get_stats() -> Tuple[int, List[tuple]]: # INT общее количество запросов лист чью пол топ фильмов 
    conn = get_connection() #
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM requests")
    total = cur.fetchone()[0] or 0

    cur.execute( # группа Moved группируем по фильмам аккаунт несколько раз запрашивали ордер by с Desk по убыванию лимит пять топ пять
        """SELECT movie_id, COUNT(*) AS c
        FROM requests
        GROUP BY movie_id
        ORDER BY c DESC
        LIMIT 5"""
    )
    rows = cur.fetchall() # список кортежей MVI IDкаунт закрываем БД
    conn.close() #закрываем БД

    # movie_id -> title lookup is not stored; just show id and count
    top = [(f"ID {mid}", cnt) for (mid, cnt) in rows]# превращаем данные в удобный формат название фильмов не храним показываемой ID
    return total, top # Я сознательно не храню название фильмов в базе чтобы избежать дублирование данных
