export interface CameraFeed {
  id: string
  name: string
  zone: string
  url: string
  status: 'online' | 'offline' | 'analyzing'
}

export interface Alert {
  id: string
  timestamp: string
  feedId: string
  feedName: string
  zone: string
  violationType: string
  description: string
  threatLevel: 1 | 2 | 3 | 4 | 5
  confidence: number
  reasoning: string
  status: 'active' | 'resolved' | 'acknowledged'
  referenceImageUrl?: string
}

export interface SystemStats {
  totalFeeds: number
  onlineFeeds: number
  analyzingFeeds: number
  offlineFeeds: number
  activeAlerts: number
  totalAlerts: number
  criticalAlerts: number
}

export interface Ticket {
  ticketId: string
  sourceViolationId: string
  threatLevel: number
  urgency: string
  status: string
  location: {
    zone: string
    station: string
    navigationHint: string
  }
  protocol: string
  steps: string[]
  references: string[]
  assignedTo: string
  createdAt: string
  violation: {
    type: string
    description: string
    originalThreatLevel: number
    confidence: number
  }
  source: {
    feedId: string
    feedName: string
    zone: string
  }
  analysis: {
    method: string
    modelUsed: string
    threatJustification: string
    requiresImmediateAction: boolean
    immediateActions: string[]
    rootCauseAnalysis: string
    preventiveMeasures: string[]
    additionalNotes: string
  }
  timeline: {
    detectedAt: string
    analyzedAt: string
    resolvedAt: string | null
    verifiedAt: string | null
  }
}

export interface HazardPayload {
  id: string
  timestamp: string
  source: {
    feedId: string
    feedName: string
    zone: string
  }
  violation: {
    type: string
    description: string
    threatLevel: number
    confidence: number
  }
  context: {
    frameBase64: string
    aiReasoning: string
    detectedEntities: string[]
  }
  metadata?: Record<string, any>
}

export type ViewMode = 'dashboard' | 'feeds' | 'alerts' | 'analytics'
