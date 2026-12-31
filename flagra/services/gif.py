import math

from PIL import Image, ImageChops

from flagra.core.i18n import tr

MIN_FRAME_MS = 20
COLORS = 252
# cores que o próprio app desenha: preto, branco, amarelo e vermelho
FIXED = [17, 17, 17, 255, 255, 255, 255, 212, 0, 225, 6, 0]
SAMPLE = 60_000
FAR = 48


def _palette(image):
    shrink = math.isqrt(image.width * image.height // SAMPLE)
    if shrink > 1:
        image = image.resize((image.width // shrink, image.height // shrink), Image.Resampling.NEAREST)
    found = image.quantize(COLORS, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).getpalette()
    holder = Image.new("P", (1, 1))
    holder.putpalette((found[:COLORS * 3] + FIXED * 64)[:768])
    return holder


def _strays(image, mapped):
    """Quantos pontos ficaram com a cor longe da original."""
    levels = ImageChops.difference(image, mapped.convert("RGB")).histogram()
    return max(sum(levels[band * 256 + FAR:(band + 1) * 256]) for band in range(3))


class GifBuilder:
    def __init__(self):
        self.frames = []
        self.durations = []
        self._last = None
        self._colors = None
        self._allowed = 0

    def _reduce(self, image):
        # a mesma paleta enquanto servir: o arquivo fica menor e as cores não piscam
        least = image.width * image.height // 10_000
        if self._colors:
            mapped = image.quantize(palette=self._colors, dither=Image.Dither.NONE)
            strays = _strays(image, mapped)
            if strays <= self._allowed:
                self._allowed = max(least, min(self._allowed, strays * 3 // 2))
                return mapped
        self._colors = _palette(image)
        mapped = image.quantize(palette=self._colors, dither=Image.Dither.NONE)
        self._allowed = max(least, _strays(image, mapped) * 3 // 2)
        return mapped

    def add(self, width, height, rgb, milliseconds):
        if rgb == self._last:
            self.durations[-1] += milliseconds
            return
        self._last = rgb
        image = Image.frombytes("RGB", (width, height), rgb)
        self.frames.append(self._reduce(image))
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
