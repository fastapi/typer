from typing import Any

from ._click.utils import _escape_control_characters


def describe_range(
    min: int | float | None,
    max: int | float | None,
    gt: int | float | None = None,
    lt: int | float | None = None,
    *,
    variable: str = "x",
) -> str | None:
    if max is None and lt is None:
        if gt is not None:
            return f"{variable}>{gt}"
        return f"{variable}>={min}" if min is not None else None
    upper = f"<{lt}" if lt is not None else f"<={max}"
    if gt is not None:
        return f"{gt}<{variable}{upper}"
    if min is not None:
        return f"{min}<={variable}{upper}"
    return f"{variable}{upper}"


def get_error_msg(exc: Any) -> str:
    """Get the first validation error message with terminal controls escaped."""
    errors = exc.errors()
    if errors:
        return _escape_control_characters(str(errors[0]["msg"]))
    return _escape_control_characters(str(exc))  # pragma: no cover
