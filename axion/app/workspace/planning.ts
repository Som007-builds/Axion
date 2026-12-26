import type { Plan, Project } from './model'

export type Scope = {
  path: 'Literature review' | 'Experiment'
  focus: string
  population: string
  outcome: string
  comparison: string
  constraint: string
  hours: number
  deadline: string
  ready: boolean
}

export type Milestone = {
  task: string
  check: string
  minutes: number
  due: string
  view: 'Papers' | 'Notes' | 'Decisions' | 'Experiments'
  done: boolean
}

export type Roadmap = { scope: Scope; milestones: Milestone[] }

export function day(date = new Date()) {
  return [
    date.getFullYear(),
    String(date.getMonth() + 1).padStart(2, '0'),
    String(date.getDate()).padStart(2, '0'),
  ].join('-')
}

export function suggestQuestion(scope: Scope) {
  const { path, focus, population, outcome, comparison } = scope
  const subject = focus.trim()
  const setting = population.trim()
  const measure = outcome.trim()
  const other = comparison.trim()
  if (path === 'Experiment') {
    return 'For ' + setting + ', how does ' + subject + ' compare with ' + other + ' on ' + measure + '?'
  }
  return (
    'What do studies of ' +
    subject +
    (other ? ' versus ' + other : '') +
    ' report about ' +
    measure +
    ' for ' +
    setting +
    '?'
  )
}

export function feasibility(scope: Scope, today = day()) {
  const issues: string[] = []
  if (!Number.isInteger(scope.hours) || scope.hours < 1 || scope.hours > 500)
    issues.push('Choose between 1 and 500 whole hours for this round of work.')
  if (scope.deadline) {
    const days = (Date.parse(scope.deadline) - Date.parse(today)) / 86400000 + 1
    if (!Number.isFinite(days) || days < 1) issues.push('Choose today or a later deadline.')
    else if (scope.hours > 24 * days)
      issues.push(
        'There are fewer hours than this before the deadline. Reduce your time budget or move the date.',
      )
  }
  if (
    scope.comparison.trim() &&
    scope.comparison.trim().toLowerCase() === scope.focus.trim().toLowerCase()
  )
    issues.push('Choose a different comparison so the two approaches can be distinguished.')
  return issues
}

// Allocate a finite time budget across the tasks, with integer minutes adding up exactly.
// Target dates are local calendar days, independent of DST or UTC midnight.
export function buildRoadmap(
  scope: Scope,
  project?: Project,
  candidates = false,
  today = day(),
): Roadmap {
  const { path, focus, population, outcome, comparison, hours, deadline, ready } = scope
  const short = hours < 4
  const hasPapers = !!project?.papers.length
  const hasPins = project?.notes.some((n) => n.pin)
  const total = hours * 60
  let spent = 0
  let allocated = 0
  const milestones: Milestone[] = []
  function add(task: string, check: string, view: Milestone['view'], percent: number) {
    // Round shared boundaries so the final block always ends at the exact budget.
    allocated += percent
    const minutes = Math.round((total * allocated) / 500) * 5 - spent
    spent += minutes
    let due = ''
    if (deadline) {
      const days = (Date.parse(deadline) - Date.parse(today)) / 86400000 + 1
      const offset = Math.ceil((days * spent) / total) - 1
      due = new Date(Date.parse(today) + offset * 86400000).toISOString().slice(0, 10)
    }
    milestones.push({ task, check, minutes, due, view, done: false })
  }
  if (path === 'Literature review') {
    const target = short ? 'one candidate paper' : 'two comparable papers'
    const startingPoint = hasPapers
      ? 'Screen your PDFs for '
      : candidates
        ? 'Screen your reading list for '
        : 'Search for '
    add(
      startingPoint + focus + ' in ' + population + '.',
      'Identify ' +
        target +
        ' reporting ' +
        outcome +
        '. Record the terms you tried and why a study qualifies.',
      'Papers',
      25,
    )
    add(
      (hasPins ? 'Recheck your pinned passages' : 'Pin the passages') + ' that define ' + outcome + '.',
      'For each study, record the population, measurement and conditions. Flag missing details.',
      'Papers',
      35,
    )
    add(
      short
        ? 'Summarise what this one study can establish.'
        : 'Compare the evidence for ' + focus + (comparison ? ' and ' + comparison : '') + '.',
      'Separate results that use different definitions of ' +
        outcome +
        '. Write down a remaining uncertainty.',
      'Notes',
      25,
    )
    add(
      'Draft a qualified answer to your question.',
      'Link the evidence or leave the claim unresolved. State what would change the answer.',
      'Decisions',
      15,
    )
  } else {
    const designOnly = !ready
    add(
      'Define a fair test against ' + comparison + '.',
      'Name the data, budget and inputs held constant. Specify how you will measure ' + outcome + '.',
      'Notes',
      25,
    )
    add(
      'Set the decision rule before observing results.',
      'State how much change in ' +
        outcome +
        ' would matter and what would count against ' +
        focus +
        '.',
      'Notes',
      20,
    )
    add(
      designOnly
        ? 'Check what a pilot on ' + population + ' would require.'
        : 'Run a small matched comparison on ' + population + ' outside Axion.',
      designOnly
        ? 'List required data, permissions, time and compute. Identify the first blocker.'
        : 'Record both results, units, run settings and any departures from the plan. Keep negative results.',
      designOnly ? 'Notes' : 'Experiments',
      40,
    )
    add(
      designOnly ? 'Decide whether to run the pilot.' : 'Compare the pilot with your decision rule.',
      designOnly
        ? 'Record the go-ahead criteria or narrow the scope. Do not infer a result.'
        : 'Record the outcome and remaining uncertainty before making a broader claim.',
      'Decisions',
      15,
    )
  }
  return { scope, milestones }
}

export function currentTask(plan: Plan) {
  return plan.roadmap?.milestones.find((m) => !m.done)
}

export function changeProgress(plan: Plan, index: number): Plan {
  if (!plan.roadmap) return plan
  const milestones = plan.roadmap.milestones.map((m, i) => (i === index ? { ...m, done: !m.done } : m))
  const task = (milestones.find((m) => !m.done) ?? milestones[milestones.length - 1]).task
  return { ...plan, task, roadmap: { ...plan.roadmap, milestones } }
}
