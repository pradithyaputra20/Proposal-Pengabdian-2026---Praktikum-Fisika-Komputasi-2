"""Domain models and enumerations for the Smart Integrated Power Grid & Bug Preventer."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class SystemMode(str, Enum):
    LOCKED_OFF = "LOCKED_OFF"
    MANUAL = "MANUAL"
    SCHEDULED = "SCHEDULED"


class NodeLinkStatus(str, Enum):
    ONLINE = "ONLINE"
    TIMEOUT = "TIMEOUT"


class MPPTState(str, Enum):
    NIGHT_IDLE = "NIGHT_IDLE"
    BULK = "BULK"
    ABSORPTION = "ABSORPTION"
    FLOAT = "FLOAT"
    OVERVOLTAGE_LOCKOUT = "OVERVOLTAGE_LOCKOUT"


@dataclass
class PVTelemetry:
    irradiance_wm2: float
    cell_temp_c: float
    v_mp_string_v: float
    v_oc_string_v: float
    v_oc_cold_v: float
    cold_design_temp_c: float
    voc_margin_to_250v: float
    i_mp_a: float
    p_pv_w: float
    estimated_daily_kwh: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class MPPTTelemetry:
    state: str
    efficiency: float
    charge_current_a: float
    charge_power_w: float
    max_input_v: float = 250.0
    max_output_a: float = 40.0
    voc_warning: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class BatteryTelemetry:
    voltage_v: float
    current_a: float  # positive = charging, negative = discharging
    soc_pct: float
    usable_kwh_remaining: float
    temp_c: float
    bms_alarm: bool
    bms_alarm_reason: str | None
    series_verified_by_vendor: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class InverterTelemetry:
    ac_load_w: float
    dc_input_current_a: float
    efficiency: float
    overload_trip: bool
    low_voltage_cutoff: bool
    estimated_runtime_h: float | None
    cable_voltage_drop_v: float
    cable_voltage_drop_pct: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EnvironmentTelemetry:
    ambient_temp_c: float
    air_humidity_pct: float
    soil_moisture_pct: float
    enclosure_temp_c: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class PoleNode:
    pole_id: str
    modbus_addr: int
    link_status: NodeLinkStatus
    last_heartbeat_ts: float
    fault_injected: bool = False
    actuator_on: bool = False
    freq_khz: float = 32.0
    duty_pct: float = 50.0
    driver_temp_c: float = 31.0
    power_draw_w: float = 0.0
    tx_frames: int = 0
    crc_errors: int = 0

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["link_status"] = self.link_status.value
        return data


@dataclass
class ScheduleConfig:
    start_hour: int = 17
    end_hour: int = 6
    current_hour: int = 12  # Simulated local clock hour (0-23)

    def is_window_active(self) -> bool:
        if self.start_hour == self.end_hour:
            return True
        if self.start_hour < self.end_hour:
            return self.start_hour <= self.current_hour < self.end_hour
        # Overnight window e.g. 17:00 -> 06:00
        return self.current_hour >= self.start_hour or self.current_hour < self.end_hour

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["window_active"] = self.is_window_active()
        return data


@dataclass
class SafetyStatus:
    booted_safe_off: bool
    mode: SystemMode
    estop_latched: bool
    estop_reason: str | None
    active_interlocks: list[str] = field(default_factory=list)
    watchdog_ok: bool = True

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["mode"] = self.mode.value
        return data


@dataclass
class SafetyDecision:
    allowed: bool
    code: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
