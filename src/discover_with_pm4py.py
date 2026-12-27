from pathlib import Path

def discover(xes_path: Path, output_dir: Path) -> Path:
    import pm4py
    from pm4py.objects.bpmn.exporter import exporter as bpmn_exporter

    log = pm4py.read_xes(str(xes_path))
    print(f"  Loaded {len(log)} traces from XES")

    tree = pm4py.discover_process_tree_inductive(log)
    bpmn = pm4py.convert_to_bpmn(tree)

    target = output_dir / "discovered_process.bpmn"
    bpmn_exporter.apply(bpmn, str(target))
    return target
