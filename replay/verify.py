"""Verify the saved numerical record offline. Run without -O."""
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
S1 = HERE.parent / "evaluations/2026-11-03"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def run(script, *args):
    subprocess.run([sys.executable, "-I" if script.parent == S1 else "-E",
                    "-B", "-X", "utf8", script.name, *args], cwd=script.parent,
                   check=True)


def main():
    if not __debug__ or sys.version_info < (3, 12):
        sys.exit("Use CPython 3.12+ without -O.")
    files = load(HERE / "manifest.json")
    for name, digest in files.items():
        if sha256((HERE / name).read_bytes()).hexdigest() != digest:
            sys.exit("FAIL: checksum mismatch: " + name)
    print(f"Verified {len(files)} supplement files.", flush=True)
    run(HERE / "s1-frame/check_screening.py")
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "results.json"
        run(S1 / "reproduce_analysis.py", "--output", output)
        assert load(output) == load(HERE / "s1-frame/replay.json"), "S1 JSON mismatch"
    run(HERE / "recheck.py")
    run(HERE / "window.py")
    run(HERE / "s2-s5/check_s2_s5.py")
    s6 = load(HERE / "s6.json")
    assert s6["search"]["reported_median_seconds_saved_vs_manual_steam"] == 50
    assert not s6["search"]["individual_search_times_available"]
    medians = s6["submission"]["median_seconds"]
    for key, delta in [("submit_a_lead", "15.1"),
                       ("submit_evidence_sufficiency_decision", "-15.4")]:
        pair = medians[key]
        assert Decimal(str(pair["PatchCheck"])) - Decimal(str(pair["plain"])) == Decimal(delta)
    print("PASS: S6 reported summary arithmetic only.", flush=True)
    run(HERE / "queues.py")
    run(HERE / "diagnostics.py")
    print("PASS: saved records only. No new retrieval, model calls or human judgments.")


if __name__ == "__main__":
    main()
