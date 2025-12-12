import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import './App.css'

// API URL - defaults to localhost for development, can be overridden in production
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function App() {
  const [user, setUser] = useState(null)
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  // Auth states
  const [showAuthModal, setShowAuthModal] = useState(false)
  const [showAboutModal, setShowAboutModal] = useState(false)
  const [isLogin, setIsLogin] = useState(true)
  const [authForm, setAuthForm] = useState({ username: '', password: '', role: 'student' })
  const [authError, setAuthError] = useState('')
  const [showAdmin, setShowAdmin] = useState(false)

  // Guest states
  const [messageCount, setMessageCount] = useState(0)
  const [guestLimit, setGuestLimit] = useState(25)
  const [hasUsedLater, setHasUsedLater] = useState(false)

  const [sidebarCollapsed, setSidebarCollapsed] = useState(window.innerWidth < 1024)

  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  // Initialize as Guest
  useEffect(() => {
    if (!user) {
      setUser({
        username: 'Guest',
        role: 'visitor',
        user_id: 'guest_' + Math.random().toString(36).substr(2, 9),
        isGuest: true
      })
    }
  }, []) // run once

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, isLoading])

  // Resize Textarea automatically
  useEffect(() => {
    if (inputRef.current) {
      inputRef.current.style.height = 'auto';
      inputRef.current.style.height = inputRef.current.scrollHeight + 'px';
    }
  }, [input])

  useEffect(() => {
    // Load history if user is logged in
    if (user && !user.isGuest) {
      fetchHistory(user.user_id)
    }
  }, [user])

  const fetchHistory = async (userId) => {
    try {
      const res = await fetch(`${API_URL}/history/${userId}`)
      if (res.ok) {
        const hist = await res.json()
        if (hist && hist.length > 0) {
          setMessages(hist)
        } else {
          setMessages([])
        }
      }
    } catch (e) {
      console.error("Failed to fetch history")
    }
  }

  const handleAuth = async (e) => {
    e.preventDefault()
    setAuthError('')
    const endpoint = isLogin ? '/login' : '/register'

    try {
      const response = await fetch(`${API_URL}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(authForm)
      })

      const data = await response.json()
      if (!response.ok) {
        throw new Error(data.detail || 'Auth failed')
      }

      setUser(data)
      setShowAuthModal(false)
      // Reset guest counters (though not used for logged-in users, good for state hygiene)
      setMessageCount(0)
      setGuestLimit(25)

      // Merge current session
      if (messages.length > 0 && data.user_id) {
        // Optional: Backup guest messages to new account could go here
        // For now, we just clear/fetch fresh history
        setMessages([])
      }
    } catch (err) {
      setAuthError(err.message)
    }
  }

  const checkLimit = () => {
    // Only check limit if user is a guest
    if (user?.isGuest) {
      if (messageCount >= guestLimit) {
        setShowAuthModal(true)
        return false
      }
    }
    // No limits for logged-in users
    return true
  }

  const handleSend = async (textToUse = null) => {
    // Secret Admin Escape Hatch
    const text = textToUse || input;

    // Command to open admin secret portal
    const normalizedText = text.trim().toLowerCase();
    if (normalizedText.startsWith('/admin-secret')) {
      const secretKey = prompt("🔒 Enter System Admin Key:")
      if (secretKey === "VuAdmin2025") { // Hardcoded secret for now
        setShowAdmin(true)
        setInput('')
        return
      } else {
        alert("⛔ Access Denied")
        setInput('')
        return
      }
    }

    if (!checkLimit()) return;

    if (!text.trim() || !user) return
    // ... rest of the function remains same

    const userMessage = { role: 'user', content: text }
    setMessages(prev => [...prev, userMessage])
    setInput('')
    if (inputRef.current) inputRef.current.style.height = 'auto'; // Reset height
    setIsLoading(true)

    if (user.isGuest) {
      setMessageCount(prev => prev + 1)
    }

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: text,
          user_id: user.user_id,
          role: user.role
        }),
      })

      if (!response.ok) {
        let errorMsg = 'Network response was not ok';
        try {
          const errData = await response.json();
          errorMsg = errData.detail || errData.message || JSON.stringify(errData);
        } catch (e) {
          // If json parse fails, use status text
          errorMsg = response.statusText || errorMsg;
        }
        throw new Error(errorMsg)
      }

      const data = await response.json()
      const aiMessage = { role: 'ai', content: data.response }
      setMessages(prev => [...prev, aiMessage])
    } catch (error) {
      console.error('Error:', error)
      let displayError = error.message;

      if (error.message === 'Failed to fetch' || error.message.includes('NetworkError')) {
        displayError = "Cannot connect to Vu AI Backend. Please ensure the backend is running on port 8000.";
      }

      setMessages(prev => [...prev, { role: 'ai', content: `⚠️ **Connection Error**: ${displayError}` }])
    } finally {
      setIsLoading(false)
    }
  }

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const logout = () => {
    // Logic for logout: return to new Guest session
    setUser({
      username: 'Guest',
      role: 'visitor',
      user_id: 'guest_' + Math.random().toString(36).substr(2, 9),
      isGuest: true
    })
    setMessages([])
    setAuthForm({ username: '', password: '', role: 'student' })
    setMessageCount(0)
    setHasUsedLater(false)
    setGuestLimit(25)
  }

  const handleLater = () => {
    if (!hasUsedLater) {
      setHasUsedLater(true)
      setGuestLimit(50) // extend limit
      setShowAuthModal(false)
    }
  }

  // --- COMPONENT: AUTH MODAL ---
  const AuthModal = () => {
    const isLimitReached = user.isGuest && messageCount >= guestLimit
    const [showForm, setShowForm] = useState(!isLimitReached)

    return (
      <div className="modal-overlay">
        <div className="limit-modal">
          <h2>{isLimitReached ? "Join the conversation" : "Access your account"}</h2>
          <p>{isLimitReached
            ? "You've reached your free message limit. Create an account to continue chatting."
            : "Sign in or create an account to save your chat history and access more features."}
          </p>

          {!authForm.isSigningUp && !showForm && (
            <div className="limit-btns">
              <button className="primary-modal-btn" onClick={() => setShowForm(true)}>Sign Up / Login</button>
              {isLimitReached && !hasUsedLater && (
                <div className="later-link" onClick={handleLater}>
                  Maybe later (+25 messages)
                </div>
              )}
              {!isLimitReached && (
                <div className="later-link" onClick={() => setShowAuthModal(false)}>
                  Close
                </div>
              )}
            </div>
          )}

          {(authForm.isSigningUp || showForm) && (
            <div style={{ textAlign: 'left', marginTop: '20px' }}>
              {authError && <div style={{ color: '#ff5546', marginBottom: '10px', fontSize: '0.9rem' }}>{authError}</div>}
              <form onSubmit={handleAuth} style={{ display: 'flex', flexDirection: 'column', gap: '10px' }}>
                <input
                  className="auth-input"
                  type="text"
                  placeholder="Username"
                  required
                  value={authForm.username}
                  onChange={e => setAuthForm({ ...authForm, username: e.target.value })}
                />
                <input
                  className="auth-input"
                  type="password"
                  placeholder="Password"
                  required
                  value={authForm.password}
                  onChange={e => setAuthForm({ ...authForm, password: e.target.value })}
                />
                {!isLogin && (
                  <input type="hidden" value="student" />
                )}
                <button type="submit" className="auth-btn" style={{ marginTop: '0' }}>
                  {isLogin ? 'Sign In' : 'Create Account'}
                </button>
              </form>
              <div className="toggle-auth" style={{ textAlign: 'center' }}>
                <span onClick={() => setIsLogin(!isLogin)}>{isLogin ? "Need an account?" : "Have an account?"}</span>
              </div>
              <div className="later-link" style={{ textAlign: 'center', marginTop: '10px' }} onClick={() => setShowAuthModal(false)}>
                Cancel
              </div>
            </div>
          )}
        </div>
      </div>
    )
  }


  // --- COMPONENT: ADMIN DASHBOARD ---
  const AdminDashboard = () => {
    const [stats, setStats] = useState({ users: [], chats: [] })

    useEffect(() => {
      fetch(`${API_URL}/admin/data`)
        .then(res => res.json())
        .then(data => setStats(data))
    }, [])

    return (
      <div style={{ padding: '20px', width: '100%', height: '100vh', overflowY: 'auto', background: '#131314' }}>
        <h1 style={{ color: '#e3e3e3' }}>Admin Dashboard</h1>
        <button onClick={() => setShowAdmin(false)} className="action-btn" style={{ marginBottom: '20px' }}>&larr; Back to Chat</button>

        <div className="admin-dashboard">
          <div className="admin-section">
            <h3>Users ({stats.users.length})</h3>
            <table className="data-table">
              <thead>
                <tr>
                  <th>Username</th>
                  <th>Role</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {stats.users.map(u => (
                  <tr key={u._id}>
                    <td>{u.username}</td>
                    <td>{u.role}</td>
                    <td>{u.created_at || 'N/A'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="admin-section">
            <h3>Recent Chats ({stats.chats.length})</h3>
            <table className="data-table">
              <thead>
                <tr>
                  <th>User ID</th>
                  <th>Role</th>
                  <th>Message</th>
                  <th>Response</th>
                </tr>
              </thead>
              <tbody>
                {stats.chats.map(c => (
                  <tr key={c._id}>
                    <td>{c.user_id?.substring(0, 8)}...</td>
                    <td>{c.role}</td>
                    <td style={{ maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{c.message}</td>
                    <td style={{ maxWidth: '200px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{c.response}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    )
  }

  // --- RENDER ---
  if (showAdmin) return <AdminDashboard />

  if (!user) return <div style={{ background: '#131314', height: '100vh' }}></div>

  // --- RENDER MAIN INTERFACE ---
  return (
    <div className="app-container">
      {showAuthModal && <AuthModal />}
      {user?.role === 'admin' && (
        <button className="toggle-admin-btn" onClick={() => setShowAdmin(true)}>Admin View</button>
      )}

      {/* Sidebar */}
      <aside className={`sidebar ${sidebarCollapsed ? 'collapsed' : ''}`}>
        <button className="menu-btn" onClick={() => setSidebarCollapsed(!sidebarCollapsed)}>
          {sidebarCollapsed ?
            <svg viewBox="0 0 24 24" fill="currentColor" width="24" height="24"><path d="M3 18h18v-2H3v2zm0-5h18v-2H3v2zm0-7v2h18V6H3z" /></svg>
            :
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
          }
        </button>

        {!sidebarCollapsed && (
          <button className="new-chat-btn" onClick={() => {
            setMessages([]);
            // On mobile, close sidebar after clicking
            if (window.innerWidth < 768) setSidebarCollapsed(true);
          }}>
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 5v14M5 12h14" /></svg>
            New chat
          </button>
        )}

        <div className="history-list">
          {!sidebarCollapsed && messages.length > 0 && (
            <div style={{ padding: '0 10px', fontSize: '0.8rem', fontWeight: 500, marginBottom: '10px' }}>Recent</div>
          )}
          {/* Mock History Logic */}
          {!sidebarCollapsed && messages.length > 0 && (
            <div className="history-item" onClick={() => {
              if (window.innerWidth < 768) setSidebarCollapsed(true);
            }}>
              <svg width="16" height="16" style={{ marginRight: '10px' }} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2-2z" /></svg>
              {messages[0]?.content?.substring(0, 20)}...
            </div>
          )}
        </div>

        <div className="user-profile" onClick={() => user.isGuest ? setShowAuthModal(true) : logout()} title={user.isGuest ? "Click to Login/Signup" : "Click to Logout"}>
          <div style={{ width: 32, height: 32, borderRadius: '50%', background: user.isGuest ? '#444746' : '#ff5546', display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 'bold' }}>
            {user.username[0].toUpperCase()}
          </div>
          {!sidebarCollapsed && (
            <div style={{ flex: 1, overflow: 'hidden' }}>
              <div style={{ fontSize: '0.9rem', fontWeight: 500 }}>{user.username}</div>
              <div style={{ fontSize: '0.75rem', opacity: 0.7, textTransform: 'capitalize' }}>
                {user.isGuest ? `${messageCount}/${guestLimit} free (Login)` : user.role}
              </div>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-chat">

        {/* Mobile Sidebar Toggle - Visible only on mobile */}
        <button className="mobile-menu-trigger action-btn"
          style={{ position: 'absolute', top: '20px', left: '20px', zIndex: 50, display: window.innerWidth < 1024 ? 'block' : 'none', background: 'rgba(0,0,0,0.3)' }}
          onClick={() => setSidebarCollapsed(!sidebarCollapsed)}>
          <svg viewBox="0 0 24 24" fill="currentColor" width="24" height="24"><path d="M3 18h18v-2H3v2zm0-5h18v-2H3v2zm0-7v2h18V6H3z" /></svg>
        </button>

        <div className="chat-content">
          {messages.length === 0 ? (
            // Greeting Screen
            <div className="greeting-container">
              <div className="greeting-text">
                Hello, {user.username}
              </div>
              <div className="greeting-sub">
                How can I help you today?
              </div>

              <div className="starter-suggestions">
                <div className="suggestion-card" onClick={() => handleSend(user.role === 'student' ? 'When are the exams?' : 'Admissions info')}>
                  <p>
                    {user.role === 'student' ? 'Check upcoming exam schedule' :
                      user.role === 'faculty' ? 'Review grading policies' : 'General inquiry'}
                  </p>
                  <div className="suggestion-icon">💡</div>
                </div>
                <div className="suggestion-card" onClick={() => handleSend('Map of the campus')}>
                  <p>Find your way around campus</p>
                  <div className="suggestion-icon">📍</div>
                </div>
                <div className="suggestion-card" onClick={() => handleSend('Cafeteria menu')}>
                  <p>What's for lunch today?</p>
                  <div className="suggestion-icon">🍔</div>
                </div>
              </div>
            </div>
          ) : (
            // Chat Messages
            <div style={{ maxWidth: '800px', width: '100%', margin: '0 auto' }}>
              {messages.map((msg, index) => (
                <div key={index} className={`message ${msg.role}`}>
                  {msg.role === 'ai' && (
                    <div className="message-icon">
                      <svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z" /></svg>
                    </div>
                  )}
                  <div className="message-content">
                    <ReactMarkdown>{msg.content}</ReactMarkdown>
                  </div>
                </div>
              ))}
              {isLoading && (
                <div className="message ai">
                  <div className="message-icon">
                    <svg className="animate-spin" width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" opacity="0.3" /><path d="M4 12a8 8 0 0 1 8-8" fill="currentColor" /></svg>
                  </div>
                  <div className="message-content">
                    <div className="typing-dots">Thinking...</div>
                  </div>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className="input-area-wrapper">
          <div className="input-container">
            <textarea
              ref={inputRef}
              className="chat-input"
              placeholder="Enter a prompt here"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyPress}
              rows={1}
            />
            <div className="input-actions">
              <button className="action-btn" title="Upload Image (Demo)">
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2" /><circle cx="8.5" cy="8.5" r="1.5" /><polyline points="21 15 16 10 5 21" /></svg>
              </button>
              <button className={`action-btn send`} onClick={() => handleSend()} disabled={!input.trim()}>
                <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="22" y1="2" x2="11" y2="13" /><polygon points="22 2 15 22 11 13 2 9 22 2" /></svg>
              </button>
            </div>
          </div>
        </div>

      </main>

      {/* Floating About Ball */}
      <div className="floating-about-ball" onClick={() => setShowAboutModal(true)} title="About Vu AI Agent">
        <svg viewBox="0 0 24 24">
          <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z" />
        </svg>
      </div>

      {/* About Modal */}
      {showAboutModal && (
        <div className="modal-overlay" onClick={(e) => {
          if (e.target.className === 'modal-overlay') setShowAboutModal(false)
        }}>
          <div className="limit-modal about-modal-content">
            <div className="about-header">
              <div className="about-avatar">
                Vu
              </div>
              <div className="about-title">
                <h2>Vu AI Agent</h2>
                <span>v2.0 (Crystal Edition)</span>
              </div>
            </div>

            <div className="about-scroll-canvas" style={{ maxHeight: '60vh', overflowY: 'auto', paddingRight: '10px' }}>
              <div className="about-section">
                <h3> Created By</h3>
                <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                  <div style={{ width: '40px', height: '40px', borderRadius: '50%', background: '#f5576c', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1.2rem' }}>👨‍💻</div>
                  <div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 'bold', color: 'white' }}>Bobby Martin</div>
                    <div style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Lead Developer</div>
                  </div>
                </div>
              </div>

              <div className="about-section">
                <h3>🧠 Core Capabilities</h3>
                <div className="about-features-list">
                  <div className="feature-tag">🌍 20+ Languages</div>
                  <div className="feature-tag">⚡ Instant Knowledge</div>
                  <div className="feature-tag">🤝 Friendly Persona</div>
                  <div className="feature-tag">🏛️ University Data</div>
                </div>
              </div>

              <div className="about-section">
                <h3>🛠️ Tech Stack</h3>
                <div className="about-features-list">
                  <div className="feature-tag">⚛️ React + Vite</div>
                  <div className="feature-tag">🐍 Python FastAPI</div>
                  <div className="feature-tag">🦜 LangChain AI</div>
                  <div className="feature-tag">🍃 MongoDB</div>
                </div>
              </div>

              <div className="credits">
                "Empowering students with <br /><strong>Intelligent Conversations.</strong>"
              </div>
            </div>

            <div className="limit-btns" style={{ marginTop: '25px' }}>
              <button className="primary-modal-btn" onClick={() => setShowAboutModal(false)}>Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default App
