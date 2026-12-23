from __future__ import annotations
from dataclasses import dataclass
from collections.abc import Callable

from .tokenizer import Token, TokenKind

@dataclass
class NoneType:
    pass

@dataclass
class NamedType:
    name: tuple[str, ...]
    arguments: list[Type] | None = None

@dataclass
class QualifiedType:
    qualifiers: list[str]
    inner: Type | None = None

@dataclass
class ArrayType:
    element_type: Type
    length: int | None = None

type Type = (
    NoneType
    | NamedType
    | QualifiedType
    | ArrayType
)

@dataclass
class FunctionHeader:
    arguments : list[tuple[str, Type]]
    return_type : Type

@dataclass
class MainDeclaration:
    header : FunctionHeader
    body : list[Statement]

type GlobalBuiltin = (
    MainDeclaration
)

type Statement = (
    GlobalBuiltin
)

class TokenStream:
    def __init__(self, tokens: list[Token]):
        if not tokens or tokens[-1].kind is not TokenKind.EOF:
            raise ValueError("tokens must end with an EOF token")

        self.tokens = list(tokens)
        self.index = 0

    def current(self) -> Token:
        return self.peek()

    def peek(self, offset: int = 0) -> Token:
        index = min(self.index + offset, len(self.tokens) - 1)
        return self.tokens[index]

    def advance(self) -> Token:
        token = self.current()
        if token.kind is not TokenKind.EOF:
            self.index += 1
        return token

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
            expected = ", ".join(kind.name for kind in kinds)
            raise SyntaxError(
                f"expected token kind to be one of {expected}, got "
                f"{token.kind.name} at "
                f"{token.print_start()}"
            )
        return self.advance()

    def expect_text(self, *texts: str) -> Token:
        if not texts:
            raise TypeError("expect_text() requires at least one text value")

        token = self.current()
        if token.text not in texts:
            expected = ", ".join(repr(text) for text in texts)
            raise SyntaxError(
                f"expected token text to be one of {expected}, got "
                f"{token.text!r} at "
                f"{token.print_start()}"
            )
        return self.advance()

TYPE_QUALIFIERS : frozenset[str] = frozenset({
    "owned",
    "view",
    "parent",
    "ptr",
    "const",
})

class Parser:
    @staticmethod
    def is_string_array_type(type_: Type) -> bool:
        return type_ == ArrayType(NamedType(("String",)), None)

    @staticmethod
    def is_integer_type(type_: Type) -> bool:
        return (
            isinstance(type_, NamedType)
            and len(type_.name) == 1
            and type_.name[0] in {"byte", "word", "int", "long"}
            and type_.arguments is None
        )

    def __init__(self, tokens : list[Token]) -> None:
        self.stream = TokenStream(tokens)

    def parse(self) -> list[Statement]:
        statements: list[Statement] = []
        self._skip_newlines()

        while not self.stream.is_kind(TokenKind.EOF):
            statement = self.parse_statement()
            statements.append(statement)
            self._skip_newlines()

        return statements

    def parse_statement(self) -> Statement:
        if self.stream.is_kind(TokenKind.BUILTIN):
            return self.parse_builtin()

        raise NotImplementedError

    def parse_builtin(self) -> GlobalBuiltin:
        token = self.stream.expect_kind(TokenKind.BUILTIN)
        if token.is_text("main"):
            return self.parse_main()

        raise SyntaxError(f"Unknown Builtin \"{token.text}\" at location {token.print_start()}")

    def parse_main(self) -> MainDeclaration:
        main_args = self.parse_function_header()

        if len(main_args.arguments) > 1:
            raise SyntaxError('"~main" can only have one argument: "args: String[]".')

        if main_args.arguments:
            _, arg_type = main_args.arguments[0]

            if not self.is_string_array_type(arg_type):
                raise SyntaxError('"~main" argument must be of type "String[]".')

        if not self.is_integer_type(main_args.return_type):
            raise SyntaxError('"~main" must return an integer type (byte, word, int, or long).')

        main_body = self.parse_function_body()
        return MainDeclaration(main_args, main_body)

    def parse_function_body(self) -> list[Statement]:
        raise NotImplementedError()


    def parse_function_header(self) -> FunctionHeader:
        token = self.stream.expect_kind(
            TokenKind.COLON,
            TokenKind.LPAREN,
        )

        if token.is_kind(TokenKind.COLON):
            return FunctionHeader([], NoneType())

        args = self.parse_delimited(self.parse_function_arg)

        token = self.stream.expect_kind(
            TokenKind.EQUAL,
            TokenKind.COLON,
        )

        if token.is_kind(TokenKind.COLON):
            return FunctionHeader(args, NoneType())

        return_type = self.parse_complete_type()
        self.stream.expect_kind(TokenKind.COLON)

        return FunctionHeader(args, return_type)


    def parse_function_arg(self) -> tuple[str, Type]:
        name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
        self.stream.expect_kind(TokenKind.COLON)

        arg_type = self.parse_complete_type()

        return name, arg_type
    
    def parse_delimited[T](self, 
                           internals_handler : Callable[[], T], 
                           open_token : TokenKind = TokenKind.LPAREN, 
                           close_token : TokenKind = TokenKind.RPAREN, 
                           separators : tuple[TokenKind, ...] = (TokenKind.COMMA, TokenKind.NEWLINE)) -> list[T]:
        self.stream.expect_kind(open_token)
        results : list[T] = []
        self._skip_newlines()

        while True:
            if self.stream.current().is_kind(close_token):
                self.stream.advance()
                return results

            results.append(internals_handler())

            separator = self.stream.expect_kind(*separators, close_token)

            if separator.is_kind(close_token):
                return results

            self._skip_newlines()

    def parse_complete_type(self) -> Type:
        result = self.parse_type()

        if result is None:
            raise SyntaxError("Expected a type")

        return result

    def parse_type(self) -> Type | None:
        qualifiers = self.parse_type_qualifiers()

        next_token = self.stream.peek()

        if next_token.is_kind(TokenKind.IDENTIFIER):
            result: Type | None = self.parse_primary_type()
        elif qualifiers:
            result = None
        else:
            return None

        if qualifiers:
            result = QualifiedType(qualifiers, result)

        while self.stream.consume_kind(TokenKind.LBRACKET) is not None:
            length: int | None = None

            if self.stream.peek().is_kind(TokenKind.NUMBER):
                length = int(self.stream.advance().text)

            self.stream.expect_kind(TokenKind.RBRACKET)

            if result is None:
                raise SyntaxError("Expected an element type before array suffix")

            result = ArrayType(result, length)

        return result

    def parse_type_qualifiers(self) -> list[str]:
        qualifiers: list[str] = []

        while (
            self.stream.peek().is_kind(TokenKind.IDENTIFIER)
            and self.stream.peek().text in TYPE_QUALIFIERS
        ):
            qualifiers.append(self.stream.advance().text)

        return qualifiers

    def parse_primary_type(self) -> Type:
        name_parts = [
            self.stream.expect_kind(TokenKind.IDENTIFIER).text
        ]

        while self.stream.consume_kind(TokenKind.DOT) is not None:
            name_parts.append(
                self.stream.expect_kind(TokenKind.IDENTIFIER).text
            )

        if len(name_parts) == 1 and name_parts[0] == "None":
            return NoneType()

        arguments: list[Type] | None = None

        if self.stream.peek().is_kind(TokenKind.LESS):
            arguments = self.parse_delimited(
                self.parse_complete_type,
                TokenKind.LESS,
                TokenKind.GREATER,
            )

        return NamedType(tuple(name_parts), arguments)
    
    def _skip_newlines(self) -> None:
        while self.stream.consume_kind(TokenKind.NEWLINE) is not None:
            pass


def parse(tokens: list[Token]) -> list[Statement]:
    return Parser(tokens).parse()