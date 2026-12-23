from pathlib import Path

import pytest

from corn_py.file_import import import_file
from corn_py.parser import (
    ArrayType,
    AttributeExpression,
    BinaryExpression,
    BuiltinDeclaration,
    CallExpression,
    DictionaryExpression,
    EnumDeclaration,
    ExpressionStatement,
    FunctionDeclaration,
    GenericType,
    IfStatement,
    IncludeDeclaration,
    LiteralExpression,
    NameExpression,
    NamespaceDeclaration,
    PointerType,
    ReturnStatement,
    Statement,
    StructExpression,
    StructDeclaration,
    TupleExpression,
    TupleType,
    TypeDeclaration,
    UnaryExpression,
    VariableDeclaration,
    ViewType,
    DirectiveDeclaration,
    parse,
)
from corn_py.tokenizer import TokenKind, tokenize


PROGRAMS = Path(__file__).parent / "test_programs"


def parse_test_program(file_name: str) -> list[Statement]:
    source = import_file(PROGRAMS / file_name)
    return parse(tokenize(source))


def test_parse_tuple_program() -> None:
    include, function, builtin = parse_test_program("10_tuple.corn")

    assert isinstance(include, IncludeDeclaration)
    assert include.namespace is None
    assert include.source == "Standard"
    assert isinstance(function, FunctionDeclaration)
    assert function.name == "foo"
    assert isinstance(function.return_type, TupleType)
    [declaration, returned] = function.body
    assert isinstance(declaration, VariableDeclaration)
    assert isinstance(declaration.type, GenericType)
    assert declaration.type.name == "Tuple"
    assert isinstance(declaration.initializer, TupleExpression)
    assert isinstance(returned, ReturnStatement)
    assert isinstance(builtin, BuiltinDeclaration)


def test_parse_error_return_program() -> None:
    function, builtin = parse_test_program("11_errors.corn")

    assert isinstance(function, FunctionDeclaration)
    assert isinstance(function.body[0], IfStatement)
    assert isinstance(function.body[0].condition, BinaryExpression)
    assert isinstance(builtin, BuiltinDeclaration)


def test_parse_program_arguments() -> None:
    include, builtin = parse_test_program("12_program_args.corn")

    assert isinstance(include, IncludeDeclaration)
    assert isinstance(builtin, BuiltinDeclaration)
    assert builtin.name == "~main"
    assert isinstance(builtin.body[0], IfStatement)


def test_parse_builtin_collection_types() -> None:
    [builtin] = parse_test_program("13_builtin_types.corn")

    assert isinstance(builtin, BuiltinDeclaration)
    declarations = [
        statement for statement in builtin.body
        if isinstance(statement, VariableDeclaration)
    ]
    assert len(declarations) == 10
    assert isinstance(declarations[0].type, ArrayType)
    assert isinstance(declarations[3].type, GenericType)
    assert isinstance(declarations[8].initializer, DictionaryExpression)
    assert isinstance(declarations[9].initializer, DictionaryExpression)


def test_parse_struct_functions() -> None:
    struct, builtin = parse_test_program("15_struct_functions.corn")

    assert isinstance(struct, StructDeclaration)
    assert struct.name == "Foo"
    assert [field.name for field in struct.fields] == ["bar", "baz"]
    assert isinstance(struct.body[0], FunctionDeclaration)
    assert isinstance(builtin, BuiltinDeclaration)


def test_parse_extended_structs_and_methods() -> None:
    include, foo, baz, builtin, function = parse_test_program("16_extend.corn")

    assert isinstance(include, IncludeDeclaration)
    assert isinstance(foo, StructDeclaration)
    assert isinstance(baz, StructDeclaration)
    assert baz.name == "Baz"
    assert isinstance(builtin, BuiltinDeclaration)
    assert isinstance(function, FunctionDeclaration)


def test_parse_type_declaration() -> None:
    include, declaration, builtin, function = parse_test_program("17_type.corn")

    assert isinstance(include, IncludeDeclaration)
    assert isinstance(declaration, TypeDeclaration)
    assert declaration.name == "Animal"
    assert isinstance(builtin, BuiltinDeclaration)
    assert isinstance(function, FunctionDeclaration)


def test_parse_enums_and_masks() -> None:
    enum, directive, mask_enum, struct, builtin = parse_test_program(
        "18_enums.corn"
    )

    assert isinstance(enum, EnumDeclaration)
    assert enum.name == "FooEnum"
    assert [member.name for member in enum.members] == [
        "Foo", "Bar", "Baz", "Qux"
    ]
    assert isinstance(directive, DirectiveDeclaration)
    assert isinstance(mask_enum, EnumDeclaration)
    assert mask_enum.maskable is True
    assert isinstance(struct, StructDeclaration)
    assert isinstance(builtin, BuiltinDeclaration)


@pytest.mark.parametrize(
    ("file_name", "expected_types"),
    [
        ("01_main.corn", [BuiltinDeclaration]),
        ("02_operations.corn", [BuiltinDeclaration]),
        ("03_args.corn", [FunctionDeclaration, BuiltinDeclaration]),
        (
            "07_implicit_functions.corn",
            [FunctionDeclaration, FunctionDeclaration, BuiltinDeclaration],
        ),
        ("08A_multi_file.corn", [NamespaceDeclaration]),
        ("04_namespace.corn", [NamespaceDeclaration, BuiltinDeclaration]),
        ("05_structs.corn", [StructDeclaration, BuiltinDeclaration]),
        ("06_pointers.corn", [StructDeclaration, BuiltinDeclaration]),
    ],
)
def test_parse_sample_program_top_level(
    file_name: str,
    expected_types: list[type[object]],
) -> None:
    statements = parse_test_program(file_name)

    assert [type(statement) for statement in statements] == expected_types


def test_parse_main_return_value() -> None:
    [builtin] = parse_test_program("01_main.corn")

    assert isinstance(builtin, BuiltinDeclaration)
    [statement] = builtin.body
    assert isinstance(statement, ReturnStatement)
    assert isinstance(statement.value, LiteralExpression)
    assert statement.value.value == "0"


def test_parse_operation_precedence() -> None:
    [builtin] = parse_test_program("02_operations.corn")

    assert isinstance(builtin, BuiltinDeclaration)
    [statement] = builtin.body
    assert isinstance(statement, ReturnStatement)
    assert isinstance(statement.value, BinaryExpression)
    expression = statement.value
    assert expression.operator.name == "MINUS"
    assert isinstance(expression.left, BinaryExpression)
    assert expression.left.operator.name == "PLUS"
    assert isinstance(expression.left.right, BinaryExpression)
    assert expression.left.right.operator.name == "STAR"
    assert isinstance(expression.right, BinaryExpression)
    assert expression.right.operator.name == "PERCENT"


def test_parse_function_and_namespace_bodies() -> None:
    function, builtin = parse_test_program("03_args.corn")

    assert isinstance(function, FunctionDeclaration)
    assert function.name == "foo"
    assert [parameter.name for parameter in function.parameters] == ["x"]
    assert len(function.body) == 1
    assert isinstance(function.body[0], ReturnStatement)

    assert isinstance(builtin, BuiltinDeclaration)
    assert isinstance(builtin.body[0], ReturnStatement)

    namespace, _ = parse_test_program("04_namespace.corn")
    assert isinstance(namespace, NamespaceDeclaration)
    assert namespace.name == "Foo"
    [nested_function] = namespace.body
    assert isinstance(nested_function, FunctionDeclaration)
    assert nested_function.name == "bar"

def test_parse_functions_with_omitted_arguments_or_return_type() -> None:
    foo, bar, builtin = parse_test_program("07_implicit_functions.corn")

    assert isinstance(foo, FunctionDeclaration)
    assert foo.name == "foo"
    assert [parameter.name for parameter in foo.parameters] == ["x"]
    [foo_return] = foo.body
    assert isinstance(foo_return, ReturnStatement)
    assert foo_return.value is None
    assert foo.return_type is None

    assert isinstance(bar, FunctionDeclaration)
    assert bar.name == "bar"
    assert bar.parameters == []
    call_statement, bar_return = bar.body
    assert isinstance(call_statement, ExpressionStatement)
    assert isinstance(call_statement.expression, CallExpression)
    assert isinstance(call_statement.expression.callee, NameExpression)
    assert call_statement.expression.callee.name == "foo"
    assert isinstance(bar_return, ReturnStatement)
    assert bar_return.value is None
    assert bar.return_type is None

    assert isinstance(builtin, BuiltinDeclaration)
    call_bar, main_return = builtin.body
    assert isinstance(call_bar, ExpressionStatement)
    assert isinstance(call_bar.expression, CallExpression)
    assert isinstance(call_bar.expression.callee, NameExpression)
    assert call_bar.expression.callee.name == "bar"
    assert isinstance(main_return, ReturnStatement)
    assert isinstance(main_return.value, LiteralExpression)
    assert main_return.value.value == "0"

def test_parse_multi_file_namespace_program() -> None:
    [namespace] = parse_test_program("08A_multi_file.corn")

    assert isinstance(namespace, NamespaceDeclaration)
    assert namespace.name == "Foo"
    [function] = namespace.body
    assert isinstance(function, FunctionDeclaration)
    assert function.name == "bar"
    assert [parameter.name for parameter in function.parameters] == ["x"]
    [returned] = function.body
    assert isinstance(returned, ReturnStatement)
    assert isinstance(returned.value, BinaryExpression)

def test_parse_local_include_and_namespaced_call() -> None:
    statements = parse_test_program("08B_multi_file.corn")

    assert len(statements) == 2
    [main] = [statement for statement in statements if isinstance(statement, BuiltinDeclaration)]
    [returned] = main.body
    assert isinstance(returned, ReturnStatement)
    assert isinstance(returned.value, CallExpression)
    assert isinstance(returned.value.callee, AttributeExpression)
    assert returned.value.callee.name == "bar"
    assert isinstance(returned.value.callee.value, NameExpression)
    assert returned.value.callee.value.name == "Foo"

def test_parse_standard_implicit_include_and_io_call() -> None:
    statements = parse_test_program("09_standard.corn")

    assert len(statements) == 2
    [main] = [statement for statement in statements if isinstance(statement, BuiltinDeclaration)]
    call_statement, returned = main.body
    assert isinstance(call_statement, ExpressionStatement)
    assert isinstance(call_statement.expression, CallExpression)
    assert isinstance(call_statement.expression.callee, AttributeExpression)
    assert call_statement.expression.callee.name == "print"
    assert isinstance(call_statement.expression.callee.value, NameExpression)
    assert call_statement.expression.callee.value.name == "IO"
    assert isinstance(returned, ReturnStatement)
    assert isinstance(returned.value, LiteralExpression)
    assert returned.value.value == "0"


def test_parse_struct_initializers_and_pointer_declarations() -> None:
    struct, builtin = parse_test_program("05_structs.corn")
    assert isinstance(struct, StructDeclaration)
    assert struct.name == "Foo"
    assert [field.name for field in struct.fields] == ["bar", "baz"]

    assert isinstance(builtin, BuiltinDeclaration)
    initializer, returned = builtin.body
    assert isinstance(initializer, VariableDeclaration)
    assert isinstance(initializer.initializer, StructExpression)
    assert isinstance(returned, ReturnStatement)
    assert isinstance(returned.value, AttributeExpression)

    _, builtin = parse_test_program("06_pointers.corn")
    assert isinstance(builtin, BuiltinDeclaration)
    assert [type(statement) for statement in builtin.body] == [
        VariableDeclaration,
        VariableDeclaration,
        VariableDeclaration,
    ]
    pointer, dereference, view_pointer = builtin.body
    assert isinstance(pointer, VariableDeclaration)
    assert isinstance(dereference, VariableDeclaration)
    assert isinstance(view_pointer, VariableDeclaration)
    assert isinstance(pointer.type, PointerType)
    assert isinstance(pointer.initializer, UnaryExpression)
    assert pointer.initializer.operator == "new"
    assert isinstance(dereference.initializer, UnaryExpression)
    assert dereference.initializer.operator is TokenKind.LARROW
    assert isinstance(view_pointer.type, ViewType)
