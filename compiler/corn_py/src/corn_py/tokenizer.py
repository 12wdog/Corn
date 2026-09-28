from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto

from .span import Span, Position


class TokenKind(Enum):
    # Names / literals
    IDENTIFIER = auto()
    BUILTIN = auto()
    NUMBER = auto()
    STRING = auto()

    # Layout
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()
    EOF = auto()

    # Delimiters
    LPAREN = auto()
    RPAREN = auto()
    LBRACKET = auto()
    RBRACKET = auto()
    LBRACE = auto()
    RBRACE = auto()

    # Punctuation
    DOT = auto()
    COMMA = auto()
    COLON = auto()

    # Arithmetic
    PLUS = auto()
    MINUS = auto()
    STAR = auto()
    SLASH = auto()
    PERCENT = auto()

    # Assignment
    EQUAL = auto()
    PLUS_EQUAL = auto()
    MINUS_EQUAL = auto()
    STAR_EQUAL = auto()
    SLASH_EQUAL = auto()
    PERCENT_EQUAL = auto()

    # Increment / decrement
    PLUS_PLUS = auto()
    MINUS_MINUS = auto()

    # Comparison
    EQUAL_EQUAL = auto()
    NOT_EQUAL = auto()
    LESS = auto()
    LESS_EQUAL = auto()
    GREATER = auto()
    GREATER_EQUAL = auto()

    # Other operators
    WALRUS = auto()       # :=
    ARROW = auto()        # ->


@dataclass(frozen=True)
class Token:
    kind: TokenKind
    text: str
    span: Span

    def is_kind(self, kind: TokenKind) -> bool:
        return self.kind == kind

    def is_text(self, text: str) -> bool:
        return self.text == text


class TokenStream:
    def __init__(self, tokens: list[Token]):
        self.tokens = list(tokens)
        self.index = 0

    def current(self) -> Token:
        return self.peek(0)

    def peek(self, offset: int = 0) -> Token:
        index = self.index + offset

        if index >= len(self.tokens):
            return self.tokens[-1]

        return self.tokens[index]

    def advance(self) -> Token:
        token = self.current()

        if token.kind is not TokenKind.EOF:
            self.index += 1

        return token

    @staticmethod
    def _format_kinds(kinds: tuple[TokenKind, ...]) -> str:
        return ", ".join(kind.name for kind in kinds)

    @staticmethod
    def _format_texts(texts: tuple[str, ...]) -> str:
        return ", ".join(repr(text) for text in texts)

    def is_kind(self, kind: TokenKind) -> bool:
        return self.current().kind is kind

    def is_text(self, text: str) -> bool:
        return self.current().text == text

    def match_kind(self, *kinds: TokenKind) -> bool:
        return self.current().kind in kinds

    def match_text(self, *texts: str) -> bool:
        return self.current().text in texts

    def consume_kind(self, kind: TokenKind) -> Token | None:
        if self.is_kind(kind):
            return self.advance()

        return None

    def consume_text(self, text: str) -> Token | None:
        if self.is_text(text):
            return self.advance()

        return None

    def expect_kind(self, *kinds: TokenKind) -> Token:
        if not kinds:
            raise TypeError("expect_kind() requires at least one TokenKind")

        token = self.current()

        if token.kind not in kinds:
            raise SyntaxError(
                f"expected token kind to be one of "
                f"{self._format_kinds(tuple(kinds))}, got "
                f"{token.kind.name} at "
                f"{token.span.start.line}:{token.span.start.column}"
            )

        return self.advance()

    def expect_text(self, *texts: str) -> Token:
        if not texts:
            raise TypeError("expect_text() requires at least one text value")

        token = self.current()

        if token.text not in texts:
            raise SyntaxError(
                f"expected token text to be one of "
                f"{self._format_texts(tuple(texts))}, got "
                f"{token.text!r} at "
                f"{token.span.start.line}:{token.span.start.column}"
            )

        return self.advance()


class Tokenizer:
    EOF_CHAR = "\0"

    # Tabs are expanded to eight columns.
    TAB_WIDTH = 8

    OPERATORS: dict[str, TokenKind] = {
        # Longest operators first isn't strictly required because
        # tokenize_operator() sorts them, but keeping this organized
        # makes the supported syntax obvious.

        # Three characters
        # Add future three-character operators here.

        # Two characters
        "++": TokenKind.PLUS_PLUS,
        "--": TokenKind.MINUS_MINUS,

        "+=": TokenKind.PLUS_EQUAL,
        "-=": TokenKind.MINUS_EQUAL,
        "*=": TokenKind.STAR_EQUAL,
        "/=": TokenKind.SLASH_EQUAL,
        "%=": TokenKind.PERCENT_EQUAL,

        "==": TokenKind.EQUAL_EQUAL,
        "!=": TokenKind.NOT_EQUAL,
        "<=": TokenKind.LESS_EQUAL,
        ">=": TokenKind.GREATER_EQUAL,

        ":=": TokenKind.WALRUS,
        "->": TokenKind.ARROW,

        # One character
        "+": TokenKind.PLUS,
        "-": TokenKind.MINUS,
        "*": TokenKind.STAR,
        "/": TokenKind.SLASH,
        "%": TokenKind.PERCENT,

        "=": TokenKind.EQUAL,

        "<": TokenKind.LESS,
        ">": TokenKind.GREATER,

        ":": TokenKind.COLON,

        ".": TokenKind.DOT,
        ",": TokenKind.COMMA,

        "(": TokenKind.LPAREN,
        ")": TokenKind.RPAREN,
        "[": TokenKind.LBRACKET,
        "]": TokenKind.RBRACKET,
        "{": TokenKind.LBRACE,
        "}": TokenKind.RBRACE,
    }

    def __init__(self, source: str):
        self.source = source

        self.index = 0
        self.line = 1
        self.column = 1

        self.at_line_start = True

        self.indentation_levels: list[int] = [0]

        # Newlines inside (), [] and {} are not considered logical
        # statement boundaries.
        self.delimiter_depth = 0

    # ------------------------------------------------------------------
    # Character handling
    # ------------------------------------------------------------------

    def current(self) -> str:
        if self.index >= len(self.source):
            return self.EOF_CHAR

        return self.source[self.index]

    def peek(self, offset: int = 1) -> str:
        index = self.index + offset

        if index >= len(self.source):
            return self.EOF_CHAR

        return self.source[index]

    def advance(self) -> str:
        char = self.current()

        if char == self.EOF_CHAR:
            return self.EOF_CHAR

        self.index += 1

        if char == "\n":
            self.line += 1
            self.column = 1
        else:
            self.column += 1

        return char

    def position(self) -> Position:
        return Position(
            line=self.line,
            column=self.column,
        )

    def token(
        self,
        kind: TokenKind,
        text: str,
        start: Position,
    ) -> Token:
        return Token(
            kind=kind,
            text=text,
            span=Span(
                start=start,
                end=self.position(),
            ),
        )

    # ------------------------------------------------------------------
    # Character classification
    # ------------------------------------------------------------------

    @staticmethod
    def is_identifier_start(char: str) -> bool:
        return char.isalpha() or char == "_"

    @staticmethod
    def is_identifier_part(char: str) -> bool:
        return char.isalnum() or char in "_$"

    @staticmethod
    def is_number_start(char: str) -> bool:
        return char.isdigit()

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def indentation_width(self, prefix: str) -> int:
        indentation = 0

        for char in prefix:
            if char == "\t":
                indentation += self.TAB_WIDTH - (
                    indentation % self.TAB_WIDTH
                )
            else:
                indentation += 1

        return indentation

    def tokenize_line_start(self, tokens: list[Token]) -> None:
        start = self.position()
        prefix_chars: list[str] = []

        while self.current() in " \t":
            prefix_chars.append(self.advance())

        prefix = "".join(prefix_chars)
        indentation = self.indentation_width(prefix)

        char = self.current()

        # Blank line.
        #
        # Blank lines do not affect indentation. We preserve their
        # newline as a NEWLINE token.
        if char == "\n":
            newline_start = self.position()
            self.advance()

            tokens.append(
                self.token(
                    TokenKind.NEWLINE,
                    "\n",
                    newline_start,
                )
            )

            self.at_line_start = True
            return

        # Comment-only line.
        #
        # The comment itself is discarded, but the newline remains.
        if char == "#":
            self.skip_comment()

            if self.current() == "\n":
                newline_start = self.position()
                self.advance()

                tokens.append(
                    self.token(
                        TokenKind.NEWLINE,
                        "\n",
                        newline_start,
                    )
                )

            self.at_line_start = True
            return

        # EOF after indentation/comment.
        if char == self.EOF_CHAR:
            return

        # If we're inside (), [] or {}, indentation is not meaningful.
        if self.delimiter_depth > 0:
            self.at_line_start = False
            return

        current_indentation = self.indentation_levels[-1]

        if indentation > current_indentation:
            self.indentation_levels.append(indentation)

            tokens.append(
                self.token(
                    TokenKind.INDENT,
                    prefix,
                    start,
                )
            )

        elif indentation < current_indentation:
            if indentation not in self.indentation_levels:
                raise IndentationError(
                    "unindent does not match any outer indentation level "
                    f"at line {self.line}, column {start.column}"
                )

            while indentation < self.indentation_levels[-1]:
                self.indentation_levels.pop()

                tokens.append(
                    self.token(
                        TokenKind.DEDENT,
                        "",
                        self.position(),
                    )
                )

        self.at_line_start = False

    def tokenize_newline(self, tokens: list[Token]) -> None:
        start = self.position()
        self.advance()

        # Newlines inside delimiters are ignored.
        if self.delimiter_depth > 0:
            return

        tokens.append(
            self.token(
                TokenKind.NEWLINE,
                "\n",
                start,
            )
        )

        self.at_line_start = True

    # ------------------------------------------------------------------
    # Identifiers
    # ------------------------------------------------------------------

    def tokenize_identifier(self) -> Token:
        start = self.position()
        chars: list[str] = []

        while True:
            char = self.current()

            if (
                char == self.EOF_CHAR
                or not self.is_identifier_part(char)
            ):
                break

            chars.append(self.advance())

        return self.token(
            TokenKind.IDENTIFIER,
            "".join(chars),
            start,
        )

    # ------------------------------------------------------------------
    # Builtins
    # ------------------------------------------------------------------

    def tokenize_builtin(self) -> Token:
        start = self.position()

        # Consume '~'.
        self.advance()

        chars = ["~"]

        if not self.is_identifier_start(self.current()):
            raise SyntaxError(
                f"expected builtin name after '~' "
                f"at {start.line}:{start.column}"
            )

        while True:
            char = self.current()

            if (
                char == self.EOF_CHAR
                or not self.is_identifier_part(char)
            ):
                break

            chars.append(self.advance())

        return self.token(
            TokenKind.BUILTIN,
            "".join(chars),
            start,
        )

    # ------------------------------------------------------------------
    # Numbers
    # ------------------------------------------------------------------

    def tokenize_number(self) -> Token:
        start = self.position()
        chars: list[str] = []

        # Keep numeric syntax mostly intact.
        #
        # This allows things such as:
        #
        #     123
        #     1_000
        #     0xFF
        #     0b1010
        #     0o755
        #
        # to reach the parser/semantic layer as a single NUMBER token.
        #
        # A future implementation can make this more restrictive if
        # the language gets more specific numeric syntax.

        while True:
            char = self.current()

            if char == self.EOF_CHAR:
                break

            if char.isalnum() or char == "_":
                chars.append(self.advance())
                continue

            # Basic decimal floating point support.
            if char == "." and self.peek().isdigit():
                chars.append(self.advance())
                continue

            break

        return self.token(
            TokenKind.NUMBER,
            "".join(chars),
            start,
        )

    # ------------------------------------------------------------------
    # Strings
    # ------------------------------------------------------------------

    def tokenize_string(self) -> Token:
        start = self.position()

        # Consume opening quote.
        self.advance()

        chars: list[str] = []

        while True:
            char = self.current()

            if char == self.EOF_CHAR:
                raise SyntaxError(
                    "unterminated string at "
                    f"{start.line}:{start.column}"
                )

            if char == "\n":
                raise SyntaxError(
                    "unterminated string at "
                    f"{start.line}:{start.column}"
                )

            if char == '"':
                self.advance()
                break

            if char == "\\":
                chars.append(self.advance())

                next_char = self.current()

                if next_char == self.EOF_CHAR:
                    raise SyntaxError(
                        "unterminated string at "
                        f"{start.line}:{start.column}"
                    )

                chars.append(self.advance())
                continue

            chars.append(self.advance())

        return self.token(
            TokenKind.STRING,
            "".join(chars),
            start,
        )

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def skip_comment(self) -> None:
        while True:
            char = self.current()

            if char == self.EOF_CHAR or char == "\n":
                return

            self.advance()

    # ------------------------------------------------------------------
    # Operators / punctuation
    # ------------------------------------------------------------------

    def tokenize_operator(self) -> Token | None:
        start = self.position()

        # Longest match wins.
        for text, kind in sorted(
            self.OPERATORS.items(),
            key=lambda item: len(item[0]),
            reverse=True,
        ):
            if not self.source.startswith(text, self.index):
                continue

            for _ in text:
                self.advance()

            if kind in {
                TokenKind.LPAREN,
                TokenKind.LBRACKET,
                TokenKind.LBRACE,
            }:
                self.delimiter_depth += 1

            elif kind in {
                TokenKind.RPAREN,
                TokenKind.RBRACKET,
                TokenKind.RBRACE,
            }:
                if self.delimiter_depth == 0:
                    raise SyntaxError(
                        f"unmatched {text!r} "
                        f"at {start.line}:{start.column}"
                    )

                self.delimiter_depth -= 1

            return self.token(
                kind,
                text,
                start,
            )

        return None

    # ------------------------------------------------------------------
    # EOF
    # ------------------------------------------------------------------

    def make_newline(self) -> Token:
        position = self.position()

        return Token(
            kind=TokenKind.NEWLINE,
            text="\n",
            span=Span(
                start=position,
                end=position,
            ),
        )

    def make_dedent(self) -> Token:
        position = self.position()

        return Token(
            kind=TokenKind.DEDENT,
            text="",
            span=Span(
                start=position,
                end=position,
            ),
        )

    def make_eof(self) -> Token:
        position = self.position()

        return Token(
            kind=TokenKind.EOF,
            text="",
            span=Span(
                start=position,
                end=position,
            ),
        )

    # ------------------------------------------------------------------
    # Main tokenizer
    # ------------------------------------------------------------------

    def tokenize(self) -> list[Token]:
        tokens: list[Token] = []

        while True:
            if self.current() == self.EOF_CHAR:
                break

            if self.at_line_start:
                self.tokenize_line_start(tokens)

                # tokenize_line_start() may have consumed a blank line
                # or comment-only line.
                if self.at_line_start:
                    continue

            char = self.current()

            # EOF may have been reached while handling indentation.
            if char == self.EOF_CHAR:
                break

            # Horizontal whitespace.
            if char in " \t\r":
                self.advance()
                continue

            # Newline.
            if char == "\n":
                self.tokenize_newline(tokens)
                continue

            # Comment.
            if char == "#":
                self.skip_comment()
                continue

            # String.
            if char == '"':
                tokens.append(self.tokenize_string())
                continue

            # Builtin.
            if char == "~":
                tokens.append(self.tokenize_builtin())
                continue

            # Identifier.
            if self.is_identifier_start(char):
                tokens.append(self.tokenize_identifier())
                continue

            # Number.
            if self.is_number_start(char):
                tokens.append(self.tokenize_number())
                continue

            # Operators and punctuation.
            token = self.tokenize_operator()

            if token is not None:
                tokens.append(token)
                continue

            raise SyntaxError(
                f"unexpected character {char!r} "
                f"at {self.line}:{self.column}"
            )

        # A source file whose last line contains tokens implicitly ends
        # that logical line.
        #
        # This means:
        #
        #     foo:
        #         return
        #
        # behaves the same as a file ending in:
        #
        #     foo:
        #         return\n
        #
        if (
            tokens
            and tokens[-1].kind
            not in {
                TokenKind.NEWLINE,
                TokenKind.DEDENT,
            }
        ):
            tokens.append(self.make_newline())

        # Close all open indentation levels before EOF.
        while len(self.indentation_levels) > 1:
            self.indentation_levels.pop()
            tokens.append(self.make_dedent())

        tokens.append(self.make_eof())

        return tokens


def tokenize(source: str) -> list[Token]:
    return Tokenizer(source).tokenize()