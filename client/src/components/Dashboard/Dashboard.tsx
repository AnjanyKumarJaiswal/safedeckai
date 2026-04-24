import { useState } from 'react'
import { CameraFeed, Alert, SystemStats, ViewMode } from '../../types'
import './Dashboard.css'

interface DashboardProps {
  stats: SystemStats | null
  feeds: CameraFeed[]
  alerts: Alert[]
  onViewChange: (view: ViewMode) => void
}

const TEST_SCENARIOS = [
  {
    label: 'Robotic Zone Breach',
    threat: 5,
    payload: {
      source: { feedId: 'cam-welding-2a', feedName: 'Robotic Welding Cell 2A', zone: 'Welding Bay' },
      world_state: {
        entities: [
          { id: 'E1', class: 'robotarm', sordi_class_id: 1150, position: { x: 300, y: 200, w: 200, h: 300 }, state: 'operating', confidence: 0.96 },
          { id: 'E2', class: 'worker', position: { x: 380, y: 350, w: 60, h: 150 }, state: 'standing', confidence: 0.94 },
          { id: 'E3', class: 'safety_gate', sordi_class_id: 1090, position: { x: 100, y: 400, w: 300, h: 20 }, state: 'open', confidence: 0.91 },
        ],
        spatial_relationships: [
          { subject: 'E2', relation: 'inside', object: 'E1', distance_estimate: '0.5m' },
          { subject: 'E3', relation: 'adjacent_to', object: 'E1', distance_estimate: '1m' },
        ],
        environment: {
          zone: 'Welding Bay', zone_type: 'welding',
          floor_markings_visible: ['cross_stripes_marking', 'stop_marking'],
          safety_equipment_present: ['guard_railing'],
          safety_equipment_missing: ['safety_gate_closed'],
          signage: ['stop_sign'],
        },
        risk_assessment: {
          detected_hazards: ['ROBOTIC_ZONE_BREACH'],
          risk_level: 5,
          reasoning: 'Worker E2 detected INSIDE active robotic welding cell. Robot arm E1 is in operating state. Safety gate E3 is open — LOTO not followed.',
        },
      },
    },
  },
  {
    label: 'Forklift Proximity',
    threat: 4,
    payload: {
      source: { feedId: 'cam-logistics-1', feedName: 'Logistics Corridor North', zone: 'Logistics Zone' },
      world_state: {
        entities: [
          { id: 'E1', class: 'forklift', sordi_class_id: 2010, position: { x: 340, y: 450, w: 180, h: 220 }, state: 'moving', confidence: 0.92 },
          { id: 'E2', class: 'worker', position: { x: 520, y: 460, w: 60, h: 150 }, state: 'standing', confidence: 0.91 },
          { id: 'E3', class: 'pallet', sordi_class_id: 1100, position: { x: 280, y: 500, w: 100, h: 40 }, state: 'stationary', confidence: 0.88 },
        ],
        spatial_relationships: [
          { subject: 'E1', relation: 'approaching', object: 'E2', distance_estimate: '1.4m' },
        ],
        environment: {
          zone: 'Logistics Zone', zone_type: 'logistics',
          floor_markings_visible: ['walking_marking', 'forklift_marking'],
          safety_equipment_present: ['safety_cone'],
          safety_equipment_missing: ['spring_post'],
          signage: ['forklift_marking'],
        },
        risk_assessment: {
          detected_hazards: ['FORKLIFT_PEDESTRIAN_PROXIMITY'],
          risk_level: 4,
          reasoning: 'Forklift E1 approaching worker E2 at estimated 1.4m — below 2m safe distance. Pedestrian walkway markings visible.',
        },
      },
    },
  },
  {
    label: 'Missing PPE',
    threat: 3,
    payload: {
      source: { feedId: 'cam-stamping-3c', feedName: 'Metal Stamping Press 3C', zone: 'Stamping Area' },
      world_state: {
        entities: [
          { id: 'E1', class: 'worker', position: { x: 400, y: 300, w: 60, h: 150 }, state: 'operating', confidence: 0.93 },
          { id: 'E2', class: 'electrical_jack', sordi_class_id: 1120, position: { x: 420, y: 350, w: 80, h: 60 }, state: 'operating', confidence: 0.89 },
          { id: 'E3', class: 'jack', sordi_class_id: 1115, position: { x: 380, y: 400, w: 60, h: 40 }, state: 'stationary', confidence: 0.86 },
        ],
        spatial_relationships: [
          { subject: 'E1', relation: 'near', object: 'E2', distance_estimate: '0.3m' },
        ],
        environment: {
          zone: 'Stamping Area', zone_type: 'stamping',
          floor_markings_visible: [],
          safety_equipment_present: [],
          safety_equipment_missing: ['safety_glove', 'safety_goggles'],
          signage: [],
        },
        risk_assessment: {
          detected_hazards: ['MISSING_PPE'],
          risk_level: 3,
          reasoning: 'Worker E1 operating electrical jack E2 without safety gloves or goggles. Station requires ANSI Level A4 cut protection.',
        },
      },
    },
  },
  {
    label: 'Blocked Exit',
    threat: 2,
    payload: {
      source: { feedId: 'cam-paint-booth', feedName: 'Paint Booth Entry', zone: 'Paint Shop' },
      world_state: {
        entities: [
          { id: 'E1', class: 'exit_sign', sordi_class_id: 4000, position: { x: 600, y: 50, w: 40, h: 20 }, state: 'stationary', confidence: 0.95 },
          { id: 'E2', class: 'cardboard_box', sordi_class_id: 1070, position: { x: 580, y: 350, w: 80, h: 60 }, state: 'stationary', confidence: 0.88 },
          { id: 'E3', class: 'pallet', sordi_class_id: 1100, position: { x: 560, y: 380, w: 120, h: 40 }, state: 'stationary', confidence: 0.90 },
          { id: 'E4', class: 'stillage', sordi_class_id: 1000, position: { x: 540, y: 300, w: 100, h: 100 }, state: 'stationary', confidence: 0.87 },
        ],
        spatial_relationships: [
          { subject: 'E2', relation: 'blocking', object: 'E1', distance_estimate: '0.5m' },
          { subject: 'E3', relation: 'blocking', object: 'E1', distance_estimate: '1m' },
          { subject: 'E4', relation: 'near', object: 'E1', distance_estimate: '1.5m' },
        ],
        environment: {
          zone: 'Paint Shop', zone_type: 'painting',
          floor_markings_visible: ['cross_stripes_marking'],
          safety_equipment_present: [],
          safety_equipment_missing: [],
          signage: ['exit_sign'],
          cleanliness: 'cluttered',
        },
        risk_assessment: {
          detected_hazards: ['BLOCKED_EXIT'],
          risk_level: 2,
          reasoning: 'Exit sign E1 partially obstructed by stacked materials (E2, E3, E4). Emergency egress path narrowed below OSHA 28-inch minimum.',
        },
      },
    },
  },
  {
    label: 'Fall Risk',
    threat: 4,
    payload: {
      source: { feedId: 'cam-assembly-4b', feedName: 'Assembly Station 4B', zone: 'Assembly Line 3' },
      world_state: {
        entities: [
          { id: 'E1', class: 'worker', position: { x: 500, y: 200, w: 60, h: 150 }, state: 'operating', confidence: 0.93 },
          { id: 'E2', class: 'scissor_lift', sordi_class_id: 1160, position: { x: 480, y: 100, w: 120, h: 300 }, state: 'operating', confidence: 0.90 },
          { id: 'E3', class: 'guard_railing', sordi_class_id: 1080, position: { x: 600, y: 150, w: 30, h: 200 }, state: 'stationary', confidence: 0.85 },
        ],
        spatial_relationships: [
          { subject: 'E1', relation: 'on_top_of', object: 'E2', distance_estimate: '3.5m elevation' },
        ],
        environment: {
          zone: 'Assembly Line 3', zone_type: 'assembly',
          floor_markings_visible: ['cross_stripes_marking'],
          safety_equipment_present: ['guard_railing'],
          safety_equipment_missing: ['safety_harness'],
          signage: [],
        },
        risk_assessment: {
          detected_hazards: ['FALL_RISK'],
          risk_level: 4,
          reasoning: 'Worker E1 operating scissor lift E2 at 3.5m elevation without visible fall harness. Guard railing E3 insufficient. OSHA 1910.28 fall protection required above 4 feet.',
        },
      },
    },
  },
  {
    label: 'Fire Safety',
    threat: 3,
    payload: {
      source: { feedId: 'cam-welding-2a', feedName: 'Robotic Welding Cell 2A', zone: 'Welding Bay' },
      world_state: {
        entities: [
          { id: 'E1', class: 'fire_extinguisher', sordi_class_id: 4030, position: { x: 200, y: 100, w: 30, h: 60 }, state: 'stationary', confidence: 0.92 },
          { id: 'E2', class: 'cardboard_box', sordi_class_id: 1070, position: { x: 190, y: 300, w: 80, h: 60 }, state: 'stationary', confidence: 0.88 },
          { id: 'E3', class: 'pallet', sordi_class_id: 1100, position: { x: 180, y: 340, w: 100, h: 40 }, state: 'stationary', confidence: 0.87 },
          { id: 'E4', class: 'first_aid', sordi_class_id: 3770, position: { x: 700, y: 120, w: 40, h: 30 }, state: 'stationary', confidence: 0.90 },
        ],
        spatial_relationships: [
          { subject: 'E2', relation: 'blocking', object: 'E1', distance_estimate: '0.3m' },
          { subject: 'E3', relation: 'blocking', object: 'E1', distance_estimate: '0.5m' },
        ],
        environment: {
          zone: 'Welding Bay', zone_type: 'welding',
          floor_markings_visible: [],
          safety_equipment_present: ['first_aid'],
          safety_equipment_missing: ['fire_extinguisher_access'],
          signage: [],
        },
        risk_assessment: {
          detected_hazards: ['FIRE_SAFETY_VIOLATION'],
          risk_level: 3,
          reasoning: 'Fire extinguisher E1 obstructed by stacked materials (E2, E3). Extinguisher access blocked — violates OSHA 1910.157 75-foot travel distance requirement.',
        },
      },
    },
  },
  {
    label: 'Exposed Tools',
    threat: 3,
    payload: {
      source: { feedId: 'cam-stamping-3c', feedName: 'Metal Stamping Press 3C', zone: 'Stamping Area' },
      world_state: {
        entities: [
          { id: 'E1', class: 'jack', sordi_class_id: 1115, position: { x: 350, y: 400, w: 60, h: 30 }, state: 'stationary', confidence: 0.91 },
          { id: 'E2', class: 'electrical_jack', sordi_class_id: 1120, position: { x: 380, y: 410, w: 60, h: 40 }, state: 'stationary', confidence: 0.87 },
          { id: 'E3', class: 'trolley', sordi_class_id: 1140, position: { x: 300, y: 380, w: 100, h: 60 }, state: 'stationary', confidence: 0.89 },
          { id: 'E4', class: 'dolly', sordi_class_id: 1110, position: { x: 340, y: 420, w: 80, h: 50 }, state: 'stationary', confidence: 0.85 },
        ],
        spatial_relationships: [
          { subject: 'E1', relation: 'on_top_of', object: 'E3', distance_estimate: '0m' },
          { subject: 'E2', relation: 'adjacent_to', object: 'E1', distance_estimate: '0.2m' },
        ],
        environment: {
          zone: 'Stamping Area', zone_type: 'stamping',
          floor_markings_visible: [],
          safety_equipment_present: [],
          safety_equipment_missing: ['locker', 'cabinet'],
          signage: [],
          cleanliness: 'cluttered',
        },
        risk_assessment: {
          detected_hazards: ['HAZARDOUS_TOOL_EXPOSURE'],
          risk_level: 3,
          reasoning: 'Heavy equipment (jack E1, electrical jack E2) left unsecured on trolley E3 and dolly E4. Trip and crush hazard per OSHA 1910.242.',
        },
      },
    },
  },
  {
    label: 'Vehicle Intrusion',
    threat: 4,
    payload: {
      source: { feedId: 'cam-logistics-1', feedName: 'Logistics Corridor North', zone: 'Logistics Zone' },
      world_state: {
        entities: [
          { id: 'E1', class: 'str', sordi_class_id: 2050, position: { x: 400, y: 300, w: 200, h: 100 }, state: 'moving', confidence: 0.93 },
          { id: 'E2', class: 'worker', position: { x: 450, y: 400, w: 60, h: 150 }, state: 'standing', confidence: 0.90 },
          { id: 'E3', class: 'worker', position: { x: 520, y: 420, w: 60, h: 150 }, state: 'standing', confidence: 0.88 },
          { id: 'E4', class: 'safety_cone', sordi_class_id: 1130, position: { x: 350, y: 450, w: 20, h: 30 }, state: 'stationary', confidence: 0.86 },
        ],
        spatial_relationships: [
          { subject: 'E1', relation: 'approaching', object: 'E2', distance_estimate: '2.0m' },
          { subject: 'E1', relation: 'approaching', object: 'E3', distance_estimate: '2.5m' },
        ],
        environment: {
          zone: 'Logistics Zone', zone_type: 'logistics',
          floor_markings_visible: ['walking_marking'],
          safety_equipment_present: ['safety_cone'],
          safety_equipment_missing: ['spring_post', 'guard_railing'],
          signage: ['stop_sign'],
        },
        risk_assessment: {
          detected_hazards: ['VEHICLE_ZONE_INTRUSION'],
          risk_level: 4,
          reasoning: 'Stacker/reach truck (STR) E1 entering pedestrian walkway zone. Workers E2 and E3 in path. Walking markings visible but vehicle barriers missing.',
        },
      },
    },
  },
  {
    label: 'Spill / Wet Floor',
    threat: 2,
    payload: {
      source: { feedId: 'cam-paint-booth', feedName: 'Paint Booth Entry', zone: 'Paint Shop' },
      world_state: {
        entities: [
          { id: 'E1', class: 'wet_floor_sign', sordi_class_id: 4060, position: { x: 300, y: 400, w: 20, h: 40 }, state: 'stationary', confidence: 0.88 },
          { id: 'E2', class: 'wheelie_bin', sordi_class_id: 1060, position: { x: 250, y: 350, w: 60, h: 80 }, state: 'stationary', confidence: 0.86 },
          { id: 'E3', class: 'vending_machine', sordi_class_id: 1170, position: { x: 500, y: 200, w: 80, h: 180 }, state: 'stationary', confidence: 0.84 },
        ],
        spatial_relationships: [
          { subject: 'E1', relation: 'adjacent_to', object: 'E2', distance_estimate: '1m' },
        ],
        environment: {
          zone: 'Paint Shop', zone_type: 'painting',
          floor_markings_visible: [],
          safety_equipment_present: ['wet_floor_sign'],
          safety_equipment_missing: ['spill_kit'],
          signage: ['wet_floor_sign'],
          cleanliness: 'spill_detected',
        },
        risk_assessment: {
          detected_hazards: ['SPILL_WET_FLOOR'],
          risk_level: 2,
          reasoning: 'Wet floor sign E1 deployed indicating active spill. Wheelie bin E2 nearby. Spill not yet contained — OSHA 1910.22 violation.',
        },
      },
    },
  },
  {
    label: 'Electrical Hazard',
    threat: 4,
    payload: {
      source: { feedId: 'cam-assembly-4b', feedName: 'Assembly Station 4B', zone: 'Assembly Line 3' },
      world_state: {
        entities: [
          { id: 'E1', class: 'electrical_jack', sordi_class_id: 1120, position: { x: 500, y: 450, w: 80, h: 60 }, state: 'stationary', confidence: 0.90 },
          { id: 'E2', class: 'cabinet', sordi_class_id: 1040, position: { x: 600, y: 300, w: 80, h: 150 }, state: 'stationary', confidence: 0.88 },
          { id: 'E3', class: 'worker', position: { x: 540, y: 350, w: 60, h: 150 }, state: 'operating', confidence: 0.91 },
          { id: 'E4', class: 'locker', sordi_class_id: 1050, position: { x: 650, y: 300, w: 60, h: 150 }, state: 'stationary', confidence: 0.87 },
        ],
        spatial_relationships: [
          { subject: 'E3', relation: 'near', object: 'E1', distance_estimate: '0.5m' },
          { subject: 'E1', relation: 'adjacent_to', object: 'E2', distance_estimate: '1m' },
        ],
        environment: {
          zone: 'Assembly Line 3', zone_type: 'assembly',
          floor_markings_visible: [],
          safety_equipment_present: ['cabinet'],
          safety_equipment_missing: ['gfci_outlet'],
          signage: [],
          cleanliness: 'spill_detected',
        },
        risk_assessment: {
          detected_hazards: ['ELECTRICAL_HAZARD'],
          risk_level: 4,
          reasoning: 'Electrical jack E1 operating near liquid on floor. Worker E3 nearby without insulated gloves. Electrical cabinet E2 open. Electrocution risk — OSHA 1910.303 and NFPA 70E violation.',
        },
      },
    },
  },
]


function formatTimeAgo(timestamp: string): string {
  const diff = Date.now() - new Date(timestamp).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'Now'
  if (mins < 60) return `${mins}m`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h`
  return `${Math.floor(hours / 24)}d`
}

export default function Dashboard({ stats, feeds, alerts, onViewChange }: DashboardProps) {
  const [dispatching, setDispatching] = useState<string | null>(null)
  const [lastResult, setLastResult] = useState<any>(null)
  const [service2Status, setService2Status] = useState<'unknown' | 'online' | 'offline'>('unknown')

  const checkService2 = async () => {
    try {
      const result = await window.electronAPI.service2Health()
      setService2Status(result.status === 'healthy' ? 'online' : 'offline')
    } catch {
      setService2Status('offline')
    }
  }

  const dispatchTest = async (scenario: typeof TEST_SCENARIOS[0]) => {
    setDispatching(scenario.label)
    setLastResult(null)

    const payload = {
      id: `VIO-${Date.now()}-${Math.random().toString(36).slice(2, 5).toUpperCase()}`,
      timestamp: new Date().toISOString(),
      ...scenario.payload,
      metadata: { modelUsed: 'test-dispatch', sentinelVersion: '1.0.0' },
    }

    try {
      const result = await window.electronAPI.dispatchHazard(payload)
      setLastResult(result)
    } catch (err: any) {
      setLastResult({ error: err.message })
    } finally {
      setDispatching(null)
    }
  }

  return (
    <div className="dashboard">
      <div className="dashboard__stats">
        <div className="stat-card stat-card--feeds">
          <div className="stat-card__header">
            <span className="stat-card__label">Total Feeds</span>
            <div className="stat-card__icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path d="M23 19a2 2 0 01-2 2H3a2 2 0 01-2-2V8a2 2 0 012-2h4l2-3h6l2 3h4a2 2 0 012 2z" />
                <circle cx="12" cy="13" r="4" />
              </svg>
            </div>
          </div>
          <div className="stat-card__value">{stats?.totalFeeds ?? '-'}</div>
          <div className="stat-card__subtitle">{stats?.offlineFeeds ?? 0} offline</div>
        </div>

        <div className="stat-card stat-card--online">
          <div className="stat-card__header">
            <span className="stat-card__label">Feeds Online</span>
            <div className="stat-card__icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path d="M22 11.08V12a10 10 0 11-5.93-9.14" />
                <polyline points="22 4 12 14.01 9 11.01" />
              </svg>
            </div>
          </div>
          <div className="stat-card__value">{stats?.onlineFeeds ?? '-'}</div>
          <div className="stat-card__subtitle">+ {stats?.analyzingFeeds ?? 0} analyzing</div>
        </div>

        <div className="stat-card stat-card--alerts">
          <div className="stat-card__header">
            <span className="stat-card__label">Active Alerts</span>
            <div className="stat-card__icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
                <line x1="12" y1="9" x2="12" y2="13" />
                <line x1="12" y1="17" x2="12.01" y2="17" />
              </svg>
            </div>
          </div>
          <div className="stat-card__value">{stats?.activeAlerts ?? '-'}</div>
          <div className="stat-card__subtitle">{stats?.totalAlerts ?? 0} total today</div>
        </div>

        <div className="stat-card stat-card--critical">
          <div className="stat-card__header">
            <span className="stat-card__label">Critical</span>
            <div className="stat-card__icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                <polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2" />
                <line x1="12" y1="8" x2="12" y2="12" />
                <line x1="12" y1="16" x2="12.01" y2="16" />
              </svg>
            </div>
          </div>
          <div className="stat-card__value">{stats?.criticalAlerts ?? '-'}</div>
          <div className="stat-card__subtitle">Threat level ≥ 4</div>
        </div>
      </div>

      <div className="dashboard__sections">
        <div className="dashboard__section">
          <div className="dashboard__section-header">
            <div className="dashboard__section-title">
              Recent Violations <span>— Priority sorted</span>
            </div>
            <button className="dashboard__view-all" onClick={() => onViewChange('alerts')}>
              View All →
            </button>
          </div>
          {alerts.length === 0 && (
            <div className="dashboard__empty">
              <span className="dashboard__empty-icon">◇</span>
              <span>No violations detected — all clear</span>
            </div>
          )}
          {alerts
            .sort((a, b) => b.threatLevel - a.threatLevel)
            .slice(0, 4)
            .map(alert => (
              <div
                key={alert.id}
                className={`recent-alert recent-alert--threat-${alert.threatLevel}`}
              >
                <div className="recent-alert__level">{alert.threatLevel}</div>
                <div className="recent-alert__info">
                  <div className="recent-alert__type">
                    {alert.violationType.replace(/_/g, ' ')}
                  </div>
                  <div className="recent-alert__zone">{alert.zone}</div>
                </div>
                <div className="recent-alert__time">{formatTimeAgo(alert.timestamp)}</div>
                <div className={`recent-alert__status recent-alert__status--${alert.status}`} />
              </div>
            ))}
        </div>

        <div className="dashboard__section">
          <div className="dashboard__section-header">
            <div className="dashboard__section-title">
              Camera Overview <span>— {feeds.length} feeds</span>
            </div>
            <button className="dashboard__view-all" onClick={() => onViewChange('feeds')}>
              View All →
            </button>
          </div>
          <div className="dashboard__feeds-grid">
            {feeds.slice(0, 6).map(feed => (
              <div key={feed.id} className={`mini-feed mini-feed--${feed.status}`}>
                <div className="mini-feed__status">
                  <span className="mini-feed__dot" />
                  <span className="mini-feed__status-label">
                    {feed.status === 'online' ? 'Live' : feed.status === 'analyzing' ? 'Analyzing' : 'Offline'}
                  </span>
                </div>
                <div className="mini-feed__name">{feed.name}</div>
                <div className="mini-feed__zone">{feed.zone}</div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="dashboard__test-panel">
        <div className="dashboard__section-header">
          <div className="dashboard__section-title">
            Service 2 Integration Test
            <span className={`test-panel__status test-panel__status--${service2Status}`}>
              {service2Status === 'online' ? '● Connected' : service2Status === 'offline' ? '● Offline' : '○ Unknown'}
            </span>
          </div>
          <button className="dashboard__view-all" onClick={checkService2}>
            Check Connection
          </button>
        </div>
        <div className="test-panel__scenarios">
          {TEST_SCENARIOS.map(scenario => (
            <button
              key={scenario.label}
              className={`test-panel__btn test-panel__btn--threat-${scenario.threat}`}
              onClick={() => dispatchTest(scenario)}
              disabled={dispatching !== null}
            >
              <span className="test-panel__btn-threat">{scenario.threat}</span>
              <span className="test-panel__btn-label">
                {dispatching === scenario.label ? 'Dispatching...' : scenario.label}
              </span>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="14" height="14">
                <path d="M22 2L11 13" /><path d="M22 2L15 22L11 13L2 9L22 2Z" />
              </svg>
            </button>
          ))}
        </div>
        {lastResult && (
          <div className={`test-panel__result ${lastResult.error ? 'test-panel__result--error' : ''}`}>
            {lastResult.error ? (
              <span>✕ Error: {lastResult.error}</span>
            ) : lastResult.ticket ? (
              <>
                <span className="test-panel__result-success">✓ Ticket Created</span>
                <span className="test-panel__result-id">{lastResult.ticket.ticketId}</span>
                <span className="test-panel__result-detail">
                  Threat {lastResult.ticket.threatLevel} · {lastResult.ticket.urgency} · {lastResult.ticket.analysis?.method}
                </span>
                <span className="test-panel__result-time">{lastResult.analysisTimeMs?.toFixed(0)}ms</span>
              </>
            ) : (
              <span>{lastResult.message || 'Done'}</span>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
