#!/usr/bin/env python3
"""mdctx: proposal -> human approval -> GROMACS run -> Run record.

Usage (run by the human, from the repository root):
    python mdctx.py run proposals/exp-001.json
    python mdctx.py verify runs/<run-id>
"""
import hashlib, json, os, platform, shutil, subprocess, sys
from datetime import datetime
from pathlib import Path

ALLOWED = {"grompp", "mdrun"}
GMX = os.environ.get("MDCTX_GMX", "gmx")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inside(root, rel):
    p = (root / rel).resolve()
    if not p.is_relative_to(root.resolve()):
        sys.exit(f"refused: path outside repository: {rel}")
    return p


def log_refusal(root, why):
    with open(root / "runs" / "refusals.log", "a") as f:
        f.write(f"{datetime.now().astimezone().isoformat()} {why}\n")
    sys.exit(f"refused: {why}")


def run(proposal_path, root=Path("."), ask=input):
    root = root.resolve()
    (root / "runs").mkdir(exist_ok=True)
    p = json.loads(Path(proposal_path).read_text())
    for cmd in p["commands"]:
        if not cmd or cmd[0] not in ALLOWED:
            log_refusal(root, f"command not allowed: {cmd}")
        for arg in cmd[1:]:
            if arg.startswith("/") or ".." in Path(arg).parts:
                log_refusal(root, f"path not allowed: {arg}")
    print(json.dumps(p, ensure_ascii=False, indent=2))
    if ask("この内容で実行しますか? [yes/N] ") != "yes":
        log_refusal(root, f"not approved: {p['id']}")
    reason = ask("承認の理由(一言): ").strip()
    if not reason:
        log_refusal(root, f"no reason given: {p['id']}")

    run_id = f"run-{datetime.now():%Y%m%d-%H%M%S-%f}"
    out = root / "runs" / run_id
    work = out / "work"
    work.mkdir(parents=True)
    inputs = {}
    for rel in p["inputs"]:  # keep a copy, not only the hash
        src = inside(root / p["input_dir"], rel)
        dst = work / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        inputs[rel] = sha256(dst)

    record = {
        "id": run_id, "type": "Run", "experiment": p["id"],
        "hypothesis": p["hypothesis"], "proposed_by": p["proposed_by"],
        "approval": {"by": os.environ.get("USER", "unknown"), "reason": reason,
                     "at": datetime.now().astimezone().isoformat()},
        "commands": p["commands"], "inputs": inputs,
        "environment": {"host": platform.node(), "os": platform.platform(),
                        "OMP_NUM_THREADS": os.environ.get("OMP_NUM_THREADS"),
                        "gmx_version": subprocess.run(
                            [GMX, "--version"], capture_output=True, text=True).stdout},
        "status": "ok",
    }
    with open(out / "run.log", "w") as log:
        for cmd in p["commands"]:
            log.write(f"$ {GMX} {' '.join(cmd)}\n")
            log.flush()
            rc = subprocess.run([GMX, *cmd], cwd=work, stdout=log, stderr=subprocess.STDOUT).returncode
            if rc != 0:
                record["status"] = f"failed (exit {rc}): {cmd[0]}"
                break
    record["outputs"] = {
        str(f.relative_to(work)): sha256(f)
        for f in sorted(work.rglob("*")) if f.is_file() and str(f.relative_to(work)) not in inputs
    }
    (out / "run.json").write_text(json.dumps(record, ensure_ascii=False, indent=2))
    commit(root, out, run_id)
    print(f"{run_id}: {record['status']}")
    return out


def commit(root, out, run_id):
    if not (root / ".git").exists():
        return
    files = [str(out / "run.json"), str(out / "run.log")]
    subprocess.run(["git", "add", "-f", *files], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", f"record {run_id}", "--", *files], cwd=root, check=True)


def verify(run_dir):
    run_dir = Path(run_dir)
    rec = json.loads((run_dir / "run.json").read_text())
    bad = [n for n, h in {**rec["inputs"], **rec["outputs"]}.items()
           if not (run_dir / "work" / n).is_file() or sha256(run_dir / "work" / n) != h]
    print("OK" if not bad else f"mismatch: {bad}")
    return not bad


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("run", "verify"):
        sys.exit(__doc__)
    if sys.argv[1] == "run":
        if not sys.stdin.isatty():
            sys.exit("refused: approval needs an interactive terminal")
        run(sys.argv[2])
    else:
        sys.exit(0 if verify(sys.argv[2]) else 1)
