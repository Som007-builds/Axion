import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, ChevronLeft, ChevronRight, FileText, Pin, Upload } from 'lucide-react'
import { matches, now, type Paper } from './model'
import { indexPdf, openPdf } from './pdf'
import { original, type Upload as UploadFile } from './storage'
import type { Editor } from './workspace'
import s from './workspace.module.css'
import { Discovery } from './discovery'
import { Concepts } from './concepts'

export type Location = {
  hash?: string
  page?: number
  search?: string
  quote?: string
  discover?: boolean
}

export function Papers({ target, notes, ...editor }: Editor & { target: Location; notes: () => void }) {
  const { p, save } = editor
  const [location, setLocation] = useState(target)
  const [discover, setDiscover] = useState(!!target.discover)
  const [query, setQuery] = useState(target.search || '')
  const [status, setStatus] = useState('')
  const [issues, setIssues] = useState<string[]>([])
  const file = useRef<HTMLInputElement>(null)
  const paper = p.papers.find((item) => item.hash === location.hash)
  const hits = paper ? [] : matches(p.papers, query)
  async function add(files: File[]) {
    const known = new Set(p.papers.map((paper) => paper.hash))
    const added: Paper[] = []
    const originals: UploadFile[] = []
    const failures: string[] = []
    setIssues([])
    for (const item of files) {
      try {
        setStatus('Opening ' + item.name)
        const paper = await indexPdf(item, known, setStatus)
        known.add(paper.hash)
        added.push(paper)
        originals.push({ hash: paper.hash, file: item })
      } catch (e) {
        failures.push(item.name + ' — ' + (e instanceof Error ? e.message : 'Could not read PDF.'))
      }
    }
    if (added.length) {
      setStatus('Saving papers…')
      if (await save({ papers: [...added, ...p.papers] }, originals)) setQuery('')
    }
    setStatus('')
    setIssues(failures)
  }
  if (paper)
    return (
      <Reader {...editor} paper={paper} location={location} back={() => setLocation({})} notes={notes} />
    )
  return (
    <>
      <div className={s.row}>
        <h1>Papers</h1>
        <input
          hidden
          ref={file}
          aria-label="Import PDFs"
          type="file"
          multiple
          accept="application/pdf,.pdf"
          onChange={(e) => {
            const files = Array.from(e.currentTarget.files ?? [])
            e.currentTarget.value = ''
            if (files.length) void add(files)
          }}
        />
        <button disabled={!!status} onClick={() => file.current?.click()} className={s.primary}>
          <Upload size={16} />
          Add PDFs
        </button>
      </div>
      <div className={s.modes}>
        <button aria-pressed={!discover} onClick={() => setDiscover(false)}>
          My PDFs ({p.papers.length})
        </button>
        <button aria-pressed={discover} onClick={() => setDiscover(true)}>
          Find papers
        </button>
      </div>
      <small>Up to 30 MB and 300 pages per PDF. Files stay in this browser.</small>
      <p role="status">{status}</p>
      {issues.length > 0 && (
        <div className={s.warning} role="alert">
          {issues.map((m, i) => (
            <p key={i}>{m}</p>
          ))}
        </div>
      )}
      {discover ? (
        <Discovery {...editor} />
      ) : p.papers.length === 0 ? (
        <div className={s.empty}>
          <h2>Start with one source</h2>
          <p>{p.draft || p.plans[0].task}</p>
          <p>Open a PDF and pin the passage that helps answer your question.</p>
        </div>
      ) : (
        <>
          <input
            type="search"
            className={s.search}
            placeholder="Find words on the same page across all papers"
            aria-label="Search papers"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          {query.trim() ? (
            <>
              <p>
                {hits.length
                  ? hits.length + ' matching pages'
                  : 'No text matches. Try fewer words or inspect the original pages.'}
              </p>
              {hits.map((hit) => (
                <button
                  key={hit.paper.hash + hit.page}
                  className={s.option}
                  onClick={() => setLocation({ hash: hit.paper.hash, page: hit.page, search: query })}
                >
                  <strong>
                    {hit.paper.name} · p. {hit.page}
                  </strong>
                  {hit.snippet}
                </button>
              ))}
            </>
          ) : (
            p.papers.map((paper) => (
              <button
                key={paper.hash}
                className={s.item}
                onClick={() => setLocation({ hash: paper.hash })}
              >
                <FileText size={20} />
                <strong>{paper.name}</strong>
                <span className={s.spacer} />
                {paper.pages.length} pages · {paper.pages.filter(Boolean).length} searchable{' '}
                <ChevronRight size={17} />
              </button>
            ))
          )}
        </>
      )}
    </>
  )
}

function Reader({
  p,
  save,
  paper,
  location,
  back,
  notes,
}: Editor & { paper: Paper; location: Location; back: () => void; notes: () => void }) {
  const [page, setPage] = useState(location.page ?? 1)
  const [zoom, setZoom] = useState(1)
  const [quote, setQuote] = useState(location.quote || '')
  const [body, setBody] = useState('')
  const [saved, setSaved] = useState(false)
  const [status, setStatus] = useState('Opening page…')
  const canvas = useRef<HTMLCanvasElement>(null)
  const text = paper.pages[page - 1]
  useEffect(() => {
    let stop = false
    let pdf: Awaited<ReturnType<typeof openPdf>> | undefined
    async function render() {
      const blob = await original(p.id, paper.hash)
      if (!blob || !canvas.current) throw new Error()
      pdf = await openPdf(blob)
      if (stop) {
        await pdf.loadingTask.destroy()
        return
      }
      const sheet = await pdf.getPage(page)
      const base = sheet.getViewport({ scale: 1 })
      const viewport = sheet.getViewport({
        scale: Math.min(3, 2400 / Math.max(base.width, base.height)),
      })
      if (stop) return
      const buffer = document.createElement('canvas')
      buffer.width = Math.ceil(viewport.width)
      buffer.height = Math.ceil(viewport.height)
      await sheet.render({ canvas: buffer, viewport }).promise
      if (stop || !canvas.current) return
      const output = canvas.current
      output.width = buffer.width
      output.height = buffer.height
      output.getContext('2d')!.drawImage(buffer, 0, 0)
      setStatus('')
    }
    render().catch(() => {
      if (!stop) setStatus('Could not render this page. Verify the original PDF before citing it.')
    })
    return () => {
      stop = true
      void pdf?.loadingTask.destroy()
    }
  }, [p.id, paper.hash, page])
  function jump(n: number) {
    if (n === page || n < 1 || n > paper.pages.length) return
    if ((body || quote) && !saved && !window.confirm('Discard this unsaved pin and change page?')) return
    setPage(n)
    setQuote('')
    setBody('')
    setSaved(false)
    setStatus('Opening page…')
  }
  async function pin() {
    const note = {
      id: crypto.randomUUID(),
      date: now(),
      body: body.trim(),
      pin: { hash: paper.hash, page, quote },
    }
    if (await save({ notes: [note, ...p.notes] })) {
      setSaved(true)
      setQuote('')
      setBody('')
    }
  }
  return (
    <>
      <button className={s.link} onClick={back}>
        <ArrowLeft size={16} /> All papers
      </button>
      <div className={s.row}>
        <h2>{paper.name}</h2>
        <div className={s.actions}>
          <button
            className={s.link}
            aria-label="Previous page"
            disabled={page === 1}
            onClick={() => jump(page - 1)}
          >
            <ChevronLeft />
          </button>
          <select aria-label="Page" value={page} onChange={(e) => jump(Number(e.target.value))}>
            {paper.pages.map((_, i) => (
              <option key={i} value={i + 1}>
                {i + 1} / {paper.pages.length}
              </option>
            ))}
          </select>
          <button
            className={s.link}
            aria-label="Next page"
            disabled={page === paper.pages.length}
            onClick={() => jump(page + 1)}
          >
            <ChevronRight />
          </button>
          <button className={s.link} onClick={() => setZoom(zoom === 1 ? 1.8 : 1)}>
            {zoom === 1 ? 'Zoom in' : 'Fit page'}
          </button>
        </div>
      </div>
      <div className={s.reader}>
        <div className={s.sheet} key={page}>
          {status && <p role="status">{status}</p>}
          <canvas
            ref={canvas}
            hidden={!!status}
            aria-label={'Original PDF page ' + page}
            style={{ width: zoom * 100 + '%' }}
          />
        </div>
        <section className={s.stack}>
          <h2>Pin evidence</h2>
          <p>{p.draft || p.plans[0].question}</p>
          {text ? (
            <label>
              Select words in the extracted text
              <textarea
                key={page}
                readOnly
                value={text}
                rows={7}
                onSelect={(e) => {
                  const el = e.currentTarget
                  setQuote(text.slice(el.selectionStart, el.selectionEnd).trim())
                  setSaved(false)
                }}
              />
            </label>
          ) : (
            <p>No text on this page. Inspect the original and pin the page manually.</p>
          )}
          {quote && <blockquote>{quote}</blockquote>}
          {quote && quote.length <= 60 && (
            <details key={quote}>
              <summary>Explain selected term</summary>
              <Concepts initial={quote} />
            </details>
          )}
          <small>
            Check the original page. Tables can lose row and column labels during extraction.
          </small>
          <label>
            Your observation
            <textarea
              rows={2}
              value={body}
              onChange={(e) => {
                setBody(e.target.value)
                setSaved(false)
              }}
              placeholder="What did you check? Which conditions matter?"
            />
          </label>
          <div className={s.actions}>
            <button className={s.primary} disabled={!!status} onClick={pin}>
              <Pin size={15} /> {quote ? 'Pin passage' : 'Pin whole page'}
            </button>
            {quote && (
              <button className={s.link} onClick={() => setQuote('')}>
                Clear selection
              </button>
            )}
          </div>
          {saved && (
            <button className={s.link} onClick={notes}>
              Saved · Open notes
            </button>
          )}
        </section>
      </div>
    </>
  )
}
