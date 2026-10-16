"""Local warning of the driver (buzzer substitute on a laptop)."""
import platform
import subprocess
import sys
import time

from .risk import DANGER, WARNING

_SOUNDS = {WARNING: "/System/Library/Sounds/Ping.aiff", DANGER: "/System/Library/Sounds/Sosumi.aiff"}


class LocalAlarm:
    """Short beep on a new warning; repeating alarm while level >= DANGER.

    On a Raspberry Pi this class would drive the buzzer through a GPIO pin.
    """

    def __init__(self, repeat_s: float = 1.0):
        self.repeat_s = repeat_s
        self._last = 0.0

    def _play(self, level: int):
        if platform.system() == "Darwin":
            sound = _SOUNDS[DANGER if level >= DANGER else WARNING]
            subprocess.Popen(["afplay", sound], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            sys.stdout.write("\a"); sys.stdout.flush()

    def on_new_alert(self, level: int):
        self._play(level)
        self._last = time.monotonic()

    def tick(self, level: int):
        if level >= DANGER and time.monotonic() - self._last >= self.repeat_s:
            self._play(level)
            self._last = time.monotonic()
