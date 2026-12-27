
from pathlib import Path
from datetime import datetime, timedelta, timezone
import random
import csv

ACTIVITY = "concept:name"
CASE = "case:concept:name"
TIME = "time:timestamp"


def generate_log(output_dir: Path, traces=240, seed=42):
    try:
        import pm4py
        import pandas as pd
        from pm4py.objects.log.obj import EventLog, Trace, Event

    except ImportError as exc:
        raise RuntimeError(
            "PM4Py یا Pandas نصب نیست. "
            "دستور pip install -r requirements.txt را اجرا کن."
        ) from exc

    random.seed(seed)
    rows = []

    base = datetime(
        2026, 1, 1, 8, 0,
        tzinfo=timezone.utc
    )

    # --------------------------------------------------
    # 1. Generate synthetic procurement event log
    # --------------------------------------------------

    for i in range(1, traces + 1):
        case_id = f"PR-{i:04d}"

        t = base + timedelta(
            minutes=random.randint(0, 60 * 24 * 50)
        )

        events = []

        def add(name, low=5, high=90):
            nonlocal t

            t += timedelta(
                minutes=random.randint(low, high)
            )

            events.append((name, t))

        # Submit and initial review
        add("Submit purchase request")
        add("Initial procurement review")

        # Warehouse inventory check
        inventory = random.choices(
            ["available", "unavailable"],
            weights=[0.18, 0.82]
        )[0]

        add("Check warehouse stock")

        if inventory == "available":
            add("Issue from warehouse")
            add("Close request")

        else:
            # Budget check
            add("Check budget")

            budget = random.choices(
                ["approved", "rejected"],
                weights=[0.86, 0.14]
            )[0]

            if budget == "rejected":
                add("Reject request")
                add("Notify requester")

            else:
                # Approval process
                add("Route for approvals")

                approvers = random.choice([1, 2, 3])

                for n in range(approvers):
                    add(f"Manager approval {n + 1}")

                outcome = random.choices(
                    ["approved", "rejected", "escalated"],
                    [0.78, 0.12, 0.10]
                )[0]

                if outcome == "rejected":
                    add("Reject request")
                    add("Notify requester")

                else:
                    if outcome == "escalated":
                        add("Escalate approval")
                        add("Senior manager approval")

                    # Supplier inquiry
                    add("Prepare supplier inquiry")

                    supplier_count = random.choice([2, 3, 4])

                    for n in range(supplier_count):
                        add(f"Send RFQ to supplier {n + 1}")

                        if random.random() < 0.82:
                            add(
                                f"Receive quotation from supplier {n + 1}"
                            )

                    add("Compare quotations")

                    supplier_result = random.choices(
                        ["selected", "timeout", "cancelled"],
                        [0.82, 0.11, 0.07]
                    )[0]

                    if supplier_result == "timeout":
                        add("Send reminder")

                        if random.random() < 0.55:
                            add("Receive late quotation")
                            add("Compare quotations")
                        else:
                            add("Cancel request")

                    elif supplier_result == "cancelled":
                        add("Cancel request")

                    else:
                        add("Select supplier")
                        add("Create purchase order")

                        # Order creation error handling
                        if random.random() < 0.08:
                            add("Handle order creation error")
                            add("Retry purchase order")

                        # Equipment delivery
                        add("Receive equipment")

                        if random.random() < 0.13:
                            add("Report delivery discrepancy")
                            add("Resolve delivery discrepancy")

                        add("Inspect equipment")
                        add("Record delivery")
                        add("Close request")

        # Add generated events to the main dataset
        for activity, timestamp in events:
            rows.append({
                CASE: case_id,
                ACTIVITY: activity,
                TIME: timestamp.isoformat()
            })

    # --------------------------------------------------
    # 2. Export CSV
    # --------------------------------------------------

    output_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "procurement_events.csv"

    with csv_path.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[CASE, ACTIVITY, TIME]
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"  Created {traces} cases")
    print(f"  Total events: {len(rows)}")
    print(f"  CSV: {csv_path}")

    # --------------------------------------------------
    # 3. Build XES EventLog explicitly
    # --------------------------------------------------

    df = pd.DataFrame(rows)

    df[TIME] = pd.to_datetime(
        df[TIME],
        utc=True
    )

    event_log = EventLog()

    for case_id, group in df.groupby(
        CASE,
        sort=False
    ):

        trace = Trace(
            attributes={
                "concept:name": str(case_id)
            }
        )

        group = group.sort_values(TIME)

        for _, row in group.iterrows():

            event = Event({
                ACTIVITY: str(row[ACTIVITY]),
                TIME: row[TIME].to_pydatetime()
            })

            trace.append(event)

        event_log.append(trace)

    # --------------------------------------------------
    # 4. Export XES
    # --------------------------------------------------

    xes_path = output_dir / "procurement_events.xes"

    pm4py.write_xes(
        event_log,
        str(xes_path)
    )

    print(f"  XES: {xes_path}")

    # --------------------------------------------------
    # 5. Verify exported XES
    # --------------------------------------------------

    check_df = pm4py.read_xes(str(xes_path))

    total_events = len(check_df)
    total_cases = check_df[CASE].nunique()

    print(f"  Verified XES cases: {total_cases}")
    print(f"  Verified XES events: {total_events}")

    if total_cases != traces:
        raise ValueError(
            f"Expected {traces} cases, "
            f"but found {total_cases}"
        )

    if total_events != len(rows):
        raise ValueError(
            f"Expected {len(rows)} events, "
            f"but found {total_events}"
        )

    print("  XES validation: PASS")

    return csv_path, xes_path, traces

