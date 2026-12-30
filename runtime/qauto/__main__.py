"""Punto de entrada: python -m qauto <subcomando>."""
import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
