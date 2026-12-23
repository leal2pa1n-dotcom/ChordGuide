# Pure timeline planner. No host mutations. All times are absolute PPQ ticks.
KEYS = ["C", "Db", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B",
        "C#", "D#", "Gb", "G#", "A#"]
_SPANS = ((1, 1), (1, 2), (1, 4), (2, 1), (4, 1))
_TAG = "  [CG2]"
_PITCH_SHARP = "C C# D D# E F F# G G# A A# B".split()
_PITCH_FLAT = "C Db D Eb E F Gb G Ab A Bb B".split()
_DEFAULT_MASK = "0,1,0,1,0,0,1,0,1,0,1,0"


def _guide_group(row):
    if row[1] == 0 and row[2].endswith("]"):
        prefix, sep, number = row[2][:-1].rpartition("  [CG2#")
        if prefix and sep and number.isdecimal() and len(number) <= 6:
            return int(number)
    return 0


def _owned(row):
    # A reserved suffix on our two types. Never match by pitch, time or root.
    return bool(_guide_group(row)) or (
        row[1] in (0, 12) and row[2].endswith(_TAG) and len(row[2]) > len(_TAG))


def _mask(pcs):
    return ",".join("0" if pc in pcs else "1" for pc in range(12))


def _label(event, show_tones, octave=None):
    name = event["name"]
    if not show_tones:
        return name + _TAG
    # Use piano-key spellings for chords with unusual diatonic spelling.
    spell = _PITCH_FLAT if "b" in name or name.startswith("F") and "#" not in name else _PITCH_SHARP
    pcs = list(event["pcs"])
    bass = event["bass"]
    if bass is not None:
        pcs.remove(bass)
        pcs.insert(0, bass)
    suffix = "" if octave is None else str(octave)
    return name + "  /  " + " ".join(spell[i] + suffix for i in pcs) + _TAG


def _bar_edges(ppq, num, den, changes, count):
    edges, change = [0], 0
    changes = sorted(changes)
    for _ in range(count):
        tick = edges[-1]
        while change < len(changes) and changes[change][0] == tick:
            _, num, den = changes[change]
            change += 1
        if num <= 0 or den <= 0 or ppq <= 0 or (ppq * 4 * num) % den:
            raise ValueError("当前拍号无法精确分成整数 tick")
        end = tick + ppq * 4 * num // den
        if change < len(changes) and changes[change][0] < end:
            raise ValueError("检测到小节中途变拍，请先将拍号标记对齐小节线")
        if end > 0xFFFFFF:
            raise ValueError("超出标记时间范围，请缩短进行或调低起始小节")
        edges.append(end)
    return edges


def _schedule(bars, ppq, num, den, changes, start, span):
    step, div = _SPANS[span]
    cells = (start - 1) * div
    last = cells + len(bars) * step
    edges = _bar_edges(ppq, num, den, changes, (last + div - 1) // div)

    def moment(n, d):
        whole, fraction = divmod(n, d)
        if not fraction:
            return edges[whole]
        return edges[whole] + ((edges[whole+1] - edges[whole]) * fraction + d // 2) // d

    slots = []
    for bar in bars:
        size = len(bar)
        for j, event in enumerate(bar):
            tick = moment(cells * size + j * step, div * size)
            if slots and tick <= slots[-1][0]:
                raise ValueError("分段过密，请减少括号里的和弦数")
            slots.append((tick, event))
        cells += step
    end = moment(last, div)
    if end <= slots[-1][0]:
        raise ValueError("当前 PPQ 不足以表示这些分段")
    return slots, end


def _validated_base(base):
    root, helper = base
    if not helper:
        # An empty helper is FL's unset project key. Standard piano shading
        # distinguishes white keys. Do not pass a malformed mask to the host.
        return 0, _DEFAULT_MASK
    bits = [v.strip() for v in helper.split(",")]
    if len(bits) != 12 or any(v not in ("0", "1") for v in bits) or not 0 <= root < 12:
        raise ValueError("无法读取原音阶，请改用仅文字模式")
    return root, ",".join(bits)


def build_plan(bars, ppq, num, den, changes, start, span, display, existing, base):
    """Rows are (tick, marker mode, name, scale root, scale mask).
    Existing rows passed here exclude every marker owned by the script.
    """
    if not 1 <= start <= 4096:
        raise ValueError("起始小节应在 1 至 4096 之间")
    slots, end = _schedule(bars, ppq, num, den, changes, start, span)
    if not any(isinstance(evt, dict) for _, evt in slots):
        raise ValueError("请至少填写一个和弦，需要清空时请选择清除标注")
    occupied = {row[0] for row in existing}
    scale = display != 2
    first = slots[0][0]
    if scale:
        for tick, mode, name, root, helper in sorted(existing):
            if mode != 12:
                continue
            if tick < first:
                base = root, helper
            elif tick < end:
                raise ValueError("范围内有原有调性标记。请换位置或改用仅文字")
        base = _validated_base(base)
    rows, active = [], False
    for tick, event in slots:
        if event == "-":
            continue
        if event is None:
            if not active or not scale:
                continue
            row = (tick, 12, "休止" + _TAG, base[0], base[1])
            active = False
        else:
            name = _label(event, display != 1)
            row = (tick, 12, name, event["root"], _mask(event["pcs"])) if scale else (tick, 0, name, 0, "")
            active = True
        if tick in occupied:
            raise ValueError("位置 %d tick 已有标记，请调整起始小节或时长" % tick)
        rows.append(row)
    if scale and active and not any(r[0] == end and r[1] == 12 for r in existing):
        if end in occupied:
            raise ValueError("结束处已有标记，无法恢复底色。请调整范围或改用仅文字")
        rows.append((end, 12, "结束" + _TAG, base[0], base[1]))
    if len(rows) > 1024:
        raise ValueError("单次最多生成 1024 个标记，请缩短进行")
    return rows


def guide_plan(bars, ppq, num, den, changes, start, span, existing, octave, full, group, color=None):
    """One fixed FL octave. A note specification is (time, number, length, color, group)."""
    if not 1 <= octave <= 9 or not 1 <= group <= 65535:
        raise ValueError("没有可用的音符组，或八度超出范围")
    if not 1 <= start <= 4096:
        raise ValueError("起始小节应在 1 至 4096 之间")
    slots, end = _schedule(bars, ppq, num, den, changes, start, span)
    occupied = {row[0] for row in existing}
    boundaries = [(t, e) for t, e in slots if e != "-"] + [(end, None)]
    marks, notes = [], []
    for i, (tick, chord) in enumerate(boundaries[:-1]):
        if chord is None:
            continue
        stop = boundaries[i + 1][0]
        length = stop - tick
        if not full:
            length = max(1, min(ppq // 2, length // 8))
        if tick in occupied:
            raise ValueError("位置 %d tick 已有标记，请调整起始小节或时长" % tick)
        label = _label(chord, True, octave)[:-len(_TAG)] + "  [CG2#%d]" % group
        marks.append((tick, 0, label, 0, ""))
        for pc in chord["pcs"]:
            degree = (pc - chord["root"]) % 12
            role = 15 if degree == 0 else 14 if degree in (3, 4) else 13 if degree in (6, 7, 8) else 12
            notes.append((stop - length, octave * 12 + pc, length, role if color is None else color, group))
    if not marks:
        raise ValueError("请至少填写一个和弦，需要清空时请选择清除标注")
    if len(marks) > 1024:
        raise ValueError("单次最多生成 1024 个标记，请缩短进行")
    return marks, notes
