import sys
import os
import time
import json
import random
import base64
from datetime import datetime, timezone
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import HOST, PORT, DEBUG, SORDI_IMAGES_DIR, SORDI_IMAGES2_DIR
from sentinel.models import parse_hazard_payload, TicketStatus
from sentinel.vlm_processor import extract_world_state, extract_world_state_from_base64
from safety.memory import init as init_memory, index_sordi_dataset, index_sops, get_stats as memory_stats
from safety.analyzer import analyze_violation
from safety.ticket_generator import generate_ticket
from safety.verifier import verify_resolution
from safety.sop_generator import generate_all_sops, list_available_sops

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

_class_to_images: dict[str, list[str]] = {}
_image_index_ready = False

IMG_DIRS = [
    SORDI_IMAGES_DIR,
    SORDI_IMAGES2_DIR,
]

INDEX_CACHE_FILE = os.path.join(os.path.dirname(SORDI_IMAGES_DIR), "class_image_index.json")


def _load_image_index():
    global _class_to_images, _image_index_ready
    if _image_index_ready:
        return

    if not os.path.exists(INDEX_CACHE_FILE):
        print(f"[ImageIndex] Cache not found. Run: python build_image_index.py")
        _image_index_ready = True
        return

    try:
        with open(INDEX_CACHE_FILE, "r", encoding="utf-8") as f:
            _class_to_images = json.load(f)
        total = sum(len(v) for v in _class_to_images.values())
        print(f"[ImageIndex] Loaded — {len(_class_to_images)} classes, {total} mappings")
    except (json.JSONDecodeError, IOError) as e:
        print(f"[ImageIndex] Failed to load cache: {e}")

    _image_index_ready = True


def find_reference_image(world_state: dict) -> str | None:
    _load_image_index()

    entities = world_state.get("entities", [])
    entity_classes = {e.get("class", "") for e in entities if e.get("class")}
    entity_classes.discard("worker")
    entity_classes.discard("")

    if not entity_classes or not _class_to_images:
        return None

    candidate_scores: dict[str, int] = {}

    for cls_name in entity_classes:
        matching_images = _class_to_images.get(cls_name, [])
        for img_id in matching_images:
            candidate_scores[img_id] = candidate_scores.get(img_id, 0) + 1

    if not candidate_scores:
        return None

    best_score = max(candidate_scores.values())
    top_candidates = [k for k, v in candidate_scores.items() if v == best_score]
    best_id = random.choice(top_candidates)

    print(f"[Image] Found {best_id} (matched {best_score}/{len(entity_classes)} classes, {len(top_candidates)} candidates)")
    return best_id

tickets_db: dict[str, dict] = {}
hazards_db: dict[str, dict] = {}
world_states_db: dict[str, dict] = {}
analytics = {
    "total_hazards_received": 0,
    "total_tickets_generated": 0,
    "total_verifications": 0,
    "total_vlm_extractions": 0,
    "tickets_by_threat_level": {1: 0, 2: 0, 3: 0, 4: 0, 5: 0},
    "tickets_by_status": {s.value: 0 for s in TicketStatus},
    "tickets_by_hazard_type": {},
    "avg_analysis_time_ms": 0,
    "total_analysis_time_ms": 0,
    "server_start_time": datetime.now(timezone.utc).isoformat(),
}


@app.route("/api/health", methods=["GET"])
def health_check():
    mem = memory_stats()
    sops = list_available_sops()
    return jsonify({
        "status": "healthy",
        "service": "SafeDeckAI — Safety Analyst (Service 2) v2",
        "version": "2.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "memory": mem,
        "sops_available": len(sops),
        "uptime_since": analytics["server_start_time"],
    })


@app.route("/api/stats", methods=["GET"])
def get_stats():
    status_counts = {s.value: 0 for s in TicketStatus}
    for ticket in tickets_db.values():
        st = ticket.get("status", "OPEN")
        if st in status_counts:
            status_counts[st] += 1
    analytics["tickets_by_status"] = status_counts

    return jsonify({
        "analytics": analytics,
        "active_tickets": sum(
            1 for t in tickets_db.values()
            if t.get("status") in ("OPEN", "IN_PROGRESS")
        ),
        "total_tickets": len(tickets_db),
        "memory": memory_stats(),
        "sops": list_available_sops(),
    })


@app.route("/api/hazard", methods=["POST"])
def receive_hazard():
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    data = request.get_json()

    try:
        hazard = parse_hazard_payload(data)
    except ValueError as e:
        return jsonify({"error": f"Invalid hazard payload: {str(e)}"}), 400

    if hazard["id"] in hazards_db:
        existing_ticket = None
        for ticket in tickets_db.values():
            if ticket.get("sourceViolationId") == hazard["id"]:
                existing_ticket = ticket
                break
        return jsonify({
            "message": "Hazard already processed",
            "violationId": hazard["id"],
            "ticket": existing_ticket,
        }), 200

    start_time = time.time()
    analysis = analyze_violation(hazard)
    analysis_time_ms = (time.time() - start_time) * 1000

    ticket = generate_ticket(hazard, analysis)

    hazards_db[hazard["id"]] = hazard
    tickets_db[ticket["ticketId"]] = ticket

    world_state = hazard.get("world_state", {})
    scene_id = world_state.get("scene_id", "")
    if scene_id:
        world_states_db[scene_id] = {
            "world_state": world_state,
            "ticket_id": ticket["ticketId"],
            "hazard_id": hazard["id"],
            "timestamp": hazard["timestamp"],
        }

    analytics["total_hazards_received"] += 1
    analytics["total_tickets_generated"] += 1
    threat = ticket["threatLevel"]
    analytics["tickets_by_threat_level"][threat] = analytics["tickets_by_threat_level"].get(threat, 0) + 1
    hazard_type = ticket.get("hazard", {}).get("type", "UNKNOWN")
    analytics["tickets_by_hazard_type"][hazard_type] = analytics["tickets_by_hazard_type"].get(hazard_type, 0) + 1
    analytics["tickets_by_status"]["OPEN"] = analytics["tickets_by_status"].get("OPEN", 0) + 1
    analytics["total_analysis_time_ms"] += analysis_time_ms
    analytics["avg_analysis_time_ms"] = analytics["total_analysis_time_ms"] / analytics["total_hazards_received"]

    print(f"\n[Hazard] {hazard['id']} → Ticket {ticket['ticketId']}")
    print(f"  Hazard  : {hazard_type}")
    print(f"  Zone    : {hazard['source']['zone']}")
    print(f"  Threat  : {threat} ({ticket['urgency']})")
    print(f"  Analysis: {analysis_time_ms:.0f}ms ({analysis.get('analysis_method', 'unknown')})")

    ref_image_id = find_reference_image(world_state)
    ref_image_url = f"http://127.0.0.1:{PORT}/api/images/{ref_image_id}" if ref_image_id else None
    ticket["referenceImageUrl"] = ref_image_url

    return jsonify({
        "message": "Hazard analyzed and ticket generated",
        "ticket": ticket,
        "analysisTimeMs": round(analysis_time_ms, 2),
        "referenceImageUrl": ref_image_url,
    }), 201




@app.route("/api/images/<image_id>", methods=["GET"])
def serve_image(image_id):
    safe_id = os.path.basename(image_id)
    for img_dir in IMG_DIRS:
        for ext in [".jpg", ".png"]:
            image_path = os.path.join(img_dir, f"{safe_id}{ext}")
            if os.path.exists(image_path):
                mime = "image/jpeg" if ext == ".jpg" else "image/png"
                return send_file(image_path, mimetype=mime)
    return jsonify({"error": "Image not found"}), 404


@app.route("/api/extract-world-state", methods=["POST"])
def extract_world_state_endpoint():
    content_type = request.content_type or ""

    if "multipart" in content_type:
        file = request.files.get("frame")
        zone = request.form.get("zone", "Unknown")
        if not file:
            return jsonify({"error": "No 'frame' file in request"}), 400
        image_bytes = file.read()
        world_state = extract_world_state(image_bytes, zone)
    elif "application/json" in content_type:
        data = request.get_json()
        frame_b64 = data.get("frame_base64", "")
        zone = data.get("zone", "Unknown")
        if not frame_b64:
            return jsonify({"error": "frame_base64 is required"}), 400
        world_state = extract_world_state_from_base64(frame_b64, zone)
    else:
        return jsonify({"error": "Send multipart/form-data with 'frame' or JSON with 'frame_base64'"}), 400

    analytics["total_vlm_extractions"] += 1

    scene_id = world_state.get("scene_id", "")
    if scene_id:
        world_states_db[scene_id] = {
            "world_state": world_state,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    return jsonify({
        "message": "World state extracted",
        "world_state": world_state,
    })


@app.route("/api/verify-resolution", methods=["POST"])
def verify_resolution_endpoint():
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    data = request.get_json()
    ticket_id = data.get("ticketId")

    if not ticket_id:
        return jsonify({"error": "ticketId is required"}), 400

    ticket = tickets_db.get(ticket_id)
    if not ticket:
        return jsonify({"error": f"Ticket not found: {ticket_id}"}), 404

    after_state = data.get("after_world_state")
    if not after_state:
        frame_b64 = data.get("frame_base64", "")
        zone = ticket.get("source", {}).get("zone", "Unknown")
        if frame_b64:
            after_state = extract_world_state_from_base64(frame_b64, zone)
        else:
            return jsonify({"error": "Provide after_world_state or frame_base64"}), 400

    hazard_id = ticket.get("sourceViolationId", "")
    before_state = {}
    hazard = hazards_db.get(hazard_id, {})
    if hazard:
        before_state = hazard.get("world_state", {})

    result = verify_resolution(before_state, after_state, ticket)

    now = datetime.now(timezone.utc).isoformat()
    ticket["verification"] = {
        "result": result,
        "verifiedAt": now,
        "technicianId": data.get("technicianId", "unknown"),
        "notes": data.get("notes", ""),
    }

    if result.get("verified"):
        ticket["status"] = TicketStatus.RESOLVED.value
        ticket["timeline"]["resolvedAt"] = now
        ticket["timeline"]["verifiedAt"] = now
    else:
        ticket["status"] = TicketStatus.AWAITING_VERIFICATION.value
        ticket["timeline"]["verifiedAt"] = now

    analytics["total_verifications"] += 1

    print(f"[Verify] Ticket {ticket_id} — {result.get('verdict', 'UNKNOWN')} ({result.get('recommendation', '')})")

    return jsonify({
        "message": f"Verification complete: {result.get('verdict', 'UNKNOWN')}",
        "verification": result,
        "ticket": ticket,
    })


@app.route("/api/tickets", methods=["GET"])
def list_tickets():
    status_filter = request.args.get("status", "").upper()
    threat_filter = request.args.get("threat_level", type=int)
    zone_filter = request.args.get("zone", "").strip()
    sort_field = request.args.get("sort", "createdAt")
    sort_order = request.args.get("order", "desc")

    results = list(tickets_db.values())

    if status_filter:
        results = [t for t in results if t.get("status") == status_filter]
    if threat_filter is not None:
        results = [t for t in results if t.get("threatLevel") == threat_filter]
    if zone_filter:
        results = [t for t in results if zone_filter.lower() in t.get("location", {}).get("zone", "").lower()]

    reverse = sort_order.lower() == "desc"
    if sort_field == "threatLevel":
        results.sort(key=lambda t: t.get("threatLevel", 0), reverse=reverse)
    else:
        results.sort(key=lambda t: t.get("createdAt", ""), reverse=reverse)

    return jsonify({"count": len(results), "tickets": results})


@app.route("/api/tickets/<ticket_id>", methods=["GET"])
def get_ticket(ticket_id):
    ticket = tickets_db.get(ticket_id)
    if not ticket:
        return jsonify({"error": f"Ticket not found: {ticket_id}"}), 404
    return jsonify(ticket)


@app.route("/api/tickets/<ticket_id>", methods=["PATCH"])
def update_ticket(ticket_id):
    ticket = tickets_db.get(ticket_id)
    if not ticket:
        return jsonify({"error": f"Ticket not found: {ticket_id}"}), 404

    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 400

    data = request.get_json()
    new_status = data.get("status", "").upper()

    valid_statuses = [s.value for s in TicketStatus]
    if new_status not in valid_statuses:
        return jsonify({"error": f"Invalid status. Must be one of: {valid_statuses}"}), 400

    old_status = ticket["status"]
    ticket["status"] = new_status

    now = datetime.now(timezone.utc).isoformat()
    if new_status == "RESOLVED":
        ticket["timeline"]["resolvedAt"] = now
    elif new_status == "AWAITING_VERIFICATION":
        ticket["timeline"]["resolvedAt"] = now

    if "assignedTo" in data:
        ticket["assignedTo"] = data["assignedTo"]

    if "notes" in data:
        if "resolutionNotes" not in ticket:
            ticket["resolutionNotes"] = []
        ticket["resolutionNotes"].append({
            "timestamp": now,
            "note": data["notes"],
            "statusChange": f"{old_status} → {new_status}",
        })

    return jsonify({"message": f"Ticket updated: {old_status} → {new_status}", "ticket": ticket})


@app.route("/api/memory/search", methods=["GET"])
def search_memory():
    query = request.args.get("q", "").strip()
    limit = request.args.get("limit", 5, type=int)

    if not query:
        return jsonify({"error": "Query parameter 'q' is required"}), 400

    fake_state = {
        "entities": [{"class": w} for w in query.split()],
        "risk_assessment": {"detected_hazards": [], "reasoning": query},
    }

    results = query_similar_scenes(fake_state, top_k=limit)

    return jsonify({"query": query, "count": len(results), "results": results})


@app.route("/api/sops", methods=["GET"])
def get_sops():
    return jsonify({"sops": list_available_sops()})


@app.route("/api/sops/generate", methods=["POST"])
def trigger_sop_generation():
    generated = generate_all_sops()
    return jsonify({
        "message": f"Generated {len(generated)} SOPs",
        "files": [os.path.basename(f) for f in generated],
    })


@app.route("/api/memory/index", methods=["POST"])
def trigger_indexing():
    data = request.get_json() if request.is_json else {}
    max_scenes = data.get("max_scenes")

    scenes = index_sordi_dataset(max_scenes=max_scenes)
    sops = index_sops()

    return jsonify({
        "message": "Indexing complete",
        "scenes_indexed": scenes,
        "sop_chunks_indexed": sops,
    })


def init_app():
    print("=" * 60)
    print("  SafeDeckAI — Service 2: The Safety Analyst v2")
    print("  SORDI-Powered | ChromaDB Memory | Closed-Loop")
    print("=" * 60)
    print()

    init_memory()

    _load_image_index()

    sops = list_available_sops()
    print(f"\n  SOPs available: {len(sops)}")

    mem = memory_stats()
    print(f"  SORDI scenes  : {mem.get('scenes_count', 0)}")
    print(f"  SOP chunks    : {mem.get('sops_count', 0)}")

    print(f"\n  Server : http://{HOST}:{PORT}")
    print(f"  Debug  : {DEBUG}")
    print()
    print("  Endpoints:")
    print("    POST   /api/hazard                — Receive hazard (world state)")
    print("    POST   /api/extract-world-state   — VLM frame → world state")
    print("    POST   /api/verify-resolution     — Closed-loop verification")
    print("    GET    /api/tickets               — List tickets")
    print("    GET    /api/tickets/<id>           — Get ticket")
    print("    PATCH  /api/tickets/<id>           — Update ticket")
    print("    GET    /api/health                 — Health check")
    print("    GET    /api/stats                  — System stats")
    print("    GET    /api/memory/search          — Search SORDI memory")
    print("    POST   /api/memory/index           — Index SORDI + SOPs")
    print("    GET    /api/sops                   — List SOPs")
    print("    POST   /api/sops/generate          — Generate SOPs via Gemini")
    print()
    print("=" * 60)


if __name__ == "__main__":
    init_app()
    app.run(host=HOST, port=PORT, debug=DEBUG)
