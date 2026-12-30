import tempfile
import unittest
from pathlib import Path

from qauto import cola, ui


class TestPuenteWeb(unittest.TestCase):
    def test_lanzar_crea_run_y_encola(self):
        with tempfile.TemporaryDirectory() as base:
            r = ui.lanzar(base, {"url": "https://demo.test", "profundidad": "profundo",
                                 "checks": ["SEO", "Seguridad"]})
            self.assertIn("run", r)
            self.assertTrue((Path(r["run_dir"]) / "estado.json").exists())
            # el pedido quedó en la cola
            self.assertEqual(len(cola.pendientes(base)), 1)

    def test_siguiente_saca_y_marca_tomado(self):
        with tempfile.TemporaryDirectory() as base:
            ui.lanzar(base, {"url": "https://a.test", "profundidad": "estandar"})
            ped = cola.siguiente(base)
            self.assertEqual(ped["profundidad"], "estandar")
            self.assertEqual(len(cola.pendientes(base)), 0)  # ya no está pendiente

    def test_panel_estado_refleja_activo(self):
        with tempfile.TemporaryDirectory() as base:
            ui.lanzar(base, {"url": "https://b.test", "profundidad": "exhaustivo"})
            panel = ui.panel_estado(base)
            self.assertIsNotNone(panel["activo"])
            self.assertEqual(panel["activo"]["profundidad"], "exhaustivo")
            self.assertEqual(len(panel["activo"]["fases"]), 9)

    def test_parar_escribe_flag(self):
        with tempfile.TemporaryDirectory() as base:
            ui.lanzar(base, {"url": "https://c.test"})
            self.assertTrue(ui.parar(base)["parado"])
            act = ui._activo(base)
            self.assertTrue((act / "_control_stop").exists())


if __name__ == "__main__":
    unittest.main()
