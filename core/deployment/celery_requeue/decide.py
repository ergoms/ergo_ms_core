"""Кого возвращать в очередь. Без Redis и без процессов — это проверяют тесты."""

from __future__ import annotations

from dataclasses import dataclass

# Тот же ключ пишет пульс воркера. Короткий visibility_timeout здесь не используем:
# живой обход держит задачу часами, и брокер не должен отдавать её второму воркеру.
HEARTBEAT_KEY = 'ergo:celery:unacked_heartbeat'
HEARTBEAT_INTERVAL_SEC = 10
# Девять пропущенных пульсов. Ниже начинает мешать разъезд часов между узлами.
STALE_SEC = 90


@dataclass(frozen=True)
class HeldTask:
    tag: str
    routing_key: str


def tags_to_restore(
    held: list[HeldTask],
    heartbeats: dict[str, float],
    live_queues: set[str] | None,
    now: float,
    stale_sec: float = STALE_SEC,
    *,
    recent_deliveries: set[str] | None = None,
) -> list[str]:
    """Какие delivery tag вернуть в очередь.

    Снятая подписка запрещает новые сообщения, но воркер продолжает уже
    принятые. Пока не появился первый пульс, учитываем время выдачи из Kombu.
    """
    restore: list[str] = []
    for item in held:
        beat = heartbeats.get(item.tag)
        if beat is not None:
            if now - beat >= stale_sec:
                restore.append(item.tag)
        elif live_queues is not None and item.routing_key not in live_queues:
            if not recent_deliveries or item.tag not in recent_deliveries:
                restore.append(item.tag)
    return restore
