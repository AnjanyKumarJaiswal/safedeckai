import { CameraFeed } from '../../types'
import './FeedGrid.css'

interface FeedGridProps {
  feeds: CameraFeed[]
}

function FeedCard({ feed }: { feed: CameraFeed }) {
  const statusLabel = {
    online: 'LIVE',
    analyzing: 'ANALYZING',
    offline: 'OFFLINE',
  }

  return (
    <div className={`feed-card feed-card--${feed.status}`}>
      <div className="feed-card__preview">
        <div className="feed-card__grid-bg" />

        <div className="feed-card__live">
          <span className="feed-card__live-dot" />
          {statusLabel[feed.status]}
        </div>

        <div className="feed-card__preview-content">
          <div className="feed-card__preview-icon">
            {feed.status === 'online' ? (
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <path d="M23 19a2 2 0 01-2 2H3a2 2 0 01-2-2V8a2 2 0 012-2h4l2-3h6l2 3h4a2 2 0 012 2z" />
                <circle cx="12" cy="13" r="4" />
              </svg>
            ) : feed.status === 'analyzing' ? (
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <circle cx="12" cy="12" r="10" />
                <polyline points="12 6 12 12 16 14" />
              </svg>
            ) : (
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                <line x1="1" y1="1" x2="23" y2="23" />
                <path d="M21 21H3a2 2 0 01-2-2V8a2 2 0 012-2h4l2-3h6l2 3h4a2 2 0 012 2v9.5" />
                <path d="M14.12 14.12A3 3 0 119.88 9.88" />
              </svg>
            )}
          </div>
          <span className="feed-card__preview-text">
            {feed.status === 'online'
              ? 'Video stream active'
              : feed.status === 'analyzing'
              ? 'VLM processing frame...'
              : 'Feed disconnected'}
          </span>
        </div>
      </div>

      <div className="feed-card__info">
        <div className="feed-card__name">{feed.name}</div>
        <div className="feed-card__meta">
          <span className="feed-card__zone">
            <svg className="feed-card__zone-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0118 0z" />
              <circle cx="12" cy="10" r="3" />
            </svg>
            {feed.zone}
          </span>
          <span className="feed-card__id">{feed.id}</span>
        </div>
      </div>
    </div>
  )
}

export default function FeedGrid({ feeds }: FeedGridProps) {
  return (
    <div className="feed-grid">
      {feeds.map(feed => (
        <FeedCard key={feed.id} feed={feed} />
      ))}
    </div>
  )
}
