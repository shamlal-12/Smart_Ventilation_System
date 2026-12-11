"""Plot temperature and fan response from the CSV log."""

from pathlib import Path
import pandas as pd
from matplotlib.figure import Figure

def build_plot_figure(csv_path: Path) -> Figure | None:
    """Build a Matplotlib figure of temperature and fan PWM from a CSV log."""
    if not csv_path.exists():
        print(f"No data file found at: {csv_path}")
        return None
    data = pd.read_csv(csv_path)
    if data.empty:
        print("The data file is empty.")
        return None

    x = range(len(data))
    fig = Figure(figsize=(10, 5))
    ax1 = fig.add_subplot(111)
    line1 = ax1.plot(x, data["temperature_c"], marker="o", color="#2563eb", label="Temperature (°C)")
    ax1.set_xlabel("Reading number")
    ax1.set_ylabel("Temperature (°C)", color="#2563eb")
    ax1.tick_params(axis="y", labelcolor="#2563eb")
    ax1.grid(True, alpha=0.3)

    ax2 = ax1.twinx()
    line2 = ax2.step(x, data["fan_pwm"], where="mid", color="#ea580c", linewidth=2, label="Fan PWM")
    ax2.set_ylabel("Fan PWM (0–255)", color="#ea580c")
    ax2.tick_params(axis="y", labelcolor="#ea580c")
    ax2.set_ylim(-10, 270)

    lines = line1 + line2
    labels = [line.get_label() for line in lines]
    ax1.legend(lines, labels, loc="upper left")

    ax1.set_title("Smart Ventilation: Temperature and Fan Response")
    fig.tight_layout()
    return fig

def create_plot(csv_path: Path, output_path: Path):
    fig = build_plot_figure(csv_path)
    if fig is None:
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path, dpi=150)
    print(f"Plot saved to: {output_path}")
