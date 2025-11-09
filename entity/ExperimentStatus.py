from enum import Enum

class ExperimentState(Enum):
    NOT_STARTED = "NOT_STARTED"
    PREPARING = "PREPARING"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    ENDED = "ENDED"
    ERROR = "ERROR"
