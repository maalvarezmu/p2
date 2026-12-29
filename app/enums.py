from enum import Enum

class StatusEnum(str, Enum):
    """Lifecycle of a submission."""

    QUEUED = "queued"
    JUDGING = "judging"
    DONE = "done"
    ERROR = "error"  

class VerdictEnum(str, Enum):
    """Final judging result. Null until status is DONE."""

    AC = "AC"   # Accepted
    WA = "WA"   # Wrong Answer
    TLE = "TLE"  # Time Limit Exceeded
    MLE = "MLE"  # Memory Limit Exceeded
    RE = "RE"   # Runtime Error
    CE = "CE"   # Compile Error
