"""fetch_json: uses the caller's aiohttp session and never closes it."""

import asyncio
from unittest.mock import patch

import aiohttp
from aiohttp import web
import pytest

from duotecno import controller as controller_module
from duotecno.controller import PyDuotecno


@pytest.fixture
async def url():
    """A local web server with a JSON file (with byte-order mark) and a slow one."""

    async def info(request):
        return web.Response(body=b'\xef\xbb\xbf{"ok": true}')

    async def slow(request):
        await asyncio.sleep(5)
        return web.Response(body=b"{}")

    app = web.Application()
    app.router.add_get("/info.json", info)
    app.router.add_get("/slow.json", slow)
    runner = web.AppRunner(app, shutdown_timeout=0.1)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}"
    await runner.cleanup()


async def test_uses_given_session(url):
    async with aiohttp.ClientSession() as session:
        controller = PyDuotecno(session=session)
        with patch.object(
            controller_module.aiohttp,
            "ClientSession",
            side_effect=AssertionError("opened its own session"),
        ):
            assert await controller.fetch_json(f"{url}/info.json") == {"ok": True}
            assert await controller.fetch_json(f"{url}/info.json") == {"ok": True}
        await controller.disconnect()
        assert not session.closed


async def test_own_session_without_one(url):
    assert await PyDuotecno().fetch_json(f"{url}/info.json") == {"ok": True}


@pytest.mark.parametrize("shared", [True, False])
async def test_timeout_still_applies(url, shared):
    async with aiohttp.ClientSession() as session:
        controller = PyDuotecno(session=session if shared else None)
        with patch.object(controller_module, "JSON_TIMEOUT", 0.2):
            with pytest.raises(asyncio.TimeoutError):
                await controller.fetch_json(f"{url}/slow.json")
