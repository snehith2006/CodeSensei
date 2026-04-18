/**
 * StatusBar — Top bar showing API health and indexed chunk count.
 * Green dot = connected, Red dot = API down.
 */

import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { Brain, Circle } from 'lucide-react'

export default function StatusBar() {
  const [health, setHealth] = useState(null)
  const [error, setError]   = useState(false)

  useEffect(() => {
    const check = async () => {
      try {
        const data = await api.health()
        setHealth(data)
        setError(false)
      } catch {
        setError(true)
      }
    }
    check()
    // Re-check every 30 seconds
    const interval = setInterval(check, 30000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '10px 20px',
      background: 'var(--bg-secondary)',
      borderBottom: '1px solid var(--border)',
      flexShrink: 0,
    }}>
      {/* Logo */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <Brain size={22} color="var(--accent)" />
        <span style={{ fontWeight: 700, fontSize: 16, color: 'var(--text-primary)' }}>
          CodeSensei
        </span>
        <span style={{
          fontSize: 11,
          color: 'var(--text-muted)',
          background: 'var(--bg-tertiary)',
          padding: '2px 8px',
          borderRadius: 20,
          border: '1px solid var(--border)',
        }}>
          v1.0
        </span>
      </div>

      {/* Status */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
        {health && (
          <span style={{ color: 'var(--text-secondary)', fontSize: 13 }}>
            <span style={{ color: 'var(--accent)', fontWeight: 600 }}>
              {health.chunks_indexed}
            </span> chunks indexed
          </span>
        )}
        <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
          <Circle
            size={8}
            fill={error ? 'var(--error)' : 'var(--success)'}
            color={error ? 'var(--error)' : 'var(--success)'}
          />
          <span style={{
            fontSize: 12,
            color: error ? 'var(--error)' : 'var(--success)'
          }}>
            {error ? 'API Offline' : 'Connected'}
          </span>
        </div>
      </div>
    </div>
  )
}