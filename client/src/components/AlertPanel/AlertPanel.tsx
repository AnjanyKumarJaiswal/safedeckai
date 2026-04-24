import { useState } from 'react'
import { Alert } from '../../types'
import './AlertPanel.css'

interface AlertPanelProps {
  alerts: Alert[]
  onAcknowledge: (alertId: string) => void
}

type FilterType = 'all' | 'active' | 'acknowledged' | 'resolved'

function formatTimeAgo(timestamp: string): string {
  const diff = Date.now() - new Date(timestamp).getTime()
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return 'Just now'
  if (mins < 60) return `${mins}m ago`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}h ago`
  return `${Math.floor(hours / 24)}d ago`
}

function AlertCard({ alert, onAcknowledge, onImageClick }: {
  alert: Alert
  onAcknowledge: (id: string) => void
  onImageClick?: (url: string, type: string) => void
}) {
  const confidenceLevel = alert.confidence >= 0.9 ? 'high' : alert.confidence >= 0.7 ? 'medium' : 'low'

  return (
    <div className={`alert-card alert-card--threat-${alert.threatLevel}`}>
      <div className="alert-card__header">
        <div className="alert-card__header-left">
          <div className="alert-card__threat-badge">
            {alert.threatLevel}
          </div>
          <div className="alert-card__title-group">
            <div className="alert-card__violation-type">
              {alert.violationType.replace(/_/g, ' ')}
            </div>
            <div className="alert-card__feed-name">{alert.feedName}</div>
          </div>
        </div>
        <div className="alert-card__status-group">
          <span className={`alert-card__status alert-card__status--${alert.status}`}>
            {alert.status}
          </span>
          {alert.status === 'active' && (
            <button
              className="alert-card__ack-btn"
              onClick={() => onAcknowledge(alert.id)}
            >
              Acknowledge
            </button>
          )}
        </div>
      </div>

      <div className="alert-card__description">{alert.description}</div>

      <div className="alert-card__reasoning">
        <div className="alert-card__reasoning-label">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 2a7 7 0 017 7c0 3-2 5.5-4 7.5S12 20 12 22c0-2-1-2.5-3-4.5S5 12 5 9a7 7 0 017-7z" />
          </svg>
          AI Reasoning
        </div>
        <div className="alert-card__reasoning-text">{alert.reasoning}</div>
      </div>

      {alert.referenceImageUrl && (
        <div className="alert-card__image-section">
          <div className="alert-card__image-label">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="12" height="12">
              <rect x="3" y="3" width="18" height="18" rx="2" />
              <circle cx="8.5" cy="8.5" r="1.5" />
              <polyline points="21 15 16 10 5 21" />
            </svg>
            Reference — SORDI Industrial Match
            <span className="alert-card__image-hint">Click to enlarge</span>
          </div>
          <div
            className="alert-card__image-wrapper"
            onClick={() => onImageClick?.(alert.referenceImageUrl!, alert.violationType)}
            role="button"
            tabIndex={0}
          >
            <img
              src={alert.referenceImageUrl}
              alt={`Reference scene for ${alert.violationType}`}
              className="alert-card__reference-image"
              loading="lazy"
              onError={(e) => { (e.target as HTMLImageElement).style.display = 'none' }}
            />
          </div>
        </div>
      )}

      <div className="alert-card__footer">
        <div className="alert-card__meta">
          <span className="alert-card__meta-item">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </svg>
            {formatTimeAgo(alert.timestamp)}
          </span>
          <span className="alert-card__meta-item">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0118 0z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
            {alert.zone}
          </span>
          <span className="alert-card__meta-item">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="2" y="3" width="20" height="14" rx="2" ry="2" />
              <line x1="8" y1="21" x2="16" y2="21" />
              <line x1="12" y1="17" x2="12" y2="21" />
            </svg>
            {alert.id}
          </span>
        </div>
        <span className={`alert-card__confidence alert-card__confidence--${confidenceLevel}`}>
          {(alert.confidence * 100).toFixed(0)}% conf.
        </span>
      </div>
    </div>
  )
}

export default function AlertPanel({ alerts, onAcknowledge }: AlertPanelProps) {
  const [filter, setFilter] = useState<FilterType>('all')
  const [lightbox, setLightbox] = useState<{ url: string; type: string } | null>(null)

  const filteredAlerts = filter === 'all'
    ? alerts
    : alerts.filter(a => a.status === filter)

  const activeCount = alerts.filter(a => a.status === 'active').length

  return (
    <div className="alert-panel">
      <div className="alert-panel__header">
        <div className="alert-panel__title">
          Violation Alerts
          {activeCount > 0 && (
            <span className="alert-panel__count">{activeCount} active</span>
          )}
        </div>
        <div className="alert-panel__filters">
          {(['all', 'active', 'acknowledged', 'resolved'] as FilterType[]).map(f => (
            <button
              key={f}
              className={`alert-panel__filter ${filter === f ? 'alert-panel__filter--active' : ''}`}
              onClick={() => setFilter(f)}
            >
              {f.charAt(0).toUpperCase() + f.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {filteredAlerts
        .sort((a, b) => b.threatLevel - a.threatLevel)
        .map(alert => (
          <AlertCard
            key={alert.id}
            alert={alert}
            onAcknowledge={onAcknowledge}
            onImageClick={(url, type) => setLightbox({ url, type })}
          />
        ))}

      {filteredAlerts.length === 0 && (
        <div style={{
          textAlign: 'center',
          padding: '40px',
          color: 'var(--text-muted)',
          fontSize: '13px',
        }}>
          No {filter !== 'all' ? filter : ''} alerts found
        </div>
      )}

      {lightbox && (
        <div
          className="lightbox-overlay"
          onClick={() => setLightbox(null)}
          onKeyDown={(e) => { if (e.key === 'Escape') setLightbox(null) }}
          role="dialog"
          tabIndex={0}
        >
          <div className="lightbox-content" onClick={(e) => e.stopPropagation()}>
            <button className="lightbox-close" onClick={() => setLightbox(null)}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="20" height="20">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
            <div className="lightbox-label">
              SORDI Reference — {lightbox.type.replace(/_/g, ' ')}
            </div>
            <img
              src={lightbox.url}
              alt={`Full reference for ${lightbox.type}`}
              className="lightbox-image"
            />
          </div>
        </div>
      )}
    </div>
  )
}
