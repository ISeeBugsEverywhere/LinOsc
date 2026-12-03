import unittest
from unittest.mock import Mock, patch

from pyvisa.constants import Parity, StopBits

from HW.hw import HW


class HardwareTests(unittest.TestCase):
    def setUp(self):
        self.manager = Mock()
        self.manager.list_resources.return_value = ()
        with patch("HW.hw.V.ResourceManager", return_value=self.manager):
            self.hw = HW()
        self.params = {
            "baud_rate": 19200,
            "data_bits": 7,
            "parity": Parity.even,
            "stop_bits": StopBits.one_and_a_half,
            "read_termination": "\r\n",
            "write_termination": "\n",
        }

    def test_serial_parameters_are_applied_case_insensitively(self):
        for address in ("ASRL1::INSTR", "asrl2::INSTR"):
            with self.subTest(address=address):
                instrument = Mock()
                self.manager.open_resource.return_value = instrument
                self.assertIs(self.hw.get_device(address, self.params), instrument)
                self.manager.open_resource.assert_called_with(address)
                for name, value in self.params.items():
                    self.assertEqual(getattr(instrument, name), value)
                instrument.close.assert_not_called()

    def test_non_serial_resource_does_not_receive_serial_parameters(self):
        instrument = Mock()
        self.manager.open_resource.return_value = instrument
        self.assertIs(self.hw.get_device("USB0::INSTR", self.params), instrument)
        for name in self.params:
            self.assertNotIn(name, vars(instrument))

    def test_missing_serial_parameters_do_not_open_resource(self):
        with self.assertRaises(ValueError):
            self.hw.get_device("ASRL1::INSTR")
        incomplete = self.params.copy()
        del incomplete["baud_rate"]
        with self.assertRaises(KeyError):
            self.hw.get_device("ASRL1::INSTR", incomplete)
        self.manager.open_resource.assert_not_called()

    def test_configuration_failure_closes_resource(self):
        class FailingInstrument:
            close = Mock()

            @property
            def baud_rate(self):
                return 0

            @baud_rate.setter
            def baud_rate(self, value):
                raise ValueError("unsupported rate")

        instrument = FailingInstrument()
        self.manager.open_resource.return_value = instrument
        with self.assertRaisesRegex(ValueError, "unsupported rate"):
            self.hw.get_device("ASRL1::INSTR", self.params)
        instrument.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
