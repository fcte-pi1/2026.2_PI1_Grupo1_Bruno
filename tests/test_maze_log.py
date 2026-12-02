import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'firmware' / 'autonomo'))
from maze_log import RunLog


class LogTests(unittest.TestCase):
    def test_persists_samples_and_reason_with_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / 'run.jsonl')
            log = RunLog(path, dict(seconds=180), max_records=2)
            for i in range(3):
                log.sample(i, dict(front=30, left=None, right=20), 'forward', 150, 150, 120)
            log.finish(180000, 'tempo_concluido')
            rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
            self.assertEqual(len(rows), 4)
            self.assertEqual(rows[0]['config']['seconds'], 180)
            self.assertEqual(rows[-1]['reason'], 'tempo_concluido')
            self.assertEqual(rows[-1]['samples'], 2)
            self.assertIsNone(rows[1]['left'])

    def test_preserves_previous_run(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / 'run.jsonl')
            Path(path).write_text('original\n')
            log = RunLog(path, dict(seconds=180))
            log.finish(1000, 'sem_progresso_no_giro')
            self.assertEqual(Path(path + '.previous').read_text(), 'original\n')
            self.assertIn('sem_progresso_no_giro', Path(path).read_text())

    def test_unwritable_path_disables_logging(self):
        with tempfile.TemporaryDirectory() as directory:
            log = RunLog(str(Path(directory) / 'missing' / 'run.jsonl'), {})
            log.sample(0, dict(front=30, left=20, right=20), 'forward', 150, 150, 120)
            log.finish(1, 'fim')
            self.assertIsNone(log.file)
