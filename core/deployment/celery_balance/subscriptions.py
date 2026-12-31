"""Смена подписок уже работающего Consumer в его собственном цикле Celery."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger('celery.concurrency')

# -Q содержит только разрешённую на момент запуска часть очередей воркера.
QUEUE_SCOPE = 'ERGO_CELERY_QUEUE_SCOPE'


def queue_target(
    plan: dict[str, Any], *, agent: bool, scope: set[str] | None,
) -> set[str] | None:
    """None оставляет подписки как есть. Пустое множество снимает все управляемые."""
    paused = plan.get('pause_queues', [])
    if not _valid_names(paused):
        return None
    if agent:
        allowed = plan.get('allowed_queues')
        if not _valid_names(allowed):
            return None
        target = set(allowed)
        if scope is not None:
            target.intersection_update(scope)
    elif scope and 'pause_queues' in plan:
        target = scope
    else:
        return None
    return target.difference(paused)


def _valid_names(names: Any) -> bool:
    return isinstance(names, list) and all(
        isinstance(name, str) and name and name == name.strip() and ',' not in name
        for name in names
    )


class WorkerSubscriptions:
    def __init__(self) -> None:
        self.consumer: Any = None
        self._selection: tuple[set[str], set[str] | None] | None = None

    def ready(self, sender: Any, **kwargs: Any) -> None:
        self.consumer = sender
        self._schedule()

    def update(self, target: set[str], scope: set[str] | None) -> None:
        self._selection = (target, scope)
        self._schedule()

    def _schedule(self) -> None:
        if self.consumer is not None and self._selection is not None:
            # Поток наблюдателя не должен обращаться к каналу Kombu. Если пришли
            # несколько планов подряд, даже первый callback применит последний.
            self.consumer.call_soon(self._sync)

    def _sync(self) -> None:
        consumer = self.consumer
        if self._selection is None or consumer.task_consumer is None:
            return
        target, scope = self._selection
        actual = {queue.name for queue in consumer.task_consumer.queues}
        managed = actual if scope is None else actual & scope
        for name in sorted(managed - target):
            try:
                consumer.cancel_task_queue(name)
            except Exception:
                logger.warning('Не удалось снять подписку %s', name, exc_info=True)
        for name in sorted(target - actual):
            try:
                consumer.add_task_queue(name)
                # Celery добавляет уже объявленную очередь только к текущему
                # каналу. Сохраняем её и в выборе для переподключения брокера.
                queues = consumer.app.amqp.queues
                if name not in queues.consume_from:
                    queues.select_add(queues[name])
            except Exception:
                logger.warning('Не удалось добавить подписку %s', name, exc_info=True)
