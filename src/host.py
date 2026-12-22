import flpianoroll as flp


def createDialog():
    f = flp.ScriptDialog("Chord Guide 2.0  |  单八度和弦标注",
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


def _guide_note(spec):
    note = flp.Note()
    note.time, note.number, note.length, note.color, note.group = spec
    note.muted, note.selected = True, False
    # Binary fractions survive the host's 7/8-bit quantization.
    note.fcut, note.fres, note.release = 0.25, 0.75, 0.125
    if not note.muted or note.group != spec[-1]:
        raise ValueError("宿主未接受静音或分组，请改用仅文字")
    return note


def _matches(n, groups):
    return (n.group in groups and n.muted and n.color in (12, 13, 14, 15)
            and abs(n.fcut - 0.25) < 0.012 and abs(n.fres - 0.75) < 0.012
            and abs(n.release - 0.125) < 0.012)


def _commit(score, rows, legacy, plan, specs):
    groups = {_guide_group(r) for r in rows if _guide_group(r)}
    if not specs and not groups:
        _swap(score, rows, plan, legacy)
        return
    unchanged_count = score.noteCount
    found = False
    new_groups = {s[4] for s in specs}
    for index in range(score.noteCount):
        n = score.getNote(index)
        if n.group in new_groups:
            raise ValueError("该分组已被使用，已保留原内容")
        if _matches(n, groups):
            found = True
    if groups and not found:
        raise ValueError("未在此通道找到配套提示块。请切回创建标注的通道，或撤销手动改动")
    new = [_guide_note(s) for s in specs]
    removed = []
    # Add and check all new notes first. A group returned by FL is unused.
    try:
        for n in new:
            score.addNote(n)
        fresh = [i for i in range(score.noteCount) if score.getNote(i).group in new_groups]
        if (score.noteCount != unchanged_count + len(new) or len(fresh) != len(new)
                or not all(_matches(score.getNote(i), new_groups) for i in fresh)):
            raise RuntimeError("静音提示回读异常")
        # FL can reorder notes after insertion. Re-query indices before deletion.
        old = [(i, score.getNote(i).clone()) for i in range(score.noteCount)
               if _matches(score.getNote(i), groups)]
        for i, n in reversed(old):
            score.deleteNote(i)
            removed.append(n)
        _swap(score, rows, plan, legacy)
    except Exception:
        for i in reversed(range(score.noteCount)):
            if score.getNote(i).group in new_groups:
                score.deleteNote(i)
        for n in removed:
            score.addNote(n)
        raise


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
        if display == 3:
            _commit(score, rows, legacy, [], [])
            form.setText("将清除当前样式中的 %d 条 Chord Guide 标注。\r\n"
                         "移除配套静音块，保留创作音符。按 Esc 取消。\r\n"
                         "再次生成时，请将标注方式切回高亮。" % count)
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
            group = int(score.getNextFreeGroupIndex())
            octave = 1 + int(get("FL 八度"))
            plan, notes = guide_plan(*args, existing, octave, display == 1, group)
        else:
            base = (int(getattr(score, "snap_root_note", 0)), getattr(score, "snap_scale_helper", ""))
            plan = build_plan(*args, 2 if display == 2 else 0, existing, base)
        _commit(score, rows, legacy, plan, notes)
        desc = "%s %s   /   %s   /   %d 格   /   第 %s 小节起" % (
            key, MODE_NAMES[mode], "预设" if source else "手写", len(bars), start)
        foot = ("仅 C%d 至 B%d 的静音块。建议空通道 + Alt+V" % (octave, octave)
                if notes else "只写标记，不写音符。0 留空，- 延长，[2 5] 均分")
        if count:
            foot += "  替换旧标注"
        form.setText(desc + "\r\n" + _preview(bars) + "\r\n" + foot)
    except ValueError as error:
        form.setText("请检查输入\r\n" + str(error)[:110] + "\r\n修改后重新预览，或按 Esc 取消。")
    except Exception as error:
        form.setText("请按 Esc 取消\r\n" + str(error)[:120])
