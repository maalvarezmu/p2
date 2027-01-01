from app.enums import VerdictEnum
from worker.judge import judge_submission

import pytest

pytestmark = pytest.mark.slow  

# Correct solutions to the seeded problems.
PY_SUM = "a,b=map(int,input().split());print(a+b)"
CPP_SUM = """
#include <iostream>
int main(){ int a,b; std::cin>>a>>b; std::cout<<a+b<<"\\n"; }
"""
PY_REVERSE = "print(input()[::-1])"

def _judge(language: str, code: str, problem_id: str) -> VerdictEnum:
    """Helper: judge and return only the verdict."""
    verdict, _runtime = judge_submission(
        language=language,
        source_code=code,
        problem_id=problem_id,
        time_limit_ms=2000,
    )
    return verdict

# --- Accepted ---

def test_python_correct_is_ac() -> None:
    assert _judge("python", PY_SUM, "sum-two") == VerdictEnum.AC

def test_cpp_correct_is_ac() -> None:
    assert _judge("cpp", CPP_SUM, "sum-two") == VerdictEnum.AC

def test_correct_on_second_problem_is_ac() -> None:
    assert _judge("python", PY_REVERSE, "reverse-string") == VerdictEnum.AC

# --- Wrong Answer ---

def test_wrong_answer() -> None:
    # Multiplies instead of adding.
    assert _judge("python", "a,b=map(int,input().split());print(a*b)", "sum-two") == VerdictEnum.WA

# --- Runtime Error ---

def test_runtime_error() -> None:
    assert _judge("python", "raise Exception()", "sum-two") == VerdictEnum.RE

# --- Compile Error (C++ only) ---

def test_compile_error() -> None:
    assert _judge("cpp", "int main(){ not valid c++ }", "sum-two") == VerdictEnum.CE

# --- Time Limit Exceeded ---

def test_time_limit_exceeded() -> None:
    verdict, _ = judge_submission(
        language="python",
        source_code="while True: pass",
        problem_id="sum-two",
        time_limit_ms=500,  # short limit so the test is quick
    )
    assert verdict == VerdictEnum.TLE

# --- Unsupported language ---

def test_unsupported_language_raises() -> None:
    import pytest
    with pytest.raises(ValueError):
        judge_submission(
            language="rust",
            source_code="fn main(){}",
            problem_id="sum-two",
            time_limit_ms=1000,
        )
