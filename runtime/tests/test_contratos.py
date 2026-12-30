import unittest

from qauto import contratos


class TestValidador(unittest.TestCase):
    def test_tipo_correcto(self):
        esq = {"type": "object", "required": ["a"], "properties": {"a": {"type": "integer"}}}
        self.assertEqual(contratos.validar({"a": 3}, esq), [])

    def test_falta_requerido(self):
        esq = {"type": "object", "required": ["a"]}
        self.assertTrue(contratos.validar({}, esq))

    def test_bool_no_es_integer(self):
        esq = {"type": "integer"}
        self.assertTrue(contratos.validar(True, esq))

    def test_enum(self):
        esq = {"enum": ["x", "y"]}
        self.assertEqual(contratos.validar("x", esq), [])
        self.assertTrue(contratos.validar("z", esq))

    def test_const(self):
        self.assertEqual(contratos.validar(4, {"const": 4}), [])
        self.assertTrue(contratos.validar(3, {"const": 4}))

    def test_tipo_lista_nullable(self):
        esq = {"type": ["string", "null"]}
        self.assertEqual(contratos.validar(None, esq), [])
        self.assertEqual(contratos.validar("s", esq), [])
        self.assertTrue(contratos.validar(5, esq))

    def test_additional_properties_false(self):
        esq = {"type": "object", "additionalProperties": False, "properties": {"a": {"type": "string"}}}
        self.assertTrue(contratos.validar({"b": 1}, esq))

    def test_items(self):
        esq = {"type": "array", "items": {"type": "integer"}}
        self.assertEqual(contratos.validar([1, 2], esq), [])
        self.assertTrue(contratos.validar([1, "x"], esq))

    def test_minlength(self):
        esq = {"type": "string", "minLength": 1}
        self.assertTrue(contratos.validar("", esq))

    def test_todos_los_esquemas_cargan(self):
        for n in ("estado", "mapa", "journeys", "resultados", "hallazgo",
                  "juicio", "medida", "auditoria"):
            self.assertIn("type", contratos.cargar_esquema(n))


if __name__ == "__main__":
    unittest.main()
