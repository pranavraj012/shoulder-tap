# Install it by hand

The [normal way](../README.md#install) is easier. This page is for adding the voices yourself, or doing without uv.

## Add the voices yourself

Install [as usual](../README.md#install), but instead of `tap setup`, put these two files in `%LOCALAPPDATA%\shoulder-tap\models`:

- [kokoro-v1.0.onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx) (326 MB)
- [voices-v1.0.bin](https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin) (28 MB)

Use your browser, or PowerShell:

```powershell
$models = "$env:LOCALAPPDATA\shoulder-tap\models"
$from = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
mkdir $models -Force
curl.exe -L "$from/kokoro-v1.0.onnx" -o "$models\kokoro-v1.0.onnx"
curl.exe -L "$from/voices-v1.0.bin" -o "$models\voices-v1.0.bin"
```

To check them, run `Get-FileHash "$models\*"`. You should see:

```
7D5DF8ECF7D4B1878015A32686053FD0EEBE2BC377234608764CC0EF3636A6C5  kokoro-v1.0.onnx
BCA610B8308E8D99F32E6FE4197E7EC01679264EFED0CAC9140FE9C29F1FBF7D  voices-v1.0.bin
```

That's all: run `tap start`. It begins with recaps only, so add `tap needs on` and `tap done on` if you want them. `tap help` lists the rest.

## Skip uv

With [Python](https://www.python.org/downloads/) 3.12 or 3.13 already installed:

```powershell
py -3.13 -m venv "$env:LOCALAPPDATA\shoulder-tap-app"
& "$env:LOCALAPPDATA\shoulder-tap-app\Scripts\python.exe" -m pip install "https://github.com/pranavraj012/shoulder-tap/archive/refs/heads/main.zip"
Set-Alias tap "$env:LOCALAPPDATA\shoulder-tap-app\Scripts\tap.exe"
```

The last line only lasts until you close PowerShell. To use `tap` everywhere, Claude Code included, add `%LOCALAPPDATA%\shoulder-tap-app\Scripts` to your PATH. `tap update` needs uv, so to update, run the `pip` line again with `--force-reinstall --no-deps` at the end. To remove it, run `tap uninstall`, then delete the `shoulder-tap-app` folder.
