/**
 * SourceCard — Displays a single source citation below an answer.
 * Shows file, function name, line numbers, and language badge.
 */

import { FileCode, Hash, Code2 } from 'lucide-react'

const LANG_COLORS = {
  python:     '#3b8ede',
  javascript: '#f7df1e',
  typescript: '#3178c6',
  java:       '#f89820',
  go:         '#00acd7',
  rust:       '#f74c00',
}

export default function SourceCard({ source }) {
  const langColor = LANG_COLORS[source.language] || 'var(--text-muted)'

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      gap: 10,
      padding: '8px 12px',
      background: 'var(--bg-tertiary)',
      border: '1px solid var(--border)',
      borderRadius: 6,
      fontSize: 12,
    }}>
      {/* Language color dot */}
      <div style={{
        width: 8, height: 8,
        borderRadius: '50%',
        background: langColor,
        flexShrink: 0,
      }} />

      {/* File */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: 5,
        color: 'var(--text-secondary)',
        minWidth: 0,
      }}>
        <FileCode size={12} />
        <span style={{
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap',
          color: 'var(--accent)',
        }}>
          {source.file}
        </span>
      </div>

      <span style={{ color: 'var(--text-muted)' }}>→</span>

      {/* Function */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: 5,
        color: 'var(--orange)',
      }}>
        <Code2 size={12} />
        <span style={{ fontFamily: 'monospace' }}>{source.function}</span>
      </div>

      {/* Lines */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: 4,
        color: 'var(--text-muted)',
        marginLeft: 'auto',
        flexShrink: 0,
      }}>
        <Hash size={11} />
        <span>lines {source.lines}</span>
      </div>

      {/* Score */}
      <span style={{
        fontSize: 10,
        color: 'var(--text-muted)',
        background: 'var(--bg-secondary)',
        padding: '1px 6px',
        borderRadius: 10,
        border: '1px solid var(--border)',
        flexShrink: 0,
      }}>
        {(1 - source.relevance_score).toFixed(2)} match
      </span>
    </div>
  )
}