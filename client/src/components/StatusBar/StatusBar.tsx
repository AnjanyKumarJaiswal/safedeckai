import { SystemStats } from '../../types'
import './StatusBar.css'

interface StatusBarProps {
  stats: SystemStats | null
}

export default function StatusBar({ stats }: StatusBarProps) {
  return (
    <div className="statusbar">
      <div className="statusbar__left">
        <div className="statusbar__item">
          <span className="statusbar__dot statusbar__dot--green" />
          Sentinel Connected
        </div>
        <div className="statusbar__separator" />
        <div className="statusbar__item">
          <span className="statusbar__dot statusbar__dot--green" />
          Service 2: Ready
        </div>
        <div className="statusbar__separator" />
        <div className="statusbar__item">
          {stats && stats.criticalAlerts > 0 ? (
            <span className="statusbar__dot statusbar__dot--red" />
          ) : (
            <span className="statusbar__dot statusbar__dot--green" />
          )}
          {stats?.totalFeeds ?? 0} feeds monitored
        </div>
      </div>

      <div className="statusbar__right">
        <span className="statusbar__model">gemini-2.0-flash</span>
        <div className="statusbar__separator" />
        <span className="statusbar__version">SafeDeckAI v1.0.0</span>
      </div>
    </div>
  )
}
