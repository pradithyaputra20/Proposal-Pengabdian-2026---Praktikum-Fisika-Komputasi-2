"""Deterministic physics & energy system simulation based on Technical Sheet Section 4 & 6."""

from __future__ import annotations

import math
from dataclasses import dataclass

from .. import config
from ..models import (
    BatteryTelemetry,
    EnvironmentTelemetry,
    InverterTelemetry,
    MPPTState,
    MPPTTelemetry,
    PVTelemetry,
)


def compute_triangle_area_m2(side_m: float) -> float:
    """Equilateral triangle geometric area: A = (sqrt(3)/4) * s^2 (Section 8.1)."""
    if side_m <= 0:
        return 0.0
    return (math.sqrt(3.0) / 4.0) * (side_m ** 2)


def compute_battery_cable_drop(
    current_a: float,
    length_m: float = config.BATTERY_CABLE_LENGTH_M,
    area_mm2: float = config.BATTERY_CABLE_AREA_MM2,
    nominal_v: float = config.BATTERY_NOMINAL_V,
) -> tuple[float, float]:
    """Voltage drop Delta_V = I * (2 * rho * L / A) and percentage vs nominal bank voltage."""
    if area_mm2 <= 0 or nominal_v <= 0:
        return 0.0, 0.0
    delta_v = abs(current_a) * (2.0 * config.COPPER_RESISTIVITY_OHM_MM2_PER_M * length_m) / area_mm2
    pct = (delta_v / nominal_v) * 100.0
    return round(delta_v, 4), round(pct, 3)


def compute_pv_metrics(
    irradiance_wm2: float,
    cell_temp_c: float,
    cold_design_temp_c: float = 10.0,
    beta_voc_per_c: float = config.PV_DEFAULT_BETA_VOC_PER_C,
    psh_h: float = config.PV_DEFAULT_PSH_H,
    performance_ratio: float = config.PV_DEFAULT_PR,
) -> PVTelemetry:
    """Compute PV 3S string operating metrics and cold-temperature Voc margin."""
    irradiance = max(0.0, min(1200.0, irradiance_wm2))
    # Temperature derating for power (~ -0.32%/C above 25C)
    temp_factor = max(0.75, min(1.12, 1.0 - 0.0032 * (cell_temp_c - 25.0)))
    p_pv_w = config.PV_ARRAY_PMAX_WP * (irradiance / 1000.0) * temp_factor * 0.92
    if irradiance < 25.0:
        p_pv_w = 0.0

    v_mp_string = config.PV_MODULE_COUNT_SERIES * config.PV_MODULE_VMP_V * max(
        0.85, min(1.08, 1.0 + beta_voc_per_c * (cell_temp_c - 25.0))
    )
    v_oc_stc_string = config.PV_MODULE_COUNT_SERIES * config.PV_MODULE_VOC_V
    # Voc at current cell temperature
    v_oc_now = v_oc_stc_string * (1.0 + abs(beta_voc_per_c) * (25.0 - cell_temp_c))
    # Section 4.2 worst-case cold Voc check
    v_oc_cold = v_oc_stc_string * (1.0 + abs(beta_voc_per_c) * (25.0 - cold_design_temp_c))

    i_mp = (p_pv_w / v_mp_string) if (p_pv_w > 0 and v_mp_string > 0) else 0.0
    if irradiance <= 0:
        v_mp_string = 0.0
        v_oc_now = 0.0

    estimated_daily_kwh = (config.PV_ARRAY_PMAX_WP / 1000.0) * psh_h * performance_ratio

    return PVTelemetry(
        irradiance_wm2=round(irradiance, 1),
        cell_temp_c=round(cell_temp_c, 1),
        v_mp_string_v=round(v_mp_string, 2),
        v_oc_string_v=round(v_oc_now, 2),
        v_oc_cold_v=round(v_oc_cold, 2),
        cold_design_temp_c=round(cold_design_temp_c, 1),
        voc_margin_to_250v=round(config.MPPT_MAX_VOC_V - v_oc_cold, 2),
        i_mp_a=round(i_mp, 2),
        p_pv_w=round(p_pv_w, 1),
        estimated_daily_kwh=round(estimated_daily_kwh, 4),
    )


@dataclass
class SimulationInputs:
    irradiance_wm2: float = 820.0
    ambient_temp_c: float = 29.5
    cell_temp_c: float = 42.0
    cold_design_temp_c: float = 10.0
    battery_temp_c: float = 31.0
    enclosure_temp_c: float = 35.0
    air_humidity_pct: float = 72.0
    soil_moisture_pct: float = 61.0
    requested_ac_load_w: float = 420.0
    series_verified_by_vendor: bool = False


class EnergySimulator:
    """Stateful step-by-step off-grid PV + MPPT + LiFePO4 + Inverter simulator."""

    def __init__(self, initial_soc_pct: float = 74.0) -> None:
        self.soc_pct = max(5.0, min(100.0, initial_soc_pct))
        self.inputs = SimulationInputs()
        self.overload_trip = False
        self.low_voltage_cutoff = False
        self.bms_alarm = False
        self.bms_alarm_reason: str | None = None

    def _battery_voltage_from_soc(self, soc_pct: float, net_current_a: float) -> float:
        """Approximate 16S LiFePO4 pack voltage curve (44.8 V empty -> 54.4 V full)."""
        if soc_pct <= 10.0:
            ocv = 44.8 + (soc_pct / 10.0) * 4.2
        elif soc_pct <= 90.0:
            ocv = 51.0 + ((soc_pct - 10.0) / 80.0) * 2.2
        else:
            ocv = 53.2 + ((soc_pct - 90.0) / 10.0) * 1.6
        # Internal resistance polarization (~0.025 ohm)
        return round(max(42.0, min(58.4, ocv + net_current_a * 0.025)), 2)

    def step(
        self, dt_seconds: float, dc_control_load_w: float = 12.0
    ) -> tuple[PVTelemetry, MPPTTelemetry, BatteryTelemetry, InverterTelemetry, EnvironmentTelemetry]:
        """Advance energy & thermal simulation by dt_seconds."""
        pv = compute_pv_metrics(
            irradiance_wm2=self.inputs.irradiance_wm2,
            cell_temp_c=self.inputs.cell_temp_c,
            cold_design_temp_c=self.inputs.cold_design_temp_c,
        )

        voc_warning = pv.v_oc_cold_v >= config.MPPT_MAX_VOC_V or pv.v_oc_string_v >= config.MPPT_MAX_VOC_V

        # MPPT stage
        if voc_warning:
            mppt_state = MPPTState.OVERVOLTAGE_LOCKOUT
            charge_power_w = 0.0
            charge_current_a = 0.0
        elif pv.p_pv_w <= 5.0:
            mppt_state = MPPTState.NIGHT_IDLE
            charge_power_w = 0.0
            charge_current_a = 0.0
        elif self.soc_pct >= 98.0:
            mppt_state = MPPTState.FLOAT
            charge_power_w = min(pv.p_pv_w * config.MPPT_EFFICIENCY, 120.0)
            charge_current_a = charge_power_w / config.MPPT_CHARGE_VOLTAGE_V
        elif self.soc_pct >= 88.0:
            mppt_state = MPPTState.ABSORPTION
            charge_power_w = min(pv.p_pv_w * config.MPPT_EFFICIENCY, 900.0)
            charge_current_a = charge_power_w / config.MPPT_CHARGE_VOLTAGE_V
        else:
            mppt_state = MPPTState.BULK
            raw_charge_a = (pv.p_pv_w * config.MPPT_EFFICIENCY) / config.MPPT_CHARGE_VOLTAGE_V
            charge_current_a = min(config.MPPT_MAX_CHARGE_A, raw_charge_a)
            charge_power_w = charge_current_a * config.MPPT_CHARGE_VOLTAGE_V

        # BMS thermal / SOC checks
        self.bms_alarm = False
        self.bms_alarm_reason = None
        if self.inputs.battery_temp_c > config.BATTERY_MAX_TEMP_C:
            self.bms_alarm = True
            self.bms_alarm_reason = f"Battery over-temperature ({self.inputs.battery_temp_c:.1f}°C > {config.BATTERY_MAX_TEMP_C}°C)"
            charge_current_a = 0.0
            charge_power_w = 0.0
        elif self.inputs.battery_temp_c < config.BATTERY_MIN_TEMP_C and charge_current_a > 0:
            self.bms_alarm = True
            self.bms_alarm_reason = f"Low-temp charge block ({self.inputs.battery_temp_c:.1f}°C < {config.BATTERY_MIN_TEMP_C}°C)"
            charge_current_a = 0.0
            charge_power_w = 0.0

        # Inverter overload & LVD checks
        req_ac_w = max(0.0, self.inputs.requested_ac_load_w)
        self.overload_trip = req_ac_w > config.INVERTER_CONTINUOUS_W
        self.low_voltage_cutoff = self.soc_pct <= config.BATTERY_MIN_SOC_PCT

        if self.overload_trip or self.low_voltage_cutoff:
            actual_ac_load_w = 0.0
        else:
            actual_ac_load_w = req_ac_w

        dc_inverter_w = (actual_ac_load_w / config.INVERTER_EFFICIENCY) if actual_ac_load_w > 0 else 18.0  # idle draw
        if self.low_voltage_cutoff:
            dc_inverter_w = 0.0

        total_dc_discharge_w = dc_inverter_w + max(0.0, dc_control_load_w)

        # Iterative bank voltage estimate
        est_v = self._battery_voltage_from_soc(self.soc_pct, 0.0)
        discharge_current_a = total_dc_discharge_w / est_v
        net_current_a = charge_current_a - discharge_current_a
        bank_v = self._battery_voltage_from_soc(self.soc_pct, net_current_a)

        # Integrate SOC over dt_seconds (5.12 kWh = 5120 Wh nominal)
        delta_wh = (charge_power_w - total_dc_discharge_w) * (dt_seconds / 3600.0)
        delta_soc = (delta_wh / (config.BATTERY_NOMINAL_KWH * 1000.0)) * 100.0
        self.soc_pct = max(5.0, min(100.0, self.soc_pct + delta_soc))

        usable_fraction = max(0.0, (self.soc_pct - config.BATTERY_MIN_SOC_PCT) / 80.0)
        usable_kwh_remaining = round(config.BATTERY_USABLE_DC_KWH * usable_fraction, 3)

        inv_dc_current_a = dc_inverter_w / bank_v if bank_v > 0 else 0.0
        cable_drop_v, cable_drop_pct = compute_battery_cable_drop(inv_dc_current_a)

        runtime_h: float | None = None
        if total_dc_discharge_w > charge_power_w and usable_kwh_remaining > 0:
            net_draw_kw = (total_dc_discharge_w - charge_power_w) / 1000.0
            runtime_h = round(usable_kwh_remaining / net_draw_kw, 2)

        mppt = MPPTTelemetry(
            state=mppt_state.value,
            efficiency=config.MPPT_EFFICIENCY,
            charge_current_a=round(charge_current_a, 2),
            charge_power_w=round(charge_power_w, 1),
            voc_warning=voc_warning,
        )
        battery = BatteryTelemetry(
            voltage_v=bank_v,
            current_a=round(net_current_a, 2),
            soc_pct=round(self.soc_pct, 2),
            usable_kwh_remaining=usable_kwh_remaining,
            temp_c=round(self.inputs.battery_temp_c, 1),
            bms_alarm=self.bms_alarm,
            bms_alarm_reason=self.bms_alarm_reason,
            series_verified_by_vendor=self.inputs.series_verified_by_vendor,
        )
        inverter = InverterTelemetry(
            ac_load_w=round(actual_ac_load_w, 1),
            dc_input_current_a=round(inv_dc_current_a, 2),
            efficiency=config.INVERTER_EFFICIENCY,
            overload_trip=self.overload_trip,
            low_voltage_cutoff=self.low_voltage_cutoff,
            estimated_runtime_h=runtime_h,
            cable_voltage_drop_v=cable_drop_v,
            cable_voltage_drop_pct=cable_drop_pct,
        )
        environment = EnvironmentTelemetry(
            ambient_temp_c=round(self.inputs.ambient_temp_c, 1),
            air_humidity_pct=round(self.inputs.air_humidity_pct, 1),
            soil_moisture_pct=round(self.inputs.soil_moisture_pct, 1),
            enclosure_temp_c=round(self.inputs.enclosure_temp_c, 1),
        )
        return pv, mppt, battery, inverter, environment

