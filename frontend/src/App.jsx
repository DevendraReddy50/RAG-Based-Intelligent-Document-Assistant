import { useEffect, useMemo, useRef, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import {
  Activity, ArrowDownToLine, ArrowDownUp, ArrowLeft, ArrowRight, ArrowUpRight,
  Bell, BookOpen, Bookmark, Bot, Check, CheckCheck, ChevronDown, ChevronLeft,
  ChevronRight, CircleHelp, Clock3, CloudUpload, Command, Copy, Crown, Database,
  Download, File, FileCheck2, FileText, Filter, Folder, FolderPlus, Gauge, Headphones,
  Heart, HelpCircle, History, Home, LayoutDashboard, Library, Link2, ListFilter,
  LockKeyhole, LogOut, Mail, MessageCircle, MessageSquare, MoreHorizontal, PanelLeft,
  Plus, Search, Send, Settings, Shield, ShieldCheck, Sparkles, Star, Sun, Upload,
  Trash2, User, UserRound, Users, WandSparkles, X, Zap,
} from 'lucide-react'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Pie, PieChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { checkBackend, deleteDocument, logoutUser, streamQuestion, uploadDocument } from './api.js'
import AuthScreen from './AuthScreen.jsx'

const navGroups = [
  { label: 'WORKSPACE', items: [
    { name: 'Dashboard', icon: LayoutDashboard },
    { name: 'AI Assistant', icon: MessageSquare },
    { name: 'My Documents', icon: Library, badge: '8' },
    { name: 'Folders & Favorites', icon: Folder },
    { name: 'Chat History', icon: History },
  ] },
  { label: 'INSIGHTS', items: [
    { name: 'Analytics', icon: Activity },
    { name: 'Export Center', icon: ArrowDownToLine },
  ] },
  { label: 'PREFERENCES', items: [
    { name: 'My Profile', icon: UserRound },
    { name: 'Settings', icon: Settings },
  ] },
]

const initialDocuments = [
  { id: 1, name: 'Product strategy 2025.pdf', kind: 'PDF', size: '2.4 MB', updated: 'Today, 10:42 AM', folder: 'Product', pages: 24, color: 'violet', favorite: true, status: 'Preview' },
  { id: 2, name: 'Q3 market research.pdf', kind: 'PDF', size: '5.8 MB', updated: 'Today, 9:18 AM', folder: 'Research', pages: 46, color: 'blue', favorite: false, status: 'Preview' },
  { id: 3, name: 'Brand voice guidelines.pdf', kind: 'PDF', size: '1.2 MB', updated: 'Yesterday', folder: 'Marketing', pages: 18, color: 'orange', favorite: true, status: 'Preview' },
  { id: 4, name: 'Customer interviews.pdf', kind: 'PDF', size: '3.6 MB', updated: 'Yesterday', folder: 'Research', pages: 62, color: 'green', favorite: false, status: 'Preview' },
  { id: 5, name: 'Engineering handbook.pdf', kind: 'PDF', size: '8.1 MB', updated: 'Oct 21, 2025', folder: 'Product', pages: 108, color: 'cyan', favorite: false, status: 'Preview' },
  { id: 6, name: 'Launch checklist.pdf', kind: 'PDF', size: '840 KB', updated: 'Oct 20, 2025', folder: 'Product', pages: 12, color: 'pink', favorite: true, status: 'Preview' },
  { id: 7, name: 'Annual report 2024.pdf', kind: 'PDF', size: '6.2 MB', updated: 'Oct 18, 2025', folder: 'Finance', pages: 83, color: 'amber', favorite: false, status: 'Preview' },
  { id: 8, name: 'Support playbook.pdf', kind: 'PDF', size: '1.9 MB', updated: 'Oct 14, 2025', folder: 'Operations', pages: 31, color: 'indigo', favorite: false, status: 'Preview' },
]

const weeklyUsage = [
  { day: 'Mon', queries: 28 }, { day: 'Tue', queries: 42 }, { day: 'Wed', queries: 35 },
  { day: 'Thu', queries: 58 }, { day: 'Fri', queries: 46 }, { day: 'Sat', queries: 25 }, { day: 'Sun', queries: 39 },
]
const monthlyUsage = [
  { day: 'May 1', queries: 18 }, { day: 'May 5', queries: 31 }, { day: 'May 9', queries: 25 },
  { day: 'May 13', queries: 44 }, { day: 'May 17', queries: 36 }, { day: 'May 21', queries: 58 },
  { day: 'May 25', queries: 47 }, { day: 'May 29', queries: 69 },
]
const recentChats = [
  { title: 'Key takeaways from the Q3 research', time: '12 min ago', messages: 8, doc: 'Q3 market research.pdf', color: 'blue' },
  { title: 'Summarize our product positioning', time: 'Yesterday', messages: 12, doc: 'Product strategy 2025.pdf', color: 'violet' },
  { title: 'What is our tone of voice?', time: 'Yesterday', messages: 6, doc: 'Brand voice guidelines.pdf', color: 'orange' },
]
const activityItems = [
  { icon: CloudUpload, title: 'Uploaded Product strategy 2025.pdf', meta: '24 pages · 2.4 MB', time: '10:42 AM', color: 'violet' },
  { icon: MessageCircle, title: 'Asked 4 questions about Q3 research', meta: 'Q3 market research.pdf', time: '9:26 AM', color: 'blue' },
  { icon: Star, title: 'Added Brand voice guidelines to favorites', meta: 'Marketing folder', time: 'Yesterday', color: 'orange' },
  { icon: FolderPlus, title: 'Created the Research folder', meta: '2 documents inside', time: 'Yesterday', color: 'green' },
]

const pageHeadings = {
  Dashboard: ['Good morning, Alex', 'Example metrics are preview data; PDF uploads and questions use your local API.'],
  'AI Assistant': ['AI Assistant', 'Your documents, ready for a conversation.'],
  'My Documents': ['My documents', 'Everything you’ve added to your knowledge library.'],
  'Folders & Favorites': ['Folders & favorites', 'A little organization goes a long way.'],
  'Chat History': ['Chat history', 'Pick up where you left off.'],
  Analytics: ['Analytics', 'A clear picture of your workspace activity.'],
  'Export Center': ['Export center', 'Take your knowledge with you, whenever you need it.'],
  'My Profile': ['My profile', 'Your account and personal details.'],
  Settings: ['Settings', 'Make Indexa work the way you do.'],
  'Admin Panel': ['Admin panel', 'Workspace health and team administration.'],
}

function cn(...values) { return values.filter(Boolean).join(' ') }
function Avatar({ initials = 'AR', size = 'md', tone = 'lavender' }) { return <span className={`avatar avatar-${size} avatar-${tone}`}>{initials}</span> }
function IconTile({ icon: Icon, tone = 'violet', size = 'md' }) { return <span className={`icon-tile tile-${tone} tile-${size}`}><Icon size={size === 'sm' ? 16 : 19} strokeWidth={1.9} /></span> }
function SectionTitle({ eyebrow, title, action }) { return <div className="section-title"><div>{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h2>{title}</h2></div>{action}</div> }
function EmptyState({ icon: Icon = FileText, title, text, action }) { return <div className="empty-state"><span className="empty-icon"><Icon size={25} /></span><h3>{title}</h3><p>{text}</p>{action}</div> }

function App() {
  const [page, setPage] = useState('Dashboard')
  const [documents, setDocuments] = useState(initialDocuments)
  const [selectedFolder, setSelectedFolder] = useState('All files')
  const [search, setSearch] = useState('')
  const [chatMessages, setChatMessages] = useState([
    { role: 'assistant', text: 'Hey Alex! I’ve been through your documents and I’m ready to help. What would you like to know?', time: 'Just now' },
  ])
  const [chatInput, setChatInput] = useState('')
  const [authView, setAuthView] = useState('login')
  const [authSession, setAuthSession] = useState(null)
  const [authNotice, setAuthNotice] = useState('')
  const [toast, setToast] = useState('')
  const [period, setPeriod] = useState('This week')
  const [listView, setListView] = useState(false)
  const [folders, setFolders] = useState(['Product', 'Research', 'Marketing', 'Finance', 'Operations'])
  const [showFolderModal, setShowFolderModal] = useState(false)
  const [folderName, setFolderName] = useState('')
  const [settings, setSettings] = useState({ citations: true, localOnly: true, notifications: false, compact: false })
  const [backendStatus, setBackendStatus] = useState('checking')
  const [uploading, setUploading] = useState(false)
  const [deletingDocumentId, setDeletingDocumentId] = useState('')
  const [isAnswering, setIsAnswering] = useState(false)
  const fileInput = useRef(null)

  useEffect(() => {
    checkBackend().then(() => setBackendStatus('ready')).catch(() => setBackendStatus('offline'))
  }, [])

  const notify = (message) => {
    setToast(message)
    window.setTimeout(() => setToast(''), 2800)
  }
  const completeAuthentication = (session) => {
    setAuthSession(session)
    setAuthNotice('')
    setAuthView('')
  }
  const expireAuthentication = () => {
    setAuthSession(null)
    setAuthNotice('Your session has expired. Please sign in again.')
    setAuthView('login')
  }
  const signOut = async () => {
    try {
      if (authSession?.access_token) await logoutUser(authSession.access_token)
    } catch (error) {
      notify(`Signed out locally. Server logout could not be confirmed: ${error.message}`)
    } finally {
      setAuthSession(null)
      setAuthView('login')
    }
  }
  const goTo = (next) => { setPage(next); setSearch('') }
  const handleDeleteDocument = async (doc) => {
    if (!doc.documentId || !window.confirm('Delete the selected document from your library?')) return
    setDeletingDocumentId(doc.documentId)
    try {
      await deleteDocument(doc.documentId, authSession?.access_token)
      setDocuments((current) => current.filter((item) => item.id !== doc.id))
      notify('Document deleted.')
    } catch (error) {
      if (error.status === 401) expireAuthentication()
      notify(`Could not delete ${doc.name}: ${error.message}`)
    } finally {
      setDeletingDocumentId('')
    }
  }
  const handleFiles = async (fileList) => {
    const files = Array.from(fileList || []).filter((file) => file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf'))
    if (!files.length) { notify('Choose a PDF file to add to your library.'); return }
    setUploading(true)
    const additions = []
    const failures = []
    for (const [index, file] of files.entries()) {
      if (file.size > 10 * 1024 * 1024) { failures.push(`${file.name}: over the 10 MB API limit`); continue }
      try {
        const result = await uploadDocument(file, authSession?.access_token)
        additions.push({
          id: Date.now() + index,
          name: result.filename || file.name,
          documentId: result.document_id,
          kind: 'PDF',
          size: file.size > 1024 * 1024 ? `${(file.size / (1024 * 1024)).toFixed(1)} MB` : `${Math.max(1, Math.round(file.size / 1024))} KB`,
          updated: 'Just now', folder: 'Unsorted', pages: result.page_count || '—', color: ['violet', 'blue', 'green'][index % 3], favorite: false, status: `Indexed · ${result.chunk_count} chunks`,
        })
      } catch (error) {
        if (error.status === 401) {
          expireAuthentication()
          setUploading(false)
          return
        }
        failures.push(`${file.name}: ${error.message}`)
      }
    }
    if (additions.length) setDocuments((current) => [...additions, ...current])
    setUploading(false)
    if (failures.length) notify(failures[0])
    else notify(`${additions.length} PDF${additions.length === 1 ? '' : 's'} indexed successfully.`)
  }
  const toggleFavorite = (id) => setDocuments((current) => current.map((doc) => doc.id === id ? { ...doc, favorite: !doc.favorite } : doc))
  const filteredDocs = useMemo(() => documents.filter((doc) => {
    const matchesSearch = doc.name.toLowerCase().includes(search.toLowerCase())
    const matchesFolder = selectedFolder === 'All files' || (selectedFolder === 'Favorites' ? doc.favorite : doc.folder === selectedFolder)
    return matchesSearch && matchesFolder
  }), [documents, search, selectedFolder])
  const submitQuestion = async (value = chatInput) => {
    const question = value.trim()
    if (!question || isAnswering) return
    setChatInput('')
    const assistantId = `answer-${Date.now()}`
    setChatMessages((current) => [...current, { role: 'user', text: question, time: 'Just now' }, { id: assistantId, role: 'assistant', text: '', time: 'Just now', sources: [] }])
    setIsAnswering(true)
    try {
      for await (const event of streamQuestion(question, { topK: 5, token: authSession?.access_token })) {
        if (event.type === 'answer_delta') {
          setChatMessages((current) => current.map((message) => message.id === assistantId ? { ...message, text: message.text + (event.text || '') } : message))
        } else if (event.type === 'sources') {
          setChatMessages((current) => current.map((message) => message.id === assistantId ? { ...message, sources: event.sources || [] } : message))
        }
      }
    } catch (error) {
      if (error.status === 401) expireAuthentication()
      setChatMessages((current) => current.map((message) => message.id === assistantId ? { ...message, text: `I couldn't reach the document assistant: ${error.message}` } : message))
    } finally {
      setIsAnswering(false)
    }
  }
  const chartData = period === 'This week' ? weeklyUsage : monthlyUsage

  if (authView) return <AuthScreen view={authView} setView={setAuthView} notify={notify} backendStatus={backendStatus} onAuthenticated={completeAuthentication} initialNotice={authNotice} />

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand-row">
          <div className="brand-mark"><span /><span /><span /></div>
          <span className="brand-name">indexa<span className="brand-dot">.</span></span>
          <button className="icon-button sidebar-collapse" aria-label="Collapse sidebar"><PanelLeft size={17} /></button>
        </div>
        <button className="workspace-switch"><span className="workspace-glyph">A</span><span className="workspace-info"><b>Acme Studio</b><small>Personal workspace</small></span><ChevronDown size={15} /></button>
        <button className="side-search" onClick={() => document.querySelector('.global-search')?.focus()}><Search size={16} /><span>Search anything</span><kbd>⌘ K</kbd></button>
        <nav className="side-nav">
          {navGroups.map((group) => <div className="nav-group" key={group.label}>
            <p className="nav-label">{group.label}</p>
            {group.items.map(({ name, icon: Icon, badge }) => <button key={name} className={cn('nav-link', page === name && 'active')} onClick={() => goTo(name)}>
              <Icon size={17} strokeWidth={1.8} /><span>{name}</span>{badge && <span className="nav-badge">{documents.length}</span>}
            </button>)}
          </div>)}
        </nav>
        <div className="sidebar-bottom">
          <div className="storage-box"><div className="storage-top"><span>Storage</span><span>2.4 / 10 GB</span></div><div className="storage-track"><i /></div><small>24% of your space used</small></div>
          <button className={cn('nav-link', page === 'Admin Panel' && 'active')} onClick={() => goTo('Admin Panel')}><Shield size={17} /><span>Admin Panel</span><span className="pro-pill">PRO</span></button>
          <div className="sidebar-profile"><Avatar /><span className="profile-copy"><b>Alex Rivera</b><small>Free plan</small></span><button className="icon-button" aria-label="Profile menu" onClick={() => goTo('My Profile')}><MoreHorizontal size={18} /></button></div>
        </div>
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumbs"><span>Workspace</span><ChevronRight size={14} /><b>{page}</b></div>
          <div className="topbar-actions">
            <label className="global-search"><Search size={16} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search your workspace..." /><kbd>⌘ K</kbd></label>
            <button className="icon-button notification-button" aria-label="Notifications" onClick={() => notify('You’re all caught up.')}><Bell size={18} /><i /></button>
            <button className="help-button" onClick={() => notify('Help center is coming soon.')}><CircleHelp size={17} /><span>Help</span></button>
            <span className={`backend-status status-${backendStatus}`} title={`FastAPI: ${backendStatus}`}><i />{backendStatus === 'ready' ? 'API connected' : backendStatus === 'checking' ? 'Connecting…' : 'API offline'}</span><Avatar size="sm" />
          </div>
        </header>

        <div className="page-content">
          <div className="page-heading">
            <div><div className="heading-greeting"><h1>{pageHeadings[page]?.[0] || page}</h1>{page === 'Dashboard' && <span className="wave">✦</span>}</div><p>{pageHeadings[page]?.[1]}</p></div>
            {page !== 'AI Assistant' && <div className="heading-actions"><button className="button button-light" onClick={() => fileInput.current?.click()}><Upload size={16} /> Upload files</button><button className="button button-primary" onClick={() => { goTo('AI Assistant'); notify('Start a new conversation with your documents.') }}><Plus size={17} /> New chat</button></div>}
          </div>

          <AnimatePresence mode="wait">
            <motion.div key={page} className="page-view" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -5 }} transition={{ duration: 0.2 }}>
              {page === 'Dashboard' && <Dashboard documents={documents} setPage={goTo} onUpload={() => fileInput.current?.click()} uploading={uploading} setPeriod={setPeriod} period={period} chartData={chartData} />}
              {page === 'AI Assistant' && <Assistant messages={chatMessages} input={chatInput} setInput={setChatInput} onSubmit={submitQuestion} onClear={() => setChatMessages([])} onUpload={() => fileInput.current?.click()} isAnswering={isAnswering} />}
              {page === 'My Documents' && <DocumentsPage documents={filteredDocs} search={search} setSearch={setSearch} onUpload={() => fileInput.current?.click()} onFavorite={toggleFavorite} onDelete={handleDeleteDocument} deletingDocumentId={deletingDocumentId} listView={listView} setListView={setListView} />}
              {page === 'Folders & Favorites' && <FoldersPage documents={documents} folders={folders} setFolder={setSelectedFolder} selectedFolder={selectedFolder} onCreate={() => setShowFolderModal(true)} onFavorite={toggleFavorite} onDelete={handleDeleteDocument} deletingDocumentId={deletingDocumentId} />}
              {page === 'Chat History' && <HistoryPage onOpen={() => goTo('AI Assistant')} />}
              {page === 'Analytics' && <AnalyticsPage period={period} setPeriod={setPeriod} chartData={chartData} documents={documents} />}
              {page === 'Export Center' && <ExportPage documents={documents} notify={notify} />}
              {page === 'My Profile' && <ProfilePage notify={notify} onSignOut={signOut} />}
              {page === 'Settings' && <SettingsPage settings={settings} setSettings={setSettings} notify={notify} />}
              {page === 'Admin Panel' && <AdminPage notify={notify} />}
            </motion.div>
          </AnimatePresence>
        </div>
        <footer className="app-footer"><span>© 2025 Indexa AI</span><span><i className="status-dot" /> All systems operational</span><button onClick={() => goTo('Settings')}>Privacy & security</button></footer>
      </main>

      <input ref={fileInput} className="sr-only" type="file" accept="application/pdf,.pdf" multiple disabled={uploading} onChange={(event) => { handleFiles(event.target.files); event.target.value = '' }} />
      <AnimatePresence>{toast && <motion.div className="toast" initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: 10 }}><Check size={16} />{toast}</motion.div>}</AnimatePresence>
      <AnimatePresence>{showFolderModal && <div className="modal-backdrop" onClick={() => setShowFolderModal(false)}><motion.div className="modal-card" onClick={(event) => event.stopPropagation()} initial={{ opacity: 0, scale: 0.96 }} animate={{ opacity: 1, scale: 1 }} exit={{ opacity: 0, scale: 0.96 }}><div className="modal-icon"><FolderPlus size={20} /></div><button className="icon-button modal-close" onClick={() => setShowFolderModal(false)}><X size={17} /></button><h3>Create a folder</h3><p>Give your documents a tidy home.</p><input autoFocus value={folderName} onChange={(event) => setFolderName(event.target.value)} placeholder="e.g. Legal documents" onKeyDown={(event) => { if (event.key === 'Enter' && folderName.trim()) { setFolders((current) => [...current, folderName.trim()]); setFolderName(''); setShowFolderModal(false); notify('Folder created.') } }} /><div className="modal-actions"><button className="button button-light" onClick={() => setShowFolderModal(false)}>Cancel</button><button className="button button-primary" disabled={!folderName.trim()} onClick={() => { setFolders((current) => [...current, folderName.trim()]); setFolderName(''); setShowFolderModal(false); notify('Folder created.') }}>Create folder</button></div></motion.div></div>}</AnimatePresence>
    </div>
  )
}

function Dashboard({ documents, setPage, onUpload, uploading, setPeriod, period, chartData }) {
  return <>
    <div className="stats-grid">
      <StatCard label="Total documents" value={String(documents.length).padStart(2, '0')} change="12.5%" note="vs. last month" icon={FileText} tone="violet" spark={[22, 31, 26, 38, 34, 48, 44, 61]} />
      <StatCard label="Total questions" value="1,284" change="18.2%" note="vs. last month" icon={MessageCircle} tone="blue" spark={[22, 28, 24, 35, 32, 43, 41, 58]} />
      <StatCard label="Time saved" value="32.5h" change="8.4%" note="this month" icon={Zap} tone="amber" spark={[18, 28, 24, 36, 32, 42, 39, 54]} />
      <StatCard label="Avg. response time" value="2.4s" change="0.3s" note="faster this week" icon={Gauge} tone="green" spark={[54, 46, 52, 38, 42, 31, 34, 24]} down />
    </div>
    <div className="dashboard-grid top-grid">
      <section className="card usage-card">
        <div className="card-header"><div><p className="eyebrow">YOUR WORKSPACE</p><h2>Usage overview</h2></div><select className="select-control" value={period} onChange={(event) => setPeriod(event.target.value)}><option>This week</option><option>This month</option></select></div>
        <div className="usage-legend"><span><i className="legend-dot violet-dot" /> Questions asked</span><span className="usage-total">273 <small>total</small></span></div>
        <div className="chart-area"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData} margin={{ top: 8, right: 8, bottom: 0, left: -24 }}><defs><linearGradient id="queryFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#7464e8" stopOpacity={0.22} /><stop offset="95%" stopColor="#7464e8" stopOpacity={0.01} /></linearGradient></defs><CartesianGrid vertical={false} stroke="#edf0f4" /><XAxis dataKey="day" axisLine={false} tickLine={false} tick={{ fill: '#9aa2b1', fontSize: 11 }} dy={10} /><YAxis axisLine={false} tickLine={false} tick={{ fill: '#9aa2b1', fontSize: 11 }} /><Tooltip contentStyle={{ border: '1px solid #ececf3', borderRadius: 12, boxShadow: '0 8px 24px #2221', fontSize: 12 }} /><Area type="monotone" dataKey="queries" stroke="#7868e8" strokeWidth={2.5} fill="url(#queryFill)" activeDot={{ r: 5, fill: '#7868e8', stroke: '#fff', strokeWidth: 3 }} /></AreaChart></ResponsiveContainer></div>
        <div className="chart-foot"><span><span className="trend-up"><ArrowUpRight size={13} /> 14.8%</span> from last week</span><button className="text-button" onClick={() => setPage('Analytics')}>View analytics <ArrowRight size={14} /></button></div>
      </section>
      <section className="card quick-upload-card"><div className="card-header"><div><p className="eyebrow">GET STARTED</p><h2>Add to your knowledge</h2></div><span className="header-icon-soft"><Sparkles size={17} /></span></div><button className="upload-drop" onClick={onUpload} disabled={uploading}><span className="upload-cloud"><CloudUpload size={24} /></span><b>{uploading ? 'Indexing your files…' : 'Choose files to upload'}</b><small>or <u>browse from your computer</u></small><span className="upload-formats">PDF files up to 10 MB each</span></button><div className="upload-private"><LockKeyhole size={13} /> Your files stay private and secure</div></section>
    </div>
    <div className="dashboard-grid lower-grid">
      <section className="card table-card"><div className="card-header"><div><p className="eyebrow">YOUR LIBRARY</p><h2>Recent documents</h2></div><button className="text-button" onClick={() => setPage('My Documents')}>View all <ArrowRight size={14} /></button></div><div className="mini-doc-list">{documents.slice(0, 4).map((doc) => <DocumentRow key={doc.id} doc={doc} compact />)}</div></section>
      <section className="card recent-chats-card"><div className="card-header"><div><p className="eyebrow">PICK UP WHERE YOU LEFT OFF</p><h2>Recent conversations</h2></div><button className="icon-button" onClick={() => setPage('Chat History')} aria-label="More conversations"><MoreHorizontal size={18} /></button></div><div className="chat-list">{recentChats.map((chat) => <button className="recent-chat" key={chat.title} onClick={() => setPage('AI Assistant')}><IconTile icon={MessageSquare} tone={chat.color} size="sm" /><span className="recent-chat-copy"><b>{chat.title}</b><small>{chat.doc}</small></span><span className="chat-time">{chat.time}</span></button>)}</div></section>
    </div>
    <section className="card activity-card"><div className="card-header"><div><p className="eyebrow">YOUR WORKSPACE AT A GLANCE</p><h2>Recent activity</h2></div><button className="text-button" onClick={() => setPage('Analytics')}>See all activity <ArrowRight size={14} /></button></div><div className="activity-list">{activityItems.map((item) => <div className="activity-row" key={item.title}><IconTile icon={item.icon} tone={item.color} size="sm" /><div className="activity-copy"><b>{item.title}</b><small>{item.meta}</small></div><span>{item.time}</span></div>)}</div></section>
  </>
}

function StatCard({ label, value, change, note, icon: Icon, tone, spark, down }) {
  return <motion.div className="card stat-card" whileHover={{ y: -2 }} transition={{ duration: 0.16 }}><div className="stat-top"><span>{label}</span><IconTile icon={Icon} tone={tone} size="sm" /></div><div className="stat-value-row"><strong>{value}</strong><svg className="sparkline" viewBox="0 0 90 34" preserveAspectRatio="none"><polyline points={spark.map((v, i) => `${i * 12.5},${32 - (v / 65) * 29}`).join(' ')} fill="none" stroke={down ? '#49a684' : '#8173e9'} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /></svg></div><div className="stat-change"><span className={down ? 'trend-up' : 'trend-up'}><ArrowUpRight size={13} /> {change}</span><small>{note}</small></div></motion.div>
}

function DocumentRow({ doc, compact = false, onFavorite, onOpen, onDelete, deleting = false }) {
  return <div className={cn('document-row', compact && 'document-row-compact')}><span className={`file-icon file-${doc.color}`}><FileText size={18} /></span><span className="document-main"><b>{doc.name}</b><small>{doc.size}{!compact && ` · ${doc.pages} pages`}</small></span>{!compact && <><span className="folder-chip"><Folder size={12} />{doc.folder}</span><span className="doc-updated">{doc.updated}</span></>}<span className="doc-ready"><i />{doc.status}</span>{onFavorite && <button className={cn('icon-button favorite-button', doc.favorite && 'is-favorite')} onClick={() => onFavorite(doc.id)} aria-label="Toggle favorite"><Star size={16} fill={doc.favorite ? 'currentColor' : 'none'} /></button>}{onOpen && <button className="icon-button" onClick={onOpen} aria-label="Open document"><MoreHorizontal size={17} /></button>}{onDelete && doc.documentId && <button className="icon-button delete-document-button" onClick={() => onDelete(doc)} aria-label={`Delete ${doc.name}`} title="Delete document" disabled={deleting}><Trash2 size={16} /></button>}</div>
}

function Assistant({ messages, input, setInput, onSubmit, onClear, onUpload, isAnswering }) {
  const suggestions = ['Summarize my latest upload', 'What are the key takeaways?', 'Compare these documents']
  return <div className="assistant-layout"><section className="card assistant-panel"><div className="assistant-topline"><div className="assistant-status"><span className="ai-orb"><Sparkles size={17} /></span><span><b>Indexa Assistant</b><small><i className="status-dot" /> {isAnswering ? 'Thinking…' : 'Ready to help'}</small></span></div><div className="assistant-actions"><span className="context-chip"><Database size={13} /> Your library</span><button className="icon-button" onClick={onClear} aria-label="Clear conversation"><MoreHorizontal size={18} /></button></div></div><div className="message-list">{messages.length === 0 ? <EmptyState icon={MessageSquare} title="Fresh start" text="Ask a question about your knowledge library to begin." /> : messages.map((message, index) => <div key={message.id || `${message.role}-${index}`} className={cn('message-row', message.role === 'user' && 'message-user')}><span className={message.role === 'assistant' ? 'message-avatar ai-avatar' : 'message-avatar'}>{message.role === 'assistant' ? <Sparkles size={15} /> : 'AR'}</span><div className="message-body"><div className="message-meta"><b>{message.role === 'assistant' ? 'Indexa AI' : 'You'}</b><span>{message.time}</span></div><p>{message.text || (isAnswering && message.role === 'assistant' ? 'Finding the best passages…' : '')}</p>{message.sources?.length > 0 && <div className="source-cards"><small>REFERENCES</small>{message.sources.map((source) => <span className="source-card" key={source.chunk_id || source.document_name}><FileText size={14} /><b>{source.document_name || 'Document source'}</b><em>{source.page_number != null ? `p. ${source.page_number}` : 'Page unavailable'}</em><ArrowUpRight size={13} /></span>)}</div>}{message.role === 'assistant' && message.text && <div className="message-tools"><button onClick={() => navigator.clipboard?.writeText(message.text)}><Copy size={13} /> Copy</button><button><ThumbIcon /> Helpful</button></div>}</div></div>)}</div><div className="chat-composer"><textarea value={input} disabled={isAnswering} onChange={(event) => setInput(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); onSubmit() } }} placeholder="Ask anything about your documents..." rows={1} /><div className="composer-bottom"><button className="composer-attach" onClick={onUpload}><Plus size={15} /> Add context</button><span>Answers use your docs <span className="composer-separator">·</span> <kbd>↵</kbd> to send</span><button className="send-button" disabled={!input.trim() || isAnswering} onClick={() => onSubmit()} aria-label="Send message"><Send size={16} /></button></div></div></section><aside className="assistant-aside"><section className="card assistant-suggestions"><p className="eyebrow">A GOOD PLACE TO START</p><h3>Try asking...</h3>{suggestions.map((suggestion) => <button key={suggestion} disabled={isAnswering} onClick={() => onSubmit(suggestion)}>{suggestion}<ArrowUpRight size={14} /></button>)}</section><section className="assistant-tip"><span><WandSparkles size={18} /></span><div><b>Better answers, together</b><p>Ask a question and see the document passages that support each answer.</p></div></section><section className="assistant-mini-card"><div className="mini-card-head"><span>KNOWLEDGE BASE</span><button><ArrowUpRight size={13} /></button></div><b>Local <small>document store</small></b><div className="mini-progress"><i /></div><small>Source references included</small></section></aside></div>
}
function ThumbIcon() { return <span className="tiny-thumb">♡</span> }

function DocumentsPage({ documents, search, setSearch, onUpload, onFavorite, onDelete, deletingDocumentId, listView, setListView }) {
  const [filter, setFilter] = useState('All files')
  const visibleDocuments = filter === 'Favorites' ? documents.filter((doc) => doc.favorite) : filter === 'Recent' ? documents.slice(0, 4) : documents
  return <><div className="document-toolbar"><div className="document-tabs">{['All files', 'Recent', 'Favorites'].map((item) => <button className={filter === item ? 'selected' : ''} onClick={() => setFilter(item)} key={item}>{item}{item === 'All files' && <span>{documents.length}</span>}</button>)}</div><div className="toolbar-controls"><label className="inline-search"><Search size={15} /><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Filter documents" /></label><button className={cn('icon-button view-toggle', !listView && 'active')} onClick={() => setListView(false)} aria-label="Grid view"><span className="grid-symbol">▦</span></button><button className={cn('icon-button view-toggle', listView && 'active')} onClick={() => setListView(true)} aria-label="List view"><ListFilter size={16} /></button><button className="button button-light" onClick={onUpload}><Upload size={15} /> Upload</button></div></div><div className="document-summary"><span>Showing <b>{visibleDocuments.length} documents</b></span><button className="text-button"><ArrowDownUp size={14} /> Recently added <ChevronDown size={13} /></button></div>{visibleDocuments.length ? listView ? <section className="card documents-list">{visibleDocuments.map((doc) => <DocumentRow key={doc.id} doc={doc} onFavorite={onFavorite} onOpen={() => {}} onDelete={onDelete} deleting={deletingDocumentId === doc.documentId} />)}</section> : <div className="document-grid">{visibleDocuments.map((doc) => <DocumentCard key={doc.id} doc={doc} onFavorite={onFavorite} onDelete={onDelete} deleting={deletingDocumentId === doc.documentId} />)}</div> : <EmptyState icon={FileText} title="No documents found" text="Try a different search, or upload a new document." action={<button className="button button-primary" onClick={onUpload}>Upload a PDF</button>} />}</>
}
function DocumentCard({ doc, onFavorite, onDelete, deleting = false }) { return <motion.article className="card document-card" whileHover={{ y: -3 }}><div className="doc-card-top"><span className={`file-icon file-large file-${doc.color}`}><FileText size={22} /></span><span className="document-card-actions"><button className={cn('icon-button favorite-button', doc.favorite && 'is-favorite')} onClick={() => onFavorite(doc.id)} aria-label="Toggle favorite"><Star size={16} fill={doc.favorite ? 'currentColor' : 'none'} /></button>{onDelete && doc.documentId && <button className="icon-button delete-document-button" onClick={() => onDelete(doc)} aria-label={`Delete ${doc.name}`} title="Delete document" disabled={deleting}><Trash2 size={16} /></button>}</span></div><h3>{doc.name}</h3><p>{doc.size} <span>·</span> {doc.pages} pages</p><div className="doc-card-foot"><span className="folder-chip"><Folder size={12} />{doc.folder}</span><small>{doc.updated}</small></div></motion.article> }

function FoldersPage({ documents, folders, setFolder, selectedFolder, onCreate, onFavorite, onDelete, deletingDocumentId }) {
  const folderCards = [{ name: 'All files', icon: Library, color: 'violet', count: documents.length }, ...folders.map((name, i) => ({ name, icon: Folder, color: ['blue', 'orange', 'green', 'amber', 'cyan'][i % 5], count: documents.filter((doc) => doc.folder === name).length })), { name: 'Favorites', icon: Heart, color: 'pink', count: documents.filter((doc) => doc.favorite).length }]
  const docs = selectedFolder === 'Favorites' ? documents.filter((doc) => doc.favorite) : selectedFolder === 'All files' ? documents : documents.filter((doc) => doc.folder === selectedFolder)
  return <><div className="folder-heading"><div><p className="eyebrow">ORGANIZE YOUR LIBRARY</p><h2>Your folders</h2></div><button className="button button-light" onClick={onCreate}><FolderPlus size={15} /> New folder</button></div><div className="folder-grid">{folderCards.map(({ name, icon: Icon, color, count }) => <button key={name} className={cn('card folder-card', selectedFolder === name && 'folder-selected')} onClick={() => setFolder(name)}><IconTile icon={Icon} tone={color} /><span><b>{name}</b><small>{count} {count === 1 ? 'document' : 'documents'}</small></span><ChevronRight size={16} /></button>)}</div><section className="card folder-docs"><div className="card-header"><div><p className="eyebrow">{selectedFolder.toUpperCase()}</p><h2>{selectedFolder === 'All files' ? 'Recently added' : selectedFolder}</h2></div><span className="result-count">{docs.length} items</span></div>{docs.length ? docs.map((doc) => <DocumentRow key={doc.id} doc={doc} onFavorite={onFavorite} onOpen={() => {}} onDelete={onDelete} deleting={deletingDocumentId === doc.documentId} />) : <EmptyState icon={Folder} title="This folder is empty" text="Move documents here to keep everything organized." />}</section></>
}

function HistoryPage({ onOpen }) { return <><div className="history-filters"><button className="filter-chip active"><Clock3 size={14} /> All conversations</button><button className="filter-chip"><Star size={14} /> Starred</button><span className="history-count">3 conversations</span></div><section className="card history-list">{recentChats.map((chat, index) => <button className="history-item" key={chat.title} onClick={onOpen}><IconTile icon={MessageSquare} tone={chat.color} /><span className="history-copy"><b>{chat.title}</b><small>{chat.doc} <span>·</span> {chat.messages} messages</small></span><span className="history-date">{chat.time}</span><button className="icon-button" onClick={(event) => { event.stopPropagation(); }} aria-label="More options"><MoreHorizontal size={17} /></button></button>)}</section></> }

function AnalyticsPage({ period, setPeriod, chartData, documents }) {
  const distribution = [{ name: 'Product', value: 34, color: '#7968e8' }, { name: 'Research', value: 27, color: '#55a7dc' }, { name: 'Marketing', value: 18, color: '#eda85e' }, { name: 'Other', value: 21, color: '#d9dce5' }]
  return <><div className="analytics-controls"><span className="live-range"><i className="status-dot" /> Updated just now</span><select className="select-control" value={period} onChange={(event) => setPeriod(event.target.value)}><option>This week</option><option>This month</option></select></div><div className="stats-grid analytics-stats"><StatCard label="Questions answered" value="1,284" change="18.2%" note="vs. previous period" icon={MessageCircle} tone="violet" spark={[22, 28, 24, 35, 32, 43, 41, 58]} /><StatCard label="Documents indexed" value={String(documents.length).padStart(2, '0')} change="3 new" note="this month" icon={FileCheck2} tone="blue" spark={[14, 20, 18, 28, 24, 36, 33, 48]} /><StatCard label="Avg. response time" value="2.4s" change="0.3s" note="faster than last period" icon={Zap} tone="amber" spark={[54, 46, 52, 38, 42, 31, 34, 24]} down /><StatCard label="Helpful answers" value="94.8%" change="2.4%" note="vs. previous period" icon={CheckCheck} tone="green" spark={[25, 31, 28, 36, 34, 48, 42, 57]} /></div><div className="dashboard-grid analytics-grid"><section className="card usage-card"><div className="card-header"><div><p className="eyebrow">ACTIVITY</p><h2>Questions over time</h2></div><span className="period-note">{period}</span></div><div className="chart-area chart-tall"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData} margin={{ top: 12, right: 10, bottom: 0, left: -20 }}><defs><linearGradient id="analyticsFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#7968e8" stopOpacity={0.2} /><stop offset="100%" stopColor="#7968e8" stopOpacity={0} /></linearGradient></defs><CartesianGrid vertical={false} stroke="#edf0f4" /><XAxis dataKey="day" axisLine={false} tickLine={false} tick={{ fill: '#9aa2b1', fontSize: 11 }} dy={9} /><YAxis axisLine={false} tickLine={false} tick={{ fill: '#9aa2b1', fontSize: 11 }} /><Tooltip contentStyle={{ border: '1px solid #ececf3', borderRadius: 12, boxShadow: '0 8px 24px #2221', fontSize: 12 }} /><Area type="monotone" dataKey="queries" stroke="#7968e8" fill="url(#analyticsFill)" strokeWidth={2.5} /></AreaChart></ResponsiveContainer></div></section><section className="card usage-card"><div className="card-header"><div><p className="eyebrow">BY FOLDER</p><h2>Document distribution</h2></div><button className="icon-button"><MoreHorizontal size={18} /></button></div><div className="donut-wrap"><ResponsiveContainer width="100%" height={185}><PieChart><Pie data={distribution} innerRadius={58} outerRadius={78} paddingAngle={4} dataKey="value" stroke="none">{distribution.map((entry) => <Cell key={entry.name} fill={entry.color} />)}</Pie><Tooltip /></PieChart></ResponsiveContainer><div className="donut-center"><b>{documents.length}</b><small>documents</small></div></div><div className="distribution-legend">{distribution.map((item) => <div key={item.name}><span><i style={{ background: item.color }} />{item.name}</span><b>{item.value}%</b></div>)}</div></section></div></>
}

function ExportPage({ documents, notify }) {
  const exportCsv = () => { const rows = [['Document', 'Folder', 'Pages', 'Size', 'Updated'], ...documents.map((d) => [d.name, d.folder, d.pages, d.size, d.updated])]; const blob = new Blob([rows.map((row) => row.map((cell) => `"${String(cell).replaceAll('"', '""')}"`).join(',')).join('\n')], { type: 'text/csv' }); const link = document.createElement('a'); link.href = URL.createObjectURL(blob); link.download = 'indexa-document-library.csv'; link.click(); URL.revokeObjectURL(link.href); notify('Your document list has been exported.') }
  return <><div className="export-intro"><div className="export-art"><span><ArrowDownToLine size={32} /></span><i /><i /><i /></div><div><p className="eyebrow">YOUR DATA, YOUR WAY</p><h2>Knowledge should travel.</h2><p>Export your conversations and document library in a few clicks. Your original files always stay yours.</p></div></div><div className="export-grid"><ExportCard icon={MessageSquare} tone="violet" title="Conversation history" description="Download your AI conversations as a clean, searchable file." format="JSON · CSV" onClick={() => notify('Conversation export is ready in the demo workspace.')} /><ExportCard icon={FileText} tone="blue" title="Document library" description="Export a list of your uploaded documents and folder details." format="CSV" onClick={exportCsv} /><ExportCard icon={Database} tone="green" title="Knowledge base" description="Create a portable archive of your indexed workspace." format="JSON" onClick={() => notify('Knowledge base export is queued.')} /></div><div className="export-note"><ShieldCheck size={17} /><span><b>Your data stays yours.</b> Exports are prepared locally in your browser preview.</span><button onClick={() => notify('Privacy details are available in Settings.')}>Learn about privacy <ArrowRight size={13} /></button></div></>
}
function ExportCard({ icon: Icon, tone, title, description, format, onClick }) { return <div className="card export-card"><IconTile icon={Icon} tone={tone} /><span className="export-format">{format}</span><h3>{title}</h3><p>{description}</p><button className="button button-light" onClick={onClick}><Download size={15} /> Export</button></div> }

function ProfilePage({ notify, onSignOut }) { return <div className="settings-layout"><section className="card settings-main"><div className="settings-section profile-edit"><div className="profile-photo"><Avatar initials="AR" size="xl" /><button aria-label="Change profile photo"><Plus size={13} /></button></div><div className="profile-fields"><h2>Personal information</h2><p>Update your name and the email associated with your account.</p><div className="form-grid"><label>First name<input defaultValue="Alex" /></label><label>Last name<input defaultValue="Rivera" /></label><label className="span-two">Email address<input type="email" defaultValue="alex@acmestudio.com" /></label><label className="span-two">Role<input defaultValue="Product Designer" /></label></div><button className="button button-primary" onClick={() => notify('Profile changes saved.')}>Save changes</button><button className="button button-light signout-button" onClick={onSignOut}><LogOut size={14} /> Sign out</button></div></div></section><aside className="card profile-plan"><span className="plan-icon"><Crown size={20} /></span><p className="eyebrow">YOUR PLAN</p><h3>Free workspace</h3><p>Everything you need to get started with your knowledge base.</p><div className="plan-stat"><span>Documents</span><b>8 <small>/ 20</small></b></div><div className="mini-progress"><i /></div><button className="button button-light full-width" onClick={() => notify('Plan options will be available soon.')}>Explore plans <ArrowRight size={14} /></button><small className="plan-foot"><ShieldCheck size={13} /> No credit card required</small></aside></div> }

function SettingsPage({ settings, setSettings, notify }) { const groups = [
  { title: 'Privacy & security', subtitle: 'Your files are encrypted and processed in your private workspace.', settings: [{ key: 'localOnly', icon: LockKeyhole, title: 'Local-first processing', text: 'Keep document processing on your own machine.' }, { key: 'citations', icon: Link2, title: 'Show source citations', text: 'Include document and page references with answers.' }] },
  { title: 'Notifications', subtitle: 'Choose what you hear from us.', settings: [{ key: 'notifications', icon: Bell, title: 'Workspace updates', text: 'Get notified when your documents finish indexing.' }] },
  { title: 'Appearance', subtitle: 'A workspace that feels like yours.', settings: [{ key: 'compact', icon: Sun, title: 'Compact layout', text: 'Use a denser layout to see more at once.' }] },
]; return <div className="settings-layout"><section className="card settings-main">{groups.map((group) => <div className="settings-section" key={group.title}><div className="settings-section-heading"><h2>{group.title}</h2><p>{group.subtitle}</p></div>{group.settings.map(({ key, icon: Icon, title, text }) => <div className="setting-row" key={key}><IconTile icon={Icon} tone="violet" size="sm" /><span><b>{title}</b><small>{text}</small></span><button className={cn('switch', settings[key] && 'on')} role="switch" aria-checked={settings[key]} onClick={() => { setSettings((current) => ({ ...current, [key]: !current[key] })); notify(`${title} ${settings[key] ? 'disabled' : 'enabled'}.`) }}><i /></button></div>)}</div>)}</section><aside className="card settings-help"><span className="help-orb"><ShieldCheck size={22} /></span><h3>Built private by design</h3><p>Your documents are yours. We never train on your data, and local processing keeps sensitive information close.</p><button className="text-button" onClick={() => notify('Privacy center is coming soon.')}>Read our privacy promise <ArrowRight size={14} /></button></aside></div> }

function AdminPage({ notify }) { const users = [{ name: 'Alex Rivera', email: 'alex@acmestudio.com', role: 'Owner', status: 'Active', initials: 'AR' }, { name: 'Morgan Chen', email: 'morgan@acmestudio.com', role: 'Admin', status: 'Active', initials: 'MC' }, { name: 'Jamie Patel', email: 'jamie@acmestudio.com', role: 'Member', status: 'Invited', initials: 'JP' }]; return <><div className="stats-grid admin-stats"><StatCard label="Workspace members" value="03" change="+1" note="this month" icon={Users} tone="violet" spark={[18, 22, 22, 22, 35, 35, 35, 45]} /><StatCard label="Storage used" value="2.4 GB" change="24%" note="of 10 GB" icon={Database} tone="blue" spark={[18, 25, 22, 31, 33, 39, 44, 51]} /><StatCard label="Workspace status" value="Healthy" change="99.9%" note="uptime" icon={ShieldCheck} tone="green" spark={[44, 47, 46, 50, 47, 52, 48, 55]} /></div><section className="card admin-members"><div className="card-header"><div><p className="eyebrow">TEAM MANAGEMENT</p><h2>Workspace members</h2></div><button className="button button-primary" onClick={() => notify('Invite link copied to clipboard.') }><Plus size={15} /> Invite member</button></div>{users.map((user) => <div className="member-row" key={user.email}><Avatar initials={user.initials} /><span><b>{user.name}</b><small>{user.email}</small></span><span className="member-role">{user.role}</span><span className={cn('member-status', user.status === 'Active' && 'member-active')}><i />{user.status}</span><button className="icon-button"><MoreHorizontal size={17} /></button></div>)}</section><div className="admin-note"><ShieldCheck size={16} /><span>Workspace activity is private to your organization.</span><button onClick={() => notify('Audit log is up to date.')}>View audit log <ArrowRight size={13} /></button></div></> }

export default App
