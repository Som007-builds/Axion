import { useState } from 'react'
import {
  activeSyntheses,
  canAssess,
  pinLabel,
  readings,
  resolveSources,
  reviewable,
  refreshEvidence,
  pendingReviews,
  synthesisCheck,
  targets,
  type Assessment,
  type Comparison,
  type Synthesis,
} from './evidence'
import { now, type Pin } from './model'
import type { Editor } from './workspace'
import s from './workspace.module.css'
import c from './canvas.module.css'

type Props = Editor & {
  busy: boolean
  open: (location: Pin) => void
  planTest: (basis: string) => void
  planning: boolean
}
const sides = ['a', 'b'] as const
function clearReading(id: string): Assessment {
  return { id, a: 'Unclear', b: 'Unclear' }
}

function EvidenceRow({ p, entry, open }: Pick<Props, 'p' | 'open'> & { entry: Comparison }) {
  return (
    <>
      <div className={s.actions}>
        {resolveSources(p, entry.sources)?.map((n) => (
          <button type="button" className={s.link} key={n.id} onClick={() => open(n.pin)}>
            {pinLabel(p, n)}
          </button>
        ))}
      </div>
      <p>
        {entry.interpretation} · {entry.reason}
      </p>
    </>
  )
}

function ReviewForm({
  p,
  save,
  busy,
  open,
  previous,
  close,
}: Props & { previous?: Synthesis; close: () => void }) {
  const links = targets(p).filter((t) => t.current && reviewable(p, t.key).length)
  const [draft, setDraft] = useState<Synthesis>(() =>
    previous
      ? { ...previous, share: false }
      : {
          id: '',
          date: '',
          target: links[0]?.key ?? '',
          theme: '',
          evidence: [],
          summary: '',
          limitation: '',
          share: false,
        },
  )
  const check = synthesisCheck(p, draft)
  const alt = draft.alternatives
  function change(patch: Partial<Synthesis>) {
    setDraft({ ...draft, share: false, ...patch })
  }
  function resetReadings(patch: Partial<Synthesis>) {
    change({ ...patch, evidence: draft.evidence.map((e) => clearReading(e.id)) })
  }
  async function submit() {
    if (!check.ready || busy) return
    const record = {
      ...draft,
      id: crypto.randomUUID(),
      date: now(),
      previous: previous?.id,
      share: check.canShare && draft.share,
    }
    if (await save({ syntheses: [record, ...(p.syntheses ?? [])] })) close()
  }
  return (
    <form
      className={s.stack}
      onSubmit={(e) => {
        e.preventDefault()
        void submit()
      }}
    >
      <div className={s.row}>
        <h2>{previous ? 'Revisit your synthesis' : 'Synthesize a theme'}</h2>
        <button type="button" className={s.link} onClick={close}>
          Cancel
        </button>
      </div>
      <label>
        Research focus
        <select value={draft.target} onChange={(e) => change({ target: e.target.value, evidence: [] })}>
          {!links.some((t) => t.key === draft.target) && (
            <option value={draft.target} disabled>
              Choose a current focus
            </option>
          )}
          {links.map((t) => (
            <option key={t.key} value={t.key}>
              {t.kind} · {t.label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Theme
        <input
          value={draft.theme}
          placeholder="How sampling affects accuracy"
          onChange={(e) => change({ theme: e.target.value })}
          required
        />
      </label>
      <label className={s.check}>
        <input
          type="checkbox"
          checked={!!alt}
          onChange={(e) =>
            resetReadings({ alternatives: e.target.checked ? { a: '', b: '', test: '' } : undefined })
          }
        />
        Investigate competing explanations
      </label>
      {alt && (
        <>
          <div className={c.pair}>
            {sides.map((k) => (
              <label key={k}>
                Explanation {k.toUpperCase()}
                <textarea
                  required
                  rows={2}
                  value={alt[k]}
                  onChange={(e) => resetReadings({ alternatives: { ...alt, [k]: e.target.value } })}
                />
              </label>
            ))}
          </div>
          <small>
            Write two distinct possibilities. Changing either resets your evidence ratings to unclear.
          </small>
        </>
      )}
      <div>
        <h3>Which comparisons belong here?</h3>
        <p>
          Choose evidence from at least three PDFs. Include findings that challenge your interpretation.
        </p>
        {check.stale && (
          <section role="alert" className={s.guidance}>
            <p>
              Some evidence changed. Refresh to use the latest revisions for this focus. Replaced
              comparisons need new ratings. Missing or moved comparisons will be removed.
            </p>
            <button
              type="button"
              className={s.link}
              onClick={() => change({ evidence: refreshEvidence(p, draft) })}
            >
              Refresh evidence
            </button>
          </section>
        )}
        {check.pool.map((entry, index) => {
          const row = draft.evidence.find((e) => e.id === entry.id)
          return (
            <article key={entry.id} className={s.stack}>
              <label className={s.check}>
                <input
                  type="checkbox"
                  checked={!!row}
                  onChange={() =>
                    change({
                      evidence: row
                        ? draft.evidence.filter((e) => e.id !== entry.id)
                        : [...draft.evidence, clearReading(entry.id)],
                    })
                  }
                />
                Include comparison {index + 1} · {entry.share ? 'Shared' : 'Private'}
              </label>
              <EvidenceRow {...{ p, entry, open }} />
              {row &&
                alt &&
                (canAssess(entry) ? (
                  <div className={c.ratings}>
                    {sides.map((k) => (
                      <label key={k}>
                        Evidence for {k.toUpperCase()} · comparison {index + 1}
                        <select
                          value={row[k]}
                          onChange={(e) =>
                            change({
                              evidence: draft.evidence.map((r) =>
                                r.id === row.id ? { ...r, [k]: e.target.value } : r,
                              ),
                            })
                          }
                        >
                          {readings.map((r) => (
                            <option key={r}>{r}</option>
                          ))}
                        </select>
                      </label>
                    ))}
                  </div>
                ) : (
                  <small>
                    Unclear for both. Resolve the missing or incompatible evidence before rating it.
                  </small>
                ))}
            </article>
          )
        })}
      </div>
      <section className={s.guidance} aria-live="polite">
        <h2>
          {check.count} distinct PDFs · {check.selected.length} of {check.pool.length} comparisons
        </h2>
        {check.count < 3 && (
          <p>Include another paper. Use Compare pins to add evidence for this focus.</p>
        )}
        {check.checks.map((t) => (
          <p key={t}>{t}</p>
        ))}
        {alt && <p>One paper can appear in several pairs. These ratings do not establish a winner.</p>}
      </section>
      <label>
        What do these papers suggest together?
        <textarea
          rows={3}
          required
          value={draft.summary}
          onChange={(e) => change({ summary: e.target.value })}
        />
      </label>
      <label>
        What disagrees or remains unknown?
        <textarea
          rows={2}
          required
          value={draft.limitation}
          onChange={(e) => change({ limitation: e.target.value })}
        />
      </label>
      {alt && (
        <label>
          What observation would distinguish A from B?
          <textarea
            rows={2}
            required
            value={alt.test}
            onChange={(e) => change({ alternatives: { ...alt, test: e.target.value } })}
          />
        </label>
      )}
      {check.canShare ? (
        <label className={s.check}>
          <input
            type="checkbox"
            checked={draft.share}
            onChange={(e) => change({ share: e.target.checked })}
          />
          Include this synthesis and any explanations in the supervisor brief
        </label>
      ) : (
        <small>
          Private until all included comparisons are current and shared. Drafts stay private.
        </small>
      )}
      <div className={s.actions}>
        <button className={s.primary} disabled={busy || !check.ready}>
          Save synthesis
        </button>
        <button type="button" className={s.link} onClick={close}>
          Discard changes
        </button>
      </div>
    </form>
  )
}

export function SynthesisView(props: Props) {
  const { p, open } = props
  const [editing, setEditing] = useState<Synthesis | 'new'>()
  const reviews = activeSyntheses(p)
  function select(next?: Synthesis | 'new') {
    setEditing(next)
    document.getElementById('workspace')?.scrollTo(0, 0)
  }
  if (editing)
    return (
      <ReviewForm {...props} previous={editing === 'new' ? undefined : editing} close={() => select()} />
    )
  return (
    <div className={s.stack}>
      <div className={s.row}>
        <h2>Synthesis by theme</h2>
        <button className={s.link} onClick={() => select('new')}>
          New synthesis
        </button>
      </div>
      {!reviews.length && (
        <p>
          Connect comparisons from three or more papers to the same question, decision or draft. Explain
          the pattern, keep disagreements in view and test alternative explanations.
        </p>
      )}
      {reviews.map((review) => {
        const check = synthesisCheck(p, review)
        const alt = review.alternatives
        const target = targets(p).find((t) => t.key === review.target)
        return (
          <article key={review.id} className={s.stack}>
            <small>
              {target?.kind} · {target?.label}
            </small>
            <h3>{review.theme}</h3>
            {check.stale && (
              <p role="alert">Evidence or focus changed. Recheck this synthesis before sharing.</p>
            )}
            <p>{review.summary}</p>
            <p>
              <b>Limits and disagreements</b> · {review.limitation}
            </p>
            {alt && (
              <>
                <div className={c.pair}>
                  {sides.map((k) => (
                    <section key={k}>
                      <small>Explanation {k.toUpperCase()}</small>
                      <p>{alt[k]}</p>
                    </section>
                  ))}
                </div>
                <p>
                  <b>What would distinguish them</b> · {alt.test}
                </p>
              </>
            )}
            <details>
              <summary>
                {check.count} current PDFs · {check.selected.length} current comparisons
              </summary>
              {check.checks.map((t) => (
                <p key={t}>{t}</p>
              ))}
              {review.evidence.map((row) => {
                const entry = check.selected.find((c) => c.id === row.id)
                return entry ? (
                  <div key={row.id} className={c.reading}>
                    <EvidenceRow {...{ p, entry, open }} />
                    {alt && (
                      <strong>
                        A · {row.a} / B · {row.b}
                      </strong>
                    )}
                  </div>
                ) : (
                  <p key={row.id}>Earlier comparison · reassessment needed</p>
                )
              })}
            </details>
            <div className={s.row}>
              <small>
                {pendingReviews(p).some((r) => review.target === 'decision/' + r.decision.id)
                  ? 'Awaiting decision review'
                  : review.share && check.canShare && check.ready
                    ? 'In supervisor brief'
                    : 'Private'}
              </small>
              <button className={s.link} onClick={() => select(review)}>
                Revise synthesis
              </button>
              {check.ready &&
                !pendingReviews(p).some((r) => review.target === 'decision/' + r.decision.id) && (
                  <button className={s.link} onClick={() => props.planTest('synthesis/' + review.id)}>
                    {props.planning ? 'Resume protocol' : 'Plan a test'}
                  </button>
                )}
            </div>
          </article>
        )
      })}
    </div>
  )
}
