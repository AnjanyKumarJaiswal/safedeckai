import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sentinel.models import (
    generate_ticket_id,
    TicketStatus,
    UrgencyLevel,
    THREAT_URGENCY_MAP,
    HAZARD_SCENARIOS,
    ZONE_DETAILS,
)


def generate_ticket(hazard_payload: dict, analysis: dict) -> dict:
    world_state = hazard_payload.get("world_state", {})
    source = hazard_payload.get("source", {})
    risk = world_state.get("risk_assessment", {})

    threat_level = analysis.get("adjusted_threat_level", risk.get("risk_level", 3))
    threat_level = max(1, min(5, int(threat_level)))

    urgency = THREAT_URGENCY_MAP.get(threat_level, UrgencyLevel.MEDIUM)

    hazards = risk.get("detected_hazards", [])
    protocol = "GENERAL_SAFETY_RESPONSE"
    primary_hazard = hazards[0] if hazards else "UNKNOWN"
    if primary_hazard in HAZARD_SCENARIOS:
        protocol = HAZARD_SCENARIOS[primary_hazard].get("protocol", protocol)

    zone = source.get("zone", "Unknown")
    zone_info = ZONE_DETAILS.get(zone, {})

    steps = analysis.get("remediation_steps", [])
    if not steps:
        steps = _default_steps(primary_hazard, zone)

    osha_refs = analysis.get("osha_references", [])
    if not osha_refs and primary_hazard in HAZARD_SCENARIOS:
        osha_refs = HAZARD_SCENARIOS[primary_hazard].get("osha", [])
    if not osha_refs:
        osha_refs = ["OSHA General Duty Clause - Section 5(a)(1)"]

    entities = world_state.get("entities", [])
    entity_summary = [
        {"id": e.get("id", "?"), "class": e.get("class", "unknown"), "state": e.get("state", "unknown")}
        for e in entities[:10]
    ]

    now = datetime.now(timezone.utc)

    ticket = {
        "ticketId": generate_ticket_id(),
        "sourceViolationId": hazard_payload.get("id", ""),
        "threatLevel": threat_level,
        "urgency": urgency.value,
        "status": TicketStatus.OPEN.value,
        "location": {
            "zone": zone,
            "station": zone_info.get("station", "Unknown"),
            "navigationHint": zone_info.get("navigation_hint", f"Proceed to {zone}"),
        },
        "protocol": protocol,
        "steps": steps,
        "references": osha_refs,
        "assignedTo": zone_info.get("supervisor", "Zone Safety Officer"),
        "createdAt": now.isoformat(),
        "hazard": {
            "type": primary_hazard,
            "allDetected": hazards,
            "riskLevel": risk.get("risk_level", threat_level),
            "reasoning": risk.get("reasoning", ""),
        },
        "source": {
            "feedId": source.get("feedId", ""),
            "feedName": source.get("feedName", ""),
            "zone": zone,
        },
        "worldState": {
            "sceneId": world_state.get("scene_id", ""),
            "entityCount": len(entities),
            "entities": entity_summary,
            "spatialRelationships": world_state.get("spatial_relationships", [])[:5],
            "environment": world_state.get("environment", {}),
        },
        "analysis": {
            "method": analysis.get("analysis_method", "unknown"),
            "modelUsed": analysis.get("model_used", "unknown"),
            "threatJustification": analysis.get("threat_justification", ""),
            "requiresImmediateAction": analysis.get("requires_immediate_action", threat_level >= 4),
            "immediateActions": analysis.get("immediate_actions", []),
            "rootCauseAnalysis": analysis.get("root_cause_analysis", ""),
            "preventiveMeasures": analysis.get("preventive_measures", []),
            "sopComplianceNotes": analysis.get("sop_compliance_notes", ""),
            "entitiesOfConcern": analysis.get("entities_of_concern", []),
            "spatialRiskFactors": analysis.get("spatial_risk_factors", []),
            "additionalNotes": analysis.get("additional_notes", ""),
            "contextSources": analysis.get("context_sources", {}),
        },
        "timeline": {
            "detectedAt": hazard_payload.get("timestamp", now.isoformat()),
            "analyzedAt": now.isoformat(),
            "resolvedAt": None,
            "verifiedAt": None,
        },
        "verification": None,
    }

    return ticket


def _default_steps(hazard_type: str, zone: str) -> list[str]:
    zone_info = ZONE_DETAILS.get(zone, {})
    supervisor = zone_info.get("supervisor", "Zone Safety Officer")
    panel = zone_info.get("emergency_panel", "nearest emergency panel")

    base_steps = {
        "ROBOTIC_ZONE_BREACH": [
            f"1. Engage emergency stop on {panel} immediately.",
            "2. Wait for robot to reach Safe State (green indicator).",
            "3. Escort all personnel from the restricted zone.",
            "4. Complete incident report form IF-7.",
            f"5. Contact Supervisor: {supervisor}.",
            "6. Wait for Sentinel clearance before resuming.",
        ],
        "FORKLIFT_PEDESTRIAN_PROXIMITY": [
            "1. Signal forklift operator to halt and park safely.",
            "2. Clear all pedestrians from the area.",
            "3. Set up temporary barriers/cones.",
            "4. Verify floor markings are visible.",
            f"5. Report to {supervisor}.",
            "6. Document the incident.",
        ],
        "MISSING_PPE": [
            "1. Stop work at the affected station.",
            "2. Provide the correct PPE to the worker.",
            "3. Verify PPE supply at the station.",
            "4. Issue verbal warning per safety policy.",
            f"5. Report to {supervisor}.",
            "6. Resume only after PPE compliance confirmed.",
        ],
        "BLOCKED_EXIT": [
            "1. Immediately relocate obstructing materials.",
            "2. Verify exit path width (min 28 inches).",
            "3. Check exit sign visibility.",
            "4. Test door operation.",
            f"5. Notify {supervisor}.",
            "6. Document with photos.",
        ],
        "SPILL_WET_FLOOR": [
            "1. Place wet floor warning signs.",
            "2. Deploy spill absorbent materials.",
            "3. Clean the area thoroughly.",
            "4. Inspect equipment for leak source.",
            "5. Schedule maintenance repair.",
            f"6. Notify {supervisor}.",
        ],
    }

    return base_steps.get(hazard_type, [
        "1. Assess the situation on-site.",
        "2. Implement temporary hazard controls.",
        f"3. Contact Supervisor: {supervisor}.",
        "4. Document the violation.",
        "5. Conduct root cause analysis.",
        "6. Implement corrective actions.",
    ])
