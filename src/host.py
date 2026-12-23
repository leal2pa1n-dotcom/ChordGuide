import flpianoroll as flp


def createDialog():
    f = flp.ScriptDialog("Chord Guide 2.1  |  单八度和弦标注",
                         "选择主音和调式，再填级数。每格一个和弦，方括号内均分。\r\n"
                         "4 5 3 6 2 5 1     /     Fmaj7 [Dm7 G7] C/E -")
    f.addInputText("和弦进行", "4 5 3 6 2 5 1", hint="手写模式生效。0 留空，- 延长，[2 5] 同一小节")
    f.addInputCombo("主音", KEYS, 0)
    f.addInputCombo("调式", MODE_NAMES, 0)
    f.addInputCombo("FL 八度", ["C%d - B%d" % (n, n) for n in range(1, 10)], 4)
    f.addInputCombo("级数和弦", ["三和弦", "七和弦"], 0)
    f.addInputCombo("来源", ["手写进行"] + [x[0] for x in PRESETS], 0, hint="选预设后，上方手写框暂时不参与计算")
    f.addInputText("起始小节", "1", hint="相对当前样式，从 1 开始")
    f.addInputCombo("每格时长", ["1 小节", "半小节", "1/4 小节", "2 小节", "4 小节"], 0)
    f.addInputCombo("标注方式", ["单八度 · 尾端静音提示", "单八度 · 整格静音提示", "仅文字和音名", "清除本工具标注", "原生底色 · 全八度"], 0)
    f.addInputCombo("提示块颜色", ["跟随画笔", "固定色组 1", "按和弦音分色（旧版）"], 0,
                    hint="只影响新生成的静音块，不改变已写的音符或画笔")
    return f


def _read(score):
    rows, changes = [], []
    for i in range(score.markerCount):
        m = score.getMarker(i)
        if m.mode == 8:
            changes.append((m.time, m.tsnum, m.tsden))
        root = int(getattr(m, "scale_root", 0)) if m.mode == 12 else 0
        helper = str(getattr(m, "scale_helper", "") or "") if m.mode == 12 else ""
        rows.append((m.time, m.mode, m.name or "", root, helper))
    return rows, changes


def _make(row):
    t, mode, name, root, mask = row
    m = flp.Marker()
    m.time = t
    m.mode = mode
    if mode == 12:
        try:
            m.scale_root = root
            m.scale_helper = mask
            if m.scale_root != root or m.scale_helper.replace(" ", "") != mask:
                raise ValueError()
        except Exception:
            raise ValueError("当前 FL 无法写入音阶，请选仅文字和音名")
    m.name = name
    return m


def _swap(score, rows, plan, legacy=()):
    old = [r for r in rows if _owned(r) or r in legacy]
    if sorted(old) == sorted(plan):
        return
    # Build both sets before mutating FL, including backups for rollback.
    backup = [_make(r) for r in old]
    new = [_make(r) for r in plan]
    try:
        for i in reversed(range(len(rows))):
            if _owned(rows[i]) or rows[i] in legacy:
                score.deleteMarker(i)
        for marker in new:
            score.addMarker(marker)
        actual, _ = _read(score)
        if sorted(actual) != sorted([r for r in rows if r not in old] + plan):
            raise RuntimeError("标记回读与预期不符")
    except Exception as error:
        current, _ = _read(score)
        for i in reversed(range(len(current))):
            if _owned(current[i]) or current[i] in legacy:
                score.deleteMarker(i)
        for marker in backup:
            score.addMarker(marker)
        raise RuntimeError("写入未完成，请按 Esc 取消。%s" % error)


def _legacy(rows, ppq):
    # Only the exact complete 7-bar probe, if accepted during development.
    result = set()
    for suffix, mode, delta in ((" [CG2S]", 12, 0), (" [CG2]", 0, 1), (" [CG2]", 0, 0)):
        keys = {(i * ppq * 4 + delta, mode, name + suffix)
                for i, name in enumerate("F G Em Am Dm G C".split())}
        matches = [r for r in rows if r[:3] in keys]
        if {r[:3] for r in matches} == keys:
            result.update(matches)
    return result


def _guide_color(score, choice):
    if choice == 2:
        return None  # Color by chord role.
    if choice == 0:
        try:
            color = int(score.getDefaultNoteProperties().color)
            if 0 <= color <= 15:
                return color
        except (AttributeError, TypeError, ValueError, RuntimeError):
            pass
    return 0


def _free_group(score, rows):
    # Pattern markers can outlive their notes, or belong to another channel.
    used = {_guide_group(r) for r in rows}
    used.update(score.getNote(i).group for i in range(score.noteCount))
    hint = int(score.getNextFreeGroupIndex())
    if 1 <= hint <= 65535 and hint not in used:
        return hint
    for group in range(1, 65536):
        if group not in used:
            return group
    raise ValueError("没有可用的音符组")


def _stamp(n):
    # FL can renumber groups. Bind the muted note's signature to its position,
    # pitch and duration instead of its MIDI channel. Use quantization-safe steps.
    return (0.3125, (16 + 4 * (n.number % 24)) / 128,
            (4 + 4 * ((7 * n.time + 11 * n.length + n.number) % 31)) / 128)


def _guide_note(spec):
    note = flp.Note()
    note.time, note.number, note.length, note.color, note.group = spec
    note.muted, note.selected = True, False
    note.fcut, note.fres, note.release = _stamp(note)
    if not note.muted or note.group != spec[-1]:
        raise ValueError("宿主未接受静音或分组，请改用仅文字")
    return note


def _signed(n, stamp):
    return (abs(n.fcut - stamp[0]) < 0.012 and abs(n.fres - stamp[1]) < 0.012
            and abs(n.release - stamp[2]) < 0.012)


def _legacy_chords(rows):
    # 2.0 stamps were constant. When a group was renumbered, require an
    # entire chord matching the pitch labels of its own time marker.
    labels = {}
    for row in rows:
        if not _guide_group(row):
            continue
        label = row[2].rsplit("  [CG2#", 1)[0]
        _, sep, tones = label.partition("  /  ")
        if not sep:
            continue
        try:
            pitches = {12 * int(t[-1]) + _cg_note(t[:-1])[1] for t in tones.split()}
        except (ValueError, IndexError):
            continue
        if len(pitches) >= 2:
            labels[row[0]] = pitches
    return labels


def _old_notes(score, rows):
    groups = {_guide_group(r) for r in rows if _guide_group(r)}
    found, detached, legacy = [], {}, {}
    for i in range(score.noteCount):
        n = score.getNote(i)
        if not n.muted or not n.group:
            continue
        if groups and n.color in (12, 13, 14, 15) and _signed(n, (0.25, 0.75, 0.125)):
            if n.group in groups:
                found.append(i)
            else:
                legacy.setdefault((n.group, n.time, n.length), []).append(i)
        elif _signed(n, _stamp(n)):
            if n.group in groups:
                found.append(i)
            else:
                detached.setdefault(n.group, []).append(i)
    # A single unlinked note is ambiguous. Require independent signatures in
    # the same group before recovering guides with missing or replaced markers.
    for indices in detached.values():
        if len({_stamp(score.getNote(i)) for i in indices}) >= 2:
            found.extend(indices)
    if legacy and not found:
        labels = _legacy_chords(rows)
        ticks = sorted(labels)
        cursor = -1
        for (_, tick, length), indices in sorted(legacy.items(), key=lambda item: item[0][1]):
            while cursor + 1 < len(ticks) and ticks[cursor + 1] <= tick:
                cursor += 1
            if cursor < 0 or (cursor + 1 < len(ticks) and tick + length > ticks[cursor + 1]):
                continue
            if {score.getNote(i).number for i in indices} == labels[ticks[cursor]]:
                found.extend(indices)
    return sorted(found)


def _commit(score, rows, legacy, plan, specs):
    # Snapshot first. Never identify the old notes after inserting replacements.
    old = [(i, score.getNote(i).clone()) for i in _old_notes(score, rows)]
    unchanged_count = score.noteCount - len(old)
    new_groups = {s[4] for s in specs}
    new = [_guide_note(s) for s in specs]
    removed = []
    try:
        for i, n in reversed(old):
            score.deleteNote(i)
            removed.append(n)
        for n in new:
            score.addNote(n)
        fresh = []
        for i in range(score.noteCount):
            n = score.getNote(i)
            if n.group in new_groups and n.muted and _signed(n, _stamp(n)):
                fresh.append((n.time, n.number, n.length, n.color, n.group))
        if score.noteCount != unchanged_count + len(new) or sorted(fresh) != sorted(specs):
            raise RuntimeError("静音提示回读异常")
        _swap(score, rows, plan, legacy)
    except Exception:
        for i in reversed(range(score.noteCount)):
            if score.getNote(i).group in new_groups:
                score.deleteNote(i)
        for n in removed:
            score.addNote(n)
        raise
    return len(removed)


def _preview(bars):
    parts = []
    for bar in bars[:14]:
        labels = [(e["name"] if isinstance(e, dict) else e or "0") for e in bar]
        parts.append(" ".join(labels) if len(labels) == 1 else "[" + " ".join(labels) + "]")
    line = "  |  ".join(parts)
    return line[:72] + (" ..." if len(line) > 72 or len(bars) > 14 else "")


def apply(form):
    try:
        score = flp.score
        get = form.getInputValue
        rows, changes = _read(score)
        legacy = _legacy(rows, score.PPQ)
        existing = [r for r in rows if not _owned(r) and r not in legacy]
        count = len(rows) - len(existing)
        display = int(get("标注方式"))
        # A one-off clear must not become the next invocation's default.
        if hasattr(form, "restoreFormValues"):
            form.restoreFormValues = display != 3
        if display == 3:
            removed = _commit(score, rows, legacy, [], [])
            form.setText("清除预览：%d 条标记，当前通道 %d 个提示块。\r\n"
                         "保留演奏音符，其他通道的提示块不变。\r\n"
                         "要重新生成，请选单八度模式。" % (count, removed))
            return
        key = KEYS[int(get("主音"))]
        mode = int(get("调式"))
        source = int(get("来源"))
        seq = PRESETS[source-1][1] if source else str(get("和弦进行"))
        bars = parse_progression(seq, key, mode, int(get("级数和弦")) == 1)
        start = str(get("起始小节")).strip()
        if not start.isdecimal() or len(start) > 4:
            raise ValueError("起始小节请输入正整数，如 1")
        args = (bars, score.PPQ, score.tsnum, score.tsden, changes, int(start), int(get("每格时长")))
        notes = []
        if display in (0, 1):
            group = _free_group(score, rows)
            color = _guide_color(score, int(get("提示块颜色")))
            octave = 1 + int(get("FL 八度"))
            plan, notes = guide_plan(*args, existing, octave, display == 1, group, color)
        else:
            base = (int(getattr(score, "snap_root_note", 0)), getattr(score, "snap_scale_helper", ""))
            plan = build_plan(*args, 2 if display == 2 else 0, existing, base)
        removed = _commit(score, rows, legacy, plan, notes)
        desc = "%s %s   /   %s   /   %d 格   /   第 %s 小节起" % (
            key, MODE_NAMES[mode], "预设" if source else "手写", len(bars), start)
        if notes:
            palette = "和弦分色" if color is None else "色组 %d" % (color + 1)
            foot = "本通道 C%d–B%d · %s · 生成 %d 块，替换 %d 块" % (
                octave, octave, palette, len(notes), removed)
        else:
            foot = "只写标记，移除本通道 %d 个旧提示块。生成音块请选单八度。" % removed
        form.setText(desc + "\r\n" + _preview(bars) + "\r\n" + foot)
    except ValueError as error:
        form.setText("请检查输入\r\n" + str(error)[:110] + "\r\n修改后重新预览，或按 Esc 取消。")
    except Exception as error:
        form.setText("请按 Esc 取消\r\n" + str(error)[:120])
