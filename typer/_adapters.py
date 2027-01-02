import os
import sys
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any, get_args, get_origin

from pydantic import (
    AfterValidator,
    BeforeValidator,
    Field,
    GetPydanticSchema,
    TypeAdapter,
    ValidationInfo,
)
from pydantic.errors import PydanticSchemaGenerationError
from pydantic.fields import FieldInfo

from ._click import _compat
from ._param_types import (
    _open_cli_file,
    coerce_cli_choice,
    coerce_cli_path,
    is_file_annotation,
    is_variadic,
    lenient_issubclass,
    resolve_file_mode,
    routes_to_path,
)
from ._typing import is_literal_type, is_number_type, literal_values
from .models import ParameterInfo

if TYPE_CHECKING:
    from ._click import Context
    from .core import _TyperParameter

_CTX_KEY = "ctx"
_PARAM_KEY = "param"


def validation_context(
    ctx: "Context",
    param: "_TyperParameter",
) -> dict[str, Any]:
    return {_CTX_KEY: ctx, _PARAM_KEY: param}


def validation_ctx_param(
    info: ValidationInfo,
) -> tuple["Context | None", "_TyperParameter | None"]:
    context = info.context
    if not context:
        return None, None
    return context.get(_CTX_KEY), context.get(_PARAM_KEY)


@contextmanager
def disabled_pydantic_plugins() -> Generator[None, None, None]:
    """Disable Pydantic plugin loading while building TypeAdapters."""
    previous = os.environ.get("PYDANTIC_DISABLE_PLUGINS")
    os.environ["PYDANTIC_DISABLE_PLUGINS"] = "1"
    try:
        yield
    finally:
        if previous is None:
            del os.environ["PYDANTIC_DISABLE_PLUGINS"]
        else:
            os.environ["PYDANTIC_DISABLE_PLUGINS"] = previous


def try_build_adapter(
    annotation: Any, parameter_info: ParameterInfo
) -> TypeAdapter[Any] | None:
    """Build a TypeAdapter when Pydantic can schema-generate the annotation."""
    # Length and pattern apply to the parameter itself, not its individual items.
    field = None
    if (
        parameter_info.min_length is not None
        or parameter_info.max_length is not None
        or parameter_info.pattern is not None
    ):
        field = Field(
            min_length=parameter_info.min_length,
            max_length=parameter_info.max_length,
            pattern=parameter_info.pattern,
        )
    with disabled_pydantic_plugins():
        try:
            return build_adapter(annotation, parameter_info, field)
        except PydanticSchemaGenerationError:
            return None


def build_adapter(
    annotation: Any, parameter_info: ParameterInfo, field: FieldInfo | None = None
) -> TypeAdapter[Any]:
    """Build a Pydantic TypeAdapter for a parameter annotation and metadata.
    For collections, call this function recursively for the items.
    Otherwise, delegate to build_leaf_adapter.
    """
    if get_origin(annotation) is Annotated:
        base, *metadata = get_args(annotation)
    else:
        base, metadata = annotation, []
    parser = parameter_info.parser
    is_string = base is str or (parser is not None and lenient_issubclass(base, str))
    if is_string or field is not None:
        constraints, validators = _split_constraints(metadata)
        if field is not None and (constraints or parser is not None):
            # Check the normalized value without overwriting Field() constraints,
            # converting parser results, or parsing collection items again.
            value_type: Any = str if is_string else Any
            validate = TypeAdapter(Annotated[value_type, field]).validate_python

            def check_constraints(value: Any) -> Any:
                validate(value)
                return value

            constraints.append(AfterValidator(check_constraints))
        elif field is not None:
            constraints.append(field)
        if is_string:
            return _build_string_adapter(constraints, validators, parser)
        metadata = constraints + validators

    origin = get_origin(base)
    if is_variadic(base):
        adapter = build_adapter(get_args(base)[0], parameter_info)

        def parse_items(value: Any, info: ValidationInfo) -> list[Any]:
            if not isinstance(value, (list, tuple, set, frozenset)):
                value = [value]
            return [
                adapter.validate_python(item, context=info.context) for item in value
            ]

        # Replacing the collection schema drops length constraints on older Pydantic versions.
        collection_type: Any = Annotated[
            origin, BeforeValidator(parse_items), *metadata
        ]
        return TypeAdapter(collection_type)

    if metadata:
        if base is Decimal:
            # Replacing the Decimal schema drops constraints on older Pydantic versions.
            if parameter_info.parser is None and not parameter_info.has_number_range:
                return TypeAdapter(annotation)
            return _build_decimal_adapter(metadata, parameter_info)

        # Apply the user's metadata to the same schema Typer uses for the bare type.
        schema = GetPydanticSchema(
            lambda source, _: build_adapter(source, parameter_info).core_schema
        )
        if parameter_info.has_number_range:
            # Keep Field() from overwriting Typer's range on the same schema.
            metadata.insert(0, AfterValidator(lambda value: value))
        annotated_type: Any = Annotated[base, schema, *metadata]
        return TypeAdapter(annotated_type)

    if origin is tuple:
        types = get_args(annotation)
        adapters = [build_adapter(t, parameter_info) for t in types]
        # Validate other values before opening files, which may truncate them.
        order = sorted(range(len(types)), key=lambda i: is_file_annotation(types[i]))

        def parse_tuple(value: Any, info: ValidationInfo) -> tuple[Any, ...]:
            # The CLI parser returns a string for nargs=1.
            if len(adapters) == 1 and isinstance(value, str):
                value = (value,)
            if not isinstance(value, (list, tuple)):
                raise ValueError("value is not a valid tuple")
            if len(value) != len(adapters):
                raise ValueError(
                    f"{len(adapters)} values are required, but {len(value)} given."
                )
            items = list(value)
            for i in order:
                items[i] = adapters[i].validate_python(value[i], context=info.context)
            return tuple(items)

        return TypeAdapter(Annotated[tuple[Any, ...], BeforeValidator(parse_tuple)])

    return build_leaf_adapter(annotation, parameter_info=parameter_info)


def build_leaf_adapter(
    annotation: Any, parameter_info: ParameterInfo
) -> TypeAdapter[Any]:
    """Build a Pydantic TypeAdapter for a leaf CLI annotation and constraints."""
    if is_file_annotation(annotation):
        return _build_file_adapter(annotation, parameter_info)

    if parameter_info.parser is not None:
        parsed_type: Any = Any
        if is_number_type(annotation) and parameter_info.has_number_range:
            parsed_type = _number_type(annotation, parameter_info)
        return _build_parser_adapter(parameter_info.parser, parsed_type)

    if lenient_issubclass(annotation, Enum):
        case_sensitive = parameter_info.case_sensitive
        return _build_choice_adapter(
            list(annotation),
            case_sensitive=case_sensitive,
        )

    if is_literal_type(annotation):
        case_sensitive = parameter_info.case_sensitive
        return _build_choice_adapter(
            literal_values(annotation),
            case_sensitive=case_sensitive,
        )

    if annotation is datetime:
        return _build_datetime_adapter(parameter_info.formats)

    if is_number_type(annotation):
        return TypeAdapter(_number_type(annotation, parameter_info))

    if annotation is bool:
        return TypeAdapter(Annotated[bool, BeforeValidator(_parse_cli_bool)])

    # After concrete types: Path, or any fall-through type with path flags
    if routes_to_path(annotation, parameter_info):
        return _build_path_adapter(annotation, parameter_info)

    return TypeAdapter(annotation)


def _split_constraints(metadata: list[Any]) -> tuple[list[Any], list[Any]]:
    # Before validators run on the raw input, even if a constraint follows them.
    # Keep the remaining metadata in order once we reach another validator.
    constraints: list[Any] = []
    before: list[Any] = []
    for index, item in enumerate(metadata):
        if isinstance(item, BeforeValidator):
            before.append(item)
        elif hasattr(item, "__get_pydantic_core_schema__"):
            return constraints, before + metadata[index:]
        else:
            constraints.append(item)
    return constraints, before


def _build_parser_adapter(
    parser: Callable[[str], Any], parsed_type: Any, *validators: Any
) -> TypeAdapter[Any]:
    # Pydantic would otherwise reject a callable class.
    def parse(value: Any) -> Any:
        return parser(value)

    return TypeAdapter(
        Annotated[parsed_type | None, BeforeValidator(parse), *validators]
    )


# DATE #
def _build_datetime_adapter(formats: Sequence[str] | None) -> TypeAdapter[datetime]:
    if formats is None:
        return TypeAdapter(datetime)

    def parse_datetime(value: Any) -> datetime:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            for format in formats:
                try:
                    return datetime.strptime(value, format)
                except ValueError:
                    continue
        formats_str = ", ".join(map(repr, formats))
        raise ValueError(f"{value!r} does not match the formats {formats_str}.")

    return TypeAdapter(Annotated[datetime, BeforeValidator(parse_datetime)])


# STRING / BYTES #
def _build_string_adapter(
    constraints: list[Any], validators: list[Any], parser: Callable[[str], Any] | None
) -> TypeAdapter[Any]:
    if parser is not None:
        # Preserve the parser's result instead of converting it to str again.
        parsed_type: Any = Annotated[Any, *constraints] if constraints else Any
        return _build_parser_adapter(parser, parsed_type, *validators)
    # Keep the first field on the string schema and later fields independent.
    constraints.insert(1, BeforeValidator(_parse_cli_str))
    return TypeAdapter(Annotated[str, *constraints, *validators])


def _parse_cli_str(value: Any) -> str:
    """Coerce a CLI value to str"""
    if value is None:
        raise ValueError("None is not a valid string")
    if isinstance(value, bytes):
        enc = _compat._get_argv_encoding()
        try:
            return value.decode(enc)
        except UnicodeError:
            fs_enc = sys.getfilesystemencoding()
            if fs_enc != enc:
                try:
                    return value.decode(fs_enc)
                except UnicodeError:
                    return value.decode("utf-8", "replace")
            return value.decode("utf-8", "replace")
    return str(value)


# BOOL #
def _parse_cli_bool(value: Any) -> Any:
    if not isinstance(value, str):
        return value

    stripped = value.strip()
    if stripped == "":
        return False
    return stripped


# NUMBER #
def _number_type(number_class: type[Any], parameter_info: ParameterInfo) -> Any:
    def bound(value: float | None) -> float | Decimal | None:
        if number_class is Decimal and isinstance(value, float):
            return Decimal(str(value))
        return value

    value_type: Any = number_class
    # Preserve the parser's result. Decimal needs a finite check before comparisons.
    if parameter_info.parser is not None and number_class is not Decimal:
        value_type = Any
    min = bound(parameter_info.min)
    max = bound(parameter_info.max)
    if parameter_info.clamp:

        def clamp_number(value: Any) -> Any:
            if min is not None and value < min:
                return number_class(min)
            if max is not None and value > max:
                return number_class(max)
            return value

        value_type = Annotated[value_type, AfterValidator(clamp_number)]
    elif parameter_info.has_number_range:
        value_type = Annotated[
            value_type,
            Field(
                gt=bound(parameter_info.gt),
                ge=min,
                lt=bound(parameter_info.lt),
                le=max,
            ),
        ]
    return value_type


def _build_decimal_adapter(
    metadata: list[Any], parameter_info: ParameterInfo
) -> TypeAdapter[Decimal]:
    validate = build_leaf_adapter(Decimal, parameter_info).validate_python
    parse_first = parameter_info.parser is not None or parameter_info.clamp
    validator = BeforeValidator(validate) if parse_first else AfterValidator(validate)
    # Keep constraints on Decimal itself and user validators outside Typer's.
    for index, item in enumerate(metadata):
        if hasattr(item, "__get_pydantic_core_schema__"):
            metadata.insert(index, validator)
            break
    else:
        metadata.append(validator)
    return TypeAdapter(Annotated[Decimal, *metadata])


# CHOICE #
def _build_choice_adapter(
    choices: Sequence[Any],
    *,
    case_sensitive: bool,
) -> TypeAdapter[Any]:
    def parse_choice(value: Any, info: ValidationInfo) -> Any:
        ctx, _ = validation_ctx_param(info)
        return coerce_cli_choice(
            value,
            choices=choices,
            case_sensitive=case_sensitive,
            ctx=ctx,
        )

    return TypeAdapter(Annotated[Any, BeforeValidator(parse_choice)])


# FILE #
def _build_file_adapter(
    annotation: Any, parameter_info: ParameterInfo
) -> TypeAdapter[Any]:
    mode = resolve_file_mode(parameter_info, annotation)

    def parse_file(value: Any, info: ValidationInfo) -> Any:
        ctx, param = validation_ctx_param(info)
        return _open_cli_file(value, parameter_info, mode=mode, param=param, ctx=ctx)

    return TypeAdapter(Annotated[Any, BeforeValidator(parse_file)])


# PATH #
def _build_path_adapter(
    annotation: Any,
    parameter_info: ParameterInfo,
) -> TypeAdapter[Any]:
    path_type = parameter_info.path_type
    if path_type is None and lenient_issubclass(annotation, Path):
        path_type = annotation

    def parse_path(value: Any, info: ValidationInfo) -> Any:
        ctx, param = validation_ctx_param(info)
        return coerce_cli_path(
            value,
            parameter_info,
            path_type=path_type,
            param=param,
            ctx=ctx,
        )

    return TypeAdapter(Annotated[Any, BeforeValidator(parse_path)])
