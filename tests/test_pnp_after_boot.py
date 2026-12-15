"""The plug-and-play watchdog also works right after the computer has booted."""

from unittest.mock import AsyncMock, patch

from duotecno import controller as controller_module
from duotecno.controller import PyDuotecno

STUCK = "122,1,57,255,255,255,98,39,4,1,5,48,134"
ACK = "[245,1,0,255,255,255,96,189,3,5,48,134]"


async def test_first_acknowledgement_after_boot() -> None:
    """time.monotonic() counts from boot on Linux: never acknowledged is not 0."""
    controller = PyDuotecno()
    controller.write = AsyncMock()
    with patch.object(controller_module.time, "monotonic") as clock:
        # Announces every 10 s, from 20 s after boot
        for uptime in range(20, 20 + controller_module.PNP_STUCK_AFTER, 10):
            clock.return_value = float(uptime)
            controller._pnp_announcement(STUCK)
        assert not controller._pnp[0x053086]["acked"] > 0
        clock.return_value = 20.0 + controller_module.PNP_STUCK_AFTER
        controller._pnp_announcement(STUCK)
        tasks = list(getattr(controller, "_pnp_tasks", ()))
        # Keeps announcing: no second acknowledgement yet
        clock.return_value += 10
        controller._pnp_announcement(STUCK)
    for task in tasks:
        await task
    controller.write.assert_awaited_once_with(ACK)
