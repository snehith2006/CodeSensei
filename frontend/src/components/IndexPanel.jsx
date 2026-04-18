/**
 * IndexPanel — Form to index a new repository.
 * Shows progress and results after indexing.
 */

import { useState } from 'react'
import { api } from '../services/api'
import { FolderOpen, Zap, Trash2, CheckCircle, AlertCircle } from 'lucide-react'

export default function IndexPanel({ onIndexed, repoPath, setRepoPath }) {
  const [clearing, setClearing] = useState(false)
  const [loading, setLoading]     = useState(false)
  const [result, setResult]       = useState(null)
  const [error, setError]         = useState(null)

  const handleIndex = async () => {
    if (!repoPath.trim()) return
    setLoading(true)
    setResult(null)
    setError(null)

    try {
      const data = await api.indexRepo(repoPath.trim(), clearing)
      setResult(data)
      onIndexed?.()       // Refresh sidebar
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const handleClear = async () => {
    if (!confirm('Clear all indexed data?')) return
    try {
      await api.clearIndex()
      setResult(null)
      setError(null)
      onIndexed?.()
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div style={{ padding: 24, maxWidth: 560 }}>
      <h2 style={{
        fontSize: 16,
        fontWeight: 600,
        color: 'var(--text-primary)',
        marginBottom: 6,
      }}>
        Index a Repository
      </h2>
      <p style={{
        color: 'var(--text-secondary)',
        fontSize: 13,
        marginBottom: 24,
        lineHeight: 1.7,
      }}>
        Point CodeSensei at a local repository. It will read all supported
        source files, chunk them by functions and classes, and store them
        as searchable vectors.
      </p>

      {/* Path input */}
      <label style={{
        display: 'block',
        fontSize: 12,
        fontWeight: 600,
        color: 'var(--text-secondary)',
        marginBottom: 8,
        textTransform: 'uppercase',
        letterSpacing: '0.6px',
      }}>
        Repository Path
      </label>
      <div style={{ display: 'flex', gap: 10, marginBottom: 16 }}>
        <div style={{
          flex: 1,
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          background: 'var(--bg-tertiary)',
          border: '1px solid var(--border)',
          borderRadius: 8,
          padding: '0 14px',
        }}>
          <FolderOpen size={15} color="var(--text-muted)" />
          <input
            value={repoPath}
            onChange={e => setRepoPath(e.target.value)}
            placeholder="./sample_repo or C:/path/to/repo"
            style={{
              flex: 1,
              background: 'none',
              border: 'none',
              outline: 'none',
              color: 'var(--text-primary)',
              fontSize: 13,
              padding: '12px 0',
              fontFamily: 'monospace',
            }}
            onKeyDown={e => e.key === 'Enter' && handleIndex()}
          />
        </div>
      </div>

      {/* Replace-only indexing note */}
      <label style={{
        display: 'flex',
        alignItems: 'center',
        gap: 10,
        marginBottom: 20,
        color: 'var(--text-secondary)',
        fontSize: 13,
      }}>
        <input
          type="checkbox"
          checked={clearing}
          disabled
          style={{ accentColor: 'var(--accent)', width: 15, height: 15 }}
        />
        Replace existing index before indexing (always on)
      </label>

      {/* Buttons */}
      <div style={{ display: 'flex', gap: 10 }}>
        <button
          onClick={handleIndex}
          disabled={loading || !repoPath.trim()}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: '10px 20px',
            background: loading ? 'var(--bg-hover)' : 'var(--accent)',
            color: loading ? 'var(--text-muted)' : '#000',
            border: 'none',
            borderRadius: 8,
            cursor: loading ? 'not-allowed' : 'pointer',
            fontWeight: 600,
            fontSize: 13,
          }}
        >
          <Zap size={14} />
          {loading ? 'Indexing...' : 'Index Repository'}
        </button>

        <button
          onClick={handleClear}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: '10px 16px',
            background: 'none',
            color: 'var(--error)',
            border: '1px solid var(--error)',
            borderRadius: 8,
            cursor: 'pointer',
            fontSize: 13,
          }}
        >
          <Trash2 size={14} />
          Clear Index
        </button>
      </div>

      {/* Result */}
      {result && (
        <div style={{
          marginTop: 20,
          padding: '14px 16px',
          background: '#1a2e1a',
          border: '1px solid var(--success)',
          borderRadius: 8,
        }}>
          <div style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            color: 'var(--success)',
            fontWeight: 600,
            marginBottom: 8,
          }}>
            <CheckCircle size={15} />
            Indexing Complete
          </div>
          <div style={{
            color: 'var(--text-secondary)',
            fontSize: 13,
            lineHeight: 1.8,
          }}>
            <div>📁 Files indexed: <strong style={{ color: 'var(--text-primary)' }}>{result.files_indexed}</strong></div>
            <div>🧩 Chunks created: <strong style={{ color: 'var(--text-primary)' }}>{result.chunks_created}</strong></div>
            <div style={{
              marginTop: 8,
              fontFamily: 'monospace',
              fontSize: 11,
              color: 'var(--text-muted)',
              wordBreak: 'break-all',
            }}>
              {result.repo_path}
            </div>
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div style={{
          marginTop: 20,
          padding: '14px 16px',
          background: '#2e1a1a',
          border: '1px solid var(--error)',
          borderRadius: 8,
          display: 'flex',
          alignItems: 'flex-start',
          gap: 10,
          color: 'var(--error)',
          fontSize: 13,
        }}>
          <AlertCircle size={15} style={{ flexShrink: 0, marginTop: 1 }} />
          {error}
        </div>
      )}
    </div>
  )
}