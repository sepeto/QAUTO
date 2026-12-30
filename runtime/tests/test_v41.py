import json
import tempfile
import unittest
from pathlib import Path

from qauto import director, evaluar, validar
from qauto.estado import Estado


class TestPuertas(unittest.TestCase):
    def _run(self, prof):
        tmp = tempfile.mkdtemp()
        run = Path(tmp) / "r"
        Estado.crear(run, objetivo="x.invalid", profundidad=prof)
        return run

    def test_gate_journeys_sin_criterio_falla(self):
        run = self._run("estandar")
        (run / "mapa.json").write_text(json.dumps({"esquema": 4, "objetivo": "x", "estados": [{"id": "a"}]}), encoding="utf-8")
        (run / "journeys.json").write_text(json.dumps({"esquema": 4, "journeys": [{"id": "j", "criterio_aceptacion": ""}]}), encoding="utf-8")
        ok, _ = director.gate(run, "3", "estandar")
        self.assertFalse(ok)

    def test_gate_profundo_exige_mas_pruebas(self):
        run = self._run("profundo")
        estados = [{"id": f"s{i}"} for i in range(10)]
        (run / "mapa.json").write_text(json.dumps({"esquema": 4, "objetivo": "x", "estados": estados}), encoding="utf-8")
        # solo 1 prueba para 10 secciones → puerta profundo falla
        (run / "resultados.json").write_text(json.dumps({"esquema": 4, "resultados": [
            {"test": "t", "veredicto": "pasa", "tipo": "e2e", "evidencia": [{"paso": "p", "captura": "c.png"}]}]}), encoding="utf-8")
        ok, motivo = director.gate(run, "4.1", "profundo")
        self.assertFalse(ok, motivo)

    def test_gate_fase6_exige_juicio_con_procedencia(self):
        run = self._run("estandar")
        (run / "resultados.json").write_text(json.dumps({"esquema": 4, "resultados": [
            {"test": "t", "veredicto": "pasa", "tipo": "e2e", "juicio": {"nota": 5}}]}), encoding="utf-8")
        ok, motivo = director.gate(run, "6", "estandar")
        self.assertFalse(ok)  # sin procedencia ni evaluacion.json


class TestDiario(unittest.TestCase):
    def test_append_y_tail(self):
        tmp = tempfile.mkdtemp()
        run = Path(tmp) / "r"
        est = Estado.crear(run, objetivo="x.invalid")
        est.registrar_paso({"fase": "2", "agente": "cartografo", "salida": "mapa listo"})
        est.registrar_paso({"fase": "3", "agente": "explorador", "salida": "journeys"})
        d = est.diario(5)
        self.assertEqual(len(d), 2)
        self.assertEqual(d[-1]["fase"], "3")

    def test_contexto_incluye_diario(self):
        tmp = tempfile.mkdtemp()
        run = Path(tmp) / "r"
        est = Estado.crear(run, objetivo="x.invalid", profundidad="profundo")
        est.registrar_paso({"fase": "2", "agente": "cartografo", "salida": "ok"})
        ctx = est.contexto("3")
        self.assertEqual(ctx["profundidad"], "profundo")
        self.assertTrue(ctx["diario_reciente"])


class TestEvaluar(unittest.TestCase):
    def test_evaluacion_valida_se_escribe(self):
        with tempfile.TemporaryDirectory() as tmp:
            j = json.dumps({"scores": {"ux": 60, "confianza": 70, "claridad": 65, "adecuacion_negocio": 60},
                            "opinion": "bien", "procedencia": "qauto-evaluador"})
            cod, _ = evaluar.escribir(tmp, j)
            self.assertEqual(cod, 0)
            self.assertTrue((Path(tmp) / "evaluacion.json").exists())

    def test_evaluacion_sin_opinion_falla(self):
        with tempfile.TemporaryDirectory() as tmp:
            j = json.dumps({"scores": {"ux": 1, "confianza": 1, "claridad": 1, "adecuacion_negocio": 1}, "procedencia": "x"})
            cod, _ = evaluar.escribir(tmp, j)
            self.assertEqual(cod, 1)


class TestProcedencia(unittest.TestCase):
    def test_validar_rechaza_juicio_del_autor(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "resultados.json").write_text(json.dumps({"esquema": 4, "resultados": [
                {"test": "t", "veredicto": "pasa", "tipo": "e2e",
                 "juicio": {"nota": 5, "procedencia": "qauto-probador"}}]}), encoding="utf-8")
            cod, problemas = validar.validar_run(tmp)
            self.assertEqual(cod, 1)
            self.assertTrue(any("autor" in p for p in problemas))


if __name__ == "__main__":
    unittest.main()
