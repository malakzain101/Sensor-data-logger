# Sensor Data Logger

Logs readings from a **simulated** temperature sensor into SQLite. Python 3.8+, no extra packages.

## Run

```bash
python sensor_logger.py log --interval 2 --count 10   # --count 0 = until Ctrl+C
python sensor_logger.py view --limit 20
python sensor_logger.py export --out readings.csv
```

## Requirements

| Requirement | Implementation |
|---|---|
| Defined sampling interval | `--interval` option, drift-free schedule in `log()` |
| Accurate timestamp | UTC ISO 8601 with milliseconds in `record()`, from the system clock |
| Invalid values handled | `validate()` flags missing, non-numeric, NaN/inf and values outside -40..85 °C; read errors are caught |
| View / export | `view` and `export` (CSV) commands |

To use real hardware, replace `read_sensor()`.
