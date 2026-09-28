from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Position:
    line: int
    column: int


@dataclass(frozen=True)
class Span:
    start: Position
    end: Position

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError(
                f"span end {self.end} cannot be before start {self.start}"
            )

    def __add__(self, other: "Span") -> "Span":
        return Span(
            start=min(self.start, other.start),
            end=max(self.end, other.end),
        )