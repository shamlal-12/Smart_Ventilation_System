// Smart Ventilation System
// Arduino Uno + TMP36 + push button + PWM fan driver
// Python command format: FAN,<0..255>
// Arduino telemetry format: millis,temp_c,button_pressed

const int temperaturePin = A0;
const int buttonPin = 2;
const int fanPin = 9;

const float referenceVoltage = 5.0;
const int adcMaximum = 1023;

int commandedFanPwm = 0;
unsigned long lastSendTime = 0;
const unsigned long sendIntervalMs = 1000;

float readTemperatureC() {
  int rawValue = analogRead(temperaturePin);
  float voltage = rawValue * (referenceVoltage / adcMaximum);
  // TMP36: 500 mV at 0°C, 10 mV per °C.
  return (voltage - 0.5) * 100.0;
}

void readPythonCommand() {
  if (!Serial.available()) return;

  String command = Serial.readStringUntil('\n');
  command.trim();

  if (command.startsWith("FAN,")) {
    int commaPosition = command.indexOf(',');
    int requestedPwm = command.substring(commaPosition + 1).toInt();
    commandedFanPwm = constrain(requestedPwm, 0, 255);
    analogWrite(fanPin, commandedFanPwm);
  }
}

void setup() {
  pinMode(buttonPin, INPUT_PULLUP);
  pinMode(fanPin, OUTPUT);
  analogWrite(fanPin, 0);
  Serial.begin(9600);
  Serial.setTimeout(50);
}

void loop() {
  readPythonCommand();

  unsigned long now = millis();
  if (now - lastSendTime >= sendIntervalMs) {
    lastSendTime = now;
    float temperatureC = readTemperatureC();
    bool buttonPressed = (digitalRead(buttonPin) == LOW);

    Serial.print(now);
    Serial.print(",");
    Serial.print(temperatureC, 2);
    Serial.print(",");
    Serial.println(buttonPressed ? 1 : 0);
  }
}
