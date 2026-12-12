<h1 align="center">GlyphLoop</h1>
<p align="center">A silent ASCII screen saver for Windows, drawn one character at a time.</p>

<p align="center">
  <a href="https://github.com/achivednothing/GlyphLoop/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/achivednothing/GlyphLoop?style=flat-square&color=ffc174&label=download"></a>
  <a href="https://github.com/achivednothing/GlyphLoop/actions/workflows/windows.yml"><img alt="Windows build" src="https://github.com/achivednothing/GlyphLoop/actions/workflows/windows.yml/badge.svg?branch=main"></a>
  <a href="LICENSE"><img alt="Source code: MIT" src="https://img.shields.io/badge/code-MIT-a5edfd?style=flat-square"></a>
</p>

![Two gold hands reaching toward a rotating silver knot, drawn with ASCII characters on black](docs/preview.gif)

<p align="center">
  <strong><a href="https://github.com/achivednothing/GlyphLoop/releases/latest/download/GlyphLoop-windows-x64.zip">Download for Windows x64</a></strong> ·
  <a href="https://github.com/achivednothing/GlyphLoop/releases/latest/download/GlyphLoop-preview.mp4">Full-frame MP4</a> ·
  <a href="docs/FORMAT.md">How it works</a>
</p>

**Contact**, the first GlyphLoop piece, fits a ten-second film into a single `.scr` file. Two hands stay almost still as the knot turns between them. The background is pure black, including the gaps between letters. The animation above is cropped for the page.

The saver runs offline at **1920 × 1080 · 30 fps**. It needs no video player, font installation or background service. Windows starts it on demand and the process exits when you return.

## Try it

1. Download the [Windows x64 ZIP](https://github.com/achivednothing/GlyphLoop/releases/latest/download/GlyphLoop-windows-x64.zip) and extract it to a folder you want to keep.
2. Right-click `GlyphLoop.scr` and choose **Test**. On Windows 11, you may need **Show more options** first.
3. Move the mouse or press a key to exit. To use it when idle, right-click the file, choose **Install**, then select your wait time in **Screen Saver Settings** and click **Apply**.

To remove it, select a different saver or **None**, click **Apply**, then delete the extracted folder. The saver itself does not change your sign-in or power settings.

> A `.scr` file is a Windows executable. The release is unsigned. If you only want to watch, use the [silent MP4](https://github.com/achivednothing/GlyphLoop/releases/latest/download/GlyphLoop-preview.mp4). To check your ZIP, run `Get-FileHash .\GlyphLoop-windows-x64.zip -Algorithm SHA256` in PowerShell and compare the result with [SHA256SUMS.txt](https://github.com/achivednothing/GlyphLoop/releases/latest/download/SHA256SUMS.txt).

## Under the hood

The player draws a **320 × 120** grid from an atlas of **1,208** colored character tiles. After the first frame, only **1.9%** of the cells change on average. Storing those changes keeps the whole film at **1.23 MiB**. At native resolution, the image drifts vertically by one pixel at a time so the lettering does not sit on the same scanlines throughout playback.

| Switch | Behavior |
| --- | --- |
| `/s` | Play full screen. Use this in a desktop shortcut. |
| `/p <HWND>` | Draw inside the preview window supplied by Windows. |
| `/c` | Show the about dialog. |

See the [film layout and renderer notes](docs/FORMAT.md) for the byte format and the process behind the artwork.

## Build from source

Use Windows x64, Visual Studio 2022 or Build Tools with **Desktop development with C++** and a Windows SDK, CMake 3.24+, and Python 3.10+ for the tests. The film is included: the default build does not use FFmpeg, NumPy or the original footage.

```powershell
git clone https://github.com/achivednothing/GlyphLoop.git
cd GlyphLoop
cmake -S . -B build -A x64
cmake --build build --config Release
ctest --test-dir build -C Release --output-on-failure
```

The result is `build\Release\GlyphLoop.scr`. To try it from PowerShell, run `Start-Process .\build\Release\GlyphLoop.scr -ArgumentList '/s'`.

The default tests decode every frame and check that the compiled saver contains the correct film. For the optional Windows playback test, see [Contributing](CONTRIBUTING.md).

## License

[MIT](LICENSE) for the source code. The animation, previews, icon and branding are separate; see [the artwork notice](NOTICE.md).
