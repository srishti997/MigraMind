"""Pure, disconnected building blocks for a future fictional hosted sandbox.

This module exposes no route, persistence, session, clock or authorization. A
successful transition is not sufficient to authorize or deploy a demo.
"""
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


# Values are entirely server-owned. Clients may send only these opaque keys.
PRESETS = MappingProxyType({
    'episode_example': ('episode', 'Fictional episode example'),
    'wellness_example': ('wellness', 'Fictional wellness example'),
    'checkin_example': ('checkin', 'Fictional check-in example'),
})
MAX_RECORDS = 6
MAX_ACTIONS = 24


class InvalidTransition(ValueError):
    """A command or state is not in the bounded fictional language."""


@dataclass(frozen=True)
class SandboxState:
    """A single visitor's transient state, not a shared store or identity."""

    records: tuple[str, ...] = ()
    actions: int = 0


def transition(state: SandboxState, command: Mapping[str, object]) -> SandboxState:
    """Add or remove one server-owned preset with no client-supplied content.

    Duplicates are permitted: removal deletes the first matching occurrence.
    Every accepted operation, including removal, consumes the action budget.
    Atomicity and per-visitor isolation must be enforced by any future store.
    """
    if (not isinstance(state, SandboxState) or type(state.records) is not tuple
            or type(state.actions) is not int or not 0 <= state.actions <= MAX_ACTIONS
            or len(state.records) > MAX_RECORDS
            or any(type(item) is not str or item not in PRESETS for item in state.records)):
        raise InvalidTransition('Invalid sandbox state')
    if type(command) is not dict or set(command) != {'action', 'preset'}:
        raise InvalidTransition('Invalid command shape')
    action, preset = command['action'], command['preset']
    if type(action) is not str or action not in ('add', 'remove'):
        raise InvalidTransition('Invalid action')
    if type(preset) is not str or preset not in PRESETS:
        raise InvalidTransition('Invalid preset')
    if state.actions >= MAX_ACTIONS:
        raise InvalidTransition('Action limit reached')
    records = list(state.records)
    if action == 'add':
        if len(records) >= MAX_RECORDS:
            raise InvalidTransition('Record limit reached')
        records.append(preset)
    else:
        if preset not in records:
            raise InvalidTransition('Preset not present')
        records.remove(preset)
    return SandboxState(records=tuple(records), actions=state.actions + 1)
