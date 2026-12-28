import ctypes
from ctypes import wintypes
from functools import lru_cache

from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QVariantAnimation

FAST, NORMAL, SLOW = 130, 220, 600
SPI_GETCLIENTAREAANIMATION = 0x1042


@lru_cache(maxsize=1)
def enabled():
    # segue a opção "Efeitos de animação" do Windows
    value = wintypes.BOOL(True)
    try:
        ctypes.windll.user32.SystemParametersInfoW(SPI_GETCLIENTAREAANIMATION, 0, ctypes.byref(value), 0)
    except (OSError, AttributeError):
        return True
    return bool(value.value)


def _length(duration):
    return duration if enabled() else 1


def animate(owner, start, end, step, duration=NORMAL, done=None):
    animation = QVariantAnimation(owner)
    animation.setStartValue(start)
    animation.setEndValue(end)
    animation.setDuration(_length(duration))
    animation.setEasingCurve(QEasingCurve.OutCubic)
    animation.valueChanged.connect(step)
    if done:
        animation.finished.connect(done)
    animation.start(QAbstractAnimation.DeleteWhenStopped)
    return animation


class Transition:
    def __init__(self, widget, duration=FAST):
        self.widget = widget
        self.value = 0.0
        self.animation = QVariantAnimation(widget)
        self.animation.setDuration(_length(duration))
        self.animation.setEasingCurve(QEasingCurve.OutCubic)
        self.animation.valueChanged.connect(self._step)

    def _step(self, value):
        self.value = value
        self.widget.update()

    def to(self, target):
        self.animation.stop()
        self.animation.setStartValue(float(self.value))
        self.animation.setEndValue(float(target))
        self.animation.start()
