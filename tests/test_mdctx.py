import json, os, stat, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import mdctx


class T(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        fake = self.root / "fakegmx"
        fake.write_text('#!/bin/sh\n[ "$1" = --version ] && echo fake && exit 0\necho out > "$1.out"\n')
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        mdctx.GMX = str(fake)
        (self.root / "in").mkdir()
        (self.root / "in" / "md.mdp").write_text("x")

    def proposal(self, cmds):
        f = self.root / "p.json"
        f.write_text(json.dumps({"id": "exp-1", "hypothesis": "h", "proposed_by": "a",
                                 "input_dir": "in", "inputs": ["md.mdp"], "commands": cmds}))
        return f

    def test_run_and_tamper(self):
        ans = iter(["yes", "reason"])
        out = mdctx.run(self.proposal([["mdrun"]]), self.root, lambda _: next(ans))
        self.assertTrue(mdctx.verify(out))
        (out / "work" / "mdrun.out").write_text("changed")
        self.assertFalse(mdctx.verify(out))

    def test_refusals(self):
        for cmds, answer in [([["rm"]], "yes"), ([["mdrun", "-o", "../x"]], "yes"), ([["mdrun"]], "no")]:
            with self.assertRaises(SystemExit):
                mdctx.run(self.proposal(cmds), self.root, lambda _: answer)
        self.assertEqual(len((self.root / "runs/refusals.log").read_text().splitlines()), 3)


if __name__ == "__main__":
    unittest.main()
