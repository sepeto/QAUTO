"""vista/glosario.py — el vocabulario de QAuto, explicado una sola vez.

Las pantallas están llenas de etiquetas —`inferido`, `lente alcance`, `arnés`,
`no evaluado`— que significan algo muy concreto y que nadie de fuera puede
adivinar. Antes cada sección explicaba las suyas a su manera, o no las explicaba.

Aquí viven todas, en un sitio. Cada sección pide las que usa y obtiene la misma
definición, con las mismas palabras. Si una definición mejora, mejora en las
nueve pantallas a la vez.

Regla de redacción: **se explica qué significa para quien lee el informe**, no
cómo está implementado. «Inferido» no es «refutacion.estado == 'inferido'», es
«se sostiene por deducción, nadie lo comprobó en vivo».
"""
from __future__ import annotations

from . import esc, plegable

# ─────────────────────────────────────────────────────────── qué es cada cosa
# (término) → (etiqueta corta, qué significa, por qué importa)

VEREDICTO = {
    "pasa": ("pasa", "La prueba se ejecutó y salió como se esperaba.",
             "No significa que esa parte de la web esté bien: significa que no "
             "falló lo que se probó."),
    "falla": ("falla", "La prueba se ejecutó y no salió como se esperaba.",
              "Mire de quién es el fallo antes de nada: puede ser del producto, "
              "del arnés de pruebas o del entorno."),
    "no_evaluado": ("no evaluado", "La prueba no llegó a ejecutarse.",
                    "Un hueco declarado, no un aprobado. Está en Alcance."),
}

CULPA = {
    "producto": ("del producto", "El fallo está en la web analizada.",
                 "Es el único de los tres que hay que arreglar en la web."),
    "arnes": ("del arnés", "El fallo está en la herramienta que prueba, no en la web.",
              "Se declara igual: esconderlo inflaría el recuento de hallazgos."),
    "entorno": ("del entorno", "El fallo viene de la máquina o de la red, no de la web.",
                "Típico: falta un motor, o la red cortó a mitad."),
}

SEVERIDAD = {
    "critica": ("crítica", "Rompe algo por lo que la web existe.",
                "Si el negocio depende de ese camino, esto lo corta."),
    "alta": ("alta", "Degrada seriamente el uso o la credibilidad del sitio.",
             "No corta el negocio, pero se nota y cuesta dinero."),
    "media": ("media", "Molesta o incumple una buena práctica reconocida.",
              "Merece plan, no urgencia."),
    "baja": ("baja", "Mejorable, sin daño demostrado.",
             "Se arregla cuando se toque esa zona por otra cosa."),
}

REFUTACION = {
    "verificado": ("verificado",
                   "Se atacó y aguantó, comprobado en vivo.",
                   "Es el estado más fuerte: alguien intentó tumbarlo y no pudo."),
    "inferido": ("inferido",
                 "Se sostiene por deducción, no por comprobación directa.",
                 "Probablemente cierto, pero nadie lo reprodujo. Léalo con esa reserva."),
    "sin_refutar": ("sin refutar",
                    "Nadie lo ha atacado todavía.",
                    "No es que sea falso: es que aún no ha pasado el filtro."),
    "retirado": ("retirado",
                 "El propio sistema lo tumbó y no se publica como hallazgo.",
                 "Se sigue enseñando a propósito: que un análisis descarte sus "
                 "propios hallazgos es la señal de que el filtro funciona."),
}

LENTE = {
    "reproduce": ("reproduce", "¿Vuelve a pasar si lo intento otra vez?",
                  "Es la lente que separa un fallo real de una casualidad o de "
                  "un error de la propia herramienta."),
    "evidencia": ("evidencia", "¿La prueba aportada sostiene lo que se afirma?",
                  "Una captura no demuestra una cifra; una cifra sin fuente no "
                  "demuestra nada."),
    "severidad": ("severidad", "¿La gravedad asignada es la correcta?",
                  "La lente que más veces rebaja un hallazgo, y la que evita "
                  "que todo parezca urgente."),
    "alcance": ("alcance", "¿Se puede afirmar esto de todo el sitio, o solo de "
                "lo que se miró?",
                "La que acota. Casi siempre refuta algo, y por eso el informe "
                "puede decir 'en las 19 páginas muestreadas' en vez de 'siempre'."),
}

EJE = {
    "seo": ("posicionamiento", "Si los buscadores entienden e indexan el sitio.",
            "Se mide sobre el HTML: metadatos, sitemap, robots, datos estructurados."),
    "seguridad": ("seguridad", "Las protecciones básicas que el navegador puede exigir.",
                  "Cabeceras y cookies. No es una auditoría de intrusión."),
    "accesibilidad": ("accesibilidad", "Si alguien con lector de pantalla puede usar la web.",
                      "Se mide con axe-core, el mismo motor que usa la industria."),
    "carga": ("velocidad", "Cuánto tarda la página en ser usable.",
              "Se mide con Lighthouse, sobre un navegador real."),
    "carga-concurrente": ("aguante", "Qué pasa con muchos usuarios a la vez.",
                          "Genera carga real: exige autorización expresa del dueño."),
    "multiusuario": ("aguante", "Qué pasa con muchos usuarios a la vez.",
                     "Genera carga real: exige autorización expresa del dueño."),
}

TIPO_SECCION = {
    "listado": ("listado", "Una página que enumera cosas.",
                "Lo que se comprueba: que carga, que hay resultados y que se "
                "puede entrar en uno."),
    "ficha": ("ficha", "El detalle de un elemento del listado.",
              "Lo que se comprueba: que el dato del listado coincide con el detalle."),
    "formulario": ("formulario", "Una pantalla donde el visitante escribe algo.",
                   "Es la más delicada: probarla a fondo implica enviar datos "
                   "reales, así que en webs de terceros se limita a lectura."),
    "panel": ("panel", "Una pantalla con cifras o gráficos.",
              "Lo que se comprueba: que las cifras cuadran y no salen en cero."),
    "conversacional": ("conversacional", "Un chat o asistente.",
                       "Lo que se comprueba: que responde y que no inventa."),
    "home": ("portada", "La página de entrada.", ""),
    "otro": ("otro", "No encaja en ninguna categoría con prueba propia.",
             "Se le aplica la comprobación de humo: que carga y responde."),
}

NATURALEZA = {
    "determinista": ("código", "Lo hace Python, sin modelo de lenguaje.",
                     "Cuesta cero en tokens, por mucho que descargue."),
    "orquestacion": ("criterio", "Todo pasa por el modelo.",
                     "Es donde está el gasto real de un análisis."),
    "mixta": ("mixta", "El trabajo pesado lo hace el código; el modelo decide.",
              "Lo caro no son los megas descargados, es lo que se razona."),
    "no_ejecutada": ("no ejecutada", "Esa fase no llegó a correr.", ""),
}

TABLAS = {"veredicto": VEREDICTO, "culpa": CULPA, "severidad": SEVERIDAD,
          "refutacion": REFUTACION, "lente": LENTE, "eje": EJE,
          "tipo_seccion": TIPO_SECCION, "naturaleza": NATURALEZA}


def etiqueta(tabla: str, clave: str, por_defecto: str | None = None) -> str:
    """La etiqueta corta de un término. Si no está, el término tal cual."""
    fila = TABLAS.get(tabla, {}).get(clave)
    return fila[0] if fila else (por_defecto if por_defecto is not None else str(clave))


def pista(tabla: str, clave: str) -> str:
    """El texto para el `title=`: qué significa, en una línea."""
    fila = TABLAS.get(tabla, {}).get(clave)
    return f"{fila[1]} {fila[2]}".strip() if fila else ""


def ficha(titulo: str, tablas_y_claves) -> str:
    """La ficha explicativa que abre una sección densa.

    Va plegada: quien ya conoce el vocabulario no la ve, y quien no lo conoce
    la tiene a un clic sin salir de la pantalla.
    """
    bloques = []
    for tabla, claves in tablas_y_claves:
        filas = []
        for c in claves:
            fila = TABLAS.get(tabla, {}).get(c)
            if not fila:
                continue
            corto, que, porque = fila
            filas.append(
                f'<div class="gt"><div class="gk">{esc(corto)}</div>'
                f'<div class="gv"><b>{esc(que)}</b>'
                + (f" {esc(porque)}" if porque else "") + "</div></div>")
        if filas:
            bloques.append(f'<div class="gg">{"".join(filas)}</div>')
    if not bloques:
        return ""
    return plegable(
        '<span class="ti">Qué significan estas etiquetas</span>'
        '<span class="p e-gris">ficha explicativa</span>',
        "".join(bloques))
