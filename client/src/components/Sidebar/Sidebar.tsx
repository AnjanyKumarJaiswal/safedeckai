import { ViewMode } from '../../types'
import './Sidebar.css'

interface SidebarProps {
  currentView: ViewMode
  onViewChange: (view: ViewMode) => void
  collapsed: boolean
  onToggleCollapse: () => void
  activeAlerts: number
}

export default function Sidebar({
  currentView,
  onViewChange,
  collapsed,
  onToggleCollapse,
  activeAlerts,
}: SidebarProps) {
  return (
    <aside className={`sidebar ${collapsed ? 'sidebar--collapsed' : ''}`}>
      {/* System Status */}
      <div className="sidebar__system-badge">
        <div className="sidebar__system-status">
          <div className="sidebar__system-dot" />
          <span className="sidebar__system-label">System Active</span>
        </div>
      </div>

      {/* Navigation */}
      <nav className="sidebar__nav">
        <span className="sidebar__nav-label">Monitor</span>

        <div
          className={`sidebar__nav-item ${currentView === 'dashboard' ? 'sidebar__nav-item--active' : ''}`}
          onClick={() => onViewChange('dashboard')}
        >
          <span className="sidebar__nav-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <rect x="3" y="3" width="7" height="7" rx="1" />
              <rect x="14" y="3" width="7" height="7" rx="1" />
              <rect x="3" y="14" width="7" height="7" rx="1" />
              <rect x="14" y="14" width="7" height="7" rx="1" />
            </svg>
          </span>
          <span className="sidebar__nav-text">Dashboard</span>
        </div>

        <div
          className={`sidebar__nav-item ${currentView === 'feeds' ? 'sidebar__nav-item--active' : ''}`}
          onClick={() => onViewChange('feeds')}
        >
          <span className="sidebar__nav-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M23 19a2 2 0 01-2 2H3a2 2 0 01-2-2V8a2 2 0 012-2h4l2-3h6l2 3h4a2 2 0 012 2z" />
              <circle cx="12" cy="13" r="4" />
            </svg>
          </span>
          <span className="sidebar__nav-text">Camera Feeds</span>
        </div>

        <div
          className={`sidebar__nav-item ${currentView === 'alerts' ? 'sidebar__nav-item--active' : ''}`}
          onClick={() => onViewChange('alerts')}
        >
          <span className="sidebar__nav-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <path d="M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" />
              <line x1="12" y1="9" x2="12" y2="13" />
              <line x1="12" y1="17" x2="12.01" y2="17" />
            </svg>
          </span>
          <span className="sidebar__nav-text">Alerts</span>
          {activeAlerts > 0 && (
            <span className="sidebar__nav-badge">{activeAlerts}</span>
          )}
        </div>

        <span className="sidebar__nav-label">Analysis</span>

        <div
          className={`sidebar__nav-item ${currentView === 'analytics' ? 'sidebar__nav-item--active' : ''}`}
          onClick={() => onViewChange('analytics')}
        >
          <span className="sidebar__nav-icon">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
              <line x1="18" y1="20" x2="18" y2="10" />
              <line x1="12" y1="20" x2="12" y2="4" />
              <line x1="6" y1="20" x2="6" y2="14" />
            </svg>
          </span>
          <span className="sidebar__nav-text">Analytics</span>
        </div>
      </nav>

      {/* Collapse Toggle */}
      <div className="sidebar__footer">
        <button className="sidebar__toggle" onClick={onToggleCollapse}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="15 18 9 12 15 6" />
          </svg>
          <span className="sidebar__toggle-text">Collapse</span>
        </button>
      </div>
    </aside>
  )
}
