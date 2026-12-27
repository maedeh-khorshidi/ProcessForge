from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from generate_event_log import generate_log
from discover_with_pm4py import discover
from build_advanced_bpmn import build_bpmn, validate_bpmn

def main():
    out = ROOT / "data" / "output"
    out.mkdir(parents=True, exist_ok=True)

    print("\n[1/4] Generating synthetic procurement event log...")
    csv_path, xes_path, count = generate_log(out, traces=240, seed=42)
    print(f"  Created {count} cases")
    print(f"  CSV: {csv_path}")
    print(f"  XES: {xes_path}")

    print("\n[2/4] Running PM4Py process discovery...")
    discovered_path = discover(xes_path, out)
    print(f"  Discovered BPMN: {discovered_path}")

    print("\n[3/4] Building advanced BPMN 2.0 reference model...")
    advanced_path = build_bpmn(out)
    print(f"  Advanced BPMN: {advanced_path}")

    print("\n[4/4] Validating advanced BPMN XML...")
    report = validate_bpmn(advanced_path, out)
    print(report)
    print("\nDONE. Start the viewer with: python -m http.server 8000")

if __name__ == "__main__":
    main()
