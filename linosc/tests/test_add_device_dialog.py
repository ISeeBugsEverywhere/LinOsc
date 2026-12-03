import os
import importlib.util
import socketserver
import threading
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6 import QtCore, QtWidgets
import pyvisa
from pyvisa.constants import Parity, StatusCode, StopBits
from pyvisa.errors import InvalidSession, VisaIOError
from pyvisa.resources import MessageBasedResource

from HW.hw import HW
from src.addDeviceDialog import MyWindow


class AddDeviceDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def setUp(self):
        self.hw = Mock(spec=HW)
        self.hw.get_usb_devices.return_value = []
        self.hw.get_rs232_devices.return_value = []
        self.dialog = MyWindow(self.hw)
        self.w = self.dialog.W

    def test_usb_selected_item(self):
        self.w.setUsbRadio.setChecked(True)
        self.w.usbComboBox.addItem("USB::device")
        self.w.addDeviceButton.click()
        self.assertEqual(self.dialog.result(), QtWidgets.QDialog.DialogCode.Accepted)
        self.assertEqual(self.dialog.get_data(), ("USB", "USB::device"))

    def test_tcp_entered_address(self):
        self.w.setTcpIpRadio.setChecked(True)
        self.w.ipBox.setText("192.0.2.1")
        QtCore.QTimer.singleShot(0, self.w.addDeviceButton.click)
        self.assertEqual(self.dialog.exec(), QtWidgets.QDialog.DialogCode.Accepted)
        self.assertEqual(self.dialog.get_data(), ("TCP/IP", "192.0.2.1"))

    def test_serial_defaults_and_changed_parameters(self):
        self.w.setRs232Radio.setChecked(True)
        self.w.rs232ComboBox.setEditText("ASRL1::INSTR")
        self.w.addDeviceButton.click()
        self.assertEqual(self.dialog.get_data(), ("RS232/COM", "ASRL1::INSTR", {
            "baud_rate": 9600,
            "data_bits": 8,
            "parity": Parity.none,
            "stop_bits": StopBits.one,
            "read_termination": "\n",
            "write_termination": "\n",
        }))

        self.w.baudRateBox.setCurrentText("19200")
        self.w.dataBitsBox.setCurrentText("7")
        self.w.parityBox.setCurrentText("even")
        self.w.stopBitsBox.setCurrentText("1.5")
        self.w.readTermination.setCurrentIndex(1)
        self.w.addDeviceButton.click()
        self.assertEqual(self.dialog.get_data(), ("RS232/COM", "ASRL1::INSTR", {
            "baud_rate": 19200,
            "data_bits": 7,
            "parity": Parity.even,
            "stop_bits": StopBits.one_and_a_half,
            "read_termination": "\r\n",
            "write_termination": "\n",
        }))

    def test_cancel_discards_result(self):
        self.w.setUsbRadio.setChecked(True)
        self.w.usbComboBox.setEditText("USB::device")
        self.w.addDeviceButton.click()
        self.w.cancelButton.click()
        self.assertEqual(self.dialog.result(), QtWidgets.QDialog.DialogCode.Rejected)
        self.assertIsNone(self.dialog.get_data())

    def test_missing_selection_or_address_is_not_accepted(self):
        with patch.object(QtWidgets.QMessageBox, "warning") as warning:
            self.w.addDeviceButton.click()
            self.w.setRs232Radio.setChecked(True)
            self.w.addDeviceButton.click()
        self.assertEqual(warning.call_count, 2)
        self.assertEqual(self.dialog.result(), QtWidgets.QDialog.DialogCode.Rejected)
        self.assertIsNone(self.dialog.get_data())

    def test_test_connection_queries_and_closes_usb(self):
        instrument = Mock(spec=MessageBasedResource)
        instrument.query.return_value = "Maker,Model,123,1.0"
        self.hw.get_device.return_value = instrument
        self.w.setUsbRadio.setChecked(True)
        self.w.usbComboBox.setEditText("USB0::INSTR")

        self.w.testConnectionButton.click()

        self.hw.get_device.assert_called_once_with("USB0::INSTR", None)
        instrument.query.assert_called_once_with("*IDN?")
        instrument.close.assert_called_once()
        self.assertEqual(self.w.idnLabel.text(), "Maker,Model,123,1.0")
        self.assertIsNone(self.dialog.get_data())
        self.w.usbComboBox.setEditText("USB1::INSTR")
        self.assertEqual(self.w.idnLabel.text(), "")

    def test_test_connection_uses_serial_settings(self):
        instrument = Mock(spec=MessageBasedResource)
        instrument.query.return_value = "serial device"
        self.hw.get_device.return_value = instrument
        self.w.setRs232Radio.setChecked(True)
        self.w.rs232ComboBox.setEditText("ASRL1::INSTR")
        self.w.baudRateBox.setCurrentText("19200")
        self.w.parityBox.setCurrentText("even")
        self.w.readTermination.setCurrentIndex(1)

        self.w.testConnectionButton.click()

        self.hw.get_device.assert_called_once_with("ASRL1::INSTR", {
            "baud_rate": 19200,
            "data_bits": 8,
            "parity": Parity.even,
            "stop_bits": StopBits.one,
            "read_termination": "\r\n",
            "write_termination": "\n",
        })
        instrument.query.assert_called_once_with("*IDN?")
        instrument.close.assert_called_once()
        self.assertEqual(self.w.idnLabel.text(), "serial device")
        self.w.stopBitsBox.setCurrentText("2")
        self.assertEqual(self.w.idnLabel.text(), "")

    def test_test_connection_converts_tcp_addresses(self):
        instrument = Mock(spec=MessageBasedResource)
        instrument.query.return_value = "network device"
        self.hw.get_device.return_value = instrument
        self.w.setTcpIpRadio.setChecked(True)
        for entered, expected in (
            ("192.0.2.1", "TCPIP0::192.0.2.1::INSTR"),
            ("TCPIP0::192.0.2.1::5025::SOCKET", "TCPIP0::192.0.2.1::5025::SOCKET"),
        ):
            with self.subTest(address=entered):
                self.w.ipBox.setText(entered)
                self.w.testConnectionButton.click()
                self.hw.get_device.assert_called_with(expected, None)
                self.assertEqual(self.w.idnLabel.text(), "network device")
        self.assertEqual(instrument.query.call_count, 2)
        self.assertEqual(instrument.close.call_count, 2)

    def test_test_connection_validates_selection(self):
        with patch.object(QtWidgets.QMessageBox, "warning") as warning:
            self.w.testConnectionButton.click()
            self.w.setRs232Radio.setChecked(True)
            self.w.testConnectionButton.click()
        self.assertEqual(warning.call_count, 2)
        self.hw.get_device.assert_not_called()
        self.assertEqual(self.w.idnLabel.text(), "")

    def test_test_connection_reports_errors_and_closes_open_instrument(self):
        instrument = Mock(spec=MessageBasedResource)
        instrument.query.side_effect = VisaIOError(StatusCode.error_timeout)
        self.hw.get_device.return_value = instrument
        self.w.setUsbRadio.setChecked(True)
        self.w.usbComboBox.setEditText("USB0::INSTR")
        self.w.idnLabel.setText("old result")
        with patch.object(QtWidgets.QMessageBox, "warning") as warning:
            self.w.testConnectionButton.click()
        instrument.close.assert_called_once()
        self.assertIn("VI_ERROR_TMO", warning.call_args.args[2])
        self.assertEqual(self.w.idnLabel.text(), "")

        self.hw.get_device.side_effect = VisaIOError(StatusCode.error_resource_not_found)
        with patch.object(QtWidgets.QMessageBox, "warning") as warning:
            self.w.testConnectionButton.click()
        self.assertIn("VI_ERROR_RSRC_NFOUND", warning.call_args.args[2])
        instrument.close.assert_called_once()

    def test_non_message_resource_is_closed_and_reported(self):
        instrument = Mock()
        self.hw.get_device.return_value = instrument
        self.w.setUsbRadio.setChecked(True)
        self.w.usbComboBox.setEditText("USB0::INSTR")
        with patch.object(QtWidgets.QMessageBox, "warning") as warning:
            self.w.testConnectionButton.click()
        instrument.close.assert_called_once()
        warning.assert_called_once()
        self.assertEqual(self.w.idnLabel.text(), "")

    @unittest.skipUnless(importlib.util.find_spec("pyvisa_py"), "pyvisa-py is not installed")
    def test_real_visa_socket_query(self):
        requests = []

        class InstrumentHandler(socketserver.StreamRequestHandler):
            def handle(self):
                requests.append(self.rfile.readline())
                self.wfile.write(b"Maker,Model,123,1.0\n")

        server = socketserver.TCPServer(("127.0.0.1", 0), InstrumentHandler)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        manager = None
        try:
            manager = pyvisa.ResourceManager("@py")
            with patch("HW.hw.V.ResourceManager", return_value=manager), \
                    patch.object(manager, "list_resources", return_value=()):
                hw = HW()
                dialog = MyWindow(hw)
            opened = []
            get_device = hw.get_device

            def open_device(*args):
                instrument = get_device(*args)
                opened.append(instrument)
                return instrument

            with patch.object(hw, "get_device", side_effect=open_device), \
                    patch.object(QtWidgets.QMessageBox, "warning") as warning:
                dialog.W.setTcpIpRadio.setChecked(True)
                dialog.W.ipBox.setText(f"TCPIP0::127.0.0.1::{server.server_address[1]}::SOCKET")
                dialog.W.testConnectionButton.click()

            warning.assert_not_called()
            self.assertEqual(requests, [b"*IDN?\n"])
            self.assertEqual(dialog.W.idnLabel.text(), "Maker,Model,123,1.0")
            self.assertEqual(len(opened), 1)
            with self.assertRaises(InvalidSession):
                _ = opened[0].session
        finally:
            if manager is not None:
                manager.close()
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
