# Точка

Простой магазин на Flask и SQLite. Есть каталог с фильтрами, корзина и оформление заказа с сохранением имени, телефона и состава заказа в базе.

## Локальный запуск

Нужен Python 3.12 или новее.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
flask --app app run
```

Откройте http://127.0.0.1:5000. База создаётся при первом заказе в `instance/shop.sqlite3`.

## Запуск на сервере через Docker

Установите Docker с Compose и скопируйте проект на сервер. В каталоге проекта выполните

```bash
printf 'SECRET_KEY=%s\n' "$(python3 -c 'import secrets; print(secrets.token_hex(32))')" > .env
docker compose up -d --build
docker compose logs -f
```

Магазин доступен на порту 8000. Данные сохраняются в томе `shop-data`. Для обновления выполните `git pull` и `docker compose up -d --build`. Для публичного домена настройте HTTPS через ваш серверный прокси.

## Запуск без Docker

```bash
export SECRET_KEY="ваше-постоянное-случайное-значение"
export DATABASE="/путь/к/данным/shop.sqlite3"
gunicorn --bind 0.0.0.0:8000 --workers 2 app:app
```

## Заказы и товары

Товары редактируются в списке `PRODUCTS` в `app.py`. Заказы хранятся в таблице `orders` SQLite. Просмотреть их можно через SQLite:

```bash
sqlite3 instance/shop.sqlite3 'SELECT id, name, phone, total, created_at FROM orders;'
```

В Docker база находится в `/data/shop.sqlite3` внутри контейнера. Для просмотра без установки SQLite CLI на сервере:

```bash
docker compose exec shop python -c 'import sqlite3; c=sqlite3.connect("/data/shop.sqlite3"); print(*c.execute("SELECT id, name, phone, total, created_at FROM orders"), sep="\n")'
```

Оплата и доставка обрабатываются вручную. Перед запуском реального магазина добавьте необходимые вам условия продажи и обработки персональных данных, резервное копирование и способ обработки заказов.

## Тесты

```bash
python -m unittest discover -s tests -v
```
