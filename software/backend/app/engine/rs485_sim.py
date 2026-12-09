"""RS485 / Modbus RTU 3-Pole remote node simulator (Section 7.3 & 8.1)."""

from __future__ import annotations

import time

from .. import config
from ..models import NodeLinkStatus, PoleNode


class RS485BusSimulator:
    """Simulates wired RS485 Modbus RTU communication to Pole 1, 2, and 3."""

    def __init__(self, now_ts: float | None = None) -> None:
        ts = now_ts if now_ts is not None else time.monotonic()
        self.triangle_side_m: float = 10.0
        self.nodes: dict[str, PoleNode] = {
            "POLE_1": PoleNode(pole_id="POLE_1", modbus_addr=1, link_status=NodeLinkStatus.ONLINE, last_heartbeat_ts=ts),
            "POLE_2": PoleNode(pole_id="POLE_2", modbus_addr=2, link_status=NodeLinkStatus.ONLINE, last_heartbeat_ts=ts),
            "POLE_3": PoleNode(pole_id="POLE_3", modbus_addr=3, link_status=NodeLinkStatus.ONLINE, last_heartbeat_ts=ts),
        }

    def poll_bus(self, now_ts: float | None = None) -> list[str]:
        """Poll online nodes for heartbeats and detect timeouts. Returns newly timed-out pole IDs."""
        ts = now_ts if now_ts is not None else time.monotonic()
        newly_timed_out: list[str] = []

        for node in self.nodes.values():
            if not node.fault_injected:
                node.last_heartbeat_ts = ts
                node.tx_frames += 1
                if node.link_status == NodeLinkStatus.TIMEOUT:
                    node.link_status = NodeLinkStatus.ONLINE
            else:
                node.crc_errors += 1
                elapsed = ts - node.last_heartbeat_ts
                if elapsed > config.RS485_TIMEOUT_S and node.link_status != NodeLinkStatus.TIMEOUT:
                    node.link_status = NodeLinkStatus.TIMEOUT
                    newly_timed_out.append(node.pole_id)

            # Thermal & power draw model for transducer driver
            if node.actuator_on and node.link_status == NodeLinkStatus.ONLINE:
                node.power_draw_w = round(config.POLE_POWER_MAX_W * (node.duty_pct / 100.0), 2)
                node.driver_temp_c = round(min(62.0, node.driver_temp_c + 0.08), 1)
            else:
                node.power_draw_w = 0.0
                node.driver_temp_c = round(max(29.0, node.driver_temp_c - 0.12), 1)

        return newly_timed_out

    def set_link_fault(self, pole_id: str, faulted: bool, now_ts: float | None = None) -> PoleNode:
        """Inject or clear an RS485 cable/node fault for testing fail-safe shutdown."""
        if pole_id not in self.nodes:
            raise KeyError(f"Unknown pole_id: {pole_id}")
        ts = now_ts if now_ts is not None else time.monotonic()
        node = self.nodes[pole_id]
        node.fault_injected = faulted
        if not faulted:
            node.last_heartbeat_ts = ts
            node.link_status = NodeLinkStatus.ONLINE
        elif now_ts is not None and node.last_heartbeat_ts > now_ts:
            node.last_heartbeat_ts = now_ts
        return node

    def total_actuator_power_w(self) -> float:
        return round(sum(n.power_draw_w for n in self.nodes.values()), 2)

