import { useEffect, useState } from 'react'
import { ExternalLink, Search } from 'lucide-react'
import type { Editor } from './workspace'
import { now, shortlist, type Citation, type LiteratureSearch, type Screening } from './model'
import s from './workspace.module.css'

type Result = {
  DOI?: unknown
  title?: unknown
  'container-title'?: unknown
  published?: { 'date-parts'?: number[][] }
}

function first(value: unknown) {
  return Array.isArray(value) && typeof value[0] === 'string' ? value[0].trim() : ''
}

async function search(query: string, signal: AbortSignal) {
  const endpoint = new URL('https://api.crossref.org/works')
  endpoint.searchParams.set('query.bibliographic', query)
  endpoint.searchParams.set('select', 'DOI,title,published,container-title')
  endpoint.searchParams.set('rows', '5')
  const response = await fetch(endpoint, {
    signal,
    credentials: 'omit',
    referrerPolicy: 'no-referrer',
    cache: 'no-store',
    redirect: 'error',
  })
  if (!response.ok) throw new Error('Search unavailable')
  const data = await response.json()
  const items: Result[] = data?.message?.items
  if (!Array.isArray(items)) throw new Error('Invalid results')
  const records = new Map<string, Citation>()
  for (const item of items) {
    const doi = typeof item?.DOI === 'string' ? item.DOI.trim().toLowerCase() : ''
    const title = first(item?.title)
    if (!title || !/^10\.\d{4,9}\/\S+$/.test(doi)) continue
    const year = item.published?.['date-parts']?.[0]?.[0]
    records.set(doi, {
      title,
      doi,
      publication: first(item['container-title']),
      year: typeof year === 'number' ? year : undefined,
    })
  }
  return [...records.values()]
}

function Reference({ item }: { item: Citation }) {
  return (
    <>
      <strong>{item.title}</strong>
      <small>{[item.publication, item.year].filter(Boolean).join(' · ')}</small>
      <a
        className={s.link}
        target="_blank"
        rel="noreferrer"
        href={'https://doi.org/' + item.doi.split('/').map(encodeURIComponent).join('/')}
      >
        {item.doi} <ExternalLink size={14} />
      </a>
    </>
  )
}

function Review({
  item,
  record,
  p,
  save,
  disabled,
}: Editor & { item: Citation; record: LiteratureSearch; disabled: boolean }) {
  const history = (p.screening ?? []).filter((r) => r.doi === item.doi)
  const current = history[0]
  const [reason, setReason] = useState('')
  async function decide(choice: Screening['choice']) {
    const next = { date: now(), search: record.id, doi: item.doi, choice, reason: reason.trim() }
    if (await save({ screening: [next, ...(p.screening ?? [])] })) setReason('')
  }
  return (
    <article>
      <Reference item={item} />
      {current && (
        <p>
          {current.choice} · {current.reason}
        </p>
      )}
      <details key={current?.date}>
        <summary>{current ? 'Reconsider' : 'Keep or exclude'}</summary>
        <label>
          Reason for this choice
          <textarea
            rows={2}
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            placeholder="How does this paper fit your question?"
          />
        </label>
        <div className={s.actions}>
          {(['Keep', 'Exclude'] as const).map((choice) => (
            <button
              className={s.link}
              key={choice}
              disabled={disabled || !reason.trim()}
              onClick={() => decide(choice)}
            >
              {choice}
            </button>
          ))}
        </div>
        {history.slice(1).map((r) => (
          <small key={r.date}>
            {r.date.slice(0, 10)} · {r.choice} · {r.reason}
          </small>
        ))}
      </details>
    </article>
  )
}

export function Discovery({ p, save }: Editor) {
  const [query, setQuery] = useState('')
  const [selected, setSelected] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(false)
  const [request, setRequest] = useState<AbortController>()
  useEffect(() => () => request?.abort(), [request])
  const searches = p.searches ?? []
  const current = searches.find((r) => r.id === selected) ?? searches[0]
  const kept = shortlist(p)
  async function run() {
    const terms = query.trim()
    if (!terms || loading) return
    const controller = new AbortController()
    setRequest(controller)
    setLoading(true)
    setError(false)
    const timer = window.setTimeout(() => controller.abort(), 15000)
    try {
      const results = await search(terms, controller.signal)
      if (controller.signal.aborted) return
      const record: LiteratureSearch = {
        id: crypto.randomUUID(),
        query: terms,
        question: p.plans[0].question,
        date: now(),
        source: 'Crossref',
        results,
      }
      if (await save({ searches: [record, ...searches] })) setSelected(record.id)
    } catch {
      setError(true)
    } finally {
      clearTimeout(timer)
      setLoading(false)
    }
  }
  return (
    <div className={s.columns}>
      <section>
        <form
          className={s.stack}
          onSubmit={(e) => {
            e.preventDefault()
            void run()
          }}
        >
          <h2>Find a starting paper</h2>
          <label>
            Public search terms
            <input
              value={query}
              maxLength={250}
              required
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Topic + method + outcome"
            />
          </label>
          <small>
            Search sends these terms to Crossref. Leave out unpublished claims and personal details. Your
            files and notes stay here.
          </small>
          {p.plans[0].roadmap && (
            <details>
              <summary>Build search terms from my plan</summary>
              <p>Choose public terms to add. Review the search box before sending.</p>
              <div className={s.actions}>
                {Array.from(
                  new Set(
                    [
                      p.plans[0].roadmap.scope.focus,
                      p.plans[0].roadmap.scope.outcome,
                      p.plans[0].roadmap.scope.population,
                      p.plans[0].roadmap.scope.comparison,
                    ].filter(Boolean),
                  ),
                ).map((term) => (
                  <button
                    key={term}
                    className={s.link}
                    type="button"
                    disabled={query.includes(term) || (query + ' ' + term).trim().length > 250}
                    onClick={() => setQuery((query + ' ' + term).trim())}
                  >
                    {term}
                  </button>
                ))}
              </div>
            </details>
          )}
          <button className={s.primary} disabled={!query.trim() || loading}>
            <Search size={16} />
            {loading ? 'Searching…' : 'Search Crossref'}
          </button>
        </form>
        {error && (
          <p role="alert">
            Search failed. Check your connection or try later. Saved searches remain available.
          </p>
        )}
        {current && (
          <div>
            <p role="status">
              “{current.query}” · {current.results.length} usable records from the first five Crossref
              results
            </p>
            {!current.results.length && (
              <p>Try broader terms. An empty search cannot establish novelty.</p>
            )}
            {current.results.map((item) => (
              <Review
                key={current.id + item.doi}
                item={item}
                p={p}
                save={save}
                record={current}
                disabled={loading}
              />
            ))}
          </div>
        )}
      </section>
      <section>
        <h2>Reading list ({kept.length})</h2>
        <p>{p.plans[0].question}</p>
        <small>
          Open the DOI to check the original. Add the PDF separately to pin evidence. A title alone
          cannot support a claim.
        </small>
        {kept.map((item) => (
          <article key={item.doi}>
            <Reference item={item} />
          </article>
        ))}
        <div className={s.empty}>
          <h2>Search history</h2>
          {!searches.length && (
            <p>
              Try the terms authors use for your topic. Broaden a narrow search by removing one term.
            </p>
          )}
          {searches.map((record) => (
            <button
              key={record.id}
              className={s.option}
              aria-pressed={current?.id === record.id}
              onClick={() => {
                setSelected(record.id)
                setQuery(record.query)
              }}
            >
              <strong>{record.query}</strong>
              <small>
                {record.source} · {new Date(record.date).toLocaleString()} · {record.results.length}{' '}
                records
              </small>
              {record.question}
            </button>
          ))}
        </div>
      </section>
    </div>
  )
}
