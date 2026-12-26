// Run with Node 24: node --test tests/planning.mjs
import assert from 'node:assert/strict'
import test from 'node:test'
import { buildRoadmap, changeProgress, feasibility, suggestQuestion } from '../app/workspace/planning.ts'

const today = '2026-12-10'
const base = {
  focus: 'retrieval practice',
  outcome: 'accuracy',
  comparison: 'rereading',
  population: 'students',
  constraint: '',
  deadline: '2027-01-09',
  hours: 4,
  path: 'Literature review',
  ready: false,
}

test('all supported budgets keep ordered deadlines and positive task lengths', () => {
  for (const path of ['Literature review', 'Experiment']) {
    for (const ready of [false, true]) {
      for (let hours = 1; hours <= 500; hours++) {
        const scope = { ...base, path, hours, ready }
        const { milestones } = buildRoadmap(scope, undefined, false, today)
        assert.equal(milestones.length, 4)
        for (const [i, task] of milestones.entries()) {
          assert(task.minutes > 0)
          assert(task.due >= today && task.due <= scope.deadline)
          if (i) assert(task.due >= milestones[i - 1].due)
        }
        assert.equal(milestones.at(-1).due, scope.deadline)
        assert.equal(
          milestones.reduce((sum, task) => sum + task.minutes, 0),
          hours * 60,
        )
        assert.equal(milestones[2].task.includes('outside Axion'), path === 'Experiment' && ready)
        assert.equal(milestones[2].view === 'Experiments', path === 'Experiment' && ready)
      }
    }
  }
})

test('reject invalid time budgets, impossible windows and identical baselines', () => {
  for (const hours of [0, 1.5, 501, NaN]) assert(feasibility({ ...base, hours }, today).length)
  assert(feasibility(base, '2027-01-10').length)
  assert(feasibility({ ...base, hours: 25 }, base.deadline).length)
  assert(feasibility({ ...base, comparison: ' Retrieval Practice ' }, today).length)
  assert.deepEqual(feasibility(base, today), [])
})

test('use existing work and preserve the old plan on progress changes', () => {
  const scope = { ...base, deadline: '', comparison: '' }
  const roadmap = buildRoadmap(scope, { papers: [{}], notes: [{ pin: {} }] })
  const [first, second] = roadmap.milestones
  assert.match(first.task, /your PDFs/)
  assert.match(second.task, /Recheck/)
  assert.equal(first.due, '')
  const original = { question: suggestQuestion(scope), task: first.task, roadmap }
  assert.doesNotMatch(original.question, /versus/)
  const changed = changeProgress(original, 0)
  assert.equal(changed.task, second.task)
  assert.equal(first.done, false)
  assert.deepEqual(changeProgress(changed, 0), original)
  assert.match(buildRoadmap(scope, undefined, true).milestones[0].task, /reading list/)
})
