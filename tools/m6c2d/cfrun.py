#!/usr/bin/env python3
"""cfrun.py DIR TAG LABELS CONV: tools/checkframe.py on every dump TAG_dNNNN in DIR, 8 at once, each into
TAG_dNNNN.cf (CHECKFRAME_DUMP=1 keeps TAG_dNNNN_cmp.npz for prove.py's cf mode); each run capped at 120 s."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def main(argv):
    d, tag, lab, conv = Path(argv[1]), argv[2], argv[3], argv[4]
    cf = Path(__file__).resolve().parents[1] / "checkframe.py"
    env = dict(os.environ, CHECKFRAME_DUMP="1")
    pre = [str(p.with_suffix("")) for p in sorted(d.glob(f"{tag}_d[0-9][0-9][0-9][0-9].ramd"))]

    def one(p):
        with open(p + ".cf", "w") as f:
            try:
                subprocess.run([sys.executable, str(cf), p, lab, "auto", conv], stdout=f, stderr=subprocess.STDOUT,
                               env=env, timeout=120)
            except subprocess.TimeoutExpired:
                f.write("TIMEOUT\n")
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(one, pre))
    print(f"{len(pre)} dumps checked")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
