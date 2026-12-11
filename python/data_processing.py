"""Telemetry parsing and CSV logging."""

from pathlib import Path
import csv
from datetime import datetime

def parse_telemetry_line(line: str):
    """Parse Arduino CSV: millis,temp_c,button_pressed."""
    parts = line.strip().split(",")
    if len(parts) != 3:
        return None
    try:
        return {
            "arduino_millis": int(parts[0]),
            "temperature_c": float(parts[1]),
            "button_pressed": bool(int(parts[2])),
            "received_at": datetime.now().isoformat(timespec="seconds"),
        }
    except ValueError:
        return None

def append_record(csv_path: Path, record: dict, fusion_result):
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = csv_path.exists()
    row = {
        **record,
        "fan_pwm": fusion_result.fan_pwm,
        "fan_level": fusion_result.fan_level,
        "decision_reason": fusion_result.reason,
    }
    with csv_path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(row.keys()))
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
