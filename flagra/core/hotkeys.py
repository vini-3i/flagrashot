MOD_ALT, MOD_CONTROL, MOD_SHIFT = 0x1, 0x2, 0x4
OFF = "Desligado"

MODIFIERS = (("Ctrl", MOD_CONTROL), ("Alt", MOD_ALT), ("Shift", MOD_SHIFT))
# teclas que funcionam sozinhas; as outras pedem Ctrl ou Alt para não atrapalhar a digitação
ALONE = {"PrtSc": 0x2C, "Pause": 0x13, "ScrollLock": 0x91,
         **{f"F{number}": 0x6F + number for number in range(1, 25)}}
KEYS = {**ALONE, "Insert": 0x2D, "Home": 0x24, "End": 0x23, "PageUp": 0x21, "PageDown": 0x22,
        **{char: ord(char) for char in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"}}
NAMES = {code: name for name, code in KEYS.items()}
TAKEN = frozenset({"Ctrl+A", "Ctrl+C", "Ctrl+S", "Ctrl+V", "Ctrl+X", "Ctrl+Z", "Alt+F4"})


def parse(name):
    if not isinstance(name, str) or name in TAKEN:
        return None
    *held, key = name.split("+")
    code = KEYS.get(key)
    order = [label for label, _ in MODIFIERS if label in held]
    if code is None or held != order:
        return None
    modifiers = sum(bit for label, bit in MODIFIERS if label in held)
    if key not in ALONE and not modifiers & (MOD_CONTROL | MOD_ALT):
        return None
    return modifiers, code


def compose(modifiers, code):
    if code not in NAMES:
        return None
    name = "+".join([label for label, bit in MODIFIERS if modifiers & bit] + [NAMES[code]])
    return name if parse(name) else None
