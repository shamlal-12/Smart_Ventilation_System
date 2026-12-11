"""Sensor-fusion decision logic."""

from dataclasses import dataclass

@dataclass
class FusionResult:
    fan_pwm: int
    fan_level: str
    reason: str

def decide_fan(temperature_c: float, button_pressed: bool) -> FusionResult:
    """Combine temperature and manual enable input into a fan command."""
    if not button_pressed:
        return FusionResult(0, "OFF", "Manual switch is disabled")
    if temperature_c < 25:
        return FusionResult(0, "OFF", "Temperature is below 25 C")
    if temperature_c < 30:
        return FusionResult(100, "LOW", "Temperature is 25–29.9 C")
    if temperature_c < 35:
        return FusionResult(180, "MEDIUM", "Temperature is 30–34.9 C")
    return FusionResult(255, "HIGH", "Temperature is 35 C or above")
