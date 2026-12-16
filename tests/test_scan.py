"""Loading units: the export, a large bus scan, unknown thermostat values."""

import asyncio
from collections import deque
from unittest.mock import AsyncMock, patch

import aiohttp
import pytest

from duotecno import controller as controller_module
from duotecno.controller import PyDuotecno
from duotecno.exceptions import LoadFailure
from duotecno.protocol import Packet

SWITCH, SENS = 2, 4


def text(value: str) -> str:
    return ",".join(str(n) for n in (len(value), *value.encode()))


class Gateway:
    """Answers the login and database questions, and counts what was asked."""

    def __init__(self, nodes: dict[int, tuple[str, list[tuple[str, int]]]]) -> None:
        self.nodes = nodes
        self.asked: list[str] = []
        self.silent = False

    def answer(self, msg: str) -> str | None:
        f = msg.strip("[]").split(",")
        if f[0] == "214":
            return "[67,3,1]"
        if f[:2] == ["209", "5"]:
            return "[64,5,2]"
        if f[:2] == ["209", "0"]:
            return f"[64,0,{len(self.nodes)}]"
        if f[:2] == ["209", "1"]:
            address = list(self.nodes)[int(f[2])]
            name, units = self.nodes[address]
            return f"[64,1,{f[2]},{address},0,0,0,0,{text(name)},{len(units)},1,0]"
        if f[:2] == ["209", "2"] and not self.silent:
            name, kind = self.nodes[int(f[2])][1][int(f[3])]
            return f"[64,2,{f[2]},{f[3]},{f[2]},{f[3]},{text(name)},{kind},0]"
        return None

    async def handle(self, reader, writer) -> None:
        while line := await reader.readline():
            msg = line.decode().strip()
            self.asked.append(msg)
            if reply := self.answer(msg):
                writer.write(f"{reply}\n".encode())
                await writer.drain()

    def units_asked(self) -> set[int]:
        return {int(m.split(",")[2]) for m in self.asked if m.startswith("[209,2,")}


async def load(gateway: Gateway, export) -> PyDuotecno:
    """Connect to the gateway; export is its nodedatabase.json or an error."""
    server = await asyncio.start_server(gateway.handle, "127.0.0.1", 0)
    controller = PyDuotecno()

    async def fetch_json(url):
        if "nodedatabase" not in str(url) or isinstance(export, Exception):
            raise aiohttp.ClientError("no such file")
        return export

    controller.fetch_json = fetch_json
    try:
        with patch.object(controller_module, "COMMAND_PACE", 0):
            await controller.connect(
                "127.0.0.1", server.sockets[0].getsockname()[1], "x"
            )
    finally:
        await controller.disconnect()
        server.close()
    return controller


def loaded(controller: PyDuotecno) -> dict[tuple[int, int], str]:
    return {
        (a, u): type(unit).__name__
        for a, node in controller.nodes.items()
        for u, unit in node.units.items()
    }


def device(address: int, units: list[dict]) -> dict:
    return {"name": f"N{address}", "nodeAddress": hex(address), "units": units}


def unit(address: int, name: str, kind: str = "Relais", **extra) -> dict:
    return {"name": name, "unitAddress": hex(address), "unitTypeName": kind, **extra}


async def test_the_export_decides_which_units_there_are() -> None:
    """Hidden units are left out and nothing is read from the bus."""
    gateway = Gateway(
        {1: ("N1", [("A", SWITCH), (",B", SWITCH), ("C", SWITCH), ("New", SWITCH)])}
    )
    units = [unit(0, "A"), unit(1, ",B"), unit(2, "C", visibleInApps=False)]
    controller = await load(gateway, {"devices": [device(1, units)]})
    assert loaded(controller) == {(1, 0): "SwitchUnit"}
    assert gateway.units_asked() == set()


async def test_bus_scan_may_take_longer_than_the_limit_in_total() -> None:
    """Every node stays under the limit, all nodes together do not."""
    gateway = Gateway({n: (f"N{n}", [("A", SWITCH)]) for n in range(1, 6)})
    with patch.object(controller_module, "LOAD_UNIT_TIMEOUT", 0.3):
        controller = await load(gateway, aiohttp.ClientError())
    assert len(loaded(controller)) == 5


async def test_bus_scan_stops_when_the_gateway_goes_silent() -> None:
    gateway = Gateway({1: ("N1", [("A", SWITCH)])})
    gateway.silent = True
    with patch.object(controller_module, "LOAD_UNIT_TIMEOUT", 0.3):
        with pytest.raises(LoadFailure):
            await load(gateway, aiohttp.ClientError())


async def test_unknown_thermostat_values_keep_the_last_known() -> None:
    gateway = Gateway({1: ("N1", [("Living", SENS)])})
    controller = await load(
        gateway, {"devices": [device(1, [unit(0, "Living", "Sens")])]}
    )
    sensor = controller.nodes[1].units[0]
    sensor.requestStatus = AsyncMock()

    async def status(state: int, preset: int, temperature: int) -> None:
        values = [1, 0, 4, 0, 1, state, preset, 0, temperature, *[0, 200] * 4]
        await controller._handlePacket(Packet(7, 0, deque(values)))

    await status(1, 2, 205)
    assert (sensor.get_state(), sensor.get_preset()) == (1, 2)
    await status(9, 7, 210)
    assert (sensor.get_state(), sensor.get_preset()) == (1, 2)
    assert sensor.get_cur_temp() == 21.0
