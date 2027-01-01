"""Punto de entrada del escritorio. Desde los fuentes importa el cliente de la API del móvil."""

import sys
from pathlib import Path

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mobile"))

from labdesk.application import build_window, configure_logging  # noqa: E402


def main():
    configure_logging()
    build_window().mainloop()


if __name__ == "__main__":
    main()
