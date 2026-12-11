"""Run the Smart Ventilation Python pipeline.

From the project root:
  python python/main.py --mode simulate --seconds 30
  python python/main.py --mode serial --port COM3 --seconds 60
"""

import argparse
import random
import sys
import time
from pathlib import Path

from data_processing import append_record, parse_telemetry_line
from sensor_fusion import decide_fan
from visualization import create_plot

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
CSV_PATH = DATA_DIR / "sensor_log.csv"
PLOT_PATH = DATA_DIR / "ventilation_plot.png"

def run_simulation(seconds: int, interval: float):
    """Generate demonstration readings without an Arduino COM port."""
    print("LOCAL DEMONSTRATION mode: no Arduino COM port required.")
    start = time.monotonic()
    reading_number = 0
    sample_temperatures = [23.5, 26.5, 31.5, 36.5]

    while time.monotonic() - start < seconds:
        reading_number += 1
        temperature = sample_temperatures[(reading_number - 1) % len(sample_temperatures)]
        temperature += random.uniform(-0.4, 0.4)
        button_pressed = reading_number % 5 != 0

        record = {
            "arduino_millis": int(reading_number * interval * 1000),
            "temperature_c": temperature,
            "button_pressed": button_pressed,
            "received_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        result = decide_fan(temperature, button_pressed)
        append_record(CSV_PATH, record, result)

        print(
            f"Temperature: {temperature:.2f} C | "
            f"Button: {'PRESSED' if button_pressed else 'RELEASED'} | "
            f"Fan: {result.fan_level} ({result.fan_pwm})"
        )
        time.sleep(interval)

def run_serial(port: str, baud: int, seconds: int):
    """Read a physical Arduino and send fan PWM commands over USB serial."""
    try:
        import serial
    except ImportError:
        print("pyserial is missing. Run: python -m pip install pyserial")
        sys.exit(1)

    print(f"Connecting to {port} at {baud} baud...")
    print("Close Arduino IDE Serial Monitor before running this program.")
    try:
        with serial.Serial(port, baud, timeout=2) as connection:
            time.sleep(2)
            start = time.monotonic()
            while time.monotonic() - start < seconds:
                line = connection.readline().decode("utf-8", errors="ignore")
                record = parse_telemetry_line(line)
                if record is None:
                    continue
                result = decide_fan(record["temperature_c"], record["button_pressed"])
                connection.write(f"FAN,{result.fan_pwm}\n".encode("utf-8"))
                append_record(CSV_PATH, record, result)
                print(
                    f"Temperature: {record['temperature_c']:.2f} C | "
                    f"Button: {'PRESSED' if record['button_pressed'] else 'RELEASED'} | "
                    f"Fan: {result.fan_level} ({result.fan_pwm})"
                )
    except Exception as error:
        print(f"Serial connection error: {error}")
        print("Check COM port, USB cable, baud rate, and whether another app is using the port.")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(description="Smart Ventilation System")
    parser.add_argument("--mode", choices=["simulate", "serial"], default="simulate")
    parser.add_argument("--seconds", type=int, default=30)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--port", default="COM3")
    parser.add_argument("--baud", type=int, default=9600)
    args = parser.parse_args()

    if CSV_PATH.exists():
        CSV_PATH.unlink()

    if args.mode == "simulate":
        run_simulation(max(args.seconds, 1), max(args.interval, 0.1))
    else:
        run_serial(args.port, args.baud, max(args.seconds, 1))

    create_plot(CSV_PATH, PLOT_PATH)
    print(f"CSV log saved to: {CSV_PATH}")

if __name__ == "__main__":
    main()
