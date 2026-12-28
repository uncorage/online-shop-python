# Точка

Магазин на Flask и PostgreSQL. Каталог, корзина, оформление заказов, админка товаров и объявлений, еженедельные резервные копии.

## Запуск через Docker Compose

Установите Docker с Compose. В папке проекта скопируйте пример настроек:

```bash
cp .env.example .env
```

Откройте `.env` и замените значения `SECRET_KEY`, `ADMIN_PASSWORD` и `PGPASSWORD` своими. Случайное значение для `SECRET_KEY` можно получить командой `python3 -c 'import secrets; print(secrets.token_hex(32))'`.

```bash
docker compose up -d --build
docker compose exec shop flask --app app seed-db
```

Вторая команда добавляет демонстрационные товары и слайд. Выполните её один раз при первом запуске. Магазин открывается на порту 8000, админка находится по адресу `/admin`. Вход по паролю `ADMIN_PASSWORD` из файла `.env`.

В админке можно добавлять, менять и удалять товары и слайды, загружать изображения до 5 МБ, менять порядок и видимость слайдов. Объявления отображаются в начале главной страницы. Там же видны последние 100 заказов.

## PostgreSQL

Compose запускает PostgreSQL с параметрами `PGDATABASE`, `PGUSER` и `PGPASSWORD` из `.env`. Данные базы находятся в томе `postgres-data`, изображения в `shop-data`. При запуске приложения таблицы создаются автоматически. Для подключения к существующей базе вне Compose можно задать `DATABASE_URL` с адресом PostgreSQL.

## Резервные копии

Сервис `backup` делает первый дамп при запуске, затем каждые 7 суток после успешного дампа. Он проверяет срок раз в час и повторяет попытку после ошибки. Файлы формата PostgreSQL custom сохраняются в томе `backup-data`. Копии автоматически не удаляются. Следите за свободным местом.

```bash
docker compose logs backup
docker compose exec backup ls -lh /backups
```

Чтобы скопировать конкретный дамп на хост, подставьте имя из списка:

```bash
docker compose cp backup:/backups/ИМЯ.dump ./ИМЯ.dump
```

Для восстановления используйте `pg_restore` в отдельную подготовленную базу. Дампы лежат на том же сервере, поэтому дополнительно копируйте их на другой носитель или в другое хранилище. Фотографии в дамп базы не входят, сохраните том `shop-data` отдельно.

## Обновление и остановка

```bash
git pull
docker compose up -d --build
docker compose logs -f shop
docker compose down
```

Обычная остановка сохраняет тома. Для публичного домена настройте HTTPS через серверный прокси.

## Перенос заказов из старой версии

Если использовалась SQLite, сохраните старый `shop.sqlite3` перед обновлением. Скопируйте файл в контейнер и импортируйте заказы:

```bash
docker compose cp ./shop.sqlite3 shop:/tmp/legacy.sqlite3
docker compose exec shop flask --app app import-sqlite /tmp/legacy.sqlite3
```

Повторный импорт пропускает уже перенесённые номера заказов. Старые товары были в коде, для них доступны демонстрационные записи через `seed-db`.

## Локальная разработка

Нужны Python 3.12+ и PostgreSQL. Задайте `DATABASE_URL`, `SECRET_KEY` и `ADMIN_PASSWORD` в `.env`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
flask --app app init-db
flask --app app seed-db
flask --app app run
```

Тесты используют временную SQLite в памяти и не меняют PostgreSQL:

```bash
python -m unittest discover -s tests -v
```
