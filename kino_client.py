
import os import os import os # ос нужен для работы с переменными окружения/ исп для подключения апи ключа 
import re # модул регулярных выражений/ исп для извлечения айди фильма из  url 
from typing import Optional, Dict, Any #тайпинг оператионал значение типа Т или none, дикт словарь с ключали стр и любыми значениями 

import requests #библиотка для http-запросов/ используется для обращения в апи кинопоиск дев 
from dotenv import load_dotenv #загружает переменные из файла .енв в окружение 

load_dotenv() # читает файл .env 
API_KEY = os.getenv("KP_API_KEY")  # ключ доступа к апи кинопоиск 

HEADERS = {"X-API-KEY": API_KEY} # заголовки запросов 
BASE_URL = "https://api.kinopoisk.dev/v1.4/movie" # адрес апи 


def extract_kp_id(url: str) -> Optional[str]: # возвращает стр фильма или ноне если айди не найден 
    """Извлекает ID фильма из ссылки Кинопоиска."""
    m = re.search(r"/(film|series)/(\d+)", url) # дикстринг описание функции/ важно для защиты документа/ film series- тип контента/ d+ одна или более цифр 
    return m.group(2) if m else None # group(2) id фильма 


def get_movie_info(movie_id: str) -> Optional[Dict[str, Any]]:# принимает муви айди возвращает словать с данными или ноне если ошибка 
    """Берём данные по фильму через kinopoisk.dev по ID.""" # описани еназначения функции 
    if not API_KEY: # если ключ отсутсвует запрос невозможен 
        return None

    try:
        resp = requests.get(f"{BASE_URL}/{movie_id}", headers=HEADERS, timeout=10) #получаем запрос к апи/ хэдерс передаем апи ключ/ таймаут защита от зависаний 
    except requests.RequestException: #ловим любые сетевые ошибки/ нет инета таймаут 
        return None # вместо паления выводим ноне 

    if resp.status_code != 200: #200- окб любая другая (401/404/500)- считаем ошибкой 
        return None

    data = resp.json() #преобразуем джесон ответ апи в пайтон словарь 

    title = ( 
        data.get("name") #основное название 
        or data.get("alternativeName")# альтернативное 
        or f"Фильм {movie_id}" #фильм 
    )
    year = data.get("year") #год выпуска 

    rating_block = data.get("rating") or {} #вложенный обьект/ если нет исп пустой словарь 
    rating = rating_block.get("kp") or rating_block.get("imdb") # рейтинг кп
    if rating is None: # если нет рейтинга не интерен для бота 
        return None

    try:
        rating_value = float(rating)  
    except (TypeError, ValueError): #если не число/ если строка не парсится 
        return None

    return {
        "title": title, # формируем единый формат данных 
        "year": year,  #
        "rating": rating_value, #
        "url": f"https://www.kinopoisk.ru/film/{movie_id}/",
    }
