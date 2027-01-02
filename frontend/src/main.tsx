import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, NavLink, Route, Routes } from 'react-router-dom'
import Markdown from 'react-markdown'
import { LayoutDashboard, MessageSquare, PanelLeft } from 'lucide-react'
import './index.css'

type Source = { title: string; text: string }
type Turn = { question: string; answer: string; sources?: Source[]; at: string }

const load = (): Turn[] => { try { return JSON.parse(localStorage.getItem('iq-history') || '[]') } catch { return [] } }
const Logo = () => <Link to="/" className="text-lg font-semibold">Interview<span className="text-sec">IQ</span></Link>

function Landing() {
  return <div className="mx-auto max-w-5xl px-5">
    <nav className="flex items-center justify-between py-5"><Logo /><Link to="/assistant" className="text-mute hover:text-ink">Try the demo</Link></nav>
    <main className="grid items-center gap-10 py-16 md:grid-cols-2">
      <div>
        <h1 className="text-4xl font-semibold tracking-tight md:text-5xl">Prepare Smarter. Interview Better.</h1>
        <p className="my-6 text-mute">Ask questions about your study notes and see exactly which section each answer came from.</p>
        <Link to="/assistant" className="btn">Ask your first question</Link>
      </div>
      <figure className="rounded-2xl border border-white/10 bg-card p-5">
        <figcaption className="mb-4 text-sm text-mute">Example</figcaption>
        <p className="ml-auto w-fit rounded-xl bg-pri/20 px-4 py-2">What is encapsulation?</p>
        <p className="my-4">Keeping data and the methods that use it together in a class, and controlling access to it.</p>
        <span className="rounded-md border border-sec/40 px-2 py-1 text-sm text-sec">OOP: Encapsulation</span>
      </figure>
    </main>
    <section className="py-10">
      <h2 className="mb-4 text-2xl font-semibold">How it works</h2>
      <ol className="list-decimal space-y-2 pl-5 text-mute"><li>Your question is matched against sections of the notes by meaning.</li><li>The closest sections are given to a language model.</li><li>It answers from them and names its source.</li></ol>
    </section>
    <section className="py-10">
      <h2 className="mb-4 text-2xl font-semibold">Questions</h2>
      {[['What notes does the live demo use?', 'Short sample notes on OOP, DBMS and machine learning, or a PDF you upload.'], ['Can it be wrong?', 'Yes. Check the source shown with each answer.'], ['Where is my history kept?', 'Only in this browser.']].map(([q, a]) =>
        <details key={q} className="border-b border-white/10 py-3"><summary className="cursor-pointer">{q}</summary><p className="pt-2 text-mute">{a}</p></details>)}
    </section>
    <footer className="py-8 text-sm text-mute">Built by Atharv Indulkar. <a className="underline" href="https://github.com/Atharv-541/interview-iq">Source on GitHub</a></footer>
  </div>
}

function Shell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(true)
  return <div className="flex min-h-screen flex-col md:flex-row">
    <aside className={`bg-side p-3 md:shrink-0 ${open ? 'md:w-56' : 'md:w-16'}`}>
      <div className="flex items-center justify-between gap-3 p-2">{open && <Logo />}<button onClick={() => setOpen(!open)} aria-label="Toggle sidebar" aria-expanded={open}><PanelLeft size={18} /></button></div>
      <nav className="mt-2 flex gap-1 md:flex-col">
        {([['/dashboard', 'Dashboard', LayoutDashboard], ['/assistant', 'Study assistant', MessageSquare]] as const).map(([to, label, Icon]) =>
          <NavLink key={to} to={to} aria-label={label} className={({ isActive }) => `flex items-center gap-3 rounded-lg p-2.5 ${isActive ? 'bg-card text-ink' : 'text-mute hover:text-ink'}`}><Icon size={18} />{open && label}</NavLink>)}
      </nav>
    </aside>
    <main className="min-w-0 flex-1 p-5 md:p-10">{children}</main>
  </div>
}

function Dashboard({ turns }: { turns: Turn[] }) {
  const today = turns.filter(t => new Date(t.at).toDateString() === new Date().toDateString()).length
  return <div className="max-w-3xl">
    <h1 className="mb-6 text-2xl font-semibold">Your practice</h1>
    <dl className="mb-8 flex gap-10">{[['Questions asked', turns.length], ['Asked today', today]].map(([k, v]) => <div key={k}><dt className="text-mute">{k}</dt><dd className="text-4xl font-semibold">{v}</dd></div>)}</dl>
    {turns.length === 0 ? <p className="mb-4 text-mute">Nothing here yet. Your recent questions will appear after you ask one.</p> :
      <ul className="mb-6">{turns.slice(-5).reverse().map(t => <li key={t.at} className="border-b border-white/10 py-3">{t.question}</li>)}</ul>}
    <Link to="/assistant" className="btn">Ask a question</Link>
  </div>
}

type Doc = { id: string; name: string } | null

function Assistant({ turns, setTurns, doc, setDoc }: { turns: Turn[]; setTurns: React.Dispatch<React.SetStateAction<Turn[]>>; doc: Doc; setDoc: (d: Doc) => void }) {
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function upload(file: File) {
    setBusy(true); setError('')
    try {
      const body = new FormData()
      body.append('file', file)
      const res = await fetch('/upload', { method: 'POST', body })
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail)
      setDoc(data)
    } catch (e) { setError(e instanceof Error && e.message ? e.message : 'Upload failed. Try again.') }
    setBusy(false)
  }
  async function ask(question: string) {
    if (!question.trim() || busy) return
    setBusy(true); setError('')
    try {
      const res = await fetch('/ask?' + new URLSearchParams({ question, doc_id: doc?.id ?? '' }))
      if (res.status === 404) { setDoc(null); setError('Your PDF is no longer on the server. Upload it again.'); setBusy(false); return }
      if (!res.ok) throw new Error()
      const data = await res.json()
      setTurns(old => [...old, { question, answer: data.answer, sources: data.sources, at: new Date().toISOString() }])
      setQ('')
    } catch { setError('No answer came back. Wait a moment and try again.') }
    setBusy(false)
  }
  return <div className="mx-auto max-w-2xl">
    <h1 className="mb-6 text-2xl font-semibold">Study assistant</h1>
    <div className="mb-6 rounded-lg border border-dashed border-white/20 p-4 text-sm">
      <p className="mb-2">Answering from: <strong>{doc ? doc.name : 'sample notes'}</strong>{doc && <button className="ml-3 text-sec underline" onClick={() => setDoc(null)}>Use sample notes</button>}</p>
      <label className="block text-mute">Upload a PDF (up to 5 MB, 30 pages). Parts of it are sent to Groq, so skip private files.
        <input type="file" accept="application/pdf" disabled={busy} className="mt-2 block" onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = '' }} />
      </label>
    </div>
    {turns.length === 0 && !busy && <p className="text-mute">Try “What is encapsulation?”</p>}
    {turns.map(t => <article key={t.at} className="mb-8">
      <p className="mb-3 ml-auto w-fit rounded-xl bg-pri/20 px-4 py-2">{t.question}</p>
      <div className="md"><Markdown>{t.answer}</Markdown></div>
      {t.sources?.map((s, i) => <details key={i} className="mb-1 text-sm"><summary className="cursor-pointer text-sec">{s.title}</summary><p className="whitespace-pre-wrap py-2 text-mute">{s.text}</p></details>)}
      <button className="mt-2 text-sm text-mute hover:text-ink" onClick={() => navigator.clipboard.writeText(t.answer)}>Copy answer</button>
    </article>)}
    {busy && <div role="status" aria-label="Working" className="mb-6 h-16 animate-pulse rounded-lg bg-card" />}
    {error && <p role="alert" className="mb-3 text-red-400">{error}</p>}
    <form className="sticky bottom-0 flex gap-2 bg-bg py-3" onSubmit={e => { e.preventDefault(); ask(q) }}>
      <input value={q} onChange={e => setQ(e.target.value)} maxLength={300} aria-label="Your question" placeholder="Ask about your notes" className="min-w-0 flex-1 rounded-lg border border-white/15 bg-card px-4" />
      <button className="btn" disabled={busy || !q.trim()}>Ask</button>
    </form>
  </div>
}

function App() {
  const [turns, setTurns] = useState(load)
  const [doc, setDoc] = useState<Doc>(null)
  useEffect(() => { try { localStorage.setItem('iq-history', JSON.stringify(turns.slice(-50))) } catch { /* storage unavailable */ } }, [turns])
  return <Routes>
    <Route path="/" element={<Landing />} />
    <Route path="/dashboard" element={<Shell><Dashboard turns={turns} /></Shell>} />
    <Route path="/assistant" element={<Shell><Assistant turns={turns} setTurns={setTurns} doc={doc} setDoc={setDoc} /></Shell>} />
    <Route path="*" element={<Landing />} />
  </Routes>
}
createRoot(document.getElementById('root')!).render(<BrowserRouter><App /></BrowserRouter>)
