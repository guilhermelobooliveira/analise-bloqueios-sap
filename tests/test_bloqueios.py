import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
import bloqueios
AS_OF = "2026-01-02T12:00:00+00:00"

class BloqueiosTests(unittest.TestCase):
    def csv_file(self, body):
        tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", suffix=".csv", delete=False)
        tmp.write(body); tmp.close(); self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return tmp.name

    def test_sample_age_signal_aggregation(self):
        result = bloqueios.analyze(PROJECT / "examples/bloqueios.csv", AS_OF)
        self.assertEqual(result["total_bloqueios"], 3)
        self.assertEqual(result["sinalizacoes"], {"normal": 1, "aviso": 1, "critico": 1})
        self.assertEqual(result["por_bloqueador"][0], {"bloqueador": "USER_A", "quantidade": 2, "idade_maxima_horas": 4.0})

    def test_inclusive_threshold_edges_and_custom_limits(self):
        text = "id,bloqueador,bloqueado,desde\n" + "A,U,V,2026-01-02T11:00:00+00:00\n" + "B,U,W,2026-01-02T08:00:00+00:00\n"
        result = bloqueios.analyze(self.csv_file(text), AS_OF, 1, 4)
        self.assertEqual([r["sinalizacao"] for r in result["registros"]], ["aviso", "critico"])
        self.assertEqual(bloqueios.analyze(self.csv_file(text), AS_OF, 0, 0.5)["registros"][0]["sinalizacao"], "critico")

    def test_invalid_header_duplicates_future_and_naive_datetime(self):
        cases = [
            ("wrong\n", AS_OF),
            ("id,bloqueador,bloqueado,desde\nA,U,V,2026-01-02T11:00:00+00:00\nA,U,W,2026-01-02T10:00:00+00:00\n", AS_OF),
            ("id,bloqueador,bloqueado,desde\nA,U,V,2026-01-02T13:00:00+00:00\n", AS_OF),
            ("id,bloqueador,bloqueado,desde\nA,U,V,2026-01-02T11:00:00\n", AS_OF),
        ]
        for content, ref in cases:
            with self.subTest(content=content), self.assertRaises(bloqueios.InputError):
                bloqueios.analyze(self.csv_file(content), ref)
        with self.assertRaises(bloqueios.InputError): bloqueios.analyze(PROJECT / "examples/bloqueios.csv", "2026-01-02T12:00:00")

    def test_bad_thresholds_and_cli(self):
        with self.assertRaises(bloqueios.InputError): bloqueios.analyze(PROJECT / "examples/bloqueios.csv", AS_OF, 5, 4)
        with self.assertRaises(bloqueios.InputError): bloqueios.analyze(PROJECT / "examples/bloqueios.csv", AS_OF, float("nan"), 4)
        good = subprocess.run([sys.executable, str(PROJECT / "bloqueios.py"), "--arquivo", str(PROJECT / "examples/bloqueios.csv"), "--as-of", AS_OF], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0); self.assertEqual(json.loads(good.stdout)["total_bloqueios"], 3)
        bad = subprocess.run([sys.executable, str(PROJECT / "bloqueios.py"), "--arquivo", str(PROJECT / "examples/bloqueios.csv"), "--as-of", "2026-01-02T12:00:00"], capture_output=True, text=True)
        self.assertEqual(bad.returncode, 2); self.assertIn("fuso", bad.stderr)

if __name__ == "__main__": unittest.main()
