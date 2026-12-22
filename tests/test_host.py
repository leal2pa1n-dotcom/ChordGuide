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

    def clone(self):
        return copy.copy(self)


class Score:
    tsnum, tsden, PPQ = 4, 4, 96
    snap_root_note, snap_scale_helper = 0, ""
    fail_once = False

    def __init__(self):
        self.notes = [Note()]
        self.markers = []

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
