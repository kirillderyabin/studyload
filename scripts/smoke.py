"""Check the public CLI and the demo report against known expected results."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def run_cli(source, destination):
    return subprocess.run(
        [sys.executable, str(ROOT / "studyload.py"), "--input", str(source), "--output", str(destination)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
    )


def verify_demo(output):
    plan = json.loads((output / "plan.json").read_text(encoding="utf-8"))
    report = (output / "report.md").read_text(encoding="utf-8")
    expected = [
        [("calc", 90)],
        [("calc", 10), ("python", 50)],
        [],
        [("english", 60), ("git", 30)],
        [("git", 100)],
    ]
    actual = [[(item["id"], item["minutes"]) for item in day["sessions"]] for day in plan["schedule"]]
    check(actual == expected, f"Unexpected demo schedule: {actual!r}")
    check((plan["planned_minutes"], plan["total_minutes"]) == (340, 370), "Incorrect totals")
    risks = [(risk["id"], risk["missing_minutes"]) for risk in plan["risks"]]
    check(risks == [("python", 30)], f"Unexpected demo risks: {risks!r}")
    check(
        "340 из 370 мин" in report and "не хватает **30 мин** до 2026-12-02" in report,
        "Markdown report does not show the expected totals and risk",
    )
    print("Demo report: 340/370 minutes planned and a 30-minute Python deadline shortfall.")


def main():
    if len(sys.argv) == 2:
        verify_demo(Path(sys.argv[1]))
        return

    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary)
        output = directory / "valid"
        run = run_cli(ROOT / "data" / "demo.json", output)
        check(run.returncode == 0, f"CLI failed: {run.stderr}")
        verify_demo(output)
        first_run = {file.name: file.read_bytes() for file in output.iterdir()}
        run = run_cli(ROOT / "data" / "demo.json", output)
        check(run.returncode == 0, f"CLI failed on repeat: {run.stderr}")
        check(first_run == {file.name: file.read_bytes() for file in output.iterdir()}, "Outputs changed on repeat")
        print("Repeat run: both output files are byte-identical.")

        bad_input = directory / "invalid.json"
        bad_input.write_text('{"capacity": {"2026-12-01": -1}, "assignments": []}', encoding="utf-8")
        bad_output = directory / "invalid"
        run = run_cli(bad_input, bad_output)
        check(run.returncode == 2, f"Expected exit code 2, received {run.returncode}")
        check("capacity[2026-12-01]" in run.stderr, f"Missing diagnostic: {run.stderr!r}")
        check(not bad_output.exists(), "Invalid input created an output directory")
        print("Invalid input: exit code 2, field-level diagnostic, and no output files.")


if __name__ == "__main__":
    main()
