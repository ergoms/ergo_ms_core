"""Живые подписки воркера при смене кластерного плана."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from pathlib import Path

import _bootstrap  # noqa: F401
from celery_balance.apply import try_pool_resize
from celery_balance.subscriptions import WorkerSubscriptions, queue_target


class SubscriptionTests(unittest.TestCase):
    def setUp(self):
        self.live = WorkerSubscriptions()
        self.consumer = Mock()
        self.consumer.call_soon.side_effect = lambda run: run()
        self.consumer.task_consumer.queues = [SimpleNamespace(name='a')]
        self.consumer.app.amqp.queues = Mock()
        self.consumer.app.amqp.queues.consume_from = {'a', 'b', 'c'}
        self.live.ready(self.consumer)

    def test_agent_accepts_new_queue_outside_initial_selection(self):
        plan = {'allowed_queues': ['b', 'c'], 'pause_queues': ['c']}
        self.live.update(queue_target(plan, agent=True, scope=None), None)
        self.consumer.cancel_task_queue.assert_called_once_with('a')
        self.consumer.add_task_queue.assert_called_once_with('b')

    def test_empty_plan_detaches_and_next_assignment_resumes(self):
        self.live.update(queue_target({'allowed_queues': []}, agent=True, scope=None), None)
        self.consumer.cancel_task_queue.assert_called_once_with('a')
        self.consumer.task_consumer.queues = []
        self.live.update({'a'}, None)
        self.consumer.add_task_queue.assert_called_once_with('a')

    def test_bad_or_missing_plan_does_not_detach(self):
        for plan in ({}, {'allowed_queues': 'b'}, {'allowed_queues': ['']},
                     {'allowed_queues': ['a', None]}, {'allowed_queues': [], 'pause_queues': 1}):
            self.assertIsNone(queue_target(plan, agent=True, scope=None))

    def test_local_scope_includes_initially_paused_queue_only_for_its_worker(self):
        scope = {'a', 'b'}
        plan = {'allowed_queues': ['a', 'b', 'c'], 'pause_queues': ['a']}
        for agent in (True, False):
            self.assertEqual(queue_target(plan, agent=agent, scope=scope), {'b'})
        self.live.update({'b'}, {'b'})
        self.consumer.cancel_task_queue.assert_not_called()
        self.consumer.add_task_queue.assert_called_once_with('b')

    def test_limit_change_does_not_touch_subscriptions(self):
        for cap in (8, 2):
            plan = {'allowed_queues': ['a'], 'plans': {'cluster': {'concurrency': cap}}}
            self.live.update(queue_target(plan, agent=True, scope=None), None)
        self.consumer.cancel_task_queue.assert_not_called()
        self.consumer.add_task_queue.assert_not_called()
        self.consumer.pool.assert_not_called()

    def test_deferred_callback_reads_latest_plan(self):
        pending = []
        self.consumer.call_soon.side_effect = pending.append
        self.live.update(set(), None)
        self.live.update({'a'}, None)
        for callback in pending:
            callback()
        self.consumer.cancel_task_queue.assert_not_called()

    def test_failed_change_retries_from_real_subscriptions(self):
        self.consumer.add_task_queue.side_effect = [OSError(), None]
        with self.assertLogs('celery.concurrency', level='WARNING'):
            self.live.update({'a', 'b'}, None)
        self.live.update({'a', 'b'}, None)
        self.assertEqual(self.consumer.add_task_queue.call_count, 2)

    @patch('celery_balance.apply.subprocess.run')
    def test_resize_only_targets_one_prefork_worker(self, run):
        run.return_value.returncode = 0
        plan = SimpleNamespace(hostname='sample', pool='prefork', concurrency=2)
        self.assertTrue(try_pool_resize(Path.cwd(), plan, 3))
        self.assertIn('--destination=celery@sample', run.call_args.args[0])
