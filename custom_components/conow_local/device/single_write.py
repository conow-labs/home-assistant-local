"""Single-register writes used when the entry opts out of the group guard."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from ..maps import model as map_model

try:  # HA keeps the running script/automation stack in this context var.
    from homeassistant.helpers.script import script_stack_cv
except ImportError:  # pragma: no cover - older HA without the context var
    script_stack_cv = None


def user_initiated(entity) -> bool:
    """Return whether this write was started by a person, not automation.

    The device page and other direct UI controls call the entity service with
    the logged-in user's context, outside any script or automation, so they
    stay refused.  A call made inside a script or automation (including a
    script started manually from the UI) runs with a non-empty script stack,
    and automation-run calls carry no user at all, so those are allowed.
    """
    context = getattr(entity, "_context", None)
    if context is None or not context.user_id:
        return False
    if context.parent_id is not None:
        return False
    if script_stack_cv is not None and script_stack_cv.get():
        return False
    return True


async def async_write_single_register(
    hass: HomeAssistant,
    entry: ConfigEntry,
    register: map_model.PanelRegister,
    value: Any,
) -> None:
    """Encode and send one register, then refresh the entity's state.

    Only reachable when ``allow_single_writes`` is enabled: the grouping panel
    remains the path that keeps a whole group consistent.
    """
    coordinator = getattr(entry, "runtime_data", None)
    if coordinator is None:
        raise HomeAssistantError(
            "Conow Local: the device is not loaded, cannot write"
        )
    try:
        words = map_model.encode_value(register, value)
    except ValueError as err:
        raise HomeAssistantError(f"Conow Local: {err}") from err
    await coordinator.async_write_panel_ops([(register.address, words)])
    await coordinator.async_request_refresh()
