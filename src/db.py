import psycopg2
from psycopg2 import Error

def get_connection():
    """Создаёт и возвращает подключение к базе данных."""
    try:
        conn = psycopg2.connect(
            dbname="flora_db",
            user="flora_app",       # Используем роль с ограниченными правами
            password="app_pass",
            host="localhost",
            port="5432"
        )
        return conn
    except Error as e:
        print(f"Ошибка подключения к БД: {e}")
        return None