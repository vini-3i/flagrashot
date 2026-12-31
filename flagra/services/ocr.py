import json
import os
import tempfile
from pathlib import Path
from statistics import median

from PIL import Image, ImageOps, ImageStat
from PySide6.QtCore import QCoreApplication, QProcess, QProcessEnvironment, QRectF, QTimer
from PySide6.QtGui import QImage

from flagra.core import windows
from flagra.core.i18n import tr

MAX_SIDE = 5000
BORDER = 40
SMALL = 9.5  # altura em pixels da tela
TIMEOUT_MS = 30000

# sem aspas duplas: o script vai como um único argumento
SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Wait-Result($operation, $type) {
    $task = $asTask.MakeGenericMethod($type).Invoke($null, @($operation))
    $null = $task.Wait(-1)
    $task.Result
}
$file = Wait-Result ([Windows.Storage.StorageFile]::GetFileFromPathAsync($env:FLAGRA_IMAGE)) ([Windows.Storage.StorageFile])
$stream = Wait-Result ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = Wait-Result ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = Wait-Result ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { exit 3 }
$result = Wait-Result ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$lines = @(foreach ($line in $result.Lines) {
    , @(foreach ($word in $line.Words) {
        $r = $word.BoundingRect
        , @($word.Text, $r.X, $r.Y, $r.Width, $r.Height) }) })
ConvertTo-Json -InputObject $lines -Depth 4 -Compress
"""


def parse(output, scale):
    return [[(text, QRectF((x - BORDER) / scale, (y - BORDER) / scale, w / scale, h / scale))
             for text, x, y, w, h in line] for line in json.loads(output)]


def _prepared(pixmap, scale, gray):
    """Amplia e põe uma margem: letra encostada na borda costuma sumir."""
    source = pixmap.toImage().convertToFormat(QImage.Format_RGB888)
    image = Image.frombuffer("RGB", (source.width(), source.height()), bytes(source.constBits()),
                             "raw", "RGB", source.bytesPerLine(), 1)
    if gray:
        image = image.convert("L")
        if ImageStat.Stat(image).median[0] < 128:
            image = ImageOps.invert(image)
        image = ImageOps.autocontrast(image, cutoff=0.5)
    image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.LANCZOS)
    return ImageOps.expand(image, BORDER, fill=image.getpixel((0, 0)))


def _is_small(lines):
    heights = [box.height() for line in lines for _, box in line]
    return not heights or median(heights) < SMALL


def read(pixmap, finished):
    """Lê a imagem. Letra miúda, ou nada encontrado, ganha uma segunda leitura mais ampliada."""
    side = max(pixmap.width(), pixmap.height())

    def first(lines, error):
        if error or not _is_small(lines):
            finished(lines, error)
            return

        def second(closer, failed):
            count = sum(map(len, lines))
            finished(lines if failed or sum(map(len, closer)) < count * 0.8 else closer, None)

        _read(_prepared(pixmap, min(3.0, MAX_SIDE / side), gray=True), min(3.0, MAX_SIDE / side), second)

    scale = min(2.0, MAX_SIDE / side)
    _read(_prepared(pixmap, scale, gray=False), scale, first)


def read_closely(pixmap, finished):
    """Entrega duas leituras: ampliada, o Windows às vezes pula uma linha inteira que lê no tamanho normal."""
    readings, errors = [], []

    def collect(lines, error):
        (errors if error else readings).append(error or lines)
        if len(readings) + len(errors) == 2:
            finished(readings, None if readings else errors[0])

    read(pixmap, collect)
    scale = min(1.0, MAX_SIDE / max(pixmap.width(), pixmap.height()))
    _read(_prepared(pixmap, scale, gray=True), scale, collect)


def _read(image, scale, finished):
    handle, name = tempfile.mkstemp(prefix="flagra-texto-", suffix=".png")
    os.close(handle)
    path = Path(name)
    image.save(path, compress_level=1)

    process = QProcess(QCoreApplication.instance())
    environment = QProcessEnvironment.systemEnvironment()
    environment.insert("FLAGRA_IMAGE", str(path))
    process.setProcessEnvironment(environment)
    done = []

    def end():
        if done:
            return
        done.append(True)
        path.unlink(missing_ok=True)
        output = bytes(process.readAllStandardOutput()).decode("utf-8", "replace").strip()
        lines, error = None, None
        if process.exitCode() == 3:
            error = tr("O Windows não tem um idioma com leitura de texto instalado.")
        else:
            try:
                if process.exitStatus() != QProcess.NormalExit or process.exitCode():
                    raise ValueError
                lines = parse(output, scale)
            except (ValueError, TypeError):
                error = tr("Não consegui ler o texto desta imagem.")
        process.deleteLater()
        finished(lines, error)

    process.finished.connect(lambda *_: end())
    process.errorOccurred.connect(
        lambda reason: reason == QProcess.FailedToStart and end())
    QTimer.singleShot(TIMEOUT_MS, process, process.kill)
    process.start(windows.system_exe(r"WindowsPowerShell\v1.0\powershell.exe"),
                  ["-NoProfile", "-NonInteractive", "-Command", SCRIPT])
