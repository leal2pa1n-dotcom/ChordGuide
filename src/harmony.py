"""Pure harmony logic for Chord Guide. No FL or third-party imports."""

MODE_NAMES = [
    "大调", "自然小调", "和声小调", "旋律小调（上行）",
    "多利亚", "弗里几亚", "利底亚", "混合利底亚", "洛克里亚",
]
_CG_SCALES = (
    (0, 2, 4, 5, 7, 9, 11),
    (0, 2, 3, 5, 7, 8, 10),
    (0, 2, 3, 5, 7, 8, 11),
    (0, 2, 3, 5, 7, 9, 11),
    (0, 2, 3, 5, 7, 9, 10),
    (0, 1, 3, 5, 7, 8, 10),
    (0, 2, 4, 6, 7, 9, 11),
    (0, 2, 4, 5, 7, 9, 10),
    (0, 1, 3, 5, 6, 8, 10),
)
_CG_LETTERS = "CDEFGAB"
_CG_NATURAL = dict(zip(_CG_LETTERS, _CG_SCALES[0]))
_CG_ACCIDENTALS = {"bb": -2, "b": -1, "": 0, "#": 1, "##": 2}

# Root-relative semitones. Preserve the compound interval in the chord
# descriptor even when highlighting later folds it into a single octave.
_CG_CHORDS = {
    "": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6), "aug": (0, 4, 8),
    "5": (0, 7), "sus2": (0, 2, 7), "sus4": (0, 5, 7),
    "6": (0, 4, 7, 9), "m6": (0, 3, 7, 9),
    "7": (0, 4, 7, 10), "maj7": (0, 4, 7, 11),
    "m7": (0, 3, 7, 10), "mMaj7": (0, 3, 7, 11),
    "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10),
    "aug7": (0, 4, 8, 10), "augMaj7": (0, 4, 8, 11),
    "7sus2": (0, 2, 7, 10), "7sus4": (0, 5, 7, 10),
    "add9": (0, 4, 7, 14), "madd9": (0, 3, 7, 14),
    "6/9": (0, 4, 7, 9, 14), "m6/9": (0, 3, 7, 9, 14),
    "9": (0, 4, 7, 10, 14), "maj9": (0, 4, 7, 11, 14),
    "m9": (0, 3, 7, 10, 14), "9sus4": (0, 5, 7, 10, 14),
    "11": (0, 4, 7, 10, 14, 17), "m11": (0, 3, 7, 10, 14, 17),
    "13": (0, 4, 7, 10, 14, 17, 21), "maj13": (0, 4, 7, 11, 14, 17, 21),
    "m13": (0, 3, 7, 10, 14, 17, 21),
    "7b5": (0, 4, 6, 10), "7b9": (0, 4, 7, 10, 13),
    "7#9": (0, 4, 7, 10, 15), "maj7#11": (0, 4, 7, 11, 18),
}
_CG_BY_INTERVALS = {steps: name for name, steps in _CG_CHORDS.items()}
_CG_ALIASES = {name.lower(): name for name in _CG_CHORDS}
_CG_ALIASES.update({
    "maj": "", "major": "", "min": "m", "minor": "m", "min7": "m7",
    "min9": "m9", "min11": "m11", "min13": "m13", "-7": "m7",
    "sus": "sus4", "7sus": "7sus4", "9sus": "9sus4",
    "o": "dim", "°": "dim", "o7": "dim7", "°7": "dim7",
    "ø": "m7b5", "ø7": "m7b5", "m7(b5)": "m7b5",
    "+": "aug", "+7": "aug7", "7#5": "aug7", "maj7#5": "augMaj7",
    "△": "maj7", "△7": "maj7", "δ": "maj7", "δ7": "maj7",
    "m(maj7)": "mMaj7", "69": "6/9", "m69": "m6/9",
})


def _cg_normalize(value):
    # Fold common full-width input, retaining the distinction between M and m.
    value = "".join(chr(ord(c) - 0xFEE0) if "！" <= c <= "～" else c for c in value)
    for old, new in (("♯", "#"), ("♭", "b"), ("【", "["), ("】", "]"),
                     ("—", "-"), ("–", "-"), ("−", "-"), ("->", " "), ("→", " ")):
        value = value.replace(old, new)
    return value


def _cg_note(text):
    if not text or text[0].upper() not in _CG_NATURAL or text[1:] not in _CG_ACCIDENTALS:
        raise ValueError("音名无效，请使用 C、F# 或 Bb 这样的写法")
    name = text[0].upper() + text[1:]
    return name, (_CG_NATURAL[name[0]] + _CG_ACCIDENTALS[name[1:]]) % 12


def _cg_scale_notes(tonic, mode):
    """Spell each degree using the next letter, e.g. E# in F# major."""
    if not isinstance(mode, int) or not 0 <= mode < len(_CG_SCALES):
        raise ValueError("请选择有效调式")
    tonic, base = _cg_note(_cg_normalize(tonic.strip()))
    letter_index = _CG_LETTERS.index(tonic[0])
    notes = []
    for i, offset in enumerate(_CG_SCALES[mode]):
        pc = (base + offset) % 12
        letter = _CG_LETTERS[(letter_index + i) % 7]
        delta = (pc - _CG_NATURAL[letter] + 6) % 12 - 6
        notes.append((letter + ("#" if delta > 0 else "b") * abs(delta), pc))
    return notes


def _cg_quality(suffix):
    if suffix in ("M", "M7", "M9", "M13"):
        suffix = "maj" + suffix[1:]
    elif suffix == "mM7":
        suffix = "mMaj7"
    key = suffix.lower()
    if key not in _CG_ALIASES:
        raise ValueError("不支持和弦后缀「%s」，可用 maj7、m7、sus4 或 add9 等" % suffix)
    return _CG_ALIASES[key]


def _cg_chord(symbol, scale, sevenths):
    bass, bass_name = None, ""
    head, slash, tail = symbol.rpartition("/")
    if slash and not (tail == "9" and head.endswith("6")):
        bass_name, bass = _cg_note(tail)
        symbol = head
    if not symbol:
        raise ValueError("斜线前缺少和弦")

    degree = None
    if symbol[0] in "1234567":
        degree = int(symbol[0])
        i = degree - 1
        name, root = scale[i]
        if len(symbol) == 1:
            # Stack alternate scale degrees, including those above the octave.
            offsets = (0, 2, 4, 6) if sevenths else (0, 2, 4)
            steps = tuple((scale[(i + j) % 7][1] - root) % 12 for j in offsets)
            quality = _CG_BY_INTERVALS[steps]
        else:
            suffix = symbol[1:]
            if suffix.startswith(":"):
                suffix = suffix[1:]
            if not suffix:
                raise ValueError("冒号后缺少和弦类型")
            quality = _cg_quality(suffix)
    else:
        end = 1
        while end < len(symbol) and symbol[end] in "b#":
            end += 1
        name, root = _cg_note(symbol[:end])
        quality = _cg_quality(symbol[end:])

    intervals = _CG_CHORDS[quality]
    pcs = tuple((root + x) % 12 for x in intervals)
    if bass is not None and bass not in pcs:
        pcs += (bass,)
    return {
        "name": name + quality + ("/" + bass_name if bass_name else ""),
        "root": root, "pcs": pcs, "bass": bass,
        "degree": degree, "intervals": intervals,
    }


def parse_progression(text, tonic, mode, sevenths):
    """Return bars of equally spaced chords, rests (None) or holds ('-').

    A bare run of digits always expands into separate events. Force a numeric
    quality with a colon, e.g. 5:7. Literal named chords ignore the key.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("请输入和弦进行，例如 4 5 3 6 2 5 1")
    if len(text) > 4096:
        raise ValueError("和弦进行不能超过 4096 个字符")
    scale = _cg_scale_notes(tonic, mode)
    text = _cg_normalize(text)
    for sep in ",、;|":
        text = text.replace(sep, " ")
    tokens = text.replace("[", " [ ").replace("]", " ] ").split()
    bars, group = [], None
    for token in tokens:
        if token == "[":
            if group is not None:
                raise ValueError("方括号不能嵌套")
            group = []
            continue
        if token == "]":
            if group is None:
                raise ValueError("多出了右方括号 ]")
            if not group:
                raise ValueError("方括号内需要和弦，空小节请用 0")
            bars.append(group)
            group = None
            continue

        symbols = token if token.isdigit() or set(token) == {"-"} else [token]
        for symbol in symbols:
            bar = len(bars) + 1
            if bar > 512:
                raise ValueError("每次最多处理 512 小节")
            if symbol == "-":
                if not bars and not group:
                    raise ValueError("第一个和弦不能是延长符 -")
                event = "-"
            elif symbol == "0":
                event = None
            elif symbol.isdigit() and symbol not in "1234567":
                raise ValueError("第 %d 小节的级数无效，请使用 1 至 7，空小节用 0" % bar)
            else:
                try:
                    event = _cg_chord(symbol, scale, sevenths)
                except ValueError as error:
                    raise ValueError("第 %d 小节「%s」%s" % (bar, symbol, error))
            if group is None:
                bars.append([event])
            else:
                if len(group) >= 16:
                    raise ValueError("第 %d 小节超过 16 个分段" % bar)
                group.append(event)
    if group is not None:
        raise ValueError("方括号未闭合，请补上 ]")
    if not bars:
        raise ValueError("请输入至少一个和弦或空小节")
    return bars
