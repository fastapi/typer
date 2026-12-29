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

from ._click import _compat
from ._param_types import (
    _open_cli_file,
    coerce_cli_choice,
    coerce_cli_path,
    is_file_annotation,
    lenient_issubclass,
    resolve_file_mode,
    routes_to_path,
    validate_annotation_structure,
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
    with disabled_pydantic_plugins():
        try:
            return build_adapter(annotation, parameter_info)
        except PydanticSchemaGenerationError:
            return None


def build_adapter(annotation: Any, parameter_info: ParameterInfo) -> TypeAdapter[Any]:
    """Build a Pydantic TypeAdapter for a parameter annotation and metadata.
    Check for list/tuple and call this function recursively.
    Otherwise, delegate to build_leaf_adapter.
    """
    origin = get_origin(annotation)
    if origin is Annotated:
        base, *metadata = get_args(annotation)
        has_range = parameter_info.min is not None or parameter_info.max is not None
        if base is Decimal:
            # Replacing the Decimal schema drops constraints on older Pydantic versions.
            if parameter_info.parser is None and not has_range:
                return TypeAdapter(annotation)
            return _build_decimal_adapter(metadata, parameter_info)

        # Apply the user's metadata to the same schema Typer uses for the bare type.
        schema = GetPydanticSchema(
            lambda source, _: build_adapter(source, parameter_info).core_schema
        )
        if has_range:
            # Keep Field(ge=..., le=...) from overwriting Typer's range on the same schema.
            metadata.insert(0, AfterValidator(lambda value: value))
        return TypeAdapter(Annotated[base, schema, *metadata])

    if origin is list:
        validate_annotation_structure(annotation)
        list_type = get_args(annotation)[0]
        adapter = build_adapter(list_type, parameter_info)

        def parse_list(value: Any, info: ValidationInfo) -> list[Any]:
            if not isinstance(value, (list, tuple)):
                value = [value]
            context = info.context
            return [adapter.validate_python(item, context=context) for item in value]

        return TypeAdapter(Annotated[list[Any], BeforeValidator(parse_list)])

    if origin is tuple:
        types = get_args(annotation)
        adapters = [build_adapter(t, parameter_info) for t in types]
        # Validate other values before opening files, which may truncate them.
        order = sorted(range(len(types)), key=lambda i: is_file_annotation(types[i]))

        def parse_tuple(value: Any, info: ValidationInfo) -> tuple[Any, ...]:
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

    has_range = parameter_info.min is not None or parameter_info.max is not None
    if is_number_type(annotation) and (parameter_info.parser is None or has_range):
        return _build_number_adapter(
            annotation,
            min=parameter_info.min,
            max=parameter_info.max,
            clamp=parameter_info.clamp,
            parser=parameter_info.parser,
        )

    if parameter_info.parser is not None:
        parser = parameter_info.parser

        # We need this because Pydantic would otherwise reject a callable class
        def parse(value: Any) -> Any:
            return parser(value)

        return TypeAdapter(Annotated[Any, BeforeValidator(parse)])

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

    if annotation is bool:
        return TypeAdapter(Annotated[bool, BeforeValidator(_parse_cli_bool)])

    if annotation is str:
        return TypeAdapter(Annotated[str, BeforeValidator(_parse_cli_str)])

    # After concrete types: Path, or any fall-through type with path flags
    if routes_to_path(annotation, parameter_info):
        return _build_path_adapter(annotation, parameter_info)

    return TypeAdapter(annotation)


# DATE #
def _build_datetime_adapter(formats: Sequence[str] | None) -> TypeAdapter[datetime]:
    if formats is None:
        return TypeAdapter(datetime)

    def parse_datetime(value: Any) -> datetime:
        if isinstance(value, datetime):
            return value
        for format in formats:
            try:
                return datetime.strptime(value, format)
            except ValueError:
                continue
        formats_str = ", ".join(map(repr, formats))
        raise ValueError(f"{value!r} does not match the formats {formats_str}.")

    return TypeAdapter(Annotated[datetime, BeforeValidator(parse_datetime)])


# STRING / BYTES #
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
def _build_number_adapter(
    number_class: type[Any],
    *,
    min: float | None,
    max: float | None,
    clamp: bool | None,
    parser: Callable[[str], Any] | None = None,
) -> TypeAdapter[Any]:
    validators: list[Any] = []
    if parser is not None:

        def parse(value: Any) -> Any:
            return parser(value)

        validators.append(BeforeValidator(parse))

    if clamp:

        def clamp_number(value: Any) -> Any:
            if min is not None and value < min:
                return number_class(min)
            if max is not None and value > max:
                return number_class(max)
            return value

        # Use AfterValidator so it runs after coercion
        clamped_type: Any = Annotated[
            number_class,  # ty: ignore[invalid-type-form]
            *validators,
            AfterValidator(clamp_number),
        ]
        return TypeAdapter(clamped_type)
    else:
        field_kwargs: dict[str, Any] = {}
        if min is not None:
            field_kwargs["ge"] = min
        if max is not None:
            field_kwargs["le"] = max
        if field_kwargs:
            constrained_type: Any = Annotated[
                number_class,  # ty: ignore[invalid-type-form]
                *validators,
                Field(**field_kwargs),
            ]
            return TypeAdapter(constrained_type)
        if validators:
            parsed_type: Any = Annotated[number_class, *validators]  # ty: ignore[invalid-type-form]
            return TypeAdapter(parsed_type)
        return TypeAdapter(number_class)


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
