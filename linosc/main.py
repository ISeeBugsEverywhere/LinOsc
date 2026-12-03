# SPDX-License-Identifier: GPL-3.0-only
import sys

from PyQt6 import QtWidgets

from src.oscWindow import MyWindow


def main() -> None:
    """Paleidžia LinOsc pagrindinį langą."""
    app = QtWidgets.QApplication(sys.argv)
    window = MyWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
