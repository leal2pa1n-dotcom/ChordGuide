from pathlib import Path
import types
import unittest
import copy
import sys
from unittest.mock import patch


class Note:
    def __init__(self):
        self.group = 0
        self.muted = False
        self.number = 61
        self.time = 0
        self.length = 96
        self.color = 0
        self.fcut = self.fres = self.release = 0.5
        self.selected = False

    def clone(self):
        return copy.copy(self)


class Score:
    tsnum, tsden, PPQ = 4, 4, 96
    snap_root_note, snap_scale_helper = 0, ""
    fail_once = False

    def __init__(self):
        self.notes = [Note()]
        self.markers = []
        self.brush = Note()

    def getDefaultNoteProperties(self):
        return self.brush

    noteCount = property(lambda self: len(self.notes))
    markerCount = property(lambda self: len(self.markers))

    def addNote(self, n):
        self.notes.append(n.clone())
        self.notes.sort(key=lambda x: (x.time, x.number))

    def deleteNote(self, i):
        self.notes.pop(i)

    def getNote(self, i):
        return self.notes[i]

    def getNextFreeGroupIndex(self):
        return max([n.group for n in self.notes] + [0]) + 1

    def addMarker(self, m):
        if self.fail_once:
            self.fail_once = False
            raise RuntimeError("forced")
        self.markers.append(copy.copy(m))
        self.markers.sort(key=lambda x: x.time)

    def getMarker(self, i):
        return self.markers[i]

    def deleteMarker(self, i):
        self.markers.pop(i)


class Dialog(dict):
    def __init__(self, title, prompt):
        self.status = prompt
        self.restoreFormValues = True

    def setText(self, status):
        self.status = status

    def addInputText(self, key, value, **kw):
        self[key] = value

    def addInputCombo(self, key, values, idx, **kw):
        self[key] = idx

    getInputValue = dict.__getitem__


class Host(unittest.TestCase):
    def setUp(self):
        self.q = Score()
        self.original = self.q.notes[0]
        self.fl = types.SimpleNamespace(score=self.q, Note=Note, Marker=types.SimpleNamespace, ScriptDialog=Dialog)
        self.api = {}
        path = Path(__file__).resolve().parents[1] / "dist" / "Chord Guide 2.pyscript"
        with patch.dict(sys.modules, {"flpianoroll":self.fl}):
            exec(compile(path.read_bytes(), str(path), "exec"), self.api)
        self.f = self.api["createDialog"]()

    def go(self, **values):
        self.f.update(values)
        self.api["apply"](self.f)
        return self.f.status

    def test_default(self):
        self.assertIn("C 大调", self.go())
        self.assertEqual(self.q.markerCount, 7)
        self.assertEqual([m.name.split()[0] for m in self.q.markers], "F G Em Am Dm G C".split())
        self.assertEqual(self.q.noteCount, 22)
        self.assertEqual([n.number for n in self.q.notes[1:4]], [60,65,69])
        self.assertTrue(all(n.muted and 60<=n.number<=71 and n.time%384==336 for n in self.q.notes[1:]))

    def test_clear_and_refresh(self):
        self.go()
        self.go(调式=1, 和弦进行="1", **{"FL 八度":3})
        self.assertEqual([n.number for n in self.q.notes[1:]], [48,51,55])
        self.assertEqual(len(self.q.markers),1)
        self.go(标注方式=3)
        self.assertEqual(self.q.notes,[self.original])
        self.assertFalse(self.q.markers)

    def test_rebuild_after_notes_removed_and_group_reused(self):
        self.go(和弦进行="1564")
        old_group = self.q.notes[1].group
        self.q.notes = [self.original]
        self.assertEqual(self.q.getNextFreeGroupIndex(), old_group)
        self.f = self.api["createDialog"]()
        self.assertIn("D 自然小调", self.go(主音=2, 调式=1, 和弦进行="6 7 1:maj 1:add9"))
        self.assertEqual(self.q.noteCount, 14)
        self.assertEqual(self.q.markerCount, 4)
        self.assertIn("Dadd9", self.q.markers[-1].name)
        self.assertTrue(all(n.group != old_group for n in self.q.notes[1:]))
        self.go()
        self.assertEqual(self.q.noteCount, 14)
        self.q.notes = [self.original]
        self.go(标注方式=3)
        self.assertEqual(self.q.markers, [])
        self.assertFalse(self.f.restoreFormValues)

    def test_unmuted_guides_are_now_music(self):
        self.go(和弦进行="1")
        kept = list(self.q.notes)
        for n in kept:
            n.muted = False
        before = [vars(n).copy() for n in kept]
        self.go(和弦进行="2")
        self.assertEqual(sum(n.muted for n in self.q.notes), 3)
        self.go(标注方式=3)
        self.assertEqual([vars(n) for n in self.q.notes], before)

    def test_marker_shared_across_channels(self):
        self.go(和弦进行="1")
        first_channel = self.q.notes
        self.q.notes = []
        self.go(和弦进行="5")
        self.assertEqual(len(self.q.notes), 3)
        self.assertEqual(len(first_channel), 4)
        second_channel = self.q.notes
        self.q.notes = first_channel
        self.go(和弦进行="2")
        self.assertEqual([n.number for n in self.q.notes[1:]], [62, 65, 69])
        self.go(标注方式=3)
        self.assertEqual(self.q.notes, [self.original])
        self.q.notes = second_channel
        self.go(标注方式=3)
        self.assertFalse(self.q.notes)

    def test_groups_remapped_and_allocator_stale(self):
        self.go(和弦进行="1")
        for n in self.q.notes[1:]:
            n.group = 44
        self.q.getNextFreeGroupIndex = lambda: 44
        self.go(和弦进行="4", 标注方式=1)
        self.assertEqual([n.number for n in self.q.notes if n.muted], [60, 65, 69])
        self.assertEqual([n for n in self.q.notes if not n.muted], [self.original])
        self.assertTrue(all(n.group != 44 for n in self.q.notes))

    def test_brush_color_and_repeated_color_changes(self):
        self.q.brush.color = 7
        self.q.brush.selected = True
        self.q.brush.group = 52
        before = vars(self.q.brush).copy()
        self.go(和弦进行="1:maj7")
        self.assertEqual([n.color for n in self.q.notes[1:]], [7]*4)
        self.assertTrue(all(not n.selected and n.group != 52 for n in self.q.notes[1:]))
        self.go(提示块颜色=2)
        self.assertEqual([n.color for n in self.q.notes[1:]], [15,14,13,12])
        self.go(提示块颜色=1)
        self.assertEqual([n.color for n in self.q.notes[1:]], [0]*4)
        self.assertEqual(vars(self.q.brush), before)
        self.assertEqual(self.original.color, 0)
        self.q.getDefaultNoteProperties = None
        self.go(提示块颜色=0)
        self.assertEqual([n.color for n in self.q.notes[1:]], [0]*4)

    def test_legacy_notes_with_mixed_user_content(self):
        self.q.markers = [types.SimpleNamespace(time=0, mode=0, name="C  /  C5 E5 G5  [CG2#9]")]
        for pc, color in [(0,15), (4,14), (7,13)]:
            n = Note()
            n.time, n.number, n.length, n.color, n.group = 336, 60+pc, 48, color, 9
            n.muted, n.fcut, n.fres, n.release = True, 0.25, 0.75, 0.125
            self.q.notes.append(n)
        other = self.q.notes[-1].clone()
        other.group = 21
        self.q.notes.append(other)
        muted = self.q.notes[-1].clone()
        muted.group, muted.fres = 9, 0.5
        self.q.notes.append(muted)
        self.go(和弦进行="5")
        self.assertEqual(len(self.q.notes), 6)
        self.go(标注方式=3)
        self.assertEqual(self.q.notes, [self.original, other, muted])

    def test_legacy_remapped_requires_complete_labeled_chord(self):
        self.q.markers = [types.SimpleNamespace(time=0, mode=0, name="Bb  /  Bb5 D5 F5  [CG2#4]")]
        for number, color in [(70,15), (62,14), (65,13)]:
            n = Note()
            n.time, n.number, n.length, n.color, n.group = 336, number, 48, color, 11
            n.muted, n.fcut, n.fres, n.release = True, 0.25, 0.75, 0.125
            self.q.notes.append(n)
        stray = self.q.notes[-1].clone()
        stray.group = 12
        self.q.notes.append(stray)
        self.go(和弦进行="1")
        self.assertEqual(self.q.noteCount, 5)
        self.go(标注方式=3)
        self.assertEqual(self.q.notes, [self.original, stray])

    def test_missing_markers_and_changed_or_unrelated_muted_notes(self):
        self.go(和弦进行="1")
        self.q.markers = []
        edited = self.q.notes[1]
        edited.length += 1
        copy_at_new_pitch = self.q.notes[2].clone()
        copy_at_new_pitch.number += 1
        self.q.notes.append(copy_at_new_pitch)
        self.go(和弦进行="5")
        self.assertEqual(self.q.noteCount, 6)
        self.go(标注方式=3)
        self.assertEqual(self.q.notes, [self.original, edited, copy_at_new_pitch])

    def test_rebuild_repeatedly_with_quantized_values(self):
        for i in range(40):
            self.q.brush.color = i % 16
            self.f = self.api["createDialog"]()
            self.go(和弦进行="6 7 1:maj 1:add9", 主音=2, 调式=1, 标注方式=i%2)
            self.assertEqual(self.q.noteCount, 14)
            self.assertEqual(self.q.markerCount, 4)
            for n in self.q.notes:
                if n.muted:
                    self.assertEqual(n.color, i%16)
                    for prop in ("fcut", "fres", "release"):
                        setattr(n, prop, round(getattr(n, prop) * 127) / 127)

    def test_failed_note_insert_restores_previous_content(self):
        self.go(和弦进行="1564")
        before = [vars(n).copy() for n in self.q.notes]
        markers = copy.deepcopy(self.q.markers)
        add = self.q.addNote
        def fail_once(note):
            if self.q.noteCount == 2:
                self.q.addNote = add
                raise RuntimeError("forced")
            add(note)
        self.q.addNote = fail_once
        self.assertIn("取消", self.go(和弦进行="251"))
        self.assertEqual(self.q.markers, markers)
        self.assertEqual([vars(n) for n in self.q.notes], before)

    def test_preserve_foreign(self):
        other = types.SimpleNamespace(name="A [CG2]", mode=0, time=61)
        self.q.markers.append(other)
        self.go()
        n = self.q.notes[1]
        n.muted = False
        self.go(标注方式=3)
        self.assertEqual(self.q.notes,[self.original,n])
        self.assertEqual(self.q.markers,[other])

    def test_collision_and_bad_input(self):
        self.q.markers.append(types.SimpleNamespace(name="Intro",mode=0,time=0))
        self.assertIn("已有标记",self.go())
        self.assertIn("请检查",self.go(和弦进行="1 8"))
        self.assertEqual(self.q.notes,[self.original])
        self.assertEqual(self.q.markers[0].name,"Intro")

    def test_full_split_68(self):
        self.q.tsnum,self.q.tsden=6,8
        self.go(标注方式=1,和弦进行="[2 5] 1 - 0",起始小节="2")
        self.assertEqual([m.time for m in self.q.markers],[288,432,576])
        self.assertEqual([n.length for n in self.q.notes[1:]],[144]*6+[576]*3)

    def test_native_and_clear(self):
        self.go(标注方式=4)
        self.assertEqual(self.q.notes,[self.original])
        self.assertEqual(self.q.markers[0].scale_helper,"0,1,1,1,1,0,1,1,1,0,1,1")
        self.assertEqual(self.q.markers[-1].time,7*384)
        self.go(标注方式=2)
        self.assertEqual(self.q.markerCount,7)
        self.assertTrue(all(m.mode==0 for m in self.q.markers))
        self.go(标注方式=3)
        self.assertEqual(self.q.markerCount,0)

    def test_rollback(self):
        self.go()
        self.q.fail_once=True
        self.assertIn("取消",self.go(和弦进行="2"))
        self.assertEqual(self.q.markerCount,7)
        self.assertEqual(self.q.noteCount,22)
        self.assertEqual(self.q.markers[0].name.split()[0],"F")

    def test_presets(self):
        for i in range(1, len(self.api["PRESETS"])+1):
            self.assertIn("预设",self.go(来源=i,级数和弦=1))
