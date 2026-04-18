
Сайт для управления каталогом тортов и заказами 

## Роли

| Гость | Просмотр каталога |
| Клиент | Каталог с фильтрами/поиском + свои заказы |
| Менеджер | Все заказы, смена статусов |
| Администратор | Полный CRUD товаров, заказов, пользователей |

## Запуск

```bash
cd project
pip install -r requirements.txt

# Создать БД
внутри postgres
createdb cake_shop

# Применить миграции и импортировать данные
python manage.py migrate
python manage.py import_data

python manage.py runserver
```

`http://127.0.0.1:8000`

аккаунт постгрес - postgres 1234