import { useState, useEffect } from 'react'
import './Titlebar.css'

export default function Titlebar() {
  const [isMaximized, setIsMaximized] = useState(false)

  useEffect(() => {
    window.electronAPI.isMaximized().then(setIsMaximized)
    window.electronAPI.onMaximizedChange(setIsMaximized)
  }, [])

  return (
    <div className="titlebar">
      <div className="titlebar__brand">
        <div className="titlebar__logo">S</div>
        <span className="titlebar__name">
          <span>SafeDeck</span>AI — Factory Sentinel
        </span>
      </div>

      <div className="titlebar__controls">
        <button
          className="titlebar__btn"
          onClick={() => window.electronAPI.minimizeWindow()}
          title="Minimize"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="5" y1="12" x2="19" y2="12" />
          </svg>
        </button>
        <button
          className="titlebar__btn"
          onClick={() => window.electronAPI.maximizeWindow()}
          title={isMaximized ? 'Restore' : 'Maximize'}
        >
          {isMaximized ? (
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="8" y="4" width="12" height="12" rx="1" />
              <path d="M4 8v10a2 2 0 002 2h10" />
            </svg>
          ) : (
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <rect x="4" y="4" width="16" height="16" rx="2" />
            </svg>
          )}
        </button>
        <button
          className="titlebar__btn titlebar__btn--close"
          onClick={() => window.electronAPI.closeWindow()}
          title="Close"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <line x1="6" y1="6" x2="18" y2="18" />
            <line x1="18" y1="6" x2="6" y2="18" />
          </svg>
        </button>
      </div>
    </div>
  )
}
