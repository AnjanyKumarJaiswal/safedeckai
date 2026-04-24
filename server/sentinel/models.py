from datetime import datetime, timezone
from enum import Enum
import json
import os
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import SORDI_CLASSES_FILE


class TicketStatus(Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    AWAITING_VERIFICATION = "AWAITING_VERIFICATION"
    RESOLVED = "RESOLVED"
    ESCALATED = "ESCALATED"


class UrgencyLevel(Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
    IMMEDIATE = "IMMEDIATE"


THREAT_URGENCY_MAP = {
    1: UrgencyLevel.LOW,
    2: UrgencyLevel.MEDIUM,
    3: UrgencyLevel.HIGH,
    4: UrgencyLevel.CRITICAL,
    5: UrgencyLevel.IMMEDIATE,
}

HAZARD_SCENARIOS = {
    "FORKLIFT_PEDESTRIAN_PROXIMITY": {
        "protocol": "FORKLIFT_PEDESTRIAN_SAFETY",
        "sordi_triggers": ["forklift", "walking_marking", "forklift_marking"],
        "osha": [
            "OSHA 1910.178 - Powered Industrial Trucks",
            "OSHA 1910.176 - Handling Materials - General",
        ],
    },
    "ROBOTIC_ZONE_BREACH": {
        "protocol": "RESTRICTED_ZONE_EMERGENCY_STOP",
        "sordi_triggers": ["robotarm", "safety_gate", "guard_railing"],
        "osha": [
            "OSHA 1910.212 - General Requirements for All Machines",
            "OSHA 1910.147 - Control of Hazardous Energy (Lockout/Tagout)",
        ],
    },
    "MISSING_PPE": {
        "protocol": "PPE_COMPLIANCE_ENFORCEMENT",
        "sordi_triggers": ["safety_glove", "safety_goggles"],
        "osha": [
            "OSHA 1910.132 - General Requirements for PPE",
            "OSHA 1910.138 - Hand Protection",
            "OSHA 1910.133 - Eye and Face Protection",
        ],
    },
    "BLOCKED_EXIT": {
        "protocol": "EGRESS_CLEARANCE_PROTOCOL",
        "sordi_triggers": ["exit_sign", "cardboard_box", "pallet", "stillage"],
        "osha": [
            "OSHA 1910.36 - Design and Construction Requirements for Exit Routes",
            "OSHA 1910.37 - Maintenance, Safeguards, and Operational Features",
        ],
    },
    "FALL_RISK": {
        "protocol": "FALL_PROTECTION_PROTOCOL",
        "sordi_triggers": ["ladder", "scissor_lift"],
        "osha": [
            "OSHA 1910.28 - Duty to Have Fall Protection",
            "OSHA 1910.29 - Fall Protection Systems and Falling Object Protection",
        ],
    },
    "FIRE_SAFETY_VIOLATION": {
        "protocol": "FIRE_HAZARD_RESPONSE",
        "sordi_triggers": ["fire_extinguisher_sign", "first_aid_box", "first_aid"],
        "osha": [
            "OSHA 1910.155 - Scope, Application, and Definitions (Fire Protection)",
            "OSHA 1910.157 - Portable Fire Extinguishers",
        ],
    },
    "HAZARDOUS_TOOL_EXPOSURE": {
        "protocol": "TOOL_SAFETY_PROTOCOL",
        "sordi_triggers": ["chainsaw", "axe", "cutter", "power_drill", "hacksaw"],
        "osha": [
            "OSHA 1910.242 - Hand and Portable Powered Tools",
            "OSHA 1910.243 - Guarding of Portable Powered Tools",
        ],
    },
    "VEHICLE_ZONE_INTRUSION": {
        "protocol": "VEHICLE_ZONE_SAFETY",
        "sordi_triggers": ["car", "scooter", "tugger_train", "tugger_cart", "tricycle"],
        "osha": [
            "OSHA 1910.176 - Handling Materials - General",
        ],
    },
    "SPILL_WET_FLOOR": {
        "protocol": "SPILL_CONTAINMENT_CLEANUP",
        "sordi_triggers": ["wet_floor_sign", "industrial_bin", "garbage"],
        "osha": [
            "OSHA 1910.22 - Walking-Working Surfaces",
            "OSHA 1910.141 - Sanitation (Housekeeping)",
        ],
    },
    "ELECTRICAL_HAZARD": {
        "protocol": "ELECTRICAL_SAFETY_LOCKOUT",
        "sordi_triggers": ["powerstrip", "power_drill"],
        "osha": [
            "OSHA 1910.303 - General Electrical Requirements",
            "OSHA 1910.333 - Selection and Use of Work Practices",
        ],
    },
}

ZONE_DETAILS = {
    "Welding Bay": {
        "station": "Cell 2A",
        "navigation_hint": "Turn left at Assembly Line 3, Bay 2A marker",
        "emergency_panel": "Panel WB-2A",
        "supervisor": "Zone Lead Alpha",
    },
    "Logistics Zone": {
        "station": "Corridor North",
        "navigation_hint": "Follow blue floor markings from main entrance, Section L-1",
        "emergency_panel": "Panel LZ-N1",
        "supervisor": "Logistics Supervisor Bravo",
    },
    "Stamping Area": {
        "station": "Press 3C",
        "navigation_hint": "Enter through Door S-3, Press 3C is third station on the left",
        "emergency_panel": "Panel SA-3C",
        "supervisor": "Stamping Lead Charlie",
    },
    "Paint Shop": {
        "station": "Booth Entry",
        "navigation_hint": "Follow yellow guide rails past Assembly Line 2",
        "emergency_panel": "Panel PS-01",
        "supervisor": "Paint Shop Lead Delta",
    },
    "Assembly Line 3": {
        "station": "Station 4B",
        "navigation_hint": "Main aisle, Assembly Line 3, fourth station on right",
        "emergency_panel": "Panel AL3-4B",
        "supervisor": "Assembly Lead Echo",
    },
    "Quality Control": {
        "station": "Inspection Bay",
        "navigation_hint": "End of Assembly Line 3, through QC double doors",
        "emergency_panel": "Panel QC-01",
        "supervisor": "QC Manager Foxtrot",
    },
}


def load_sordi_classes() -> dict:
    if not os.path.exists(SORDI_CLASSES_FILE):
        return {}
    with open(SORDI_CLASSES_FILE, "r", encoding="utf-8") as f:
        classes = json.load(f)
    return {c["Name"]: c["Id"] for c in classes}


SORDI_CLASSES = load_sordi_classes()


def generate_ticket_id() -> str:
    now = datetime.now(timezone.utc)
    date_str = now.strftime("%Y%m%d")
    short_id = uuid.uuid4().hex[:3].upper()
    return f"TKT-{date_str}-{short_id}"


def generate_scene_id() -> str:
    now = datetime.now(timezone.utc)
    ts = now.strftime("%Y%m%d%H%M%S")
    short_id = uuid.uuid4().hex[:4].upper()
    return f"SCN-{ts}-{short_id}"


def parse_hazard_payload(data: dict) -> dict:
    required_fields = ["id", "timestamp", "source", "world_state"]
    for field in required_fields:
        if field not in data:
            if field == "world_state" and "violation" in data:
                return _parse_legacy_payload(data)
            raise ValueError(f"Missing required field: {field}")

    source = data["source"]
    if not all(k in source for k in ["feedId", "feedName", "zone"]):
        raise ValueError("source must contain feedId, feedName, zone")

    world_state = data["world_state"]
    if "entities" not in world_state:
        raise ValueError("world_state must contain entities")

    return {
        "id": data["id"],
        "timestamp": data["timestamp"],
        "source": {
            "feedId": source["feedId"],
            "feedName": source["feedName"],
            "zone": source["zone"],
        },
        "world_state": world_state,
        "frame_base64": data.get("frame_base64", ""),
        "metadata": data.get("metadata", {}),
    }


def _parse_legacy_payload(data: dict) -> dict:
    violation = data["violation"]
    context = data.get("context", {})
    source = data["source"]

    world_state = {
        "entities": [
            {"id": f"E{i}", "class": e, "confidence": violation.get("confidence", 0.0)}
            for i, e in enumerate(context.get("detectedEntities", []))
        ],
        "spatial_relationships": [],
        "environment": {
            "zone": source.get("zone", "Unknown"),
            "safety_equipment_present": [],
            "safety_equipment_missing": [],
        },
        "risk_assessment": {
            "detected_hazards": [violation["type"]],
            "risk_level": violation.get("threatLevel", 3),
            "reasoning": context.get("aiReasoning", violation.get("description", "")),
        },
    }

    return {
        "id": data["id"],
        "timestamp": data["timestamp"],
        "source": {
            "feedId": source["feedId"],
            "feedName": source["feedName"],
            "zone": source["zone"],
        },
        "world_state": world_state,
        "frame_base64": context.get("frameBase64", ""),
        "metadata": data.get("metadata", {}),
    }
