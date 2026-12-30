from typing import Any

from ._click.utils import _escape_control_characters


def describe_number_range(
    min: int | float | None,
    max: int | float | None,
    gt: int | float | None,
    lt: int | float | None,
) -> str | None:
    if max is None and lt is None:
        if gt is not None:
            return f"x>{gt}"
        return f"x>={min}" if min is not None else None
    upper = f"<{lt}" if lt is not None else f"<={max}"
    if gt is not None:
        return f"{gt}<x{upper}"
    if min is not None:
        return f"{min}<=x{upper}"
    return f"x{upper}"


def get_error_msg(exc: Any) -> str:
    """Get the first validation error message with terminal controls escaped."""
    errors = exc.errors()
    if errors:
        return _escape_control_characters(str(errors[0]["msg"]))
    return _escape_control_characters(str(exc))  # pragma: no cover
