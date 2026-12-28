import os
from abc import ABC, abstractmethod
from collections.abc import Callable
from copy import copy
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ._click import Context
from ._click.exceptions import BadParameter, UsageError
from ._display import get_error_msg
from ._param_types import (
    ParameterAnnotation,
    annotation_from_prompt,
    choice_coercion_annotation,
    cli_type,
    is_file_annotation,
    lenient_issubclass,
    path_type_name,
    routes_to_path,
    validate_annotation_structure,
)
from ._typing import get_args, get_origin, is_number_type
from .models import OptionInfo, ParameterInfo

if TYPE_CHECKING:
    from pydantic import TypeAdapter

    from .core import _TyperParameter


@dataclass(frozen=True)
class TypeDescriptor:
    annotation: ParameterAnnotation
    validation_annotation: ParameterAnnotation
    parameter_info: ParameterInfo

    @property
    def is_list(self) -> bool:
        return lenient_issubclass(get_origin(self.annotation), list)

    @property
    def is_tuple(self) -> bool:
        return lenient_issubclass(get_origin(self.annotation), tuple)

    @property
    def is_datetime(self) -> bool:
        return self.annotation is datetime

    @property
    def is_ranged(self) -> bool:
        has_min_or_max = (
            self.parameter_info.min is not None or self.parameter_info.max is not None
        )
        return is_number_type(self.annotation) and has_min_or_max

    @property
    def is_path(self) -> bool:
        return routes_to_path(self.annotation, self.parameter_info)

    @property
    def is_choice(self) -> bool:
        return self.choices is not None

    @property
    def is_file(self) -> bool:
        if self.is_list or self.is_tuple:
            return any(is_file_annotation(arg) for arg in get_args(self.annotation))
        return is_file_annotation(self.annotation)

    def for_file_completion(self) -> "TypeDescriptor":
        # Keep file names available without running parsers or validators that
        # could open an output file and truncate it.
        info = copy(self.parameter_info)
        info.parser = None
        return TypeDescriptor(
            annotation=self.annotation,
            validation_annotation=self.annotation,
            parameter_info=info,
        )

    @property
    def path_type(self) -> str:
        return path_type_name(self.parameter_info)

    @property
    def choices(self) -> tuple[Any, ...] | None:
        if self.is_list:
            args = get_args(self.annotation)
            if len(args) == 1:
                choice = choice_coercion_annotation(args[0], self.parameter_info)
                if choice is not None:
                    return choice[0]
        choice = choice_coercion_annotation(self.annotation, self.parameter_info)
        if choice is not None:
            return choice[0]
        return None

    @property
    def case_sensitive(self) -> bool:
        return self.parameter_info.case_sensitive

    @property
    def ranged_type_name(self) -> str:
        assert isinstance(self.annotation, type)
        return self.annotation.__name__

    @property
    def tuple_arity(self) -> int | None:
        if not self.is_tuple:
            return None
        return len(get_args(self.annotation))

    @property
    def envvar_list_splitter(self) -> str | None:
        if self.is_file or self.is_path:
            return os.path.pathsep
        if self.is_list:
            args = get_args(self.annotation)
            if len(args) == 1 and routes_to_path(args[0], self.parameter_info):
                return os.path.pathsep
        return None


def resolve_type_descriptor(
    annotation: ParameterAnnotation,
    parameter_info: ParameterInfo,
) -> TypeDescriptor:
    """Create type descriptor for one parameter annotation."""
    base_type = cli_type(annotation)
    validate_annotation_structure(base_type)
    return TypeDescriptor(
        annotation=base_type,
        validation_annotation=annotation,
        parameter_info=parameter_info,
    )


@dataclass(frozen=True)
class RuntimeParam(ABC):
    """Runtime coercion contract for one command parameter."""

    parameter_info: ParameterInfo
    annotation: ParameterAnnotation

    def coerce(self, value: Any, param: "_TyperParameter", ctx: Context) -> Any:
        is_multi_value = param.multiple or param.nargs == -1
        if value is None:
            if is_multi_value:
                return ()
            return None
        if is_multi_value and isinstance(value, str):
            raise BadParameter("Value must be an iterable.", ctx=ctx, param=param)
        return self._coerce_value(value, param=param, ctx=ctx)

    @abstractmethod
    def _coerce_value(self, value: Any, param: "_TyperParameter", ctx: Context) -> Any:
        pass  # pragma: no cover


@dataclass(frozen=True)
class AdapterRuntimeParam(RuntimeParam):
    """Coercion via a Pydantic TypeAdapter."""

    adapter: "TypeAdapter[Any]"

    def _coerce_value(self, value: Any, param: "_TyperParameter", ctx: Context) -> Any:
        from pydantic import ValidationError

        from ._adapters import validation_context

        try:
            return self.adapter.validate_python(
                value,
                context=validation_context(ctx, param),
            )
        except ValidationError as exc:
            raise BadParameter(get_error_msg(exc), ctx=ctx, param=param) from exc


@dataclass(frozen=True)
class PassThroughRuntimeParam(RuntimeParam):
    """Coercion for annotations that cannot use a Pydantic TypeAdapter."""

    def _coerce_value(self, value: Any, param: "_TyperParameter", ctx: Context) -> Any:
        annotation = self.annotation
        if isinstance(annotation, type):
            if isinstance(value, annotation):
                return value
        label = getattr(annotation, "__name__", repr(annotation))
        raise BadParameter(
            f"Value {value!r} is not a valid {label}.",
            ctx=ctx,
            param=param,
        )


def build_runtime_param(descriptor: TypeDescriptor) -> RuntimeParam:
    """Build runtime coercion from a resolved type descriptor."""
    from . import _adapters

    args = {
        "annotation": descriptor.annotation,
        "parameter_info": descriptor.parameter_info,
    }
    adapter = _adapters.try_build_adapter(
        descriptor.validation_annotation, descriptor.parameter_info
    )
    if adapter is not None:
        return AdapterRuntimeParam(**args, adapter=adapter)
    return PassThroughRuntimeParam(**args)


def bool_flag_type_descriptor() -> TypeDescriptor:
    """Resolved type for a standalone boolean flag option."""
    return resolve_type_descriptor(
        annotation=bool,
        parameter_info=OptionInfo(),
    )


def prompt_value_proc(
    param_type: Any | None = None,
    default: Any | None = None,
) -> Callable[[Any], Any]:
    """Coerce interactive prompt input via the runtime adapter layer."""
    from pydantic import ValidationError

    from . import _adapters

    annotation = annotation_from_prompt(param_type, default)

    parameter_info = OptionInfo()
    adapter = _adapters.try_build_adapter(annotation, parameter_info)

    if adapter is not None:

        def coerce(value: Any) -> Any:
            try:
                return adapter.validate_python(value)
            except ValidationError as exc:
                raise UsageError(get_error_msg(exc)) from exc

        return coerce

    def coerce_pass_through(value: Any) -> Any:
        assert isinstance(annotation, type)
        if isinstance(value, annotation):
            return value
        raise UsageError(f"Value {value!r} is not a valid {annotation.__name__}.")

    return coerce_pass_through
