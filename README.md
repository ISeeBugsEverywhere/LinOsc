# LinOsc

LinOsc is a Python project.

The add-device dialog takes an `HW` instance and refreshes the available USB
and RS-232 devices when opened. It returns its selection through `get_data()` after
`exec()` succeeds. USB and TCP/IP return `(connection_type, address)`; RS-232
returns `(connection_type, address, parameters)`. The connection type is the
selected radio button's text. RS-232 parameters use PyVISA attribute names and
values, including actual termination characters. A cancelled dialog returns
`None` from `get_data()`.

The dialog's **Testuoti** button opens the selected device, queries `*IDN?`,
displays the response, and closes the device. A plain TCP/IP address is
converted to `TCPIP0::<address>::INSTR` for the test; a full TCPIP VISA
resource string is used as entered. TCPIP SOCKET tests use newline termination
for both commands and responses.

`HW.get_device(address, parameters)` opens a VISA resource and applies the
dialog's parameter dictionary for ASRL addresses; the parameters are required
for ASRL. The caller is responsible for closing the returned resource.

```python
from PyQt6.QtWidgets import QDialog
from HW.hw import HW
from src.addDeviceDialog import MyWindow

hardware = HW()
dialog = MyWindow(hardware)
if dialog.exec() == QDialog.DialogCode.Accepted:
    connection = dialog.get_data()
```

Licensed under GPL-3.0-only; see [LICENSE](LICENSE).