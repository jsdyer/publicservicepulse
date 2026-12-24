import json, unittest, tempfile
from pathlib import Path
from scripts import refresh_workforce as w

class Workforce(unittest.TestCase):
    def test_archive(self):
        status=json.loads((w.OUT/'status.json').read_bytes())
        raw=(w.OUT/status['editions'][-1]['file']).read_bytes()
        self.assertEqual(w.digest(raw),status['sha256'])
        d=json.loads(raw)
        self.assertEqual(status['rows'],len(d['records']))
        self.assertGreaterEqual(len(d['records']),status['organizations'])
        self.assertEqual(len(d['outcomes']),3)
        self.assertTrue(all(len(r['values'])==7 for r in d['records']))
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            w.publish(d,'sample',folder)
            w.publish(d,'sample',folder)
            altered=dict(d,shortcuts=d['shortcuts']+['Department of Finance Canada'])
            w.publish(altered,'sample',folder)
            self.assertEqual(len(json.loads((folder/'status.json').read_bytes())['editions']),2)
            with self.assertRaises(ValueError):w.publish(dict(d,asof='2020-01-01'),'sample',folder)
    def test_number_and_schema(self):
        self.assertEqual(w.number('231, 801'),231801)
        with self.assertRaises(ValueError):w.number('pending')
        with self.assertRaises(ValueError):w.parse(b'<main>Workforce reductions</main>')
