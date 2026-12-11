# Учебный прокат

Локальное приложение для бронирования учебного оборудования.

## Запуск

Требуется Python 3.13.5. Из корня проекта на новой базе выполните:

```sh
python -m pip install -r requirements.txt
python -m src.equipment --db demo.sqlite3 catalog
python -m src.equipment --db demo.sqlite3 book --student 7 --equipment 1
python -m src.equipment --db demo.sqlite3 my-bookings --student 7
```

Каталог показывает проектор, микрофон и ноутбук. Бронирование возвращает бронь № 1 со статусом `reserved`, а последняя команда показывает её для студента 7.

Для контейнера нужен Docker с Compose. Секретов нет: база лежит в томе `rental-data`.

Автотесты. Команда завершается сама. Успех — код 0 и строка `Ran 9 tests` с `OK`.

```sh
docker compose run --build --rm -T tests
```

Штатный запуск. Успех — JSON каталога из трёх устройств с `available: true`.

```sh
docker compose run --build --rm app catalog
```

Ожидаемый stdout на пустом томе:

```json
[{"id": 1, "name": "Проектор", "available": true}, {"id": 2, "name": "Микрофон", "available": true}, {"id": 3, "name": "Ноутбук", "available": true}]
```

Дальше тем же образом: `book --student 7 --equipment 1`, `my-bookings --student 7`, `cancel --student 7 --booking 1`, `bookings`, `issue --booking 1`, `return --booking 1`. Остановка и очистка демонстрационной базы: `docker compose down -v`. Подробности — в [docs/05-deployment.md](docs/05-deployment.md).

15.11.2026 проверку повторили в чистом контейнере Debian GNU/Linux 12 с Python 3.13.5. Каталог, бронирование и просмотр брони прошли успешно.

[Паспорт проекта](docs/00-project.md)

15.11.2026 команды проверили на Windows с Python 3.13.5 и новым файлом SQLite.

## Статус требований

| № | Функция или ограничение | Приоритет | Состояние |
|---|---|---|---|
| FR-1 | Студент может просматривать каталог оборудования и видеть доступность | Обязательно | Есть |
| FR-2 | Студент может бронировать доступное оборудование | Обязательно | Есть |
| FR-3 | Студент может просматривать свои брони по идентификатору студента | Обязательно | Есть |
| FR-4 | Студент может отменять свою бронь до выдачи | Обязательно | Есть |
| FR-5 | Ответственный может просматривать список броней всех студентов | Обязательно | Есть |
| FR-6 | Ответственный может фиксировать выдачу и возврат оборудования по брони | Обязательно | Есть |
| NFR-1 | Python 3.13.5, без сторонних библиотек | Обязательно | Есть |
| NFR-2 | Хранение между запусками в SQLite | Обязательно | Есть |
| NFR-3 | Одна активная бронь на устройство | Обязательно | Есть для статусов reserved и issued |

[Спецификация требований и диаграммы](docs/01-requirements.md)

Лабораторная 5, вариант 1А. Обязательный сценарий US-4 был не завершён. Запрос [CR-1](docs/issues/CR-1.md) уточняет отмену: история брони сохраняется, устройство освобождается. Разбор — в [docs/02-validation.md](docs/02-validation.md), схема — в [docs/03-architecture.md](docs/03-architecture.md), протокол — в [docs/04-testing.md](docs/04-testing.md). Реализация — команда `cancel` в [src/equipment/__main__.py](src/equipment/__main__.py), тесты — [tests/test_cancel.py](tests/test_cancel.py). Сдача зафиксирована тегом `lab-5`.

## Автоматические проверки

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Тесты T-1 и T-2 проверяют успех и отказ из [контракта бронирования](docs/interface-contract.md) на временных базах; отдельно проверяется код 3 для неизвестного устройства. T-3 и T-4 проверяют отмену, T-5 — общий список, T-6 и T-7 — выдачу и возврат. Таблица обязательных требований — в [docs/04-testing.md](docs/04-testing.md).

GitHub Actions при открытии PR в `main` запускает тесты той же командой Compose и отдельно проверяет запуск каталога.

[Workflow Project checks](.github/workflows/checks.yml)
