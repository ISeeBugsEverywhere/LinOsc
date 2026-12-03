import sys, os
from PyQt6 import QtWidgets, QtCore, QtGui
from pyvisa.errors import VisaIOError
# Jei naudojamas sukompiliuotas .ui failas:
from GUI.LinOsc_ui6 import Ui_MainWindow
from HW.hw import HW
from src.addDeviceDialog import MyWindow as AddDeviceDialog

HW = HW()


class MyWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.W = Ui_MainWindow()
        self.W.setupUi(self)
        self.W.actionAddNewOsc.triggered.connect(self.show_add_device_dialog)

    def show_add_device_dialog(self):
        try:
            dialog = AddDeviceDialog(HW)
        except VisaIOError as error:
            QtWidgets.QMessageBox.warning(
                self, "Įrenginių paieška", f"Nepavyko gauti įrenginių sąrašo: {error}"
            )
            return
        dialog.exec()


if __name__ == '__main__':
    a = QtWidgets.QApplication(sys.argv)
    w = MyWindow()
    w.show()
    sys.exit(a.exec())
