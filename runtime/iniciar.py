"""Lo que hay detrás del fichero «iniciar»: prepara el entorno la primera vez y abre el panel.

Solo usa la biblioteca estándar: se ejecuta antes de que haya nada instalado."""
import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
import webbrowser

if sys.version_info < (3, 10):
    sys.exit("QAuto necesita Python 3.10 o superior y este es el %d.%d. Descarga uno nuevo en https://www.python.org/downloads/" % sys.version_info[:2])

RUNTIME = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(RUNTIME)
VENV = os.path.join(RAIZ, ".venv")
PY = os.path.join(VENV, *(("Scripts", "python.exe") if os.name == "nt" else ("bin", "python")))
PEDIDO = os.path.join(RAIZ, "requirements.txt")
LISTO = os.path.join(VENV, "qauto-listo.txt")


def huella():
    with open(PEDIDO, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def preparado():
    try:
        with open(LISTO, encoding="utf-8") as f:
            return os.path.exists(PY) and f.read() == huella()
    except OSError:
        return False


def paso(texto, *orden):
    print("  " + texto, flush=True)
    if subprocess.call(orden, cwd=RAIZ):
        sys.exit("\nNo se ha podido completar: " + texto + "\nMira el error de arriba. Si estás en Linux, puede faltar el paquete python3-venv.")


def preparar():
    print("Primera vez: se prepara QAuto. Puede tardar unos minutos.\n", flush=True)
    if not os.path.exists(PY):
        paso("1 de 3. Crear el entorno", sys.executable, "-m", "venv", VENV)
    paso("2 de 3. Instalar las piezas", PY, "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", PEDIDO)
    paso("3 de 3. Descargar el navegador de pruebas", PY, "-m", "playwright", "install", "chromium")
    with open(LISTO, "w", encoding="utf-8") as f:      # al final: si algo falla, la próxima vez se repite
        f.write(huella())
    print("\nListo.\n", flush=True)


def quien(puerto):
    """«qauto», «otro» o «libre»: quién contesta en ese puerto de este ordenador."""
    import socket
    try:
        socket.create_connection(("127.0.0.1", puerto), 1).close()
    except OSError:
        return "libre"
    try:
        abre = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with abre.open("http://127.0.0.1:%d/" % puerto, timeout=4) as r:
            return "qauto" if b"<title>QAuto</title>" in r.read(4000) else "otro"
    except (OSError, ValueError):
        return "otro"


def main(args):
    abrir = "--no-abrir" not in args
    puerto = int(args[args.index("--puerto") + 1]) if "--puerto" in args else 8765
    if not preparado():
        preparar()
    if not shutil.which("claude"):
        print("Aviso: no encuentro Claude Code. Puedes ver el panel y el ejemplo, pero no auditar.\n"
              "       Instálalo desde https://code.claude.com/docs y vuelve a abrir este fichero.\n", flush=True)
    for p in range(puerto, puerto + 10):
        q = quien(p)
        if q == "qauto":
            url = "http://127.0.0.1:%d/" % p
            print("QAuto ya estaba abierto: " + url)
            if abrir:
                webbrowser.open(url)
            return 0
        if q == "libre":
            print("Deja esta ventana abierta mientras uses el panel.", flush=True)
            try:
                return subprocess.call([PY, "-m", "qauto", "panel", "--puerto", str(p)] + ([] if abrir else ["--no-abrir"]), cwd=RUNTIME)
            except KeyboardInterrupt:
                return 0
    sys.exit("No hay ningún puerto libre entre el %d y el %d." % (puerto, puerto + 9))


if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
