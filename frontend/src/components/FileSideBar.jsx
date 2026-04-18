/**
 * FilesSidebar — Shows all indexed files.
 * Clicking a file scopes subsequent queries to that file only.
 */

import { useEffect, useState } from 'react'
import { api } from '../services/api'
import { FileCode, RefreshCw, Filter, X } from 'lucide-react'

export default function FilesSidebar({ activeFile, onFileSelect }) {
  const [sources, setSources] = useState([])
  const [loading, setLoading] = useState(false)

  const fetchSources = async () => {
    setLoading(true)
    try {
      const data = await api.getSources()
      setSources(data.sources || [])
    } catch (e) {
      console.error('Failed to fetch sources:', e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchSources() }, [])

  const getFileIcon = (filename) => {
    const ext = filename.split('.').pop()
    const colors = {
      py: '#3b8ede', js: '#f7df1e', ts: '#3178c6',
      jsx: '#61dafb', tsx: '#61dafb', java: '#f89820',
      go: '#00acd7', rs: '#f74c00', md: '#8b949e',
    }
    return colors[ext] || 'var(--text-muted)'
  }

  return (
    <div style={{
      width: 220,
      background: 'var(--bg-secondary)',
      borderRight: '1px solid var(--border)',
      display: 'flex',
      flexDirection: 'column',
      flexShrink: 0,
    }}>
      {/* Header */}
      <div style={{
        padding: '14px 16px',
        borderBottom: '1px solid var(--border)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
      }}>
        <span style={{
          fontSize: 11,
          fontWeight: 600,
          textTransform: 'uppercase',
          letterSpacing: '0.8px',
          color: 'var(--text-secondary)',
        }}>
          Indexed Files
        </span>
        <button
          onClick={fetchSources}
          style={{
            background: 'none',
            border: 'none',
            cursor: 'pointer',
            color: 'var(--text-muted)',
            padding: 2,
            display: 'flex',
          }}
          title="Refresh"
        >
          <RefreshCw size={13} />
        </button>
      </div>

      {/* Active filter badge */}
      {activeFile && (
        <div style={{
          margin: '8px 10px',
          padding: '6px 10px',
          background: 'var(--accent-subtle)',
          border: '1px solid var(--accent)',
          borderRadius: 6,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 6,
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
            <Filter size={11} color="var(--accent)" />
            <span style={{
              fontSize: 11,
              color: 'var(--accent)',
              overflow: 'hidden',
              textOverflow: 'ellipsis',
              whiteSpace: 'nowrap',
              maxWidth: 110,
            }}>
              {activeFile}
            </span>
          </div>
          <button
            onClick={() => onFileSelect(null)}
            style={{
              background: 'none', border: 'none',
              cursor: 'pointer', color: 'var(--accent)',
              padding: 0, display: 'flex',
            }}
          >
            <X size={12} />
          </button>
        </div>
      )}

      {/* File list */}
      <div style={{ overflowY: 'auto', flex: 1, padding: '6px 0' }}>
        {loading ? (
          <div style={{
            padding: '20px 16px',
            color: 'var(--text-muted)',
            fontSize: 12,
            textAlign: 'center',
          }}>
            Loading...
          </div>
        ) : sources.length === 0 ? (
          <div style={{
            padding: '20px 16px',
            color: 'var(--text-muted)',
            fontSize: 12,
            textAlign: 'center',
            lineHeight: 1.8,
          }}>
            No files indexed yet.<br />
            Use the Index tab to add a repo.
          </div>
        ) : (
          sources.map(source => (
            <button
              key={source}
              onClick={() => onFileSelect(activeFile === source ? null : source)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                width: '100%',
                padding: '7px 16px',
                background: activeFile === source
                  ? 'var(--accent-subtle)' : 'none',
                border: 'none',
                borderLeft: activeFile === source
                  ? '2px solid var(--accent)' : '2px solid transparent',
                cursor: 'pointer',
                textAlign: 'left',
                color: activeFile === source
                  ? 'var(--accent)' : 'var(--text-secondary)',
              }}
            >
              <FileCode size={13} color={getFileIcon(source)} />
              <span style={{
                fontSize: 12,
                overflow: 'hidden',
                textOverflow: 'ellipsis',
                whiteSpace: 'nowrap',
              }}>
                {source}
              </span>
            </button>
          ))
        )}
      </div>
    </div>
  )
}