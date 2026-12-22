# Run as a .pyscript in a fresh, empty test pattern only.
import flpianoroll as flp

def createDialog():
    form = flp.ScriptDialog("Chord Guide 2  /  测试", "空白图案内测试。取消即可还原。\r\nF  G  Em  Am  Dm  G  C")
    form.addInputText("级数", "4 5 3 6 2 5 1")
    form.addInputCombo("显示", ["高亮 + 名称", "仅高亮", "仅名称"], 0)
    return form

def apply(form):
    score = flp.score
    if score.noteCount or score.markerCount:
        form.setText("Use a blank pattern only.")
        return
    try:
        mode = int(form.getInputValue("显示"))
        info = "Base %s %s" % (score.snap_root_note, score.snap_scale_helper)
        for i, (name, pcs) in enumerate([("F",[5,9,0]), ("G",[7,11,2]), ("Em",[4,7,11]), ("Am",[9,0,4]), ("Dm",[2,5,9]), ("G",[7,11,2]), ("C",[0,4,7])]):
            if mode != 2:
                m = flp.Marker()
                m.time = score.PPQ*4*i
                m.mode = 12
                m.scale_root = pcs[0]
                m.scale_helper = ",".join("0" if n in pcs else "1" for n in range(12))
                m.name = name+" [CG2S]"
                score.addMarker(m)
            if mode != 1:
                m = flp.Marker()
                m.time = score.PPQ*4*i+(1 if mode==0 else 0)
                m.mode = 0
                m.name = name+" [CG2]"
                score.addMarker(m)
        m = score.getMarker(0)
        form.setText("%s  %s\r\n%s %s %s %s" % (info,score.markerCount,m.name,m.mode,m.scale_root,m.scale_helper))
    except Exception as exc:
        form.setText("Error: "+str(exc))
