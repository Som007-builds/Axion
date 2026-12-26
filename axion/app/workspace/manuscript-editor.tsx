import { useEffect, useMemo, useRef, useState } from 'react'
import { ArrowDown, ArrowUp, Download, Plus } from 'lucide-react'
import type { Editor } from './workspace'
import type { Location } from './papers'
import { downloadText } from './download'
import { now } from './model'
import { writingSources } from './writing-sources'
import {
  auditDocument,
  bibliography,
  checklist,
  checkParagraph,
  emptyReference,
  manuscriptText,
  metadataIssue,
  newDocument,
  newParagraph,
  ordered,
  sections,
  usedPapers,
  type Manuscript,
  type Paragraph,
  type Reference,
  type Section,
  type WritingSource,
} from './manuscript'
import s from './workspace.module.css'
import w from './manuscript.module.css'

type Props = Editor & {
  dirty: boolean
  setDirty: (value: boolean) => void
  active: boolean
  busy: boolean
  open: (loc: Location) => void
  experiments: () => void
  decisions: () => void
}
const modes = ['Write', 'Sources', 'Review', 'History'] as const
type Mode = (typeof modes)[number]
const guidance: Record<Section, string> = {
  Abstract: 'Summarize the question, approach, main result and its limits.',
  Introduction: 'What problem motivated the work? State the question and its scope.',
  'Related work': 'Where do the studies agree? Describe the conditions that differ.',
  Methods: 'Describe what you did and how another researcher could repeat it.',
  Results: 'Report what happened. Include negative results and unexpected observations.',
  Discussion: 'What might explain the result? Which alternatives still fit?',
  Limitations: 'Which settings, samples or assumptions limit your conclusion?',
  Conclusion: 'What can a reader take away, and what remains unresolved?',
}

function Links({
  block,
  change,
  sources,
  open,
  experiments,
}: { block: Paragraph; change: (patch: Partial<Paragraph>) => void; sources: WritingSource[] } & Pick<
  Props,
  'open' | 'experiments'
>) {
  const [filter, setFilter] = useState('')
  const toggle = (id: string) =>
    change({
      narrative: false,
      links: block.links.includes(id) ? block.links.filter((k) => k !== id) : [...block.links, id],
    })
  const options = sources.filter(
    (item) =>
      block.links.includes(item.key) ||
      [item.kind, item.label, item.proof, ...item.passages.map((q) => q.quote)]
        .join(' ')
        .toLowerCase()
        .includes(filter.toLowerCase()),
  )
  return (
    <aside className={w.evidence}>
      <div className={s.row}>
        <h2>Evidence</h2>
        <small>{block.links.length} linked</small>
      </div>
      <p>
        Link only what supports this paragraph. A linked experiment adds its planned result to the paper.
      </p>
      {!!sources.length && (
        <input
          aria-label="Filter writing evidence"
          type="search"
          placeholder="Find a passage or result"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      )}
      {block.links
        .filter((id) => !sources.some((source) => source.key === id))
        .map((id) => (
          <button key={id} className={s.link} onClick={() => toggle(id)}>
            Remove outdated {id.split('/')[0]} link
          </button>
        ))}
      {!sources.length && (
        <p>Pin a passage in Papers or complete a paired experiment to link evidence.</p>
      )}
      {!!sources.length && !options.length && <p>No matching sources.</p>}
      {options.map((source) => {
        const linked = block.links.includes(source.key)
        return (
          <article key={source.key}>
            <small>
              {source.kind}
              {source.missed ? ' · Threshold missed' : ''}
              {source.stale ? ' · Evidence changed' : ''}
            </small>
            <label className={s.check}>
              <input type="checkbox" checked={linked} onChange={() => toggle(source.key)} />
              <span>{source.label}</span>
            </label>
            {source.proof && <p>{source.proof}</p>}
            {source.insertion && !source.stale && (
              <button
                className={s.link}
                onClick={() =>
                  change({
                    text: [block.text.trim(), source.insertion].filter(Boolean).join(' '),
                    links: linked ? block.links : [...block.links, source.key],
                    narrative: false,
                  })
                }
              >
                {source.kind === 'Experiment' ? 'Insert planned result' : 'Insert my synthesis'}
              </button>
            )}
            {source.kind === 'Experiment' && (
              <button className={s.link} onClick={experiments}>
                Open experiments
              </button>
            )}
            {source.passages.map((pin) => (
              <div key={pin.id}>
                <blockquote>
                  {pin.quote || 'Whole page. Inspect the original before citing it.'}
                </blockquote>
                <button className={s.link} onClick={() => open(pin)}>
                  {source.kind === 'Passage' ? 'Open PDF' : pin.name} · p. {pin.page}
                </button>
              </div>
            ))}
          </article>
        )
      })}
    </aside>
  )
}

function ReferenceEditor({
  doc,
  sources,
  change,
  open,
  focus,
}: {
  doc: Manuscript
  sources: WritingSource[]
  change: (doc: Manuscript) => void
  focus?: string
} & Pick<Props, 'open'>) {
  const papers = usedPapers(doc, sources)
  const [hash, setHash] = useState(focus)
  const paper = papers.find((p) => p.hash === hash) ?? papers[0]
  if (!paper)
    return (
      <p>
        Link a pinned passage, comparison or synthesis to a written paragraph to build the bibliography.
      </p>
    )
  const ref = doc.references[paper.hash] ?? emptyReference
  const issue = metadataIssue(ref)
  function update(patch: Partial<Reference>) {
    change({
      ...doc,
      references: { ...doc.references, [paper.hash]: { ...ref, confirmed: false, ...patch } },
    })
  }
  return (
    <div className={s.columns}>
      <div className={s.stack}>
        <h2>Cited papers</h2>
        {papers.map((p) => (
          <button
            className={s.option}
            key={p.hash}
            aria-pressed={paper.hash === p.hash}
            onClick={() => setHash(p.hash)}
          >
            <strong>{p.name}</strong>
            <small>{metadataIssue(doc.references[p.hash]) ? 'Check reference' : 'Author checked'}</small>
          </button>
        ))}
      </div>
      <section className={s.stack}>
        <h2>Reference details</h2>
        <button className={s.link} onClick={() => open({ ...paper, page: 1, quote: '' })}>
          Inspect first page
        </button>
        <label>
          Paper title
          <input value={ref.title} onChange={(e) => update({ title: e.target.value })} />
        </label>
        <label>
          Paper authors
          <input
            placeholder="Surname, Given and Surname, Given"
            value={ref.authors}
            onChange={(e) => update({ authors: e.target.value })}
          />
        </label>
        <label>
          Publication year
          <input
            inputMode="numeric"
            maxLength={4}
            value={ref.year}
            onChange={(e) => update({ year: e.target.value })}
          />
        </label>
        <label>
          DOI (optional)
          <input
            value={ref.doi}
            placeholder="10.1234/example"
            onChange={(e) => update({ doi: e.target.value })}
          />
        </label>
        <small>DOI format is checked locally. No publisher lookup is performed.</small>
        <label className={s.check}>
          <input
            type="checkbox"
            disabled={!!metadataIssue({ ...ref, confirmed: true })}
            checked={ref.confirmed}
            onChange={(e) => update({ confirmed: e.target.checked })}
          />
          I checked these details against the paper
        </label>
        {issue && <small>{issue}</small>}
      </section>
    </div>
  )
}

export function ManuscriptEditor(props: Props) {
  const { p, active, busy, save, open, experiments, decisions } = props
  const versions = p.manuscripts ?? []
  const [doc, setDoc] = useState<Manuscript>(
    () => p.writing ?? versions[0]?.document ?? newDocument(p.topic, p.draft),
  )
  const [mode, setMode] = useState<Mode>('Write')
  const [section, setSection] = useState<Section>(() => doc.paragraphs[0]?.section ?? 'Introduction')
  const [selected, select] = useState('')
  const [focus, focusRef] = useState<string>()
  const [note, setNote] = useState('')
  const { dirty, setDirty } = props
  const [failed, setFailed] = useState(false)
  const revision = useRef(0)
  const sources = useMemo(() => (active ? writingSources(p) : []), [active, p])
  function change(next: Manuscript, keepChecks = false) {
    setDoc(keepChecks ? next : { ...next, checks: [] })
    revision.current++
    setDirty(true)
    setFailed(false)
  }
  useEffect(() => {
    if (!dirty || busy || failed) return
    const sequence = revision.current
    const timer = setTimeout(async () => {
      const ok = await save({ writing: doc })
      if (sequence === revision.current) {
        if (ok) setDirty(false)
        else setFailed(true)
      }
    }, 850)
    return () => clearTimeout(timer)
  }, [busy, dirty, doc, failed, save, setDirty])
  useEffect(() => {
    if (!dirty) return
    const warn = (e: BeforeUnloadEvent) => {
      e.preventDefault()
      e.returnValue = true
    }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])
  async function snapshot() {
    const sequence = revision.current
    const ok = await save({
      writing: doc,
      manuscripts: [
        { date: now(), note: note.trim(), document: doc, markdown: manuscript, bib },
        ...versions,
      ],
    })
    if (ok && sequence === revision.current) {
      setNote('')
      setDirty(false)
      setFailed(false)
    }
  }
  if (!active) return null
  const blocks = doc.paragraphs.filter((b) => b.section === section)
  const block = blocks.find((b) => b.id === selected) ?? blocks[0]
  const issues = auditDocument(doc, sources)
  const checks = checklist.filter((check) => !doc.checks.includes(check))
  const words = ordered(doc).reduce((n, b) => n + b.text.trim().split(/\s+/).length, 0)
  function tab(next: Mode) {
    setMode(next)
    document.getElementById('workspace')?.scrollTo(0, 0)
  }
  function patch(target: Paragraph, values: Partial<Paragraph>) {
    change({
      ...doc,
      paragraphs: doc.paragraphs.map((b) =>
        b.id === target.id
          ? {
              ...b,
              checked: false,
              ...(values.text !== undefined ? { narrative: false } : {}),
              ...values,
            }
          : b,
      ),
    })
  }
  function add(which: Section) {
    const b = newParagraph(which)
    select(b.id)
    change({ ...doc, paragraphs: [...doc.paragraphs, b] })
  }
  function choose(which: Section) {
    setSection(which)
    select('')
    if (!doc.paragraphs.some((b) => b.section === which)) add(which)
  }
  function move(target: Paragraph, by: number) {
    const paragraphs = [...doc.paragraphs]
    const a = paragraphs.indexOf(target),
      b = paragraphs.indexOf(blocks[blocks.indexOf(target) + by])
    if (b < 0) return
    paragraphs[a] = doc.paragraphs[b]
    paragraphs[b] = target
    change({ ...doc, paragraphs })
  }
  const manuscript = manuscriptText(doc, sources)
  const bib = bibliography(doc, sources)
  return (
    <>
      <div className={s.row}>
        <h1>Manuscript</h1>
        <div className={s.actions}>
          <small role="status">
            {words} words · {failed ? 'Save failed' : dirty ? 'Saving draft…' : 'Local draft'}
          </small>
          <button className={s.primary} disabled={busy || !words} onClick={() => void snapshot()}>
            Save version
          </button>
        </div>
      </div>
      <div className={s.modes}>
        {modes.map((m) => (
          <button key={m} aria-pressed={mode === m} onClick={() => tab(m)}>
            {m === 'Write' ? 'Editor' : m}
            {m === 'Review' ? ' (' + (issues.length + checks.length) + ')' : ''}
          </button>
        ))}
      </div>
      {mode === 'Write' && (
        <>
          <input
            className={w.title}
            aria-label="Manuscript title"
            placeholder="Working title"
            value={doc.title}
            onChange={(e) => change({ ...doc, title: e.target.value })}
          />
          <div className={w.layout}>
            <div className={s.stack}>
              <label>
                Section
                <select value={section} onChange={(e) => choose(e.target.value as Section)}>
                  {sections.map((name) => (
                    <option key={name} value={name}>
                      {name} · {doc.paragraphs.filter((b) => b.section === name && b.text.trim()).length}
                    </option>
                  ))}
                </select>
              </label>
              <p>{guidance[section]}</p>
              {blocks.map((b, i) => {
                const problems = checkParagraph(b, sources)
                return (
                  <div className={w.block} key={b.id} data-current={b === block}>
                    <div className={s.row}>
                      <button className={s.link} aria-pressed={b === block} onClick={() => select(b.id)}>
                        Paragraph {i + 1} · {b.links.length} linked
                      </button>
                      {blocks.length > 1 && (
                        <div className={s.actions}>
                          <button
                            aria-label="Move paragraph up"
                            disabled={!i}
                            onClick={() => move(b, -1)}
                          >
                            <ArrowUp size={16} />
                          </button>
                          <button
                            aria-label="Move paragraph down"
                            disabled={i === blocks.length - 1}
                            onClick={() => move(b, 1)}
                          >
                            <ArrowDown size={16} />
                          </button>
                          <button
                            className={s.link}
                            onClick={() => {
                              if (
                                !b.text ||
                                window.confirm(
                                  'Remove this paragraph from the draft? Saved versions stay intact.',
                                )
                              )
                                change({ ...doc, paragraphs: doc.paragraphs.filter((t) => t !== b) })
                            }}
                          >
                            Remove
                          </button>
                        </div>
                      )}
                    </div>
                    <textarea
                      aria-label={section + ' paragraph ' + (i + 1)}
                      rows={Math.max(4, Math.min(16, Math.ceil(b.text.length / 54) + 2))}
                      value={b.text}
                      onFocus={() => select(b.id)}
                      onChange={(e) => patch(b, { text: e.target.value })}
                      placeholder="Write one claim or connected argument here."
                    />
                    {b === block && (
                      <>
                        {b.links.length === 0 ? (
                          <label className={s.check}>
                            <input
                              type="checkbox"
                              checked={b.narrative}
                              onChange={(e) => patch(b, { narrative: e.target.checked })}
                            />
                            Context or original reasoning without a factual claim
                          </label>
                        ) : (
                          <label className={s.check}>
                            <input
                              type="checkbox"
                              disabled={
                                !b.text.trim() ||
                                checkParagraph({ ...b, checked: true }, sources).length > 0
                              }
                              checked={b.checked}
                              onChange={(e) => patch(b, { checked: e.target.checked })}
                            />
                            I checked that the evidence supports this wording
                          </label>
                        )}
                      </>
                    )}
                    {problems.map((problem) => (
                      <small key={problem}>{problem}</small>
                    ))}
                  </div>
                )
              })}
              <button className={s.link} onClick={() => add(section)}>
                <Plus size={16} /> Add paragraph
              </button>
            </div>
            {block && (
              <Links
                block={block}
                change={(values) => patch(block, values)}
                {...{ sources, open, experiments }}
              />
            )}
          </div>
        </>
      )}
      {mode === 'Sources' && <ReferenceEditor {...{ doc, sources, change, open, focus }} />}
      {mode === 'Review' && (
        <div className={s.columns}>
          <div className={s.stack}>
            <h2>Before submission</h2>
            <label>
              Manuscript authors
              <input value={doc.authors} onChange={(e) => change({ ...doc, authors: e.target.value })} />
            </label>
            <label>
              Target venue
              <input value={doc.venue} onChange={(e) => change({ ...doc, venue: e.target.value })} />
            </label>
            <p>
              Local checks cover source links, literal quotations, percentages and planned results. Check
              meaning, context and citation style yourself.
            </p>
            {issues.map(({ message, paragraph, reference }, i) => {
              const b = doc.paragraphs.find((b) => b.id === paragraph)
              if (!b && !reference) return <p key={i}>{message}</p>
              return (
                <button
                  className={s.option}
                  key={i}
                  onClick={() => {
                    if (b) {
                      setSection(b.section)
                      select(b.id)
                      tab('Write')
                    } else {
                      focusRef(reference)
                      tab('Sources')
                    }
                  }}
                >
                  {b ? b.section + ' · ' : ''}
                  {message}
                </button>
              )
            })}
            <h2>Author checklist</h2>
            <small>Editing the manuscript resets these checks.</small>
            {checklist.map((item) => (
              <label className={s.check} key={item}>
                <input
                  type="checkbox"
                  checked={doc.checks.includes(item)}
                  onChange={() =>
                    change(
                      {
                        ...doc,
                        checks: doc.checks.includes(item)
                          ? doc.checks.filter((c) => c !== item)
                          : [...doc.checks, item],
                      },
                      true,
                    )
                  }
                />
                {item}
              </label>
            ))}
          </div>
          <section className={s.stack}>
            <h2>Export preview</h2>
            <small>
              {issues.length + checks.length
                ? 'Draft · open checks remain'
                : 'Local checklist complete · review before submitting'}
            </small>
            <div className={w.preview}>{manuscript}</div>
            <button
              className={s.primary}
              disabled={!words}
              onClick={() => downloadText('axion-manuscript.md', manuscript)}
            >
              <Download size={16} /> Download Markdown
            </button>
            {bib && (
              <>
                <details>
                  <summary>Preview BibTeX</summary>
                  <div className={w.preview}>{bib}</div>
                </details>
                <button className={s.link} onClick={() => downloadText('axion-references.bib', bib)}>
                  <Download size={16} /> Download BibTeX
                </button>
              </>
            )}
            <button
              className={s.link}
              onClick={() =>
                downloadText(
                  'axion-submission-checklist.txt',
                  [
                    doc.title,
                    doc.venue,
                    ...issues.map((i) => '[ ] ' + i.message),
                    ...checklist.map((c) => (doc.checks.includes(c) ? '[x] ' : '[ ] ') + c),
                  ].join('\n'),
                )
              }
            >
              Download checklist
            </button>
            <button className={s.link} onClick={decisions}>
              Open supervisor brief
            </button>
          </section>
        </div>
      )}
      {mode === 'History' && (
        <div className={s.stack}>
          <h2>Saved versions</h2>
          <p>
            The draft saves in this browser. Save a named version before a major change. Restoring a
            version replaces the draft and preserves earlier versions.
          </p>
          <label>
            Private revision note
            <input
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="What changed or what assistance did you use?"
            />
          </label>
          {versions.map((v, i) => (
            <article key={v.date}>
              <small>
                Version {versions.length - i} · {new Date(v.date).toLocaleString()}
              </small>
              <h3>{v.document.title}</h3>
              <p>{v.note}</p>
              <details>
                <summary>Read version</summary>
                <div className={w.preview}>{v.markdown}</div>
              </details>
              <button
                className={s.link}
                onClick={() => {
                  if (window.confirm('Replace the current draft with this version?')) {
                    change(v.document)
                    setSection(v.document.paragraphs[0].section)
                    select('')
                    tab('Write')
                  }
                }}
              >
                Restore version {versions.length - i}
              </button>
            </article>
          ))}
          {!!versions.length && (
            <button
              className={s.link}
              onClick={() =>
                downloadText('axion-private-revisions.json', JSON.stringify(versions, null, 2))
              }
            >
              Download private history
            </button>
          )}
        </div>
      )}
    </>
  )
}
