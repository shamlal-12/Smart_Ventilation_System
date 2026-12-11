"""Plot temperature and fan response from the CSV log."""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

def create_plot(csv_path: Path, output_path: Path):
    if not csv_path.exists():
        print(f"No data file found at: {csv_path}")
        return
    data = pd.read_csv(csv_path)
    if data.empty:
        print("The data file is empty.")
        return

    x = range(len(data))
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.plot(x, data["temperature_c"], marker="o", label="Temperature (°C)")
    ax1.set_xlabel("Reading number")
    ax1.set_ylabel("Temperature (°C)")
    ax1.grid(True)

    ax2 = ax1.twinx()
    ax2.step(x, data["fan_pwm"], where="mid", label="Fan PWM")
    ax2.set_ylabel("Fan PWM (0–255)")

    plt.title("Smart Ventilation: Temperature and Fan Response")
    fig.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    plt.close(fig)
    print(f"Plot saved to: {output_path}")
