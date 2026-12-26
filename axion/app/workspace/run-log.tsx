import { useState } from 'react'
import { ArrowRight, Download } from 'lucide-react'
import { now } from './model'
import {
  batchIssue,
  changeUnit,
  compactNumber,
  displayNumber,
  logRuns,
  pairedSummary,
  parseRuns,
  plannedRows,
  resultStatement,
  type Experiment,
  type Pair,
  type Protocol,
} from './experiment'
import { downloadText } from './download'
import s from './workspace.module.css'
import x from './experiments.module.css'

type Props = {
  test: Experiment
  left: number
  current: boolean
  busy: boolean
  update: (value: Experiment) => Promise<boolean>
  decisions: () => void
}
const blank = { run: '', baseline: '', test: '' }
function PairTable({ rows, plan }: { rows: Pair[]; plan: Protocol }) {
  return (
    <div className={x.table}>
      <table>
        <caption>
          {plan.metric} · {plan.unit}
        </caption>
        <thead>
          <tr>
            <th>Run</th>
            <th>Baseline</th>
            <th>Test</th>
            <th>Gain</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.run}>
              <th scope="row">{r.run}</th>
              <td>{r.baseline}</td>
              <td>{r.test}</td>
              <td>{displayNumber(pairedSummary(plan, [r])!.improvement)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function Results({ rows, plan, extra = false }: { rows: Pair[]; plan: Protocol; extra?: boolean }) {
  const summary = pairedSummary(plan, rows)
  if (!summary) return null
  const complete = summary.count === Number(plan.pairs)
  const unit = changeUnit(plan)
  return (
    <section className={x.results}>
      <small>
        {extra ? 'Exploratory' : complete ? 'Planned result' : 'In progress'} · {summary.count}{' '}
        {summary.count === 1 ? 'pair' : 'pairs'}
      </small>
      <h2>
        {extra
          ? 'Separate from planned result'
          : !complete
            ? 'More pairs needed'
            : summary.met
              ? 'Threshold met'
              : 'Threshold missed'}
      </h2>
      <p className={x.value}>
        {summary.improvement > 0 ? '+' : ''}
        {compactNumber(summary.improvement)} <span>{unit}</span>
      </p>
      <div className={x.duo}>
        <div>
          <small>Baseline · {plan.baseline}</small>
          <b>
            {compactNumber(summary.baseline)} {plan.unit}
          </b>
        </div>
        <div>
          <small>Test · {plan.treatment}</small>
          <b>
            {compactNumber(summary.test)} {plan.unit}
          </b>
        </div>
      </div>
      <details>
        <summary>Inspect calculation</summary>
        <p>Gain = {summary.difference}. Positive values favor the test method.</p>
        <PairTable rows={rows} plan={plan} />
        <p>
          Mean gain = {displayNumber(summary.total)} ÷ {summary.count} ={' '}
          {displayNumber(summary.improvement)} {unit}.
        </p>
        {!extra && (
          <p>
            Minimum gain · {plan.minimum} {unit}. Each pair has equal weight. Values are rounded for
            display. The threshold uses the full sum.
          </p>
        )}
        <small>Descriptive comparison only. This does not establish significance or causation.</small>
      </details>
    </section>
  )
}

function Entry({ test, left, busy, update }: Props) {
  const [pair, setPair] = useState(blank)
  const [notes, setNotes] = useState('')
  const [file, setFile] = useState<{ name: string; rows: Pair[] }>()
  const [error, setError] = useState('')
  const [reading, setReading] = useState(false)
  const plan = test.protocol
  const rows = file?.rows ?? [pair]
  const issue = batchIssue(test, rows)
  async function load(input: File) {
    setReading(true)
    setError('')
    setFile(undefined)
    try {
      if (input.size > 256000) throw new Error('Choose a CSV under 256 KB.')
      const parsed = parseRuns(await input.text())
      const problem = batchIssue(test, parsed)
      if (problem) throw new Error(problem)
      setFile({ name: input.name, rows: parsed })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not read this file.')
    } finally {
      setReading(false)
    }
  }
  async function record() {
    if (issue || busy || reading || !notes.trim()) return
    const updated = logRuns(test, rows, file?.name || 'Manual entry', notes, now())
    if (await update(updated)) {
      setPair(blank)
      setNotes('')
      setFile(undefined)
      setError('')
    }
  }
  return (
    <form
      className={s.stack}
      onSubmit={(e) => {
        e.preventDefault()
        void record()
      }}
    >
      <p>
        Enter {plan.metric} in {plan.unit} for both methods. Use the same run ID for a matched pair.
      </p>
      {!file && (
        <>
          <label>
            Run ID
            <input
              value={pair.run}
              placeholder="seed-01"
              onChange={(e) => setPair({ ...pair, run: e.target.value.trim() })}
            />
          </label>
          <div className={x.duo}>
            <label>
              Baseline · {plan.baseline}
              <input
                inputMode="decimal"
                value={pair.baseline}
                onChange={(e) => setPair({ ...pair, baseline: e.target.value.trim() })}
              />
            </label>
            <label>
              Test · {plan.treatment}
              <input
                inputMode="decimal"
                value={pair.test}
                onChange={(e) => setPair({ ...pair, test: e.target.value.trim() })}
              />
            </label>
          </div>
          {issue && Object.values(pair).every(Boolean) && <small role="alert">{issue}</small>}
          <details>
            <summary>Import paired CSV</summary>
            <p>
              Use three columns in this order. Values must use the protocol unit. Limit 1,000 pairs and
              256 KB.
            </p>
            <button
              type="button"
              className={s.link}
              onClick={() => downloadText('axion-runs.csv', 'run,baseline,test\r\n')}
            >
              <Download size={16} /> Download CSV header
            </button>
            <label>
              Choose results CSV
              <input
                type="file"
                accept=".csv,text/csv"
                disabled={reading || busy}
                onChange={(e) => {
                  const input = e.target.files?.[0]
                  e.target.value = ''
                  if (input) void load(input)
                }}
              />
            </label>
            <small>run,baseline,test</small>
            {error && <p role="alert">{error}</p>}
          </details>
        </>
      )}
      {file && (
        <>
          <b>
            Preview · {file.name} · {file.rows.length} pairs
          </b>
          <PairTable rows={file.rows} plan={plan} />
          <button type="button" className={s.link} onClick={() => setFile(undefined)}>
            Discard import
          </button>
        </>
      )}
      <label>
        {left ? 'Run settings and deviations' : 'Why explore these extra runs?'}
        <textarea
          rows={2}
          value={notes}
          required
          placeholder={
            left ? 'Data version, seeds, changes or “As planned”' : 'Which assumption changed?'
          }
          onChange={(e) => setNotes(e.target.value)}
        />
      </label>
      <small>Check both values before saving. Logged observations stay in the record.</small>
      <button className={s.primary} disabled={busy || reading || !!issue || !notes.trim()}>
        {left ? (file ? 'Save imported pairs' : 'Save pair') : 'Save exploratory results'}
      </button>
    </form>
  )
}

function Interpret({ test, current, update, busy, decisions }: Props) {
  const latest = test.findings[0]
  const [conclusion, setConclusion] = useState(latest?.conclusion || '')
  const [limitation, setLimitation] = useState(latest?.limitation || '')
  const [share, setShare] = useState(false)
  const [editing, setEditing] = useState(!latest || latest.batchCount !== test.batches.length)
  const published = current && latest?.share && latest.batchCount === test.batches.length
  async function save() {
    if (!conclusion.trim() || !limitation.trim() || busy) return
    const finding = {
      date: now(),
      conclusion: conclusion.trim(),
      limitation: limitation.trim(),
      share: current && share,
      batchCount: test.batches.length,
    }
    if (await update({ ...test, findings: [finding, ...test.findings] })) {
      setEditing(false)
      setShare(false)
    }
  }
  if (!editing && latest)
    return (
      <div className={s.stack}>
        <h2>Your interpretation</h2>
        <p>{latest.conclusion}</p>
        <p>
          <b>Limitations</b> · {latest.limitation}
        </p>
        <small>{published ? 'In supervisor brief' : 'Private'}</small>
        <div className={s.actions}>
          <button className={s.link} onClick={() => setEditing(true)}>
            Revise interpretation
          </button>
          <button className={s.link} onClick={decisions}>
            Decisions and brief <ArrowRight size={15} />
          </button>
        </div>
        {test.findings.length > 1 && (
          <details>
            <summary>Earlier interpretations</summary>
            {test.findings.slice(1).map((f) => (
              <p key={f.date}>
                {new Date(f.date).toLocaleString()} · {f.conclusion} · {f.limitation}
              </p>
            ))}
          </details>
        )}
      </div>
    )
  return (
    <form
      className={s.stack}
      onSubmit={(e) => {
        e.preventDefault()
        void save()
      }}
    >
      <h2>What can you conclude?</h2>
      {latest && latest.batchCount !== test.batches.length && (
        <p>New exploratory data. Review the interpretation before sharing it again.</p>
      )}
      <label>
        Interpretation
        <textarea
          required
          value={conclusion}
          onChange={(e) => setConclusion(e.target.value)}
          placeholder="What did the planned test show?"
        />
      </label>
      <label>
        Limitations
        <textarea
          required
          value={limitation}
          onChange={(e) => setLimitation(e.target.value)}
          placeholder="What remains uncertain?"
        />
      </label>
      {current && (
        <label className={s.check}>
          <input type="checkbox" checked={share} onChange={(e) => setShare(e.target.checked)} />
          Include question, hypotheses, controls, result summaries, interpretation and limitations in the
          supervisor brief
        </label>
      )}
      <small>Materials, filenames, individual runs and run notes stay private.</small>
      <button className={s.primary} disabled={busy || !limitation.trim() || !conclusion.trim()}>
        Save interpretation
      </button>
    </form>
  )
}

export function RunLog(props: Props) {
  const { test, busy, update, left } = props
  const plan = test.protocol
  const planned = plannedRows(test)
  if (!test.started)
    return (
      <section className={s.stack}>
        <h2>Ready to run</h2>
        <p>
          Run {plan.baseline} and {plan.treatment} on the same inputs outside Axion. Record {plan.metric}{' '}
          in {plan.unit} for each pair, including results that miss the threshold.
        </p>
        <button
          className={s.primary}
          disabled={busy}
          onClick={() => void update({ ...test, started: now() })}
        >
          Start run log
        </button>
        <small>Records the start time locally. Axion does not run models or submit jobs.</small>
      </section>
    )
  return (
    <section className={s.stack}>
      <div className={s.row}>
        <h2>{left ? 'Run log' : 'Analysis'}</h2>
        <b>
          {planned.length} of {plan.pairs} {Number(plan.pairs) === 1 ? 'pair' : 'pairs'}
        </b>
      </div>
      <progress
        className={x.progress}
        value={planned.length}
        max={Number(plan.pairs)}
        aria-label="Planned runs completed"
      />
      <Results rows={planned} plan={plan} />
      {!!test.batches.length && (
        <details>
          <summary>Run history ({test.batches.length})</summary>
          {test.batches.map((batch, i) => (
            <article key={i}>
              <small>
                {batch.exploratory ? 'Exploratory' : 'Planned'} · {new Date(batch.date).toLocaleString()}{' '}
                · {batch.origin}
              </small>
              <p>{batch.notes}</p>
              <PairTable rows={batch.rows} plan={plan} />
            </article>
          ))}
        </details>
      )}
      {left ? (
        <Entry {...props} />
      ) : (
        <>
          {test.batches.map(
            (batch, i) => batch.exploratory && <Results key={i} rows={batch.rows} plan={plan} extra />,
          )}
          <Interpret {...props} key={test.batches.length} />
          <details key={'extra' + test.batches.length}>
            <summary>Add exploratory runs</summary>
            <p>
              Additional runs stay separate from the locked analysis. Saving them pauses sharing until
              you review the interpretation.
            </p>
            <Entry {...props} />
          </details>
          <button
            className={s.link}
            onClick={() => downloadText('axion-planned-result.txt', resultStatement(test))}
          >
            <Download size={16} /> Download planned summary
          </button>
        </>
      )}
    </section>
  )
}
