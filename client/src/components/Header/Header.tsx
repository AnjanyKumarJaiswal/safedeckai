import { useState, useEffect } from 'react'
import { SystemStats, ViewMode } from '../../types'
import './Header.css'

const VIEW_TITLES: Record<ViewMode, string> = {
  dashboard: 'Command Center',
  feeds: 'Camera Feeds',
  alerts: 'Alert Console',
  analytics: 'Analytics',
}

interface HeaderProps {
  currentView: ViewMode
  stats: SystemStats | null
}

export default function Header({ currentView, stats }: HeaderProps) {
  const [time, setTime] = useState(new Date())

  useEffect(() => {
    const interval = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(interval)
  }, [])

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
      hour12: false,
    })
  }

  return (
    <header className="header">
      <div className="header__left">
        <h1 className="header__title">
          <span className="header__title-icon">◆</span>
          {VIEW_TITLES[currentView]}
        </h1>
        <div className="header__breadcrumb">
          <span>Factory Sentinel</span>
          <span className="header__breadcrumb-sep">/</span>
          <span>{VIEW_TITLES[currentView]}</span>
        </div>
      </div>

      <div className="header__right">
        {stats && (
          <>
            <div className="header__stat header__stat--online">
              <span className="header__stat-dot" />
              {stats.onlineFeeds} Online
            </div>
            {stats.analyzingFeeds > 0 && (
              <div className="header__stat header__stat--analyzing">
                <span className="header__stat-dot" />
                {stats.analyzingFeeds} Analyzing
              </div>
            )}
            {stats.activeAlerts > 0 && (
              <div className="header__stat header__stat--alerts">
                <span className="header__stat-dot" />
                {stats.activeAlerts} Active Alert{stats.activeAlerts > 1 ? 's' : ''}
              </div>
            )}
          </>
        )}
        <div className="header__time">{formatTime(time)}</div>
      </div>
    </header>
  )
}
