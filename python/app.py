"""Gradio web interface for the Smart Ventilation System.

Run from the project root:
    python python/app.py
"""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

import gradio as gr
import pandas as pd

PYTHON_DIR = Path(__file__).resolve().parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from data_processing import append_record, parse_telemetry_line
from sensor_fusion import FusionResult, decide_fan
from visualization import build_plot_figure

PROJECT_ROOT = PYTHON_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"
CSV_PATH = DATA_DIR / "sensor_log.csv"
PLOT_PATH = DATA_DIR / "ventilation_plot.png"

CSV_COLUMNS = [
    "arduino_millis",
    "temperature_c",
    "button_pressed",
    "received_at",
    "fan_pwm",
    "fan_level",
    "decision_reason",
]

LEVEL_COLORS = {
    "OFF": ("#64748b", "#f1f5f9"),
    "LOW": ("#0284c7", "#e0f2fe"),
    "MEDIUM": ("#d97706", "#fef3c7"),
    "HIGH": ("#dc2626", "#fee2e2"),
}

APP_CSS = """
.status-card {
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 16px 20px;
    background: #ffffff;
}
.status-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
}
.level-badge {
    font-weight: 700;
    font-size: 0.95rem;
    padding: 4px 12px;
    border-radius: 999px;
}
.pwm-bar-bg {
    width: 100%;
    height: 12px;
    background: #e2e8f0;
    border-radius: 999px;
    overflow: hidden;
    margin: 10px 0 12px;
}
.pwm-bar-fill {
    height: 100%;
    border-radius: 999px;
    transition: width 0.2s ease;
}
.status-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 10px;
    font-size: 0.92rem;
}
.metric-box {
    background: #f8fafc;
    border-radius: 8px;
    padding: 8px 10px;
}
.metric-label {
    font-size: 0.78rem;
    color: #64748b;
}
.metric-value {
    font-weight: 600;
    color: #0f172a;
}
"""


def _load_csv_dataframe() -> pd.DataFrame:
    """Load the telemetry CSV as a DataFrame, or return an empty table."""
    if not CSV_PATH.exists():
        return pd.DataFrame(columns=CSV_COLUMNS)
    df = pd.read_csv(CSV_PATH)
    return df if not df.empty else pd.DataFrame(columns=CSV_COLUMNS)


def _refresh_dashboard_artifacts():
    """Build the latest figure, save PNG to disk, and return (figure, dataframe)."""
    fig = build_plot_figure(CSV_PATH)
    if fig is not None:
        PLOT_PATH.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(PLOT_PATH, dpi=150)
    return fig, _load_csv_dataframe()


def _render_status_html(temperature_c: float, button_pressed: bool, result: FusionResult) -> str:
    """Render an HTML status card for the current sensor-fusion decision."""
    fg, bg = LEVEL_COLORS.get(result.fan_level, ("#334155", "#f1f5f9"))
    duty_pct = round((result.fan_pwm / 255) * 100)
    switch_text = "PRESSED (Enabled)" if button_pressed else "RELEASED (Disabled)"
    return f"""
    <div class="status-card">
      <div class="status-header">
        <div>
          <div style="font-size:0.82rem;color:#64748b;">Sensor Fusion Output</div>
          <div style="font-size:1.25rem;font-weight:700;color:#0f172a;">
            {temperature_c:.1f} °C &bull; {switch_text}
          </div>
        </div>
        <span class="level-badge" style="color:{fg};background:{bg};">FAN {result.fan_level}</span>
      </div>
      <div class="pwm-bar-bg">
        <div class="pwm-bar-fill" style="width:{duty_pct}%;background:{fg};"></div>
      </div>
      <div class="status-grid">
        <div class="metric-box">
          <div class="metric-label">PWM Signal</div>
          <div class="metric-value">{result.fan_pwm} / 255 ({duty_pct}%)</div>
        </div>
        <div class="metric-box">
          <div class="metric-label">Serial Command</div>
          <div class="metric-value"><code>FAN,{result.fan_pwm}</code></div>
        </div>
        <div class="metric-box">
          <div class="metric-label">Decision Reason</div>
          <div class="metric-value">{result.reason}</div>
        </div>
      </div>
    </div>
    """


def evaluate_live(temperature_c: float, button_pressed: bool):
    """Evaluate sensor-fusion logic for interactive controls."""
    result = decide_fan(float(temperature_c), bool(button_pressed))
    return (
        _render_status_html(float(temperature_c), bool(button_pressed), result),
        result.fan_level,
        result.fan_pwm,
        f"FAN,{result.fan_pwm}",
        result.reason,
    )


def log_single_reading(temperature_c: float, button_pressed: bool):
    """Append a single manual test reading to the CSV log and refresh outputs."""
    existing = _load_csv_dataframe()
    next_millis = (len(existing) + 1) * 1000
    record = {
        "arduino_millis": next_millis,
        "temperature_c": float(temperature_c),
        "button_pressed": bool(button_pressed),
        "received_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    result = decide_fan(record["temperature_c"], record["button_pressed"])
    append_record(CSV_PATH, record, result)
    fig, df = _refresh_dashboard_artifacts()
    msg = (
        f"Logged reading #{len(df)}: {record['temperature_c']:.1f} °C, "
        f"button={'PRESSED' if button_pressed else 'RELEASED'} -> "
        f"{result.fan_level} (PWM {result.fan_pwm})."
    )
    return msg, fig, df


def run_batch_simulation(num_readings: int, overwrite: bool):
    """Generate simulated sensor readings, log them to CSV, and update the plot."""
    if overwrite and CSV_PATH.exists():
        CSV_PATH.unlink()

    existing_count = len(_load_csv_dataframe())
    sample_temperatures = [23.5, 26.5, 31.5, 36.5]
    count = max(int(num_readings), 1)

    for idx in range(1, count + 1):
        temperature = sample_temperatures[(idx - 1) % len(sample_temperatures)] + random.uniform(-0.4, 0.4)
        button_pressed = idx % 5 != 0
        record = {
            "arduino_millis": (existing_count + idx) * 1000,
            "temperature_c": temperature,
            "button_pressed": button_pressed,
            "received_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        result = decide_fan(temperature, button_pressed)
        append_record(CSV_PATH, record, result)

    fig, df = _refresh_dashboard_artifacts()
    return f"Simulated {count} readings. Total rows in log: {len(df)}.", fig, df


def clear_log():
    """Clear the CSV log and saved plot image."""
    if CSV_PATH.exists():
        CSV_PATH.unlink()
    if PLOT_PATH.exists():
        PLOT_PATH.unlink()
    return "Cleared sensor_log.csv and ventilation_plot.png.", None, _load_csv_dataframe()


def load_existing_data():
    """Load current CSV log and plot for the UI."""
    fig, df = _refresh_dashboard_artifacts()
    status = f"Loaded {len(df)} rows from {CSV_PATH.name}." if len(df) else "No readings logged yet."
    return status, fig, df


def detect_serial_ports() -> list[str]:
    """Return available COM ports using pyserial."""
    try:
        from serial.tools import list_ports
    except ImportError:
        return ["COM3"]

    ports = [f"{port.device} — {port.description}" for port in list_ports.comports()]
    return ports or ["COM3"]


def refresh_serial_dropdown():
    """Refresh the COM port dropdown choices."""
    choices = detect_serial_ports()
    return gr.Dropdown(choices=choices, value=choices[0])


def run_serial_capture(port_choice: str, baud: int, seconds: int, overwrite: bool):
    """Connect to a physical Arduino over USB serial, exchange commands, and log data."""
    try:
        import serial
    except ImportError:
        fig, df = _refresh_dashboard_artifacts()
        return "pyserial is not installed. Run: pip install pyserial", "", fig, df

    port_name = (port_choice or "COM3").split(" — ")[0].strip()
    if overwrite and CSV_PATH.exists():
        CSV_PATH.unlink()

    logs: list[str] = []
    captured = 0
    try:
        with serial.Serial(port_name, int(baud), timeout=2) as connection:
            time.sleep(2)
            start = time.monotonic()
            duration = max(int(seconds), 1)
            while time.monotonic() - start < duration:
                line = connection.readline().decode("utf-8", errors="ignore")
                record = parse_telemetry_line(line)
                if record is None:
                    continue
                result = decide_fan(record["temperature_c"], record["button_pressed"])
                connection.write(f"FAN,{result.fan_pwm}\n".encode("utf-8"))
                append_record(CSV_PATH, record, result)
                captured += 1
                logs.append(
                    f"[{captured}] {record['temperature_c']:.2f} °C | "
                    f"Button={'PRESSED' if record['button_pressed'] else 'RELEASED'} | "
                    f"Sent FAN,{result.fan_pwm} ({result.fan_level})"
                )
    except Exception as error:
        fig, df = _refresh_dashboard_artifacts()
        return (
            f"Serial connection failed on {port_name}: {error}. "
            "Close Arduino IDE Serial Monitor and verify the COM port.",
            "\n".join(logs),
            fig,
            df,
        )

    fig, df = _refresh_dashboard_artifacts()
    summary = f"Captured {captured} reading(s) from {port_name} at {baud} baud."
    return summary, "\n".join(logs) if logs else "No valid telemetry lines received.", fig, df


def create_app() -> gr.Blocks:
    """Build and configure the Gradio Blocks application."""
    with gr.Blocks(title="Smart Ventilation System") as demo:
        gr.Markdown(
            """
            # Smart Ventilation System — Sensor Fusion Dashboard
            Interactive control, simulation, telemetry logging, and Arduino serial interface
            for the TMP36 temperature sensor, push button, and PWM fan controller.
            """
        )

        with gr.Tabs():
            with gr.Tab("Live Sensor Control"):
                with gr.Row():
                    with gr.Column(scale=1):
                        temp_slider = gr.Slider(
                            minimum=10.0,
                            maximum=45.0,
                            value=28.0,
                            step=0.5,
                            label="TMP36 Temperature (°C)",
                        )
                        button_checkbox = gr.Checkbox(
                            value=True,
                            label="Manual Enable Button Pressed (D2 -> GND)",
                        )
                        with gr.Row():
                            preset_cold = gr.Button("Cold (22°C)", size="sm")
                            preset_low = gr.Button("Mild (27°C)", size="sm")
                            preset_med = gr.Button("Warm (32°C)", size="sm")
                            preset_high = gr.Button("Hot (37°C)", size="sm")
                        log_one_btn = gr.Button("Log This Reading to CSV & Plot", variant="primary")
                        live_log_status = gr.Textbox(label="Log Status", interactive=False)

                    with gr.Column(scale=1):
                        status_html = gr.HTML()
                        with gr.Row():
                            out_level = gr.Textbox(label="Fan Level", interactive=False)
                            out_pwm = gr.Number(label="PWM (0–255)", interactive=False)
                            out_cmd = gr.Textbox(label="Arduino Command", interactive=False)
                        out_reason = gr.Textbox(label="Decision Reason", interactive=False)

            with gr.Tab("Simulation & Telemetry Log"):
                with gr.Row():
                    num_readings_slider = gr.Slider(
                        minimum=4,
                        maximum=60,
                        value=20,
                        step=1,
                        label="Simulated Readings to Generate",
                    )
                    sim_overwrite = gr.Checkbox(value=True, label="Overwrite existing CSV log")
                with gr.Row():
                    sim_btn = gr.Button("Run Simulation", variant="primary")
                    refresh_btn = gr.Button("Load Existing CSV & Plot")
                    clear_btn = gr.Button("Clear Log", variant="stop")

                sim_status = gr.Textbox(label="Simulation / Log Status", interactive=False)
                sim_plot = gr.Plot(label="Temperature & Fan PWM Response")
                sim_table = gr.Dataframe(
                    label="Telemetry Log (data/sensor_log.csv)",
                    interactive=False,
                    wrap=True,
                )

            with gr.Tab("Physical Arduino (Serial)"):
                gr.Markdown(
                    "Connect your Arduino Uno via USB, close the Arduino IDE Serial Monitor, "
                    "and capture live `millis,temp_c,button_pressed` telemetry."
                )
                with gr.Row():
                    port_dropdown = gr.Dropdown(
                        choices=detect_serial_ports(),
                        value=detect_serial_ports()[0],
                        allow_custom_value=True,
                        label="Serial Port",
                    )
                    refresh_ports_btn = gr.Button("Refresh Ports", scale=0)
                    baud_input = gr.Number(value=9600, precision=0, label="Baud Rate")
                    serial_seconds = gr.Slider(
                        minimum=3,
                        maximum=60,
                        value=10,
                        step=1,
                        label="Capture Duration (seconds)",
                    )
                serial_overwrite = gr.Checkbox(value=False, label="Overwrite existing CSV log")
                serial_btn = gr.Button("Connect & Capture Telemetry", variant="primary")
                serial_status = gr.Textbox(label="Serial Status", interactive=False)
                serial_console = gr.Textbox(label="Serial Exchange Log", lines=8, interactive=False)

            with gr.Tab("System Rules & Wiring"):
                gr.Markdown(
                    """
                    ### Rule-Based Sensor Fusion Logic (`python/sensor_fusion.py`)
                    | Condition | Fan Level | PWM | Command |
                    |---|---|---|---|
                    | Button released (`False`) | `OFF` | `0` | `FAN,0` |
                    | Button pressed & `< 25 °C` | `OFF` | `0` | `FAN,0` |
                    | Button pressed & `25–29.9 °C` | `LOW` | `100` | `FAN,100` |
                    | Button pressed & `30–34.9 °C` | `MEDIUM` | `180` | `FAN,180` |
                    | Button pressed & `>= 35 °C` | `HIGH` | `255` | `FAN,255` |

                    ### Hardware Pin Map (`arduino/sketch.ino`)
                    - **TMP36**: `VCC -> 5V`, `OUT -> A0`, `GND -> GND`
                    - **Push Button (`INPUT_PULLUP`)**: `D2 <-> GND` (pressed = `LOW`)
                    - **Fan Driver**: `D9 -> 1 kΩ resistor -> Transistor Base` (with flyback diode across motor)
                    """
                )

        live_outputs = [status_html, out_level, out_pwm, out_cmd, out_reason]
        temp_slider.change(evaluate_live, [temp_slider, button_checkbox], live_outputs)
        button_checkbox.change(evaluate_live, [temp_slider, button_checkbox], live_outputs)

        preset_cold.click(lambda: (22.0, True), outputs=[temp_slider, button_checkbox]).then(
            evaluate_live, [temp_slider, button_checkbox], live_outputs
        )
        preset_low.click(lambda: (27.0, True), outputs=[temp_slider, button_checkbox]).then(
            evaluate_live, [temp_slider, button_checkbox], live_outputs
        )
        preset_med.click(lambda: (32.0, True), outputs=[temp_slider, button_checkbox]).then(
            evaluate_live, [temp_slider, button_checkbox], live_outputs
        )
        preset_high.click(lambda: (37.0, True), outputs=[temp_slider, button_checkbox]).then(
            evaluate_live, [temp_slider, button_checkbox], live_outputs
        )

        log_one_btn.click(
            log_single_reading,
            [temp_slider, button_checkbox],
            [live_log_status, sim_plot, sim_table],
        )
        sim_btn.click(
            run_batch_simulation,
            [num_readings_slider, sim_overwrite],
            [sim_status, sim_plot, sim_table],
        )
        refresh_btn.click(load_existing_data, outputs=[sim_status, sim_plot, sim_table])
        clear_btn.click(clear_log, outputs=[sim_status, sim_plot, sim_table])

        refresh_ports_btn.click(refresh_serial_dropdown, outputs=port_dropdown)
        serial_btn.click(
            run_serial_capture,
            [port_dropdown, baud_input, serial_seconds, serial_overwrite],
            [serial_status, serial_console, sim_plot, sim_table],
        )

        demo.load(evaluate_live, [temp_slider, button_checkbox], live_outputs)
        demo.load(load_existing_data, outputs=[sim_status, sim_plot, sim_table])

    return demo


if __name__ == "__main__":
    app = create_app()
    app.launch(theme=gr.themes.Soft(), css=APP_CSS)
