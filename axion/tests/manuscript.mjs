import test from 'node:test'
import assert from 'node:assert/strict'
import {
  auditDocument,
  bibliography,
  checkParagraph,
  checklist,
  citationKey,
  manuscriptText,
  metadataIssue,
  newDocument,
  newParagraph,
} from '../app/workspace/manuscript.ts'

const hash = 'abcd1234'.repeat(8)
const paper = {
  id: 'pin',
  hash,
  page: 2,
  quote: 'Accuracy was 82% on the held-out split.',
  name: 'private-filename.pdf',
}
const pin = { key: 'pin/1', kind: 'Passage', label: 'private label', proof: '', passages: [paper] }
const wrong = {
  ...pin,
  key: 'pin/2',
  passages: [{ ...paper, id: 'other', hash: 'f'.repeat(64), quote: 'Accuracy was 89%.' }],
}
const result = {
  key: 'experiment/x',
  kind: 'Experiment',
  label: 'Pilot',
  proof: 'Accuracy · Threshold missed',
  passages: [],
  missed: true,
}
const library = [pin, wrong, result]
const linked = { ...newParagraph('Results', 'Accuracy was 82%.'), links: [pin.key], checked: true }
const ref = {
  title: 'Precision & recall at 82%',
  authors: 'Example, Ada',
  year: '2026',
  doi: '10.1234/test',
  confirmed: true,
}
const doc = {
  ...newDocument('Matched comparisons', ''),
  authors: 'Example',
  venue: 'Workshop',
  checks: checklist,
  references: { [hash]: ref },
  paragraphs: [
    ...['Abstract', 'Methods', 'Limitations'].map((section) => ({
      ...newParagraph(section, 'Context.'),
      narrative: true,
    })),
    linked,
  ],
}
const messages = (d, s = library) =>
  auditDocument(d, s)
    .map((i) => i.message)
    .join(' ')

test('supported passage remains clean, swapped source and changed quotes fail', () => {
  assert.deepEqual(checkParagraph(linked, library), [])
  assert.match(checkParagraph({ ...linked, links: [wrong.key] }, library).join(' '), /82% was not found/)
  assert.match(
    checkParagraph({ ...linked, text: '“Accuracy was perfect”' }, library).join(' '),
    /Quoted text/,
  )
  assert.deepEqual(checkParagraph({ ...linked, text: '“Accuracy was 82%”' }, library), [])
  assert.match(checkParagraph({ ...linked, links: [] }, library).join(' '), /no linked evidence/)
  assert.match(
    checkParagraph({ ...linked, links: [], narrative: true }, library).join(' '),
    /no linked evidence/,
  )
  assert.match(checkParagraph({ ...linked, checked: false }, library).join(' '), /Confirm/)
  assert.match(checkParagraph(linked, []).join(' '), /missing or superseded/)
})

test('review surfaces omissions, stale evidence and contradictions, preserves negative outcomes', () => {
  assert.match(messages(doc), /Omitted result/)
  assert.match(messages(doc, [pin, { ...wrong, conflict: true }]), /Unaddressed conflict/)
  const finding = {
    ...newParagraph('Results', 'The threshold was missed.'),
    links: [result.key],
    checked: true,
  }
  const complete = { ...doc, paragraphs: [...doc.paragraphs, finding] }
  assert.equal(messages(complete), '')
  assert.match(messages(complete, [pin, { ...result, stale: true }]), /Evidence changed/)
  assert.match(
    checkParagraph({ ...finding, text: 'We met the planned threshold.' }, library).join(' '),
    /missed its threshold/,
  )
  const md = manuscriptText(complete, library)
  assert.match(md, /Threshold missed/)
  assert.doesNotMatch(md, /Draft ·/)
  assert.match(manuscriptText(doc, library), /Draft ·/)
  assert.doesNotMatch(manuscriptText(doc, library), /Threshold missed/)
})

test('only cited records export, page locators and BibTeX keys match, references deduplicate', () => {
  const repeated = { ...doc, paragraphs: [linked, { ...linked, id: 'second' }] }
  const bib = bibliography(repeated, library)
  const md = manuscriptText(repeated, library)
  assert.equal((bib.match(/@misc/g) || []).length, 1)
  assert.equal(md.split('[@' + citationKey(hash) + ', p. 2]').length, 3)
  assert(bib.includes('@misc{' + citationKey(hash) + ','))
  assert(bib.includes('Precision \\& recall at 82\\%'))
  assert.doesNotMatch(md + bib, /private|89%|held-out|Pilot/)
  assert.equal(bibliography({ ...doc, paragraphs: [] }, library), '')
  assert.match(bibliography({ ...doc, references: {} }, library), /Unverified reference/)
})

test('reference details require an author check and syntax checks never assert DOI existence', () => {
  assert.equal(metadataIssue(ref), '')
  assert(metadataIssue({ ...ref, confirmed: false }))
  assert(metadataIssue({ ...ref, doi: 'not-a-doi' }))
  assert(metadataIssue({ ...ref, year: '20' }))
  assert.equal(metadataIssue({ ...ref, doi: '' }), '')
})
