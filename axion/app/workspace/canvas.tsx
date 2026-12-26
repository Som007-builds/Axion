import { useState } from 'react'
import { ArrowRight, List, Plus, Waypoints } from 'lucide-react'
import {
  activeComparisons,
  allowed,
  fields,
  inspect,
  interpretations,
  pairAvailable,
  percentages,
  pinLabel,
  pins,
  resolveSources,
  targets,
  type Comparison,
  type Interpretation,
  type Observation,
  type ComparisonDraft,
  sampleCounts,
  compareSampleCounts,
  correctionPlan,
  correctedComparisons,
  pendingReviews,
} from './evidence'
import { ChangeList } from './impact'
import { now } from './model'
import { SynthesisView } from './synthesis'
import type { Location } from './papers'
import type { Editor } from './workspace'
import s from './workspace.module.css'
import c from './canvas.module.css'

type Props = Editor & {
  busy: boolean
  open: (loc: Location) => void
  decide: () => void
  planTest: (basis: string) => void
  planning: boolean
}
type Draft = ComparisonDraft
const sides = ['A', 'B']

function ComparisonForm({
  p,
  save,
  open,
  busy,
  previous,
  close,
}: Props & { previous?: Comparison; close: () => void }) {
  const options = pins(p)
  const links = targets(p)
  const a = options[0]
  const b = options.find((n) => n.pin.hash !== a.pin.hash)!
  const [draft, setDraft] = useState<Draft>(
    () =>
      previous ?? {
        sources: [
          { pin: a.id, values: {} },
          { pin: b.id, values: {} },
        ],
        target: links[0].key,
        interpretation: 'Unresolved',
        reason: '',
        share: false,
      },
  )
  const pair = resolveSources(p, draft.sources)
  const counts = pair && compareSampleCounts(pair[0].pin.quote, pair[1].pin.quote)
  const [propagate, setPropagate] = useState(false)
  const impact = previous && correctionPlan(p, previous, draft, propagate)
  const target = links.find((t) => t.key === draft.target)
  const result = inspect(draft.sources)
  const canShare = target?.current && target.kind !== 'Draft'
  const valid = !!(
    pair &&
    draft.reason.trim() &&
    target?.current &&
    allowed(draft.sources, draft.interpretation)
  )
  function updateSide(index: number, next: Observation) {
    setPropagate(false)
    const sources: [Observation, Observation] = [...draft.sources]
    sources[index] = next
    // Editing an observation always reopens the interpretation.
    setDraft({ ...draft, sources, interpretation: 'Unresolved', share: false })
  }
  async function submit() {
    if (!valid || busy) return
    const entry: Draft = {
      ...draft,
      reason: draft.reason.trim(),
      share: !!canShare && draft.share,
    }
    const comparisons = previous
      ? correctedComparisons(p, previous, entry, propagate, now())
      : [{ ...entry, id: crypto.randomUUID(), date: now() }, ...(p.comparisons ?? [])]
    if (await save({ comparisons })) close()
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
        <h2>{previous ? 'Correct comparison' : 'Compare two papers'}</h2>
        <button type="button" className={s.link} onClick={close}>
          Cancel
        </button>
      </div>
      <label>
        Connect to
        <select
          value={draft.target}
          onChange={(e) =>
            setDraft({ ...draft, target: e.target.value, share: false, interpretation: 'Unresolved' })
          }
        >
          {links
            .filter((t) => t.current || t.key === draft.target)
            .map((t) => (
              <option key={t.key} value={t.key} disabled={!t.current}>
                {t.kind} · {t.label}
                {!t.current ? ' (earlier revision)' : ''}
              </option>
            ))}
        </select>
      </label>
      {!target?.current && (
        <p role="alert">
          The linked item changed. Choose a current question or decision to save a new revision.
        </p>
      )}
      <div className={c.pair}>
        {draft.sources.map((source, i) => {
          const note = options.find((n) => n.id === source.pin)
          const values = percentages(note?.pin.quote ?? '')
          const other = options.find((n) => n.id === draft.sources[1 - i].pin)
          return (
            <section key={i}>
              <label>
                Source {sides[i]}
                <select
                  value={source.pin}
                  onChange={(e) => updateSide(i, { pin: e.target.value, values: {} })}
                >
                  {options.map((n, index) => (
                    <option key={n.id} value={n.id} disabled={n.pin.hash === other?.pin.hash}>
                      {pinLabel(p, n)} · {n.pin.quote.slice(0, 48) || 'Whole page'} · pin{' '}
                      {options.length - index}
                    </option>
                  ))}
                </select>
              </label>
              {note && (
                <>
                  <button type="button" className={s.link} onClick={() => open(note.pin)}>
                    Open page {note.pin.page} <ArrowRight size={15} />
                  </button>
                  {note.pin.quote ? (
                    <blockquote>{note.pin.quote}</blockquote>
                  ) : (
                    <small>Whole page. Check the row, column and units in the original.</small>
                  )}
                  {sampleCounts(note.pin.quote).map(({ literal, value }) => (
                    <button
                      key={value}
                      type="button"
                      className={s.option}
                      disabled={source.values.Budget === value}
                      onClick={() =>
                        updateSide(i, { ...source, values: { ...source.values, Budget: value } })
                      }
                    >
                      <strong>
                        {source.values.Budget === value ? 'Budget set to ' : 'Use as budget · '}
                        {value}
                      </strong>
                      Found “{literal}”. Check what was sampled.
                    </button>
                  ))}
                  {values.length > 0 && (
                    <details>
                      <summary>Use a percentage from the passage</summary>
                      <small>
                        Choose the reported result. This fills Result and Unit on side {sides[i]}.
                      </small>
                      {values.map(({ value, context }, j) => (
                        <button
                          key={j}
                          className={s.option}
                          type="button"
                          onClick={() =>
                            updateSide(i, {
                              ...source,
                              values: { ...source.values, Result: value, Unit: '%' },
                            })
                          }
                        >
                          <strong>Use {value}%</strong>
                          {context}
                        </button>
                      ))}
                    </details>
                  )}
                  {note.body && (
                    <details>
                      <summary>Private observation</summary>
                      <p>{note.body}</p>
                    </details>
                  )}
                </>
              )}
            </section>
          )
        })}
      </div>
      {counts?.differs && (
        <section className={s.guidance}>
          <h2>Check the sample counts</h2>
          <p>
            The excerpts mention {counts.left.value} and {counts.right.value}. If both describe the
            sampling budget, the scores may reflect different resources.
          </p>
          {(draft.sources[0].values.Budget !== counts.left.value ||
            draft.sources[1].values.Budget !== counts.right.value) && (
            <button
              className={s.link}
              type="button"
              onClick={() => {
                setPropagate(false)
                const [a, b] = draft.sources
                setDraft({
                  ...draft,
                  sources: [
                    { ...a, values: { ...a.values, Budget: counts.left.value } },
                    { ...b, values: { ...b.values, Budget: counts.right.value } },
                  ],
                  share: false,
                  interpretation: 'Unresolved',
                })
              }}
            >
              Use both counts as budgets
            </button>
          )}
        </section>
      )}
      {!pair && (
        <p role="alert">
          Choose verified pins from two different PDFs. Reopen the source if a passage is missing.
        </p>
      )}
      <p>
        Enter what each paper reports. Leave unknowns blank. Changing a value reopens the comparison and
        turns off sharing.
      </p>
      <div className={c.fields}>
        <div aria-hidden="true">
          <span />
          <strong>Source A</strong>
          <strong>Source B</strong>
        </div>
        {fields.map((field) => (
          <div key={field}>
            <span>
              {field}
              <small>
                {result.missing.includes(field)
                  ? 'Unknown'
                  : result.different.includes(field)
                    ? 'Differs'
                    : 'Matches'}
              </small>
            </span>
            {draft.sources.map((source, i) => (
              <input
                key={i}
                aria-label={field + ' ' + sides[i]}
                placeholder="Unknown"
                value={source.values[field] ?? ''}
                onChange={(e) =>
                  updateSide(i, { ...source, values: { ...source.values, [field]: e.target.value } })
                }
              />
            ))}
          </div>
        ))}
      </div>
      <section className={s.guidance} aria-live="polite">
        <h2>Local check · {result.suggestion}</h2>
        <p>{result.reason}</p>
        {!!result.missing.length && (
          <small>Missing on one or both sides · {result.missing.join(', ')}</small>
        )}
        {!!result.different.length && <small>Different entries · {result.different.join(', ')}</small>}
        <small>Axion compares the text you entered. Only you can confirm its meaning.</small>
      </section>
      <label>
        My interpretation
        <select
          value={draft.interpretation}
          onChange={(e) => setDraft({ ...draft, interpretation: e.target.value as Interpretation })}
        >
          {interpretations.map((choice) => (
            <option disabled={!allowed(draft.sources, choice)} key={choice}>
              {choice}
            </option>
          ))}
        </select>
      </label>
      <small>
        Direct conflict requires matching conditions, complete entries and different results.
        Disagreement alone is insufficient.
      </small>
      <label>
        What can you conclude, or what is missing?
        <textarea
          required
          rows={3}
          value={draft.reason}
          onChange={(e) => setDraft({ ...draft, reason: e.target.value })}
        />
      </label>
      {p.notes.some((n) => !n.pin) && (
        <label>
          Related private note (optional)
          <select
            value={draft.note ?? ''}
            onChange={(e) => setDraft({ ...draft, note: e.target.value || undefined })}
          >
            <option value="">None</option>
            {p.notes
              .filter((n) => !n.pin)
              .map((n) => (
                <option value={n.id} key={n.id}>
                  {n.body.slice(0, 120)}
                </option>
              ))}
          </select>
        </label>
      )}
      {previous && impact && (
        <section className={s.guidance}>
          <h2>What would change?</h2>
          <ChangeList p={p} before={previous} after={draft} />
          {impact.updates.length > 0 && (
            <>
              <label className={s.check}>
                <input
                  type="checkbox"
                  checked={propagate}
                  onChange={(e) => setPropagate(e.target.checked)}
                />
                Apply this correction to {impact.updates.length} other{' '}
                {impact.updates.length === 1 ? 'comparison' : 'comparisons'} using the same pin and
                values
              </label>
              {impact.updates.map(({ old }) => (
                <p key={old.id}>{old.reason}</p>
              ))}
              <small>
                Updated comparisons reopen as unresolved and private. Earlier readings stay in history.
              </small>
            </>
          )}
          {impact.decisions.map((d) => (
            <p key={d.id}>
              <b>Recheck decision</b> · {d.wording || d.claim}
            </p>
          ))}
          {impact.syntheses.map((item) => (
            <p key={item.id}>
              <b>Recheck synthesis</b> · {item.theme}
            </p>
          ))}
          {impact.experiments.map((test) => (
            <p key={test.id}>
              <b>Recheck experiment</b> · {test.protocol.hypothesis}
            </p>
          ))}
          {impact.decisions.length + impact.syntheses.length + impact.experiments.length > 0 ? (
            <small>These items stay out of the supervisor brief until you review them.</small>
          ) : (
            <small>No linked decisions or syntheses need review.</small>
          )}
        </section>
      )}
      {canShare ? (
        <label className={s.check}>
          <input
            type="checkbox"
            checked={draft.share}
            onChange={(e) => setDraft({ ...draft, share: e.target.checked })}
          />
          Include this comparison, explanation and source excerpts in the supervisor brief
        </label>
      ) : (
        <small>Comparisons linked to drafts or earlier revisions stay private.</small>
      )}
      <div className={s.actions}>
        <button className={s.primary} disabled={!valid || busy}>
          {previous ? 'Save correction' : 'Save comparison'}
        </button>
        <button type="button" className={s.link} onClick={close}>
          Discard changes
        </button>
      </div>
    </form>
  )
}

function ComparisonRecord({
  p,
  entry,
  list,
  open,
  edit,
  decide,
  planTest,
  planning,
}: Pick<Props, 'p' | 'open' | 'decide' | 'planTest' | 'planning'> & {
  entry: Comparison
  list: boolean
  edit: () => void
}) {
  const link = targets(p).find((t) => t.key === entry.target)
  const pair = resolveSources(p, entry.sources)
  const note = p.notes.find((n) => n.id === entry.note && !n.pin)
  const check = inspect(entry.sources)
  const history: Comparison[] = []
  let older = entry.previous
  while (older) {
    const version = p.comparisons?.find((v) => v.id === older)
    if (!version) break
    history.push(version)
    older = version.previous
  }
  return (
    <article className={c.record}>
      <div className={list ? c.list : c.map}>
        <div className={c.sources}>
          {pair ? (
            pair.map((n, i) => (
              <button key={n.id} className={c.source} onClick={() => open(n.pin)}>
                <small>
                  Source {sides[i]} · {pinLabel(p, n)}
                </small>
                <strong>
                  {entry.sources[i].values.Result
                    ? [
                        entry.sources[i].values.Metric,
                        entry.sources[i].values.Result,
                        entry.sources[i].values.Unit,
                      ]
                        .filter(Boolean)
                        .join(' ')
                    : 'Result unknown'}
                </strong>
                <span>{n.pin.quote || 'Whole page · inspect manually'}</span>
              </button>
            ))
          ) : (
            <p>Source missing · unresolved</p>
          )}
        </div>
        {!list && (
          <svg
            className={c.connector}
            viewBox="0 0 80 200"
            preserveAspectRatio="none"
            aria-hidden="true"
          >
            <path d="M0 50 C48 50 32 100 80 100 M0 150 C48 150 32 100 80 100" />
          </svg>
        )}
        <div className={c.finding}>
          <small>Researcher interpretation</small>
          <h3>{entry.interpretation}</h3>
          <p>{entry.reason}</p>
          {check.different.length > 0 && <small>Differs · {check.different.join(', ')}</small>}
          {check.missing.length > 0 && <small>Unknown · {check.missing.join(', ')}</small>}
          <button className={s.link} onClick={edit}>
            Edit comparison
          </button>
          {pair &&
            link?.current &&
            !pendingReviews(p).some((r) => entry.target === 'decision/' + r.decision.id) && (
              <button className={s.link} onClick={() => planTest('comparison/' + entry.id)}>
                {planning ? 'Resume protocol' : 'Plan a test'}
              </button>
            )}
        </div>
        {!list && (
          <div className={c.arrow} aria-hidden="true">
            <ArrowRight size={22} />
          </div>
        )}
        <div className={c.target}>
          <small>
            {link?.kind} · {link?.current ? 'Current' : 'Earlier revision'}
          </small>
          <strong>{link?.label}</strong>
          {link?.kind === 'Decision' && (
            <button className={s.link} onClick={decide}>
              Open decisions
            </button>
          )}
          {note && (
            <details>
              <summary>Related private note</summary>
              <p>{note.body}</p>
            </details>
          )}
        </div>
      </div>
      <div className={s.row}>
        <small>
          {new Date(entry.date).toLocaleString()} ·{' '}
          {pendingReviews(p).some((r) => entry.target === 'decision/' + r.decision.id)
            ? 'Awaiting decision review'
            : entry.share && link?.current
              ? 'In supervisor brief'
              : 'Private'}
        </small>
        {!link?.current && (
          <small>Revisit this link before sharing. Its original target has changed.</small>
        )}
        <details>
          <summary>
            Compare entries{history.length ? ' and revisions (' + history.length + ')' : ''}
          </summary>
          {[entry, ...history].map((item, i) => (
            <div className={c.revision} key={item.id}>
              <strong>
                {i ? 'Earlier' : 'Current'} · {new Date(item.date).toLocaleString()} ·{' '}
                {item.interpretation}
              </strong>
              <p>{item.reason}</p>
              <small>Linked to {targets(p).find((t) => t.key === item.target)?.label}</small>
              {resolveSources(p, item.sources)?.map((n, j) => (
                <button key={n.id} className={s.link} onClick={() => open(n.pin)}>
                  {sides[j]} · {pinLabel(p, n)}
                </button>
              ))}
              {fields.map((field) => (
                <div key={field}>
                  <strong>{field}</strong>
                  {item.sources.map((side, j) => (
                    <span key={j}>{side.values[field] || 'Unknown'}</span>
                  ))}
                </div>
              ))}
            </div>
          ))}
        </details>
      </div>
    </article>
  )
}

export function ResearchCanvas(props: Props) {
  const { p, open, decide } = props
  const [mode, setMode] = useState<'map' | 'list' | 'synthesis'>('map')
  const [editing, setEditing] = useState<Comparison | 'new'>()
  const [filter, setFilter] = useState('')
  const current = activeComparisons(p)
  const pending = pendingReviews(p)
  const choices = targets(p).filter((t) => current.some((entry) => entry.target === t.key))
  const visible = current.filter((entry) => !filter || entry.target === filter)
  function select(next?: Comparison | 'new') {
    setEditing(next)
    if (!next) setFilter('')
    document.getElementById('workspace')?.scrollTo(0, 0)
  }
  return (
    <>
      {editing && (
        <ComparisonForm
          {...props}
          previous={editing === 'new' ? undefined : editing}
          close={() => select()}
        />
      )}
      <div hidden={!!editing}>
        <div className={s.row}>
          <h1>Research canvas</h1>
          {pairAvailable(p) && (
            <button className={s.primary} onClick={() => select('new')}>
              <Plus size={16} />
              Compare pins
            </button>
          )}
        </div>
        {!!pending.length && (
          <section className={s.guidance}>
            <h2>Check the impact on your decisions</h2>
            {pending.map(({ decision: d }) => (
              <p key={d.id}>{d.wording || d.claim}</p>
            ))}
            <button className={s.link} onClick={decide}>
              Review changes <ArrowRight size={16} />
            </button>
          </section>
        )}
        {!current.length ? (
          <div className={s.empty}>
            <h2>{pairAvailable(p) ? 'Which results belong together?' : 'Start with two papers'}</h2>
            <p>{p.plans[0].question}</p>
            <p>
              Pin a passage or page in each PDF. Compare study conditions, then record what the evidence
              means for your question.
            </p>
            <button className={s.link} onClick={() => open({})}>
              Open papers <ArrowRight size={16} />
            </button>
          </div>
        ) : (
          <>
            <div className={s.modes}>
              <button aria-pressed={mode === 'map'} onClick={() => setMode('map')}>
                <Waypoints size={18} />
                Map
              </button>
              <button aria-pressed={mode === 'list'} onClick={() => setMode('list')}>
                <List size={18} />
                List
              </button>
              <button aria-pressed={mode === 'synthesis'} onClick={() => setMode('synthesis')}>
                Synthesis
              </button>
            </div>
            <div hidden={mode !== 'synthesis'}>
              <SynthesisView {...props} />
            </div>
            {mode !== 'synthesis' && (
              <>
                <div className={s.row}>
                  <p>
                    {visible.length} {visible.length === 1 ? 'comparison' : 'comparisons'} ·{' '}
                    {visible.filter((v) => v.interpretation === 'Unresolved').length} unresolved
                  </p>
                  <select
                    className={c.filter}
                    aria-label="Filter comparisons by target"
                    value={filter}
                    onChange={(e) => setFilter(e.target.value)}
                  >
                    <option value="">All linked items</option>
                    {choices.map((t) => (
                      <option key={t.key} value={t.key}>
                        {t.kind} · {t.label}
                        {!t.current ? ' (earlier revision)' : ''}
                      </option>
                    ))}
                  </select>
                </div>
                {visible.map((entry) => (
                  <ComparisonRecord
                    key={entry.id}
                    p={p}
                    entry={entry}
                    list={mode === 'list'}
                    open={open}
                    edit={() => select(entry)}
                    decide={decide}
                    planTest={props.planTest}
                    planning={props.planning}
                  />
                ))}
              </>
            )}
            <button className={s.link} onClick={decide}>
              Go to decisions and brief <ArrowRight size={16} />
            </button>
          </>
        )}
      </div>
    </>
  )
}
