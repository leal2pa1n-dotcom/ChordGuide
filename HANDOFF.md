# Chord Guide 2.0 开发交接

## 当前交付

已部署到本机「文档 → Image-Line → FL Studio → Settings → Piano roll scripts → Chord Guide 2.pyscript」。最近使用的宿主为 FL Studio 2026 26.2.2.5885 中文版。工作目录是桌面 GPTAREA 下的 ChordGuide。没有改动 FL 安装目录、用户工程或设备配置。开发时在空白样式预览过初版，用 Esc 撤销。用户接管后未继续操作 FL 窗口。

- dist/Chord Guide 2.pyscript 为单文件成品。源文件用 build.py 按下面的顺序拼接，发布时只需同步此文件到脚本目录。不要只改 dist。
- src/harmony.py 负责 9 种调式、12 个主音及等音写法，按调内三度叠置、字面和弦、斜线和弦、分段与休止进行解析。src/presets.py 有 18 条相对级数预设。
- src/timeline.py 按工程 PPQ、拍号、拍号标记和起始小节分配 tick。每格按边界独立四舍五入。中途变拍无法对齐时拒绝写入。guide_plan 是单八度，build_plan 是文字与原生底色。
- src/host.py 提供 createDialog / apply，先检查冲突、准备对象，再添加并回读。单八度用 mode 0 文字标记和同组静音音符，默认位于每段末尾 1/8 且最长半拍。音符编号为 12 × FL 八度 + 音级。整格模式供独立参考通道使用。文字标记里的 [CG2#组号] 配合音符组、静音、颜色 12–15、fcut、fres、release 判断归属。若标记和音符失去对应，优先保留用户内容。分组被修改的手工副本可能无法自动清理。_legacy 仅处理早期测试版完整的七小节标记组合。
- 全八度模式用 mode 12，scale_helper 从 C 起 0 表示调内。原有调性标记在目标范围内则拒绝覆盖，结尾恢复之前的标记或项目音阶。无项目音阶时用 C 大调模拟白键底色，此时并非完全恢复未设调的状态，清除工具标记即可复原。原生标记不可限定八度。FL 菜单若开启音阶吸附，模式 12 会影响新音符输入。
- src/companion.html 内联由 Python 序列化的音阶、和弦与预设表，构建成 dist/Chord Guide 2.html。独立的 JS 解析器需做一致性测试。收藏使用浏览器 localStorage，复制传输的只有进行文本。preview.png 是离线页默认效果。

## 验证状态

- 已在该机 FL 2026 空白 PAT 验证早期探测脚本能显示中文、创建 mode 12、切换每小节网格底色并直接显示自定义和弦名。不要再叠放一个 +1 tick 文本标记，会覆盖名称。tests/host_probe.py 只记录探测过程，勿安装。
- 最终单八度脚本通过 Python 模拟宿主验证。18 项测试含调式、输入、分拍、18 组预设、默认值、清理、冲突及写入失败回滚。离线 Chromium 通过四种窗口宽度、收藏读写、语法错误和 306 组 JS/Python 对比。没有在用户接管后的真实窗口确认最终版静音、撤销、跨通道幽灵显示及保存再打开。
- 下一步用空白 PAT 选 C 大调、三和弦、4536251，确认 7 个文本标记和 21 个静音块，首小节仅 FL 60/65/69。改成 A 自然小调 1564，换到 C4–B4 再生成，确认旧组消失。再验证整格提示、乐器通道 Alt+V、添加演奏音符、保存测试副本再打开后清除。观察组号是否重映射、release 等浮点值是否超过容差、清除后手工音符是否仍在。若提示“回读异常”，先用测试副本核对各属性，不能放宽为按颜色批量删除。
- FL 2025、macOS 未实测。参考 [Image-Line 脚本 API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/pianoroll_scripting_api.htm)、[Marker](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/marker/) 和 [Score](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/score/)。

## 复现

在 ChordGuide 目录运行下列命令。前两项仅需 Python 3.11，最后一项用已安装的 Playwright 与本机 Chromium。若版本不匹配，可像下面这样传可执行文件路径。

```powershell
python -B build.py
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 tests/check_page.py "$HOME\AppData\Local\ms-playwright\chromium_headless_shell-1234\chrome-headless-shell-win64\chrome-headless-shell.exe"
```

在部署前比较 dist 和已安装脚本，确认用户没有自行修改。替换后关闭并重新打开脚本面板。
