/**
 * ChatPanel — The main query interface.
 * Shows conversation history, handles queries, displays answers + citations.
 */

import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { api } from '../services/api'
import SourceCard from './SourceCard'
import {
  Send, Bot, User, Loader2,
  AlertCircle, Lightbulb
} from 'lucide-react'

const SUGGESTIONS = [
  'How is the password hashed?',
  'How is a token generated?',
  'How does the login flow work?',
]

export default function ChatPanel({ activeFile, messages, setMessages }) {
  const [input, setInput]         = useState('')
  const [loading, setLoading]     = useState(false)
  const bottomRef                 = useRef(null)
  const inputRef                  = useRef(null)

  // Auto-scroll to latest message
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendQuery = async (question) => {
    const q = (question || input).trim()
    if (!q || loading) return

    // Add user message
    const userMsg = { role: 'user', content: q, id: Date.now() }
    setMessages(prev => [...prev, userMsg])
    setInput('')
    setLoading(true)

    try {
      const data = await api.query(q, activeFile)

      const botMsg = {
        role: 'assistant',
        content: data.answer,
        sources: data.sources,
        chunksUsed: data.chunks_used,
        model: data.model_used,
        id: Date.now() + 1,
      }
      setMessages(prev => [...prev, botMsg])
    } catch (e) {
      setMessages(prev => [...prev, {
        role: 'error',
        content: e.message,
        id: Date.now() + 1,
      }])
    } finally {
      setLoading(false)
      inputRef.current?.focus()
    }
  }

  return (
    <div style={{
      flex: 1,
      display: 'flex',
      flexDirection: 'column',
      overflow: 'hidden',
    }}>
      {/* Active file banner */}
      {activeFile && (
        <div style={{
          padding: '8px 20px',
          background: 'var(--accent-subtle)',
          borderBottom: '1px solid var(--accent)',
          fontSize: 12,
          color: 'var(--accent)',
          display: 'flex',
          alignItems: 'center',
          gap: 8,
        }}>
          🔍 Searching only in <strong>{activeFile}</strong>
          &nbsp;— click the file in the sidebar to remove filter
        </div>
      )}

      {/* Messages area */}
      <div style={{
        flex: 1,
        overflowY: 'auto',
        padding: '20px',
        display: 'flex',
        flexDirection: 'column',
        gap: 20,
      }}>
        {/* Empty state */}
        {messages.length === 0 && (
          <div style={{
            flex: 1,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            justifyContent: 'center',
            gap: 24,
            paddingBottom: 60,
          }}>
            <div style={{ textAlign: 'center' }}>
              <Bot size={40} color="var(--accent)" style={{ marginBottom: 12 }} />
              <h2 style={{
                fontSize: 20,
                fontWeight: 600,
                color: 'var(--text-primary)',
                marginBottom: 8,
              }}>
                Ask anything about your codebase
              </h2>
              <p style={{ color: 'var(--text-secondary)', fontSize: 14 }}>
                CodeSensei uses RAG to find relevant code and explain it.
              </p>
            </div>

            {/* Suggestion chips */}
            <div style={{
              display: 'flex',
              flexWrap: 'wrap',
              gap: 10,
              justifyContent: 'center',
              maxWidth: 560,
            }}>
              {SUGGESTIONS.map(s => (
                <button
                  key={s}
                  onClick={() => sendQuery(s)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 7,
                    padding: '8px 14px',
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border)',
                    borderRadius: 20,
                    color: 'var(--text-secondary)',
                    cursor: 'pointer',
                    fontSize: 12,
                    transition: 'all 0.15s',
                  }}
                  onMouseEnter={e => {
                    e.currentTarget.style.borderColor = 'var(--accent)'
                    e.currentTarget.style.color = 'var(--accent)'
                  }}
                  onMouseLeave={e => {
                    e.currentTarget.style.borderColor = 'var(--border)'
                    e.currentTarget.style.color = 'var(--text-secondary)'
                  }}
                >
                  <Lightbulb size={12} />
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Message list */}
        {messages.map(msg => (
          <div key={msg.id}>
            {msg.role === 'user' && (
              <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end' }}>
                <div style={{
                  maxWidth: '75%',
                  padding: '10px 16px',
                  background: 'var(--accent)',
                  color: '#000',
                  borderRadius: '16px 16px 4px 16px',
                  fontSize: 14,
                  fontWeight: 500,
                  lineHeight: 1.5,
                }}>
                  {msg.content}
                </div>
                <div style={{
                  width: 32, height: 32,
                  borderRadius: '50%',
                  background: 'var(--bg-tertiary)',
                  border: '1px solid var(--border)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  <User size={16} color="var(--text-secondary)" />
                </div>
              </div>
            )}

            {msg.role === 'assistant' && (
              <div style={{ display: 'flex', gap: 12 }}>
                <div style={{
                  width: 32, height: 32,
                  borderRadius: '50%',
                  background: 'var(--accent-subtle)',
                  border: '1px solid var(--accent)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  <Bot size={16} color="var(--accent)" />
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  {/* Answer */}
                  <div style={{
                    padding: '14px 18px',
                    background: 'var(--bg-secondary)',
                    border: '1px solid var(--border)',
                    borderRadius: '4px 16px 16px 16px',
                    lineHeight: 1.7,
                  }}>
                    <div className="markdown-content">
                    <ReactMarkdown
                      components={{
                        code({ node, inline, className, children, ...props }) {
                          const match = /language-(\w+)/.exec(className || '')
                          return !inline && match ? (
                            <SyntaxHighlighter
                              style={vscDarkPlus}
                              language={match[1]}
                              PreTag="div"
                              customStyle={{ margin: 0, borderRadius: 6 }}
                              {...props}
                            >
                              {String(children).replace(/\n$/, '')}
                            </SyntaxHighlighter>
                          ) : (
                            <code className={className} {...props}>
                              {children}
                            </code>
                          )
                        }
                      }}
  >
    {msg.content}
  </ReactMarkdown>
</div>
                  </div>

                  {/* Sources */}
                  {msg.sources?.length > 0 && (
                    <div style={{ marginTop: 10 }}>
                      <div style={{
                        fontSize: 11,
                        color: 'var(--text-muted)',
                        marginBottom: 6,
                        textTransform: 'uppercase',
                        letterSpacing: '0.6px',
                        fontWeight: 600,
                      }}>
                        Sources · {msg.sources.length} citations
                      </div>
                      <div style={{
                        display: 'flex',
                        flexDirection: 'column',
                        gap: 6,
                      }}>
                        {msg.sources.map((s, i) => (
                          <SourceCard key={i} source={s} />
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Meta */}
                  <div style={{
                    marginTop: 8,
                    fontSize: 11,
                    color: 'var(--text-muted)',
                    display: 'flex',
                    gap: 12,
                  }}>
                    <span>🧩 {msg.chunksUsed} chunks used</span>
                    <span>🤖 {msg.model}</span>
                  </div>
                </div>
              </div>
            )}

            {msg.role === 'error' && (
              <div style={{
                display: 'flex',
                alignItems: 'flex-start',
                gap: 10,
                padding: '12px 16px',
                background: '#2e1a1a',
                border: '1px solid var(--error)',
                borderRadius: 8,
                color: 'var(--error)',
                fontSize: 13,
              }}>
                <AlertCircle size={15} style={{ flexShrink: 0, marginTop: 1 }} />
                {msg.content}
              </div>
            )}
          </div>
        ))}

        {/* Loading indicator */}
        {loading && (
          <div style={{ display: 'flex', gap: 12 }}>
            <div style={{
              width: 32, height: 32,
              borderRadius: '50%',
              background: 'var(--accent-subtle)',
              border: '1px solid var(--accent)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
            }}>
              <Bot size={16} color="var(--accent)" />
            </div>
            <div style={{
              padding: '14px 18px',
              background: 'var(--bg-secondary)',
              border: '1px solid var(--border)',
              borderRadius: '4px 16px 16px 16px',
              display: 'flex',
              alignItems: 'center',
              gap: 10,
              color: 'var(--text-muted)',
              fontSize: 13,
            }}>
              <Loader2 size={14} color="var(--accent)"
                style={{ animation: 'spin 1s linear infinite' }} />
              Searching codebase and generating answer...
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* Input area */}
      <div style={{
        padding: '16px 20px',
        borderTop: '1px solid var(--border)',
        background: 'var(--bg-secondary)',
      }}>
        <div style={{
          display: 'flex',
          gap: 10,
          alignItems: 'flex-end',
          background: 'var(--bg-tertiary)',
          border: '1px solid var(--border)',
          borderRadius: 12,
          padding: '8px 8px 8px 16px',
        }}>
          <textarea
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault()
                sendQuery()
              }
            }}
            placeholder={
              activeFile
                ? `Ask about ${activeFile}... (Enter to send)`
                : 'Ask anything about the codebase... (Enter to send)'
            }
            rows={1}
            style={{
              flex: 1,
              background: 'none',
              border: 'none',
              outline: 'none',
              color: 'var(--text-primary)',
              fontSize: 14,
              resize: 'none',
              lineHeight: 1.6,
              maxHeight: 120,
              overflowY: 'auto',
              fontFamily: 'inherit',
              padding: '4px 0',
            }}
          />
          <button
            onClick={() => sendQuery()}
            disabled={loading || !input.trim()}
            style={{
              width: 36, height: 36,
              borderRadius: 8,
              background: loading || !input.trim()
                ? 'var(--bg-hover)' : 'var(--accent)',
              border: 'none',
              cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              flexShrink: 0,
              transition: 'background 0.15s',
            }}
          >
            <Send size={15}
              color={loading || !input.trim() ? 'var(--text-muted)' : '#000'} />
          </button>
        </div>
        <div style={{
          marginTop: 8,
          fontSize: 11,
          color: 'var(--text-muted)',
          textAlign: 'center',
        }}>
          Shift+Enter for new line · Enter to send
        </div>
      </div>

      {/* Spinner keyframe */}
      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to   { transform: rotate(360deg); }
        }
      `}</style>
    </div>
  )
}