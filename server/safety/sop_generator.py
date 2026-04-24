import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import GEMINI_API_KEY, GEMINI_MODEL, SOP_DIR

_client = None
try:
    from google import genai
    if GEMINI_API_KEY:
        _client = genai.Client(api_key=GEMINI_API_KEY)
except ImportError:
    pass

SOP_SCENARIOS = [
    {
        "id": "SOP-001",
        "filename": "forklift_pedestrian_proximity.md",
        "prompt": """Act as a Senior Health, Safety, and Environment (HSE) Manager with 20+ years of experience in automotive manufacturing plants (BMW, Toyota, VW-tier facilities). Write an extremely detailed Standard Operating Procedure (SOP) for the following scenario:

SCENARIO: A powered industrial forklift is detected operating within a dangerous proximity (less than 2 meters) to a designated pedestrian walkway where workers are present.

Structure the SOP with these exact sections:
1. **HAZARD CLASSIFICATION**: Threat Level (1-5 scale with justification), OSHA Standard References, Risk Category
2. **IMMEDIATE RESPONSE PROTOCOL**: Exact step-by-step actions within the first 30 seconds, including emergency stop procedures, alarm activation, and area clearance
3. **REQUIRED PPE FOR RESPONDERS**: Full list of Personal Protective Equipment needed by the responding safety team
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Detailed checklist to determine why the forklift breached the pedestrian zone (floor marking condition, barrier integrity, operator training records, route deviation analysis)
5. **RESOLUTION STEPS**: Numbered step-by-step remediation procedure from initial response through full clearance
6. **VERIFICATION REQUIREMENTS**: Exact conditions that must be confirmed before the area can be declared safe (physical measurements, equipment checks, documentation)
7. **PREVENTIVE MEASURES**: Long-term corrective actions including infrastructure changes, training updates, and monitoring enhancements

Include specific references to: OSHA 1910.178 (Powered Industrial Trucks), floor marking specifications (ANSI Z535), and minimum safe distances. Reference SORDI object classes: forklift, walking_marking, forklift_marking, safety_cone, spring_post.

Output strictly in Markdown format. Be extremely specific — include exact distances in meters, time limits in seconds, form numbers, and equipment model references where applicable."""
    },
    {
        "id": "SOP-002",
        "filename": "robotic_zone_breach.md",
        "prompt": """Act as a Senior HSE Manager for a Tier-1 automotive manufacturing plant with robotic welding and assembly cells. Write an extremely detailed SOP for:

SCENARIO: A human worker is detected inside an active robotic work cell (welding, assembly, or material handling robot) without proper Lockout/Tagout (LOTO) procedures being followed. The robot arm may be in motion or in standby-ready state.

Structure with these sections:
1. **HAZARD CLASSIFICATION**: Threat Level (this should be 5 — maximum/immediate danger), OSHA references, fatality risk assessment
2. **IMMEDIATE RESPONSE PROTOCOL**: Emergency stop activation (exact button/panel locations), robot safe-state verification (indicator lights, controller status), worker extraction procedure
3. **REQUIRED PPE FOR RESPONDERS**: PPE for the rescue/extraction team entering the cell
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Safety interlock bypass check, light curtain coverage audit, physical barrier inspection, LOTO compliance review, training record verification
5. **RESOLUTION STEPS**: From E-stop through robot safe-state verification, worker medical evaluation, incident documentation, and operations resumption authorization
6. **VERIFICATION REQUIREMENTS**: Robot controller status check, interlock function test, safety device inspection, management sign-off requirements
7. **PREVENTIVE MEASURES**: Interlock upgrades, additional sensing (pressure mats, laser scanners), LOTO refresher training, cell access logging

Reference: OSHA 1910.147 (LOTO), OSHA 1910.212 (Machine Guarding), RIA TR R15.306 (Robot Safety). Reference SORDI objects: robotarm, safety_gate, guard_railing, metal_railing. Output in Markdown."""
    },
    {
        "id": "SOP-003",
        "filename": "missing_ppe.md",
        "prompt": """Act as a Senior HSE Manager for an automotive stamping and press operations facility. Write an extremely detailed SOP for:

SCENARIO: A worker at a metal stamping/press station or tool operation area is detected NOT wearing required cut-resistant gloves and/or safety goggles while handling sharp metal components or operating power tools.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, laceration/amputation risk assessment, OSHA PPE standards
2. **IMMEDIATE RESPONSE PROTOCOL**: Work stoppage procedure, worker notification, PPE provision
3. **REQUIRED PPE SPECIFICATIONS**: Exact PPE requirements — glove cut rating (ANSI/ISEA 105), goggle impact rating (ANSI Z87.1), additional PPE per station type
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: PPE availability at station, PPE condition/replacement schedule, worker training records, PPE dispensing station audit
5. **RESOLUTION STEPS**: From work stop through PPE provision, compliance verification, and work resumption
6. **VERIFICATION REQUIREMENTS**: Visual PPE confirmation, station PPE inventory check, worker acknowledgment
7. **PREVENTIVE MEASURES**: PPE dispensing stations, shift-start PPE checks, visual requirement signs, monthly compliance audits

Reference SORDI objects: safety_glove, safety_goggles, power_drill, cutter, hammer. Output in Markdown."""
    },
    {
        "id": "SOP-004",
        "filename": "blocked_emergency_exit.md",
        "prompt": """Act as a Senior HSE Manager. Write an extremely detailed SOP for:

SCENARIO: Materials (pallets, boxes, stillages, or other industrial containers) are detected blocking or partially obstructing a designated emergency exit route or exit door in a manufacturing facility.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, OSHA egress requirements, fire code violations
2. **IMMEDIATE RESPONSE PROTOCOL**: Area assessment, immediate material relocation, exit route clearance verification
3. **REQUIRED PPE FOR RESPONDERS**: PPE for material handling team
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Storage zone overflow analysis, material flow route review, delivery staging area adequacy, shift handover gaps
5. **RESOLUTION STEPS**: Material relocation, exit path measurement verification (minimum 28 inches clear width per OSHA), signage check
6. **VERIFICATION REQUIREMENTS**: Clear path confirmation with measurements, exit sign visibility check, door operation test, fire marshal notification
7. **PREVENTIVE MEASURES**: Floor marking for no-storage zones, storage capacity monitoring, delivery scheduling, daily exit route audits

Reference SORDI objects: exit_sign, cardboard_box, pallet, stillage, stillage_full, stillage_close, klt_box_full. Output in Markdown."""
    },
    {
        "id": "SOP-005",
        "filename": "fall_risk_ladder.md",
        "prompt": """Act as a Senior HSE Manager. Write an extremely detailed SOP for:

SCENARIO: A worker is detected using a portable ladder or scissor lift at elevation without proper fall protection measures, or the equipment shows signs of instability, damage, or improper setup.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, fall distance risk assessment, OSHA fall protection thresholds
2. **IMMEDIATE RESPONSE PROTOCOL**: Verbal warning, controlled descent procedure, area cordoning
3. **REQUIRED PPE**: Full fall protection PPE — harness specs, lanyard requirements, anchor point standards
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Equipment inspection records, pre-use checklist compliance, training certification, job hazard analysis review
5. **RESOLUTION STEPS**: Equipment inspection, setup correction, fall protection provision, work resumption authorization
6. **VERIFICATION REQUIREMENTS**: Equipment stability test, fall protection inspection, competent person sign-off
7. **PREVENTIVE MEASURES**: Daily equipment inspections, elevated work permit system, fall protection training, equipment replacement schedule

Reference SORDI objects: ladder, scissor_lift. Reference OSHA 1910.28, 1910.29, ANSI A14 ladder standards. Output in Markdown."""
    },
    {
        "id": "SOP-006",
        "filename": "fire_safety_violation.md",
        "prompt": """Act as a Senior HSE Manager. Write an extremely detailed SOP for:

SCENARIO: A fire safety violation is detected — fire extinguisher blocked/missing, fire extinguisher sign obstructed, first aid equipment inaccessible, or combustible materials stored improperly near ignition sources in a manufacturing area.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, fire risk assessment, OSHA fire protection standards
2. **IMMEDIATE RESPONSE PROTOCOL**: Hazard isolation, fire watch activation, combustible material relocation
3. **REQUIRED PPE FOR RESPONDERS**: Fire-rated PPE specifications
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Extinguisher inspection records, signage obstruction cause, material storage procedure review, hot work permit compliance
5. **RESOLUTION STEPS**: Access restoration, equipment inspection, material relocation, documentation
6. **VERIFICATION REQUIREMENTS**: Extinguisher accessibility (75-foot travel distance), signage visibility, clear zone confirmation, inspection tag update
7. **PREVENTIVE MEASURES**: Monthly extinguisher inspections, storage zone enforcement, hot work procedures, fire watch training

Reference SORDI objects: fire_extinguisher_sign, first_aid_box, first_aid, first_aid_sign. Reference OSHA 1910.155-165. Output in Markdown."""
    },
    {
        "id": "SOP-007",
        "filename": "hazardous_tool_exposure.md",
        "prompt": """Act as a Senior HSE Manager. Write an extremely detailed SOP for:

SCENARIO: Power tools, cutting tools, or other hazardous hand tools are detected left unattended, without safety guards, or being used improperly in a manufacturing workspace. This includes chainsaws, power drills, cutters, and hacksaws found outside of designated tool storage or without proper guarding.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, laceration/amputation risk, OSHA tool safety standards
2. **IMMEDIATE RESPONSE PROTOCOL**: Tool de-energization, area cordoning, immediate secure storage
3. **REQUIRED PPE**: Cut-resistant gloves, safety goggles, hearing protection for power tools
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Tool checkout log, storage procedure compliance, operator training, tool guard inspection
5. **RESOLUTION STEPS**: Tool securing, guard installation/verification, area clearance, work resumption
6. **VERIFICATION REQUIREMENTS**: Tool guard functionality test, proper storage confirmation, operator competency verification
7. **PREVENTIVE MEASURES**: Tool checkout/check-in system, daily tool audit, shadow board implementation, tool guard interlock systems

Reference SORDI objects: chainsaw, axe, cutter, power_drill, hacksaw, toolsaw, wrench, screwdriver. Output in Markdown."""
    },
    {
        "id": "SOP-008",
        "filename": "vehicle_zone_intrusion.md",
        "prompt": """Act as a Senior HSE Manager. Write an extremely detailed SOP for:

SCENARIO: An unauthorized vehicle (car, scooter, tugger train, electric transport) is detected operating in a pedestrian-only zone, or a powered vehicle is operating outside its designated route in a manufacturing facility.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, struck-by risk assessment, zone violation severity
2. **IMMEDIATE RESPONSE PROTOCOL**: Vehicle halt signal, pedestrian evacuation, temporary barrier setup
3. **REQUIRED PPE**: High-visibility vest, safety shoes, signal equipment for responders
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Vehicle route compliance, zone marking visibility, operator authorization, GPS/tracking system review
5. **RESOLUTION STEPS**: Vehicle relocation, route re-establishment, zone marking inspection, operator re-briefing
6. **VERIFICATION REQUIREMENTS**: Vehicle in correct zone, route markings restored, operator acknowledgment documented
7. **PREVENTIVE MEASURES**: Zone access barriers, vehicle tracking systems, operator route training, automated zone alerts

Reference SORDI objects: car, scooter, tugger_train, tugger_cart, tricycle, str, bicycle. Output in Markdown."""
    },
    {
        "id": "SOP-009",
        "filename": "spill_wet_floor.md",
        "prompt": """Act as a Senior HSE Manager. Write an extremely detailed SOP for:

SCENARIO: A liquid spill (hydraulic fluid, lubricant, coolant, water, or chemical substance) is detected on the floor of a manufacturing area, and/or wet floor signs are either missing from an already-identified spill zone or present indicating an unresolved hazard.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, slip-trip-fall risk, chemical exposure assessment
2. **IMMEDIATE RESPONSE PROTOCOL**: Area isolation with wet floor signs, spill identification (SDS check), absorbent deployment
3. **REQUIRED PPE**: Chemical-resistant gloves, goggles, boot covers, respiratory protection if chemical
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Equipment leak inspection, chemical storage audit, cleaning schedule review, drainage system check
5. **RESOLUTION STEPS**: Spill identification, containment, cleanup, equipment repair, floor dry-verification
6. **VERIFICATION REQUIREMENTS**: Floor friction test, equipment leak repair confirmation, cleanup completion inspection
7. **PREVENTIVE MEASURES**: Preventive maintenance schedules, drip pans, spill kit placement, leak detection sensors

Reference SORDI objects: wet_floor_sign, industrial_bin, wheelie_bin, garbage. Reference OSHA 1910.22, 1910.141. Output in Markdown."""
    },
    {
        "id": "SOP-010",
        "filename": "electrical_hazard.md",
        "prompt": """Act as a Senior HSE Manager. Write an extremely detailed SOP for:

SCENARIO: An electrical hazard is detected — exposed wiring, damaged power strips, improper extension cord usage, water near electrical equipment, or electrical tools being used without proper grounding in a manufacturing environment.

Sections:
1. **HAZARD CLASSIFICATION**: Threat Level, electrocution risk assessment, arc flash potential
2. **IMMEDIATE RESPONSE PROTOCOL**: Power isolation at breaker, area cordoning, do-not-touch warning, qualified electrician notification
3. **REQUIRED PPE**: Electrical-rated gloves (ASTM D120), arc-flash rated clothing, insulated tools
4. **ROOT CAUSE INVESTIGATION CHECKLIST**: Electrical inspection records, GFCI function test, cord condition audit, load calculation review
5. **RESOLUTION STEPS**: Power isolation verification (lock-out/tag-out), repair by qualified person, re-energization procedure, test before touch
6. **VERIFICATION REQUIREMENTS**: Insulation resistance test, GFCI function test, ground continuity verification, qualified person sign-off
7. **PREVENTIVE MEASURES**: Scheduled electrical inspections, cord management program, GFCI installation, electrical safety training

Reference SORDI objects: powerstrip, power_drill. Reference OSHA 1910.303, 1910.333, NFPA 70E. Output in Markdown."""
    },
]


def generate_all_sops():
    if not _client:
        print("[SOP Generator] No Gemini client — cannot generate SOPs")
        return []

    os.makedirs(SOP_DIR, exist_ok=True)
    generated = []

    for scenario in SOP_SCENARIOS:
        filepath = os.path.join(SOP_DIR, scenario["filename"])

        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            if size > 500:
                print(f"  [skip] {scenario['filename']} already exists ({size} bytes)")
                generated.append(filepath)
                continue

        print(f"  [gen] Generating {scenario['filename']}...")

        try:
            response = _client.models.generate_content(
                model=GEMINI_MODEL,
                contents=scenario["prompt"],
                config={"temperature": 0.4, "max_output_tokens": 8192},
            )

            sop_content = response.text.strip()
            header = f"<!-- SOP ID: {scenario['id']} -->\n<!-- Generated by SafeDeckAI SOP Generator -->\n\n"

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(header + sop_content)

            print(f"  [ok] {scenario['filename']} ({len(sop_content)} chars)")
            generated.append(filepath)
            time.sleep(2)

        except Exception as e:
            print(f"  [err] Failed to generate {scenario['filename']}: {e}")

    print(f"\n[SOP Generator] {len(generated)}/{len(SOP_SCENARIOS)} SOPs ready")
    return generated


def get_sop_for_hazard(hazard_type: str) -> str:
    hazard_to_sop = {
        "FORKLIFT_PEDESTRIAN_PROXIMITY": "forklift_pedestrian_proximity.md",
        "ROBOTIC_ZONE_BREACH": "robotic_zone_breach.md",
        "RESTRICTED_ZONE_BREACH": "robotic_zone_breach.md",
        "MISSING_PPE": "missing_ppe.md",
        "BLOCKED_EXIT": "blocked_emergency_exit.md",
        "FALL_RISK": "fall_risk_ladder.md",
        "FIRE_SAFETY_VIOLATION": "fire_safety_violation.md",
        "FIRE_HAZARD": "fire_safety_violation.md",
        "HAZARDOUS_TOOL_EXPOSURE": "hazardous_tool_exposure.md",
        "VEHICLE_ZONE_INTRUSION": "vehicle_zone_intrusion.md",
        "SPILL_WET_FLOOR": "spill_wet_floor.md",
        "SPILL_HAZARD": "spill_wet_floor.md",
        "ELECTRICAL_HAZARD": "electrical_hazard.md",
        "FORKLIFT_PROXIMITY": "forklift_pedestrian_proximity.md",
    }

    filename = hazard_to_sop.get(hazard_type)
    if not filename:
        return ""

    filepath = os.path.join(SOP_DIR, filename)
    if not os.path.exists(filepath):
        return ""

    with open(filepath, "r", encoding="utf-8") as f:
        return f.read()


def list_available_sops() -> list[dict]:
    if not os.path.exists(SOP_DIR):
        return []

    sops = []
    for f in os.listdir(SOP_DIR):
        if f.endswith(".md"):
            path = os.path.join(SOP_DIR, f)
            sops.append({
                "filename": f,
                "size_bytes": os.path.getsize(path),
                "id": f.replace(".md", "").upper(),
            })
    return sops


if __name__ == "__main__":
    print("=" * 60)
    print("  SafeDeckAI — SOP Generator")
    print("=" * 60)
    generate_all_sops()
