import { useState } from 'react'
import { ArrowRight, BookOpen, FlaskConical } from 'lucide-react'
import { buildRoadmap, day, feasibility, suggestQuestion, type Scope, type Roadmap } from './planning'
import { now, shortlist, type Plan, type Project } from './model'
import { Concepts } from './concepts'
import s from './workspace.module.css'

type Props = {
  plan: Plan
  topic: string
  p?: Project
  cancel: () => void
  save: (plan: Plan) => void
  busy?: boolean
}

type Proposal = { question: string; why: string; roadmap: Roadmap }

export function Planner({ plan, topic, p, cancel, save, busy }: Props) {
  const [scope, setScope] = useState<Scope>(
    plan.roadmap?.scope ?? {
      path: 'Literature review',
      focus: topic.includes('?') || p?.draft ? '' : topic.trim(),
      population: '',
      outcome: '',
      comparison: '',
      constraint: plan.constraint,
      hours: 4,
      deadline: '',
      ready: false,
    },
  )
  const [proposal, setProposal] = useState<Proposal>()
  const [preview, setPreview] = useState(false)
  const experiment = scope.path === 'Experiment'
  const issues = feasibility(scope)
  const valid =
    scope.focus.trim() &&
    scope.population.trim() &&
    scope.outcome.trim() &&
    (!experiment || scope.comparison.trim()) &&
    !issues.length
  function update(changes: Partial<Scope>) {
    setScope({ ...scope, ...changes })
  }
  function scroll() {
    document.getElementById('workspace')?.scrollTo(0, 0)
  }
  function generate() {
    if (!valid) return
    if (!proposal || proposal.roadmap.scope !== scope) {
      const roadmap = buildRoadmap(scope, p, !!p && !!shortlist(p).length)
      const why = experiment
        ? !scope.ready
          ? 'Start with a design check. Confirm the resources and comparison before allocating time to a pilot.'
          : 'Use a small pilot to compare the same outcome under matched conditions. Check feasibility before scaling up.'
        : scope.hours < 4
          ? 'Start with one paper to define the outcome. A broader conclusion needs more evidence.'
          : 'Compare published evidence in the same setting and flag differences in how the outcome was measured.'
      setProposal({ roadmap, why, question: suggestQuestion(scope) })
    }
    setPreview(true)
    scroll()
  }
  if (preview && proposal) {
    const { roadmap, question, why } = proposal
    return (
      <>
        <h1>Review your plan</h1>
        <p>
          {scope.path} · {scope.hours} h available{scope.deadline && ' · due ' + scope.deadline}
        </p>
        <form
          className={s.columns}
          onSubmit={(e) => {
            e.preventDefault()
            if (!valid) return
            save({
              question: question.trim(),
              why: why.trim(),
              constraint: scope.constraint,
              date: now(),
              task: roadmap.milestones[0].task,
              roadmap,
            })
          }}
        >
          <section className={s.stack}>
            <label>
              Refined question
              <textarea
                value={question}
                rows={3}
                required
                onChange={(e) => setProposal({ ...proposal, question: e.target.value })}
              />
            </label>
            <label>
              Why this is feasible
              <textarea
                value={why}
                rows={4}
                required
                onChange={(e) => setProposal({ ...proposal, why: e.target.value })}
              />
            </label>
            <details>
              <summary>Compare with starting question</summary>
              <p>{plan.question}</p>
            </details>
            {scope.constraint && <p>Remember your constraint — {scope.constraint}</p>}
            <small>
              Check these suggestions against your real schedule. Time blocks are a proposed allocation.
              They cannot predict when a study will finish.
            </small>
            {plan.roadmap && (
              <p>
                A new round starts with unchecked tasks. Your previous plan and progress stay in history.
              </p>
            )}
          </section>
          <section className={s.stack}>
            <h2>Your next four tasks</h2>
            {roadmap.milestones.map((m, i) => (
              <div key={i}>
                <label>
                  Task {i + 1} · {m.minutes} min{m.due && ' · by ' + m.due}
                  <textarea
                    required
                    rows={2}
                    value={m.task}
                    onChange={(e) => {
                      const milestones = roadmap.milestones.map((item, j) =>
                        j === i ? { ...item, task: e.target.value } : item,
                      )
                      setProposal({ ...proposal, roadmap: { ...roadmap, milestones } })
                    }}
                  />
                </label>
                <small>{m.check}</small>
              </div>
            ))}
            <div className={s.actions}>
              <button
                className={s.primary}
                disabled={
                  busy ||
                  !valid ||
                  !question.trim() ||
                  !why.trim() ||
                  roadmap.milestones.some((m) => !m.task.trim())
                }
              >
                {p ? 'Save guided plan' : 'Create project'}
                <ArrowRight size={16} />
              </button>
              <button
                type="button"
                className={s.link}
                onClick={() => {
                  setPreview(false)
                  scroll()
                }}
              >
                Adjust scope
              </button>
              <button type="button" className={s.link} onClick={cancel}>
                Cancel
              </button>
            </div>
          </section>
        </form>
      </>
    )
  }
  const fields = [
    ['focus', 'What will you study?', 'A method or topic, such as retrieval practice'],
    ['population', 'Which group, dataset or setting?', 'First-year students'],
    ['outcome', 'Which outcome will you check?', 'Quiz accuracy after one week'],
    [
      'comparison',
      experiment ? 'Baseline for comparison' : 'Comparison (optional)',
      'Rereading the same material',
    ],
  ] as const
  return (
    <>
      <div className={s.row}>
        <h1>Narrow your question</h1>
        <button className={s.link} onClick={cancel}>
          Back to manual editing
        </button>
      </div>
      <p>{p?.draft || plan.question}</p>
      <div className={s.modes}>
        <button aria-pressed={!experiment} onClick={() => update({ path: 'Literature review' })}>
          <BookOpen size={17} />
          Literature review
        </button>
        <button aria-pressed={experiment} onClick={() => update({ path: 'Experiment' })}>
          <FlaskConical size={17} />
          Experiment
        </button>
      </div>
      <p>
        {experiment
          ? 'Compare one change against a baseline. Keep the other conditions as similar as possible.'
          : 'Start with published studies. Choose one outcome so you can compare how different papers measure it.'}
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          generate()
        }}
        className={s.columns}
      >
        <section className={s.stack}>
          <h2>Set the boundaries</h2>
          {fields.map(([key, label, placeholder]) => (
            <label key={key}>
              {label}
              <input
                maxLength={200}
                value={scope[key]}
                placeholder={placeholder}
                required={key !== 'comparison' || experiment}
                onChange={(e) => update({ [key]: e.target.value })}
              />
            </label>
          ))}
          <details>
            <summary>Explain a concept</summary>
            <Concepts initial={experiment ? 'Baseline' : 'Outcome'} />
          </details>
        </section>
        <section className={s.stack}>
          <h2>What fits your schedule?</h2>
          <label>
            Hours available for this round
            <input
              type="number"
              min="1"
              max="500"
              required
              value={scope.hours || ''}
              onChange={(e) => update({ hours: Number(e.target.value) })}
            />
          </label>
          <label>
            Deadline (optional)
            <input
              type="date"
              min={day()}
              value={scope.deadline}
              onChange={(e) => update({ deadline: e.target.value })}
            />
          </label>
          <label>
            Other constraints
            <input
              value={scope.constraint}
              placeholder="Limited access to a lab"
              onChange={(e) => update({ constraint: e.target.value })}
            />
          </label>
          {experiment && (
            <label className={s.check}>
              <input
                type="checkbox"
                checked={scope.ready}
                onChange={(e) => update({ ready: e.target.checked })}
              />
              I have the data, permissions and tools for a pilot.
            </label>
          )}
          <div className={s.guidance} aria-live="polite">
            <h2>Working question</h2>
            {issues.map((issue) => (
              <p key={issue}>{issue}</p>
            ))}
            {valid ? (
              <p>{suggestQuestion(scope)}</p>
            ) : (
              !issues.length && (
                <p>
                  Fill in{' '}
                  {fields
                    .filter(([key]) => (experiment || key !== 'comparison') && !scope[key].trim())
                    .map(
                      ([key]) =>
                        ({
                          focus: 'the topic',
                          population: 'the setting',
                          outcome: 'the outcome',
                          comparison: 'a baseline',
                        })[key],
                    )
                    .join(', ')}
                  .
                </p>
              )
            )}
            {experiment && !scope.ready && (
              <small>Without confirmed resources, this round covers design and feasibility only.</small>
            )}
            {experiment && scope.ready && scope.hours < 4 && (
              <small>
                Time is tight. Confirm that a small pilot can fit or uncheck the resource box to plan
                only.
              </small>
            )}
            {!experiment && scope.hours < 4 && (
              <small>
                With this time budget, start with one paper and check whether a wider review is feasible.
              </small>
            )}
          </div>
          {proposal && proposal.roadmap.scope !== scope && (
            <small>
              Changing scope regenerates the suggested question and tasks. Copy any edits you want to
              keep first.
            </small>
          )}
          <button className={s.primary} disabled={!valid}>
            Preview plan <ArrowRight size={16} />
          </button>
        </section>
      </form>
    </>
  )
}

export function Milestones({
  roadmap,
  toggle,
}: {
  roadmap: Roadmap
  toggle?: (index: number) => Promise<void>
}) {
  const { scope, milestones } = roadmap
  const [pending, setPending] = useState<{ index: number; done: boolean }>()
  return (
    <div>
      <p>
        <strong>{scope.path}</strong> · {scope.hours} h · {milestones.filter((m) => m.done).length} of{' '}
        {milestones.length} complete
      </p>
      {milestones.map((m, i) => (
        <label className={s.check} key={i}>
          {toggle ? (
            <input
              type="checkbox"
              aria-label={'Task ' + (i + 1) + ' complete'}
              checked={pending?.index === i ? pending.done : m.done}
              disabled={!!pending}
              onChange={async () => {
                setPending({ index: i, done: !m.done })
                try {
                  await toggle(i)
                } finally {
                  setPending(undefined)
                }
              }}
            />
          ) : (
            <strong>{m.done ? 'Done' : 'Open'}</strong>
          )}
          <span>
            {m.task}
            <small>
              {m.minutes} min{m.due && ' · by ' + m.due}
              {!m.done && m.due && m.due < day() && ' · overdue'}
            </small>
            <small>{m.check}</small>
          </span>
        </label>
      ))}
    </div>
  )
}
