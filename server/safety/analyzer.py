import json
import os
import sys
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import GEMINI_API_KEY, GEMINI_MODEL
from safety.memory import query_similar_scenes, query_relevant_sops
from safety.sop_generator import get_sop_for_hazard
from sentinel.models import HAZARD_SCENARIOS, ZONE_DETAILS

_client = None
_gemini_available = False

try:
    from google import genai
    if GEMINI_API_KEY:
        _client = genai.Client(api_key=GEMINI_API_KEY)
        _gemini_available = True
        print("[Analyzer] Gemini configured")
    else:
        print("[Analyzer] No GEMINI_API_KEY — using rule-based fallback")
except ImportError:
    print("[Analyzer] google-genai not installed — using rule-based fallback")


ANALYST_PROMPT = """You are SafeDeckAI's Safety Analyst — an expert AI for automotive manufacturing plant safety. You receive a structured "world state" extracted by a Vision-Language Model from factory CCTV cameras, along with historical risk patterns from the SORDI industrial database and factory Standard Operating Procedures.

Your job:
1. Validate/adjust the threat level (1-5) based on ALL available evidence
2. Cross-reference the world state against the SOPs to identify specific violations
3. Determine if immediate action is required (E-stop, evacuation, etc.)
4. Generate precise, step-by-step remediation instructions referencing zone-specific equipment and personnel
5. Identify root cause and preventive measures

You MUST respond in valid JSON:
{
    "adjusted_threat_level": <int 1-5>,
    "threat_justification": "<detailed justification referencing entities and SOPs>",
    "requires_immediate_action": <true/false>,
    "immediate_actions": ["<action 1>", "<action 2>"],
    "root_cause_analysis": "<likely root cause based on world state analysis>",
    "remediation_steps": ["<step 1>", "<step 2>"],
    "osha_references": ["<standard 1>", "<standard 2>"],
    "preventive_measures": ["<measure 1>", "<measure 2>"],
    "sop_compliance_notes": "<which SOP sections apply and compliance status>",
    "entities_of_concern": ["<entity_id: reason>"],
    "spatial_risk_factors": ["<relationship that contributes to risk>"],
    "additional_notes": "<any other safety concerns>"
}

Prioritize human safety above all else. Be specific and actionable."""


def analyze_violation(hazard_payload: dict) -> dict:
    world_state = hazard_payload.get("world_state", {})
    source = hazard_payload.get("source", {})

    similar_scenes = query_similar_scenes(world_state, top_k=5)
    relevant_sops = query_relevant_sops(world_state, top_k=3)

    hazards = world_state.get("risk_assessment", {}).get("detected_hazards", [])
    direct_sop = ""
    for hazard in hazards:
        sop = get_sop_for_hazard(hazard)
        if sop:
            direct_sop = sop[:3000]
            break

    if _gemini_available:
        return _analyze_with_gemini(hazard_payload, similar_scenes, relevant_sops, direct_sop)
    else:
        return _analyze_rule_based(hazard_payload, similar_scenes, relevant_sops, direct_sop)


def _analyze_with_gemini(hazard_payload: dict, similar_scenes: list,
                         relevant_sops: list, direct_sop: str) -> dict:
    world_state = hazard_payload.get("world_state", {})
    source = hazard_payload.get("source", {})

    sordi_context = ""
    if similar_scenes:
        sordi_parts = ["=== HISTORICAL RISK PATTERNS (SORDI Memory) ==="]
        for i, scene in enumerate(similar_scenes[:3]):
            sordi_parts.append(
                f"\n--- Match {i+1} (similarity: {scene.get('similarity_score', 0):.2f}) ---"
            )
            sordi_parts.append(scene.get("scene_description", ""))
            meta = scene.get("metadata", {})
            if meta.get("classes_list"):
                sordi_parts.append(f"Objects: {meta['classes_list']}")
        sordi_context = "\n".join(sordi_parts)

    sop_context = ""
    if relevant_sops:
        sop_parts = ["=== RELEVANT SOPs (RAG Retrieved) ==="]
        for i, sop in enumerate(relevant_sops[:2]):
            sop_parts.append(f"\n--- SOP Match {i+1} (relevance: {sop.get('relevance_score', 0):.2f}) ---")
            sop_parts.append(sop.get("sop_text", "")[:2000])
        sop_context = "\n".join(sop_parts)

    if direct_sop and not sop_context:
        sop_context = f"=== DIRECT SOP MATCH ===\n{direct_sop}"

    user_prompt = f"""Analyze this factory safety situation:

=== WORLD STATE (from VLM) ===
{json.dumps(world_state, indent=2)}

=== LOCATION ===
Zone: {source.get('zone', 'Unknown')}
Camera: {source.get('feedName', 'Unknown')}
Feed ID: {source.get('feedId', 'Unknown')}

{sordi_context}

{sop_context}

Based on the world state, historical patterns, and SOPs, provide your safety analysis in the required JSON format."""

    try:
        response = _client.models.generate_content(
            model=GEMINI_MODEL,
            contents=user_prompt,
            config={
                "system_instruction": ANALYST_PROMPT,
                "temperature": 0.3,
                "max_output_tokens": 4096,
            },
        )

        response_text = response.text.strip()
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        analysis = json.loads(response_text)

        threat = analysis.get("adjusted_threat_level", 3)
        analysis["adjusted_threat_level"] = max(1, min(5, int(threat)))
        analysis["analysis_method"] = "gemini-rag-sordi"
        analysis["model_used"] = GEMINI_MODEL
        analysis["context_sources"] = {
            "sordi_matches": len(similar_scenes),
            "sop_matches": len(relevant_sops),
            "direct_sop_used": bool(direct_sop),
        }

        return analysis

    except json.JSONDecodeError as e:
        print(f"[Analyzer] Invalid JSON from Gemini: {e}")
        return _analyze_rule_based(hazard_payload, similar_scenes, relevant_sops, direct_sop)
    except Exception as e:
        print(f"[Analyzer] Gemini error: {e}")
        traceback.print_exc()
        return _analyze_rule_based(hazard_payload, similar_scenes, relevant_sops, direct_sop)


def _analyze_rule_based(hazard_payload: dict, similar_scenes: list,
                        relevant_sops: list, direct_sop: str) -> dict:
    world_state = hazard_payload.get("world_state", {})
    source = hazard_payload.get("source", {})
    zone = source.get("zone", "Unknown")

    risk = world_state.get("risk_assessment", {})
    threat_level = risk.get("risk_level", 3)
    hazards = risk.get("detected_hazards", [])
    reasoning = risk.get("reasoning", "")

    entities = world_state.get("entities", [])
    entity_classes = [e.get("class", "") for e in entities]
    relationships = world_state.get("spatial_relationships", [])

    matched_scenario = None
    for hazard in hazards:
        if hazard in HAZARD_SCENARIOS:
            matched_scenario = HAZARD_SCENARIOS[hazard]
            break

    if not matched_scenario:
        for scenario_key, scenario in HAZARD_SCENARIOS.items():
            triggers = scenario.get("sordi_triggers", [])
            if any(cls in entity_classes for cls in triggers):
                matched_scenario = scenario
                break

    zone_info = ZONE_DETAILS.get(zone, {})
    supervisor = zone_info.get("supervisor", "Zone Safety Officer")
    panel = zone_info.get("emergency_panel", "nearest emergency panel")

    requires_immediate = threat_level >= 4

    if requires_immediate:
        immediate_actions = [
            f"Activate emergency stop on {panel} immediately",
            "Sound area alarm to alert all personnel",
            "Clear all workers from the hazard zone",
        ]
    else:
        immediate_actions = [
            "Alert affected workers verbally",
            "Deploy temporary safety measures (barriers/signs)",
        ]

    remediation_steps = [
        f"1. Assess the situation at {zone} on-site.",
        "2. Implement temporary hazard controls.",
        f"3. Contact Supervisor: {supervisor}.",
        "4. Document the violation with photos and details.",
        "5. Conduct root cause analysis.",
        "6. Implement corrective actions.",
        "7. Verify corrective actions are effective.",
    ]

    osha_refs = ["OSHA General Duty Clause - Section 5(a)(1)"]
    if matched_scenario:
        osha_refs = matched_scenario.get("osha", osha_refs)

    entities_of_concern = []
    for entity in entities:
        eid = entity.get("id", "?")
        ecls = entity.get("class", "unknown")
        entities_of_concern.append(f"{eid} ({ecls}): present in hazard zone")

    spatial_risks = []
    for rel in relationships:
        spatial_risks.append(
            f"{rel.get('subject', '?')} {rel.get('relation', '?')} "
            f"{rel.get('object', '?')} ({rel.get('distance_estimate', 'unknown')})"
        )

    return {
        "adjusted_threat_level": max(1, min(5, threat_level)),
        "threat_justification": reasoning or f"Hazard detected in {zone}. Threat maintained at level {threat_level}.",
        "requires_immediate_action": requires_immediate,
        "immediate_actions": immediate_actions,
        "root_cause_analysis": f"Investigation required for detected hazards: {', '.join(hazards) if hazards else 'general safety concern'}",
        "remediation_steps": remediation_steps,
        "osha_references": osha_refs,
        "preventive_measures": [
            "Conduct hazard assessment for the affected area",
            "Review and update relevant SOPs",
            "Provide additional training to affected personnel",
            "Schedule follow-up inspection",
        ],
        "sop_compliance_notes": f"Direct SOP {'available' if direct_sop else 'not found'} for this hazard type",
        "entities_of_concern": entities_of_concern,
        "spatial_risk_factors": spatial_risks,
        "additional_notes": f"Analysis for zone '{zone}'. {len(similar_scenes)} SORDI matches found. {len(relevant_sops)} SOP chunks retrieved.",
        "analysis_method": "rule-based",
        "model_used": "none (fallback)",
        "context_sources": {
            "sordi_matches": len(similar_scenes),
            "sop_matches": len(relevant_sops),
            "direct_sop_used": bool(direct_sop),
        },
    }
