"""Fail-Safe Interlock Engine implementing Technical Sheet Section 7.4."""

from __future__ import annotations

import time
from typing import Callable

from .. import config
from ..models import (
    BatteryTelemetry,
    EnvironmentTelemetry,
    InverterTelemetry,
    NodeLinkStatus,
    PoleNode,
    SafetyDecision,
    SafetyStatus,
    ScheduleConfig,
    SystemMode,
)
from .rs485_sim import RS485BusSimulator


class FailSafeEngine:
    """Enforces Section 7.4 safety rules before and during actuator operation."""

    def __init__(
        self,
        bus: RS485BusSimulator,
        on_event: Callable[[str, str, str], None] | None = None,
    ) -> None:
        self.bus = bus
        self.on_event = on_event
        self.status = SafetyStatus(
            booted_safe_off=True,
            mode=SystemMode.LOCKED_OFF,
            estop_latched=False,
            estop_reason=None,
            active_interlocks=[],
            watchdog_ok=True,
        )
        self.schedule = ScheduleConfig()
        self.boot()

    def _emit(self, severity: str, code: str, message: str) -> None:
        if self.on_event:
            self.on_event(severity, code, message)

    def boot(self) -> None:
        """Rule 1: On boot, all actuator outputs MUST start OFF."""
        for node in self.bus.nodes.values():
            node.actuator_on = False
            node.power_draw_w = 0.0
        self.status.booted_safe_off = True
        self.status.mode = SystemMode.LOCKED_OFF
        self._emit("INFO", "BOOT_SAFE_OFF", "ESP32 Master boot: all pole actuators initialized OFF.")

    def set_mode(self, mode: SystemMode) -> SafetyDecision:
        if self.status.estop_latched and mode != SystemMode.LOCKED_OFF:
            return SafetyDecision(False, "ESTOP_ACTIVE", "Cannot change mode while Emergency Stop is latched.")
        self.status.mode = mode
        if mode == SystemMode.LOCKED_OFF:
            self.force_all_off("MODE_LOCKED_OFF", "System mode switched to LOCKED_OFF.")
        else:
            self._emit("INFO", "MODE_CHANGE", f"System mode changed to {mode.value}.")
        return SafetyDecision(True, "OK", f"Mode set to {mode.value}.")

    def trigger_estop(self, reason: str = "Operator hardware/UI Emergency Stop") -> SafetyStatus:
        """Rule 5: Emergency stop immediately cuts all actuator outputs and latches."""
        self.status.estop_latched = True
        self.status.estop_reason = reason
        self.status.mode = SystemMode.LOCKED_OFF
        self.force_all_off("ESTOP_TRIGGERED", f"EMERGENCY STOP latched: {reason}")
        return self.status

    def reset_estop(self, confirm: bool) -> SafetyDecision:
        if not confirm:
            return SafetyDecision(False, "CONFIRM_REQUIRED", "Explicit confirmation required to reset E-Stop.")
        self.status.estop_latched = False
        self.status.estop_reason = None
        self.status.mode = SystemMode.LOCKED_OFF
        self._emit("WARNING", "ESTOP_RESET", "E-Stop latch cleared; system remains in LOCKED_OFF until armed.")
        return SafetyDecision(True, "OK", "E-Stop reset. System is in LOCKED_OFF.")

    def force_all_off(self, code: str, reason: str) -> None:
        any_was_on = any(n.actuator_on for n in self.bus.nodes.values())
        for node in self.bus.nodes.values():
            node.actuator_on = False
            node.power_draw_w = 0.0
        if any_was_on or code == "ESTOP_TRIGGERED":
            self._emit("CRITICAL" if code == "ESTOP_TRIGGERED" else "WARNING", code, reason)

    def collect_system_interlocks(
        self,
        battery: BatteryTelemetry,
        inverter: InverterTelemetry,
        environment: EnvironmentTelemetry,
    ) -> list[str]:
        reasons: list[str] = []
        if self.status.estop_latched:
            reasons.append("E-Stop latched")
        if battery.bms_alarm:
            reasons.append(battery.bms_alarm_reason or "BMS alarm active")
        if battery.temp_c > config.BATTERY_MAX_TEMP_C:
            reasons.append(f"Battery temp {battery.temp_c}°C > {config.BATTERY_MAX_TEMP_C}°C")
        if environment.enclosure_temp_c > config.ENCLOSURE_MAX_TEMP_C:
            reasons.append(f"Enclosure temp {environment.enclosure_temp_c}°C > {config.ENCLOSURE_MAX_TEMP_C}°C")
        if inverter.low_voltage_cutoff or battery.soc_pct <= config.BATTERY_MIN_SOC_PCT:
            reasons.append(f"Low SOC cutoff ({battery.soc_pct:.1f}% <= {config.BATTERY_MIN_SOC_PCT}%)")
        if inverter.overload_trip:
            reasons.append("Inverter overload trip (>2000 W)")
        self.status.active_interlocks = reasons
        return reasons

    def command_pole(
        self,
        pole_id: str,
        enable: bool,
        freq_khz: float | None,
        duty_pct: float | None,
        battery: BatteryTelemetry,
        inverter: InverterTelemetry,
        environment: EnvironmentTelemetry,
    ) -> tuple[SafetyDecision, PoleNode | None]:
        """Rule 2: Validate mode, schedule, temp limits, link health, and system status before energizing."""
        if pole_id not in self.bus.nodes:
            return SafetyDecision(False, "UNKNOWN_POLE", f"Pole '{pole_id}' does not exist."), None

        node = self.bus.nodes[pole_id]

        if not enable:
            node.actuator_on = False
            node.power_draw_w = 0.0
            if freq_khz is not None and config.ULTRASONIC_FREQ_MIN_KHZ <= freq_khz <= config.ULTRASONIC_FREQ_MAX_KHZ:
                node.freq_khz = round(freq_khz, 1)
            if duty_pct is not None and config.ULTRASONIC_DUTY_MIN_PCT <= duty_pct <= config.ULTRASONIC_DUTY_MAX_PCT:
                node.duty_pct = round(duty_pct, 1)
            self._emit("INFO", "POLE_OFF", f"{pole_id} actuator turned OFF.")
            return SafetyDecision(True, "OK", f"{pole_id} set OFF."), node

        # Validate parameter bounds first
        target_freq = node.freq_khz if freq_khz is None else freq_khz
        target_duty = node.duty_pct if duty_pct is None else duty_pct
        if not (config.ULTRASONIC_FREQ_MIN_KHZ <= target_freq <= config.ULTRASONIC_FREQ_MAX_KHZ):
            return (
                SafetyDecision(
                    False,
                    "INVALID_FREQ",
                    f"Frequency {target_freq} kHz outside safe transducer band ({config.ULTRASONIC_FREQ_MIN_KHZ}-{config.ULTRASONIC_FREQ_MAX_KHZ} kHz).",
                ),
                node,
            )
        if not (config.ULTRASONIC_DUTY_MIN_PCT <= target_duty <= config.ULTRASONIC_DUTY_MAX_PCT):
            return (
                SafetyDecision(
                    False,
                    "INVALID_DUTY",
                    f"Duty cycle {target_duty}% outside safe MOSFET driver band ({config.ULTRASONIC_DUTY_MIN_PCT}-{config.ULTRASONIC_DUTY_MAX_PCT}%).",
                ),
                node,
            )

        # Interlock gates
        if self.status.estop_latched:
            self._emit("WARNING", "CMD_BLOCKED_ESTOP", f"Blocked {pole_id} ON: E-Stop latched.")
            return SafetyDecision(False, "ESTOP_ACTIVE", "Blocked: Emergency Stop is latched."), node

        if self.status.mode == SystemMode.LOCKED_OFF:
            self._emit("WARNING", "CMD_BLOCKED_MODE", f"Blocked {pole_id} ON: Mode is LOCKED_OFF.")
            return SafetyDecision(False, "MODE_LOCKED_OFF", "Blocked: System mode is LOCKED_OFF. Switch to MANUAL or SCHEDULED."), node

        if self.status.mode == SystemMode.SCHEDULED and not self.schedule.is_window_active():
            msg = (
                f"Blocked: Simulated hour {self.schedule.current_hour:02d}:00 outside active schedule "
                f"({self.schedule.start_hour:02d}:00-{self.schedule.end_hour:02d}:00)."
            )
            self._emit("WARNING", "CMD_BLOCKED_SCHEDULE", f"{pole_id}: {msg}")
            return SafetyDecision(False, "OUTSIDE_SCHEDULE", msg), node

        if node.link_status == NodeLinkStatus.TIMEOUT:
            self._emit("WARNING", "CMD_BLOCKED_RS485", f"Blocked {pole_id} ON: RS485 link TIMEOUT.")
            return SafetyDecision(False, "RS485_TIMEOUT", f"Blocked: {pole_id} RS485 communication is in TIMEOUT."), node

        if node.driver_temp_c > config.ULTRASONIC_DRIVER_MAX_TEMP_C:
            return SafetyDecision(False, "DRIVER_OVERTEMP", f"Blocked: {pole_id} driver temp {node.driver_temp_c}°C exceeds limit."), node

        interlocks = self.collect_system_interlocks(battery, inverter, environment)
        if interlocks:
            msg = "Blocked by system interlock: " + "; ".join(interlocks)
            self._emit("WARNING", "CMD_BLOCKED_INTERLOCK", f"{pole_id}: {msg}")
            return SafetyDecision(False, "SYSTEM_INTERLOCK", msg), node

        node.freq_khz = round(target_freq, 1)
        node.duty_pct = round(target_duty, 1)
        node.actuator_on = True
        self._emit("INFO", "POLE_ON", f"{pole_id} ON ({node.freq_khz} kHz, {node.duty_pct}% duty).")
        return SafetyDecision(True, "OK", f"{pole_id} energized."), node

    def enforce_tick(
        self,
        battery: BatteryTelemetry,
        inverter: InverterTelemetry,
        environment: EnvironmentTelemetry,
        now_ts: float | None = None,
    ) -> None:
        """Rule 3 & 4: Continuously enforce RS485 timeouts, schedule windows, and system interlocks."""
        ts = now_ts if now_ts is not None else time.monotonic()
        timed_out_ids = self.bus.poll_bus(now_ts=ts)
        for pid in timed_out_ids:
            node = self.bus.nodes[pid]
            if node.actuator_on:
                node.actuator_on = False
                node.power_draw_w = 0.0
                self._emit("CRITICAL", "RS485_FAILSAFE_OFF", f"{pid} forced OFF due to RS485 timeout (>{config.RS485_TIMEOUT_S}s).")
            else:
                self._emit("WARNING", "RS485_TIMEOUT", f"{pid} RS485 heartbeat lost (TIMEOUT).")

        interlocks = self.collect_system_interlocks(battery, inverter, environment)
        if interlocks:
            self.force_all_off("INTERLOCK_SHUTDOWN", "All actuators forced OFF: " + "; ".join(interlocks))
        elif self.status.mode == SystemMode.SCHEDULED and not self.schedule.is_window_active():
            self.force_all_off("SCHEDULE_END", "All actuators turned OFF outside scheduled window.")
