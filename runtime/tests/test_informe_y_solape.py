"""Tests del relato, `fusionar`, el solape y las puertas del Director."""
from __future__ import annotations

import io
import json
import os
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from qauto import artefacto, contratos, director, fusionar, relato
from qauto.estado import Estado

def relato_min(**cambios) -> dict:
    r = {"esquema": 1, "titulo": "Web de prueba · auditoría", "titulo_corto": "QAuto prueba",
         "subtitulo": "nivel profundo", "objetivo": "https://ejemplo.invalid/", "provisional": True,
         "veredicto": {"estado": "aviso", "frase": "Funciona, con dos reservas.",
                       "parrafos": ["Primer párrafo corto.", "Segundo párrafo corto."]},
         "ideas_clave": [{"estado": "pasa", "titulo": "El alta funciona", "texto": "Se completa sin ayuda."}],
         "pasos_hero": {"1": "Entrar", "2": "Comprar"},
         "flujos": [{"test": "t-hero", "nombre": "Compra completa", "url": "https://ejemplo.invalid/",
                     "resumen": "Se compra de principio a fin.",
                     "pasos": {"1": {"estado": "pasa", "idea": "Entra sin problemas."},
                               "2": {"estado": "aviso", "idea": "Paga, pero tarda.",
                                     "detalle": "POST /api/pago responde en 9 s."}}}],
         "grupos_hallazgos": [{"tema": "Lentitud", "idea": "Pagar tarda demasiado.",
                               "items": [{"id": "H1", "severidad": "media", "titulo": "Pago lento",
                                          "idea": "Tarda nueve segundos en confirmar.",
                                          "detalle": "p95 9,1 s", "evidencia": []}]}]}
    r.update(cambios)
    return r


def ficha(test, veredicto="pasa", **extra):
    f = {"test": test, "veredicto": veredicto, "tipo": "e2e", "estado_breve": f"{test}",
         "evidencia": [{"paso": "1. entra", "captura": "capturas/a.png", "t_video": 1.0,
                         "esperado": "Entra", "ocurrido": "Entra"}]}
    f.update(extra)
    return f


def silencio(fn, *a, **k):
    with redirect_stdout(io.StringIO()) as buf:
        out = fn(*a, **k)
    return out, buf.getvalue()


# ───────────────────────────────────────────────────────── el contrato

class TestContratoRelato(unittest.TestCase):
    def test_relato_minimo_valida(self):
        self.assertEqual(contratos.validar_artefacto("relato", relato_min()), [])

    def test_mas_de_seis_ideas_no_vale(self):
        ideas = [{"estado": "pasa", "titulo": f"Idea {i}", "texto": "x."} for i in range(7)]
        err = contratos.validar_artefacto("relato", relato_min(ideas_clave=ideas))
        self.assertTrue(any("maxItems" in e for e in err), err)

    def test_mas_de_dos_parrafos_no_vale(self):
        v = {"estado": "falla", "frase": "x.", "parrafos": ["a", "b", "c"]}
        self.assertTrue(contratos.validar_artefacto("relato", relato_min(veredicto=v)))

    def test_estado_y_severidad_cerrados(self):
        r = relato_min()
        r["flujos"][0]["pasos"]["1"]["estado"] = "regular"
        self.assertTrue(contratos.validar_artefacto("relato", r))
        r = relato_min()
        r["grupos_hallazgos"][0]["items"][0]["severidad"] = "grave"
        self.assertTrue(contratos.validar_artefacto("relato", r))

    def test_campo_desconocido_no_vale(self):
        self.assertTrue(contratos.validar_artefacto("relato", relato_min(inventado=1)))

    def test_artefacto_relato_se_valida_al_escribir(self):
        with tempfile.TemporaryDirectory() as tmp:
            malo = relato_min()
            del malo["veredicto"]
            cod, msg = artefacto.escribir(tmp, "relato", json.dumps(malo))
            self.assertEqual(cod, 1)
            self.assertFalse((Path(tmp) / "relato.json").exists())
            cod, _ = artefacto.escribir(tmp, "relato", json.dumps(relato_min()))
            self.assertEqual(cod, 0)
            self.assertIn("relato", artefacto.NOMBRES_VALIDOS)


# ───────────────────────────────────────────────────────── relato.py

class TestRelato(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.run = Path(self._tmp.name) / "run"
        Estado.crear(self.run, objetivo="https://ejemplo.invalid/")

    def tearDown(self):
        self._tmp.cleanup()

    def _escribir(self, r):
        (self.run / "relato.json").write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")

    def test_title_sale_de_titulo_corto(self):
        self._escribir(relato_min())
        html = relato.generar(self.run).read_text(encoding="utf-8")
        self.assertIn("<title>QAuto prueba</title>", html)

    def test_title_sale_de_titulo_si_no_hay_corto(self):
        self._escribir(relato_min(titulo_corto=None))
        html = relato.generar(self.run).read_text(encoding="utf-8")
        self.assertIn("<title>Web de prueba · auditoría</title>", html)

    def test_sin_relato_falla_salvo_provisional(self):
        with self.assertRaises(relato.SinRelato):
            relato.generar(self.run)
        html = relato.generar(self.run, provisional=True).read_text(encoding="utf-8")
        self.assertIn('"provisional": true', html)
        self.assertIn("Todavía no hay relato", html)

    def test_provisional_anula_lo_que_diga_el_relato(self):
        self._escribir(relato_min(provisional=False))
        html = relato.generar(self.run, provisional=True).read_text(encoding="utf-8")
        self.assertIn('"provisional": true', html)

    def test_marcar_definitivo_reescribe_validado(self):
        self._escribir(relato_min(provisional=True))
        html = relato.marcar_definitivo(self.run).read_text(encoding="utf-8")
        self.assertIn('"provisional": false', html)
        d = json.loads((self.run / "relato.json").read_text(encoding="utf-8"))
        self.assertIs(d["provisional"], False)

    def test_revisar_redaccion_senala_titulos_largos_y_jerga(self):
        r = relato_min()
        r["ideas_clave"][0]["titulo"] = "Un título que tiene muchas más de siete palabras"
        r["flujos"][0]["pasos"]["1"]["idea"] = "El endpoint /api/login devuelve HTTP 500."
        avisos = relato.revisar_redaccion(r)
        self.assertTrue(any("titulo" in a for a in avisos), avisos)
        self.assertTrue(any("jerga" in a for a in avisos), avisos)
        self.assertEqual(relato.revisar_redaccion(relato_min()), [])

    def test_cli_relato_rechaza_relato_invalido(self):
        malo = relato_min()
        malo["ideas_clave"] = "no es lista"
        self._escribir(malo)
        from qauto.cli import main
        cod, out = silencio(main, ["relato", "--run-dir", str(self.run)])
        self.assertEqual(cod, 1)
        self.assertIn("inválido", out)


# ───────────────────────────────────────────────────────── fusionar

class TestFusionar(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.run = Path(self._tmp.name)
        (self.run / "_parcial").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def _parcial(self, nombre, fichas, edad=0):
        f = self.run / "_parcial" / nombre
        f.write_text(json.dumps({"esquema": 4, "resultados": fichas}), encoding="utf-8")
        t = time.time() - edad
        os.utime(f, (t, t))

    def _ids(self):
        d = json.loads((self.run / "resultados.json").read_text(encoding="utf-8"))
        return [r["test"] for r in d["resultados"]]

    def test_une_parciales_validado(self):
        self._parcial("a.json", [ficha("t1"), ficha("t2")], edad=20)
        self._parcial("b.json", [ficha("t3", "falla")], edad=10)
        cod, msg, res = silencio(fusionar.fusionar, self.run)[0]
        self.assertEqual(cod, 0, msg)
        self.assertEqual(self._ids(), ["t1", "t2", "t3"])
        d = json.loads((self.run / "resultados.json").read_text(encoding="utf-8"))
        self.assertEqual(contratos.validar_artefacto("resultados", d), [])

    def test_duplicado_identico_cuenta_una_vez(self):
        self._parcial("a.json", [ficha("t1")], edad=20)
        self._parcial("b.json", [ficha("t1"), ficha("t2")], edad=10)
        cod, _, res = fusionar.fusionar(self.run)
        self.assertEqual(cod, 0)
        self.assertEqual(self._ids(), ["t1", "t2"])
        self.assertEqual(res["repetidos_identicos"], 1)

    def test_conflicto_no_escribe(self):
        self._parcial("a.json", [ficha("t1", "pasa")], edad=20)
        self._parcial("b.json", [ficha("t1", "falla")], edad=10)
        cod, msg, _ = fusionar.fusionar(self.run)
        self.assertEqual(cod, 1)
        self.assertIn("t1", msg)
        self.assertFalse((self.run / "resultados.json").exists())

    def test_ultimo_gana_resuelve_por_fecha(self):
        self._parcial("z-viejo.json", [ficha("t1", "falla")], edad=50)
        self._parcial("a-nuevo.json", [ficha("t1", "pasa")], edad=5)
        cod, _, res = fusionar.fusionar(self.run, ultimo_gana=True)
        self.assertEqual(cod, 0)
        d = json.loads((self.run / "resultados.json").read_text(encoding="utf-8"))
        self.assertEqual([r["veredicto"] for r in d["resultados"]], ["pasa"])
        self.assertEqual(len(res["conflictos"]), 1)

    def test_parcial_invalido_para_la_fusion(self):
        self._parcial("a.json", [ficha("t1")])
        (self.run / "_parcial" / "b.json").write_text(json.dumps({"esquema": 4, "resultados": [{"test": "x"}]}),
                                                        encoding="utf-8")
        cod, msg, _ = fusionar.fusionar(self.run)
        self.assertEqual(cod, 1)
        self.assertIn("b.json", msg)
        self.assertFalse((self.run / "resultados.json").exists())

    def test_conserva_lo_previo_que_no_viene_en_parciales(self):
        (self.run / "resultados.json").write_text(
            json.dumps({"esquema": 4, "resultados": [ficha("t0"), ficha("t1", "falla")]}), encoding="utf-8")
        self._parcial("a.json", [ficha("t1", "pasa")])
        cod, _, _ = fusionar.fusionar(self.run)
        self.assertEqual(cod, 0)
        self.assertEqual(self._ids(), ["t0", "t1"])
        d = json.loads((self.run / "resultados.json").read_text(encoding="utf-8"))
        self.assertEqual(d["resultados"][1]["veredicto"], "pasa")   # el parcial manda

    def test_juicios_no_se_fusionan_y_se_aplican(self):
        self._parcial("a.json", [ficha("t1"), ficha("t2")])
        (self.run / "_parcial" / "juicios-a.json").write_text(
            json.dumps({"t1": {"procedencia": "qauto-juez (a)", "metricas": {}}}), encoding="utf-8")
        (self.run / "_parcial" / "_notas.json").write_text("{}", encoding="utf-8")
        cod, msg, res = silencio(fusionar.fusionar, self.run)[0]
        self.assertEqual(cod, 0, msg)
        self.assertEqual(res["parciales"], ["a.json"])
        self.assertEqual(res["juicios_aplicados"], 1)
        d = json.loads((self.run / "resultados.json").read_text(encoding="utf-8"))
        self.assertIn("juicio", d["resultados"][0])
        self.assertNotIn("juicio", d["resultados"][1])

    def test_sin_parciales_falla(self):
        (self.run / "_parcial").rmdir()
        self.assertEqual(fusionar.fusionar(self.run)[0], 1)

    def test_queda_en_el_journal_si_hay_run(self):
        Estado.crear(self.run, objetivo="x")
        self._parcial("a.json", [ficha("t1")])
        fusionar.fusionar(self.run)
        self.assertIn('"tipo": "fusion"', (self.run / "journal.jsonl").read_text(encoding="utf-8"))


# ───────────────────────────────────────────────────────── solape en el Director

class TestSolape(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.run = Path(self._tmp.name) / "run"
        Estado.crear(self.run, objetivo="x")
        silencio(director.ejecutar, self.run, "1")

    def tearDown(self):
        self._tmp.cleanup()

    def _fase(self, f):
        return Estado.cargar(self.run).datos["fases"][f]

    def test_42_se_abre_y_cierra_sin_esperar_al_mapa(self):
        cod, _ = silencio(director.ejecutar, self.run, "4.2", solapar_fase=True)
        self.assertEqual(cod, 0)
        self.assertEqual(self._fase("4.2")["estado"], "en_curso")
        self.assertEqual(self._fase("4.2")["solape"]["con"], ["2", "3", "4.1"])
        diario = (self.run / "journal.jsonl").read_text(encoding="utf-8")
        self.assertIn('"tipo": "solape"', diario)
        cod, _ = silencio(director.ejecutar, self.run, "4.2")
        self.assertEqual(cod, 0)
        self.assertEqual(self._fase("4.2")["estado"], "completada")
        self.assertEqual(self._fase("2")["estado"], "pendiente")

    def test_sin_solape_la_42_sigue_esperando(self):
        cod, out = silencio(director.ejecutar, self.run, "4.2")
        self.assertEqual(cod, 1)
        self.assertIn("anteriores sin cerrar", out)

    def test_solo_las_fases_de_la_tabla_admiten_solape(self):
        cod, out = silencio(director.ejecutar, self.run, "6", solapar_fase=True)
        self.assertEqual(cod, 2)
        self.assertEqual(self._fase("6")["estado"], "pendiente")

    def test_la_5_exige_un_hallazgo_grave(self):
        cod, out = silencio(director.ejecutar, self.run, "5", solapar_fase=True)
        self.assertEqual(cod, 1)
        self.assertIn("hallazgos graves", out)
        (self.run / "_parcial").mkdir()
        (self.run / "_parcial" / "lote.json").write_text(
            json.dumps({"esquema": 4, "resultados": [ficha("t9", "falla")]}), encoding="utf-8")
        self.assertEqual(director.hallazgos_graves(self.run), ["t9"])
        # sigue necesitando el mapa y los journeys cerrados (2 y 3 no están en abre_sin)
        cod, out = silencio(director.ejecutar, self.run, "5", solapar_fase=True)
        self.assertEqual(cod, 1)
        for f in ("2", "3"):
            Estado.cargar(self.run).cerrar(f)
        cod, _ = silencio(director.ejecutar, self.run, "5", solapar_fase=True)
        self.assertEqual(cod, 0)
        self.assertEqual(self._fase("5")["solape"]["graves_al_abrir"], ["t9"])
        # pero no CIERRA hasta que 4.1 y 4.2 estén cerradas
        cod, _ = silencio(director.ejecutar, self.run, "5")
        self.assertEqual(cod, 1)

    def test_fase_6_exige_relato(self):
        from qauto import ensayo
        for f in ("2", "3", "4.1", "4.2", "5"):
            Estado.cargar(self.run).cerrar(f)
        artefacto.escribir(self.run, "auditoria", json.dumps(ensayo._auditoria(False)))
        cod, out = silencio(director.ejecutar, self.run, "6", forzar=True)
        self.assertEqual(cod, 1)
        self.assertIn("relato.json", out)
        artefacto.escribir(self.run, "relato", json.dumps(relato_min()))
        cod, out = silencio(director.ejecutar, self.run, "6", forzar=True)
        self.assertEqual(cod, 0, out)
        self.assertTrue((self.run / "informe" / "index.html").exists())

    def test_plan_anuncia_solape_y_relato(self):
        texto = director.plan_texto()
        self.assertIn("admite --solapar", texto)
        self.assertIn("relato.json", texto)




class TestPuertaDocumentos(unittest.TestCase):
    """La 7 y la 8 no se cierran sin su documento (antes se cerraban al abrirlas)."""

    def test_fase_7_exige_respuestas_y_examen(self):
        with tempfile.TemporaryDirectory() as d:
            ok, motivo = director.gate(d, "7", "exhaustivo")
            self.assertFalse(ok)
            self.assertIn("examen.md", motivo)
            (Path(d) / "_ciego").mkdir()
            (Path(d) / "_ciego" / "respuestas.md").write_text("1. …", encoding="utf-8")
            (Path(d) / "examen.md").write_text("   ", encoding="utf-8")
            self.assertFalse(director.gate(d, "7", "exhaustivo")[0])
            (Path(d) / "examen.md").write_text("# Examen", encoding="utf-8")
            self.assertTrue(director.gate(d, "7", "exhaustivo")[0])

    def test_fase_8_exige_retrospectiva(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(director.gate(d, "8", "estandar")[0])
            (Path(d) / "retrospectiva.md").write_text("# Retro", encoding="utf-8")
            self.assertTrue(director.gate(d, "8", "estandar")[0])

    def test_fase_41_exige_esperado_y_ocurrido(self):
        with tempfile.TemporaryDirectory() as d:
            f = ficha("t1")
            f["evidencia"][0].pop("ocurrido")
            (Path(d) / "resultados.json").write_text(json.dumps({"resultados": [f]}), encoding="utf-8")
            ok, motivo = director.gate(d, "4.1", "estandar")
            self.assertFalse(ok)
            self.assertIn("ocurrido", motivo)
            (Path(d) / "resultados.json").write_text(json.dumps({"resultados": [ficha("t1")]}), encoding="utf-8")
            self.assertIn("sin captura", director.gate(d, "4.1", "estandar")[1])     # la ruta no basta
            (Path(d) / "capturas").mkdir()
            (Path(d) / "capturas" / "a.png").write_bytes(b"x")
            self.assertTrue(director.gate(d, "4.1", "estandar")[0])

    def test_fase_6_no_cierra_con_un_grave_sin_refutar(self):
        with tempfile.TemporaryDirectory() as d:
            h = {"id": "H1", "severidad": "alta", "refutacion": {"estado": "sin_refutar"}}
            (Path(d) / "auditoria.json").write_text(json.dumps({"hallazgos": [h]}), encoding="utf-8")
            ok, motivo = director.gate(d, "6", "estandar")
            self.assertFalse(ok)
            self.assertIn("H1", motivo)

    def test_una_fase_fallida_bloquea_las_siguientes(self):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "run"
            Estado.crear(run, objetivo="x")
            silencio(director.ejecutar, run, "1")
            self.assertEqual(silencio(director.ejecutar, run, "2")[0], 1)      # sin mapa: falla
            cod, out = silencio(director.ejecutar, run, "3")
            self.assertEqual(cod, 1)
            self.assertIn("anteriores sin cerrar", out)


if __name__ == "__main__":
    unittest.main()
