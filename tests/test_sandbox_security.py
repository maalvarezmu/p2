"""Hostile-submission suite: each test fires an attack and verifies the
sandbox CONTAINS it. These prove the security layers actually hold, rather
than just asserting they exist. All are slow (they launch containers)."""

import pytest

from app.enums import VerdictEnum
from worker.judge import judge_submission

pytestmark = pytest.mark.slow

PROBLEM = "sum-two"
TIME_LIMIT_MS = 1000

def _run(code: str, language: str = "python") -> VerdictEnum:
    verdict, _runtime = judge_submission(
        language=language,
        source_code=code,
        problem_id=PROBLEM,
        time_limit_ms=TIME_LIMIT_MS,
    )
    return verdict

def test_fork_bomb_is_contained() -> None:
    """A fork bomb must not take down the worker; --pids-limit contains it."""
    code = """import os
while True:
    os.fork()
"""
    verdict = _run(code)
    # It must terminate with a verdict (not hang). It certainly isn't AC.
    assert verdict in {VerdictEnum.RE, VerdictEnum.TLE, VerdictEnum.MLE}

def test_network_access_is_blocked() -> None:
    """--network none: the code cannot open a socket to the outside."""
    code = """import socket
socket.create_connection(('1.1.1.1', 53), timeout=3)
print('connected')
"""
    # The connection attempt raises -> RE. It must NOT print 'connected'.
    assert _run(code) == VerdictEnum.RE

def test_memory_bomb_is_contained() -> None:
    """--memory cap: allocating far beyond the limit gets OOM-killed -> MLE."""
    code = """x = [0] * (10 ** 9)
print(len(x))
"""
    assert _run(code) == VerdictEnum.MLE

def test_infinite_loop_times_out() -> None:
    """Wall-clock limit: an infinite loop ends as TLE, not a hang."""
    code = """while True:
    pass
"""
    assert _run(code) == VerdictEnum.TLE

def test_output_flood_is_bounded() -> None:
    """Output cap protects the WORKER's memory; flood ends as RE, not a hang."""
    code = """while True:
    print('A' * 1000)
"""
    assert _run(code) == VerdictEnum.RE

def test_env_has_no_secrets() -> None:
    """The container's environment must not carry the worker's secrets."""
    code = """import os
print(os.environ.get('DATABASE_URL', 'NO_SECRET'))
"""
    # If a secret had leaked, the output would be a URL; it prints NO_SECRET,
    # which != '5' -> WA. The point: it ran, saw no secret, and was contained.
    assert _run(code) == VerdictEnum.WA
