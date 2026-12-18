import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class RepoTests(unittest.TestCase):
    def test_config_valid(self):
        data = json.loads((ROOT / 'config.example.json').read_text(encoding='utf-8'))
        self.assertTrue(data['services'])
        for svc in data['services']:
            for key in ('id', 'name', 'kind', 'port', 'order', 'color', 'start', 'stop', 'status'):
                self.assertIn(key, svc)

    def test_panel_compiles(self):
        compile((ROOT / 'panel.py').read_text(encoding='utf-8'), 'panel.py', 'exec')


if __name__ == '__main__':
    unittest.main()
