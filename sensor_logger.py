#!/usr/bin/env python3
"""Sensor Data Logger (simulated temperature sensor, standard library only).

  python sensor_logger.py log --interval 2 --count 10
  python sensor_logger.py view --limit 20
  python sensor_logger.py export --out readings.csv
"""
import argparse
import csv
import math
import random
import sqlite3
import time
from datetime import datetime, timezone

MIN_C, MAX_C = -40.0, 85.0  # valid sensor range


def read_sensor():
    """Simulated sensor. Replace this function to use real hardware.
    About 20% of reads are faulty on purpose, to exercise validation."""
    if random.random() < 0.2:
        return random.choice([None, "ERR", float("nan"), -999.0, 150.0])
    return round(random.uniform(18.0, 35.0), 2)


def validate(raw):
    """Return (value, status). Invalid readings get value None."""
    if raw is None:
        return None, "missing"
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return None, "not_numeric"
    if not math.isfinite(value):
        return None, "not_finite"
    if not MIN_C <= value <= MAX_C:
        return None, "out_of_range"
    return value, "ok"


def connect(path):
    db = sqlite3.connect(path)
    db.execute(
        "CREATE TABLE IF NOT EXISTS readings ("
        "id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, "
        "value REAL, raw TEXT, status TEXT NOT NULL)"
    )
    return db


def record(db, sensor=read_sensor):
    """Take one reading, validate it and store it."""
    try:
        raw = sensor()
        timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        value, status = validate(raw)
    except Exception as error:  # a sensor failure must not stop logging
        raw = str(error)
        timestamp = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
        value, status = None, "read_error"
    with db:
        db.execute(
            "INSERT INTO readings (timestamp, value, raw, status) VALUES (?,?,?,?)",
            (timestamp, value, repr(raw), status),
        )
    return timestamp, value, status


def log(db, interval, count):
    """Sample every `interval` seconds; count=0 runs until Ctrl+C."""
    next_time = time.monotonic()
    taken = 0
    try:
        while count == 0 or taken < count:
            timestamp, value, status = record(db)
            print(timestamp, value, status, flush=True)
            taken += 1
            if count == 0 or taken < count:
                next_time += interval  # fixed schedule, avoids drift
                time.sleep(max(0.0, next_time - time.monotonic()))
    except KeyboardInterrupt:
        print("\nStopped.")


def view(db, limit):
    rows = db.execute(
        "SELECT id, timestamp, value, status FROM readings ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    print(f"{'ID':<5}{'Timestamp (UTC)':<32}{'Value':<8}Status")
    for row_id, timestamp, value, status in reversed(rows):
        shown = "-" if value is None else f"{value:.2f}"
        print(f"{row_id:<5}{timestamp:<32}{shown:<8}{status}")


def export(db, path):
    cursor = db.execute("SELECT id, timestamp, value, raw, status FROM readings ORDER BY id")
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([column[0] for column in cursor.description])
        writer.writerows(cursor)
    print(f"Exported to {path}")


def positive(text):
    number = float(text)
    if not (math.isfinite(number) and number > 0):
        raise argparse.ArgumentTypeError("interval must be a positive number")
    return number


def main():
    parser = argparse.ArgumentParser(description="Sensor Data Logger")
    parser.add_argument("--db", default="readings.db")
    commands = parser.add_subparsers(dest="command", required=True)
    log_cmd = commands.add_parser("log")
    log_cmd.add_argument("--interval", type=positive, default=2.0)
    log_cmd.add_argument("--count", type=int, default=0)
    view_cmd = commands.add_parser("view")
    view_cmd.add_argument("--limit", type=int, default=20)
    export_cmd = commands.add_parser("export")
    export_cmd.add_argument("--out", default="readings.csv")
    args = parser.parse_args()

    db = connect(args.db)
    if args.command == "log":
        log(db, args.interval, args.count)
    elif args.command == "view":
        view(db, args.limit)
    else:
        export(db, args.out)
    db.close()


if __name__ == "__main__":
    main()
