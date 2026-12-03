from typing import TypedDict

import pyvisa as V
from PyQt6 import QtCore, QtGui
from pyvisa.constants import Parity, StopBits


class SerialParameters(TypedDict):
    baud_rate: int
    data_bits: int
    parity: Parity
    stop_bits: StopBits
    read_termination: str
    write_termination: str


class HW(QtCore.QObject):
    def __init__(self):
        super().__init__()
        self.RM = V.ResourceManager()
        self.refresh_devices()


    def get_device(self, visa_string: str, com_params: SerialParameters | None = None):
        serial_params = None
        if visa_string.upper().startswith("ASRL"):
            if com_params is None:
                raise ValueError("ASRL įrenginiui būtini RS-232 parametrai.")
            serial_params = {
                "baud_rate": com_params["baud_rate"],
                "data_bits": com_params["data_bits"],
                "parity": com_params["parity"],
                "stop_bits": com_params["stop_bits"],
                "read_termination": com_params["read_termination"],
                "write_termination": com_params["write_termination"],
            }

        instr = self.RM.open_resource(visa_string)
        if serial_params is not None:
            configured = False
            try:
                for name, value in serial_params.items():
                    setattr(instr, name, value)
                configured = True
            finally:
                if not configured:
                    instr.close()
        return instr

    def refresh_devices(self):
        self.L = self.RM.list_resources()

    def get_usb_devices(self):        
        u =  [i for i in self.L if 'usb' in i.lower()]
        return u

    def get_rs232_devices(self):
        u =  [i for i in self.L if 'asrl' in i.lower()]
        return u

    def get_devices(self):
        return self.L
