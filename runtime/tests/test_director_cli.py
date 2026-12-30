import ast
import unittest
from pathlib import Path

from qauto import cli
from qauto import director

RUNTIME = Path(__file__).resolve().parent.parent


class TestReglaDelReparto(unittest.TestCase):
    def test_director_no_importa_clientes_de_llm(self):
        """RF-02 / regla 3: el Director no importa nada que hable con un modelo."""
        fuente = (RUNTIME / "qauto" / "director.py").read_text(encoding="utf-8")
        arbol = ast.parse(fuente)
        prohibidos = {"anthropic", "openai", "requests", "httpx", "urllib"}
        importados = set()
        for nodo in ast.walk(arbol):
            if isinstance(nodo, ast.Import):
                importados |= {a.name.split(".")[0] for a in nodo.names}
            elif isinstance(nodo, ast.ImportFrom) and nodo.module:
                importados.add(nodo.module.split(".")[0])
        self.assertEqual(importados & prohibidos, set(),
                         f"el Director importa algo que habla con un modelo/red: {importados & prohibidos}")

    def test_plan_lista_las_ocho_fases(self):
        texto = director.plan_texto()
        for f in ["1", "2", "3", "4.1", "4.2", "5", "6", "7", "8"]:
            self.assertIn(f"fase-de-run {f}", texto)


class TestRegistroCLI(unittest.TestCase):
    def test_todo_modulo_con_parser_esta_en_modulos(self):
        """RF-01 comprobación 2: nada importable con CLI queda fuera del dispatcher."""
        import importlib
        import pkgutil
        import qauto
        con_parser = []
        for info in pkgutil.iter_modules(qauto.__path__):
            mod = importlib.import_module(f"qauto.{info.name}")
            if hasattr(mod, "construir_parser") and info.name not in ("cli",):
                con_parser.append(info.name)
        for nombre in con_parser:
            self.assertIn(nombre, cli.MODULOS, f"'{nombre}' tiene CLI pero no está en MODULOS")

    def test_parser_se_construye(self):
        parser = cli.construir_parser()
        self.assertIsNotNone(parser)


if __name__ == "__main__":
    unittest.main()
