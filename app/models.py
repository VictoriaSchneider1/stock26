from dataclasses import dataclass


@dataclass(frozen=True)
class RunSummary:
    id: int
    source: str
    metrics: dict
    created: object
