"""LOOK1 study script (2026-11-24), kept as the prototype of the converter step that a later step builds into tools/freelay.py and
tools/msxenemies.py: a dry run of EN2 with a layout set: banks and pool, under the profile's cap 4 and 12 sprites a picture (env CAP4=1).
Run from a tree that holds arcade/robocop.zip and build/ (git-ignored data) with this repository's tools/ on its path; the first
argument is that tree. Output goes to the paths given, never into the tree. Not part of the build.
"""
"""A dry run of EN2 with the chainsaw thug at 100 % and the proposal's layouts (in the clone, output to a scratch
folder): its banks, pool and the converter's own checks. Frame 18's 4 boxes on its lowest lines need a rule the
shipped freelay refuses (cap 3): here allowed for that picture only, to count."""
import json, sys
from pathlib import Path
R = Path(sys.argv[1]); sys.path.insert(0, str(R / "tools"))
import freelay, m27
import msxenemies as me
stored = sys.argv[2] == "STORED"
lay = {} if stored else json.loads(Path(sys.argv[2]).read_text()); variant = sys.argv[3]; out = sys.argv[4]
if variant == "dark":
    m27.TYPE_PEN_AS[0x09] = {11: {8: 13}}
if not stored:
  m27.FREE_LAYOUT[0x09] = {int(f): tuple(tuple(b) for b in v["rel"]) for f, v in lay.items()}
_Free = freelay.Free
class Free4(_Free):
    def __init__(self, conv, img, cap=3, *a, **k):
        import os
        if img.shape in ((16, 64), (14, 56)) or os.environ.get("CAP4"):   # (frame 18: 4 boxes on lines -4..0; CAP4: the
            cap = 4                                                     #  line profile's 4, counted only)
        if os.environ.get("CAP4"):
            k["nmax"] = 12                                              # (the street slot's 12 pattern slots)
        super().__init__(conv, img, cap, *a, **k)
    def faults(self, boxes, own=None):     # (frames 11/12 at 100 %: the pixels past 3 a line left out, as proposed)
        out = super().faults(boxes, own)
        return [x for x in out if not ("in no box" in x and self.img.shape in ((48, 64), (42, 56)))]
freelay.Free = Free4
types = "01:8 01:12 01:any 02:8 02:12 02:any 2b:any 1d@1 05 0e 06 04:9 04:10 SAW 0f*0.75 08 12 29*0.75".split()
import os
types = [("09*0.75" if stored else "09" + os.environ.get("SCALE", "")) if t == "SAW" else t for t in types]
A = lambda p: str(R / p)
sys.exit(me.main(["msxenemies.py", A("arcade/robocop.zip"), A("build/arcade/maincpu.bin"), A("build/mame/stagepal2/frame_pal.bin"),
                  A("build/mame/stagepal2/frame_palx.bin"), A("build/conv/m27/pal2.pal"), out, "--m27", "--en2", "--base", A("build/conv")] + types))
