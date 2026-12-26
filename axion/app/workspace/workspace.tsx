'use client'

import Image from 'next/image'
import { useEffect, useState } from 'react'
import {
  ArrowRight,
  BookOpen,
  Check,
  Compass,
  FileText,
  PenLine,
  FlaskConical,
  FolderOpen,
  History,
  Lightbulb,
  Waypoints,
  NotebookPen,
  Plus,
  Trash2,
} from 'lucide-react'
import { ThemeToggle } from '@/components/axion/theme-toggle'
import { directions, nextSteps, now, type Plan, type Project, type View } from './model'
import { commit, projects, type Upload } from './storage'
import { Papers, type Location } from './papers'
import { Decisions, Notes } from './records'
import { Companion } from './companion'
import { ResearchCanvas } from './canvas'
import { SampleCheck } from './impact'
import { Experiments, type NewTest } from './experiments'
import { ManuscriptEditor } from './manuscript-editor'
import { Planner, Milestones } from './planner'
import { changeProgress } from './planning'
import { exportRecord } from './download'
import s from './workspace.module.css'

export type Editor = {
  p: Project
  save: (changes: Partial<Project>, files?: Upload[]) => Promise<boolean>
}
const tabs = {
  Overview: Compass,
  Papers: BookOpen,
  Notes: NotebookPen,
  Canvas: Waypoints,
  Experiments: FlaskConical,
  Decisions: History,
  Write: PenLine,
}
const lastProject = 'axion-project-v1'

export default function Workspace() {
  const [list, setList] = useState<Project[]>([])
  const [active, setActive] = useState('')
  const [ready, setReady] = useState(false)
  const [busy, setBusy] = useState(false)
  const [dirty, setDirty] = useState(false)
  const [error, setError] = useState('')
  const [view, setView] = useState<View>('Overview')
  const [target, setTarget] = useState<Location>({})
  const [editing, setEditing] = useState(false)
  const [test, setTest] = useState<NewTest>()
  const project = list.find((item) => item.id === active)

  useEffect(() => {
    projects()
      .then((rows) => {
        setList(rows.sort((a, b) => b.updated.localeCompare(a.updated)))
        setActive(localStorage.getItem(lastProject) || '')
        setReady(true)
      })
      .catch(() =>
        setError('Local storage is unavailable. Allow site storage in this browser and reload.'),
      )
  }, [])

  function go(next: View, location: Location = {}, edit = false) {
    setView(next)
    setTarget(location)
    setEditing(edit)
    document.getElementById('workspace')?.scrollTo(0, 0)
  }
  function switchTo(id: string) {
    setDirty(false)
    setTest(undefined)
    setActive(id)
    try {
      localStorage.setItem(lastProject, id)
    } catch {
      /* IndexedDB still holds the project. */
    }
    go('Overview')
    setError('')
  }
  async function write(data: Project, uploads?: Upload[], remove = false) {
    const updated = { ...data, revision: data.revision + 1, updated: now() }
    setBusy(true)
    try {
      await commit(updated, uploads, remove)
      setList((items) => [...(remove ? [] : [updated]), ...items.filter((item) => item.id !== data.id)])
      if (remove || !data.revision) switchTo(remove ? '' : updated.id)
      setError('')
      return true
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save this change.')
      document.getElementById('workspace')?.scrollTo(0, 0)
      return false
    } finally {
      setBusy(false)
    }
  }
  const editor = project && {
    p: project,
    save: (changes: Partial<Project>, files?: Upload[]) => write({ ...project, ...changes }, files),
  }

  return (
    <div id="workspace" className={s.app}>
      <header className={s.header}>
        <a className={s.brand} href="/workspace">
          <Image src="/axion-logo-mark.png" alt="" width={44} height={33} /> AXION
        </a>
        {list.length > 0 && (
          <div className={s.switcher}>
            <FolderOpen size={18} />
            <select
              aria-label="Switch project"
              value={active}
              onChange={(e) => {
                if (!dirty || window.confirm('Discard unsaved manuscript edits and switch projects?'))
                  switchTo(e.target.value)
              }}
              disabled={busy}
            >
              <option value="">New project</option>
              {list.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.topic}
                </option>
              ))}
            </select>
          </div>
        )}
        <span className={s.spacer} />
        <ThemeToggle />
        {project && (
          <button
            className={s.link}
            onClick={() => {
              if (!dirty || window.confirm('Discard unsaved manuscript edits and start a project?'))
                switchTo('')
            }}
            disabled={busy}
          >
            <Plus size={18} /> New project
          </button>
        )}
      </header>
      <main className={s.main} key={active}>
        {error && (
          <p role="alert" className={s.warning}>
            {error}
          </p>
        )}
        {!ready && !error && <p>Opening your projects…</p>}
        {ready && !editor && <Start create={write} busy={busy} />}
        {editor && (
          <>
            <nav className={s.tabs} aria-label="Project">
              {Object.entries(tabs).map(([name, Icon]) => (
                <button
                  key={name}
                  aria-current={view === name ? 'page' : undefined}
                  onClick={() => go(name as View)}
                >
                  <Icon size={17} />
                  {name}
                </button>
              ))}
            </nav>
            <Companion p={editor.p} view={view} open={(loc) => go('Papers', loc)} />
            {view === 'Overview' && <Overview {...editor} edit={editing} go={go} />}
            {view === 'Papers' && (
              <Papers
                key={JSON.stringify(target)}
                {...editor}
                target={target}
                notes={() => go('Notes')}
              />
            )}
            <div hidden={view !== 'Notes'}>
              <Notes {...editor} open={(loc) => go('Papers', loc)} decide={() => go('Decisions')} />
            </div>
            <div hidden={view !== 'Canvas'}>
              <ResearchCanvas
                {...editor}
                planTest={(basis) => {
                  if (!test) setTest({ basis })
                  go('Experiments')
                }}
                planning={!!test}
                busy={busy}
                open={(loc) => go('Papers', loc)}
                decide={() => go('Decisions')}
              />
            </div>
            <div hidden={view !== 'Experiments'}>
              <Experiments
                {...editor}
                start={test}
                setStart={setTest}
                busy={busy}
                open={(loc) => go('Papers', loc)}
                canvas={() => go('Canvas')}
                decisions={() => go('Decisions')}
              />
            </div>
            <div hidden={view !== 'Decisions'}>
              <Decisions {...editor} open={(loc) => go('Papers', loc)} />
            </div>
            <div hidden={view !== 'Write'}>
              <ManuscriptEditor
                {...editor}
                dirty={dirty}
                setDirty={setDirty}
                busy={busy}
                active={view === 'Write'}
                open={(loc) => go('Papers', loc)}
                experiments={() => go('Experiments')}
                decisions={() => go('Decisions')}
              />
            </div>
            <footer className={s.footer}>
              <span role="status">
                {busy
                  ? 'Saving…'
                  : 'Saved in this browser · ' + new Date(editor.p.updated).toLocaleString()}
              </span>
              <details>
                <summary>Private project record</summary>
                <p>
                  Includes your draft, notes, pins and decision history. Keep original PDFs separately.
                </p>
                <button
                  className={s.link}
                  disabled={busy || dirty}
                  onClick={() => exportRecord(editor.p)}
                >
                  Download private JSON
                </button>
              </details>
              <button
                className={s.link}
                disabled={busy}
                onClick={() => {
                  if (
                    window.confirm(
                      'Permanently delete “' +
                        editor.p.topic +
                        '” and its papers, notes and decisions from this browser?',
                    )
                  )
                    void write(editor.p, [], true)
                }}
              >
                <Trash2 size={15} /> Delete project
              </button>
            </footer>
          </>
        )}
      </main>
    </div>
  )
}

function Start({ create, busy }: { create: (p: Project) => Promise<boolean>; busy: boolean }) {
  const [existing, setExisting] = useState(false)
  const [topic, setTopic] = useState('')
  const [draft, setDraft] = useState('')
  const [constraint, setConstraint] = useState('')
  const [plan, setPlan] = useState<Plan>()
  const [guided, setGuided] = useState(false)
  const choices = directions(topic, constraint)
  const title = topic.trim() || draft.trim().slice(0, 80)
  const initial = {
    question: 'What evidence supports this claim, and where are its limits?',
    why: 'Check the source before you decide what to keep.',
    task: 'Open the cited paper and pin the passage or table behind your claim.',
    date: now(),
    constraint,
  }
  function start(chosen: Plan) {
    void create({
      id: crypto.randomUUID(),
      topic: title,
      draft: existing ? draft.trim() : '',
      revision: 0,
      updated: now(),
      plans: [chosen],
      taskDone: false,
      papers: [],
      notes: [],
      decisions: [],
    })
  }
  if (plan && guided)
    return <Planner plan={plan} topic={topic} save={start} busy={busy} cancel={() => setGuided(false)} />
  if (plan)
    return (
      <div className={s.welcome}>
        <h1>Shape your question</h1>
        <p>Pick a starting point for “{topic.trim()}”. Edit it to fit your time and resources.</p>
        <div className={s.columns}>
          <div>
            {choices.map((choice, i) => (
              <button
                key={i}
                className={s.option}
                aria-pressed={plan.question === choice.question}
                onClick={() => setPlan({ ...choice, constraint, date: now() })}
              >
                <strong>{['Compare findings', 'Examine methods', 'Explore limits'][i]}</strong>
                {choice.question}
              </button>
            ))}
            <button className={s.link} onClick={() => setPlan(undefined)}>
              Back to topic
            </button>
          </div>
          <PlanForm
            plan={plan}
            key={plan.date}
            submit="Create project"
            busy={busy}
            onSave={start}
            guide={(draft) => {
              setPlan(draft)
              setGuided(true)
            }}
          />
        </div>
      </div>
    )
  return (
    <div className={s.start}>
      <section>
        <h1>{existing ? 'Bring your work' : 'What makes you curious?'}</h1>
        <p>
          {existing
            ? 'Start with one claim you want to check. You can add the papers next.'
            : 'Start with an interest. We’ll turn it into a question you can investigate.'}
        </p>
        <div className={s.modes}>
          <button aria-pressed={!existing} onClick={() => setExisting(false)}>
            <Lightbulb size={17} /> I have an idea
          </button>
          <button aria-pressed={existing} onClick={() => setExisting(true)}>
            <FileText size={17} /> I have a draft
          </button>
        </div>
        <form
          className={s.stack}
          onSubmit={(e) => {
            e.preventDefault()
            if (existing) start(initial)
            else setPlan({ ...choices[0], constraint, date: now() })
          }}
        >
          <label>
            {existing ? 'Project title (optional)' : 'Topic or question'}
            <input
              value={topic}
              maxLength={200}
              required={!existing}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="How AI solves maths problems"
            />
          </label>
          {existing && (
            <label>
              Draft claim
              <textarea
                required
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                placeholder="Paste a sentence from your paper or proposal."
              />
            </label>
          )}
          <label>
            Deadline or constraint (optional)
            <input
              value={constraint}
              onChange={(e) => setConstraint(e.target.value)}
              placeholder="Three weeks, no access to a GPU"
            />
          </label>
          <button className={s.primary} disabled={busy || !(existing ? draft : topic).trim()}>
            {existing ? 'Start review' : 'Explore questions'} <ArrowRight size={17} />
          </button>
        </form>
        <small>Saved on this browser profile only. Clearing site data removes your projects.</small>
      </section>
      <SampleCheck />
    </div>
  )
}

function PlanForm({
  plan,
  onSave,
  submit,
  busy,
  guide,
}: {
  plan: Plan
  onSave: (plan: Plan) => void
  submit: string
  busy?: boolean
  guide: (value: Plan) => void
}) {
  const [value, setValue] = useState(plan)
  return (
    <form
      className={s.stack}
      onSubmit={(e) => {
        e.preventDefault()
        onSave({ ...value, roadmap: undefined, date: now() })
      }}
    >
      <button type="button" className={s.link} onClick={() => guide(value)}>
        Guide me through a plan <ArrowRight size={16} />
      </button>
      {value.roadmap && (
        <small>Saving manually starts a single-task plan. Your guided checklist stays in history.</small>
      )}
      {(['question', 'why', 'task', 'constraint'] as const).map((key, i) => (
        <label key={key}>
          {
            ['Working question', 'Why this approach', 'Next task', 'Deadline or constraint (optional)'][
              i
            ]
          }
          <textarea
            rows={2}
            value={value[key]}
            required={key !== 'constraint'}
            onChange={(e) => setValue({ ...value, [key]: e.target.value })}
          />
        </label>
      ))}
      <button
        disabled={busy || !value.question.trim() || !value.why.trim() || !value.task.trim()}
        className={s.primary}
      >
        {submit}
        <ArrowRight size={17} />
      </button>
    </form>
  )
}

function Overview({
  p,
  save,
  go,
  edit,
}: Editor & { go: (view: View, location?: Location, edit?: boolean) => void; edit: boolean }) {
  const [short, setShort] = useState(false)
  const [guided, setGuided] = useState<Plan>()
  const [manual, setManual] = useState<Plan>()
  const [index, setIndex] = useState(0)
  const plan = p.plans[0]
  const options = nextSteps(p, short)
  const step = options[index % options.length]
  const last = p.decisions[0]
  async function revise(next: Plan) {
    if (await save({ plans: [next, ...p.plans], taskDone: false })) {
      setGuided(undefined)
      setManual(undefined)
      setIndex(0)
      setShort(false)
      go('Overview')
    }
  }
  if (guided)
    return (
      <Planner
        p={p}
        topic={p.topic}
        plan={guided}
        cancel={() => {
          setManual(guided)
          setGuided(undefined)
          go('Overview', {}, true)
        }}
        save={revise}
      />
    )
  if (edit)
    return (
      <div className={s.columns}>
        <section>
          <h1>Revise your plan</h1>
          <p>The current plan stays in your project history.</p>
          <button
            className={s.link}
            onClick={() => {
              setManual(undefined)
              go('Overview')
            }}
          >
            Cancel
          </button>
        </section>
        <PlanForm plan={manual ?? plan} guide={setGuided} submit="Save revision" onSave={revise} />
      </div>
    )
  return (
    <>
      <h1 className={s.question}>{plan.question}</h1>
      <div className={s.columns}>
        <section className={s.guidance}>
          <div className={s.row}>
            <h2>Next step</h2>
            <button
              className={s.link}
              aria-pressed={short}
              onClick={() => {
                setShort(!short)
                setIndex(0)
              }}
            >
              {short ? 'Show full task' : 'I have 5 minutes'}
            </button>
          </div>
          <h3>{step.title}</h3>
          <p>{step.why}</p>
          <div className={s.actions}>
            <button
              className={s.primary}
              onClick={() =>
                go(step.view, { search: step.search, discover: step.discover }, step.view === 'Overview')
              }
            >
              {step.action}
              <ArrowRight size={16} />
            </button>
            <button className={s.link} onClick={() => setIndex(index + 1)}>
              Another suggestion
            </button>
          </div>
          <small>Local guidance based on your saved project. Check scientific claims yourself.</small>
        </section>
        <section>
          <div className={s.row}>
            <h2>Research plan</h2>
            <button className={s.link} onClick={() => go('Overview', {}, true)}>
              Edit plan
            </button>
          </div>
          <button
            className={s.link}
            onClick={() => {
              setGuided(plan)
              document.getElementById('workspace')?.scrollTo(0, 0)
            }}
          >
            {plan.roadmap ? 'Plan another round' : 'Guide me through a plan'} <ArrowRight size={16} />
          </button>
          {step.why !== plan.why && <p>{plan.why}</p>}
          {p.draft && <p>Check your wording against the cited study and record any caveats.</p>}
          {plan.constraint && (
            <p>
              <strong>Constraint</strong> · {plan.constraint}
            </p>
          )}
          {plan.roadmap ? (
            <Milestones
              roadmap={plan.roadmap}
              toggle={async (i) => {
                const updated = changeProgress(plan, i)
                if (
                  await save({
                    plans: [updated, ...p.plans.slice(1)],
                    taskDone: updated.roadmap!.milestones.every((m) => m.done),
                  })
                ) {
                  setShort(false)
                  setIndex(0)
                }
              }}
            />
          ) : (
            <label className={s.check}>
              <input
                type="checkbox"
                checked={p.taskDone}
                onChange={() => void save({ taskDone: !p.taskDone })}
              />
              {step.title === plan.task ? 'Mark this task complete' : plan.task}
            </label>
          )}
          <details>
            <summary>How to check a source</summary>
            <p>
              Open the original page. Identify the methods, comparison group and units. For a table,
              follow the row and column labels to the same cell. Note which parts of your question the
              paper leaves open.
            </p>
          </details>
          {p.plans.length > 1 && (
            <details>
              <summary>Previous plans ({p.plans.length - 1})</summary>
              {p.plans.slice(1).map((item) => (
                <article key={item.date}>
                  <small>{new Date(item.date).toLocaleString()}</small>
                  <strong>{item.question}</strong>
                  <p>{item.why}</p>
                  {item.roadmap ? <Milestones roadmap={item.roadmap} /> : <p>{item.task}</p>}
                  <p>{item.constraint}</p>
                </article>
              ))}
            </details>
          )}
        </section>
      </div>
      <div className={s.columns}>
        <section>
          <h2>{last ? 'Last decision' : p.draft ? 'Your draft' : 'Project record'}</h2>
          <p>
            {last
              ? last.wording || last.claim
              : p.draft || 'Save a passage, observation or open question as you read.'}
          </p>
          {last && (
            <p>
              <strong>{last.outcome}</strong> · {last.reason}
            </p>
          )}
          <button className={s.link} onClick={() => go(last || p.draft ? 'Decisions' : 'Notes')}>
            {last || p.draft ? 'Open decisions' : 'Start a note'} <ArrowRight size={15} />
          </button>
        </section>
        <section>
          <h2>In this project</h2>
          {(['Papers', 'Notes', 'Decisions'] as const).map((v, i) => (
            <button key={v} className={s.item} onClick={() => go(v)}>
              {v}
              {i === 2 ? ' & revisions' : ''}
              <span>{[p.papers, p.notes, p.decisions][i].length}</span>
            </button>
          ))}
          {p.taskDone && (
            <small>
              <Check size={14} /> Planned task complete
            </small>
          )}
        </section>
      </div>
    </>
  )
}
