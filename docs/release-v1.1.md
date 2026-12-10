# v1.1

Windows screen recorder with region selection, system audio and a global hotkey.
Windows 螢幕錄影工具:框選區域、錄製系統聲音、全域快捷鍵。

## What's new / 更新內容

### English

- **Fast startup**: the app now ships as a portable folder plus a Windows installer - the main window appears in about 2.5 s (the old single-file exe took about 12.6 s because it unpacked itself on every launch).
- **Global recording hotkey**: press **Ctrl+Alt+R** anywhere to start recording instantly (even when the app is in the background); press it again to stop. The combination can be changed with the `hotkey` setting.
- **Region selection reaches the exact screen edges** (top, right, bottom, left) - no more 1-2 px gap.
- **Recording outline**: the green dashed frame stays flush with the region even at screen edges and is excluded from the capture, so it never appears in the video.
- **Compact floating control bar**: about half the previous size, placed next to the recorded region whenever possible, with a bigger stop button.
- **Smaller recordings at similar quality** (about 43% smaller on a busy sample): x264 preset `fast`, CRF 22 without the streaming-only `zerolatency` tune. Quality can be tuned with the `crf` setting (18-28 recommended).
- **Installer**: per-user install, Start Menu shortcuts, uninstaller; the installer language follows the system (Traditional Chinese on Chinese Windows, English everywhere else).

Requires Windows 10/11 (x64).

### 繁體中文

- **啟動大幅加快**:改為資料夾版並提供 Windows 安裝檔,主視窗約 2.5 秒出現(舊的單檔 exe 每次啟動都要解壓縮,約 12.6 秒)。
- **全域錄影快捷鍵**:在任何地方按 **Ctrl+Alt+R** 立即開始錄影(程式在背景也有效),再按一次停止。可用 `hotkey` 設定更改組合。
- **框選可精準貼齊螢幕四邊**(上、右、下、左),不再差 1-2 像素。
- **錄影範圍框**:綠色虛線框即使貼齊螢幕邊緣也會正確顯示,且被排除於擷取畫面之外,永遠不會錄進影片。
- **浮動控制列縮小**:約原本的一半大小、盡量放在錄影區旁邊,停止鈕加大。
- **錄影檔案更小、畫質相近**(熱鬧片段實測約 -43%):x264 `fast`、CRF 22,移除只適合串流的 `zerolatency`。可用 `crf` 設定調整(建議 18-28)。
- **安裝檔**:安裝於使用者目錄、開始功能表捷徑、解除安裝程式;安裝介面語言依系統環境(中文 Windows 顯示繁體中文,其餘一律英文)。

系統需求:Windows 10/11(x64)。

## Downloads / 下載

| File | Description |
|---|---|
| `ScreenRecorderSetup-1.1.exe` | Installer / 安裝檔(建議) |
| `ScreenRecorder-portable-1.1.zip` | Portable folder, unzip and run `ScreenRecorder.exe` / 免安裝版 |

Settings are stored in `%APPDATA%\ScreenRecorder\config.json` and are kept when upgrading.
設定檔位於 `%APPDATA%\ScreenRecorder\config.json`,升級時會保留。
