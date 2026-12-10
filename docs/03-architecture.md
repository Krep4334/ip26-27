# Архитектура отмены

Запрос CR-1 проходит через CLI в `src/equipment/__main__.py` и таблицу `bookings`.

```mermaid
flowchart LR
  student["Студент"] --> cli["parse_args / execute"]
  cli --> cancel["set_status: reserved в cancelled"]
  cli --> catalog["catalog"]
  cancel --> bookings["SQLite bookings"]
  catalog --> bookings
```

Меняются `parse_args`, `execute`, `set_status`, `initialize` и запросы каталога, бронирования и `my-bookings` в том же файле. Отдельного модуля хранения нет. Выдача и возврат на схеме не показаны: их команд пока нет, но колонка `status` уже принимает эти значения.
