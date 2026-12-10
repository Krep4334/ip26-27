import argparse
from contextlib import closing
import json
import sqlite3
import sys

STATUSES = ("reserved", "issued", "cancelled", "returned")


def initialize(db):
    db.executescript("""
        CREATE TABLE IF NOT EXISTS students (id INTEGER PRIMARY KEY CHECK (id > 0));
        CREATE TABLE IF NOT EXISTS equipment (id INTEGER PRIMARY KEY, name TEXT NOT NULL);
        INSERT OR IGNORE INTO equipment VALUES
            (1, 'Проектор'), (2, 'Микрофон'), (3, 'Ноутбук');
    """)
    columns = {row[1] for row in db.execute("PRAGMA table_info(bookings)")}
    if not columns:
        db.executescript(f"""
            CREATE TABLE bookings (
                id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(id),
                equipment_id INTEGER NOT NULL REFERENCES equipment(id),
                status TEXT NOT NULL CHECK (status IN ({", ".join(repr(item) for item in STATUSES)}))
            );
            CREATE UNIQUE INDEX one_active_booking ON bookings(equipment_id)
                WHERE status IN ('reserved', 'issued');
        """)
        return
    if "status" not in columns:
        db.executescript("""
            CREATE TABLE bookings_next (
                id INTEGER PRIMARY KEY,
                student_id INTEGER NOT NULL REFERENCES students(id),
                equipment_id INTEGER NOT NULL REFERENCES equipment(id),
                status TEXT NOT NULL CHECK (status IN ('reserved', 'issued', 'cancelled', 'returned'))
            );
            INSERT INTO bookings_next (id, student_id, equipment_id, status)
                SELECT id, student_id, equipment_id, 'reserved' FROM bookings;
            DROP TABLE bookings;
            ALTER TABLE bookings_next RENAME TO bookings;
            CREATE UNIQUE INDEX one_active_booking ON bookings(equipment_id)
                WHERE status IN ('reserved', 'issued');
        """)
        return
    db.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS one_active_booking ON bookings(equipment_id)
        WHERE status IN ('reserved', 'issued')
    """)


def positive_id(value):
    try:
        number = int(value)
    except ValueError:
        number = 0
    if not 0 < number <= 2**63 - 1:
        raise argparse.ArgumentTypeError("ожидается целое число от 1 до 9223372036854775807")
    return number


def parse_args():
    cli = argparse.ArgumentParser(description="Бронирование учебного оборудования")
    cli.add_argument("--db", default="equipment.sqlite3", help="Путь к базе SQLite")
    commands = cli.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog", help="Показать каталог")
    book = commands.add_parser("book", help="Забронировать оборудование")
    book.add_argument("--student", required=True, type=positive_id)
    book.add_argument("--equipment", required=True, type=positive_id)
    mine = commands.add_parser("my-bookings", help="Показать брони студента")
    mine.add_argument("--student", required=True, type=positive_id)
    cancel = commands.add_parser("cancel", help="Отменить свою бронь до выдачи")
    cancel.add_argument("--student", required=True, type=positive_id)
    cancel.add_argument("--booking", required=True, type=positive_id)
    commands.add_parser("bookings", help="Показать брони всех студентов")
    issue = commands.add_parser("issue", help="Зафиксировать выдачу по брони")
    issue.add_argument("--booking", required=True, type=positive_id)
    returned = commands.add_parser("return", help="Зафиксировать возврат по брони")
    returned.add_argument("--booking", required=True, type=positive_id)
    return cli.parse_args()


def booking_payload(row, status):
    return {
        "id": row["id"],
        "student_id": row["student_id"],
        "equipment_id": row["equipment_id"],
        "status": status,
    }


def reserve(db, student_id, equipment_id):
    db.execute("BEGIN IMMEDIATE")
    if db.execute("SELECT 1 FROM equipment WHERE id = ?", (equipment_id,)).fetchone() is None:
        return {"error": "equipment_not_found"}, 3
    if db.execute(
        "SELECT 1 FROM bookings WHERE equipment_id = ? AND status IN ('reserved', 'issued')",
        (equipment_id,),
    ).fetchone():
        return {"error": "equipment_unavailable"}, 4
    db.execute("INSERT OR IGNORE INTO students VALUES (?)", (student_id,))
    cursor = db.execute(
        "INSERT INTO bookings (student_id, equipment_id, status) VALUES (?, ?, 'reserved')",
        (student_id, equipment_id),
    )
    return {
        "id": cursor.lastrowid,
        "student_id": student_id,
        "equipment_id": equipment_id,
        "status": "reserved",
    }, 0


def set_status(db, booking_id, expected, new_status, student_id=None):
    db.execute("BEGIN IMMEDIATE")
    row = db.execute(
        "SELECT id, student_id, equipment_id, status FROM bookings WHERE id = ?",
        (booking_id,),
    ).fetchone()
    if row is None or (student_id is not None and row["student_id"] != student_id):
        return {"error": "booking_not_found"}, 6
    if row["status"] != expected:
        return {"error": "invalid_booking_status"}, 7
    db.execute("UPDATE bookings SET status = ? WHERE id = ?", (new_status, booking_id))
    return booking_payload(row, new_status), 0


def execute(db, args):
    if args.command == "catalog":
        rows = db.execute("""
            SELECT e.id, e.name, NOT EXISTS (
                SELECT 1 FROM bookings b
                WHERE b.equipment_id = e.id AND b.status IN ('reserved', 'issued')
            ) AS available
            FROM equipment e
            ORDER BY e.id
        """)
        return [dict(row, available=bool(row["available"])) for row in rows], 0
    if args.command == "my-bookings":
        rows = db.execute("""
            SELECT id, student_id, equipment_id, status
            FROM bookings WHERE student_id = ? ORDER BY id
        """, (args.student,))
        return [dict(row) for row in rows], 0
    if args.command == "bookings":
        rows = db.execute("""
            SELECT id, student_id, equipment_id, status
            FROM bookings ORDER BY id
        """)
        return [dict(row) for row in rows], 0
    if args.command == "cancel":
        return set_status(db, args.booking, "reserved", "cancelled", args.student)
    if args.command == "issue":
        return set_status(db, args.booking, "reserved", "issued")
    if args.command == "return":
        return set_status(db, args.booking, "issued", "returned")
    return reserve(db, args.student, args.equipment)


def main():
    args = parse_args()
    try:
        with closing(sqlite3.connect(args.db)) as db, db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            initialize(db)
            payload, status = execute(db, args)
    except sqlite3.Error:
        payload, status = {"error": "database_error"}, 5
    stream = sys.stdout if status == 0 else sys.stderr
    stream.buffer.write((json.dumps(payload, ensure_ascii=False) + "\n").encode("utf-8"))
    return status


if __name__ == "__main__":
    sys.exit(main())
