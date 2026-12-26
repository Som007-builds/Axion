import { useState } from 'react'
import { ArrowRight, Plus } from 'lucide-react'
import type { Editor } from './workspace'
import type { Location } from './papers'
import { now, type Project } from './model'
import { experimentSources, pinLabel, pins } from './evidence'
import {
  changeUnit,
  protocolIssue,
  remaining,
  type Basis,
  type Protocol,
  type Experiment,
} from './experiment'
import { RunLog } from './run-log'
import s from './workspace.module.css'
import x from './experiments.module.css'

export type NewTest = { basis: string; previous?: Experiment }
type Props = Editor & {
  busy: boolean
  open: (loc: Location) => void
  canvas: () => void
  decisions: () => void
  start?: NewTest
  setStart: (n?: NewTest) => void
}

function Evidence({ p, basis, open }: { p: Project; basis: Basis; open: Props['open'] }) {
  return (
    <section className={s.guidance}>
      <h2>Why run this test?</h2>
      <p>{basis.label}</p>
      {basis.test && <p>{basis.test}</p>}
      {pins(p)
        .filter((n) => basis.pins.includes(n.id))
        .map((n) => (
          <button type="button" className={s.link} key={n.id} onClick={() => open(n.pin)}>
            {pinLabel(p, n)} <ArrowRight size={14} />
          </button>
        ))}
    </section>
  )
}

function initial(p: Project, basis: Basis, prior?: Experiment): Protocol {
  const plan = p.plans[0]
  const scope = plan.roadmap?.scope
  const experiment = scope?.path === 'Experiment' ? scope : undefined
  return prior
    ? { ...prior.protocol, basis, question: plan.question }
    : {
        question: plan.question,
        basis,
        hypothesis: basis.hypothesis || '',
        alternative: basis.alternative || '',
        treatment: experiment?.focus || '',
        baseline: experiment?.comparison || '',
        materials: scope?.population || '',
        controls: '',
        metric: basis.metric || scope?.outcome || '',
        unit: basis.unit || '',
        direction: 'Higher',
        minimum: '',
        pairs: '',
      }
}

function ProtocolForm({
  p,
  start,
  options,
  open,
  cancel,
  lock,
  busy,
}: Pick<Props, 'p' | 'busy' | 'open'> & {
  start: NewTest
  options: Basis[]
  cancel: () => void
  lock: (plan: Protocol) => void
}) {
  const [plan, set] = useState(() =>
    initial(
      p,
      options.find((b) => b.key === start.basis) ?? start.previous?.protocol.basis ?? options[0],
      start.previous,
    ),
  )
  const current = options.some((b) => b.key === plan.basis.key)
  const issue = current
    ? protocolIssue(plan)
    : 'The evidence changed. Choose a current source and review the protocol.'
  const field = (
    key: Exclude<keyof Protocol, 'direction' | 'basis'>,
    title: string,
    placeholder: string,
    multi = false,
  ) => {
    const props = {
      value: plan[key],
      placeholder,
      required: true,
      onChange: (e: { target: { value: string } }) => set({ ...plan, [key]: e.target.value }),
    }
    return (
      <label>
        {title}
        {multi ? <textarea rows={2} {...props} /> : <input {...props} />}
      </label>
    )
  }
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (!issue && !busy) lock(plan)
      }}
      className={s.stack}
    >
      <div className={s.row}>
        <h1>{start.previous ? 'Follow-up experiment' : 'Plan an experiment'}</h1>
        <button className={s.link} type="button" onClick={cancel}>
          Cancel
        </button>
      </div>
      <p>{plan.question}</p>
      <div className={s.columns}>
        <section className={s.stack}>
          <label>
            Evidence behind this test
            <select
              value={plan.basis.key}
              onChange={(e) => {
                const basis = options.find((b) => b.key === e.target.value)!
                set({
                  ...plan,
                  basis,
                  hypothesis:
                    plan.hypothesis === plan.basis.hypothesis || !plan.hypothesis
                      ? basis.hypothesis || ''
                      : plan.hypothesis,
                  alternative:
                    plan.alternative === plan.basis.alternative || !plan.alternative
                      ? basis.alternative || ''
                      : plan.alternative,
                })
              }}
            >
              {!current && (
                <option value={plan.basis.key} disabled>
                  Earlier evidence
                </option>
              )}
              {options.map((b) => (
                <option key={b.key} value={b.key}>
                  {b.label}
                </option>
              ))}
            </select>
          </label>
          <Evidence {...{ p, open }} basis={plan.basis} />
          {field('hypothesis', 'Hypothesis', 'What do you expect to happen?', true)}
          {field('alternative', 'Alternative explanation', 'What else could explain the result?', true)}
          {field(
            'materials',
            'Materials and data',
            'Dataset version, split, code revision or notebook',
            true,
          )}
          {field(
            'controls',
            'Procedure and controls',
            'How will you run each pair? What stays the same?',
            true,
          )}
          {p.plans[0].constraint && <small>Project constraint · {p.plans[0].constraint}</small>}
        </section>
        <section className={s.stack}>
          <h2>Decide what counts as success</h2>
          {field('baseline', 'Baseline method', 'Standard retrieval')}
          {field('treatment', 'Test method', 'Retrieval with reranking')}
          <div className={x.duo}>
            {field('metric', 'Outcome metric', 'Accuracy')}
            {field('unit', 'Unit', '%, ms, points')}
          </div>
          <label>
            Better result
            <select
              value={plan.direction}
              onChange={(e) => set({ ...plan, direction: e.target.value as Protocol['direction'] })}
            >
              <option value="Higher">Higher is better</option>
              <option value="Lower">Lower is better</option>
            </select>
          </label>
          <div className={x.duo}>
            {field('minimum', 'Minimum improvement', 'e.g. 2')}
            {field('pairs', 'Planned pairs', 'e.g. 5')}
          </div>
          <small>
            One pair measures both methods under the same conditions. Use % for scores from 0 to 100.
            Improvements then use percentage points.
          </small>
          {issue ? (
            <p role="status">{issue}</p>
          ) : (
            <p className={s.guidance}>
              Across {plan.pairs} {Number(plan.pairs) === 1 ? 'pair' : 'pairs'}, mean {plan.metric} must
              be at least {plan.minimum} {changeUnit(plan)} {plan.direction.toLowerCase()} with{' '}
              {plan.treatment} than with {plan.baseline}.
            </p>
          )}
          <button className={s.primary} disabled={busy || !!issue}>
            Lock protocol <ArrowRight size={16} />
          </button>
          <small>
            Locks a local copy before data entry. Changes require a separate follow-up experiment.
          </small>
        </section>
      </div>
    </form>
  )
}

export function Experiments(props: Props) {
  const { p, save, start, setStart, busy, open, canvas, decisions } = props
  const [selected, select] = useState('')
  const all = p.experiments ?? []
  const options = experimentSources(p)
  const test = all.find((e) => e.id === selected) ?? all[0]
  const top = () => document.getElementById('workspace')?.scrollTo(0, 0)
  function begin(previous?: Experiment) {
    setStart({ basis: previous?.protocol.basis.key || options[0].key, previous })
    top()
  }
  async function lock(protocol: Protocol) {
    const record: Experiment = {
      protocol,
      id: crypto.randomUUID(),
      date: now(),
      previous: start?.previous?.id,
      batches: [],
      findings: [],
    }
    if (await save({ experiments: [record, ...all] })) {
      select(record.id)
      setStart()
      top()
    }
  }
  if (start)
    return <ProtocolForm {...{ p, start, options, open, busy, lock }} cancel={() => setStart()} />
  const plan = test?.protocol
  const current = !!plan && options.some((b) => b.key === plan.basis.key)
  return (
    <>
      <div className={s.row}>
        <h1>Experiments</h1>
        {test && (
          <button className={s.link} onClick={() => begin()}>
            <Plus size={16} /> New experiment
          </button>
        )}
      </div>
      {!test ? (
        <div className={s.empty}>
          <h2>What would change your mind?</h2>
          <p>{p.plans[0].question}</p>
          <p>
            Choose a question or a finding, lock a fair comparison, then record both outcomes. Literature
            reviews can skip experiments.
          </p>
          <div className={s.actions}>
            <button className={s.primary} onClick={() => begin()}>
              Plan an experiment <ArrowRight size={16} />
            </button>
            <button className={s.link} onClick={canvas}>
              Review evidence
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className={x.switch}>
            <select
              aria-label="Choose experiment"
              value={test.id}
              onChange={(e) => select(e.target.value)}
            >
              {all.map((e, i) => (
                <option value={e.id} key={e.id}>
                  #{all.length - i} · {e.protocol.metric} · {e.protocol.treatment} vs{' '}
                  {e.protocol.baseline}
                </option>
              ))}
            </select>
            <button className={s.link} disabled={busy} onClick={() => begin(test)}>
              Plan follow-up
            </button>
          </div>
          {!current && (
            <section role="alert" className={s.guidance}>
              <h2>Evidence changed since planning</h2>
              <p>
                The original protocol and results are preserved. This experiment is withheld from the
                brief. Check the source before planning a follow-up.
              </p>
              <button className={s.link} onClick={canvas}>
                Review evidence
              </button>
            </section>
          )}
          <div className={x.layout}>
            <section className={s.stack}>
              <small>Protocol locked · {new Date(test.date).toLocaleString()}</small>
              <h2>{plan.hypothesis}</h2>
              <p>
                <b>Alternative</b> · {plan.alternative}
              </p>
              <Evidence {...{ p, open }} basis={plan.basis} />
              <div>
                <b>Materials and data</b>
                <p>{plan.materials}</p>
              </div>
              <div>
                <b>Procedure and controls</b>
                <p>{plan.controls}</p>
              </div>
              <div>
                <b>Decision rule</b>
                <p>
                  {plan.direction} {plan.metric.toLowerCase()} is better. Require a mean improvement of
                  at least {plan.minimum} {changeUnit(plan)} across {plan.pairs}{' '}
                  {Number(plan.pairs) === 1 ? 'pair' : 'pairs'}.
                </p>
              </div>
              <details>
                <summary>Original question and history</summary>
                <p>{plan.question}</p>
                {test.previous && (
                  <button className={s.link} onClick={() => select(test.previous!)}>
                    Open original experiment
                  </button>
                )}
                {test.started && (
                  <small>Run log started · {new Date(test.started).toLocaleString()}</small>
                )}
              </details>
            </section>
            <RunLog
              key={test.id}
              {...{ test, current, busy, decisions }}
              left={remaining(test)}
              update={(value) => save({ experiments: all.map((e) => (e.id === value.id ? value : e)) })}
            />
          </div>
        </>
      )}
    </>
  )
}
