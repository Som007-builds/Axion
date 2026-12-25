'use client'

import Image from 'next/image'
import { useState } from 'react'
import { ArrowDownToLine, ArrowRight, ArrowUpRight, BookOpen, ChevronDown, RotateCcw } from 'lucide-react'
import { ThemeToggle } from '@/components/axion/theme-toggle'
import { brief, pdf, plan, question, revision, rule, simulation, sources } from './evidence'
import styles from './investigation.module.css'

function ReasoningPaths({ count }: { count: 1 | 40 }) {
  return (
    <svg viewBox="0 0 400 126" aria-hidden="true" className={styles.paths}>
      {Array.from({ length: count }, (_, index) => {
        const y = count === 1 ? 63 : 6 + index * 114 / (count - 1)
        return (
          <path key={index} d={`M10 63 C100 63 85 ${y} 194 ${y} S300 63 390 63`}
            fill="none" stroke="currentColor" strokeWidth={count === 1 ? 2.5 : 1.15} />
        )
      })}
      <circle cx="10" cy="63" r="7" fill="var(--cg-paper)" stroke="currentColor" strokeWidth="3" />
      <circle cx="390" cy="63" r="8" fill="currentColor" />
    </svg>
  )
}

function Evidence() {
  const [selected, select] = useState<number | null>(0)
  return (
    <aside className={styles.evidence} aria-label="Source passages">
      <h2><BookOpen size={20} aria-hidden /> Evidence <small>3 papers</small></h2>
      {sources.map((source, i) => {
        const open = selected === i
        return (
          <div className={styles.source} key={source.version}>
            <h3>
              <button type="button" aria-expanded={open} aria-controls={source.version}
                onClick={() => select(open ? null : i)}>
                <span>{source.label}<small>{source.author} · p. {source.page}</small></span>
                <ChevronDown size={18} aria-hidden />
              </button>
            </h3>
            <div id={source.version} hidden={!open}>
              <blockquote>“{source.quote}”</blockquote>
              <p>{source.interpretation}</p>
              <a href={pdf(source)} target="_blank" rel="noopener noreferrer" title={source.title}>
                Open PDF · {source.location} <ArrowUpRight size={16} aria-hidden />
              </a>
            </div>
          </div>
        )
      })}
    </aside>
  )
}

export function Investigation() {
  const [updated, setUpdated] = useState(false)
  const [showPlan, setShowPlan] = useState(false)
  return (
    <div className={styles.viewport}>
      <header className={styles.header}>
        <div className={styles.brand}>
          <Image src="/axion-logo-mark.png" alt="" width={44} height={33} />
          AXION
        </div>
        <span className={styles.mode}>Guided example</span>
        <ThemeToggle />
        <a className={styles.download} href={`data:text/markdown;charset=utf-8,${encodeURIComponent(brief(updated))}`}
          download={`axion-${updated ? 'simulated-review' : 'experiment-plan'}.md`}>
          <ArrowDownToLine size={16} aria-hidden /> Export brief
        </a>
      </header>

      <main className={styles.main}>
        <h1>One answer <em>or forty?</em></h1>
        <p className={styles.question}>{question}</p>
        <div className={styles.spread}>
          <article className={styles.article}>
            <figure className={styles.figure}>
              <figcaption>
                <span>Math accuracy · GSM8K</span><span>PaLM-540B · Wang et al., Table 2</span>
              </figcaption>
              {([1, 40] as const).map((count, i) => (
                <div key={count} className={styles.row}>
                  <div>
                    <strong>{i ? 'Majority vote' : 'Greedy decoding'}</strong>
                    <small>{i ? '40 sampled paths' : '1 reasoning path'}</small>
                  </div>
                  <ReasoningPaths count={count} />
                  <div className={styles.score}>{i ? '74.4' : '56.5'}<span>%</span></div>
                </div>
              ))}
            </figure>
            <section className={styles.analysis}>
              <h2>Why the 17.9-point gain needs a second test</h2>
              <p>Voting improved accuracy, but it also used 40 attempts per question.
                To isolate the benefit of voting, give both methods the same spending limit.</p>
              <button className={styles.planButton} aria-expanded={showPlan} aria-controls="plan"
                onClick={() => setShowPlan(!showPlan)}>
                {showPlan ? 'Hide experiment plan' : 'Inspect experiment plan'} <ChevronDown size={17} aria-hidden />
              </button>
              <div id="plan" hidden={!showPlan} className={styles.plan}>
                <p>{plan}</p><p><strong>Proposed decision rule. </strong>{rule}</p>
              </div>
            </section>
            <section className={styles.decision} aria-label="Decision review">
              <div aria-live="polite" aria-atomic="true">
                {updated ? (
                  <>
                    <h2>Simulated result · +1 point</h2>
                    <p>{simulation}</p>
                    <h3>What changes</h3>
                    <p>{revision}</p>
                    <h3>What still holds</h3>
                    <p>The published 17.9-point gain applies to the original setup. The fictional pilot tests a different budget.</p>
                  </>
                ) : (
                  <>
                    <h2>Before your thesis review</h2>
                    <p>Keep the published accuracy claim. For your own study, require a gain of at least 3 points under the same spending cap before choosing voting.</p>
                  </>
                )}
              </div>
              <button type="button" aria-pressed={updated} onClick={() => setUpdated(!updated)}>
                {updated ? <>Reset example <RotateCcw size={16} aria-hidden /></> :
                  <>Simulate a new result <ArrowRight size={17} aria-hidden /></>}
              </button>
            </section>
          </article>
          <Evidence />
        </div>
        <footer>Curated from three papers. The experiment is illustrative. No live models or private project data are used.</footer>
      </main>
    </div>
  )
}
