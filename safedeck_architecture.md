# 🏭 SafeDeckAI — Full System Architecture

---

## The Big Picture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           SAFEDECK AI PLATFORM                              │
│                  "Multi-Agent Vision System for Factory Safety"             │
└─────────────────────────────────────────────────────────────────────────────┘

          ┌──────────────────────────────────────────────────────┐
          │        CCTV Infrastructure (Plant Floor)             │
          │  [Cam 1] [Cam 2] [Cam 3] ··· [Cam N]                │
          │   RTSP Streams / HTTP Feeds / USB Webcams            │
          └─────────────────┬────────────────────────────────────┘
                            │  live video streams
                            ▼
╔═══════════════════════════════════════════════════════════════════════╗
║  SERVICE 1 — THE FACTORY SENTINEL          Status: ✅ Built (Phase 1) ║
║  "The Eyes"                                                           ║
║  Tech: Electron + TypeScript + React + Gemini 2.0 Flash VLM          ║
║  Location: SafeDeckAI/client/                                         ║
║                                                                       ║
║  ┌──────────────┐   ┌───────────────┐   ┌────────────────────────┐   ║
║  │  Feed Manager│──▶│ Frame Sampler │──▶│ Gemini VLM Analyzer    │   ║
║  │  (RTSP/HTTP) │   │ (ffmpeg)      │   │ (gemini-2.0-flash)     │   ║
║  └──────────────┘   └───────────────┘   └──────────┬─────────────┘   ║
║                                                    │  violation?     ║
║  ┌──────────────────────────────────────────┐      ▼                 ║
║  │  Renderer (React Dashboard)              │ ┌────────────────────┐ ║
║  │  ├── Titlebar (frameless window)         │ │ Violation Detector │ ║
║  │  ├── Sidebar (collapsible nav)           │ │ + Payload Builder  │ ║
║  │  ├── Header (live stats + clock)         │ └────────┬───────────┘ ║
║  │  ├── Dashboard (stat cards + overview)   │          │             ║
║  │  ├── FeedGrid (camera tiles + status)    │          ▼             ║
║  │  ├── AlertPanel (threat 1-5 + reasoning) │ ┌────────────────────┐ ║
║  │  └── StatusBar (system health)           │ │   Dispatcher       │ ║
║  └──────────────────────────────────────────┘ │ (HTTP → Service 2) │ ║
║                                               └────────┬───────────┘ ║
╚════════════════════════════════════════════════════════│══════════════╝
                                                         │
                            JSON Hazard Payload          │
                            {id, timestamp, feed,        │
                             violation, context,         │
                             frameBase64, reasoning}     │
                                                         ▼
╔═══════════════════════════════════════════════════════════════════════╗
║  SERVICE 2 — THE SAFETY ANALYST             Status: ✅ Built          ║
║  "The Brain"                                                          ║
║  Tech: Python + Flask + Gemini AI + RAG (In-Memory KB)               ║
║  Location: SafeDeckAI/server/                                         ║
║                                                                       ║
║  ┌─────────────────┐   ┌──────────────────┐   ┌──────────────────┐  ║
║  │  FastAPI Server │──▶│  LangGraph Agent │──▶│  RAG Pipeline    │  ║
║  │  (POST /hazard) │   │  (Reasoning FSM) │   │  (OSHA + SOPs)   │  ║
║  └─────────────────┘   └──────────────────┘   └────────┬─────────┘  ║
║                                                         │            ║
║  Knowledge Base:                                        ▼            ║
║  ├── OSHA 1910 Manufacturing Standards       ┌──────────────────┐    ║
║  ├── Plant-Specific Safety SOPs              │  Threat Grader   │    ║
║  ├── Equipment Manuals (ABB, KUKA robots)    │  Level 1 → 5     │    ║
║  └── Incident History Database              └────────┬─────────┘    ║
║                                                      │              ║
║                                         ┌────────────▼───────────┐  ║
║                                         │  Resolution Ticket Gen │  ║
║                                         │  (step-by-step fix)    │  ║
║                                         └────────────┬───────────┘  ║
╚══════════════════════════════════════════════════════│═══════════════╝
                                                       │
                            Resolution Ticket          │
                            {ticketId, threatLevel,    │
                             protocol, steps,          │
                             location, urgency}        │
                                                       ▼
╔═══════════════════════════════════════════════════════════════════════╗
║  SERVICE 3 — THE SHOP FLOOR COMPANION       Status: 📋 Planned       ║
║  "The Hands"                                                          ║
║  Tech: React Native + TypeScript + Firebase                           ║
║  Location: SafeDeckAI/mobile/  (not created yet)                      ║
║                                                                       ║
║  ┌──────────────────────────────────────────────────────────────┐    ║
║  │  Mobile App (iOS / Android)                                   │    ║
║  │  ├── Push Notifications (FCM — critical alerts first)         │    ║
║  │  ├── Incident Map (zone → station navigation)                 │    ║
║  │  ├── AI Assistant (step-by-step resolution guidance)          │    ║
║  │  ├── Visual Status Update (camera submission for verify)      │    ║
║  │  └── Audit Trail (history of resolved incidents)              │    ║
║  └──────────────────────────────────────────────────────────────┘    ║
║                                                                       ║
║  Firebase Services Used:                                             ║
║  ├── Firebase Cloud Messaging → push alerts                          ║
║  ├── Firestore → real-time ticket state sync                         ║
║  └── Firebase Storage → resolved-state photo uploads                 ║
╚═══════════════════════════════════════════════════════════════════════╝
```

---

## The Closed-Loop Verification Flow

```
  Tech resolves hazard on floor
           │
           ▼
  [Mobile App] Tech takes photo of cleared zone
           │  uploads to Firebase Storage
           ▼
  [Service 3] Routes photo + ticketId back to Service 2
           │
           ▼
  [Service 2] Forwards verification request to Service 1
           │
           ▼
  [Service 1 Sentinel] Re-analyzes LIVE feed from that camera
           │  + compares against submitted photo
           ▼
  [Gemini VLM] "Is the hazard clear? Is it safe to restart?"
           │
     ┌─────┴─────┐
   YES ✅        NO ❌
     │              │
     ▼              ▼
  Log resolution  Re-escalate alert
  Clear alert     Notify supervisor
  Audit trail     Do NOT restart line
```

---

## Data Contract — Service 1 → Service 2

```json
{
  "id": "VIO-20260302-001",
  "timestamp": "2026-03-02T08:53:00Z",
  "source": {
    "feedId": "cam-welding-2a",
    "feedName": "Robotic Welding Cell 2A",
    "zone": "Welding Bay"
  },
  "violation": {
    "type": "RESTRICTED_ZONE_BREACH",
    "description": "Worker inside active robotic welding envelope.",
    "threatLevel": 5,
    "confidence": 0.94
  },
  "context": {
    "frameBase64": "<base64>",
    "aiReasoning": "Worker within ABB IRB 6700 perimeter. Robot arm active...",
    "detectedEntities": ["worker", "robotic_arm", "safety_perimeter"]
  },
  "metadata": {
    "modelUsed": "gemini-2.0-flash",
    "analysisLatencyMs": 1250,
    "sentinelVersion": "1.0.0"
  }
}
```

---

## Data Contract — Service 2 → Service 3

```json
{
  "ticketId": "TKT-20260302-001",
  "sourceViolationId": "VIO-20260302-001",
  "threatLevel": 5,
  "urgency": "IMMEDIATE",
  "location": {
    "zone": "Welding Bay",
    "station": "Cell 2A",
    "navigationHint": "Turn left at Assembly Line 3, Bay 2A marker"
  },
  "protocol": "RESTRICTED_ZONE_EMERGENCY_STOP",
  "steps": [
    "1. Engage emergency stop on Panel WB-2A immediately.",
    "2. Do NOT re-enter the cell until robot enters Safe State (green light).",
    "3. Escort worker from perimeter. Complete incident form IF-7.",
    "4. Contact Supervisor: Zone Lead Alpha.",
    "5. Wait for Sentinel clearance before resuming operations."
  ],
  "references": ["OSHA 1910.217(b)(6)", "SOP-WB-EMERGENCY-002"],
  "assignedTo": "Zone Safety Officer",
  "createdAt": "2026-03-02T08:53:05Z"
}
```

---

## Tech Stack Summary

| Service | Language | Framework | AI | Infra |
|---------|----------|-----------|-----|-------|
| **Factory Sentinel** | TypeScript | Electron + React + Vite | Gemini 2.0 Flash | ffmpeg, IPC |
| **Safety Analyst** | Python | Flask + Flask-CORS | Gemini 2.0 Flash + RAG | In-Memory KB |
| **Shop Floor Companion** | TypeScript | React Native (Expo) | — | Firebase |

---

## Current Build Status

| Component | Status | Notes |
|-----------|--------|-------|
| `client/` — Sentinel Shell | ✅ **Done (Phase 1)** | Full UI, demo data, IPC wired |
| `client/` — Real Camera Feeds | ⏳ Phase 2 | ffmpeg RTSP integration |
| `client/` — Gemini VLM Analysis | ⏳ Phase 2 | Frame sampling + API calls |
| `client/` — Dispatch to Service 2 | ⏳ Phase 3 | HTTP client + retry logic |
| `server/` — Flask API Server | ✅ **Done** | 8 endpoints, hazard intake, ticket CRUD |
| `server/` — Safety Analyzer | ✅ **Done** | Gemini AI + rule-based fallback |
| `server/` — RAG Knowledge Base | ✅ **Done** | NHTSA recalls + OSHA standards loaded |
| `server/` — Ticket Generator | ✅ **Done** | Full resolution ticket pipeline |
| `mobile/` — React Native App | 📋 Planned | Not scaffolded yet |
| `mobile/` — Firebase Integration | 📋 Planned | After RN scaffold |
