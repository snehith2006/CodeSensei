import { useState } from 'react'
import StatusBar from './components/StatusBar'
import FilesSidebar from './components/FileSideBar'
import ChatPanel from './components/ChatPanel'
import IndexPanel from './components/IndexPanel'
import { MessageSquare, FolderInput } from 'lucide-react'

export default function App() {
  const [activeTab, setActiveTab]   = useState('chat')
  const [activeFile, setActiveFile] = useState(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [messages, setMessages]     = useState([])   // ← persists chat
  const [repoPath, setRepoPath]     = useState('./sample_repo')  // ← persists path

  const handleIndexed = () => {
    setRefreshKey(k => k + 1)
    setActiveFile(null)
    setActiveTab('chat')
  }

  const tabs = [
    { id: 'chat',  label: 'Chat',  icon: MessageSquare },
    { id: 'index', label: 'Index', icon: FolderInput   },
  ]

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      <StatusBar />

      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        <FilesSidebar
          key={refreshKey}
          activeFile={activeFile}
          onFileSelect={setActiveFile}
        />

        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>

          {/* Tab bar */}
          <div style={{
            display: 'flex',
            borderBottom: '1px solid var(--border)',
            background: 'var(--bg-secondary)',
            padding: '0 20px',
            flexShrink: 0,
          }}>
            {tabs.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                onClick={() => setActiveTab(id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: 7,
                  padding: '12px 16px',
                  background: 'none',
                  border: 'none',
                  borderBottom: activeTab === id
                    ? '2px solid var(--accent)' : '2px solid transparent',
                  color: activeTab === id
                    ? 'var(--accent)' : 'var(--text-secondary)',
                  cursor: 'pointer',
                  fontSize: 13,
                  fontWeight: activeTab === id ? 600 : 400,
                  marginBottom: '-1px',
                }}
              >
                <Icon size={14} />
                {label}
              </button>
            ))}
          </div>

          {/* WHY display:none instead of conditional render:
              Keeps both panels mounted in DOM so state is preserved.
              Chat history and repo path survive tab switches. */}
          <div style={{
            flex: 1,
            overflow: 'hidden',
            display: activeTab === 'chat' ? 'flex' : 'none'
          }}>
            <ChatPanel
              activeFile={activeFile}
              messages={messages}
              setMessages={setMessages}
            />
          </div>

          <div style={{
            flex: 1,
            overflowY: 'auto',
            display: activeTab === 'index' ? 'flex' : 'none'
          }}>
            <IndexPanel
              onIndexed={handleIndexed}
              repoPath={repoPath}
              setRepoPath={setRepoPath}
            />
          </div>

        </div>
      </div>
    </div>
  )
}