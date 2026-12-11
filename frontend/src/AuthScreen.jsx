import { useState } from 'react'
import { loginUser, registerUser } from './api.js'
import { AnimatePresence, motion } from 'framer-motion'
import {
  ArrowRight, BrainCircuit, Check, Cpu, Eye, EyeOff, FileSearch,
  FileText, KeyRound, LoaderCircle, LockKeyhole, Mail,
  MessageSquareText, Network, Quote, ScanSearch, ShieldCheck, Sparkles,
} from 'lucide-react'

const capabilities = [
  { title: 'Intelligent Document Q&A', description: 'Ask natural questions about indexed PDFs.', icon: MessageSquareText, status: 'Available in the current RAG flow' },
  { title: 'Semantic Search', description: 'Find passages by meaning, not exact wording.', icon: ScanSearch, status: 'Available in the current retrieval flow' },
  { title: 'Multi-Document Intelligence', description: 'Compare evidence when relevant chunks are retrieved.', icon: Network, status: 'Depends on retrieved document context' },
  { title: 'Source-Grounded Answers', description: 'Verify answers against file and page references.', icon: Quote, status: 'Available when source metadata is present' },
  { title: 'RAG-Powered Chat', description: 'Retrieved passages ground local model responses.', icon: BrainCircuit, status: 'Uses the existing RAG pipeline' },
  { title: 'Local AI with Ollama', description: 'Uses the Ollama model configured by your backend.', icon: Cpu, status: 'Local when the backend targets local Ollama' },
]

const views = {
  login: { title: 'Welcome back', subtitle: 'Sign in to continue to your document workspace.', button: 'Sign in' },
  signup: { title: 'Create your account', subtitle: 'Set up your workspace to get started.', button: 'Create account' },
  forgot: { title: 'Reset your password', subtitle: 'Enter your email address to request a password reset.', button: 'Request reset' },
}

function Brand() {
  return <div className="premium-brand"><span className="premium-brand-mark"><i /><i /><i /></span><span>indexa<span className="brand-accent">.</span></span><small>DOCUMENT INTELLIGENCE</small></div>
}

function DocumentVisual() {
  return <div className="rag-stage" aria-label="Illustration of connected AI document cards">
    <div className="stage-grid" />
    <div className="stage-glow glow-purple" />
    <div className="stage-glow glow-cyan" />
    <svg className="neural-lines" viewBox="0 0 680 310" aria-hidden="true">
      <path d="M76 194 C167 194 174 104 267 104 S383 222 470 179 S566 100 630 111" />
      <path d="M48 115 C147 115 169 223 262 220 S377 85 468 115 S561 202 637 194" />
      <path d="M142 49 C195 99 196 211 260 269 M520 36 C482 102 485 205 537 272" />
      <circle cx="76" cy="194" r="3" /><circle cx="267" cy="104" r="3" /><circle cx="470" cy="179" r="3" /><circle cx="630" cy="111" r="3" />
      <circle cx="48" cy="115" r="2" /><circle cx="262" cy="220" r="3" /><circle cx="468" cy="115" r="3" /><circle cx="637" cy="194" r="2" />
    </svg>
    <motion.div className="data-particle particle-a" animate={{ y: [0, -12, 0], opacity: [0.45, 1, 0.45] }} transition={{ duration: 3.8, repeat: Infinity, ease: 'easeInOut' }} />
    <motion.div className="data-particle particle-b" animate={{ y: [0, 10, 0], opacity: [0.35, 0.9, 0.35] }} transition={{ duration: 4.3, repeat: Infinity, ease: 'easeInOut', delay: 0.6 }} />
    <motion.div className="data-particle particle-c" animate={{ x: [0, 8, 0], opacity: [0.3, 0.8, 0.3] }} transition={{ duration: 4.6, repeat: Infinity, ease: 'easeInOut', delay: 1 }} />

    <motion.div className="holo-document holo-left" animate={{ y: [0, -7, 0], rotateZ: [-7, -5, -7] }} transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut' }}>
      <div className="holo-doc-head"><span className="mini-pdf">PDF</span><span className="doc-signal"><i /><i /><i /></span></div>
      <b>Product strategy</b><span className="holo-doc-line long" /><span className="holo-doc-line" /><span className="holo-doc-line short" /><div className="holo-highlight">Key insight found</div>
    </motion.div>
    <motion.div className="holo-document holo-right" animate={{ y: [0, 8, 0], rotateZ: [6, 8, 6] }} transition={{ duration: 5.2, repeat: Infinity, ease: 'easeInOut', delay: 0.4 }}>
      <div className="holo-doc-head"><span className="mini-pdf blue-pdf">PDF</span><span className="match-badge">94% match</span></div>
      <b>Market research</b><span className="holo-doc-line long" /><span className="holo-doc-line" /><span className="holo-doc-line medium" /><div className="holo-doc-foot"><FileSearch size={12} /> 3 relevant passages</div>
    </motion.div>

    <motion.div className="elephant-model" animate={{ y: [0, -4, 0], rotateZ: [-0.35, 0.35, -0.35], scaleY: [1, 1.008, 1] }} transition={{ duration: 6.4, repeat: Infinity, ease: 'easeInOut' }}>
      <svg className="elephant-render" viewBox="0 0 430 320" role="img" aria-label="Sculpted metallic AI elephant with luminous circuit details">
        <defs>
          <linearGradient id="elephant-metal" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#e6edff" /><stop offset=".18" stopColor="#7888bb" /><stop offset=".38" stopColor="#222f58" /><stop offset=".59" stopColor="#8998cd" /><stop offset=".76" stopColor="#344874" /><stop offset="1" stopColor="#111c3e" /></linearGradient>
          <linearGradient id="elephant-head" x1=".08" y1=".05" x2=".92" y2=".94"><stop stopColor="#e9edff" /><stop offset=".2" stopColor="#8797c5" /><stop offset=".43" stopColor="#3c4e7e" /><stop offset=".64" stopColor="#aab7e0" /><stop offset=".82" stopColor="#465987" /><stop offset="1" stopColor="#182546" /></linearGradient>
          <linearGradient id="elephant-ear" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#94a5d8" /><stop offset=".5" stopColor="#394c82" /><stop offset="1" stopColor="#151f43" /></linearGradient>
          <linearGradient id="elephant-trunk" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#e4ebff" /><stop offset=".25" stopColor="#8696c1" /><stop offset=".58" stopColor="#34466f" /><stop offset=".8" stopColor="#a6b5df" /><stop offset="1" stopColor="#27385e" /></linearGradient>
          <linearGradient id="elephant-tusk" x1="0" y1="0" x2=".8" y2="1"><stop stopColor="#fff" /><stop offset=".45" stopColor="#cffaff" /><stop offset="1" stopColor="#6ebce6" /></linearGradient>
          <radialGradient id="elephant-eye"><stop stopColor="#fff" /><stop offset=".22" stopColor="#8efbff" /><stop offset=".56" stopColor="#25cfff" /><stop offset="1" stopColor="#457cff" /></radialGradient>
          <radialGradient id="elephant-core"><stop stopColor="#70f5ff" stopOpacity=".55" /><stop offset="1" stopColor="#3b54ff" stopOpacity="0" /></radialGradient>
          <linearGradient id="elephant-trace" x1="0" y1="0" x2="1" y2="1"><stop stopColor="#d19aff" /><stop offset=".5" stopColor="#7766ff" /><stop offset="1" stopColor="#38e6ff" /></linearGradient>
          <filter id="elephant-shadow" x="-.4" y="-.4" width="1.8" height="2"><feGaussianBlur stdDeviation="9" /></filter>
          <filter id="elephant-glow" x="-.8" y="-.8" width="2.6" height="2.6"><feGaussianBlur stdDeviation="4" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
          <filter id="elephant-soft-glow" x="-.6" y="-.6" width="2.2" height="2.2"><feGaussianBlur stdDeviation="10" /></filter>
          <clipPath id="head-clip"><path d="M133 143c-2-45 25-81 67-92 37-10 76 9 91 43 13 29 8 59-1 88-9 31-34 54-69 57-37 3-71-18-82-52-5-14-6-29-6-44Z" /></clipPath>
        </defs>
        <ellipse cx="215" cy="287" rx="139" ry="17" fill="#1c6eea" opacity=".3" filter="url(#elephant-shadow)" />
        <ellipse cx="215" cy="285" rx="102" ry="8" fill="#48d8ff" opacity=".48" filter="url(#elephant-soft-glow)" />
        <ellipse cx="224" cy="204" rx="112" ry="76" fill="url(#elephant-metal)" stroke="#cedbff" strokeOpacity=".42" strokeWidth="2" />
        <path d="M257 175c30 1 54 22 55 53l-4 46c-1 14-13 22-26 18-10-3-14-13-13-25l2-43-34-8Z" fill="url(#elephant-metal)" stroke="#b8c8f8" strokeOpacity=".42" strokeWidth="2" />
        <path d="M155 175c-22 1-37 19-38 43l-1 55c0 14 11 23 24 20 11-2 15-12 15-23l1-50 31-14Z" fill="url(#elephant-metal)" stroke="#cfdaff" strokeOpacity=".44" strokeWidth="2" />
        <path d="M163 95c-45-36-85-10-82 39 2 37 24 68 65 71l31-38Z" fill="url(#elephant-ear)" stroke="#bdcaff" strokeOpacity=".68" strokeWidth="2" />
        <path d="M169 112c-26-18-49-4-47 22 2 23 14 39 37 43l20-24Z" fill="none" stroke="#d581ff" strokeOpacity=".53" strokeWidth="2" />
        <path d="M260 96c39-27 73-7 68 32-4 31-20 53-51 61l-28-33Z" fill="url(#elephant-ear)" stroke="#becbff" strokeOpacity=".6" strokeWidth="2" />
        <path d="M268 113c22-15 41-4 37 17-3 19-13 31-31 37l-16-20Z" fill="none" stroke="#43dbff" strokeOpacity=".55" strokeWidth="2" />
        <path d="M133 143c-2-45 25-81 67-92 37-10 76 9 91 43 13 29 8 59-1 88-9 31-34 54-69 57-37 3-71-18-82-52-5-14-6-29-6-44Z" fill="url(#elephant-head)" stroke="#e3ebff" strokeOpacity=".74" strokeWidth="2.5" />
        <g clipPath="url(#head-clip)" opacity=".74">
          <path d="M145 104h35l14 14v14h19l12 12h53M144 127h21l12 12v18h17l14 14v31h34M169 77v19l15 15v19M207 61v21l14 13v13M252 80v18l-13 13v16" fill="none" stroke="url(#elephant-trace)" strokeWidth="2" filter="url(#elephant-glow)" />
          <path d="M145 104h35l14 14v14h19l12 12h53M144 127h21l12 12v18h17l14 14v31h34M169 77v19l15 15v19M207 61v21l14 13v13M252 80v18l-13 13v16" fill="none" stroke="#bcddff" strokeOpacity=".72" strokeWidth=".8" />
          <circle cx="180" cy="104" r="3" fill="#d0a5ff" /><circle cx="225" cy="146" r="3" fill="#76f2ff" /><circle cx="204" cy="171" r="2.5" fill="#b79bff" /><circle cx="252" cy="109" r="3" fill="#66e8ff" />
        </g>
        <path d="M157 146c9-7 19-7 27-1" fill="none" stroke="#111a38" strokeWidth="6" strokeLinecap="round" />
        <path d="M232 144c9-7 18-5 24 2" fill="none" stroke="#111a38" strokeWidth="6" strokeLinecap="round" />
        <ellipse cx="173" cy="145" rx="8" ry="7" fill="url(#elephant-eye)" filter="url(#elephant-glow)" />
        <ellipse cx="244" cy="146" rx="8" ry="7" fill="url(#elephant-eye)" filter="url(#elephant-glow)" />
        <ellipse cx="173" cy="145" rx="20" ry="17" fill="url(#elephant-core)" />
        <ellipse cx="244" cy="146" rx="20" ry="17" fill="url(#elephant-core)" />
        <path d="M147 172c-8 17-9 37 7 44 11 5 18-1 21-12l6-22Z" fill="url(#elephant-tusk)" stroke="#e9fbff" strokeWidth="1.2" />
        <path d="M251 172c13 14 19 31 8 39-9 7-18 1-22-8l-9-21Z" fill="url(#elephant-tusk)" stroke="#e9fbff" strokeWidth="1.2" />
        <path d="M190 160c-3 26-19 48-22 75-2 18 7 30 20 28 16-2 17-19 11-30-6-12 9-24 22-39 11-13 11-27 4-39Z" fill="url(#elephant-trunk)" stroke="#d4e1ff" strokeOpacity=".8" strokeWidth="2.5" />
        <path d="M185 185c-2 16-10 28-10 43M191 210c4-9 11-17 19-24M185 240c2 8 1 13-2 19" fill="none" stroke="#d9e4ff" strokeOpacity=".5" strokeWidth="2" strokeLinecap="round" />
        <path d="M140 224c20 16 47 25 76 24 26 0 49-8 65-21M118 264h28m132 0h28" fill="none" stroke="#45dafa" strokeOpacity=".76" strokeWidth="2" filter="url(#elephant-glow)" />
        <path d="M116 264h28m132 0h28" fill="none" stroke="#a6b9ff" strokeOpacity=".7" strokeWidth="1" />
        <circle cx="105" cy="171" r="3" fill="#82ebff" filter="url(#elephant-glow)" /><circle cx="311" cy="162" r="3" fill="#b892ff" filter="url(#elephant-glow)" />
        <path d="M147 105l-16-14m138 22 19-18m-130 95-18 10m139-5 15 9" fill="none" stroke="#56e3ff" strokeOpacity=".55" strokeWidth="1.5" />
        <circle cx="131" cy="91" r="3" fill="#51e5ff" /><circle cx="288" cy="95" r="3" fill="#c193ff" /><circle cx="140" cy="200" r="2.5" fill="#64eaff" /><circle cx="302" cy="204" r="2.5" fill="#64eaff" />
        <path d="M127 75c26-33 61-48 98-43m-137 94c-7 37 3 71 26 94m179-158c30 20 48 50 50 82" fill="none" stroke="#9f89ff" strokeOpacity=".28" strokeWidth="1" strokeDasharray="3 6" />
        <ellipse cx="216" cy="287" rx="94" ry="4" fill="#54dcff" opacity=".6" />
      </svg>
      <span className="elephant-aura aura-one" /><span className="elephant-aura aura-two" />
    </motion.div>

    <motion.div className="floating-metric metric-left" animate={{ y: [0, -4, 0] }} transition={{ duration: 4.2, repeat: Infinity, ease: 'easeInOut' }}><span className="metric-icon"><ScanSearch size={14} /></span><span><b>Semantic match</b><small>Meaning understood</small></span><i className="metric-check"><Check size={11} /></i></motion.div>
    <motion.div className="floating-metric metric-right" animate={{ y: [0, 5, 0] }} transition={{ duration: 4.5, repeat: Infinity, ease: 'easeInOut', delay: 0.8 }}><span className="metric-icon quote-icon"><Quote size={14} /></span><span><b>Source located</b><small>Page 08 · strategy.pdf</small></span></motion.div>
    <div className="stage-bottom-glow" />
  </div>
}

export default function AuthScreen({ view, setView, notify, backendStatus = 'checking', onAuthenticated, initialNotice = '' }) {
  const [activeFeature, setActiveFeature] = useState(0)
  const [showPassword, setShowPassword] = useState(false)
  const [remember, setRemember] = useState(true)
  const [loading, setLoading] = useState(false)
  const [notice, setNotice] = useState(initialNotice)
  const config = views[view] || views.login

  const submit = async (event) => {
    event.preventDefault()
    if (loading) return
    setNotice('')
    if (view === 'forgot') {
      setNotice('Password recovery is unavailable because email delivery is not configured.')
      return
    }

    const form = event.currentTarget
    const values = new FormData(form)
    const account = {
      email: String(values.get('email') || '').trim(),
      password: String(values.get('password') || ''),
    }
    setLoading(true)
    try {
      const result = view === 'signup'
        ? await registerUser({
          ...account,
          full_name: String(values.get('name') || '').trim(),
          confirm_password: String(values.get('confirm_password') || ''),
        })
        : await loginUser(account)
      form.reset()
      onAuthenticated(result)
      notify(view === 'signup' ? 'Account created.' : 'Signed in.')
    } catch (error) {
      setNotice(error.message || 'Authentication failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return <main className="premium-auth-shell">
    <section className="auth-showcase">
      <div className="auth-showcase-top"><Brand /><span className="showcase-badge"><span className="live-pip" /> LOCAL AI WORKSPACE</span></div>
      <div className="showcase-copy">
        <motion.div className="showcase-kicker" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.45 }}><Sparkles size={13} /> RETRIEVAL-AUGMENTED INTELLIGENCE</motion.div>
        <motion.h1 initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.55, delay: 0.05 }}>Your Intelligent<br /><span>Document Companion</span></motion.h1>
        <motion.p initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, delay: 0.13 }}>Meet your AI-powered document assistant.<br className="wide-break" /> Upload, explore and understand your documents intelligently.</motion.p>
      </div>

      <DocumentVisual />

      <div className="capability-heading"><span>BUILT AROUND YOUR KNOWLEDGE</span><span className="capability-live"><i /> 6 capabilities</span></div>
      <div className="capability-grid">
        {capabilities.map(({ title, description, icon: Icon, status }, index) => <motion.button
          key={title}
          className={`capability-card ${activeFeature === index ? 'capability-active' : ''}`}
          onClick={() => setActiveFeature(index)}
          whileHover={{ y: -2 }}
          whileTap={{ scale: 0.985 }}
          layout
          aria-pressed={activeFeature === index}
        >
          <span className="capability-icon"><Icon size={17} strokeWidth={1.8} /></span>
          <span className="capability-copy"><b>{title}</b><small>{description}</small></span>
          <span className="capability-state" title={status}>{activeFeature === index ? <motion.i layoutId="active-indicator" /> : null}</span>
        </motion.button>)}
      </div>
      <AnimatePresence mode="wait"><motion.div className="capability-detail" key={activeFeature} initial={{ opacity: 0, y: 4 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -3 }} transition={{ duration: 0.18 }}><span>{capabilities[activeFeature].status}</span><b>{capabilities[activeFeature].description}</b></motion.div></AnimatePresence>
      <div className="auth-showcase-foot"><span><ShieldCheck size={13} /> Source-aware answers</span><span>© 2025 Indexa AI</span></div>
    </section>

    <section className="auth-login-side">
      <motion.div className="login-glass-card" initial={{ opacity: 0, y: 18, scale: 0.985 }} animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}>
        <div className="login-card-top"><span className="login-emblem"><Sparkles size={19} /></span><span className="login-secure"><LockKeyhole size={12} /> SECURE WORKSPACE</span></div>
        <div className="login-heading"><h2>{config.title}</h2><p>{config.subtitle}</p></div>
        <form className="premium-login-form" onSubmit={submit}>
          {view === 'signup' && <label className="premium-field"><span>Your name</span><span className="field-control"><Mail size={16} /><input name="name" autoComplete="name" placeholder="Alex Rivera" required /></span></label>}
          <label className="premium-field"><span>Email address</span><span className="field-control"><Mail size={16} /><input name="email" autoComplete="email" type="email" placeholder="you@company.com" required /></span></label>
          {view !== 'forgot' && <label className="premium-field"><span>Password</span><span className="field-control"><KeyRound size={16} /><input name="password" autoComplete={view === 'signup' ? 'new-password' : 'current-password'} type={showPassword ? 'text' : 'password'} placeholder={view === 'signup' ? 'Create a password' : 'Enter your password'} minLength={view === 'signup' ? 12 : 1} maxLength={72} required /><button type="button" className="password-toggle" onClick={() => setShowPassword((visible) => !visible)} aria-label={showPassword ? 'Hide password' : 'Show password'}>{showPassword ? <EyeOff size={16} /> : <Eye size={16} />}</button></span></label>}
          {view === 'signup' && <label className="premium-field"><span>Confirm password</span><span className="field-control"><KeyRound size={16} /><input name="confirm_password" autoComplete="new-password" type={showPassword ? 'text' : 'password'} placeholder="Confirm your password" minLength={12} maxLength={72} required /></span></label>}
          {view === 'login' && <div className="login-options"><label className="remember-option"><input type="checkbox" checked={remember} onChange={(event) => setRemember(event.target.checked)} /><span className="custom-check"><Check size={11} /></span><span>Remember me</span></label><button type="button" className="premium-link" onClick={() => { setNotice(''); setView('forgot') }}>Forgot password?</button></div>}
          {notice && <div className="auth-preview-notice" role="status">{notice}</div>}
          <motion.button type="submit" className="premium-submit" whileHover={{ y: -1 }} whileTap={{ scale: 0.99 }} disabled={loading}>
            {loading ? <><LoaderCircle className="loading-icon" size={17} /> Checking preview…</> : <>{config.button}<ArrowRight size={16} /></>}
          </motion.button>
        </form>
        <div className="auth-preview-label"><span className="preview-dot" /> {view === 'forgot' ? 'Password recovery requires email delivery' : 'Secure account access'}</div>
        <div className={`auth-backend-status backend-status status-${backendStatus}`} role="status" aria-live="polite"><i />{backendStatus === 'ready' ? 'Backend connected' : backendStatus === 'checking' ? 'Checking backend connection…' : 'Backend offline · preview remains available'}</div>
        <div className="premium-auth-switch">{view === 'login' ? <>New to Indexa? <button onClick={() => { setNotice(''); setView('signup') }}>Create an account <ArrowRight size={13} /></button></> : view === 'signup' ? <>Already have an account? <button onClick={() => { setNotice(''); setView('login') }}>Sign in <ArrowRight size={13} /></button></> : <>Remembered your password? <button onClick={() => { setNotice(''); setView('login') }}>Back to sign in <ArrowRight size={13} /></button></>}</div>
        <div className="auth-privacy-note"><ShieldCheck size={14} /><span>Ollama inference is local when your backend uses a local Ollama service. API deployment determines where document requests are processed.</span></div>
      </motion.div>
      <div className="login-side-foot"><span>Thoughtful answers, grounded in your files.</span><button type="button" onClick={() => notify('Support contact is not configured in this preview.')}>Need help?</button></div>
    </section>
  </main>
}
