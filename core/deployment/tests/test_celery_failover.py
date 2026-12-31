"""Живой воркер без пульса узла должен завершить уже взятые задачи без новых подписок."""

import json
import unittest
from unittest.mock import Mock

import _bootstrap  # noqa: F401
from celery_balance.cluster import retire_missing_agents
from celery_balance.cluster_plan import NodePlan
from celery_balance.constants import NODE_KEY_PREFIX, PLAN_KEY_PREFIX


class RetireAgentTests(unittest.TestCase):
    def test_only_absent_agent_with_nonempty_plan_gets_conditional_withdrawal(self):
        client = Mock()
        plans = {
            'active': (False, ['a']),
            'gone': (False, ['b']),
            'empty': (False, []),
            'manager': (True, ['c']),
            'unknown': (None, ['d']),
        }
        records = {PLAN_KEY_PREFIX + node: json.dumps(dict(
            node_id=node, primary=role, allowed_queues=queues
        )) for node, (role, queues) in plans.items()}
        records[PLAN_KEY_PREFIX + 'damaged'] = 'bad json'
        client.scan_iter.return_value = list(records)
        client.get.side_effect = records.get
        retire_missing_agents(client, [NodePlan('active', False, ['a'], 1, 1, {}, {}, [])], 600)
        client.eval.assert_called_once()
        _, count, heartbeat, plan, expected, updated, ttl = client.eval.call_args.args
        self.assertEqual((count, heartbeat, plan, ttl),
                         (2, NODE_KEY_PREFIX + 'gone', PLAN_KEY_PREFIX + 'gone', 600))
        self.assertEqual(expected, records[plan])
        data = json.loads(updated)
        self.assertEqual(data['allowed_queues'], [])
        self.assertEqual(data['plans']['cluster']['concurrency'], 0)


class InventoryPublicationTests(unittest.TestCase):
    def test_only_status_and_version_are_published_with_package_name(self):
        from celery_balance.cluster import publish_node

        client = Mock()
        settings = Mock(node_id='node', cluster_role='agent', node_ttl_sec=90)
        budget = Mock()
        budget.to_dict.return_value = {}
        publish_node(client, settings, budget, states={
            'demo': dict(status='ready', actual_version='1', reason='private value'),
        })
        data = json.loads(client.set.call_args.args[1])
        self.assertEqual(data['packages'], [dict(name='demo', status='ready', actual_version='1')])
        self.assertNotIn('private value', str(data))
