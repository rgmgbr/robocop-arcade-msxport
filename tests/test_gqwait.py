"""tools/gate/gqwait.py: every wait for a gate queue ends, and a stalled queue's openMSX is stopped."""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "gate"))
import gqwait  # noqa: E402

gqwait.POLL = 0.05
gqwait.RES_GRACE = 0.5
JOBS = ["# list gate custom: game_a1.rom 00", "g a1 Gradiente_Expert20 e_m1 m1 11", "wt a1 Gradiente_Expert20 e_wt"]


class GqWait(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            if p.poll() is None:
                p.kill()
            p.wait()

    def put(self, name, lines):
        with open(os.path.join(self.d, name), "w") as f:
            f.write("\n".join(lines) + "\n")

    def sleeper(self, marker):
        """A process standing for openMSX; its command line names it only when marker says so."""
        p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", marker])
        self.procs.append(p)
        time.sleep(0.2)
        return p

    def run_wait(self, *args):
        out = io.StringIO()
        t = time.monotonic()
        with contextlib.redirect_stdout(out):
            code = gqwait.main([self.d, *args])
        return code, out.getvalue(), time.monotonic() - t

    def queue(self, name, pid, prog, res=None):
        self.put(name + "_jobs.txt", JOBS)
        self.put(name + "_pid.txt", [str(pid)])
        self.put(name + "_prog.txt", prog)
        if res is not None:
            self.put(name + "_res.txt", res)

    def test_finished(self):
        p = self.sleeper("openmsx-standin")
        self.queue("gate", p.pid, ["start 0s 2 jobs", "3s e_m1 ok", "5s e_wt ok", "end 5s"],
                   ["e_m1 ok", "e_wt ok", "END gate: 2 jobs, the queue finished"])
        code, text, _ = self.run_wait("gate")
        self.assertEqual(code, 0, text)
        self.assertIsNone(p.poll(), "a finished queue's openMSX is left running")

    def test_never_started(self):
        code, text, took = self.run_wait("gate", "--start", "0.3")
        self.assertEqual(code, 4)
        self.assertIn("never started", text)
        self.assertLess(took, 5)
        self.assertTrue(os.path.exists(os.path.join(self.d, "gate_stall.txt")))

    def test_stall_stops_openmsx(self):
        p = self.sleeper("openmsx-standin")
        self.queue("gate", p.pid, ["start 0s 2 jobs", "3s e_m1 ok"])
        code, text, took = self.run_wait("gate", "--stall", "0.3")
        self.assertEqual(code, 4)
        self.assertIn("no progress line", text)
        self.assertIsNotNone(p.poll(), "the stalled queue's openMSX must be stopped")
        with open(os.path.join(self.d, "gate_stall.txt")) as f:
            stall = f.read()
        self.assertIn("ended 1/2: e_m1", stall)
        self.assertIn("left: e_wt", stall)
        self.assertLess(took, 10)

    def test_other_process_never_stopped(self):
        p = self.sleeper("not-the-emulator")
        self.queue("gate", p.pid, ["start 0s 2 jobs"])
        code, text, _ = self.run_wait("gate", "--stall", "0.3")
        self.assertEqual(code, 4)
        self.assertIsNone(p.poll(), "a process that is not openMSX is never stopped")
        self.assertIn("is gone", text)          # the pid is no longer openMSX's: it is gone
        self.assertIn("nothing stopped", text)

    def test_zombie_is_gone(self):
        p = subprocess.Popen([sys.executable, "-c", "pass", "openmsx-standin"])
        time.sleep(0.5)                         # ended, not reaped: a zombie, as a stopped openMSX is
        try:
            self.assertIsNone(gqwait.proc_command(p.pid))
        finally:
            p.wait()

    def test_errors_in_a_row(self):
        p = self.sleeper("openmsx-standin")
        self.queue("gate", p.pid, ["start 0s 3 jobs"] + ["%ds e_m%d ERROR {no end after 600 s} checks=none" % (i, i)
                                                          for i in range(1, 4)])
        code, text, _ = self.run_wait("gate", "--errors", "3")
        self.assertEqual(code, 4)
        self.assertIn("ERRORs in a row", text)

    def test_aborted(self):
        p = self.sleeper("openmsx-standin")
        self.queue("gate", p.pid, ["start 0s 2 jobs", "abort 3s gq_next: oops"],
                   ["END gate: ABORTED {gq_next: oops}"])
        code, text, _ = self.run_wait("gate")
        self.assertEqual(code, 4)
        self.assertIn("aborted", text)
        self.assertIsNone(p.poll(), "an aborted queue's openMSX can take the next list")

    def test_openmsx_gone(self):
        p = self.sleeper("openmsx-standin")
        p.kill()
        p.wait()
        self.queue("gate", p.pid, ["start 0s 2 jobs"])
        code, text, _ = self.run_wait("gate")
        self.assertEqual(code, 4)
        self.assertIn("is gone", text)

    def test_earlier_run(self):
        p = self.sleeper("openmsx-standin")
        self.queue("gate", p.pid, ["start 0s 2 jobs", "end 5s"], ["END gate: 2 jobs, the queue finished"])
        old = time.time() - 7200
        os.utime(os.path.join(self.d, "gate_pid.txt"), (old, old))
        code, text, _ = self.run_wait("gate")
        self.assertEqual(code, 4)
        self.assertIn("earlier run", text)

    def test_sequence_second_never_starts(self):
        p = self.sleeper("openmsx-standin")
        self.queue("gate", p.pid, ["start 0s 2 jobs", "end 5s"], ["END gate: 2 jobs, the queue finished"])
        code, text, _ = self.run_wait("gate", "cheat", "front", "--start", "0.3")
        self.assertEqual(code, 4)
        self.assertIn("END gate", text)
        self.assertIn("STALL cheat", text)
        self.assertIn("lists not run: front", text)

    def test_max(self):
        p = self.sleeper("openmsx-standin")
        self.queue("gate", p.pid, ["start 0s 2 jobs"])
        code, text, _ = self.run_wait("gate", "--max", "0.3")
        self.assertEqual(code, 4)
        self.assertIn("ran over", text)


if __name__ == "__main__":
    unittest.main()
