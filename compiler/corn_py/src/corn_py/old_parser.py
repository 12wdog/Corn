from __future__ import annotations

from dataclasses import dataclass, field
from typing import NoReturn

from .tokenizer import Token, TokenKind


@dataclass
class NameType:
    name: str


@dataclass
class PointerType:
    target: TypeExpression | None


@dataclass
class ViewType:
    target: TypeExpression


@dataclass
class GenericType:
    name: str
    arguments: list[TypeExpression]


@dataclass
class TupleType:
    elements: list[TypeExpression]


@dataclass
class ArrayType:
    element: TypeExpression
    size: Expression | None


@dataclass
class OwnedType:
    target: TypeExpression


type TypeExpression = (
    NameType
    | PointerType
    | ViewType
    | GenericType
    | TupleType
    | ArrayType
    | OwnedType
)


@dataclass
class NameExpression:
    name: str


@dataclass
class LiteralExpression:
    kind: TokenKind
    value: str


@dataclass
class UnaryExpression:
    operator: TokenKind | str
    operand: Expression


@dataclass
class BinaryExpression:
    left: Expression
    operator: TokenKind
    right: Expression


@dataclass
class CallExpression:
    callee: Expression
    arguments: list[Expression]


@dataclass
class AttributeExpression:
    value: Expression
    name: str


@dataclass
class IndexExpression:
    value: Expression
    index: Expression


@dataclass
class ListExpression:
    elements: list[Expression]


@dataclass
class StructFieldInitializer:
    name: str
    value: Expression


@dataclass
class StructExpression:
    name: str
    fields: list[StructFieldInitializer]


@dataclass
class TupleExpression:
    elements: list[Expression]


@dataclass
class ArrayExpression:
    elements: list[Expression]


@dataclass
class DictionaryEntry:
    key: Expression
    value: Expression


@dataclass
class DictionaryExpression:
    entries: list[DictionaryEntry]


type Expression = (
    NameExpression
    | LiteralExpression
    | UnaryExpression
    | BinaryExpression
    | CallExpression
    | AttributeExpression
    | IndexExpression
    | ListExpression
    | StructExpression
    | TupleExpression
    | ArrayExpression
    | DictionaryExpression
)


@dataclass
class Parameter:
    name: str
    type: TypeExpression


@dataclass
class FunctionDeclaration:
    name: str
    parameters: list[Parameter]
    return_type: TypeExpression
    body: list["Statement"]


@dataclass
class BuiltinDeclaration:
    name: str
    body: list["Statement"]


@dataclass
class NamespaceDeclaration:
    name: str
    body: list["Statement"]


@dataclass
class StructField:
    name: str
    type: TypeExpression


def _empty_function_list() -> list[FunctionDeclaration]:
    return []


@dataclass
class StructDeclaration:
    name: str
    fields: list[StructField]
    body: list["FunctionDeclaration"] = field(
        default_factory=_empty_function_list
    )
    extends: str | None = None


@dataclass
class IncludeDeclaration:
    namespace: str | None
    source: str


@dataclass
class DirectiveDeclaration:
    name: str


@dataclass
class TypeDeclaration:
    name: str
    fields: list[StructField]
    generic_parameters: list[str]


@dataclass
class EnumMember:
    name: str
    value: Expression | None


@dataclass
class EnumDeclaration:
    name: str
    members: list[EnumMember]
    maskable: bool


@dataclass
class IfStatement:
    condition: Expression
    body: list["Statement"]


@dataclass
class ReturnStatement:
    value: Expression | None


@dataclass
class VariableDeclaration:
    name: str
    type: TypeExpression | None
    initializer: Expression | None
    operator: TokenKind | None


@dataclass
class AssignmentStatement:
    target: Expression
    operator: TokenKind
    value: Expression


@dataclass
class ExpressionStatement:
    expression: Expression


type Statement = (
    FunctionDeclaration
    | BuiltinDeclaration
    | NamespaceDeclaration
    | StructDeclaration
    | IncludeDeclaration
    | DirectiveDeclaration
    | TypeDeclaration
    | EnumDeclaration
    | IfStatement
    | ReturnStatement
    | VariableDeclaration
    | AssignmentStatement
    | ExpressionStatement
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
                f"{token.span.start.line}:{token.span.start.column}"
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
                f"{token.span.start.line}:{token.span.start.column}"
            )
        return self.advance()


class Parser:
    _BINARY_PRECEDENCE = {
        TokenKind.EQUAL_EQUAL: 10,
        TokenKind.NOT_EQUAL: 10,
        TokenKind.LESS: 10,
        TokenKind.LESS_EQUAL: 10,
        TokenKind.GREATER: 10,
        TokenKind.GREATER_EQUAL: 10,
        TokenKind.PLUS: 20,
        TokenKind.MINUS: 20,
        TokenKind.STAR: 30,
        TokenKind.SLASH: 30,
        TokenKind.PERCENT: 30,
    }
    _ASSIGNMENT_OPERATORS = {
        TokenKind.EQUAL,
        TokenKind.WALRUS,
        TokenKind.PLUS_EQUAL,
        TokenKind.MINUS_EQUAL,
        TokenKind.STAR_EQUAL,
        TokenKind.SLASH_EQUAL,
        TokenKind.PERCENT_EQUAL,
    }

    def __init__(self, tokens: list[Token]) -> None:
        self.stream = TokenStream(tokens)

    def parse(self) -> list[Statement]:
        statements: list[Statement] = []
        self._skip_newlines()

        while not self.stream.is_kind(TokenKind.EOF):
            statement = self.parse_statement()
            statements.append(statement)
            if not self._is_block_statement(statement):
                self._expect_statement_end()
            self._skip_newlines()

        return statements

    def parse_statement(self) -> Statement:
        if self.stream.is_kind(TokenKind.BUILTIN):
            return self.parse_builtin()
        if self.stream.is_text("namespace"):
            return self.parse_namespace()
        if self.stream.is_text("struct"):
            return self.parse_struct()
        if self._looks_like_function_declaration():
            return self.parse_function()
        if self.stream.is_text("return"):
            return self.parse_return()
        if self.stream.is_text("var"):
            return self.parse_variable_declaration()
        return self.parse_assignment_or_expression()

    def parse_builtin(self) -> BuiltinDeclaration:
        name = self.stream.expect_kind(TokenKind.BUILTIN).text
        return BuiltinDeclaration(name, self._parse_block())

    def parse_namespace(self) -> NamespaceDeclaration:
        self.stream.expect_text("namespace")
        name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
        return NamespaceDeclaration(name, self._parse_block())

    def parse_struct(self) -> StructDeclaration:
        self.stream.expect_text("struct")
        name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
        self._begin_block()

        fields: list[StructField] = []
        self._skip_newlines()
        while not self.stream.is_kind(TokenKind.DEDENT):
            if self.stream.is_kind(TokenKind.EOF):
                self._unexpected_end("struct body")
            field_name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
            self.stream.expect_kind(TokenKind.COLON)
            field_type = self.parse_type()
            fields.append(StructField(field_name, field_type))
            self._expect_statement_end()
            self._skip_newlines()

        self.stream.advance()
        return StructDeclaration(name, fields)

    def parse_function(self) -> FunctionDeclaration:
        name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
        self.stream.expect_kind(TokenKind.LPAREN)

        parameters: list[Parameter] = []
        if not self.stream.is_kind(TokenKind.RPAREN):
            while True:
                parameter_name = self.stream.expect_kind(
                    TokenKind.IDENTIFIER
                ).text
                self.stream.expect_kind(TokenKind.COLON)
                parameters.append(
                    Parameter(parameter_name, self.parse_type())
                )
                if self.stream.consume_kind(TokenKind.COMMA) is None:
                    break
                if self.stream.is_kind(TokenKind.RPAREN):
                    break

        self.stream.expect_kind(TokenKind.RPAREN)
        self.stream.expect_kind(TokenKind.EQUAL)
        return_type = self.parse_type()
        return FunctionDeclaration(
            name,
            parameters,
            return_type,
            self._parse_block(),
        )

    def parse_return(self) -> ReturnStatement:
        self.stream.expect_text("return")
        if self.stream.match_kind(TokenKind.NEWLINE, TokenKind.DEDENT, TokenKind.EOF):
            return ReturnStatement(None)
        return ReturnStatement(self.parse_expression())

    def parse_variable_declaration(self) -> VariableDeclaration:
        self.stream.expect_text("var")
        name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
        type_expression: TypeExpression | None = None
        if self.stream.consume_kind(TokenKind.COLON) is not None:
            type_expression = self.parse_type()

        operator: TokenKind | None = None
        initializer: Expression | None = None
        if self.stream.match_kind(TokenKind.EQUAL, TokenKind.WALRUS):
            operator = self.stream.advance().kind
            initializer = self.parse_expression()
        elif type_expression is None:
            self._unexpected_token("a type or initializer after variable name")

        return VariableDeclaration(name, type_expression, initializer, operator)

    def parse_assignment_or_expression(self) -> Statement:
        expression = self.parse_expression()
        if self.stream.current().kind in self._ASSIGNMENT_OPERATORS:
            operator = self.stream.advance().kind
            value = self.parse_expression()
            return AssignmentStatement(expression, operator, value)
        return ExpressionStatement(expression)

    def parse_type(self) -> TypeExpression:
        name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
        if name == "view":
            return ViewType(self.parse_type())
        if name == "ptr":
            target = None
            if self.stream.is_kind(TokenKind.IDENTIFIER):
                target = self.parse_type()
            return PointerType(target)
        return NameType(name)

    def parse_expression(self, min_precedence: int = 0) -> Expression:
        left = self._parse_prefix_expression()
        left = self._parse_postfix_expression(left)

        while True:
            precedence = self._BINARY_PRECEDENCE.get(
                self.stream.current().kind, -1
            )
            if precedence < min_precedence:
                break

            operator = self.stream.advance().kind
            right = self.parse_expression(precedence + 1)
            left = BinaryExpression(left, operator, right)

        return left

    def _parse_prefix_expression(self) -> Expression:
        token = self.stream.current()
        if token.kind in {
            TokenKind.PLUS,
            TokenKind.MINUS,
            TokenKind.LARROW,
            TokenKind.RARROW,
        } or token.text == "new":
            self.stream.advance()
            return UnaryExpression(
                token.kind if token.text != "new" else token.text,
                self.parse_expression(40),
            )

        if token.kind is TokenKind.IDENTIFIER:
            self.stream.advance()
            if self.stream.is_kind(TokenKind.LBRACE):
                return self._parse_struct_expression(token.text)
            return NameExpression(token.text)

        if token.kind in {TokenKind.NUMBER, TokenKind.STRING}:
            self.stream.advance()
            return LiteralExpression(token.kind, token.text)

        if self.stream.consume_kind(TokenKind.LPAREN) is not None:
            expression = self.parse_expression()
            self.stream.expect_kind(TokenKind.RPAREN)
            return expression

        if self.stream.consume_kind(TokenKind.LBRACKET) is not None:
            return self._parse_list_expression()

        self._unexpected_token("an expression")

    def _parse_postfix_expression(self, expression: Expression) -> Expression:
        while True:
            if self.stream.consume_kind(TokenKind.LPAREN) is not None:
                arguments: list[Expression] = []
                if not self.stream.is_kind(TokenKind.RPAREN):
                    while True:
                        arguments.append(self.parse_expression())
                        if self.stream.consume_kind(TokenKind.COMMA) is None:
                            break
                        if self.stream.is_kind(TokenKind.RPAREN):
                            break
                self.stream.expect_kind(TokenKind.RPAREN)
                expression = CallExpression(expression, arguments)
                continue

            if self.stream.consume_kind(TokenKind.DOT) is not None:
                name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
                expression = AttributeExpression(expression, name)
                continue

            if self.stream.consume_kind(TokenKind.LBRACKET) is not None:
                index = self.parse_expression()
                self.stream.expect_kind(TokenKind.RBRACKET)
                expression = IndexExpression(expression, index)
                continue

            break

        return expression

    def _parse_struct_expression(self, name: str) -> StructExpression:
        self.stream.expect_kind(TokenKind.LBRACE)
        fields: list[StructFieldInitializer] = []
        if not self.stream.is_kind(TokenKind.RBRACE):
            while True:
                self.stream.expect_kind(TokenKind.DOT)
                field_name = self.stream.expect_kind(TokenKind.IDENTIFIER).text
                self.stream.expect_kind(TokenKind.EQUAL)
                fields.append(
                    StructFieldInitializer(field_name, self.parse_expression())
                )
                if self.stream.consume_kind(TokenKind.COMMA) is None:
                    break
                if self.stream.is_kind(TokenKind.RBRACE):
                    break
        self.stream.expect_kind(TokenKind.RBRACE)
        return StructExpression(name, fields)

    def _parse_list_expression(self) -> ListExpression:
        elements: list[Expression] = []
        if not self.stream.is_kind(TokenKind.RBRACKET):
            while True:
                elements.append(self.parse_expression())
                if self.stream.consume_kind(TokenKind.COMMA) is None:
                    break
                if self.stream.is_kind(TokenKind.RBRACKET):
                    break
        self.stream.expect_kind(TokenKind.RBRACKET)
        return ListExpression(elements)

    def _parse_block(self) -> list[Statement]:
        self._begin_block()
        statements: list[Statement] = []
        self._skip_newlines()

        while not self.stream.is_kind(TokenKind.DEDENT):
            if self.stream.is_kind(TokenKind.EOF):
                self._unexpected_end("indented block")
            statement = self.parse_statement()
            statements.append(statement)
            if not self._is_block_statement(statement):
                self._expect_statement_end()
            self._skip_newlines()

        self.stream.advance()
        return statements

    def _begin_block(self) -> None:
        self.stream.expect_kind(TokenKind.COLON)
        self.stream.expect_kind(TokenKind.NEWLINE)
        self._skip_newlines()
        self.stream.expect_kind(TokenKind.INDENT)

    def _skip_newlines(self) -> None:
        while self.stream.consume_kind(TokenKind.NEWLINE) is not None:
            pass

    @staticmethod
    def _is_block_statement(statement: Statement) -> bool:
        return isinstance(
            statement,
            (
                FunctionDeclaration,
                BuiltinDeclaration,
                NamespaceDeclaration,
                StructDeclaration,
            ),
        )

    def _expect_statement_end(self) -> None:
        if not self.stream.match_kind(
            TokenKind.NEWLINE, TokenKind.DEDENT, TokenKind.EOF
        ):
            self._unexpected_token("a newline or the end of the block")
        self.stream.consume_kind(TokenKind.NEWLINE)

    def _looks_like_function_declaration(self) -> bool:
        if not self.stream.is_kind(TokenKind.IDENTIFIER):
            return False
        if self.stream.peek(1).kind is not TokenKind.LPAREN:
            return False

        depth = 0
        offset = 1
        while True:
            token = self.stream.peek(offset)
            if token.kind is TokenKind.EOF:
                return False
            if token.kind is TokenKind.LPAREN:
                depth += 1
            elif token.kind is TokenKind.RPAREN:
                depth -= 1
                if depth == 0:
                    return self.stream.peek(offset + 1).kind is TokenKind.EQUAL
            offset += 1

    def _unexpected_token(self, expected: str) -> NoReturn:
        token = self.stream.current()
        raise SyntaxError(
            f"expected {expected}, got {token.text!r} "
            f"({token.kind.name}) at "
            f"{token.span.start.line}:{token.span.start.column}"
        )

    def _unexpected_end(self, context: str) -> NoReturn:
        token = self.stream.current()
        raise SyntaxError(
            f"unexpected end of file in {context} at "
            f"{token.span.start.line}:{token.span.start.column}"
        )


def parse(tokens: list[Token]) -> list[Statement]:
    return Parser(tokens).parse()
