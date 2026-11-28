# SPDX-License-Identifier: LGPL-2.1-or-later
"""The 3D figures and the task panel captures of the documentation.

    xvfb-run -a -s "-screen 0 1920x1080x24" <build>/bin/FreeCAD tools/figures/concepts.py

Each figure is one function. The image goes to modules/ROOT/images/<page>/<what>.png.
"""
import os
import traceback

import FreeCAD
import FreeCADGui
import Part
from pivy import coin  # noqa: F401  The camera node needs the coin library.

V = FreeCAD.Vector
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMAGES = os.path.join(ROOT, "modules", "ROOT", "images")
LOG = open(os.path.join(ROOT, "facts", "figures.log"), "a")
STEEL, FLAT, BOARD, RED = (0.52, 0.62, 0.76), (0.96, 0.78, 0.35), (0.78, 0.62, 0.42), (0.85, 0.30, 0.25)

FreeCAD.ParamGet("User parameter:BaseApp/Preferences/NaviCube").SetBool("ShowNaviCube", False)
FreeCADGui.activateWorkbench("SheetDesignWorkbench")
import SheetDesign  # noqa: E402
import SheetDesignBoxStyles  # noqa: E402
import SheetDesignCommands  # noqa: E402
import SheetDesignFold  # noqa: E402
import SheetDesignViewProviders  # noqa: E402

doc = FreeCAD.newDocument("Figures")
view = FreeCADGui.ActiveDocument.ActiveView
view.setCameraType("Orthographic")
try:
    view.getViewer().setEnabledNaviCube(False)
except Exception:
    pass
T, R = 2.0, 2.0
rule = SheetDesignCommands.make_rule(doc)
rule.Thickness, rule.BendRadius, rule.KFactor = T, R, 0.42
board = SheetDesignCommands.make_rule(doc)
board.Label = "Board"
board.Thickness, board.BendRadius, board.KFactor = 4.0, 0.0, 0.5


def look(obj, color):
    obj.ViewObject.ShapeColor = color
    obj.ViewObject.LineWidth = 2.0
    obj.ViewObject.LineColor = (0.1, 0.12, 0.16)
    return obj


def feature(kind, name, color=STEEL, **values):
    obj = SheetDesignViewProviders.attach(doc.addObject("SheetDesign::" + kind, name))
    for key, value in values.items():
        setattr(obj, key, value)
    doc.recompute()
    if not obj.isValid():
        raise RuntimeError(f"{name}: {obj.getStatusString()}")
    return look(obj, color)


def shape(name, value, color=None):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = value
    if color is None:
        obj.ViewObject.hide()
    else:
        look(obj, color)
    doc.recompute()
    return obj


def rectangle(x, y, length, width):
    return Part.makePolygon([V(x, y, 0), V(x + length, y, 0), V(x + length, y + width, 0), V(x, y + width, 0), V(x, y, 0)])


def base(name, x, y, length=100.0, width=60.0, the_rule=None):
    return feature("BasePanel", name, Profile=shape(name + "Outline", rectangle(x, y, length, width)), Rule=the_rule or rule)


def edge(obj, a, b):
    for index, item in enumerate(obj.Shape.Edges):
        if len(item.Vertexes) == 2:
            p, q = item.Vertexes[0].Point, item.Vertexes[1].Point
            if min(p.distanceToPoint(a) + q.distanceToPoint(b), p.distanceToPoint(b) + q.distanceToPoint(a)) < 1e-5:
                return f"Edge{index + 1}"
    raise RuntimeError(f"{obj.Name}: no edge {a} {b}")


def shoot(path, show, yaw, pitch, margin=1.12):
    """Save a picture of the given objects only."""
    for obj in doc.Objects:
        if obj.ViewObject is not None:
            obj.ViewObject.Visibility = obj in show
    box = FreeCAD.BoundBox()
    for obj in show:
        box.add(obj.Shape.BoundBox)
    rotation = FreeCAD.Rotation(V(0, 0, 1), yaw) * FreeCAD.Rotation(V(1, 0, 0), pitch)
    right, up = rotation.multVec(V(1, 0, 0)), rotation.multVec(V(0, 1, 0))
    corners = [V(x, y, z) for x in (box.XMin, box.XMax) for y in (box.YMin, box.YMax) for z in (box.ZMin, box.ZMax)]
    wide = max(c.dot(right) for c in corners) - min(c.dot(right) for c in corners)
    high = max(c.dot(up) for c in corners) - min(c.dot(up) for c in corners)
    width, height = 1400, 800
    camera = view.getCameraNode()
    camera.orientation.setValue(*rotation.Q)
    position = box.Center + rotation.multVec(V(0, 0, 1)) * 3000.0
    camera.position.setValue(position.x, position.y, position.z)
    camera.height.setValue(max(high, wide * height / width) * margin)
    camera.focalDistance.setValue(3000.0)
    FreeCADGui.updateGui()
    target = os.path.join(IMAGES, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    view.saveImage(target, width, height, "White")


def panel_shot(path, obj, minimum_height=0, minimum_width=400):
    """Save a picture of the task panel of a feature."""
    FreeCADGui.ActiveDocument.setEdit(obj.Name, 0)
    FreeCADGui.updateGui()
    panel = SheetDesignViewProviders.ACTIVE_PANEL
    form = panel.form
    # A light background behind the group boxes, and a size that shows the full content.
    if not form.objectName():
        form.setObjectName("panelForm")
    form.setStyleSheet(f"QWidget#{form.objectName()} {{ background-color: #f2f2f2; }} QGroupBox {{ color: #202020; }}")
    form.setMinimumWidth(minimum_width)
    if minimum_height:
        form.setMinimumHeight(minimum_height)
    for _ in range(5):
        FreeCADGui.updateGui()
    target = os.path.join(IMAGES, path)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    form.grab().save(target)
    panel.reject()
    FreeCADGui.Control.closeDialog()
    FreeCADGui.updateGui()


def run(function):
    try:
        function()
        LOG.write(f"{function.__name__}: ok\n")
    except Exception:
        LOG.write(f"{function.__name__}: FAILED\n{traceback.format_exc()}\n")
    LOG.flush()


# ----------------------------------------------------------------------------------- figures

def bracket():
    """The result of the first tutorial, and the Flange and Flat Pattern panels."""
    panel = base("Bracket", 0, 0)
    one = feature("Flange", "BracketFlange1", Edge=(panel, [edge(panel, V(100, 0, T), V(100, 60, T))]), Length=25.0)
    two = feature("Flange", "BracketFlange2", Edge=(one, [edge(one, V(0, 0, T), V(0, 60, T))]), Length=25.0)
    flat = feature("FlatPattern", "BracketFlat", FLAT, Source=two)
    flat.Placement.Base = V(0, -110, 0)
    doc.recompute()
    shoot("tutorials/first-bracket/result.png", [two, flat], 30, 55)
    panel_shot("reference/commands/flange/panel.png", two)
    panel_shot("reference/commands/flat-pattern/panel.png", flat, 520, 640)


def hems():
    """The four hem types, from the side."""
    shown = []
    for index, kind in enumerate(("Flat", "Open", "Teardrop", "Rolled")):
        x = 2000.0 + index * 90.0
        panel = base("HemBase" + kind, x, 0, 50.0, 30.0)
        hem = feature("Hem", "Hem" + kind, Edge=(panel, [edge(panel, V(x + 50, 0, T), V(x + 50, 30, T))]), Type=kind, Length=10.0, Gap=4.0)
        shown.append(hem)
    shoot("reference/commands/hem/types.png", shown, 0, 82, 1.2)


def overlap():
    """Two flanges that collide at a corner, and the same corner with miters."""
    shown = []
    for index, miter in enumerate((0.0, 45.0)):
        x = 4000.0 + index * 190.0
        panel = base(f"OverlapBase{index}", x, 0, 120.0, 80.0)
        tops = [edge(panel, V(x + 120, 0, T), V(x + 120, 80, T)), edge(panel, V(x, 80, T), V(x + 120, 80, T))]
        walls = feature("Flange", f"OverlapWalls{index}", Edge=(panel, tops), Length=22.0, CornerType="Overlap", CornerGap=0.3)
        top = T + R + 22.0
        def line_edge(axis, value):
            best, found = 0.0, None
            for number, item in enumerate(walls.Shape.Edges):
                if len(item.Vertexes) != 2 or item.Curve.TypeId != "Part::GeomLine":
                    continue
                points = [vertex.Point for vertex in item.Vertexes]
                if all(abs(getattr(p, axis) - value) < 1e-5 and abs(p.z - top) < 1e-5 for p in points) and item.Length > best:
                    best, found = item.Length, f"Edge{number + 1}"
            return found

        outer = [line_edge("x", x + 120 + R + T), line_edge("y", 80 + R + T)]
        lips = feature("Flange", f"OverlapLips{index}", RED if miter == 0 else STEEL, Edge=(walls, outer[:2]), Length=16.0, AutoMiter=False)
        if lips.Shape.BoundBox.XMax > x + 120 + R + T + 5:
            lips.Reversed = True
            doc.recompute()
        lips.Miter1 = lips.Miter2 = miter
        doc.recompute()
        LOG.write(f"  overlap with miter {miter:g}: {lips.Overlap.Value:.1f} mm3\n")
        shown.append(lips)
    shoot("explanation/overlap/miter.png", shown, 205, 50)


def cut():
    """A slot that was cut in the flat pattern across a bend."""
    x = 6000.0
    panel = base("CutBase", x, 0, 120.0, 70.0)
    wall = feature("Flange", "CutWall", Edge=(panel, [edge(panel, V(x + 120, 0, T), V(x + 120, 70, T))]), Length=35.0)
    slot = shape("CutSlot", Part.Face(rectangle(x + 95, 22, 48, 26)))
    part = feature("Cut", "CutFlat", Source=wall, Profile=slot, Space="Flat")
    flat = feature("FlatPattern", "CutFlatPattern", FLAT, Source=part)
    flat.Placement.Base = V(0, -120, 0)
    doc.recompute()
    shoot("how-to/cut-across-a-bend/result.png", [part, flat], -25, 55)


def tray():
    """A blank of board, the tray half folded, and the tray folded."""
    blank = SheetDesignBoxStyles.STYLES["0427 Roll End Tray with Locking Cover"](4.0, 300.0, 200.0, 150.0)[0]
    tray = SheetDesignBoxStyles.fold(doc, board, blank, "Tray")
    SheetDesignViewProviders.attach(tray)
    for name in ("TrayBlank", "TrayScores"):
        doc.getObject(name).Placement.Base = V(8000, 0, 0)
        doc.getObject(name).ViewObject.hide()
    doc.recompute()
    look(tray, BOARD)
    flat = feature("FlatPattern", "TrayFlat", BOARD, Source=tray)
    half_shape, _overlap = SheetDesign.foldedShape(tray, [0.5] * len(flat.BendAngles), False)
    half = shape("TrayHalf", half_shape, BOARD)
    # A row: the blank, the tray half folded, and the tray.
    def move(obj, x, y):
        box = obj.Shape.BoundBox
        obj.Placement.Base = obj.Placement.Base + V(x - box.XMin, y - box.Center.y, -box.ZMin)
        doc.recompute()
        return obj.Shape.BoundBox.XMax
    right = move(flat, 8000.0, 0.0)
    right = move(half, right + 120.0, 0.0)
    move(tray, right + 160.0, 0.0)
    shoot("tutorials/first-box/states.png", [flat, half, tray], 12, 48)
    panel_shot("reference/commands/fold-blank/panel.png", tray, 420)


def corners():
    """A tray with open corners and a tray with closed corners."""
    shown = []
    for index, kind in enumerate(("Open", "Butt")):
        x = 10000.0 + index * 150.0
        panel = base("Corner" + kind, x, 0, 90.0, 60.0)
        tops = [name for name in (f"Edge{i + 1}" for i, e in enumerate(panel.Shape.Edges) if len(e.Vertexes) == 2 and all(abs(v.Point.z - T) < 1e-6 for v in e.Vertexes))]
        walls = feature("Flange", "CornerWalls" + kind, Edge=(panel, tops), Length=20.0, CornerType=kind)
        shown.append(walls)
    shoot("how-to/close-corners/types.png", shown, 35, 50)


import sys
ONLY = os.environ.get("FIGURES", "").split(",") if os.environ.get("FIGURES") else None
for function in (bracket, hems, overlap, cut, tray, corners):
    if ONLY and function.__name__ not in ONLY:
        continue
    run(function)
LOG.close()
os._exit(0)
