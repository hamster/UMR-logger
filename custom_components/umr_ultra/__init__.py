"""UMR Ultra integration."""
from __future__ import annotations

import ssl

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import CONF_HOST, CONF_PASSWORD, DOMAIN
from .coordinator import UMRApiError, UMRClient, UMRCoordinator

PLATFORMS = ["sensor"]

_SSL = ssl.create_default_context()
_SSL.check_hostname = False
_SSL.verify_mode = ssl.CERT_NONE


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    host     = entry.data[CONF_HOST]
    password = entry.data[CONF_PASSWORD]

    connector = aiohttp.TCPConnector(ssl=_SSL)
    session   = aiohttp.ClientSession(connector=connector)
    client    = UMRClient(host, password, session)

    try:
        await client.login()
    except UMRApiError as err:
        await session.close()
        raise ConfigEntryNotReady(f"Cannot connect to UMR Ultra at {host}: {err}") from err

    coordinator = UMRCoordinator(hass, client)
    coordinator.config_entry = entry
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    entry.async_on_unload(session.close)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unloaded
