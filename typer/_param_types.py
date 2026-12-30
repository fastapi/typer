import os
import stat
import sys
from collections.abc import Sequence
from contextlib import ExitStack
from datetime import datetime
from enum import Enum
from io import IOBase
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any, TypeAlias, cast
from uuid import UUID

from ._click import Context
from ._click._compat import _AtomicFile, open_stream
from ._click.exceptions import BadParameter
from ._click.utils import (
    LazyFile,
    _escape_control_characters,
    format_filename,
    safecall,
)
from ._display import get_error_msg
from ._typing import (
    Annotated,
    Literal,
    get_args,
    get_origin,
    is_literal_type,
    is_number_type,
    is_union,
    literal_values,
)
from .models import (
    AnyType,
    FileBinaryRead,
    FileBinaryWrite,
    FileText,
    FileTextWrite,
    NoneType,
    ParameterInfo,
    ParamMeta,
)

if TYPE_CHECKING:
    from .core import _TyperParameter

ParameterAnnotation: TypeAlias = Any


def lenient_issubclass(cls: Any, class_or_tuple: AnyType | tuple[AnyType, ...]) -> bool:
    return isinstance(cls, type) and issubclass(cls, class_or_tuple)


def is_variadic(annotation: Any) -> bool:
    """Whether a parameter accepts any number of values of the same type."""
    origin = get_origin(annotation)
    if origin is tuple:
        args = get_args(annotation)
        return len(args) == 2 and args[1] is ...
    if origin not in (list, set, frozenset):
        return False
    args = get_args(annotation)
    if len(args) != 1:
        raise ValueError(f"Expected one {origin.__name__} item type, got: {args!r}")
    return True


def infer_annotation_from_default(default: Any | None) -> ParameterAnnotation:
    """Infer a normalized annotation from a default value."""
    if default is None:
        return str
    if isinstance(default, tuple) and len(default) > 0:
        if not isinstance(default[0], (tuple, list)):
            return tuple.__class_getitem__(tuple(map(type, default)))
    if isinstance(default, (tuple, list)):
        if not default:
            return str
        item = default[0]
        if isinstance(item, (tuple, list)):
            return tuple.__class_getitem__(tuple(map(type, item)))
        return type(item)
    return type(default)


def annotation_from_prompt(
    param_type: Any | None, default: Any | None
) -> ParameterAnnotation:
    if param_type is not None:
        return param_type
    return infer_annotation_from_default(default)


def parse_param_annotation(
    param: ParamMeta, default: Any | None
) -> ParameterAnnotation:
    """Parse the annotation for a callback parameter."""
    if param.annotation is param.empty:
        return infer_annotation_from_default(default)
    annotation = param.annotation
    if is_union(get_origin(annotation)):
        types = [t for t in get_args(annotation) if t is not NoneType]
        assert len(types) == 1, "Typer currently doesn't support Union types"
        annotation = types[0]
    if param.metadata:
        return Annotated[annotation, *param.metadata]
    return annotation


def unwrap_annotated(annotation: Any) -> Any:
    if get_origin(annotation) is Annotated:
        return get_args(annotation)[0]
    return annotation


def fixed_tuple_types(annotation: Any) -> tuple[Any, ...]:
    if get_origin(annotation) is tuple and not is_variadic(annotation):
        return get_args(annotation)
    return ()


def cli_type(annotation: Any, *, is_option: bool = False) -> Any:
    """Get the type used for CLI parsing and help, without validation metadata."""
    annotation = unwrap_annotated(annotation)
    origin = get_origin(annotation)
    variadic = is_variadic(annotation)
    if origin is tuple or variadic:
        args = tuple(unwrap_annotated(arg) for arg in get_args(annotation))
        if is_option and variadic and fixed_tuple_types(args[0]):
            return origin[cli_type(args[0]), *args[1:]]
        assert all(get_origin(arg) in (None, Literal) for arg in args), (
            f"{origin.__name__.title()} types with complex sub-types are not currently supported"
        )
        return origin[args]
    return annotation


# ENUM #
def normalize_choice_value(
    choice: Any,
    case_sensitive: bool,
    ctx: Context | None,
) -> str:
    normed_value = choice_as_str(choice)
    if ctx is not None and ctx.token_normalize_func is not None:
        normed_value = ctx.token_normalize_func(normed_value)
    if not case_sensitive:
        normed_value = normed_value.casefold()
    return normed_value


def coerce_cli_choice(
    value: Any,
    *,
    choices: Sequence[Any],
    case_sensitive: bool,
    ctx: Context | None = None,
) -> Any:
    if isinstance(value, Enum) and any(value is choice for choice in choices):
        return value
    normed_value = normalize_choice_value(value, case_sensitive, ctx)
    normalized_choices = []
    for choice in choices:
        normalized = normalize_choice_value(choice, case_sensitive, ctx)
        if normalized == normed_value:
            return choice
        normalized_choices.append(normalized)
    choices_str = ", ".join(map(repr, normalized_choices))
    raise ValueError(f"{value!r} is not one of {choices_str}.")


def choice_coercion_annotation(
    annotation: Any,
    parameter_info: ParameterInfo,
) -> tuple[tuple[Any, ...], bool] | None:
    if lenient_issubclass(annotation, Enum):
        return tuple(annotation), parameter_info.case_sensitive
    if is_literal_type(annotation):
        return literal_values(annotation), parameter_info.case_sensitive
    return None


def choice_as_str(choice: Any) -> str:
    if isinstance(choice, Enum):
        return str(choice.value)
    return str(choice)


# PATH #
def routes_to_path(annotation: Any, parameter_info: ParameterInfo) -> bool:
    """Defined as such for bwd-compat behaviour"""
    if parameter_info.parser is not None:
        return False
    if get_origin(annotation) is not None:
        return False
    if lenient_issubclass(annotation, Path):
        return True
    if annotation in (str, bool, datetime, UUID) or is_number_type(annotation):
        return False
    return _path_options_requested(parameter_info)


def _path_options_requested(parameter_info: ParameterInfo) -> bool:
    """Defined as such for bwd-compat behaviour"""
    return (
        parameter_info.allow_dash
        or parameter_info.path_type is not None
        or parameter_info.resolve_path
    )


def path_type_name(parameter_info: ParameterInfo) -> str:
    if parameter_info.file_okay and not parameter_info.dir_okay:
        return "file"
    if parameter_info.dir_okay and not parameter_info.file_okay:
        return "dir"
    return "path"


def _coerce_path_result(
    value: str | os.PathLike[str],
    path_type: type[Any] | None,
) -> str | bytes | os.PathLike[str]:
    if path_type is not None and not isinstance(value, path_type):
        if path_type is bytes:
            return os.fsencode(value)
        return cast("os.PathLike[str]", path_type(value))
    return value


def coerce_cli_path(
    value: str | os.PathLike[str],
    parameter_info: ParameterInfo,
    *,
    path_type: type[Any] | None,
    param: "_TyperParameter | None" = None,
    ctx: Context | None = None,
) -> str | bytes | os.PathLike[str] | Path:
    if path_type is None or path_type is str or path_type is bytes:
        rv: Any = value
    else:
        assert lenient_issubclass(path_type, Path)
        if isinstance(value, path_type):
            rv = value
        else:
            from pydantic import TypeAdapter, ValidationError

            from ._adapters import disabled_pydantic_plugins

            try:
                with disabled_pydantic_plugins():
                    adapter = TypeAdapter(path_type)
                rv = adapter.validate_python(value)
            except ValidationError as exc:
                raise BadParameter(get_error_msg(exc), ctx=ctx, param=param) from exc

    is_dash = (
        parameter_info.file_okay
        and parameter_info.allow_dash
        # Use os.fspath() as rv may already have been coerced to a Path
        and os.fspath(rv) in (b"-", "-")
    )

    if not is_dash:
        if parameter_info.resolve_path:
            rv = os.path.realpath(rv)

        label = path_type_name(parameter_info)
        try:
            st = os.stat(rv)
        except OSError:
            if not parameter_info.exists:
                return _coerce_path_result(rv, path_type)
            raise BadParameter(
                f"{label} {format_filename(value)!r} does not exist.",
                ctx=ctx,
                param=param,
            ) from None

        loc = repr(format_filename(value))
        if not parameter_info.file_okay and stat.S_ISREG(st.st_mode):
            raise BadParameter(f"{label} {loc} is a file.", ctx=ctx, param=param)

        if not parameter_info.dir_okay and stat.S_ISDIR(st.st_mode):
            raise BadParameter(f"{label} {loc} is a directory.", ctx=ctx, param=param)

        if parameter_info.readable and not os.access(rv, os.R_OK):
            raise BadParameter(f"{label} {loc} is not readable.", ctx=ctx, param=param)

        if parameter_info.writable and not os.access(rv, os.W_OK):
            raise BadParameter(f"{label} {loc} is not writable.", ctx=ctx, param=param)

    return _coerce_path_result(rv, path_type)


# FILE #
CLI_FILE_TYPES = (FileTextWrite, FileText, FileBinaryRead, FileBinaryWrite)


def is_file_annotation(annotation: Any) -> bool:
    return lenient_issubclass(unwrap_annotated(annotation), CLI_FILE_TYPES)


def resolve_file_mode(parameter_info: ParameterInfo, annotation: Any) -> str:
    if parameter_info.mode is not None:
        return parameter_info.mode
    if lenient_issubclass(annotation, FileBinaryWrite):
        return "wb"
    if lenient_issubclass(annotation, FileTextWrite):
        return "w"
    if lenient_issubclass(annotation, FileBinaryRead):
        return "rb"
    return "r"


def _open_cli_file(
    value: str | os.PathLike[str] | IO[Any],
    parameter_info: ParameterInfo,
    *,
    mode: str,
    param: "_TyperParameter | None" = None,
    ctx: Context | None = None,
) -> IO[Any]:
    if hasattr(value, "read") or hasattr(value, "write"):
        return cast("IO[Any]", value)

    path: str | os.PathLike[str] = value

    try:
        lazy = parameter_info.lazy
        if lazy is None:
            lazy = os.fspath(path) != "-" and "w" in mode

        f: LazyFile | IO[Any]
        if ctx is not None and ctx.resilient_parsing and any(m in mode for m in "wax+"):
            # Keep the requested name and mode for callbacks without opening the
            # actual output file during shell completion.
            f = open(
                path,
                mode,
                encoding=None if "b" in mode else parameter_info.encoding,
                errors=None if "b" in mode else parameter_info.errors,
                opener=lambda _path, _flags: os.open(os.devnull, os.O_RDWR),
            )
            should_close = True
        elif parameter_info.parser is not None:
            parsed = parameter_info.parser(os.fspath(path))
            if not isinstance(parsed, IOBase) or any(
                parsed is stream or parsed is getattr(stream, "buffer", None)
                for stream in (sys.stdin, sys.stdout, sys.stderr)
            ):
                return cast("IO[Any]", parsed)
            f = cast("IO[Any]", parsed)
            should_close = True
        elif lazy:
            f = LazyFile(
                path,
                mode,
                parameter_info.encoding,
                parameter_info.errors,
                atomic=parameter_info.atomic,
            )
            should_close = f.should_close
        else:
            f, should_close = open_stream(
                path,
                mode,
                parameter_info.encoding,
                parameter_info.errors,
                atomic=parameter_info.atomic,
            )

        if ctx is not None and param is not None:
            files = ctx._parameter_files.get(param)
            if files is None:
                files = ctx._parameter_files[param] = ExitStack()
                ctx.call_on_close(files.close)
            if isinstance(f, (LazyFile, _AtomicFile)):
                if should_close:
                    files.callback(lambda: f.close(delete=not ctx._command_invoked))
            else:
                files.callback(safecall(f.close if should_close else f.flush))

        return cast("IO[Any]", f)
    except OSError as exc:
        filename = _escape_control_characters(format_filename(path))
        raise BadParameter(
            f"'{filename}': {exc.strerror}", ctx=ctx, param=param
        ) from exc
