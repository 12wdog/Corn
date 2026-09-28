import pytest
from corn_py.span import Span, Position

def test_position_ordering() -> None:
    assert Position(1, 1) < Position(1, 2)
    assert Position(1, 2) < Position(2, 1)
    assert Position(2, 1) > Position(1, 99)
    assert Position(3, 4) == Position(3, 4)

def test_span_rejects_reversed_positions() -> None:
    with pytest.raises(ValueError):
        Span(
            Position(2, 5),
            Position(2, 4),
        )

def test_span_addition() -> None:
    first = Span(
        Position(1, 5),
        Position(1, 10),
    )

    second = Span(
        Position(2, 3),
        Position(2, 8),
    )

    assert first + second == Span(
        Position(1, 5),
        Position(2, 8),
    )