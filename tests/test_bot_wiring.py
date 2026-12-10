"""Bot router va middleware ulanishlarini tekshiradi."""

from __future__ import annotations

from bot.main import build_dispatcher


def test_dispatcher_builds_with_registration_router_and_idempotency() -> None:
    dp = build_dispatcher()
    router_names = {router.name for router in dp.sub_routers}
    middleware_names = {
        middleware.__class__.__name__ for middleware in dp.update.outer_middleware
    }

    assert "start" in router_names
    assert "registration" in router_names
    assert "academy" in router_names
    assert "IdempotencyMiddleware" in middleware_names
