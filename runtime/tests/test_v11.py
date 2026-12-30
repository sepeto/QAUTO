"""Lo nuevo de la v11: informe, biblioteca, motor y panel."""
from __future__ import annotations

import http.client
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from qauto import ensayo, indice, informe, juicio, medida, motor, panel, prueba
from qauto.estado import Estado, FASES


def correr(base):
    with redirect_stdout(io.StringIO()):
        cod, msg = ensayo.correr(True, base)
    assert cod == 0, msg
    return Path(base) / "ensayo-run"


def datos_de(html: str) -> dict:
    return json.loads(html.split('id="datos">')[1].split("</script>")[0])


class ConCarpeta(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.base = Path(self._tmp.name).resolve()

    def tearDown(self):
        self._tmp.cleanup()

    def poner(self, run, nombre, d):
        (run / nombre).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


class TestInforme(ConCarpeta):
    def test_texto_ajeno_no_puede_cerrar_la_etiqueta(self):
        run = correr(self.base)
        m = json.loads((run / "mapa.json").read_text(encoding="utf-8"))
        m["estados"][0]["nombre"] = "</script><script>alert(1)</script>"
        self.poner(run, "mapa.json", m)
        html = informe.escribir(run).read_text(encoding="utf-8")
        self.assertNotIn("<script>alert(1)", html)
        self.assertIn("alert(1)", next(a for a in datos_de(html)["archivos"] if a["ruta"] == "mapa.json")["texto"])

    def test_no_ensena_sesiones_ni_la_contrasena(self):
        run = correr(self.base)
        (run / "tests").mkdir()
        for n in ("state.json", "storage_state.json", "cookies.json", "sesion-ana.json"):
            (run / "tests" / n).write_text('{"cookies": "galleta-viva"}', encoding="utf-8")
        (run / "tests" / "login.py").write_text("clave = 'S3creto!!'", encoding="utf-8")
        with mock.patch.dict(os.environ, {"QAUTO_SECRETO": "S3creto!!"}):
            html = informe.escribir(run).read_text(encoding="utf-8")
        self.assertNotIn("galleta-viva", html)
        self.assertNotIn("S3creto!!", html)
        estado = next(a for a in datos_de(html)["archivos"] if a["ruta"] == "estado.json")
        self.assertIn("texto", estado)          # estado.json no es una sesión

    def test_fases_cuentan_lo_que_hay(self):
        fases = {f["id"]: f for f in informe.resumen_fases(correr(self.base))}
        self.assertEqual(list(fases), list(FASES))
        self.assertIn("1 pasan, 1 fallan", fases["4.1"]["contado"])
        self.assertTrue(all(f["estado"] == "completada" for f in fases.values()))

    def test_un_run_recien_creado_tambien_tiene_informe(self):
        Estado.crear(self.base / "w" / "r", objetivo="https://x.invalid/")
        d = datos_de(informe.escribir(self.base / "w" / "r").read_text(encoding="utf-8"))
        self.assertTrue(d["relato"]["provisional"])


class TestComparar(ConCarpeta):
    def _run(self, nombre, pruebas, hallazgos, cerrado=True):
        run = self.base / "web" / nombre
        est = Estado.crear(run, objetivo="https://x.invalid/", profundidad="estandar")
        if cerrado:
            for f in est.datos["fases"].values():
                f["estado"] = "completada"
            est.guardar()
        self.poner(run, "resultados.json", {"resultados": [{"test": t, "veredicto": v} for t, v in pruebas.items()]})
        self.poner(run, "auditoria.json", {"hallazgos": [
            {"titulo": h["id"], "severidad": "media", "refutacion": {"estado": "verificado"}, **h} for h in hallazgos]})
        return run

    def test_arreglado_solo_si_su_prueba_se_repitio_y_pasa(self):
        a = self._run("2026-01-01_100000_estandar", {"p1": "falla", "p2": "pasa", "p3": "falla", "p4": "pasa"},
                      [{"id": "A", "test": "p1"}, {"id": "B", "test": "p3"}, {"id": "C"}, {"id": "D", "test": "p2"}])
        b = self._run("2026-02-01_100000_estandar", {"p1": "pasa", "p2": "falla", "p5": "pasa"},
                      [{"id": "Z", "test": "p2", "anterior": "D"}, {"id": "Y"}])
        self.assertEqual(indice.anterior_de(b), a)
        self.assertIsNone(indice.anterior_de(a))
        c = indice.comparar(a, b)
        ids = lambda x: [i.get("test") or i.get("id") for i in x]  # noqa: E731
        self.assertEqual({k: ids(v) for k, v in c["pruebas"].items() if v},
                         {"arregladas": ["p1"], "rotas": ["p2"], "nuevas": ["p5"], "no_repetidas": ["p3", "p4"]})
        self.assertEqual({k: ids(v) for k, v in c["hallazgos"].items()},
                         {"nuevos": ["Y"], "siguen": ["Z"], "arreglados": ["A"], "sin_comprobar": ["B", "C"]})

    def test_una_auditoria_a_medias_no_sirve_de_referencia(self):
        self._run("2026-01-01_100000_estandar", {}, [], cerrado=False)
        b = self._run("2026-02-01_100000_estandar", {}, [])
        self.assertIsNone(indice.anterior_de(b))


class TestCalibrar(ConCarpeta):
    def test_cada_preset_compone_una_escala_que_suma_uno(self):
        for p in juicio.presets():
            run = self.base / p
            Estado.crear(run, objetivo="x", preset=p)
            c = json.loads((run / "conocimiento" / "calibracion.json").read_text(encoding="utf-8"))
            self.assertAlmostEqual(sum(c["pesos"].values()), 1, places=3, msg=p)
            self.assertEqual(set(c["pesos"]), set(c["metricas_fijas"]) | set(c["metricas_libres"]))


# Hace de Claude Code: lee el encargo, cuenta lo que hace y termina como se le pida.
FALSO = """import json,os,sys,time
t=sys.stdin.read()
p=lambda d:print(json.dumps(d),flush=True)
p({"type":"system","model":"modelo-falso"})
p({"type":"assistant","message":{"content":[{"type":"text","text":"Mirando la portada "+os.environ.get("QAUTO_SECRETO","")}]}})
open(os.environ["ECO"],"w",encoding="utf-8").write(t)
if os.environ["MODO"]=="dormir": time.sleep(60)
p({"type":"result","subtype":os.environ["MODO"],"is_error":os.environ["MODO"]!="success","total_cost_usd":1.25})
"""
PEDIDO = {"url": "https://x.invalid/", "profundidad": "estandar", "preset": "tienda", "foco": "comprar\nrápido",
          "dispositivos": ["ordenador", "movil"], "permitido": "probar", "esenciales": ["Comprar", "Devolver"],
          "evitar": "la sección Facturas", "modelo": "", "esfuerzo": ""}
ENVIO = {**PEDIDO, "esenciales": "Comprar\n\nDevolver"}      # como sale del formulario


class TestMotor(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.run_dir = self.base / "web" / "2026-01-01_100000_estandar"
        Estado.crear(self.run_dir, objetivo=PEDIDO["url"])
        falso = self.base / "falso.py"
        falso.write_text(FALSO, encoding="utf-8")
        self.eco = self.base / "eco.txt"
        for p in (mock.patch.object(motor, "_binario", lambda: sys.executable),
                  mock.patch.object(motor, "argumentos", lambda *_: [str(falso)])):
            p.start()
            self.addCleanup(p.stop)

    def _lanza(self, modo, **k):
        with mock.patch.dict(os.environ, {"MODO": modo, "ECO": str(self.eco)}):
            motor.arrancar(self.run_dir, PEDIDO, 5, **k)

    def _espera(self, cond, seg=15):
        fin = time.time() + seg
        while time.time() < fin:
            if cond(d := motor.estado(self.run_dir)):
                return d
            time.sleep(.1)
        self.fail(f"no llegó: {motor.leer(self.run_dir)}")

    def test_si_acaba_sin_cerrar_las_fases_se_dice(self):
        self._lanza("success", secreto="Cl4ve-secreta")
        d = self._espera(lambda d: d["estado"] != "trabajando")
        self.assertEqual((d["estado"], d["coste_usd"], d["modelo"]), ("interrumpido", 1.25, "modelo-falso"))
        for f in self.run_dir.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"Cl4ve-secreta", f.read_bytes(), f.name)
        encargo = self.eco.read_text(encoding="utf-8")
        self.assertIn("solo para https://x.invalid", encargo)
        self.assertNotIn("Cl4ve-secreta", encargo)

    def test_limite_de_gasto_y_continuar_suma(self):
        self._lanza("error_max_budget_usd")
        d = self._espera(lambda d: d["estado"] != "trabajando")
        self.assertIn("límite de gasto", d["motivo"])
        self._lanza("success", continuar=True)
        d = self._espera(lambda d: d["estado"] != "trabajando")
        self.assertEqual(d["coste_usd"], 2.5)
        self.assertIn("ya estaba empezado", self.eco.read_text(encoding="utf-8"))

    def test_run_cerrado_queda_terminado_con_informe(self):
        est = Estado.cargar(self.run_dir)
        for f in est.datos["fases"].values():
            f["estado"] = "completada"
        est.guardar()
        self._lanza("success")
        d = self._espera(lambda d: d["estado"] != "trabajando")
        self.assertEqual(d["estado"], "terminado")
        self.assertTrue((self.run_dir / "informe" / "index.html").exists())

    @unittest.skipUnless(os.name == "nt", "en otros sistemas para el grupo de procesos")
    def test_parar(self):
        self._lanza("dormir")
        self._espera(lambda d: "portada" in (d.get("accion") or ""))
        p = motor._PROCESOS[motor.leer(self.run_dir)["pid"]]
        self.assertEqual(motor.parar(self.run_dir)["estado"], "parado")
        p.wait(10)
        self.assertEqual(motor.estado(self.run_dir)["estado"], "parado")

    def test_limite_absurdo_no_arranca(self):
        with self.assertRaises(RuntimeError):
            motor.arrancar(self.run_dir, PEDIDO, 0)


class TestArgumentos(unittest.TestCase):
    def test_lista_cerrada_sin_mcp_y_con_limite(self):
        a = motor.argumentos(7)
        self.assertEqual(a[a.index("--permission-mode") + 1], "dontAsk")
        self.assertEqual(a[a.index("--max-budget-usd") + 1], "7")
        self.assertIn("--strict-mcp-config", a)
        permitidas = a[a.index("--allowedTools") + 1].split(",")
        self.assertNotIn("Bash", permitidas)            # nunca la terminal entera
        self.assertFalse([p for p in permitidas if "rm" in p or "git" in p or "mcp__" in p])

    def test_la_orden_va_en_una_linea(self):
        o = motor.orden(PEDIDO)
        self.assertNotIn("\n", o)
        self.assertIn("/qauto-run https://x.invalid/", o)
        for x in ("Comprar; Devolver", "la sección Facturas", "ordenador y móvil", "datos de prueba"):
            self.assertIn(x, o)
        self.assertIn("Solo mirar", motor.orden({**PEDIDO, "permitido": "mirar"}))

    def test_modelo_y_esfuerzo_solo_si_se_eligen(self):
        self.assertFalse({"--model", "--effort"} & set(motor.argumentos(7)))
        a = motor.argumentos(7, "sonnet", "high")
        self.assertEqual((a[a.index("--model") + 1], a[a.index("--effort") + 1]), ("sonnet", "high"))

    def test_lo_elegido_llega_al_encargo(self):
        t = motor.prompt(Path("run"), PEDIDO)
        for x in ("Comprar; Devolver", "la sección Facturas", "ordenador y móvil", "Probar de verdad"):
            self.assertIn(x, t)
        self.assertIn("Solo mirar", motor.prompt(Path("run"), {**PEDIDO, "permitido": "mirar"}))


class TestSoloMirar(unittest.TestCase):
    def _pasa(self, metodo, url, solo=True, entrada=r"(?!)"):
        class P(prueba.Prueba):
            URL, ENTRADA = "https://x.invalid/", entrada
        ruta = mock.Mock(request=mock.Mock(method=metodo, url=url))
        with mock.patch.object(prueba, "SOLO_MIRAR", solo):
            P("t")._filtro(ruta)
        return ruta.continue_.called

    def test_corta_los_envios_menos_el_de_entrar(self):
        self.assertTrue(self._pasa("GET", "https://x.invalid/a"))
        self.assertFalse(self._pasa("POST", "https://x.invalid/pedido"))
        self.assertFalse(self._pasa("DELETE", "https://x.invalid/pedido"))
        self.assertTrue(self._pasa("POST", "https://x.invalid/entrar", entrada=r"/entrar$"))
        self.assertTrue(self._pasa("POST", "https://x.invalid/pedido", solo=False))


class TestVirgen(ConCarpeta):
    def test_el_ejemplo_esta_y_no_se_mezcla_con_lo_tuyo(self):
        d = panel.biblioteca(self.base / "nada")
        self.assertEqual(d["webs"], [])
        self.assertEqual([w["slug"] for w in d["ejemplo"]], ["norte-crm"])
        self.assertEqual(sum(d["ejemplo"][0]["analisis"][0]["hallazgos"].values()), 6)      # el retirado no cuenta
        peso = sum(f.stat().st_size for f in panel.EJEMPLO.rglob("*") if f.is_file())
        self.assertLess(peso, 2_000_000)

    def test_el_formulario_no_trae_nada_elegido(self):
        js = (informe.WEB / "panel.js").read_text(encoding="utf-8")
        self.assertNotIn(" checked", js)
        self.assertEqual(js.count("'/api/arrancar'"), 1)        # solo el botón del resumen arranca

    def test_diez_estilos_con_letra_logo_y_variables(self):
        import re
        css, logos = ((informe.WEB / n).read_text(encoding="utf-8") for n in ("qauto.css", "logos.js"))
        ids = re.findall(r"^  (\w+): \{", logos, re.M)
        self.assertEqual(len(ids), 10)
        for k in ids:
            fam = re.search(r'--fd:"?([^",;]+)', re.search(rf"^\[data-e={k}\]\{{(.+)\}}", css, re.M)[1] if "--fd" in
                            re.search(rf"^\[data-e={k}\]\{{(.+)\}}", css, re.M)[1] else css)[1]
            self.assertIn(fam, [f[0] for f in informe.FUENTES], k)


class TestPanel(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.pruebas = self.base / "qauto-pruebas"
        self.run_dir = self.pruebas / "web" / "2026-01-01_100000_estandar"
        Estado.crear(self.run_dir, objetivo="https://x.invalid/")
        informe.escribir(self.run_dir)
        (self.run_dir / "malo.html").write_text("<script>alert(1)</script>", encoding="utf-8")
        (self.run_dir / "malo.svg").write_text("<svg onload='alert(1)'/>", encoding="utf-8")
        (self.run_dir / "v.webm").write_bytes(bytes(range(100)))
        (self.run_dir / "state.json").write_text("{}", encoding="utf-8")
        (self.base / "fuera.txt").write_text("privado", encoding="utf-8")
        self.s = panel.servidor(self.pruebas, 0)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)
        self.puerto = self.s.server_port

    def pide(self, ruta, metodo="GET", cuerpo=None, **cab):
        c = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=10)
        h = {"Host": f"127.0.0.1:{self.puerto}", **{k.replace("_", "-"): v for k, v in cab.items()}}
        c.request(metodo, ruta, body=json.dumps(cuerpo) if cuerpo is not None else None, headers=h)
        r = c.getresponse()
        b = r.read()
        c.close()
        return r, b

    def ficha(self):
        return datos_de(self.pide("/")[1].decode("utf-8"))["ficha"]

    def post(self, ruta, cuerpo, **cab):
        return self.pide(ruta, "POST", cuerpo, **{"Content_Type": "application/json", "X_QAuto": self.ficha(), **cab})

    def test_biblioteca_y_portada(self):
        r, b = self.pide("/api/biblioteca")
        d = json.loads(b)
        self.assertEqual(d["webs"][0]["slug"], "web")
        self.assertEqual({p["id"] for p in d["presets"]}, {"saas-dashboard-bi", "tienda", "web-empresa", "captacion"})
        self.assertIn("default-src 'none'", self.pide("/")[0].getheader("Content-Security-Policy"))

    def test_otro_host_u_origen_no_entra(self):
        self.assertEqual(self.pide("/api/biblioteca", Host="malo.example")[0].status, 403)
        self.assertEqual(self.pide("/api/biblioteca", Origin="https://malo.example")[0].status, 403)
        self.assertEqual(self.post("/api/orden", {}, Origin="https://malo.example")[0].status, 403)
        self.assertEqual(self.post("/api/orden", {}, X_QAuto="mala")[0].status, 403)
        self.assertEqual(self.post("/api/orden", {}, Content_Type="text/plain")[0].status, 403)

    def test_no_se_sale_de_la_carpeta(self):
        r = "/r/web/2026-01-01_100000_estandar/"
        for ruta in (r + "../../../fuera.txt", r + "..%2f..%2f..%2ffuera.txt", r + "%5c..%5c..%5c..%5cfuera.txt",
                     "/r/../x/fuera.txt", "/r/web/%2e%2e/web/x", r + "state.json", r + "C:/Windows/win.ini"):
            x, b = self.pide(ruta)
            self.assertEqual(x.status, 404, ruta)
            self.assertNotIn(b"privado", b)

    def test_lo_de_la_web_auditada_no_se_ejecuta(self):
        r = "/r/web/2026-01-01_100000_estandar/"
        for n in ("malo.html", "malo.svg"):
            x, _ = self.pide(r + n)
            self.assertTrue(x.getheader("Content-Type").startswith("text/plain"))
            self.assertIn("sandbox", x.getheader("Content-Security-Policy"))
        self.assertTrue(self.pide(r + "informe/index.html")[0].getheader("Content-Type").startswith("text/html"))

    def test_video_por_trozos(self):
        r = "/r/web/2026-01-01_100000_estandar/v.webm"
        x, b = self.pide(r, Range="bytes=10-19")
        self.assertEqual((x.status, b, x.getheader("Content-Range")), (206, bytes(range(10, 20)), "bytes 10-19/100"))
        self.assertEqual(self.pide(r, Range="bytes=-5")[1], bytes(range(95, 100)))
        self.assertEqual(self.pide(r, Range="bytes=500-")[0].status, 416)

    def test_pedidos_malos_se_explican(self):
        bien = {**ENVIO, "permiso": True, "limite": 5}
        for cambio in ({"url": "javascript:alert(1)"}, {"url": "file:///c:/x"}, {"url": "https://u:p@x.invalid"},
                       {"permiso": False}, {"profundidad": "x"}, {"preset": "../x"}, {"limite": 0}, {"limite": "nan"},
                       {"dispositivos": []}, {"dispositivos": "movil"}, {"permitido": None}, {"modelo": "--x"},
                       {"esfuerzo": "x"}, {"esenciales": "a\nb\nc\nd\ne"}):
            r, b = self.post("/api/arrancar", {**bien, **cambio})
            self.assertEqual(r.status, 400, cambio)
            self.assertTrue(json.loads(b)["error"])
        self.assertEqual(len(list(self.pruebas.glob("*/*"))), 1)     # no se ha creado nada

    def test_arrancar_crea_el_run_y_solo_uno_a_la_vez(self):
        def falso(run, pedido, limite, secreto=None, continuar=False):
            return motor._guardar(Path(run), estado="trabajando", pid=1, pedido=pedido, limite_usd=limite)
        with mock.patch.object(motor, "arrancar", falso), mock.patch.object(motor, "_vivo", lambda _p: True):
            bien = {**ENVIO, "permiso": True, "limite": 5, "secreto": "Cl4ve"}
            r, b = self.post("/api/arrancar", bien)
            self.assertEqual(r.status, 200, b)
            d = json.loads(b)
            run = self.pruebas / d["web"] / d["run"]
            self.assertEqual(Estado.cargar(run).profundidad(), "estandar")
            self.assertNotIn("Cl4ve", "".join(f.read_text(encoding="utf-8") for f in run.rglob("*.json*")))
            r, b = self.post("/api/arrancar", bien)
            self.assertEqual(r.status, 400)
            self.assertIn("en marcha", json.loads(b)["error"])


class TestUmbralesDeCarga(ConCarpeta):
    def test_una_web_lenta_no_sale_bien(self):
        fuente = Path(medida.__file__).read_text(encoding="utf-8")
        self.assertNotIn('_check("LCP", "ok"', fuente)
        self.assertIn('nivel("largest-contentful-paint", 2500, 4000)', fuente)


if __name__ == "__main__":
    unittest.main()
