from PySide6.QtCore import Qt, Signal

from flagra.core import hotkeys
from flagra.core.i18n import tr
from flagra.ui.components.controls import Dropdown
from flagra.ui.components.overlays import Modal

OTHER = "Outra tecla..."
PRINT_SCREEN = 0x2C


class KeyCapture(Modal):
    def __init__(self, host, app, on_pick):
        super().__init__(host, tr("Novo atalho"), tr("Aperte as teclas que você quer usar. Esc cancela."),
                         tr("Usar"), lambda: None)
        self.app = app
        self.on_pick = on_pick
        self.name = None
        self.suspended = False
        self.confirm.setEnabled(False)

    def open(self):
        # com o atalho atual registrado, o Windows não deixaria a tecla chegar aqui
        self.app.suspend_hotkeys()
        self.suspended = True
        super().open()
        self.grabKeyboard()

    def restore(self):
        if self.suspended:
            self.suspended = False
            self.releaseKeyboard()
            self.app.resume_hotkeys()

    def accept(self):
        if self.name and not self.closing:
            self.dismiss()
            self.on_pick(self.name)

    def dismiss(self):
        self.restore()
        super().dismiss()

    def hideEvent(self, event):
        self.restore()
        super().hideEvent(event)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.dismiss()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.accept()
        elif event.nativeVirtualKey() in hotkeys.NAMES and not event.isAutoRepeat():
            self.read(event)

    def keyReleaseEvent(self, event):
        # o Windows só avisa quando o PrtSc é solto
        if event.nativeVirtualKey() == PRINT_SCREEN:
            self.read(event)

    def read(self, event):
        held = event.modifiers()
        modifiers = sum(bit for flag, bit in ((Qt.ControlModifier, hotkeys.MOD_CONTROL),
                                              (Qt.AltModifier, hotkeys.MOD_ALT),
                                              (Qt.ShiftModifier, hotkeys.MOD_SHIFT)) if held & flag)
        self.name = None if held & Qt.MetaModifier else hotkeys.compose(modifiers, event.nativeVirtualKey())
        self.message.setText(self.name or tr("Essa tecla não serve. Junte com Ctrl ou Alt."))
        self.confirm.setEnabled(bool(self.name))
        self.box.adjustSize()


class HotkeyPicker(Dropdown):
    other = Signal()

    def __init__(self, presets, current):
        self.presets = tuple(presets)
        super().__init__(self.presets, current, label=tr)

    def open(self):
        custom = () if self.value in self.presets else (self.value,)
        self.options = [*self.presets, *custom, OTHER]
        super().open()

    def choose(self, value):
        if value != OTHER:
            super().choose(value)
            return
        if self.popover:
            self.popover.close()
            self.popover = None
        self.other.emit()
