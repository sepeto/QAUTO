import json
import tempfile
import unittest
from pathlib import Path

from qauto import juicio


class TestJuicio(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = Path(self.tmp.name)
        self.calib = juicio.cargar_calibracion(self.run)  # rúbrica base

    def tearDown(self):
        self.tmp.cleanup()

    def _anclaje(self, metrica, banda):
        return self.calib["metricas_fijas"][metrica]["bandas"][str(banda)]

    def test_ponderar(self):
        metricas = {"credibilidad": {"valor": 100}, "impacto": {"valor": 0}}
        pesos = {"credibilidad": 1, "impacto": 1}
        self.assertEqual(juicio.ponderar(metricas, pesos), 50.0)

    def test_anclaje_literal_ok(self):
        j = {"metricas": {"credibilidad": {"valor": 75, "banda": 75,
             "anclaje_citado": self._anclaje("credibilidad", 75)}}}
        self.assertEqual(juicio.validar_anclajes(j, self.calib), [])

    def test_anclaje_parafraseado_falla(self):
        j = {"metricas": {"credibilidad": {"valor": 75, "banda": 75,
             "anclaje_citado": "más o menos creíble"}}}
        self.assertTrue(juicio.validar_anclajes(j, self.calib))

    def test_desviacion_plana(self):
        metricas = {"a": {"valor": 50}, "b": {"valor": 52}, "c": {"valor": 51}}
        self.assertIn("desviacion_plana", juicio.avisos(metricas, {"aviso_desviacion_plana": 15}))

    def test_no_me_los_creeria(self):
        res = {"esquema": 4, "resultados": [{
            "test": "t1", "veredicto": "pasa", "tipo": "e2e",
            "juicio": {"metricas": {
                "credibilidad": {"valor": 25, "banda": 25, "anclaje_citado": self._anclaje("credibilidad", 25)},
                "impacto": {"valor": 75, "banda": 75, "anclaje_citado": self._anclaje("impacto", 75)},
                "claridad": {"valor": 75, "banda": 75, "anclaje_citado": self._anclaje("claridad", 75)}},
                "nota": 0, "pesos_de": "x"}}]}
        (self.run / "resultados.json").write_text(json.dumps(res), encoding="utf-8")
        # calibración por defecto: usa pesos_por_defecto
        salida = juicio.evaluar_run(self.run)
        self.assertEqual(len(salida["no_me_los_creeria"]), 1)
        self.assertEqual(salida["problemas"], [])


if __name__ == "__main__":
    unittest.main()
