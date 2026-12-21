"""Large, scoped network snapshots must leave room for the model's next turn."""
import json
import unittest

from test_process_integration import Fixture, Model


class NetworkContextIntegration(unittest.TestCase):
    def test_isolated_hawk_completes_after_three_large_site_reads(self):
        stamp = '2026-12-21T00:00:00Z'

        def configure(config, directory, agents):
            nodes = ['bastion', 'node-home', 'node-almorox']
            principal = config['principals'][0]
            principal['nodes'] = nodes
            principal['grants'] = [dict(capability='network.topology.read', node=n, resource='network') for n in nodes]
            path = agents / 'hawk/agent.json'
            definition = json.loads(path.read_text())
            definition['nodes'] = nodes
            definition['requestedCapabilities'] = ['network.topology.read']
            path.write_text(json.dumps(definition))
            devices = {}
            for site in ['home-a', 'home-b']:
                for i in range(60):
                    identifier = f'{site}-device-{i}'
                    devices[identifier] = dict(id=identifier, site=site, kind='host', protocol='ip', presence='unknown',
                        identity='unverified-' + 'x' * 80, addresses=[f'192.0.2.{i+1}'],
                        sources=['owned-passive-fixture'], first_seen=stamp, last_positive_observation_at=stamp)
            devices['camera'] = dict(id='camera-must-not-leak', site='home-a', kind='camera')
            snapshot = directory / 'network.json'
            snapshot.write_text(json.dumps(dict(updated_at=stamp, devices=devices)))
            config['observationFile'] = str(snapshot)

        previous = Model.mode
        Model.mode = 'network-context'
        Model.budget_requests = []
        fixture = None
        try:
            fixture = Fixture(identity='hawk', configure=configure)
            result = fixture.host('hawk', extra=['--prompt', 'Compare authorized network observations from the three nodes.'], isolated=True)
            self.assertEqual(0, result.returncode, result.stderr)
            self.assertEqual(2, len(Model.budget_requests), 'The post-tool model turn must reach the provider')
            followup = Model.budget_requests[-1]
            self.assertLess(len(json.dumps(followup).encode()), 48000)
            outputs = [json.loads(m['content']) for m in followup['messages'] if m['role'] == 'tool']
            self.assertEqual(3, len(outputs))
            for node, output in zip(['bastion', 'node-home', 'node-almorox'], outputs):
                self.assertEqual('Executed', output['status'])
                evidence = output['data']
                self.assertEqual('cached', evidence['status'])
                self.assertEqual(stamp, evidence['updatedAt'])
                self.assertEqual(60, evidence['matchingDevices'])
                self.assertGreater(evidence['omittedDevices'], 0)
                self.assertEqual(60, len(evidence['devices']) + evidence['omittedDevices'])
                self.assertLess(len(json.dumps(json.dumps(evidence)).encode()), 4096)
                self.assertIn('not liveness', evidence['freshness'])
                self.assertTrue(all(d['presence'] == 'unknown' and d['last_positive_observation_at'] == stamp for d in evidence['devices']))
                site = 'home-b' if node == 'node-almorox' else 'home-a'
                self.assertTrue(all(d['id'].startswith(site) for d in evidence['devices']))
                self.assertNotIn('camera-must-not-leak', json.dumps(evidence))
            self.assertIn('HERD_OK', result.stdout)
        finally:
            Model.mode = previous
            if fixture:
                fixture.close()
