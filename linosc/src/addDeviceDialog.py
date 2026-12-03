import re

from PyQt6 import QtCore, QtWidgets
from pyvisa.constants import Parity, StopBits
from pyvisa.errors import Error as VisaError
from pyvisa.resources import MessageBasedResource, TCPIPSocket

from GUI.addOscDialog_ui6 import Ui_Dialog
from HW.hw import HW, SerialParameters


class MyWindow(QtWidgets.QDialog):
    def __init__(self, hw: HW):
        super().__init__()
        self.W = Ui_Dialog()
        self.W.setupUi(self)
        self.W.idnLabel.setTextFormat(QtCore.Qt.TextFormat.PlainText)
        self.hw = hw

        self.W.baudRateBox.addItems([
            "300", "600", "1200", "2400", "4800", "9600", "19200",
            "38400", "57600", "115200",
        ])
        self.W.baudRateBox.setCurrentText("9600")
        self.W.dataBitsBox.addItems(["5", "6", "7", "8"])
        self.W.dataBitsBox.setCurrentText("8")
        self.W.parityBox.addItems(["none", "odd", "even", "mark", "space"])
        self.W.stopBitsBox.addItems(["1", "1.5", "2"])

        for box in (self.W.readTermination, self.W.writeTermination):
            box.addItem(r"\n", "\n")
            box.addItem(r"\r\n", "\r\n")

        self.W.usbComboBox.setEditable(True)
        self.W.rs232ComboBox.setEditable(True)
        hw.refresh_devices()
        self.W.usbComboBox.addItems(hw.get_usb_devices())
        self.W.rs232ComboBox.addItems(hw.get_rs232_devices())
        self.W.testConnectionButton.clicked.connect(self.test_connection)
        self.W.addDeviceButton.clicked.connect(self.accept)
        self.W.cancelButton.clicked.connect(self.reject)

        for radio in (self.W.setUsbRadio, self.W.setTcpIpRadio, self.W.setRs232Radio):
            radio.toggled.connect(self.W.idnLabel.clear)
        for box in (self.W.usbComboBox, self.W.rs232ComboBox, self.W.baudRateBox,
                    self.W.dataBitsBox, self.W.parityBox, self.W.stopBitsBox,
                    self.W.readTermination, self.W.writeTermination):
            box.currentTextChanged.connect(self.W.idnLabel.clear)
        self.W.ipBox.textChanged.connect(self.W.idnLabel.clear)
        self._data = None

    def _selection(self) -> tuple[str, str] | tuple[str, str, SerialParameters] | None:
        if self.W.setUsbRadio.isChecked():
            radio = self.W.setUsbRadio
            address = self.W.usbComboBox.currentText()
        elif self.W.setTcpIpRadio.isChecked():
            radio = self.W.setTcpIpRadio
            address = self.W.ipBox.text()
        elif self.W.setRs232Radio.isChecked():
            radio = self.W.setRs232Radio
            address = self.W.rs232ComboBox.currentText()
        else:
            QtWidgets.QMessageBox.warning(self, "Ryšys", "Pasirinkite ryšio tipą.")
            return

        if not address.strip():
            QtWidgets.QMessageBox.warning(self, "Ryšys", "Įveskite arba pasirinkite įrenginio adresą.")
            return

        if radio is self.W.setRs232Radio:
            parity = {
                "none": Parity.none,
                "odd": Parity.odd,
                "even": Parity.even,
                "mark": Parity.mark,
                "space": Parity.space,
            }
            stop_bits = {
                "1": StopBits.one,
                "1.5": StopBits.one_and_a_half,
                "2": StopBits.two,
            }
            params: SerialParameters = {
                "baud_rate": int(self.W.baudRateBox.currentText()),
                "data_bits": int(self.W.dataBitsBox.currentText()),
                "parity": parity[self.W.parityBox.currentText()],
                "stop_bits": stop_bits[self.W.stopBitsBox.currentText()],
                "read_termination": self.W.readTermination.currentData(),
                "write_termination": self.W.writeTermination.currentData(),
            }
            return radio.text(), address, params
        return radio.text(), address

    def test_connection(self):
        self.W.idnLabel.clear()
        selection = self._selection()
        if selection is None:
            return

        connection_type, address = selection[:2]
        if connection_type == self.W.setTcpIpRadio.text() and not re.match(
            r"TCPIP\d*::", address, re.IGNORECASE
        ):
            address = f"TCPIP0::{address}::INSTR"
        params = selection[2] if len(selection) == 3 else None
        try:
            instr = self.hw.get_device(address, params)
            try:
                if not isinstance(instr, MessageBasedResource):
                    raise ValueError("Prietaisas nepalaiko tekstinių VISA užklausų.")
                if isinstance(instr, TCPIPSocket):
                    instr.read_termination = "\n"
                    instr.write_termination = "\n"
                response = instr.query("*IDN?")
            finally:
                instr.close()
        except (VisaError, ValueError, OSError) as error:
            QtWidgets.QMessageBox.warning(self, "Ryšio testas", f"Nepavyko testuoti ryšio: {error}")
            return

        self.W.idnLabel.setText(response)

    def accept(self):
        selection = self._selection()
        if selection is None:
            return
        self._data = selection
        super().accept()

    def reject(self):
        self._data = None
        super().reject()

    def get_data(self):
        """Return accepted connection data, or None if the dialog was cancelled."""
        return self._data

    
