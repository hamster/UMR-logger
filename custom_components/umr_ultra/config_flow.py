"""Config flow for UMR Ultra integration."""
from __future__ import annotations

import logging
import ssl

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResult

from .const import CONF_HOST, CONF_PASSWORD, DEFAULT_HOST, DOMAIN
from .coordinator import UMRAuthError, UMRApiError, UMRClient

_LOGGER = logging.getLogger(__name__)

_SSL = ssl.create_default_context()
_SSL.check_hostname = False
_SSL.verify_mode = ssl.CERT_NONE

STEP_USER_SCHEMA = vol.Schema({
    vol.Required(CONF_HOST, default=DEFAULT_HOST): str,
    vol.Required(CONF_PASSWORD): str,
})


class UMRConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for UMR Ultra."""

    VERSION = 1

    async def async_step_user(self, user_input: dict | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host     = user_input[CONF_HOST].strip().rstrip("/")
            password = user_input[CONF_PASSWORD]

            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            connector = aiohttp.TCPConnector(ssl=_SSL)
            async with aiohttp.ClientSession(connector=connector) as session:
                client = UMRClient(host, password, session)
                try:
                    await client.login()
                except UMRAuthError:
                    errors["base"] = "invalid_auth"
                except UMRApiError:
                    errors["base"] = "cannot_connect"
                except Exception:
                    _LOGGER.exception("Unexpected error during config flow")
                    errors["base"] = "unknown"

            if not errors:
                return self.async_create_entry(
                    title=f"UMR Ultra ({host})",
                    data={CONF_HOST: host, CONF_PASSWORD: password},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
            errors=errors,
        )
