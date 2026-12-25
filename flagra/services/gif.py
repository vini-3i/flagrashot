from PIL import Image

from flagra.core.i18n import tr

MIN_FRAME_MS = 20


class GifBuilder:
    def __init__(self):
        self.frames = []
        self.durations = []
        self._last = None

    def add(self, width, height, rgb, milliseconds):
        if rgb == self._last:
            self.durations[-1] += milliseconds
            return
        self._last = rgb
        image = Image.frombytes("RGB", (width, height), rgb)
        self.frames.append(image.quantize(256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE))
        self.durations.append(max(MIN_FRAME_MS, milliseconds))

    @property
    def duration(self):
        return sum(self.durations)

    def frame_at(self, moment):
        passed = 0
        for frame, length in zip(self.frames, self.durations):
            passed += length
            if moment < passed:
                return frame
        return self.frames[-1] if self.frames else None

    def trim(self, start, end):
        frames, durations, passed = [], [], 0
        for frame, length in zip(self.frames, self.durations):
            inside = min(end, passed + length) - max(start, passed)
            passed += length
            if inside > 0:
                frames.append(frame)
                durations.append(max(MIN_FRAME_MS, inside))
        if frames:
            self.frames, self.durations = frames, durations
        self._last = None

    def save(self, target):
        if not self.frames:
            raise ValueError(tr("nada foi gravado"))
        first, *rest = self.frames
        first.save(target, format="GIF", save_all=True, append_images=rest,
                   duration=self.durations, loop=0, optimize=False)
