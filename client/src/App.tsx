import { useState, useEffect, useCallback } from 'react'
import Titlebar from './components/Titlebar/Titlebar'
import Sidebar from './components/Sidebar/Sidebar'
import Header from './components/Header/Header'
import Dashboard from './components/Dashboard/Dashboard'
import FeedGrid from './components/FeedGrid/FeedGrid'
import AlertPanel from './components/AlertPanel/AlertPanel'
import StatusBar from './components/StatusBar/StatusBar'
import { CameraFeed, Alert, SystemStats, ViewMode } from './types'
import './App.css'

function App() {
  const [currentView, setCurrentView] = useState<ViewMode>('dashboard')
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [feeds, setFeeds] = useState<CameraFeed[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [stats, setStats] = useState<SystemStats | null>(null)

  const loadData = useCallback(async () => {
    try {
      const [feedsData, alertsData, statsData] = await Promise.all([
        window.electronAPI.getFeeds(),
        window.electronAPI.getAlerts(),
        window.electronAPI.getStats(),
      ])
      setFeeds(feedsData)
      setAlerts(alertsData)
      setStats(statsData)
    } catch (err) {
      console.error('Failed to load data:', err)
    }
  }, [])

  useEffect(() => {
    loadData()
    const interval = setInterval(loadData, 5000)
    return () => clearInterval(interval)
  }, [loadData])

  const handleAcknowledge = async (alertId: string) => {
    await window.electronAPI.acknowledgeAlert(alertId)
    loadData()
  }

  const renderContent = () => {
    switch (currentView) {
      case 'dashboard':
        return (
          <Dashboard
            stats={stats}
            feeds={feeds}
            alerts={alerts}
            onViewChange={setCurrentView}
          />
        )
      case 'feeds':
        return <FeedGrid feeds={feeds} />
      case 'alerts':
        return <AlertPanel alerts={alerts} onAcknowledge={handleAcknowledge} />
      case 'analytics':
        return (
          <div className="analytics-placeholder">
            <div className="analytics-placeholder__icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <line x1="18" y1="20" x2="18" y2="10" />
                <line x1="12" y1="20" x2="12" y2="4" />
                <line x1="6" y1="20" x2="6" y2="14" />
              </svg>
            </div>
            <div className="analytics-placeholder__title">Analytics Dashboard</div>
            <div className="analytics-placeholder__text">
              Advanced analytics with violation trends, zone heatmaps, and compliance scoring will be available here. Data is being collected from active monitoring sessions.
            </div>
            <div className="analytics-placeholder__badge">Coming in v1.1</div>
          </div>
        )
      default:
        return null
    }
  }

  return (
    <div className="app">
      <Titlebar />
      <div className="app__body">
        <Sidebar
          currentView={currentView}
          onViewChange={setCurrentView}
          collapsed={sidebarCollapsed}
          onToggleCollapse={() => setSidebarCollapsed(!sidebarCollapsed)}
          activeAlerts={stats?.activeAlerts ?? 0}
        />
        <div className="app__main">
          <Header currentView={currentView} stats={stats} />
          <div className="app__content">
            {renderContent()}
          </div>
          <StatusBar stats={stats} />
        </div>
      </div>
    </div>
  )
}

export default App
