"""La evidencia se enlaza, y la consola la sirve con saltos de vídeo."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from qauto import dashboard, ensayo, ui


@pytest.fixture
def run(tmp_path):
    codigo, mensaje = ensayo.correr(base_dir=tmp_path / "web")
    assert codigo == 0, mensaje
    r = tmp_path / "web" / "ensayo-run"
    (r / "capturas").mkdir(exist_ok=True)
    (r / "videos").mkdir(exist_ok=True)
    (r / "capturas" / "s1.png").write_bytes(b"P" * 200_000)
    (r / "videos" / "a b.webm").write_bytes(bytes(range(256)) * 4000)
    d = json.loads((r / "resultados.json").read_text(encoding="utf-8"))
    d["resultados"][0]["video"] = "videos/a b.webm"
    (r / "resultados.json").write_text(json.dumps(d), encoding="utf-8")
    dashboard.generar(r)
    return r


@pytest.fixture
def url(run):
    s = ThreadingHTTPServer(("127.0.0.1", 0), ui._handler(run.parent.parent))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}"
    s.shutdown()
    s.server_close()


def test_el_dashboard_enlaza_y_no_incrusta(run):
    html = (run / "index.html").read_text(encoding="utf-8")
    assert "src='capturas/s1.png'" in html
    assert "src='videos/a%20b.webm'" in html
    assert "data:video" not in html
    assert "P" * 100 not in html


def test_la_consola_lleva_al_informe_con_rutas_que_resuelven(url):
    with urllib.request.urlopen(url + "/run/web/ensayo-run/informe/abrir") as r:
        assert r.url.endswith("/assets/web/ensayo-run/index.html")
    with urllib.request.urlopen(url + "/assets/web/ensayo-run/videos/a%20b.webm") as r:
        assert len(r.read()) == 256 * 4000


def test_la_consola_atiende_range(url):
    v = url + "/assets/web/ensayo-run/videos/a%20b.webm"
    def pedir(rango):
        return urllib.request.urlopen(urllib.request.Request(v, headers={"Range": rango}))
    with pedir("bytes=10-19") as r:
        assert r.status == 206 and r.read() == bytes(range(10, 20))
    with pedir("bytes=-6") as r:
        assert r.read() == bytes(range(250, 256))
    with pytest.raises(urllib.error.HTTPError) as e:
        pedir("bytes=99999999-")
    assert e.value.code == 416


def test_la_consola_no_sirve_nada_fuera_de_los_runs(url, run):
    (run.parent.parent.parent / "secreto.txt").write_text("x", encoding="utf-8")
    with pytest.raises(urllib.error.HTTPError) as e:
        urllib.request.urlopen(url + "/assets/%2e%2e/%2e%2e/secreto.txt")
    assert e.value.code == 404
