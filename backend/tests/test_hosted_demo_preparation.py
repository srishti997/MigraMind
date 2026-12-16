"""Disconnected synthetic transition checks; no database or network access."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app.hosted_demo_presets import (
    InvalidTransition, MAX_ACTIONS, MAX_RECORDS, PRESETS, SandboxState, transition,
)


def test_visitor_states_are_immutable_and_independent():
    first, second = SandboxState(), SandboxState()
    updated = transition(first, {'action': 'add', 'preset': 'episode_example'})
    assert first.records == second.records == ()
    assert updated.records == ('episode_example',) and updated.actions == 1
    assert transition(updated, {'action': 'remove', 'preset': 'episode_example'}) == SandboxState((), 2)


@pytest.mark.parametrize('command', [
    {}, {'action': 'add'}, {'action': 'add', 'preset': 'episode_example', 'notes': 'private'},
    {'action': 'add', 'preset': 'person-provided'}, {'action': 'delete', 'preset': 'episode_example'},
    {'action': 'add', 'preset': ['episode_example']}, {'action': True, 'preset': 'episode_example'},
    {'action': 'add', 'preset': {'text': 'private'}}, None,
])
def test_rejects_free_text_extra_fields_and_invalid_types(command):
    with pytest.raises(InvalidTransition):
        transition(SandboxState(), command)


def test_limits_cannot_be_evaded_by_removal():
    state = SandboxState()
    for _ in range(MAX_RECORDS):
        state = transition(state, {'action': 'add', 'preset': 'wellness_example'})
    with pytest.raises(InvalidTransition):
        transition(state, {'action': 'add', 'preset': 'wellness_example'})
    state = SandboxState(('episode_example',), MAX_ACTIONS - 1)
    state = transition(state, {'action': 'remove', 'preset': 'episode_example'})
    with pytest.raises(InvalidTransition):
        transition(state, {'action': 'add', 'preset': 'episode_example'})


@pytest.mark.parametrize('state', [
    SandboxState(('untrusted text',), 0), SandboxState((), True), SandboxState((), -1),
    SandboxState(('episode_example',) * (MAX_RECORDS + 1), 0),
    SandboxState((), MAX_ACTIONS + 1),
])
def test_malformed_or_tampered_state_is_rejected(state):
    with pytest.raises(InvalidTransition):
        transition(state, {'action': 'add', 'preset': 'episode_example'})


def test_preset_catalogue_is_immutable_and_removal_requires_a_record():
    with pytest.raises(TypeError):
        PRESETS['other'] = ('episode', 'not allowed')
    with pytest.raises(InvalidTransition):
        transition(SandboxState(), {'action': 'remove', 'preset': 'episode_example'})


def test_render_entrypoint_fails_closed_without_importing_app_or_database():
    backend = Path(__file__).resolve().parents[1]
    env = {**os.environ, 'APP_ENV': 'production', 'DATA_MODE': 'local',
           'DATABASE_URL': 'not-a-database-url', 'PYTHON_DOTENV_DISABLED': '1'}
    result = subprocess.run([sys.executable, '-m', 'app.render_serve'], cwd=backend,
                            env=env, capture_output=True, text=True, timeout=10)
    assert result.returncode != 0
    assert 'Hosted demo startup is disabled' in result.stderr
    assert 'not-a-database-url' not in result.stderr
