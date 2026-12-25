import ctypes

LEFT, RIGHT = 0x01, 0x02
CTRL, ALT, SHIFT, ALT_GR, WINDOWS = 0x11, 0x12, 0x10, 0xA5, (0x5B, 0x5C)
# nenhuma destas escreve texto
SPECIAL = {0x0D: "Enter", 0x1B: "Esc", 0x09: "Tab", 0x2E: "Delete", 0x25: "←", 0x26: "↑", 0x27: "→",
           0x28: "↓", 0x21: "Page Up", 0x22: "Page Down", 0x24: "Home", 0x23: "End",
           **{0x70 + number: f"F{number + 1}" for number in range(12)}}
TYPING = [*range(0x30, 0x3A), *range(0x41, 0x5B)]


def down(key):
    return bool(ctypes.windll.user32.GetAsyncKeyState(key) & 0x8000)


def shortcut(pressed=down):
    # letra só aparece com Ctrl, Alt ou Win: senha digitada nunca vai para o GIF
    if pressed(ALT_GR):
        return ""
    ctrl, alt = pressed(CTRL), pressed(ALT)
    windows = any(pressed(key) for key in WINDOWS)
    names = [name for name, on in (("Ctrl", ctrl), ("Alt", alt), ("Win", windows), ("Shift", pressed(SHIFT))) if on]
    for key, name in SPECIAL.items():
        if pressed(key):
            return "+".join([*names, name])
    if (ctrl or alt or windows) and not (ctrl and alt):
        for key in TYPING:
            if pressed(key):
                return "+".join([*names, chr(key)])
    return ""
