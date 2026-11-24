#!/usr/bin/env python3
"""msxrobotf.py ROBOT_NPZ OUT_BIN: map 5's dome robots' pictures for the boss fight (F10f4c; msx/b5rob.inc).

From the fight on, $2D's bodies take the VRAM where RB5's pieces lie (msx/rbjob.inc), so each robot's picture is
uploaded by the CPU, when it changes, into a home of its own (6 strips of 32 x 8 in the fight's free shelves) and
drawn from there by $2D's page-flip job. This writes the blob RBF that the uploads read: each picture whole, 32 px
wide (16 bytes a row, the left pixel in the high nibble, 0 transparent), composed as tools/msxrobot.py's layer() and
checkframe's robot model draw it:
- pictures 0-8: pose k alone, 32 rows, its box from the robot's (x - 16, y - 32);
- pictures 9-12: pose 8, then flame k over it, 48 rows, the box from (x - 16, y - 48) (the body 16 lines lower).
Offsets: picture k < 9 at 512 k, picture k >= 9 at 4608 + 768 (k - 9); 7,680 bytes in all."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import msxrobot  # noqa: E402

W = 32


def picture(z, k: int) -> np.ndarray:
    """Picture k (0-12) in its box as indices (0 transparent)."""
    rows = 32 if k < 9 else 48
    box = np.zeros((rows, W), np.uint8)
    pose, flame = (k, 0) if k < 9 else (8, k)
    for left, top, ent in msxrobot.layer(z, 16, rows, pose, flame):
        assert 0 <= left and left + ent.shape[1] <= W and 0 <= top and top + ent.shape[0] <= rows, (k, left, top)
        sub = box[top:top + ent.shape[0], left:left + ent.shape[1]]
        np.copyto(sub, ent.astype(np.uint8), where=ent > 0)
    return box


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    z = np.load(argv[1])
    out = bytearray()
    for k in range(13):
        assert len(out) == (512 * k if k < 9 else 4608 + 768 * (k - 9)), k
        p = picture(z, k)
        assert p.max() < 16
        out += bytes((p[:, 0::2] << 4 | p[:, 1::2]).astype(np.uint8).tobytes())
    assert len(out) == 7680
    Path(argv[2]).write_bytes(bytes(out))
    print(f"RBF: 13 pictures, {len(out)} bytes -> {argv[2]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
