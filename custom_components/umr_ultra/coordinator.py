"""UMR Ultra DataUpdateCoordinator and async API client."""
from __future__ import annotations

import json
import logging
import ssl
from datetime import timedelta

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, SCAN_INTERVAL, SESSION_TIMEOUT, STATUS_EVERY, USERNAME

_LOGGER = logging.getLogger(__name__)

_SSL_CONTEXT = ssl.create_default_context()
_SSL_CONTEXT.check_hostname = False
_SSL_CONTEXT.verify_mode = ssl.CERT_NONE


class UMRApiError(Exception):
    pass


class UMRAuthError(UMRApiError):
    pass


class UMRClient:
    """Async API client for the UMR Ultra local portal."""

    def __init__(self, host: str, password: str, session: aiohttp.ClientSession) -> None:
        self._host = host
        self._password = password
        self._session = session
        self._token: str | None = None
        self._session_url = f"https://{host}/ubus/call/session"
        self._data_url = f"https://{host}/ubus/call/uimqtt"

    async def login(self) -> None:
        body = json.dumps({
            "jsonrpc": "2.0",
            "method": "login",
            "params": {"username": USERNAME, "password": self._password, "timeout": SESSION_TIMEOUT},
        })
        try:
            async with self._session.post(
                self._session_url,
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                data=body,
                ssl=_SSL_CONTEXT,
            ) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
        except aiohttp.ClientError as err:
            raise UMRApiError(f"Connection error: {err}") from err

        if err_obj := data.get("error"):
            code = err_obj.get("code")
            if code == 6:  # Permission denied
                raise UMRAuthError("Invalid password")
            raise UMRApiError(f"Login error: {err_obj}")

        self._token = data["result"]["ubus_rpc_session"]

    async def _call(self, method: str, params: dict | None = None) -> dict:
        if not self._token:
            await self.login()

        body = json.dumps({"jsonrpc": "2.0", "method": method, "params": params or {}})
        try:
            async with self._session.post(
                self._data_url,
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Authorization": f"Bearer {self._token}",
                },
                data=body,
                ssl=_SSL_CONTEXT,
            ) as resp:
                resp.raise_for_status()
                data = await resp.json(content_type=None)
        except aiohttp.ClientError as err:
            raise UMRApiError(f"Connection error: {err}") from err

        if err_obj := data.get("error"):
            code = err_obj.get("code")
            if code in (-32002, 6):  # AccessDenied / PermissionDenied
                self._token = None
                raise UMRAuthError("Session expired")
            raise UMRApiError(f"API error ({method}): {err_obj}")

        return data.get("result", {})

    async def call_with_reauth(self, method: str, params: dict | None = None) -> dict:
        try:
            return await self._call(method, params)
        except UMRAuthError:
            await self.login()
            return await self._call(method, params)

    async def get_device_info(self) -> dict:
        return await self.call_with_reauth("GetDeviceInfo")


class UMRCoordinator(DataUpdateCoordinator):
    """Polls InfoHighDump every SCAN_INTERVAL seconds and GetDeviceStatus every ~60s."""

    def __init__(self, hass: HomeAssistant, client: UMRClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL),
        )
        self.client = client
        self._poll_count = 0
        self._device_status: dict = {}
        self._hw_info: dict = {}

    @property
    def fw_version(self) -> str | None:
        return self._hw_info.get("fw_version") or self._hw_info.get("version") or None

    async def _async_update_data(self) -> dict:
        self._poll_count += 1

        try:
            high = await self.client.call_with_reauth("InfoHighDump")
        except UMRAuthError as err:
            raise ConfigEntryAuthFailed from err
        except UMRApiError as err:
            raise UpdateFailed(str(err)) from err

        if not self._hw_info:
            try:
                self._hw_info = await self.client.call_with_reauth("GetDeviceInfo")
            except UMRApiError:
                pass  # non-fatal; device card will just omit firmware version

        if self._poll_count % STATUS_EVERY == 0 or not self._device_status:
            try:
                self._device_status = await self.client.call_with_reauth("GetDeviceStatus")
            except UMRApiError:
                pass  # non-fatal; keep last value

        client_numbers = high.get("client_numbers", 0)
        wifi_clients   = high.get("wifi_clients", 0)

        return {
            **high,
            "wired_clients":  max(0, client_numbers - wifi_clients),
            "lte_state_str":  self._device_status.get("lte", {}).get("state", ""),
            "lte_inet":       self._device_status.get("inet_source", {}).get("lte", ""),
            "online":         self._device_status.get("online", None),
        }
