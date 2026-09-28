from pathlib import Path

import pytest

from corn_py.file_import import import_file


def test_import_file_returns_file_contents(tmp_path: Path) -> None:
    source = tmp_path / "program.corn"
    source.write_text("print(42)\n", encoding="utf-8")

    assert import_file(source) == "print(42)\n"


def test_import_file_reads_existing_program() -> None:
    source = Path(__file__).parent / "test_programs" / "01_main.corn"

    assert import_file(source).splitlines() == ["", "~main:", "    return 0"]


def test_import_file_raises_for_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        import_file(tmp_path / "missing.corn")

