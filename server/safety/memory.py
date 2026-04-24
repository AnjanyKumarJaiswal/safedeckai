import json
import os
import sys
import hashlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import (
    CHROMA_DIR,
    SORDI_LABELS_DIR,
    SORDI_CLASSES_FILE,
    SOP_DIR,
)

_chroma_client = None
_scenes_collection = None
_sops_collection = None
_initialized = False

try:
    import chromadb
    _chroma_available = True
except ImportError:
    _chroma_available = False
    print("[Memory] chromadb not installed")


def init():
    global _chroma_client, _scenes_collection, _sops_collection, _initialized
    if _initialized:
        return

    if not _chroma_available:
        print("[Memory] ChromaDB not available — skipping")
        _initialized = True
        return

    os.makedirs(CHROMA_DIR, exist_ok=True)

    _chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)

    _scenes_collection = _chroma_client.get_or_create_collection(
        name="sordi_scenes",
        metadata={"description": "SORDI industrial scene embeddings"},
    )

    _sops_collection = _chroma_client.get_or_create_collection(
        name="safety_sops",
        metadata={"description": "Standard Operating Procedure chunks"},
    )

    _initialized = True
    print(f"[Memory] ChromaDB initialized at {CHROMA_DIR}")
    print(f"  Scenes collection : {_scenes_collection.count()} documents")
    print(f"  SOPs collection   : {_sops_collection.count()} documents")


def index_sordi_dataset(batch_size: int = 200, max_scenes: int = None):
    init()
    if not _scenes_collection:
        return 0

    existing = _scenes_collection.count()
    if existing > 0:
        print(f"[Memory] SORDI scenes already indexed ({existing} documents)")
        return existing

    if not os.path.exists(SORDI_LABELS_DIR):
        print(f"[Memory] Labels dir not found: {SORDI_LABELS_DIR}")
        return 0

    classes_map = {}
    if os.path.exists(SORDI_CLASSES_FILE):
        with open(SORDI_CLASSES_FILE, "r", encoding="utf-8") as f:
            for c in json.load(f):
                classes_map[c["Id"]] = c["Name"]

    label_files = sorted([
        f for f in os.listdir(SORDI_LABELS_DIR) if f.endswith(".json")
    ])

    if max_scenes:
        label_files = label_files[:max_scenes]

    total = len(label_files)
    print(f"[Memory] Indexing {total} SORDI scenes...")

    indexed = 0
    batch_ids = []
    batch_docs = []
    batch_metas = []

    for i, filename in enumerate(label_files):
        filepath = os.path.join(SORDI_LABELS_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                annotations = json.load(f)
        except (json.JSONDecodeError, IOError):
            continue

        if not annotations:
            continue

        object_counts = {}
        object_classes = set()
        for ann in annotations:
            cls_name = ann.get("ObjectClassName", "unknown")
            object_classes.add(cls_name)
            object_counts[cls_name] = object_counts.get(cls_name, 0) + 1

        scene_text = _build_scene_description(object_counts, object_classes)
        scene_id = filename.replace(".json", "")
        doc_id = f"sordi-{scene_id}"

        has_safety = bool(object_classes & {
            "safety_gate", "guard_railing", "metal_railing",
            "safety_cone", "spring_post", "safety_glove",
            "safety_goggles", "first_aid_box",
        })
        has_vehicles = bool(object_classes & {
            "forklift", "car", "scooter", "tugger_train",
            "tugger_cart", "bicycle", "tricycle", "str",
        })
        has_tools = bool(object_classes & {
            "chainsaw", "axe", "cutter", "power_drill",
            "hacksaw", "toolsaw", "hammer", "wrench",
        })
        has_signs = bool(object_classes & {
            "exit_sign", "stop_sign", "wet_floor_sign",
            "walking_marking", "forklift_marking",
            "fire_extinguisher_sign", "first_aid_sign",
        })

        metadata = {
            "scene_id": scene_id,
            "object_count": len(annotations),
            "unique_classes": len(object_classes),
            "classes_list": ",".join(sorted(object_classes)),
            "has_safety_equipment": has_safety,
            "has_vehicles": has_vehicles,
            "has_tools": has_tools,
            "has_signs": has_signs,
        }

        batch_ids.append(doc_id)
        batch_docs.append(scene_text)
        batch_metas.append(metadata)

        if len(batch_ids) >= batch_size:
            _scenes_collection.add(
                ids=batch_ids,
                documents=batch_docs,
                metadatas=batch_metas,
            )
            indexed += len(batch_ids)
            batch_ids, batch_docs, batch_metas = [], [], []

            if (i + 1) % 1000 == 0:
                print(f"  [{i+1}/{total}] indexed {indexed} scenes")

    if batch_ids:
        _scenes_collection.add(
            ids=batch_ids,
            documents=batch_docs,
            metadatas=batch_metas,
        )
        indexed += len(batch_ids)

    print(f"[Memory] Indexed {indexed} SORDI scenes")
    return indexed


def index_sops():
    init()
    if not _sops_collection:
        return 0

    existing = _sops_collection.count()
    if existing > 0:
        print(f"[Memory] SOPs already indexed ({existing} chunks)")
        return existing

    if not os.path.exists(SOP_DIR):
        print(f"[Memory] SOP dir not found: {SOP_DIR}")
        return 0

    indexed = 0
    for filename in sorted(os.listdir(SOP_DIR)):
        if not filename.endswith(".md"):
            continue

        filepath = os.path.join(SOP_DIR, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        chunks = _chunk_sop(content, filename)

        for chunk in chunks:
            _sops_collection.add(
                ids=[chunk["id"]],
                documents=[chunk["text"]],
                metadatas=[chunk["metadata"]],
            )
            indexed += 1

    print(f"[Memory] Indexed {indexed} SOP chunks from {SOP_DIR}")
    return indexed


def query_similar_scenes(world_state: dict, top_k: int = 5) -> list[dict]:
    init()
    if not _scenes_collection or _scenes_collection.count() == 0:
        return []

    query_text = _world_state_to_query(world_state)

    results = _scenes_collection.query(
        query_texts=[query_text],
        n_results=top_k,
    )

    matches = []
    if results and results["documents"]:
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            dist = results["distances"][0][i] if results["distances"] else 0
            matches.append({
                "scene_description": doc,
                "metadata": meta,
                "similarity_score": round(1 - (dist / 2), 4),
            })

    return matches


def query_relevant_sops(world_state: dict, top_k: int = 3) -> list[dict]:
    init()
    if not _sops_collection or _sops_collection.count() == 0:
        return []

    query_text = _world_state_to_query(world_state)

    results = _sops_collection.query(
        query_texts=[query_text],
        n_results=top_k,
    )

    matches = []
    if results and results["documents"]:
        for i, doc in enumerate(results["documents"][0]):
            meta = results["metadatas"][0][i] if results["metadatas"] else {}
            dist = results["distances"][0][i] if results["distances"] else 0
            matches.append({
                "sop_text": doc,
                "metadata": meta,
                "relevance_score": round(1 - (dist / 2), 4),
            })

    return matches


def get_stats() -> dict:
    init()
    return {
        "available": _chroma_available,
        "initialized": _initialized,
        "scenes_count": _scenes_collection.count() if _scenes_collection else 0,
        "sops_count": _sops_collection.count() if _sops_collection else 0,
        "chroma_path": CHROMA_DIR,
    }


def _build_scene_description(object_counts: dict, object_classes: set) -> str:
    parts = ["Industrial factory scene containing:"]

    for cls_name in sorted(object_classes):
        count = object_counts.get(cls_name, 0)
        if count > 1:
            parts.append(f"- {count}x {cls_name}")
        else:
            parts.append(f"- {cls_name}")

    safety_items = object_classes & {
        "safety_gate", "guard_railing", "metal_railing",
        "safety_cone", "spring_post", "safety_glove",
        "safety_goggles", "first_aid_box", "first_aid",
    }
    if safety_items:
        parts.append(f"Safety equipment present: {', '.join(sorted(safety_items))}")

    vehicles = object_classes & {
        "forklift", "car", "scooter", "tugger_train",
        "tugger_cart", "bicycle", "tricycle", "str",
    }
    if vehicles:
        parts.append(f"Vehicles detected: {', '.join(sorted(vehicles))}")

    signs = object_classes & {
        "exit_sign", "stop_sign", "wet_floor_sign",
        "walking_marking", "forklift_marking",
        "fire_extinguisher_sign", "first_aid_sign",
    }
    if signs:
        parts.append(f"Signage visible: {', '.join(sorted(signs))}")

    return "\n".join(parts)


def _world_state_to_query(world_state: dict) -> str:
    parts = []

    entities = world_state.get("entities", [])
    if entities:
        classes = [e.get("class", "") for e in entities if e.get("class")]
        if classes:
            parts.append(f"Scene with: {', '.join(classes)}")

    relationships = world_state.get("spatial_relationships", [])
    for rel in relationships[:5]:
        subj = rel.get("subject", "")
        obj = rel.get("object", "")
        relation = rel.get("relation", "")
        if subj and obj and relation:
            parts.append(f"{subj} {relation} {obj}")

    env = world_state.get("environment", {})
    safety_present = env.get("safety_equipment_present", [])
    if safety_present:
        parts.append(f"Safety equipment: {', '.join(safety_present)}")

    safety_missing = env.get("safety_equipment_missing", [])
    if safety_missing:
        parts.append(f"Missing safety equipment: {', '.join(safety_missing)}")

    risk = world_state.get("risk_assessment", {})
    hazards = risk.get("detected_hazards", [])
    if hazards:
        parts.append(f"Detected hazards: {', '.join(hazards)}")

    reasoning = risk.get("reasoning", "")
    if reasoning:
        parts.append(reasoning[:300])

    return "\n".join(parts) if parts else "General industrial scene"


def _chunk_sop(content: str, filename: str, chunk_size: int = 1500) -> list[dict]:
    chunks = []
    sections = content.split("\n## ")

    sop_id = filename.replace(".md", "")

    if len(sections) <= 1:
        sections = content.split("\n# ")

    for i, section in enumerate(sections):
        if len(section.strip()) < 50:
            continue

        if i > 0:
            section = "## " + section

        if len(section) <= chunk_size:
            chunk_id = hashlib.md5(f"{sop_id}-{i}".encode()).hexdigest()[:12]
            chunks.append({
                "id": f"sop-{sop_id}-{chunk_id}",
                "text": section.strip(),
                "metadata": {
                    "sop_id": sop_id,
                    "section_index": i,
                    "filename": filename,
                },
            })
        else:
            sub_chunks = [section[j:j+chunk_size] for j in range(0, len(section), chunk_size)]
            for k, sub in enumerate(sub_chunks):
                chunk_id = hashlib.md5(f"{sop_id}-{i}-{k}".encode()).hexdigest()[:12]
                chunks.append({
                    "id": f"sop-{sop_id}-{chunk_id}",
                    "text": sub.strip(),
                    "metadata": {
                        "sop_id": sop_id,
                        "section_index": i,
                        "sub_chunk": k,
                        "filename": filename,
                    },
                })

    return chunks
