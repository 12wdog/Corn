from pathlib import Path

from corn_py.file_import import import_file
from corn_py.tokenizer import Token, TokenKind, tokenize

def tokenize_test_program(file_name: str) -> list[Token]:
    program_path = Path(__file__).parent / "test_programs" / file_name
    program = import_file(program_path)
    return tokenize(program)

def assert_token_kinds(
    tokens: list[Token],
    expected_kinds: list[TokenKind],
) -> None:
    actual_kinds = [token.kind for token in tokens]

    if len(actual_kinds) != len(expected_kinds):
        actual = "\n".join(
            f"  {i:>2}: {kind.name}"
            for i, kind in enumerate(actual_kinds)
        )

        expected = "\n".join(
            f"  {i:>2}: {kind.name}"
            for i, kind in enumerate(expected_kinds)
        )

        raise AssertionError(
            f"Token count mismatch: "
            f"expected {len(expected_kinds)}, "
            f"got {len(actual_kinds)}\n\n"
            f"Actual tokens:\n{actual}\n\n"
            f"Expected tokens:\n{expected}"
        )

    for i, (actual, expected) in enumerate(
        zip(actual_kinds, expected_kinds)
    ):
        if actual != expected:
            raise AssertionError(
                f"Token {i}: "
                f"expected {expected.name}, "
                f"got {actual.name}"
            )
        
def test_tokenize_main_program_kinds() -> None:
    tokens = tokenize_test_program("01_main.corn")

    expected_kinds = [
        TokenKind.NEWLINE,
        TokenKind.BUILTIN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.NUMBER,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]

    assert_token_kinds(tokens, expected_kinds)

def test_tokenize_operations_program_kinds() -> None:
    tokens = tokenize_test_program("02_operations.corn")

    expected_kinds = [
        TokenKind.BUILTIN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.NUMBER,
        TokenKind.PLUS,
        TokenKind.NUMBER,
        TokenKind.STAR,
        TokenKind.NUMBER,
        TokenKind.MINUS,
        TokenKind.NUMBER,
        TokenKind.PERCENT,
        TokenKind.NUMBER,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]

    assert_token_kinds(tokens, expected_kinds)


def test_tokenize_args_program_kinds() -> None:
    tokens = tokenize_test_program("03_args.corn")

    expected_kinds = [
        TokenKind.IDENTIFIER,
        TokenKind.LPAREN,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.IDENTIFIER,
        TokenKind.RPAREN,
        TokenKind.EQUAL,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.PLUS,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.BUILTIN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.LPAREN,
        TokenKind.NUMBER,
        TokenKind.RPAREN,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]

    assert_token_kinds(tokens, expected_kinds)

def test_tokenize_namespace_program_kinds() -> None:
    tokens = tokenize_test_program("04_namespace.corn")

    expected_kinds = [
        TokenKind.IDENTIFIER,  # namespace
        TokenKind.IDENTIFIER,  # Foo
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.NEWLINE,

        TokenKind.INDENT,
        TokenKind.IDENTIFIER,  # bar
        TokenKind.LPAREN,
        TokenKind.IDENTIFIER,  # x
        TokenKind.COLON,
        TokenKind.IDENTIFIER,  # int
        TokenKind.RPAREN,
        TokenKind.EQUAL,
        TokenKind.IDENTIFIER,  # int
        TokenKind.COLON,
        TokenKind.NEWLINE,

        TokenKind.INDENT,
        TokenKind.IDENTIFIER,  # return
        TokenKind.IDENTIFIER,  # x
        TokenKind.PLUS,
        TokenKind.IDENTIFIER,  # x
        TokenKind.NEWLINE,

        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.DEDENT,

        TokenKind.BUILTIN,  # ~main
        TokenKind.COLON,
        TokenKind.NEWLINE,

        TokenKind.INDENT,
        TokenKind.IDENTIFIER,  # return
        TokenKind.IDENTIFIER,  # Foo
        TokenKind.DOT,
        TokenKind.IDENTIFIER,  # bar
        TokenKind.LPAREN,
        TokenKind.NUMBER,
        TokenKind.RPAREN,
        TokenKind.NEWLINE,

        TokenKind.DEDENT,
        TokenKind.EOF,
    ]

    assert_token_kinds(tokens, expected_kinds)

def test_tokenize_pointers() -> None:
    tokens = tokenize_test_program("06_pointers.corn")

    expected_kinds = [
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.NEWLINE,

        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,

        TokenKind.NEWLINE,
        TokenKind.DEDENT,

        TokenKind.BUILTIN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,

        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.EQUAL,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,

        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.WALRUS,
        TokenKind.LARROW,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,

        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.EQUAL,
        TokenKind.RARROW,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,

        TokenKind.DEDENT,
        TokenKind.EOF,
    ]

    assert_token_kinds(tokens, expected_kinds)