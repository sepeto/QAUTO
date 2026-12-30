import tempfile
import unittest
from pathlib import Path

from qauto.estado import Estado


class TestTorno(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name) / "run"
        self.est = Estado.crear(self.run, objetivo="x.invalid", preset="p")

    def tearDown(self):
        self.tmp.cleanup()

    def test_abrir_falla_con_anteriores_pendientes(self):
        with self.assertRaises(RuntimeError):
            self.est.abrir("4.1")

    def test_abrir_forzar_deja_traza(self):
        self.est.abrir("4.1", forzar=True)
        self.assertTrue(self.est.datos["fases"]["4.1"]["degradaciones"])

    def test_secuencia_normal(self):
        for f in ["1", "2", "3", "4.1", "4.2", "5", "6", "7", "8"]:
            self.est.abrir(f)
            self.est.cerrar(f)
        self.assertTrue(self.est.cerrar_run())

    def test_segundo_cierre_no_borra_medicion(self):
        self.est.abrir("1")
        self.est.cerrar("1", tokens={"in": 10, "out": 5, "cache_r": 0, "cache_w": 0}, coste_eur=0.02)
        with self.assertRaises(RuntimeError):
            self.est.cerrar("1")
        self.assertEqual(self.est.datos["fases"]["1"]["tokens"]["in"], 10)
        self.assertEqual(self.est.datos["fases"]["1"]["coste_eur"], 0.02)

    def test_omitir_exige_motivo(self):
        with self.assertRaises(ValueError):
            self.est.omitir("1", "")

    def test_cerrar_run_falla_con_pendientes(self):
        with self.assertRaises(RuntimeError):
            self.est.cerrar_run()

    def test_contexto_menor_de_2kb(self):
        import json
        ctx = self.est.contexto("2")
        self.assertLess(len(json.dumps(ctx).encode("utf-8")), 2048)
        self.assertIn("objetivo", ctx)
        self.assertNotIn("estado.json", str(ctx))

    def test_medido_falso_al_crear(self):
        self.assertFalse(self.est.datos["fases"]["1"]["medido"])

    def test_persistencia_valida_esquema(self):
        est2 = Estado.cargar(self.run)
        self.assertEqual(est2.datos["esquema"], 4)


if __name__ == "__main__":
    unittest.main()
