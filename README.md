# Smart Ventilation System — Sensor Fusion Lab

A beginner-friendly starter project for an Arduino-based smart ventilation system.

## Included
- `arduino/sketch.ino`: Arduino Uno firmware for TMP36, push button and PWM fan-driver control.
- `arduino/diagram.json`: Wokwi circuit definition.
- `python/main.py`: Python entry point (local simulation or physical Arduino serial mode).
- `python/app.py`: Gradio web dashboard for interactive control, simulation, plotting, and serial capture.
- `python/sensor_fusion.py`: combines temperature and button state into a fan command.
- `python/data_processing.py`: parses telemetry and saves CSV data.
- `python/visualization.py`: plots temperature and fan response.
- `requirements.txt`: Python dependencies.

## Important: Wokwi versus physical Arduino
Wokwi runs in your browser. Its Serial Monitor is not automatically a Windows COM port that local Python can open.

- Without physical hardware: use Python demonstration mode. It tests Python processing, fusion, CSV logging and plotting using generated sample readings. Separately run the circuit in Wokwi to test Arduino firmware.
- With a physical Arduino connected by USB: upload the sketch and use Python serial mode with the actual COM port.
- Live Wokwi-to-local-Python communication needs an additional supported bridge; this project does not assume one is configured.

## Hardware
- Arduino Uno
- TMP36 temperature sensor
- Momentary push button
- DC motor (fan demonstration)
- NPN transistor suitable for motor current
- 1 kΩ base resistor
- Flyback diode suitable for motor
- External motor supply if required

**Safety:** Never power a real fan/motor directly from an Arduino I/O pin. Use a properly rated transistor/MOSFET or motor driver, suitable external supply, common ground and appropriate flyback protection. The Wokwi diagram is an educational simulation, not a verified physical wiring design for every motor.

## Pin map
| Part | Connection |
|---|---|
| TMP36 VCC | Arduino 5V |
| TMP36 OUT | Arduino A0 |
| TMP36 GND | Arduino GND |
| Push button side 1 | Arduino D2 |
| Push button side 2 | Arduino GND |
| Driver control/base | Arduino D9 through 1 kΩ resistor |
| Driver emitter/source | Arduino GND |
| Motor positive | Motor supply positive |
| Motor negative | Driver collector/drain |
| Flyback diode | Across motor; cathode to positive, anode to negative |

The sketch uses `INPUT_PULLUP`, so a pressed button reads `LOW`.

## VS Code setup (Windows PowerShell)
Open the extracted project folder in VS Code, then Terminal → New Terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Run Gradio web interface
From the project root:

```powershell
python python\app.py
```

Open the local URL printed in the terminal (for example `http://127.0.0.1:7860`) to interactively test temperature/button fusion rules, run batch simulations, inspect plots/logs, or connect to a physical Arduino over USB serial.

## Run Python demonstration mode
From the project root (the folder containing `requirements.txt`):

```powershell
python python\main.py --mode simulate --seconds 30
```

This creates `data/sensor_log.csv` and `data/ventilation_plot.png`.

## Run with a physical Arduino
1. Upload `arduino/sketch.ino` to the Arduino Uno.
2. Close Arduino IDE Serial Monitor or any other program using the same COM port.
3. Find the board's COM port in Device Manager.
4. Replace COM3 with your actual port:

```powershell
python python\main.py --mode serial --port COM3 --baud 9600 --seconds 60
```

Arduino telemetry format:

```text
millis,temp_c,button_pressed
1000,27.4,1
2000,28.1,0
```

Python sends commands back:

```text
FAN,180
```

## Wokwi setup
1. Open https://wokwi.com/projects/new/arduino-uno
2. Open the `diagram.json` tab and replace its contents with `arduino/diagram.json`.
3. Open `sketch.ino` in Wokwi and paste the contents of `arduino/sketch.ino`.
4. Save and start simulation. Open Serial Monitor to observe readings.

## Control logic
- Button not pressed: fan OFF.
- Button pressed and temperature below 25°C: fan OFF.
- 25°C to below 30°C: low PWM (100).
- 30°C to below 35°C: medium PWM (180).
- 35°C or above: high PWM (255).

This is a **rule-based sensor-fusion controller**, not a trained AI model. A machine-learning model can be added if the lab requirements call for it.

## Troubleshooting
- Very high temperature: check TMP36 orientation and VCC/OUT/GND connections.
- Button always OFF: connect D2 to GND when pressed; code uses `INPUT_PULLUP`.
- Fan does not move: verify motor-driver wiring and power. Never connect a real motor directly to D9.
- Python cannot open COM port: check the port and close other serial monitors.
- `requirements.txt` not found: ensure the terminal is at the extracted project root.
