import { useRef, useState } from 'react'
import { Concepts } from './concepts'
import type { Location } from './papers'
import { ChevronDown, Compass } from 'lucide-react'
import { decisionHeads, nextSteps, type Project, type View } from './model'
import s from './workspace.module.css'

const prompts = [
  'What should I check?',
  'What changed?',
  'Where is evidence missing?',
  'Explain a concept',
] as const

export function Companion({ p, view, open }: { p: Project; view: View; open: (loc: Location) => void }) {
  const panel = useRef<HTMLDetailsElement>(null)
  const [mode, setMode] = useState(0)
  const decisions = decisionHeads(p)
  const last = decisions[0]
  const pins = p.notes.filter((n) => n.pin)
  const uncited = decisions.filter((d) => !pins.some((n) => d.sources.includes(n.id)))
  const unresolved = decisions.filter((d) => d.outcome === 'Unresolved')
  const unlinked = pins.filter((n) => !decisions.some((d) => d.sources.includes(n.id)))
  const unreadable = p.papers.reduce((n, paper) => n + paper.pages.filter((page) => !page).length, 0)
  const context = {
    Write:
      'Check one claim at a time. Read the original page, confirm its scope and include negative results. Review the exported text before submission.',
    Experiments:
      'Change one thing at a time. Record the same metric for both methods on each matched run. Decide how much improvement would matter before looking at results.',
    Canvas:
      'Use separate papers. Check what each number measures, which examples were tested and what resources each method used. Leave a comparison unresolved if the evidence is missing.',
    Overview: nextSteps(p, false)[0].why,
    Papers: p.papers.length
      ? 'Read the page around the match. Identify the outcome, units and comparison group before pinning a passage.'
      : 'Add a paper that reports a result relevant to your question. A review can help you find the original study.',
    Notes: pins.length
      ? 'Separate what the source reports from your interpretation. Write down one condition where it might change.'
      : 'Write what would change your mind. You can pin the original page in Papers when you find it.',
    Decisions: last
      ? 'Compare your latest decision with the condition you set for reopening it. ' + last.reopen
      : 'Keep your wording as narrow as the evidence. If a comparison is missing, record the decision as unresolved and name what to check next.',
  }
  return (
    <details ref={panel} className={s.companion}>
      <summary>
        <Compass size={17} /> Research companion <ChevronDown size={16} />
      </summary>
      <div className={s.actions}>
        {prompts.map((label, i) => (
          <button key={label} className={s.link} aria-pressed={mode === i} onClick={() => setMode(i)}>
            {label}
          </button>
        ))}
      </div>
      {mode === 0 && (
        <>
          <strong>{last?.wording || last?.claim || p.draft || p.plans[0].question}</strong>
          <p>{context[view]}</p>
          {p.plans[0].constraint && <p>Keep in mind — {p.plans[0].constraint}</p>}
        </>
      )}
      {mode === 1 && (
        <>
          {p.plans.length > 1 && <p>Previous question — {p.plans[1].question}</p>}
          <p>Current question — {p.plans[0].question}</p>
          {last ? (
            <>
              <p>
                Last decision — {last.outcome} · {last.reason}
              </p>
              <p>
                {pins.filter((n) => n.date > last.date).length} source pins added since that decision.
                Check their relevance before changing it.
              </p>
            </>
          ) : (
            <p>You have saved {pins.length} source pins. Your first decision is still open.</p>
          )}
        </>
      )}
      {mode === 2 && (
        <>
          <p>
            {pins.length
              ? unlinked.length + ' pins have no current decision attached.'
              : 'No source pages pinned yet. Find an original result behind your question.'}
          </p>
          {unreadable > 0 && (
            <p>{unreadable} PDF pages have no extracted text. Check these pages manually.</p>
          )}
          {uncited.length > 0 && (
            <p>
              {uncited.length} decisions have no linked source. Start with “{uncited[0].claim}”
            </p>
          )}
          {unresolved.length > 0 && <p>Open check — {unresolved[0].reopen}</p>}
          <p>Would you reach the same conclusion with a different dataset, population or budget?</p>
        </>
      )}
      {mode === 3 && (
        <Concepts
          p={p}
          open={(loc) => {
            if (panel.current) panel.current.open = false
            open(loc)
          }}
        />
      )}
      {mode !== 3 && (
        <small>
          This local guide checks saved links and history. Scientific interpretation is yours.
        </small>
      )}
    </details>
  )
}
