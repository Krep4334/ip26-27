# Выпуск

Отдельных секретов нет. Штатный контейнер пишет SQLite в том `rental-data`, файл внутри контейнера — `/data/equipment.sqlite3`. Образ собирается из `python:3.13.5-slim`, сторонние пакеты не ставятся.

## Демонстрационные данные

```sh
docker compose down -v
docker compose run --build --rm app catalog
docker compose run --rm app book --student 7 --equipment 1
docker compose run --rm app book --student 8 --equipment 2
docker compose run --rm app bookings
docker compose run --rm app issue --booking 1
docker compose run --rm app return --booking 1
docker compose run --rm app catalog
```

Первый каталог содержит три устройства с `available: true`. `bookings` показывает бронь № 1 студента 7 и бронь № 2 студента 8. После `return` проектор снова доступен. Отмена до выдачи: `docker compose run --rm app cancel --student 7 --booking 1`.

## Остановка

```sh
docker compose down
```

Команда останавливает контейнеры и не удаляет том. Вместе с демонстрационной базой: `docker compose down -v`.

## Чистая копия

```sh
git clone <адрес репозитория> rental-release
cd rental-release
git switch --detach refs/tags/lab-6
docker compose run --build --rm -T tests
docker compose run --build --rm app catalog
```

Идентификатор выпуска — коммит тега `lab-6`: `git rev-parse refs/tags/lab-6`. Имя `lab-6` есть и у ветки, поэтому в команде указан полный ref тега.
