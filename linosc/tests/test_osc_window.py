import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6 import QtCore, QtWidgets
from pyvisa.constants import StatusCode
from pyvisa.errors import VisaIOError

from HW.hw import HW
from src.addDeviceDialog import MyWindow as AddDeviceDialog
from src.oscWindow import MyWindow


class OscWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def test_add_device_action_opens_dialog_each_time(self):
        window = MyWindow()
        observed = []

        def close_dialog():
            dialog = self.app.activeModalWidget()
            observed.append((isinstance(dialog, AddDeviceDialog), dialog.isVisible() if dialog else False))
            if isinstance(dialog, QtWidgets.QDialog):
                dialog.reject()

        for _ in range(2):
            QtCore.QTimer.singleShot(0, close_dialog)
            window.W.actionAddNewOsc.trigger()

        self.assertEqual(observed, [(True, True), (True, True)])

    def test_device_lists_refresh_when_dialog_reopens(self):
        manager = Mock()
        manager.list_resources.side_effect = [
            (),
            ("USB0::FIRST::INSTR", "ASRL1::INSTR"),
            ("USB0::SECOND::INSTR", "ASRL2::INSTR"),
        ]
        with patch("HW.hw.V.ResourceManager", return_value=manager):
            hardware = HW()
        window = MyWindow()
        observed = []

        def capture_dialog():
            dialog = self.app.activeModalWidget()
            if isinstance(dialog, AddDeviceDialog):
                usb = dialog.W.usbComboBox
                serial = dialog.W.rs232ComboBox
                observed.append((
                    [usb.itemText(i) for i in range(usb.count())],
                    [serial.itemText(i) for i in range(serial.count())],
                    usb.isEditable(),
                    serial.isEditable(),
                ))
                dialog.reject()

        with patch("src.oscWindow.HW", hardware):
            for _ in range(2):
                QtCore.QTimer.singleShot(0, capture_dialog)
                window.W.actionAddNewOsc.trigger()

        self.assertEqual(observed, [
            (["USB0::FIRST::INSTR"], ["ASRL1::INSTR"], True, True),
            (["USB0::SECOND::INSTR"], ["ASRL2::INSTR"], True, True),
        ])
        self.assertEqual(manager.list_resources.call_count, 3)

    def test_device_discovery_error_is_shown(self):
        hardware = Mock(spec=HW)
        hardware.refresh_devices.side_effect = VisaIOError(StatusCode.error_system_error)
        window = MyWindow()
        with patch("src.oscWindow.HW", hardware), patch.object(QtWidgets.QMessageBox, "warning") as warning:
            window.W.actionAddNewOsc.trigger()
        warning.assert_called_once()
        self.assertIn("VI_ERROR_SYSTEM_ERROR", warning.call_args.args[2])


if __name__ == "__main__":
    unittest.main()
