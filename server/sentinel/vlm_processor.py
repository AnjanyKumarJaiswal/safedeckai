import json
import os
import sys
import traceback
import base64

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import GEMINI_API_KEY, GEMINI_MODEL
from sentinel.models import SORDI_CLASSES, generate_scene_id

_client = None
try:
    from google import genai
    if GEMINI_API_KEY:
        _client = genai.Client(api_key=GEMINI_API_KEY)
        print("[VLM] Gemini Vision configured")
except ImportError:
    print("[VLM] google-genai not installed")


WORLD_STATE_PROMPT = """You are SafeDeckAI's Vision Module — a factory safety surveillance system for automotive manufacturing plants. Analyze the provided factory camera frame and extract a deterministic, structured world state.

You MUST identify and catalog:
1. Every entity visible (workers, machines, vehicles, tools, containers, safety equipment, signs)
2. Spatial relationships between entities (approaching, blocking, adjacent_to, inside, near)
3. Environmental conditions (floor markings, safety equipment present/missing, signage)
4. Any potential safety hazards based on entity positions and relationships

Map detected objects to these known industrial object classes when possible:
STORAGE: stillage, klt_box, locker, cabinet, cardboard_box, pallet, rack, eps_box
SAFETY: metal_railing, guard_railing, safety_gate, safety_cone, spring_post
VEHICLES: forklift, bicycle, scooter, tugger_train, tugger_cart, car, str (small transport robot)
TOOLS: hammer, ladder, pliers, wrench, screwdriver, cutter, chainsaw, power_drill, powerstrip, safety_glove, safety_goggles, first_aid_box
SIGNS: exit_sign, stop_sign, first_aid_sign, fire_extinguisher_sign, wet_floor_sign, walking_marking, forklift_marking, cross_stripes_marking, stop_marking
OTHER: dolly, jack, electrical_jack, scissor_lift, trolley, robotarm, wheelie_bin, industrial_bin, 3d_printer

Respond ONLY with valid JSON in this exact structure:
{
    "entities": [
        {"id": "E1", "class": "<object_class>", "position": {"x": 0, "y": 0, "w": 0, "h": 0}, "state": "<idle|moving|operating|stationary>", "confidence": 0.0}
    ],
    "spatial_relationships": [
        {"subject": "E1", "relation": "<approaching|blocking|adjacent_to|inside|near|on_top_of>", "object": "E2", "distance_estimate": "<Xm>"}
    ],
    "environment": {
        "zone_type": "<assembly|logistics|welding|painting|stamping|storage|corridor>",
        "floor_markings_visible": [],
        "safety_equipment_present": [],
        "safety_equipment_missing": [],
        "signage": [],
        "lighting": "<normal|dim|bright>",
        "cleanliness": "<clean|cluttered|spill_detected>"
    },
    "risk_assessment": {
        "detected_hazards": [],
        "risk_level": 0,
        "reasoning": "<detailed explanation>"
    }
}

Be precise. If no hazards detected, set risk_level to 0. Risk levels: 0=safe, 1=informational, 2=low, 3=moderate, 4=high, 5=critical/immediate danger."""


def extract_world_state(image_bytes: bytes, zone: str = "Unknown") -> dict:
    if not _client:
        return _fallback_world_state(zone)

    try:
        b64_image = base64.b64encode(image_bytes).decode("utf-8")

        response = _client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[
                {
                    "role": "user",
                    "parts": [
                        {"inline_data": {"mime_type": "image/jpeg", "data": b64_image}},
                        {"text": WORLD_STATE_PROMPT},
                    ],
                }
            ],
            config={"temperature": 0.1, "max_output_tokens": 4096},
        )

        response_text = response.text.strip()
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        world_state = json.loads(response_text)
        world_state["scene_id"] = generate_scene_id()
        world_state["extraction_method"] = "gemini-vlm"
        world_state["model_used"] = GEMINI_MODEL

        for entity in world_state.get("entities", []):
            obj_class = entity.get("class", "")
            if obj_class in SORDI_CLASSES:
                entity["sordi_class_id"] = SORDI_CLASSES[obj_class]

        if "environment" in world_state:
            world_state["environment"]["zone"] = zone

        return world_state

    except json.JSONDecodeError as e:
        print(f"[VLM] Invalid JSON from Gemini: {e}")
        return _fallback_world_state(zone)
    except Exception as e:
        print(f"[VLM] Error: {e}")
        traceback.print_exc()
        return _fallback_world_state(zone)


def extract_world_state_from_base64(b64_string: str, zone: str = "Unknown") -> dict:
    if not b64_string:
        return _fallback_world_state(zone)
    image_bytes = base64.b64decode(b64_string)
    return extract_world_state(image_bytes, zone)


def extract_world_state_from_file(image_path: str, zone: str = "Unknown") -> dict:
    if not os.path.exists(image_path):
        return _fallback_world_state(zone)
    with open(image_path, "rb") as f:
        return extract_world_state(f.read(), zone)


def _fallback_world_state(zone: str) -> dict:
    return {
        "scene_id": generate_scene_id(),
        "entities": [],
        "spatial_relationships": [],
        "environment": {
            "zone": zone,
            "zone_type": "unknown",
            "floor_markings_visible": [],
            "safety_equipment_present": [],
            "safety_equipment_missing": [],
            "signage": [],
            "lighting": "normal",
            "cleanliness": "clean",
        },
        "risk_assessment": {
            "detected_hazards": [],
            "risk_level": 0,
            "reasoning": "VLM unavailable — no frame analysis performed",
        },
        "extraction_method": "fallback",
        "model_used": "none",
    }
