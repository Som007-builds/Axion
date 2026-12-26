import { useState } from 'react'
import { matches, type Project } from './model'
import type { Location } from './papers'
import s from './workspace.module.css'

// Authored teaching examples. Never infer a definition or a scientific finding from a text match.
const lessons = [
  [
    'Outcome',
    'The result you care about. A metric describes how you measure it.',
    'For a reading tool, comprehension is an outcome. A quiz score is one way to measure it.',
    'What observation would answer your question?',
  ],
  [
    'Baseline',
    'The reference point for judging a change.',
    'Compare a new search method with the existing search method using the same queries.',
    'Which realistic alternative would someone use today?',
  ],
  [
    'Scope',
    'The boundary around what you can investigate or claim.',
    'A test on English abstracts leaves full papers and other languages open.',
    'Which group, task or dataset can you study with the time you have?',
  ],
  [
    'Literature review',
    'An examination of published work organised around a question.',
    'Group studies by how they measured comprehension, then compare results within each group.',
    'Which studies would you include or exclude, and why?',
  ],
  [
    'Hypothesis',
    'A proposed explanation or prediction that evidence could challenge.',
    'You predict that a glossary helps beginners answer more questions correctly.',
    'Which result would make you revise your prediction?',
  ],
  [
    'Control',
    'A comparison condition or a factor kept constant so a difference is easier to interpret.',
    'Give both groups the same reading time. Only one group gets the glossary.',
    'What else could explain the difference?',
  ],
  [
    'Confounder',
    'A factor that can distort a comparison because it influences both exposure and outcome.',
    'More experienced students may use a tool more often and score higher even without it.',
    'Which prior differences could affect both groups and outcomes?',
  ],
  [
    'Metric',
    'A precise rule for turning observations into a measurement.',
    'Count correct answers and divide by the number attempted. State how skipped answers count.',
    'Are all studies using the same units and denominator?',
  ],
  [
    'Accuracy',
    'The fraction of predictions that are correct. It can hide errors on uncommon cases.',
    'With 95 negatives in 100 examples, predicting negative every time is 95% accurate and misses all five positives.',
    'Which mistakes matter most?',
  ],
  [
    'Precision',
    'Of the items marked positive, the fraction that really are positive.',
    'If six of eight recommended papers are relevant, precision is 6/8 or 75%.',
    'Who judged whether each selected item was relevant?',
  ],
  [
    'Recall',
    'Of all relevant items, the fraction that were found.',
    'If six of ten known relevant papers were found, recall is 6/10 or 60%.',
    'How did you establish the total number of relevant items?',
  ],
  [
    'F1 score',
    'The harmonic mean of precision and recall. It gives a low score when either is low.',
    'For 75% precision and 60% recall, F1 is about 66.7%.',
    'Does the study average scores across classes or pool predictions?',
  ],
  [
    'Dataset split',
    'A partition of data into groups for different purposes, such as training, tuning and testing.',
    'Hold out a test set until the model and settings are fixed.',
    'Did the teams evaluate on the same test examples?',
  ],
  [
    'Data leakage',
    'Information that would be unavailable during real use influences model training or evaluation.',
    'Copies of test questions in training data can make a result look better than it generalises.',
    'Could related records occur on both sides of the split?',
  ],
  [
    'Reproducibility',
    'The ability to obtain consistent results using the same data and procedure.',
    'Save the code version, inputs, parameters and random seed alongside a run.',
    'What would a classmate need to repeat your analysis?',
  ],
  [
    'DOI',
    'A digital object identifier points to a registered work. It does not establish quality.',
    'A publisher may register a DOI for a paper and a separate one for its correction.',
    'Does the version you read match the work you intend to cite?',
  ],
  [
    'Ablation',
    'A comparison that removes or changes one component to examine its contribution.',
    'Run a retrieval system with and without reranking, keeping inputs and budgets fixed.',
    'What exactly changed between runs?',
  ],
  [
    'Sample size',
    'The number of observations included in an analysis. Repeated observations may depend on each other.',
    'Ten answers from one student are ten responses from one participant.',
    'Which unit is independent in this study?',
  ],
] as const

export function Concepts({
  p,
  open,
  initial = '',
}: {
  p?: Project
  open?: (location: Location) => void
  initial?: string
}) {
  const [query, setQuery] = useState(initial)
  const term = query.trim().toLowerCase()
  const context = [p?.topic, p?.draft, p?.plans[0].question, p?.plans[0].task].join(' ').toLowerCase()
  const options = lessons
    .filter(([name]) => name.toLowerCase().includes(term))
    .sort(
      ([a], [b]) =>
        Number(context.includes(b.toLowerCase())) - Number(context.includes(a.toLowerCase())),
    )
  const sources = p && term.length >= 2 ? matches(p.papers, term).slice(0, 3) : []
  return (
    <div className={s.stack}>
      <label>
        Concept to explain
        <input
          type="search"
          placeholder="Try baseline, recall or data leakage"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </label>
      <small>Local glossary · Examples are illustrative. Open a term to see how to apply it.</small>
      {!options.length && (
        <p>
          This term is outside the glossary. Look for how the authors define it in their methods or
          introduction.
        </p>
      )}
      <div key={term}>
        {options.map(([name, meaning, example, prompt], i) => (
          <details key={name} open={i === 0 && !!term}>
            <summary>{name}</summary>
            <p>{meaning}</p>
            <p>
              <strong>Example</strong> · {example}
            </p>
            <p>
              <strong>In your project</strong> · {prompt}
            </p>
          </details>
        ))}
      </div>
      {open && term.length >= 2 && (
        <section>
          <h3>In your papers</h3>
          {!sources.length && <p>No matching text in your current PDFs. Try a shorter term.</p>}
          {sources.map(({ paper, page, snippet }) => (
            <button
              className={s.option}
              key={paper.hash + page}
              onClick={() => open({ hash: paper.hash, page, search: term })}
            >
              <strong>
                {paper.name} · p. {page}
              </strong>
              {snippet}
            </button>
          ))}
        </section>
      )}
    </div>
  )
}
