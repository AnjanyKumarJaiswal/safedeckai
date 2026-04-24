import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import GEMINI_API_KEY, GEMINI_MODEL
from safety.memory import query_relevant_sops

_client = None
try:
    from google import genai
    if GEMINI_API_KEY:
        _client = genai.Client(api_key=GEMINI_API_KEY)
except ImportError:
    pass


VERIFICATION_PROMPT = """You are SafeDeckAI's Verification Module. You compare a BEFORE world state (when a hazard was detected) with an AFTER world state (after a technician claims to have resolved it).

Your job is to mathematically and logically determine if the hazard has been FULLY RESOLVED by comparing the two states against the Standard Operating Procedures.

Verification criteria:
1. The hazardous entity configuration that caused the original risk must no longer exist
2. Required safety equipment that was missing must now be present
3. Spatial relationships that were dangerous must be resolved (safe distances restored)
4. Any SOP verification requirements must be met

Respond ONLY in JSON:
{
    "verified": <true/false>,
    "confidence": <0.0 to 1.0>,
    "verdict": "<HAZARD_CLEARED | HAZARD_PERSISTS | PARTIAL_RESOLUTION | INCONCLUSIVE>",
    "checks_passed": ["<check 1>", "<check 2>"],
    "checks_failed": ["<check 1>"],
    "before_after_diff": {
        "entities_removed": ["<entity that was hazardous and is now gone>"],
        "entities_added": ["<new safety equipment or barriers added>"],
        "relationships_resolved": ["<dangerous spatial relationship that is fixed>"],
        "environment_changes": ["<floor cleaned, sign placed, etc.>"]
    },
    "sop_compliance": "<how the resolution aligns with the relevant SOP>",
    "recommendation": "<AUTHORIZE_RESUME | REQUIRE_REINSPECTION | ESCALATE>",
    "reasoning": "<detailed explanation>"
}"""


def verify_resolution(before_state: dict, after_state: dict,
                      ticket: dict = None) -> dict:
    if _client:
        return _verify_with_gemini(before_state, after_state, ticket)
    else:
        return _verify_rule_based(before_state, after_state, ticket)


def _verify_with_gemini(before_state: dict, after_state: dict,
                        ticket: dict = None) -> dict:
    sop_context = ""
    relevant_sops = query_relevant_sops(before_state, top_k=2)
    if relevant_sops:
        sop_parts = []
        for sop in relevant_sops:
            sop_parts.append(sop.get("sop_text", "")[:1500])
        sop_context = "\n\n".join(sop_parts)

    prompt = f"""Compare these two world states and verify if the hazard has been resolved:

=== BEFORE STATE (when hazard was detected) ===
{json.dumps(before_state, indent=2)}

=== AFTER STATE (after technician intervention) ===
{json.dumps(after_state, indent=2)}

=== ORIGINAL TICKET ===
Hazard: {ticket.get('violation', {}).get('type', 'Unknown') if ticket else 'Unknown'}
Threat Level: {ticket.get('threatLevel', 'Unknown') if ticket else 'Unknown'}
Required Steps: {json.dumps(ticket.get('steps', []), indent=2) if ticket else '[]'}

=== RELEVANT SOPs ===
{sop_context if sop_context else 'No SOPs available'}

Perform the verification and respond in the required JSON format."""

    try:
        response = _client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config={
                "system_instruction": VERIFICATION_PROMPT,
                "temperature": 0.1,
                "max_output_tokens": 2048,
            },
        )

        response_text = response.text.strip()
        if "```json" in response_text:
            response_text = response_text.split("```json")[1].split("```")[0].strip()
        elif "```" in response_text:
            response_text = response_text.split("```")[1].split("```")[0].strip()

        result = json.loads(response_text)
        result["verification_method"] = "gemini-verification"
        result["model_used"] = GEMINI_MODEL
        return result

    except Exception as e:
        print(f"[Verifier] Gemini error: {e}")
        return _verify_rule_based(before_state, after_state, ticket)


def _verify_rule_based(before_state: dict, after_state: dict,
                       ticket: dict = None) -> dict:
    checks_passed = []
    checks_failed = []

    before_entities = {e.get("class", "") for e in before_state.get("entities", [])}
    after_entities = {e.get("class", "") for e in after_state.get("entities", [])}

    before_risk = before_state.get("risk_assessment", {})
    after_risk = after_state.get("risk_assessment", {})

    before_hazards = set(before_risk.get("detected_hazards", []))
    after_hazards = set(after_risk.get("detected_hazards", []))

    resolved_hazards = before_hazards - after_hazards
    persisting_hazards = before_hazards & after_hazards

    if resolved_hazards:
        checks_passed.append(f"Hazards resolved: {', '.join(resolved_hazards)}")
    if persisting_hazards:
        checks_failed.append(f"Hazards still present: {', '.join(persisting_hazards)}")

    before_level = before_risk.get("risk_level", 3)
    after_level = after_risk.get("risk_level", 0)
    if after_level < before_level:
        checks_passed.append(f"Risk level reduced: {before_level} → {after_level}")
    elif after_level >= before_level:
        checks_failed.append(f"Risk level NOT reduced: was {before_level}, now {after_level}")

    before_env = before_state.get("environment", {})
    after_env = after_state.get("environment", {})

    before_missing = set(before_env.get("safety_equipment_missing", []))
    after_missing = set(after_env.get("safety_equipment_missing", []))

    restored = before_missing - after_missing
    still_missing = before_missing & after_missing

    if restored:
        checks_passed.append(f"Safety equipment restored: {', '.join(restored)}")
    if still_missing:
        checks_failed.append(f"Safety equipment still missing: {', '.join(still_missing)}")

    before_relationships = before_state.get("spatial_relationships", [])
    after_relationships = after_state.get("spatial_relationships", [])

    if len(after_relationships) < len(before_relationships):
        checks_passed.append("Dangerous spatial relationships reduced")

    entities_removed = before_entities - after_entities
    entities_added = after_entities - before_entities

    verified = len(checks_failed) == 0 and len(checks_passed) > 0

    if verified:
        verdict = "HAZARD_CLEARED"
        recommendation = "AUTHORIZE_RESUME"
        confidence = 0.85
    elif len(checks_failed) > 0 and len(checks_passed) > 0:
        verdict = "PARTIAL_RESOLUTION"
        recommendation = "REQUIRE_REINSPECTION"
        confidence = 0.5
    elif len(checks_passed) == 0 and len(checks_failed) == 0:
        verdict = "INCONCLUSIVE"
        recommendation = "REQUIRE_REINSPECTION"
        confidence = 0.3
    else:
        verdict = "HAZARD_PERSISTS"
        recommendation = "ESCALATE"
        confidence = 0.7

    return {
        "verified": verified,
        "confidence": confidence,
        "verdict": verdict,
        "checks_passed": checks_passed,
        "checks_failed": checks_failed,
        "before_after_diff": {
            "entities_removed": list(entities_removed),
            "entities_added": list(entities_added),
            "relationships_resolved": [
                f"{len(before_relationships)} → {len(after_relationships)} spatial relationships"
            ],
            "environment_changes": [
                f"Missing equipment: {len(before_missing)} → {len(after_missing)}"
            ],
        },
        "sop_compliance": "Rule-based verification — full SOP compliance check requires Gemini",
        "recommendation": recommendation,
        "reasoning": f"{'All' if verified else 'Not all'} verification checks passed. "
                     f"{len(checks_passed)} passed, {len(checks_failed)} failed.",
        "verification_method": "rule-based",
        "model_used": "none (fallback)",
    }
