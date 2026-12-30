"""El grabador (capturas y vídeos guiados), la regla de evidencias y el consumo."""
from __future__ import annotations

import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path

from qauto import consumo, contratos
from qauto.prueba import Prueba, guarda_lote, problemas_de_evidencia

PAGINA = b"""<!doctype html><meta charset=utf-8><title>x</title><body><p id=t>Llama al 612 345 678 o a ana@ejemplo.invalid</p>
<input id=v value='612345678'><input id=a placeholder='612345678'><input id=n placeholder='Nombre'>
<button onclick="this.textContent='Hecho'">Pulsa</button><script>fetch('/vetado').catch(()=>{})</script>"""


class Manejador(http.server.BaseHTTPRequestHandler):
    vistas: list = []

    def do_GET(self):
        self.vistas.append(self.path)
        self.send_response(200)
        self.send_header("content-type", "text/html")
        self.end_headers()
        self.wfile.write(PAGINA)

    def log_message(self, *a):
        pass


class TestGrabador(unittest.TestCase):
    def test_hero_deja_capturas_video_y_no_toca_la_pagina(self):
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                p.chromium.launch().close()
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"sin navegador: {e}")
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
            class P(Prueba):
                RUN, URL, VETA = Path(t), f"http://127.0.0.1:{srv.server_port}/", "/vetado"
                PAUSA_PORTADA = PAUSA_PASO = 300

            with P("T-1", titulo="Pulsar", hero=True, pasos_bdd=["Dado que abro", "Cuando pulso"]) as p:
                p.paso("Dado que abro", "Llama al 612345678", "Se ve", True)
                p._guia = {"n": 1, "total": 2, "paso": "Enlace al 34612345678 y a x@y.es", "estado": "pasa", "texto": "30/12/2026"}
                p._pinta()
                rotulo = p._guia["paso"] + p._guia["texto"]
                p.pg.click("button")
                hecho = p.pg.inner_text("button")
                p.paso("Cuando pulso", "Dice Hecho", hecho, hecho == "Hecho")
                self.assertTrue(p._pg0.is_closed())         # el vídeo acaba en el último paso…
                self.assertIn("Pulsa", p.pg.inner_text("body"))  # …y la prueba sigue en otra pestaña
                cuerpo = p.pg.inner_text("body")
                tapado = p.pg.evaluate("['v','a','n'].map(i=>!!document.getElementById(i).style.filter)")
            f = p.ficha
            self.assertEqual((f["veredicto"], len(f["evidencia"])), ("pasa", 2))
            self.assertIn("612 345 678", cuerpo)            # se tapa a la vista, no en el texto
            self.assertEqual(rotulo, "Enlace al ••• y a •••30/12/2026")
            self.assertEqual(tapado, [True, True, False])   # también el número que va de ejemplo en un campo
            self.assertNotIn("Cuando pulso", cuerpo)        # la guía vive fuera de la página
            self.assertNotIn("/vetado", Manejador.vistas)
            self.assertLess(f["evidencia"][0]["t_video"], f["evidencia"][1]["t_video"])
            self.assertEqual(problemas_de_evidencia(t, [f]), [])
            with P("T-2", titulo="Normal") as p:
                p.paso("Dado", "x", "x", True)
            self.assertNotIn("video", p.ficha)              # pasa y no es hero: sin vídeo
            with P("T-3", titulo="Falla") as p:
                p.paso("Dado", "x", "y", False)
            self.assertTrue((Path(t) / p.ficha["video"]).stat().st_size)
            guarda_lote(t, "a", [f, p.ficha])
            guarda_lote(t, "a", [p.ficha])
            d = json.loads((Path(t) / "_parcial/a.json").read_text(encoding="utf-8"))
            self.assertEqual(contratos.validar_artefacto("resultados", d), [])
            self.assertEqual(len(d["resultados"]), 2)


class TestEvidencias(unittest.TestCase):
    def test_cada_carencia_se_dice(self):
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "a.png").write_bytes(b"x")
            (Path(t) / "v.webm").write_bytes(b"x")
            ev = lambda c="a.png", s=1: {"paso": "p", "captura": c, "t_video": s}  # noqa: E731
            r = lambda **k: {"test": "T", "tipo": "e2e", "veredicto": "pasa", "pasos_bdd": ["p"], "evidencia": [ev()], **k}  # noqa: E731
            mal = lambda x, jo=(): " ".join(problemas_de_evidencia(t, [x], jo))  # noqa: E731
            self.assertEqual(mal(r()), "")
            self.assertIn("sin captura en el paso 1", mal(r(evidencia=[ev("no-existe.png")])))
            self.assertIn("2 pasos y solo 1", mal(r(pasos_bdd=["p", "q"])))
            self.assertIn("es hero y no tiene vídeo", mal(r(), [{"id": "T", "hero": True}]))
            self.assertIn("falla y no tiene vídeo", mal(r(veredicto="falla", video="nada.webm")))
            self.assertIn("sin su segundo", mal(r(hero=True, video="v.webm", evidencia=[ev(s=None)])))
            self.assertIn("hero sin probar: Z", mal(r(), [{"id": "Z", "hero": True}]))
            self.assertEqual(mal({"test": "T", "tipo": "api", "veredicto": "falla"}), "")


def _msj(i, modelo, ent, w5, w1, lee, sal, **k):
    return {"type": "assistant", "timestamp": f"2026-01-01T00:0{i}:00Z", "effort": "medium", "message": {"id": f"m{i}", "model": modelo, "content": [],
            "usage": {"input_tokens": ent, "cache_creation_input_tokens": w5 + w1, "cache_read_input_tokens": lee, "output_tokens": sal,
                      "cache_creation": {"ephemeral_5m_input_tokens": w5, "ephemeral_1h_input_tokens": w1}}}, **k}


class TestConsumo(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.addCleanup(self._t.cleanup)
        self.run_dir, self.pro = Path(self._t.name) / "run", Path(self._t.name) / "projects"
        (self.run_dir / "_motor").mkdir(parents=True)
        (self.pro / "x" / "S1" / "subagents").mkdir(parents=True)
        self.jl(self.pro / "x" / "S1.jsonl", [_msj(1, "claude-opus-5-6", 0, 0, 0, 0, 1), _msj(1, "claude-opus-5-6", 1000, 0, 1000, 0, 1000)])
        self.jl(self.pro / "x" / "S1" / "subagents" / "a.jsonl", [_msj(2, "claude-opus-5-6", 0, 1_000_000, 0, 1_000_000, 0)])
        (self.pro / "x" / "S1" / "subagents" / "a.meta.json").write_text('{"agentType":"qauto-probador","description":"Lote A","toolUseId":"t1"}')
        self.final = {"type": "result", "subtype": "success", "total_cost_usd": 5.232, "modelUsage": {"claude-opus-5-6": {
            "inputTokens": 1000, "outputTokens": 1000, "cacheReadInputTokens": 1_000_000, "cacheCreationInputTokens": 1_001_000,
            "cacheCreationEphemeral1hInputTokens": 1000, "costUSD": 5.232}}}
        self.ini = {"type": "system", "subtype": "init", "session_id": "S1", "model": "claude-opus-5-6", "apiKeySource": "none"}

    def jl(self, f, l):
        f.write_text("\n".join(map(json.dumps, l)), encoding="utf-8")

    def salida(self, *l):
        self.jl(self.run_dir / "_motor" / "salida.jsonl", l)
        return consumo.calcular(self.run_dir, self.pro)

    def test_las_tareas_suman_el_total(self):
        d = self.salida(self.ini, self.final)
        self.assertTrue(d["suma_tareas"]["cuadra"], d["suma_tareas"])
        self.assertEqual([(t["tarea"], t["fase"], t["coste_usd"]) for t in d["tareas"]],
                         [("Dirigir la auditoría", None, .032), ("Lote A", "4.1", 5.2)])
        self.assertEqual((d["cobro"], d["avisos"]), ("sesion_claude", []))

    def test_si_no_cuadra_o_falta_se_dice(self):
        d = self.salida(self.ini, {**self.final, "total_cost_usd": 9})
        self.assertFalse(d["suma_tareas"]["cuadra"])
        self.assertIn("no coincide", d["avisos"][0])
        self.assertIn("no llegó a dar su total", self.salida(self.ini)["avisos"][0])
        d = self.salida({**self.ini, "session_id": "otra"}, self.final)
        self.assertEqual((d["tareas"], d["total"]["coste_usd"]), ([], 5.232))

    def test_modelo_sin_tarifa_no_se_estima(self):
        t = dict.fromkeys(consumo.CAMPOS, 1000)
        self.assertIsNone(consumo.precio("modelo-raro", t))
        self.assertAlmostEqual(consumo.precio("claude-haiku-5-5", {**t, "entrada": 200_000}), .1 + (.625 + 1 + .05 + 2.5) / 1000)

    def test_sin_motor_no_hay_consumo(self):
        self.assertIsNone(consumo.calcular(self.run_dir))


if __name__ == "__main__":
    unittest.main()
