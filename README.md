# Chord Guide 2.1

FL Studio 钢琴卷帘（Piano roll）和弦标注脚本 + 离线彩色预览页。
FL Studio Piano Roll chord annotation script + offline color preview page.

[简体中文](#简体中文) | [English](#english) | [下载 / Download](https://github.com/leal2pa1n-dotcom/ChordGuide/raw/refs/heads/main/ChordGuide-2.1.zip)

---

## 简体中文

### 这是什么

Chord Guide 2.1 是一个 FL Studio 钢琴卷帘脚本（`.pyscript`）。它按你输入的级数或和弦进行，在当前样式（PAT）里标出和弦的音名和位置，方便你在钢琴卷帘里写和弦。附带一个可离线使用的网页，用来彩色预览进行和收藏。

### 安装（Windows / macOS）

1. 下载 [ChordGuide-2.1.zip](https://github.com/leal2pa1n-dotcom/ChordGuide/raw/refs/heads/main/ChordGuide-2.1.zip) 并解压（或直接下载 `dist/Chord Guide 2.pyscript`）。
2. 把 `Chord Guide 2.pyscript` 复制到 FL Studio 用户数据目录下的 `Settings/Piano roll scripts`：
   - **Windows**：`文档\Image-Line\FL Studio\Settings\Piano roll scripts`（通常是 `C:\Users\<用户名>\Documents\...`；若「文档」由 OneDrive 接管，则在 `OneDrive\文档` 下）
   - **macOS**：`~/Documents/Image-Line/FL Studio/Settings/Piano roll scripts`
   - 如果你在 FL Studio 设置里改过 User data folder，以该目录下的 `Settings/Piano roll scripts` 为准。
3. 重启 FL Studio，或在钢琴卷帘里重新打开脚本菜单。无需额外 Python、VST 扫描或网络。
4. 用任意现代浏览器打开 `dist/Chord Guide 2.html` 即可离线使用彩色预览页（Windows / macOS 均可）。
5. 卸载：先在相关工程中按需清除标注，再移走该脚本。

**兼容性**：FL Studio 2026 的空白样式下验证过早期探测脚本（中文显示、原生标记等）；最终版单八度脚本通过 Python 模拟宿主与离线页面测试，尚未在真实交互窗口中完整确认。FL Studio 2025 与 macOS 尚未实测。

### 使用

按 F7 打开钢琴卷帘，点左上角扳手，在右侧脚本列表中选择 **Chord Guide 2**。重开面板后应能看到「FL 八度」。

#### 两种点音方式

1. **直接在乐器里点**。选择「单八度 · 尾端静音提示」。每个和弦的末尾会有一小段静音音符，开头留给你落笔。先看 Preview，点 Accept 确认，Esc 取消。延长自己的音符时要注意末尾的提示块。
2. **整小节对照**。在同一个样式（PAT）里选一个单独的空通道，打开脚本，选「单八度 · 整格静音提示」并确认。回到你的乐器通道，在钢琴卷帘菜单中确认 Ghost channels（幽灵通道，Alt+V）已开启。不要打开可编辑幽灵音符。用这个方法，乐器卷帘里的音符可以任意拉长。提示通道不要取消静音音符的静音状态。

默认 C5–B5 共 12 个键，中央 C 是 FL C5。一个和弦的每个音级只标一次。如 F 大三和弦标 C5、F5、A5。八度范围固定，低音和转位由你决定。FL 自己的音阶底色若仍跨八度显示，可在卷帘的音阶菜单里关闭底色。关闭 Snap to scale 可自由输入经过音。

#### 随时换进行

把「来源」选成「手写进行」，输入下表任意一行。输入后切出文本框，必要时点 Regenerate。选风格预设后，预设优先于手写框。预设名里的调式或七和弦只是建议，需自己选择。

| 输入 | 选 C 大调、三和弦、每格 1 小节时的结果 |
|---|---|
| `4 5 3 6 2 5 1` 或 `4536251` | F、G、Em、Am、Dm、G、C |
| `1564` | C、G、Am、F |
| `6415` | Am、F、C、G |
| `[2 5] 1 - 0` | Dm 与 G 平分第一小节，C 持续两小节，第四小节留空 |
| `Fmaj7 G7 Em7 Am7 Dm7 G7 Cmaj7` | 直接指定和弦，切调不改变这些音名 |
| `4:maj7 5:7 3:m7 6:m9` | 级数随调性改变，冒号指定类型。单写 57 会拆成两个级数 |
| `Csus2 Dsus4 Cadd9 Bdim C/E` | 挂留、加音、减和弦与指定低音。斜线低音也会标出 |

起始小节从当前样式的第 1 小节算。每格可改为 1/4、1/2、1、2、4 小节。方括号把一格均分，单独的 - 延长前一格，0 留空。切到七和弦只会影响未指定类型的级数。

#### 修改与清除

在同一个 PAT 中再次打开脚本，选择「单八度」模式并确认，即可替换当前通道可识别的旧提示块。即使原提示块已删光，仍可重新生成。取消静音的音符会保留。预览显示本次生成和替换的数量。若只想清理，请选「标注方式 → 清除本工具标注」。时间标记由 PAT 共用，其他通道上的静音块需要回到相应通道更新或清理。

「提示块颜色」默认跟随钢琴卷帘画笔，也可固定为色组 1 或沿用 2.0 的和弦分色。FL 的色组同时对应 MIDI 通道，脚本不会重涂已有演奏音符。静音和幽灵显示仍可能使颜色看起来偏暗。

若有选区，先在钢琴卷帘按 Ctrl+D 取消选择，再打开脚本。手动改过的提示块可能无法自动识别。请保留标记末尾的 `[CG2#组号]`。预览有误时按 Esc 取消。

单八度提示使用真实的静音音符，会影响样式长度、框选和部分导出操作。建议使用单独的提示通道，最终导出前清除。若完全不想写入音符，可选「仅文字和音名」或「原生底色 · 全八度」。后者依赖 FL 的音阶设置，在所有八度重复高亮，并可能影响开启了音阶吸附的输入。FL 原生底色无法逐音自定义颜色。

#### 彩色预览与收藏

打开 `dist/Chord Guide 2.html` 即可离线使用。收藏保存在同一浏览器的本地存储中，移动文件或清空浏览器数据后可能无法访问。点「复制进行」后，在 FL 选择相同主音、调式、八度和三或七和弦，来源切回手写，粘贴进行。预览页不会控制 FL。

### 开发与复现

在仓库根目录运行下列命令。前两项仅需 Python 3.11；最后一项是可选的离线页面检查，需要已安装 Playwright 与本地 Chromium。

```powershell
python -B build.py
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 tests/check_page.py
```

macOS / Linux 下把 `python` 换成 `python3`。若 Playwright 找不到浏览器，可把 Chromium（或 chrome-headless-shell）可执行文件路径作为参数传给 `tests/check_page.py`。注意该脚本会同步更新 `preview.png`。

### 目录结构

- `dist/` — 构建成品：`Chord Guide 2.pyscript`（FL 脚本）、`Chord Guide 2.html`（离线预览页）
- `src/` — 源码：`harmony.py`、`presets.py`、`timeline.py`、`host.py`、`companion.html`
- `tests/` — 单元测试、宿主探测脚本与离线页面检查
- `build.py` — 按顺序拼接 `src/` 生成 `dist/`
- `HANDOFF.md` — 开发交接笔记（中文）
- `ChordGuide-2.1.zip` — 发布包（源码 + 成品 + 文档）
- `LICENSE` — MIT 许可证

### 参考

- [Image-Line 钢琴卷帘脚本 API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/pianoroll_scripting_api.htm)
- [Marker API Stubs](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/marker/)
- [Score API Stubs](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/score/)

### 许可证

[MIT](LICENSE) © 2026 leal2pa1n-dotcom

---

## English

### What it is

Chord Guide 2.1 is an FL Studio Piano Roll script (`.pyscript`). Based on the Roman-numeral progression or chord names you enter, it marks chord tones and positions in the current pattern so you can write chords in the piano roll. It also includes an offline web page for previewing progressions in color and saving favorites.

### Installation (Windows / macOS)

1. Download [ChordGuide-2.1.zip](https://github.com/leal2pa1n-dotcom/ChordGuide/raw/refs/heads/main/ChordGuide-2.1.zip) and extract it (or grab `dist/Chord Guide 2.pyscript` directly).
2. Copy `Chord Guide 2.pyscript` into `Settings/Piano roll scripts` inside FL Studio's user data folder:
   - **Windows**: `Documents\Image-Line\FL Studio\Settings\Piano roll scripts` (usually `C:\Users\<you>\Documents\...`; if OneDrive manages Documents, look under `OneDrive\Documents`)
   - **macOS**: `~/Documents/Image-Line/FL Studio/Settings/Piano roll scripts`
   - If you changed the User data folder in FL Studio's settings, use `Settings/Piano roll scripts` under that folder instead.
3. Restart FL Studio, or reopen the Scripts menu in the Piano Roll. No extra Python, VST scan, or network connection is needed.
4. Open `dist/Chord Guide 2.html` in any modern browser to use the offline color preview page (works on both Windows and macOS).
5. Uninstall: clear annotations in the relevant projects as needed, then remove the script file.

**Compatibility**: an early probe script was verified in FL Studio 2026 on a blank pattern (Chinese text display, native markers, etc.); the final single-octave script is covered by a Python simulated-host test suite and offline page tests, but has not yet been confirmed end-to-end in a real interactive window. FL Studio 2025 and macOS have not been tested yet.

### Usage

Press F7 to open the Piano Roll, click the wrench icon at the top left, and pick **Chord Guide 2** from the script list on the right. Reopening the panel should show "FL 八度" (FL octave).

#### Two ways to place notes

1. **Directly in the instrument.** Choose 单八度 · 尾端静音提示 ("Single octave · end mute markers"). Every chord gets a short silent marker note at its end, leaving the start free for your own notes. Check Preview, click Accept to confirm, press Esc to cancel. When extending your own notes, watch out for the trailing marker blocks.
2. **Whole-bar reference.** In the same pattern (PAT), pick a separate empty channel, open the script, choose 单八度 · 整格静音提示 ("Single octave · full-cell mute markers") and confirm. Go back to your instrument channel and make sure Ghost channels (Alt+V) is enabled in the Piano Roll menu. Do not enable editable ghost notes. With this method, notes on the instrument's piano roll can be extended freely. Do not unmute the marker channel's muted notes.

The default range is C5–B5 (12 keys); middle C is FL's C5. Each degree of a chord is marked only once — for example, F major marks C5, F5, A5. The octave range is fixed; bass and inversions are up to you. If FL's own scale highlighting still spans octaves, turn the highlighting off in the Piano Roll's scale menu. Turning off Snap to scale lets you enter passing tones freely.

#### Changing the progression at any time

Set 来源 (Source) to 手写进行 (Manual progression) and type any row of the table below. Click outside the text box after typing, and press Regenerate if needed. A style preset takes precedence over the manual box. Modal or seventh-chord suggestions in preset names are only hints — you choose.

| Input | Result with C major, triads, 1 bar per cell |
|---|---|
| `4 5 3 6 2 5 1` or `4536251` | F, G, Em, Am, Dm, G, C |
| `1564` | C, G, Am, F |
| `6415` | Am, F, C, G |
| `[2 5] 1 - 0` | Dm and G split bar 1, C lasts two bars, bar 4 empty |
| `Fmaj7 G7 Em7 Am7 Dm7 G7 Cmaj7` | Literal chords; changing key does not change these note names |
| `4:maj7 5:7 3:m7 6:m9` | Degrees follow the key; a colon specifies the chord type. Writing `57` alone splits into two degrees |
| `Csus2 Dsus4 Cadd9 Bdim C/E` | Suspensions, added tones, diminished chords and slash bass. Slash bass is marked too |

The starting bar is counted from bar 1 of the current pattern. Each cell can be set to 1/4, 1/2, 1, 2, or 4 bars. Square brackets split a cell evenly; a lone `-` extends the previous cell; `0` leaves it empty. Switching to seventh chords only affects degrees without an explicit type.

#### Editing and clearing

Reopen the script in the same pattern and select a single-octave mode to replace recognized guides on the current channel. You can rebuild after deleting all guide notes. Unmuted notes are preserved. The preview shows how many notes will be added and replaced. Choose 标注方式 → 清除本工具标注 to clear. Time markers are shared across the pattern. Update or clear muted notes on each respective channel.

提示块颜色 follows the current draw color by default. Alternatively, use color group 1 or the four chord-role colors from 2.0. FL color groups also represent MIDI channels, so the script leaves existing performance notes alone. Muted or ghost notes may still appear dimmer.

Clear active selections with Ctrl+D in the Piano Roll before reopening the script. Edited guide notes may no longer be recognized. Keep the trailing `[CG2#number]` marker tag. Press Esc to cancel an incorrect preview.

Single-octave markers are real muted notes and affect pattern length, box selection and some export operations. Using a dedicated marker channel is recommended; clear markers before final export. If you don't want any notes written at all, choose 仅文字和音名 ("Text and note names only") or 原生底色 · 全八度 ("Native color · all octaves"). The latter relies on FL's scale settings, highlights in every octave, and may affect input when Snap to scale is on. Native FL colors cannot be customized per note.

#### Color preview and favorites

Open `dist/Chord Guide 2.html` for offline use. Favorites are stored in the same browser's local storage; moving the file or clearing browser data may make them inaccessible. After clicking 复制进行 (Copy progression), select the same tonic, mode, octave and triad/seventh chord in FL, switch the source back to 手写 (Manual), and paste the progression. The preview page does not control FL Studio.

### Development and testing

Run these from the repository root. The first two need only Python 3.11; the last is an optional offline page check that requires Playwright with a local Chromium installed.

```powershell
python -B build.py
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 tests/check_page.py
```

On macOS/Linux use `python3` instead of `python`. If Playwright cannot find a browser, pass the path to the Chromium (or chrome-headless-shell) executable as the argument to `tests/check_page.py`. Note that this script also regenerates `preview.png`.

### Repository layout

- `dist/` — built artifacts: `Chord Guide 2.pyscript` (FL script) and `Chord Guide 2.html` (offline preview page)
- `src/` — source: `harmony.py`, `presets.py`, `timeline.py`, `host.py`, `companion.html`
- `tests/` — unit tests, host probe and offline page check
- `build.py` — concatenates `src/` into `dist/`
- `HANDOFF.md` — developer handoff notes (Chinese)
- `ChordGuide-2.1.zip` — release package (source + artifacts + docs)
- `LICENSE` — MIT license

### References

- [Image-Line Piano Roll Scripting API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/pianoroll_scripting_api.htm)
- [Marker API Stubs](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/marker/)
- [Score API Stubs](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/score/)

### License

[MIT](LICENSE) © 2026 leal2pa1n-dotcom
