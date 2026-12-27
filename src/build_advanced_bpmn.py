from pathlib import Path
import xml.etree.ElementTree as ET

BPMN = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMNDI = "http://www.omg.org/spec/BPMN/20100524/DI"
DC = "http://www.omg.org/spec/DD/20100524/DC"
DI = "http://www.omg.org/spec/DD/20100524/DI"
ET.register_namespace("bpmn", BPMN)
ET.register_namespace("bpmndi", BPMNDI)
ET.register_namespace("dc", DC)
ET.register_namespace("di", DI)

def q(ns, tag):
    return f"{{{ns}}}{tag}"

def build_bpmn(output_dir: Path) -> Path:
    defs = ET.Element(q(BPMN, "definitions"), {
        "id": "Definitions_Procurement",
        "targetNamespace": "https://example.org/procurement",
        "exporter": "Advanced Procurement Demo",
        "exporterVersion": "1.0"
    })
    ET.SubElement(defs, q(BPMN, "message"), {"id": "Message_Quotation", "name": "Supplier quotation"})
    ET.SubElement(defs, q(BPMN, "message"), {"id": "Message_Cancel", "name": "Cancellation request"})
    ET.SubElement(defs, q(BPMN, "error"), {"id": "Error_Order", "name": "Purchase order creation error", "errorCode": "ORDER_CREATE_FAILED"})
    ET.SubElement(defs, q(BPMN, "escalation"), {"id": "Escalation_Approval", "name": "Approval overdue", "escalationCode": "APPROVAL_OVERDUE"})

    proc = ET.SubElement(defs, q(BPMN, "process"), {
        "id": "Process_Procurement",
        "name": "Purchase request and equipment procurement",
        "isExecutable": "false"
    })

    # Main flow nodes
    nodes = [
        ("start", "startEvent", "Start request", (80, 260, 36, 36)),
        ("submit", "userTask", "Submit purchase request", (160, 245, 130, 66)),
        ("review", "userTask", "Initial procurement review", (340, 245, 150, 66)),
        ("stock", "serviceTask", "Check warehouse stock", (540, 245, 140, 66)),
        ("stockgw", "exclusiveGateway", "Stock available?", (740, 257, 50, 50)),
        ("issue", "userTask", "Issue from warehouse", (870, 120, 140, 66)),
        ("budget", "serviceTask", "Check budget", (870, 245, 130, 66)),
        ("budgetgw", "exclusiveGateway", "Budget approved?", (1060, 253, 50, 50)),
        ("reject", "userTask", "Reject and notify requester", (1190, 390, 160, 66)),
        ("parallel", "parallelGateway", "Start parallel approvals", (1200, 245, 50, 50)),
        ("approval", "userTask", "Manager approval", (1320, 235, 140, 66)),
        ("supplier_sub", "subProcess", "Supplier evaluation", (1530, 205, 260, 160)),
        ("eventgw", "eventBasedGateway", "Wait for supplier response or timeout", (1850, 255, 50, 50)),
        ("quotation", "intermediateCatchEvent", "Quotation received", (1970, 180, 36, 36)),
        ("timeout", "intermediateCatchEvent", "Quotation deadline reached", (1970, 330, 36, 36)),
        ("compare", "userTask", "Compare quotations", (2070, 165, 150, 66)),
        ("remind", "sendTask", "Send supplier reminder", (2070, 330, 150, 66)),
        ("selectgw", "exclusiveGateway", "Valid quotation received?", (2280, 250, 50, 50)),
        ("cancel", "userTask", "Cancel request", (2410, 390, 130, 66)),
        ("order", "serviceTask", "Create purchase order", (2410, 230, 150, 66)),
        ("receive", "userTask", "Receive equipment", (2630, 230, 140, 66)),
        ("inspect", "userTask", "Inspect equipment", (2840, 230, 140, 66)),
        ("delivery", "userTask", "Record delivery", (3050, 230, 130, 66)),
        ("end", "endEvent", "Request completed", (3260, 245, 36, 36)),
    ]

    elem = {}
    for key, typ, name, _ in nodes:
        el = ET.SubElement(proc, q(BPMN, typ), {"id": key, "name": name})
        elem[key] = el

    # Event definitions
    ET.SubElement(elem["quotation"], q(BPMN, "messageEventDefinition"), {"messageRef": "Message_Quotation"})
    ET.SubElement(elem["timeout"], q(BPMN, "timerEventDefinition"))
    ET.SubElement(elem["timeout"].find(q(BPMN, "timerEventDefinition")), q(BPMN, "timeDuration")).text = "PT48H"

    # Multi-instance approval and quotation collection.
    multi = ET.SubElement(elem["approval"], q(BPMN, "multiInstanceLoopCharacteristics"), {
        "isSequential": "false",
        "behavior": "All"
    })
    ET.SubElement(multi, q(BPMN, "loopCardinality")).text = "3"
    ET.SubElement(multi, q(BPMN, "loopDataInputRef")).text = "approvalParticipants"

    # Supplier sub-process internal flow
    sub = elem["supplier_sub"]
    s1 = ET.SubElement(sub, q(BPMN, "startEvent"), {"id": "supplierStart", "name": "Start supplier evaluation"})
    s2 = ET.SubElement(sub, q(BPMN, "sendTask"), {"id": "sendRFQ", "name": "Send RFQ to suppliers"})
    s2multi = ET.SubElement(s2, q(BPMN, "multiInstanceLoopCharacteristics"), {"isSequential": "false", "behavior": "All"})
    ET.SubElement(s2multi, q(BPMN, "loopCardinality")).text = "3"
    ET.SubElement(s2multi, q(BPMN, "loopDataInputRef")).text = "supplierList"
    s3 = ET.SubElement(sub, q(BPMN, "receiveTask"), {"id": "receiveQuotes", "name": "Collect supplier quotations"})
    s3multi = ET.SubElement(s3, q(BPMN, "multiInstanceLoopCharacteristics"), {"isSequential": "false", "behavior": "All"})
    ET.SubElement(s3multi, q(BPMN, "loopCardinality")).text = "3"
    ET.SubElement(s3multi, q(BPMN, "loopDataInputRef")).text = "supplierList"
    s4 = ET.SubElement(sub, q(BPMN, "endEvent"), {"id": "supplierEnd", "name": "Evaluation prepared"})
    for fid, source, target in [
        ("sf1", "supplierStart", "sendRFQ"),
        ("sf2", "sendRFQ", "receiveQuotes"),
        ("sf3", "receiveQuotes", "supplierEnd")
    ]:
        ET.SubElement(sub, q(BPMN, "sequenceFlow"), {"id": fid, "sourceRef": source, "targetRef": target})

    # Boundary events: timer and escalation on approval, error on order creation.
    timer = ET.SubElement(proc, q(BPMN, "boundaryEvent"), {
        "id": "approvalTimer", "name": "Approval timeout",
        "attachedToRef": "approval", "cancelActivity": "true"
    })
    ET.SubElement(timer, q(BPMN, "timerEventDefinition"))
    ET.SubElement(timer.find(q(BPMN, "timerEventDefinition")), q(BPMN, "timeDuration")).text = "PT24H"

    escalation = ET.SubElement(proc, q(BPMN, "boundaryEvent"), {
        "id": "approvalEscalation", "name": "Escalate overdue approval",
        "attachedToRef": "approval", "cancelActivity": "false"
    })
    ET.SubElement(escalation, q(BPMN, "escalationEventDefinition"), {"escalationRef": "Escalation_Approval"})

    error_boundary = ET.SubElement(proc, q(BPMN, "boundaryEvent"), {
        "id": "orderError", "name": "Order creation failed",
        "attachedToRef": "order", "cancelActivity": "true"
    })
    ET.SubElement(error_boundary, q(BPMN, "errorEventDefinition"), {"errorRef": "Error_Order"})

    # Event subprocess for cancellation. Non-interrupting start to illustrate event sub-process.
    event_sub = ET.SubElement(proc, q(BPMN, "subProcess"), {
        "id": "cancellationEventSubprocess",
        "name": "Cancellation event sub-process",
        "triggeredByEvent": "true"
    })
    ev_start = ET.SubElement(event_sub, q(BPMN, "startEvent"), {
        "id": "cancelEventStart", "name": "Cancellation message", "isInterrupting": "false"
    })
    ET.SubElement(ev_start, q(BPMN, "messageEventDefinition"), {"messageRef": "Message_Cancel"})
    ev_task = ET.SubElement(event_sub, q(BPMN, "serviceTask"), {"id": "processCancellation", "name": "Process cancellation"})
    ev_end = ET.SubElement(event_sub, q(BPMN, "endEvent"), {"id": "cancelEventEnd", "name": "Cancellation recorded"})
    ET.SubElement(event_sub, q(BPMN, "sequenceFlow"), {"id": "csf1", "sourceRef": "cancelEventStart", "targetRef": "processCancellation"})
    ET.SubElement(event_sub, q(BPMN, "sequenceFlow"), {"id": "csf2", "sourceRef": "processCancellation", "targetRef": "cancelEventEnd"})

    # Main sequence flows
    flows = [
        ("f1","start","submit"), ("f2","submit","review"), ("f3","review","stock"),
        ("f4","stock","stockgw"), ("f5","stockgw","issue"), ("f6","issue","end"),
        ("f7","stockgw","budget"), ("f8","budget","budgetgw"), ("f9","budgetgw","reject"),
        ("f10","reject","end"), ("f11","budgetgw","parallel"), ("f12","parallel","approval"),
        ("f13","approval","supplier_sub"), ("f14","supplier_sub","eventgw"),
        ("f15","eventgw","quotation"), ("f16","eventgw","timeout"),
        ("f17","quotation","compare"), ("f18","timeout","remind"), ("f19","remind","eventgw"),
        ("f20","compare","selectgw"), ("f21","selectgw","cancel"), ("f22","selectgw","order"),
        ("f23","order","receive"), ("f24","receive","inspect"), ("f25","inspect","delivery"),
        ("f26","delivery","end"),
    ]
    for fid, source, target in flows:
        ET.SubElement(proc, q(BPMN, "sequenceFlow"), {"id": fid, "sourceRef": source, "targetRef": target})

    # Boundary outgoing flows
    for fid, source, target in [
        ("f27","approvalTimer","reject"),
        ("f28","approvalEscalation","approval"),
        ("f29","orderError","order"),
    ]:
        ET.SubElement(proc, q(BPMN, "sequenceFlow"), {"id": fid, "sourceRef": source, "targetRef": target})

    # BPMN DI: explicit positions to avoid the all-at-origin overlap.
    diagram = ET.SubElement(defs, q(BPMNDI, "BPMNDiagram"), {"id": "BPMNDiagram_Procurement"})
    plane = ET.SubElement(diagram, q(BPMNDI, "BPMNPlane"), {
        "id": "BPMNPlane_Procurement", "bpmnElement": "Process_Procurement"
    })
    positions = {key: pos for key, _, _, pos in nodes}
    positions.update({
        "approvalTimer": (1370, 310, 36, 36),
        "approvalEscalation": (1420, 310, 36, 36),
        "orderError": (2470, 300, 36, 36),
        "cancellationEventSubprocess": (180, 520, 360, 110),
    })
    for key, pos in positions.items():
        shape = ET.SubElement(plane, q(BPMNDI, "BPMNShape"), {
            "id": f"{key}_di", "bpmnElement": key,
            "isExpanded": "true" if key in ("supplier_sub", "cancellationEventSubprocess") else "false"
        })
        x, y, w, h = pos
        ET.SubElement(shape, q(DC, "Bounds"), {
            "x": str(x), "y": str(y), "width": str(w), "height": str(h)
        })

    # Add DI shapes for subprocess internals (compact inset).
    internal_positions = {
        "supplierStart": (1550, 265, 30, 30),
        "sendRFQ": (1600, 250, 100, 55),
        "receiveQuotes": (1680, 250, 100, 55),
        "supplierEnd": (1760, 265, 30, 30),
        "cancelEventStart": (205, 555, 30, 30),
        "processCancellation": (270, 545, 150, 55),
        "cancelEventEnd": (450, 555, 30, 30),
    }
    for key, (x,y,w,h) in internal_positions.items():
        shape = ET.SubElement(plane, q(BPMNDI, "BPMNShape"), {"id": f"{key}_di", "bpmnElement": key})
        ET.SubElement(shape, q(DC, "Bounds"), {"x":str(x),"y":str(y),"width":str(w),"height":str(h)})

    # DI edges with simple orthogonal routing.
    node_centers = {k: (x+w/2, y+h/2) for k,(x,y,w,h) in positions.items() if k in elem}
    node_boxes = {k: pos for k,pos in positions.items() if k in elem}
    flow_lookup = {fid:(s,t) for fid,s,t in flows}
    flow_lookup.update({"f27":("approvalTimer","reject"),"f28":("approvalEscalation","approval"),"f29":("orderError","order")})
    for fid, source, target in flows + [("f27","approvalTimer","reject"),("f28","approvalEscalation","approval"),("f29","orderError","order")]:
        if source not in positions or target not in positions:
            continue
        sx, sy, sw, sh = positions[source]
        tx, ty, tw, th = positions[target]
        # Start/end from closest horizontal sides; orthogonal midpoint.
        start = (sx + sw, sy + sh/2)
        end = (tx, ty + th/2)
        midx = (start[0] + end[0]) / 2
        edge = ET.SubElement(plane, q(BPMNDI, "BPMNEdge"), {
            "id": f"{fid}_di", "bpmnElement": fid
        })
        for x,y in [start, (midx,start[1]), (midx,end[1]), end]:
            ET.SubElement(edge, q(DI, "waypoint"), {"x":str(x),"y":str(y)})

    # DI for nested sequence flows
    for fid, s, t in [("sf1","supplierStart","sendRFQ"),("sf2","sendRFQ","receiveQuotes"),("sf3","receiveQuotes","supplierEnd"),
                      ("csf1","cancelEventStart","processCancellation"),("csf2","processCancellation","cancelEventEnd")]:
        pmap = internal_positions
        sx,sy,sw,sh = pmap[s]; tx,ty,tw,th = pmap[t]
        edge = ET.SubElement(plane, q(BPMNDI, "BPMNEdge"), {"id":f"{fid}_di","bpmnElement":fid})
        ET.SubElement(edge, q(DI,"waypoint"), {"x":str(sx+sw),"y":str(sy+sh/2)})
        ET.SubElement(edge, q(DI,"waypoint"), {"x":str(tx),"y":str(ty+th/2)})

    output = output_dir / "advanced_procurement.bpmn"
    ET.indent(defs, space="  ")
    ET.ElementTree(defs).write(output, encoding="utf-8", xml_declaration=True)
    return output

def validate_bpmn(bpmn_path: Path, output_dir: Path) -> str:
    tree = ET.parse(bpmn_path)
    root = tree.getroot()
    counts = {}
    for tag in [
        "process", "startEvent", "endEvent", "task", "userTask", "serviceTask",
        "sendTask", "receiveTask", "exclusiveGateway", "parallelGateway",
        "eventBasedGateway", "intermediateCatchEvent", "boundaryEvent",
        "subProcess", "multiInstanceLoopCharacteristics", "sequenceFlow"
    ]:
        counts[tag] = len(root.findall(f".//{q(BPMN, tag)}"))

    ids = [el.attrib["id"] for el in root.iter() if "id" in el.attrib]
    duplicate_ids = sorted({x for x in ids if ids.count(x) > 1})
    shapes = root.findall(f".//{q(BPMNDI, 'BPMNShape')}")
    edges = root.findall(f".//{q(BPMNDI, 'BPMNEdge')}")
    report_lines = [
        "Advanced Procurement BPMN validation",
        f"XML parse: PASS",
        f"Unique IDs: {'PASS' if not duplicate_ids else 'FAIL'}",
        f"Duplicate IDs: {duplicate_ids}",
        f"BPMNShape count: {len(shapes)}",
        f"BPMNEdge count: {len(edges)}",
        "Element counts:"
    ]
    report_lines.extend(f"  {k}: {v}" for k,v in counts.items())
    report = "\n".join(report_lines)
    (output_dir / "validation_report.txt").write_text(report, encoding="utf-8")
    return report
