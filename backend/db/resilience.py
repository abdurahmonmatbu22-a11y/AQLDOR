"""PostgreSQL tarmoq uzilishlarida cheklangan qayta urinish."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from sqlalchemy.exc import DBAPIError, OperationalError

P = ParamSpec("P")
R = TypeVar("R")


def database_retry(
    operation: Callable[P, Awaitable[R]],
) -> Callable[P, Awaitable[R]]:
    """OperationalError va uzilgan ulanishda 1/3/9 sekund qayta urinadi."""

    @wraps(operation)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        for attempt in range(4):
            try:
                return await operation(*args, **kwargs)
            except OperationalError:
                if attempt == 3:
                    raise
                await asyncio.sleep((1, 3, 9)[attempt])
            except DBAPIError as exc:
                if not exc.connection_invalidated or attempt == 3:
                    raise
                await asyncio.sleep((1, 3, 9)[attempt])
        raise RuntimeError("Qayta urinish mantiqi yakunlanmadi.")

    return wrapper
