from pathlib import Path

import pytest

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
        
def assert_token_text_sequence(
    tokens: list[Token],
    expected_texts: list[str],
) -> None:
    actual_texts = [token.text for token in tokens]
    position = 0

    for expected in expected_texts:
        try:
            position = actual_texts.index(expected, position) + 1
        except ValueError as error:
            raise AssertionError(
                f"expected token text {expected!r} after token "
                f"{position - 1}, got {actual_texts[position:]!r}"
            ) from error


@pytest.mark.parametrize(
    ("file_name", "expected_texts"),
    [
        (
            "10_tuple.corn",
            ["Tuple", "<", "int", ",", "String", ">", "var", "num", "str"],
        ),
        (
            "11_errors.corn",
            [
                "Error",
                "ErrorType",
                "InvalidArgumentError",
                ".",
                "message",
                "err",
                ".",
                "panic",
            ],
        ),
        (
            "12_program_args.corn",
            ["~main", "args", "String", "[", "]", "args", ".", "size"],
        ),
        (
            "13_builtin_types.corn",
            [
                "int_arr1",
                "int",
                "[",
                "5",
                "]",
                "List",
                "<",
                "int",
                ">",
                "Dictionary",
            ],
        ),
        (
            "15_struct_functions.corn",
            [
                "struct",
                "Foo",
                "~create",
                "self",
                ".",
                "bar",
                "add",
                "view",
                "new",
            ],
        ),
        (
            "16_extend.corn",
            [
                "struct",
                "Foo",
                "bar",
                "foo_func",
                "struct",
                "Baz",
                "extends",
                "Foo",
                "baz_func",
            ],
        ),
        (
            "17_type.corn",
            [
                "type",
                "Animal",
                "Dog",
                "struct",
                "Cat",
                "self",
                "is",
                "do_action",
                "owned",
            ],
        ),
        (
            "18_enums.corn",
            [
                "enum",
                "FooEnum",
                "BarEnum",
                "~iota",
                "Mask",
                "FooStruct",
                "foo_enum",
                "bar_enum",
                "Foo",
                "Bar",
            ],
        ),
    ],
)
def test_tokenize_new_language_features(
    file_name: str,
    expected_texts: list[str],
) -> None:
    tokens = tokenize_test_program(file_name)

    assert tokens[-1].kind is TokenKind.EOF
    assert_token_text_sequence(tokens, expected_texts)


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


def test_tokenize_newlines_inside_delimiters_without_indentation_tokens() -> None:
    tokens = tokenize(
        "value = (\n"
        "        first\n"
        "            second\n"
        "    )\n"
    )

    assert_token_kinds(
        tokens,
        [
            TokenKind.IDENTIFIER,
            TokenKind.EQUAL,
            TokenKind.LPAREN,
            TokenKind.NEWLINE,
            TokenKind.IDENTIFIER,
            TokenKind.NEWLINE,
            TokenKind.IDENTIFIER,
            TokenKind.NEWLINE,
            TokenKind.RPAREN,
            TokenKind.NEWLINE,
            TokenKind.EOF,
        ],
    )


def test_tokenize_implicit_function_program_kinds() -> None:
    tokens = tokenize_test_program("07_implicit_functions.corn")

    expected_kinds = [
        TokenKind.IDENTIFIER,
        TokenKind.LPAREN,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.IDENTIFIER,
        TokenKind.RPAREN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.LPAREN,
        TokenKind.NUMBER,
        TokenKind.RPAREN,
        TokenKind.NEWLINE,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.BUILTIN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.LPAREN,
        TokenKind.RPAREN,
        TokenKind.NEWLINE,
        TokenKind.IDENTIFIER,
        TokenKind.NUMBER,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]

    assert_token_kinds(tokens, expected_kinds)

def test_tokenize_multi_file_namespace_program_kinds() -> None:
    tokens = tokenize_test_program("08A_multi_file.corn")

    expected_kinds = [
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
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
        TokenKind.DEDENT,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]

    assert_token_kinds(tokens, expected_kinds)

def test_tokenize_local_include_program_kinds_and_texts() -> None:
    tokens = tokenize_test_program("08B_multi_file.corn")

    expected_kinds = [
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.DOT,
        TokenKind.SLASH,
        TokenKind.NUMBER,
        TokenKind.DOT,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.NEWLINE,
        TokenKind.BUILTIN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.DOT,
        TokenKind.IDENTIFIER,
        TokenKind.LPAREN,
        TokenKind.NUMBER,
        TokenKind.RPAREN,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]
    expected_texts = [
        "include", "Foo", "from", ".", "/", "08A_multi_file", ".", "corn",
        "\n", "\n", "~main", ":", "\n", "    ", "return", "Foo", ".",
        "bar", "(", "5", ")", "\n", "", "",
    ]

    assert_token_kinds(tokens, expected_kinds)
    assert [token.text for token in tokens] == expected_texts

def test_tokenize_standard_implicit_include_program() -> None:
    tokens = tokenize_test_program("09_standard.corn")

    expected_kinds = [
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.IDENTIFIER,
        TokenKind.NEWLINE,
        TokenKind.NEWLINE,
        TokenKind.BUILTIN,
        TokenKind.COLON,
        TokenKind.NEWLINE,
        TokenKind.INDENT,
        TokenKind.IDENTIFIER,
        TokenKind.DOT,
        TokenKind.IDENTIFIER,
        TokenKind.LPAREN,
        TokenKind.STRING,
        TokenKind.RPAREN,
        TokenKind.NEWLINE,
        TokenKind.IDENTIFIER,
        TokenKind.NUMBER,
        TokenKind.NEWLINE,
        TokenKind.DEDENT,
        TokenKind.EOF,
    ]
    expected_texts = [
        "include", "from", "Standard", "\n", "\n", "~main", ":", "\n",
        "    ", "IO", ".", "print", "(", "Hello, World!", ")", "\n",
        "return", "0", "\n", "", "",
    ]

    assert_token_kinds(tokens, expected_kinds)
    assert [token.text for token in tokens] == expected_texts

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