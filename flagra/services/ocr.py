import json
import os
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QProcess, QProcessEnvironment, QRectF, Qt, QTimer

from flagra.core import windows
from flagra.core.i18n import tr

MAX_SIDE = 2600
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
    return [[(text, QRectF(x / scale, y / scale, w / scale, h / scale)) for text, x, y, w, h in line]
            for line in json.loads(output)]


def read(pixmap, finished):
    scale = min(2.0, MAX_SIDE / max(pixmap.width(), pixmap.height()))
    image = pixmap.scaled(round(pixmap.width() * scale), round(pixmap.height() * scale),
                          Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    handle, name = tempfile.mkstemp(prefix="flagra-texto-", suffix=".png")
    os.close(handle)
    path = Path(name)
    image.save(str(path))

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
