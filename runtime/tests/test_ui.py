import tempfile
import unittest
from pathlib import Path

from qauto import ui
from qauto.estado import Estado


class TestVentanaViva(unittest.TestCase):
    def test_estado_vivo_lee_fases_y_accion(self):
        tmp = tempfile.mkdtemp()
        run = Path(tmp) / "r"
        est = Estado.crear(run, objetivo="x.invalid", profundidad="profundo")
        est.abrir("1")
        est.registrar_paso({"fase": "1", "agente": "doctor", "salida": "semáforo verde"})
        v = ui.estado_vivo(run)
        self.assertEqual(v["objetivo"], "x.invalid")
        self.assertEqual(v["profundidad"], "profundo")
        self.assertEqual(len(v["fases"]), 9)
        self.assertEqual(v["fases"][0]["estado"], "en_curso")
        self.assertEqual(v["accion"], "semáforo verde")
        self.assertFalse(v["informe"])

    def test_estado_vivo_sin_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIn("error", ui.estado_vivo(tmp))

    def test_pagina_incrusta_css(self):
        html = ui.PAGINA.replace("__CSS__", "/*x*/")
        self.assertIn("mapa", html)
        self.assertIn("/estado", html)
        self.assertIn("/informe", html)


if __name__ == "__main__":
    unittest.main()


def test_assets_no_deja_salir_de_la_carpeta_de_pruebas(tmp_path):
    """La travesía que la comprobación vieja daba por buena.

    `str(fichero).startswith(str(destino))` construía `destino` con los mismos
    trozos de la URL, así que siempre se daba la razón: con /assets/../../x se
    salía de base_dir y se servía cualquier fichero del disco.
    """
    from qauto.ui import _dentro
    raiz = tmp_path / "qauto-pruebas"
    (raiz / "web" / "run").mkdir(parents=True)
    dentro = raiz / "web" / "run" / "captura.png"
    dentro.write_bytes(b"x")
    fuera = tmp_path / "secreto.txt"
    fuera.write_text("credencial")

    assert _dentro(dentro, raiz)
    assert not _dentro(fuera, raiz)
    # el clásico: un hermano cuyo nombre empieza igual que la raíz
    hermano = tmp_path / "qauto-pruebas-privado"
    hermano.mkdir()
    assert not _dentro(hermano / "x.txt", raiz)
    # y la travesía literal
    assert not _dentro(raiz / ".." / ".." / "secreto.txt", raiz)


def test_solo_se_atiende_a_quien_pide_por_localhost():
    """Sin validar Host, una web cualquiera alcanza la consola por rebinding."""
    from qauto.ui import _host_local
    for bueno in ("127.0.0.1", "127.0.0.1:8765", "localhost", "localhost:8765", ""):
        assert _host_local({"Host": bueno}), bueno
    for malo in ("evil.com", "attacker.example:8765", "192.168.1.10"):
        assert not _host_local({"Host": malo}), malo
