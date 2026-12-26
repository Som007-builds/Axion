import { useState } from 'react'
import { downloadText } from './download'
import { pendingReviews } from './evidence'
import { DecisionCheck } from './impact'
import { ArrowRight, Download } from 'lucide-react'
import { brief, decisionHeads, now, type Decision, type Note, type Project } from './model'
import type { Editor } from './workspace'
import type { Location } from './papers'
import s from './workspace.module.css'

type Open = { open: (loc: Location) => void }
function Source({ note, p, open }: Open & { note: Note; p: Project }) {
  const pin = note.pin
  if (!pin) return null
  const paper = p.papers.find((item) => item.hash === pin.hash)
  return (
    <>
      <button className={s.link} onClick={() => open(pin)}>
        {paper?.name} · p. {pin.page} <ArrowRight size={14} />
      </button>
      {pin.quote ? <blockquote>{pin.quote}</blockquote> : <small>Whole page · check manually</small>}
    </>
  )
}

export function Notes({ p, save, open, decide }: Editor & Open & { decide: () => void }) {
  const [body, setBody] = useState('')
  return (
    <>
      <h1>Notes</h1>
      <div className={s.columns}>
        <section>
          <h2>Notebook</h2>
          {p.notes.length === 0 && <p>Your observations and pinned pages will appear here.</p>}
          {p.notes.map((n) => (
            <article key={n.id}>
              <small>{new Date(n.date).toLocaleString()}</small>
              <Source note={n} p={p} open={open} />
              <p>{n.body}</p>
            </article>
          ))}
        </section>
        <section className={s.stack}>
          <label>
            New observation
            <textarea
              rows={4}
              value={body}
              onChange={(e) => setBody(e.target.value)}
              placeholder="What changed your thinking?"
            />
          </label>
          <button
            className={s.primary}
            disabled={!body.trim()}
            onClick={async () => {
              if (
                await save({
                  notes: [{ id: crypto.randomUUID(), body: body.trim(), date: now() }, ...p.notes],
                })
              )
                setBody('')
            }}
          >
            Save note
          </button>
          <small>
            Private observations stay out of the supervisor brief. You choose which pinned sources to
            cite.
          </small>
          <button className={s.link} onClick={decide}>
            Record a decision <ArrowRight size={15} />
          </button>
        </section>
      </div>
    </>
  )
}

function RecordView({ p, entry, open }: Open & { p: Project; entry: Decision }) {
  return (
    <article>
      <small>
        {new Date(entry.date).toLocaleString()} · {entry.outcome}
      </small>
      <strong>{entry.claim}</strong>
      {entry.wording && <p>Revised to “{entry.wording}”</p>}
      <p>{entry.reason}</p>
      <p>Reopen when — {entry.reopen}</p>
      {p.confirmations
        ?.filter((review) => review.decision === entry.id)
        .map((review) => (
          <details key={review.date}>
            <summary>Kept after review · {new Date(review.date).toLocaleString()}</summary>
            <p>Private reason · {review.reason}</p>
          </details>
        ))}
      {p.notes
        .filter((n) => entry.sources.includes(n.id))
        .map((note) => (
          <Source key={note.id} note={note} p={p} open={open} />
        ))}
    </article>
  )
}

function DecisionForm({
  p,
  save,
  previous,
  reset,
}: Editor & { previous?: Decision; reset: () => void }) {
  const [claim, setClaim] = useState(
    previous?.wording || previous?.claim || (!p.decisions.length ? p.draft : ''),
  )
  const [outcome, setOutcome] = useState<Decision['outcome']>('Unresolved')
  const [wording, setWording] = useState('')
  const [reason, setReason] = useState('')
  const [reopen, setReopen] = useState('')
  const [sources, setSources] = useState<string[]>(previous?.sources ?? [])
  const revise = outcome === 'Revise'
  const valid =
    claim.trim() &&
    reason.trim() &&
    reopen.trim() &&
    (!revise || (wording.trim() && wording.trim() !== claim.trim()))
  return (
    <form
      className={s.stack}
      onSubmit={async (e) => {
        e.preventDefault()
        if (!valid) return
        const d = {
          id: crypto.randomUUID(),
          previous: previous?.id,
          date: now(),
          claim: claim.trim(),
          outcome,
          wording: revise ? wording.trim() : '',
          reason: reason.trim(),
          reopen: reopen.trim(),
          sources,
        }
        if (await save({ decisions: [d, ...p.decisions] })) reset()
      }}
    >
      <h2>{previous ? 'Revisit decision' : 'New decision'}</h2>
      <label>
        Claim or proposal
        <textarea rows={2} value={claim} required onChange={(e) => setClaim(e.target.value)} />
      </label>
      <label>
        My decision
        <select value={outcome} onChange={(e) => setOutcome(e.target.value as Decision['outcome'])}>
          {['Keep', 'Revise', 'Remove', 'Unresolved'].map((v) => (
            <option key={v}>{v}</option>
          ))}
        </select>
      </label>
      {revise && (
        <label>
          Revised wording
          <textarea required value={wording} onChange={(e) => setWording(e.target.value)} />
        </label>
      )}
      <fieldset>
        <legend>Supporting notes and evidence</legend>
        {!p.notes.length && <small>Pin a source in Papers or write a note to link it here.</small>}
        {p.notes.map((n) => (
          <label key={n.id} className={s.check}>
            <input
              type="checkbox"
              checked={sources.includes(n.id)}
              onChange={(e) =>
                setSources(e.target.checked ? [...sources, n.id] : sources.filter((id) => id !== n.id))
              }
            />
            <span>
              {n.pin
                ? p.papers.find((paper) => paper.hash === n.pin?.hash)?.name + ' · p. ' + n.pin.page
                : 'Private note'}
              <small>{n.body || n.pin?.quote || 'Whole page'}</small>
            </span>
          </label>
        ))}
      </fieldset>
      <label>
        Reason
        <textarea
          value={reason}
          required
          onChange={(e) => setReason(e.target.value)}
          placeholder="Which evidence or limitation matters?"
        />
      </label>
      <label>
        What would reopen this decision?
        <input required value={reopen} onChange={(e) => setReopen(e.target.value)} />
      </label>
      <div className={s.actions}>
        <button className={s.primary} disabled={!valid}>
          {previous ? 'Save revision' : 'Save decision'}
        </button>
        {previous && (
          <button type="button" className={s.link} onClick={reset}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}

export function Decisions({ p, save, open }: Editor & Open) {
  const [previous, setPrevious] = useState<Decision>()
  const [preview, setPreview] = useState(false)
  const report = brief(p)
  function download() {
    downloadText('axion-supervisor-brief.txt', report)
  }
  const heads = decisionHeads(p)
  const reviews = pendingReviews(p)
  return (
    <>
      <div className={s.row}>
        <h1>Decisions</h1>
        <button className={s.link} aria-expanded={preview} onClick={() => setPreview(!preview)}>
          {preview ? 'Close preview' : 'Preview brief'}
        </button>
      </div>
      {!!reviews.length && (
        <p role="status">
          Decisions awaiting review stay out of the brief along with their linked work.
        </p>
      )}
      {preview && (
        <section className={s.guidance}>
          <h2>Supervisor brief</h2>
          <p>
            Includes current decisions, linked sources and comparisons you marked for sharing. A shared
            synthesis appears only while every included comparison is current and shared. Experiment
            summaries require separate approval and current evidence.
          </p>
          <pre>{report}</pre>
          <button className={s.primary} onClick={download}>
            <Download size={16} /> Download brief
          </button>
        </section>
      )}
      <div className={s.columns}>
        <section>
          <h2>Decision history</h2>
          {!heads.length && (
            <p>
              Record what you can defend and what might change your mind. You can revisit it when you
              find another source.
            </p>
          )}
          {[
            ...reviews.map((r) => r.decision),
            ...heads.filter((d) => !reviews.some((r) => r.decision.id === d.id)),
          ].map((d) => {
            const review = reviews.find((r) => r.decision.id === d.id)
            const history: Decision[] = []
            let prev = d.previous
            while (prev) {
              const earlier = p.decisions.find((item) => item.id === prev)
              if (!earlier) break
              history.push(earlier)
              prev = earlier.previous
            }
            return (
              <div key={d.id}>
                <RecordView p={p} entry={d} open={open} />
                {review && (
                  <DecisionCheck {...{ p, save, open, review }} key={review.corrections[0].id} />
                )}
                <button className={s.link} onClick={() => setPrevious(d)}>
                  Revisit decision
                </button>
                {history.length > 0 && (
                  <details>
                    <summary>Previous decisions ({history.length})</summary>
                    {history.map((entry) => (
                      <RecordView key={entry.id} p={p} entry={entry} open={open} />
                    ))}
                  </details>
                )}
              </div>
            )
          })}
        </section>
        <DecisionForm
          key={previous?.id || p.decisions.length}
          p={p}
          save={save}
          previous={previous}
          reset={() => setPrevious(undefined)}
        />
      </div>
    </>
  )
}
