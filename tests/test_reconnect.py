"""Reconnect tests for the pyDuotecno-ng backend against a fake gateway.

Run:  python3 tests/test_reconnect.py      (needs aiohttp + yarl)
  or: python3 -m pytest tests/test_reconnect.py

No real gateway is touched: a local asyncio TCP server plays the gateway.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from duotecno import controller as ctl  # noqa: E402
from duotecno.controller import PyDuotecno  # noqa: E402

# Short timings so the whole suite runs in seconds.
ctl.RECONNECT_MIN_DELAY = 0.2
ctl.RECONNECT_MAX_DELAY = 0.5
ctl.HB_INITIAL_DELAY = 0.2
ctl.HB_BUSEMPTY = 0.5
ctl.HB_TIMEOUT = 0.5
ctl.PW_TIMEOUT = 1

NODE = 0x10
UNIT = 1
SENS = 2
MOTION = 3
MOOD = 4
MOTOR = 5
AUDIO = 6
ADJUST = 7
BUTTON = 9
JSON = {
    "devices": [
        {
            "name": "Relays",
            "log_address": NODE,
            "type": "Gateway",
            "units": [
                {
                    "unit_name": "Lamp",
                    "unit_address": UNIT,
                    "unit_type": "Relais",
                    "area": "living_room",
                    "floor": "ground_floor",
                },
                {
                    "unit_name": "Living",
                    "unit_address": SENS,
                    "unit_type": "Sens",
                    "area": "living_room",
                    "floor": "ground_floor",
                },
                {
                    "unit_name": "Light level",
                    "unit_address": 8,
                    "unit_type": "Sens",
                    "unitConfig": "02",
                    "area": "living_room",
                },
                {
                    "unit_name": "Hall PIR",
                    "unit_address": MOTION,
                    "unit_type": "Control",
                    "device_class": "motion",
                },
                {
                    "unit_name": "Breakfast|short",
                    "unit_address": MOOD,
                    "unit_type": "Virtual",
                    "isMood": True,
                },
                {"unit_name": "Blind", "unit_address": MOTOR, "unit_type": "Motor"},
                {"unit_name": "Office", "unit_address": AUDIO, "unit_type": "Audio"},
                {
                    "unit_name": "After 22h",
                    "unit_address": ADJUST,
                    "unit_type": "Virtual",
                },
                {
                    "unit_name": "Hall button",
                    "unit_address": BUTTON,
                    "unit_type": "Control",
                },
            ],
        },
        {
            "name": "Dali Kelder 1",
            "log_address": 0x04,
            "type": "Standard",
            "units": [
                {"unit_name": "Eiland K1", "unit_address": 0, "unit_type": "Dimmer"},
                {"unit_name": "Eiland K2", "unit_address": 1, "unit_type": "Dimmer"},
                {"unit_name": "Wand K1", "unit_address": 2, "unit_type": "Dimmer"},
                {"unit_name": "Eiland K", "unit_address": 0x40, "unit_type": "Dimmer"},
                {"unit_name": "Wand K", "unit_address": 0x41, "unit_type": "Dimmer"},
            ],
        },
        {
            "name": "Audio Interface",
            "log_address": 0x33,
            "type": "Standard",
            "units": [
                {
                    "unit_name": "Bluesound",
                    "unit_address": 0,
                    "unit_type": "Audio Matrix",
                }
            ],
        },
        {
            "name": "Old node",
            "log_address": 0x20,
            "type": "Standard",
            "disabled": True,
            "units": [{"unit_name": "Gone", "unit_address": 1, "unit_type": "Relais"}],
        },
    ]
}


AUDIO_JSON = [
    {
        "name": "Office",
        "nodeaddress": NODE,
        "unitaddress": AUDIO,
        "destinations": [
            {
                "name": "Office desk",
                "maxvolume": 100,
                "sources": [
                    {"sourcenr": 0, "name": "Radio 1"},
                    {"sourcenr": 2, "name": "MNM"},
                ],
            },
            {"name": "Office lounge", "maxvolume": 50, "sources": []},
        ],
    }
]


MOODS_JSON = {
    "moods": [
        {"id": ADJUST, "userAdjustable": True, "empty": True},
        {"id": MOOD, "userAdjustable": False, "empty": False},
    ]
}


NODEINFO = {
    "hardware": "BCM2711",
    "logicalAddress": "0x10",
    "productName": "TCP/IP homeserver",
    "qtVersion": "5.15.8",
    "softwareVersion": "V66.12.03",
}
SCHEDULES = {
    "items": [
        {
            "name": "Living ",
            "nodeAddress": NODE,
            "unitAddress": SENS,
            "type": "sensor",
            "stateOnOff": True,
            "events": [
                {"action": "moon", "week": "week1", "day": d, "time": "22:30"}
                for d in ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
            ]
            + [{"action": "sun", "week": "holiday", "day": "mon", "time": "6:0"}],
        },
        {
            "name": "Disabled",
            "nodeAddress": NODE,
            "unitAddress": MOOD,
            "type": "virtual",
            "stateOnOff": False,
            "events": [
                {"action": "pton", "week": "week1", "day": "mon", "time": "1:00"}
            ],
        },
    ]
}
FEED = {
    "versions": [
        {
            "softwareVersion": "V66.14.12",
            "release": True,
            "productName": "TCP/IP homeserver",
            "platform": "cm4s",
            "releaseNotes": "http://example.invalid/notes.txt",
        },
        {
            "softwareVersion": "V66.15.04",
            "release": False,
            "productName": "TCP/IP homeserver",
            "platform": "cm4s",
        },
        {
            "softwareVersion": "V66.20.00",
            "release": True,
            "productName": "TCP/IP homeserver",
            "platform": "rpi1",
        },
    ]
}


async def fake_fetch_json(url):
    """Stands in for the gateway's HTTP :8080 files and the firmware feed."""
    url = str(url)
    if "audio.json" in url:
        return AUDIO_JSON
    if "moods.json" in url:
        return MOODS_JSON
    if "nodeinfo.json" in url:
        return NODEINFO
    if "scheduling.json" in url:
        return SCHEDULES
    if "schedulecfg/tag" in url:
        return {"tag": "T1"}
    if "firmwareUpdate.json" in url:
        return FEED
    return JSON


class FakeGateway:
    """Minimal Duotecno gateway: login, heartbeat, switch status."""

    def __init__(self) -> None:
        self.server: asyncio.base_events.Server | None = None
        self.port = 0
        self.state = 1
        self.answer_heartbeat = True
        self.clients: list[asyncio.StreamWriter] = []
        self.logins = 0
        # thermostat: on, idle, preset sun, 20.5 C measured, 21.0 C setpoint
        self.sens_control = 1
        self.sens_state = 0
        self.sens_temp = 205
        self.motion = 1  # PIR input rests ON, pulses OFF on motion
        self.mood = 0
        self.db_state = 2  # 2 = ready; anything else acts like a booting gateway
        # audio slots: source / volume per destination (255 = not set)
        self.audio_src = [255, 255, 255, 255]
        self.audio_vol = [0, 0, 0, 0]
        self.adjust = 0
        self.received: list[str] = []

    def audio_packet(self) -> str:
        vals = [0, 255, *self.audio_src, *self.audio_vol]
        return f"[70,0,{NODE},{AUDIO},5," + ",".join(map(str, vals)) + "]"

    def sens_packet(self) -> str:
        t, sp = self.sens_temp, 210
        # config 0x84: type temperature (low bits 0) plus flag bits set
        return (
            f"[7,0,{NODE},{SENS},4,132,{self.sens_control},{self.sens_state},0,"
            f"{t >> 8},{t & 255},{sp >> 8},{sp & 255},0,200,0,180,0,170]"
        )

    async def start(self, port: int = 0) -> None:
        self.server = await asyncio.start_server(self._handle, "127.0.0.1", port)
        self.port = self.server.sockets[0].getsockname()[1]

    async def stop(self) -> None:
        """Gateway goes down: listener closed and all sockets dropped."""
        if self.server is not None:
            self.server.close()
        self.drop_clients()
        if self.server is not None:
            await self.server.wait_closed()
            self.server = None

    def drop_clients(self) -> None:
        for w in self.clients:
            w.close()
        self.clients.clear()

    def push(self, line: str) -> None:
        for w in self.clients:
            w.write(f"{line}\n".encode())

    def push_state(self, state: int) -> None:
        self.state = state
        self.push(f"[6,0,{NODE},{UNIT},2,0,{state}]")

    async def _handle(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        self.clients.append(writer)
        try:
            while line := await reader.readline():
                msg = line.decode().strip()
                self.received.append(msg)
                if msg.startswith("[214,3,"):
                    self.logins += 1
                    ok = getattr(self, "password_ok", True)
                    writer.write(
                        b"[67,3,1]\n" if ok else b"[67,3,0]\n"
                    )  # garage: wrong = [67,3,0]
                elif msg == "[209,5]":
                    writer.write(f"[64,5,{self.db_state}]\n".encode())
                elif msg == "[213,6]":
                    writer.write(b"[66,6,0]\n")
                elif msg == "[209,0]":
                    writer.write(f"[64,0,{getattr(self, 'db_nodes', 2)}]\n".encode())
                elif msg.startswith("[209,3,") and self.db_state != 2:
                    writer.write(b"[17,128]\n")  # database not ready
                elif msg == "[215,1]":
                    if self.answer_heartbeat:
                        writer.write(b"[72,1]\n")
                elif msg.startswith(f"[209,3,{NODE},{UNIT},"):
                    writer.write(f"[6,0,{NODE},{UNIT},2,0,{self.state}]\n".encode())
                elif msg.startswith(f"[209,3,{NODE},{SENS},"):
                    writer.write(f"{self.sens_packet()}\n".encode())
                elif msg.startswith("[209,3,4,"):
                    u = int(msg.split(",")[3])
                    writer.write(
                        f"[5,0,4,{u},1,0,0,0]\n".encode()
                    )  # DALI module: all off
                elif msg.startswith(f"[209,3,{NODE},{BUTTON},"):
                    writer.write(f"[4,0,{NODE},{BUTTON},3,0,0]\n".encode())
                elif msg.startswith(f"[209,3,{NODE},{ADJUST},"):
                    writer.write(f"[4,0,{NODE},{ADJUST},7,0,{self.adjust}]\n".encode())
                elif msg == f"[168,2,{NODE},{ADJUST}]":
                    self.adjust = 0 if self.adjust else 1  # a press toggles
                    writer.write(
                        f"[69,0,{NODE},{ADJUST},3,{self.adjust},0,0]\n".encode()
                    )
                elif msg.startswith(f"[209,3,{NODE},{AUDIO},"):
                    writer.write(f"{self.audio_packet()}\n".encode())
                elif msg.startswith(f"[209,3,{NODE},{MOOD},"):
                    writer.write(f"[4,0,{NODE},{MOOD},7,0,{self.mood}]\n".encode())
                elif msg.startswith(f"[209,3,{NODE},{MOTION},"):
                    writer.write(f"[4,0,{NODE},{MOTION},3,0,{self.motion}]\n".encode())
                await writer.drain()
        except (ConnectionError, OSError):
            pass


async def wait_until(pred, timeout: float = 5.0, what: str = "") -> None:
    loop = asyncio.get_running_loop()
    end = loop.time() + timeout
    while not pred():
        if loop.time() > end:
            raise AssertionError(f"timed out waiting for {what}")
        await asyncio.sleep(0.02)


async def setup() -> tuple[FakeGateway, PyDuotecno, object, list[int]]:
    gw = FakeGateway()
    await gw.start()
    c = PyDuotecno()

    c.fetch_json = fake_fetch_json  # the JSON comes from HTTP :8080 on a real gateway
    await c.connect("127.0.0.1", gw.port, "secret")
    unit = c.get_units("SwitchUnit")[0]
    updates: list[int] = []

    async def on_update() -> None:
        updates.append(unit._state)

    unit.on_status_update(on_update)
    await wait_until(unit.is_available, what="unit available after first connect")
    assert unit.is_on()
    return gw, c, unit, updates


async def test_gateway_closes_socket() -> None:
    gw, c, unit, updates = await setup()
    gw.drop_clients()  # gateway restart: clean EOF
    await wait_until(lambda: not unit.is_available(), what="unit unavailable")
    await wait_until(unit.is_available, what="unit available after reconnect")
    assert c.get_units("SwitchUnit")[0] is unit, "unit objects must survive reconnect"
    gw.push_state(0)
    await wait_until(lambda: not unit.is_on(), what="live update after reconnect")
    assert updates[-1] == 0
    await c.disconnect()
    await gw.stop()


async def test_gateway_down_then_back() -> None:
    gw, c, unit, _ = await setup()
    port = gw.port
    await gw.stop()  # power cut: connection refused for a while
    await wait_until(lambda: not unit.is_available(), what="unit unavailable")
    await asyncio.sleep(1.5)  # several failed attempts
    assert not unit.is_available()
    gw.state = 0
    await gw.start(port)
    await wait_until(unit.is_available, timeout=5, what="reconnect after gateway back")
    await wait_until(lambda: not unit.is_on(), what="state refreshed after reconnect")
    await c.disconnect()
    await gw.stop()


async def test_half_open_link_detected_by_heartbeat() -> None:
    gw, c, unit, _ = await setup()
    gw.answer_heartbeat = False  # socket stays open but nothing answers
    await wait_until(
        lambda: not unit.is_available(), timeout=5, what="heartbeat timeout"
    )
    gw.answer_heartbeat = True
    await wait_until(
        unit.is_available, timeout=5, what="reconnect after heartbeat loss"
    )
    await c.disconnect()
    await gw.stop()


async def test_empty_line_does_not_stop_reader() -> None:
    gw, c, unit, _ = await setup()
    gw.push("")
    gw.push("[]")
    gw.push_state(0)
    await wait_until(lambda: not unit.is_on(), what="update after empty lines")
    assert unit.is_available()
    await c.disconnect()
    await gw.stop()


async def test_disconnect_stops_reconnecting() -> None:
    gw, c, unit, _ = await setup()
    logins = gw.logins
    await c.disconnect()
    await asyncio.sleep(1.0)
    assert gw.logins == logins, "must not reconnect after disconnect()"
    try:
        await c.write("[215,1]")
    except ConnectionError:
        pass
    else:
        raise AssertionError("write while disconnected must raise ConnectionError")
    await gw.stop()


async def test_reconnect_from_a_write_failure() -> None:
    gw, c, unit, _ = await setup()
    gw.drop_clients()
    # A command during the outage fails loudly instead of hanging for minutes.
    await wait_until(lambda: not c.connected, what="disconnected")
    try:
        await unit.turn_on()
    except ConnectionError:
        pass
    else:
        raise AssertionError("command during outage must raise ConnectionError")
    await wait_until(unit.is_available, what="reconnect")
    await unit.turn_on()
    await c.disconnect()
    await gw.stop()


async def test_thermostat_refreshed_after_reconnect() -> None:
    gw, c, unit, _ = await setup()
    sens = c.get_units("SensUnit")[0]
    await wait_until(lambda: sens.get_cur_temp() == 20.5, what="thermostat status")
    assert sens.is_control_on() and sens.get_state() == 0  # on but idle
    gw.drop_clients()
    gw.sens_temp, gw.sens_state = 190, 1  # cooled down meanwhile, now heating
    await wait_until(lambda: sens.get_cur_temp() == 19.0, what="thermostat re-read")
    assert sens.get_state() == 1
    await c.disconnect()
    await gw.stop()


async def test_thermostat_event_triggers_full_status() -> None:
    gw, c, unit, _ = await setup()
    sens = c.get_units("SensUnit")[0]
    await wait_until(lambda: sens.get_cur_temp() == 20.5, what="thermostat status")
    assert sens.is_control_on()
    gw.sens_control = 0  # switched off on the bus
    gw.push(f"[69,0,{NODE},{SENS},9,0,0,0]")  # only the macro event arrives
    await wait_until(lambda: not sens.is_control_on(), what="on/off from re-read")
    await c.disconnect()
    await gw.stop()


async def test_units_available_without_waiting_for_sweep() -> None:
    gw = FakeGateway()
    await gw.start()
    c = PyDuotecno()

    c.fetch_json = fake_fetch_json
    await c.connect("127.0.0.1", gw.port, "secret")
    lamp = c.get_units("SwitchUnit")[0]
    t0 = asyncio.get_running_loop().time()
    await wait_until(lamp.is_available, what="lamp available")
    took = asyncio.get_running_loop().time() - t0
    assert took < ctl.SWEEP_GRACE - 1, f"waited for the sweep grace ({took:.1f}s)"
    motor = [*c.get_units("DuoswitchUnit")][0]
    assert not motor.is_available(), "a unit that never answered waits for the grace"
    assert 0x20 not in c.nodes, "disabled node must be skipped"
    await c.disconnect()
    await gw.stop()


async def test_virtual_and_control_semantics() -> None:
    gw, c, unit, _ = await setup()
    mood = [u for u in c.get_units("VirtualUnit") if u.unit == MOOD][0]
    assert mood.is_mood
    await wait_until(mood.is_available, what="mood available")
    assert not mood.is_on()
    gw.push(f"[69,0,{NODE},{MOOD},2,1,0,0]")  # answer to a 'set': bit did not move
    await asyncio.sleep(0.3)
    assert not mood.is_on(), "event 2 must be ignored on a virtual"
    gw.push(f"[69,0,{NODE},{MOOD},3,1,0,0]")  # press answer: the truth
    await wait_until(mood.is_on, what="event 3 sets the virtual")
    gw.push(f"[4,0,{NODE},{MOOD},7,0,0]")  # unreliable poll after that
    await asyncio.sleep(0.3)
    assert mood.is_on(), "a poll must not overwrite the press answer"
    # press sends a short press
    await mood.press()
    await wait_until(
        lambda: f"[168,2,{NODE},{MOOD}]" in gw.received, what="press frame"
    )
    # control unit: status 2 = error, not on; event 2 carries input state
    pir = [u for u in c.get_units("ControlUnit") if u.unit == MOTION][0]
    gw.push(f"[4,0,{NODE},{MOTION},3,0,2]")
    await wait_until(pir.is_error, what="control error")
    assert not pir.is_on()
    gw.push(f"[69,0,{NODE},{MOTION},2,0,0,0]")
    await wait_until(
        lambda: not pir.is_error() and not pir.is_on(), what="control event 2"
    )
    # motor position
    motor = c.get_units("DuoswitchUnit")[0]
    assert motor.is_closed() is None, "unknown position before any status"
    gw.push(f"[38,0,{NODE},{MOTOR},8,0,2]")
    await wait_until(lambda: motor.is_closed() is False, what="motor open")
    gw.push(f"[38,0,{NODE},{MOTOR},8,0,1]")
    await wait_until(lambda: motor.is_closed() is True, what="motor closed")
    await c.disconnect()
    await gw.stop()


async def test_waits_for_gateway_database_after_reboot() -> None:
    gw = FakeGateway()
    gw.db_state = 1  # gateway just rebooted: database busy
    await gw.start()
    c = PyDuotecno()

    c.fetch_json = fake_fetch_json
    connecting = asyncio.create_task(c.connect("127.0.0.1", gw.port, "secret"))
    await asyncio.sleep(1.0)
    assert not connecting.done(), "must wait for the database"
    assert not any(m.startswith("[209,3,") for m in gw.received), (
        "no status before ready"
    )
    gw.db_state = 2
    await asyncio.wait_for(connecting, 10)
    lamp = c.get_units("SwitchUnit")[0]
    await wait_until(lamp.is_available, what="lamp after database ready")
    await c.disconnect()
    await gw.stop()


async def test_sweep_repeats_after_not_ready_errors() -> None:
    gw, c, unit, _ = await setup()
    gw.drop_clients()
    await wait_until(lambda: not unit.is_available(), what="down")
    # Back with a database that says ready but still answers status with
    # "not ready" for a moment (the race the firmware notes warn about).
    gw.state = 0
    gw.db_state = 2
    flaky = {"left": 6}

    async def handle(reader, writer):
        gw.clients.append(writer)
        while line := await reader.readline():
            msg = line.decode().strip()
            gw.received.append(msg)
            if msg.startswith("[209,3,") and flaky["left"] > 0:
                flaky["left"] -= 1
                writer.write(b"[17,128]\n")
                continue
            if msg.startswith("[214,3,"):
                gw.logins += 1
                writer.write(b"[67,3,1]\n")
            elif msg == "[209,5]":
                writer.write(b"[64,5,2]\n")
            elif msg == "[215,1]":
                writer.write(b"[72,1]\n")
            elif msg.startswith(f"[209,3,{NODE},{UNIT},"):
                writer.write(f"[6,0,{NODE},{UNIT},2,0,{gw.state}]\n".encode())
            await writer.drain()

    port = gw.port
    await gw.stop()
    gw._handle = handle
    await gw.start(port)
    await wait_until(
        lambda: unit.is_available() and not unit.is_on(),
        timeout=15,
        what="state from the repeated sweep",
    )
    await c.disconnect()
    await gw.stop()


async def test_audio_unit() -> None:
    gw = FakeGateway()
    gw.audio_src = [2, 255, 255, 255]
    gw.audio_vol = [40, 25, 0, 0]
    await gw.start()
    c = PyDuotecno()
    c.fetch_json = fake_fetch_json
    await c.connect("127.0.0.1", gw.port, "secret")
    audio = c.get_units("AudioExtUnit")[0]
    assert [d["name"] for d in audio.destinations] == ["Office desk", "Office lounge"]
    assert audio.destinations[1]["max_volume"] == 50
    assert audio.source_names == {0: "Radio 1", 2: "MNM"}
    await wait_until(audio.is_available, what="audio status")
    assert (
        audio.is_playing(0) and audio.get_source(0) == 2 and audio.get_volume(0) == 40
    )
    assert not audio.is_playing(1) and audio.get_volume(1) == 25
    gw.audio_src = [255, 1, 255, 255]
    gw.push(gw.audio_packet())
    await wait_until(
        lambda: audio.is_playing(1) and not audio.is_playing(0), what="audio push"
    )
    await audio.set_volume(1, 30)
    await audio.select_source(0, 2)
    await wait_until(
        lambda: (
            f"[208,12,{NODE},{AUDIO},1,30]" in gw.received
            and f"[208,1,{NODE},{AUDIO},0,2]" in gw.received
        ),
        what="audio commands",
    )
    await c.disconnect()
    await gw.stop()


async def test_adjustable_virtual_raw_frames_and_link_events() -> None:
    gw, c, unit, _ = await setup()
    events: list[bool] = []
    c.on_connection_change(events.append)
    adj = [u for u in c.get_units("VirtualUnit") if u.unit == ADJUST][0]
    mood = [u for u in c.get_units("VirtualUnit") if u.unit == MOOD][0]
    assert adj.user_adjustable and not mood.user_adjustable
    await wait_until(adj.is_available, what="adjustable available")
    await adj.set_state(True)
    await wait_until(adj.is_on, what="switched on by a press")
    presses = gw.received.count(f"[168,2,{NODE},{ADJUST}]")
    await adj.set_state(True)  # already on: no press
    await asyncio.sleep(0.3)
    assert gw.received.count(f"[168,2,{NODE},{ADJUST}]") == presses
    await adj.set_state(False)
    await wait_until(lambda: not adj.is_on(), what="switched off")
    # raw CAN frames are skipped without upsetting anything
    gw.push("[122,1,57,255,255,255,98,39,4,1,5,48,134]")
    gw.push_state(0)
    await wait_until(lambda: not unit.is_on(), what="update after raw frame")
    # link events
    gw.drop_clients()
    await wait_until(lambda: events[-1:] == [False], what="down event")
    await wait_until(lambda: events[-1:] == [True], what="up event")
    await c.disconnect()
    await gw.stop()


async def test_pnp_watchdog_acknowledges_only_stuck_modules() -> None:
    ctl.PNP_STUCK_AFTER, ctl.PNP_GAP, ctl.PNP_REACK_AFTER = 1.0, 0.5, 60
    stuck = "[122,1,57,255,255,255,98,39,4,1,5,48,134]"  # 0x39, physical 0x053086
    brief = "[122,1,58,255,255,255,98,39,4,1,5,48,144]"  # answers a browse, then acknowledged
    ack = "[245,1,0,255,255,255,96,189,3,5,48,134]"
    gw, c, unit, _ = await setup()
    for i in range(30):  # 1.5 s of announcements
        gw.push(stuck)
        if i < 3:
            gw.push(brief)
        await asyncio.sleep(0.05)
    await wait_until(lambda: ack in gw.received, what="ack for the stuck module")
    for _ in range(20):  # keeps announcing: no second ack
        gw.push(stuck)
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.3)
    assert gw.received.count(ack) == 1, (
        "one acknowledgement per module per re-ack period"
    )
    assert not any(m.endswith("5,48,144]") for m in gw.received), (
        "a brief announcer is left alone"
    )
    await c.disconnect()
    await gw.stop()
    # switched off: nothing is sent
    gw, c, unit, _ = await setup()
    c.pnp_watchdog = False
    for _ in range(30):
        gw.push(stuck)
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.3)
    assert ack not in gw.received
    await c.disconnect()
    await gw.stop()
    ctl.PNP_STUCK_AFTER, ctl.PNP_GAP, ctl.PNP_REACK_AFTER = 300, 15, 600


async def test_wrong_password_and_no_orphan_reconnect() -> None:
    from duotecno.exceptions import InvalidPassword

    gw = FakeGateway()
    gw.password_ok = False
    await gw.start()
    c = PyDuotecno()
    c.fetch_json = fake_fetch_json
    try:
        await c.connect("127.0.0.1", gw.port, "wrong")
    except InvalidPassword:
        pass
    else:
        raise AssertionError("a refused password must raise InvalidPassword")
    # gateway drops during the first connect: connect fails, nothing keeps reconnecting
    gw.password_ok = True
    gw.db_state = 1  # connect() waits for the database...
    c2 = PyDuotecno()
    c2.fetch_json = fake_fetch_json
    task = asyncio.create_task(c2.connect("127.0.0.1", gw.port, "secret"))
    await asyncio.sleep(0.5)
    gw.drop_clients()  # ...and the gateway goes away meanwhile
    try:
        await asyncio.wait_for(task, 10)
    except (ConnectionError, OSError, TimeoutError):
        pass
    else:
        raise AssertionError("connect must fail when the link drops during it")
    logins = gw.logins
    await asyncio.sleep(1.5)
    assert gw.logins == logins, (
        "a failed connect() must not leave a reconnect loop behind"
    )
    assert c2.reconnectTask is None
    await gw.stop()


async def test_button_press_events() -> None:
    gw, c, unit, _ = await setup()
    button = [u for u in c.get_units("ControlUnit") if u.unit == BUTTON][0]
    pir = [u for u in c.get_units("ControlUnit") if u.unit == MOTION][0]
    events: list[str] = []
    pir_events: list[str] = []
    button.on_event(events.append)
    pir.on_event(pir_events.append)
    await wait_until(button.is_available, what="button available")
    assert events == [], "the startup status is not a press"
    gw.push(f"[4,0,{NODE},{BUTTON},3,0,1]")
    await asyncio.sleep(0.2)
    gw.push(f"[4,0,{NODE},{BUTTON},3,0,0]")
    await wait_until(lambda: "short_press" in events, what="short press")
    gw.push(f"[4,0,{NODE},{BUTTON},3,0,1]")
    await asyncio.sleep(1.0)
    gw.push(f"[4,0,{NODE},{BUTTON},3,0,0]")
    await wait_until(lambda: "long_press" in events, what="long press")
    assert events == [
        "pressed",
        "released",
        "short_press",
        "pressed",
        "released",
        "long_press",
    ], events
    await c.disconnect()
    await gw.stop()


TESTS = [
    test_button_press_events,
    test_wrong_password_and_no_orphan_reconnect,
    test_pnp_watchdog_acknowledges_only_stuck_modules,
    test_adjustable_virtual_raw_frames_and_link_events,
    test_audio_unit,
    test_waits_for_gateway_database_after_reboot,
    test_sweep_repeats_after_not_ready_errors,
    test_units_available_without_waiting_for_sweep,
    test_virtual_and_control_semantics,
    test_thermostat_event_triggers_full_status,
    test_thermostat_refreshed_after_reconnect,
    test_gateway_closes_socket,
    test_gateway_down_then_back,
    test_half_open_link_detected_by_heartbeat,
    test_empty_line_does_not_stop_reader,
    test_disconnect_stops_reconnecting,
    test_reconnect_from_a_write_failure,
]


# pytest entry points (plain functions wrapping the coroutines)
def test_all() -> None:
    for t in TESTS:
        asyncio.run(asyncio.wait_for(t(), 20))


if __name__ == "__main__":
    failed = 0
    for t in TESTS:
        try:
            asyncio.run(asyncio.wait_for(t(), 20))
            print(f"PASS {t.__name__}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"FAIL {t.__name__}: {type(e).__name__}: {e}")
    sys.exit(1 if failed else 0)
