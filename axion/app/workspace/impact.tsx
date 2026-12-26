import { useState } from 'react'
import { ArrowRight } from 'lucide-react'
import {
  compareSampleCounts,
  observationChanges,
  pinLabel,
  pins,
  type ComparisonDraft,
  type Comparison,
  type pendingReviews,
} from './evidence'
import { now, type Project } from './model'
import type { Editor } from './workspace'
import type { Location } from './papers'
import s from './workspace.module.css'
import c from './canvas.module.css'

const example = [
  '82% accuracy with one sample per question.',
  '89% accuracy with forty samples per question.',
]
export function SampleCheck() {
  const [quotes, setQuotes] = useState(example)
  const [checked, setChecked] = useState(false)
  const [custom, setCustom] = useState(false)
  const counts = compareSampleCounts(quotes[0], quotes[1])
  return (
    <aside className={s.sample}>
      <div className={s.stack}>
        <small>
          {custom ? 'Local check · Excerpts are not saved' : 'Interactive example · Simulated results'}
        </small>
        <h2>{custom ? 'Are the sample counts comparable?' : 'Did the method really improve?'}</h2>
        {!custom && !checked && (
          <p>Your draft says “Accuracy rose seven percentage points at the same sampling budget.”</p>
        )}
        {quotes.map((quote, index) => {
          const label = index === 0 ? 'Paper A' : 'Paper B'
          const count = index === 0 ? counts?.left : counts?.right
          const where = count ? quote.indexOf(count.literal) : -1
          return custom && !checked ? (
            <label key={label}>
              {label}
              <textarea
                rows={2}
                maxLength={900}
                placeholder="Paste a passage that reports a sample count"
                value={quote}
                onChange={(e) => setQuotes(quotes.map((q, i) => (i === index ? e.target.value : q)))}
              />
            </label>
          ) : (
            <div key={label} className={c.excerpt}>
              <small>{label}</small>
              {checked && count && where >= 0 ? (
                <>
                  {quote.slice(0, where)}
                  <mark>{count.literal}</mark>
                  {quote.slice(where + count.literal.length)}
                </>
              ) : (
                quote
              )}
              {checked && !custom && (
                <div className={c.ticks} aria-hidden="true">
                  {Array.from({ length: 40 }, (_, i) => (
                    <span key={i} data-filled={index === 1 || i === 0} />
                  ))}
                </div>
              )}
            </div>
          )
        })}
        {checked && (
          <div className={s.guidance} role="status">
            <h2>
              {!counts
                ? 'Sample counts unclear'
                : counts.differs
                  ? 'Different sample counts'
                  : 'Matching sample counts'}
            </h2>
            <p>
              {!counts
                ? 'Check the original methods. This check needs one explicit sample count in each passage.'
                : !custom
                  ? 'Keep the seven-point difference. Drop “at the same sampling budget.” Test both methods at one sample per question.'
                  : counts.differs
                    ? 'Check what each paper sampled and whether the unit is the same. Different counts alone cannot establish a method effect.'
                    : 'Check the unit, dataset and evaluation procedure before comparing results.'}
            </p>
          </div>
        )}
        <div className={s.actions}>
          <button
            className={s.primary}
            disabled={quotes.some((q) => !q.trim())}
            onClick={() => setChecked(!checked)}
          >
            {checked
              ? custom
                ? 'Edit excerpts'
                : 'Try again'
              : custom
                ? 'Check sample counts'
                : 'Check the claim'}
          </button>
          <button
            className={s.link}
            onClick={() => {
              setCustom(!custom)
              setQuotes(custom ? example : ['', ''])
              setChecked(false)
            }}
          >
            {custom ? 'Show example' : 'Try my excerpts'}
          </button>
        </div>
        <a className={s.link} href="/demo" target="_blank" rel="noreferrer">
          Open worked example <ArrowRight size={16} />
        </a>
      </div>
    </aside>
  )
}

export function ChangeList({
  p,
  before,
  after,
  open,
}: {
  p: Project
  before: Comparison
  after: ComparisonDraft
  open?: (page: Location) => void
}) {
  const changes = observationChanges(before, after)
  return (
    <div className={c.changes}>
      {before.sources.map((source) => {
        const rows = changes.filter((r) => r.pin === source.pin)
        const note = pins(p).find((n) => n.id === source.pin)
        if (!rows.length || !note) return null
        return (
          <div key={source.pin}>
            {open ? (
              <button type="button" className={s.link} onClick={() => open(note.pin)}>
                {pinLabel(p, note)}
              </button>
            ) : (
              <small>{pinLabel(p, note)}</small>
            )}
            {rows.map((r) => (
              <div key={r.field} className={c.delta}>
                <span>{r.field}</span>
                <del>{r.from}</del>
                <span>→</span>
                <b>{r.to}</b>
              </div>
            ))}
          </div>
        )
      })}
      {before.interpretation !== after.interpretation && (
        <p>
          {before.interpretation} → <b>{after.interpretation}</b>
        </p>
      )}
      {before.reason.trim() !== after.reason.trim() && (
        <p>
          Reason · <del>{before.reason}</del> → {after.reason}
        </p>
      )}
      {before.target !== after.target && <p>The linked research focus changed.</p>}
    </div>
  )
}

export function DecisionCheck({
  p,
  save,
  review,
  open,
}: Editor & {
  review: ReturnType<typeof pendingReviews>[number]
  open: (page: Location) => void
}) {
  const [reason, setReason] = useState('')
  const { decision, corrections } = review
  async function confirm() {
    if (!reason.trim()) return
    const confirmation = {
      date: now(),
      decision: decision.id,
      corrections: corrections.map((item) => item.id),
      reason: reason.trim(),
    }
    await save({ confirmations: [confirmation, ...(p.confirmations ?? [])] })
  }
  return (
    <section className={s.guidance}>
      <h2>Review before sharing</h2>
      {corrections.map((item) => {
        const old = p.comparisons?.find((c) => c.id === item.previous)
        return (
          old && (
            <div key={item.id}>
              <small>Comparison corrected · {new Date(item.date).toLocaleString()}</small>
              <ChangeList p={p} before={old} after={item} open={open} />
            </div>
          )
        )
      })}
      <p>Would you still defend this decision? Keep it with a reason or use Revisit decision below.</p>
      <label>
        Why it still holds (private)
        <textarea rows={2} value={reason} onChange={(e) => setReason(e.target.value)} />
      </label>
      <button className={s.link} disabled={!reason.trim()} onClick={() => void confirm()}>
        Keep after review
      </button>
    </section>
  )
}
