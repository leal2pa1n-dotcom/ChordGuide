# Chord Guide 2.1 开发交接

## 当前交付

交付物为 `dist/` 下的单文件成品，部署时复制 `Chord Guide 2.pyscript` 到 FL Studio 用户数据目录的 `Settings/Piano roll scripts`（Windows / macOS 路径见 README）。开发过程只在空白样式预览并用 Esc 撤销，没有改动 FL 安装目录、用户工程或设备配置。

- dist/Chord Guide 2.pyscript 为单文件成品。源文件用 build.py 按下面的顺序拼接，发布时只需同步此文件到脚本目录。不要只改 dist。
- src/harmony.py 负责 9 种调式、12 个主音及等音写法，按调内三度叠置、字面和弦、斜线和弦、分段与休止进行解析。src/presets.py 有 18 条相对级数预设。
- src/timeline.py 按工程 PPQ、拍号、拍号标记和起始小节分配 tick。每格按边界独立四舍五入。中途变拍无法对齐时拒绝写入。guide_plan 是单八度，build_plan 是文字与原生底色。
- src/host.py 提供 createDialog / apply，先检查冲突、准备对象，再添加并回读。单八度用 mode 0 文字标记和同组静音音符，默认位于每段末尾 1/8 且最长半拍。音符编号为 12 × FL 八度 + 音级。整格模式供独立参考通道使用。默认跟随画笔色组，另可固定色组 1 或按和弦音分色。2.1 用静音、非零组号及从音高、位置、时长计算的 fcut、fres、release 识别本通道提示块。配套标记缺失或组号重映射时，至少需要同组两种匹配签名。2.0 仍按原标记组号、四色和旧签名识别。旧版组号变化时仅尝试匹配完整的标记和弦。编辑过或归属不明的音符可能保留。_legacy 仅处理早期测试版完整的七小节标记组合。
- 全八度模式用 mode 12，scale_helper 从 C 起 0 表示调内。原有调性标记在目标范围内则拒绝覆盖，结尾恢复之前的标记或项目音阶。无项目音阶时用 C 大调模拟白键底色，此时并非完全恢复未设调的状态，清除工具标记即可复原。原生标记不可限定八度。FL 菜单若开启音阶吸附，模式 12 会影响新音符输入。
- src/companion.html 内联由 Python 序列化的音阶、和弦与预设表，构建成 dist/Chord Guide 2.html。独立的 JS 解析器需做一致性测试。收藏使用浏览器 localStorage，复制传输的只有进行文本。preview.png 是离线页默认效果。

## 验证状态

- 早期探测脚本曾在 FL Studio 2026 空白 PAT 中验证能显示中文、创建 mode 12、切换每小节网格底色并直接显示自定义和弦名。不要再叠放一个 +1 tick 文本标记，会覆盖名称。tests/host_probe.py 只记录探测过程，勿安装。
- 最终单八度脚本通过 Python 模拟宿主验证。28 项测试含跨通道重建、重复生成、画笔色组、旧版识别、调式、输入、分拍、18 组预设、默认值、清理、冲突及写入失败回滚。离线 Chromium 通过四种窗口宽度、收藏读写、语法错误和 306 组 JS/Python 对比。尚未在真实交互窗口中确认最终版静音、撤销、跨通道幽灵显示及保存再打开。
- 下一步用空白 PAT 选 C 大调、三和弦、4536251，确认 7 个文本标记和 21 个静音块，首小节仅 FL 60/65/69。改成 A 自然小调 1564，换到 C4–B4 再生成，确认旧组消失。再验证整格提示、乐器通道 Alt+V、添加演奏音符、保存测试副本再打开后清除。观察组号是否重映射、release 等浮点值是否超过容差、清除后手工音符是否仍在。若提示“回读异常”，先用测试副本核对各属性，不能放宽为按颜色批量删除。
- FL 2025、macOS 未实测。参考 [Image-Line 脚本 API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/pianoroll_scripting_api.htm)、[Marker](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/marker/) 和 [Score](https://il-group.github.io/FL-Studio-API-Stubs/piano_roll_scripting/flpianoroll/score/)。

## 复现

在仓库根目录运行下列命令。前两项仅需 Python 3.11，最后一项是可选检查，用已安装的 Playwright 与本地 Chromium；若 Playwright 找不到浏览器，可把 chromium 可执行文件路径作为参数传入。

```powershell
python -B build.py
python -B -X utf8 -m unittest discover -s tests -v
python -B -X utf8 tests/check_page.py
```

在部署前比较 dist 和已安装脚本，确认没有被自行修改。替换后关闭并重新打开脚本面板。
