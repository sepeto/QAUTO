import json
import tempfile
import unittest
from pathlib import Path

from qauto import artefacto, ensayo, dashboard


class TestArtefacto(unittest.TestCase):
    def test_resultados_invalido_no_llega_a_disco(self):
        """RF-04: el artefacto que v3 no validaba, ahora sí."""
        with tempfile.TemporaryDirectory() as tmp:
            malo = json.dumps({"esquema": 4, "resultados": [{"test": "x"}]})  # falta veredicto/tipo
            cod, _ = artefacto.escribir(tmp, "resultados", malo)
            self.assertEqual(cod, 1)
            self.assertFalse((Path(tmp) / "resultados.json").exists())

    def test_resultados_valido_se_escribe(self):
        with tempfile.TemporaryDirectory() as tmp:
            bueno = json.dumps({"esquema": 4, "resultados": [
                {"test": "x", "veredicto": "pasa", "tipo": "e2e"}]})
            cod, _ = artefacto.escribir(tmp, "resultados", bueno)
            self.assertEqual(cod, 0)
            self.assertTrue((Path(tmp) / "resultados.json").exists())


class TestEnsayo(unittest.TestCase):
    def test_ensayo_encuentra_el_fallo(self):
        with tempfile.TemporaryDirectory() as tmp:
            cod, msg = ensayo.correr(con_fallo=True, base_dir=tmp)
            self.assertEqual(cod, 0, msg)

    def test_ensayo_sin_fallo_da_rojo(self):
        with tempfile.TemporaryDirectory() as tmp:
            cod, _ = ensayo.correr(con_fallo=False, base_dir=tmp)
            self.assertEqual(cod, 1)

    def test_dashboard_autocontenido(self):
        """RF-21: sin http(s):// ni fetch( fuera de datos."""
        with tempfile.TemporaryDirectory() as tmp:
            ensayo.correr(con_fallo=True, base_dir=tmp)
            run_dir = Path(tmp) / "ensayo-run"
            html = dashboard.generar(run_dir).read_text(encoding="utf-8")
            self.assertIn("Pasan, pero no me los creería", html)
            self.assertNotIn("http://", html)
            self.assertNotIn("fetch(", html)


if __name__ == "__main__":
    unittest.main()
