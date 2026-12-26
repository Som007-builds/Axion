// Manuscripts refer to immutable evidence revisions. Export only author text,
// selected citations and planned results, never an entire project or private notes.
export const sections = [
  'Abstract',
  'Introduction',
  'Related work',
  'Methods',
  'Results',
  'Discussion',
  'Limitations',
  'Conclusion',
] as const
export type Section = (typeof sections)[number]
export type Paragraph = {
  id: string
  section: Section
  text: string
  links: string[]
  narrative: boolean
  checked: boolean
}
export type Reference = { title: string; authors: string; year: string; doi: string; confirmed: boolean }
export type Manuscript = {
  title: string
  authors: string
  venue: string
  paragraphs: Paragraph[]
  references: Record<string, Reference>
  checks: string[]
}
export type Version = { date: string; document: Manuscript; note: string; markdown: string; bib: string }
export type Passage = { id: string; hash: string; page: number; quote: string; name: string }
export type WritingSource = {
  key: string
  kind: 'Passage' | 'Comparison' | 'Synthesis' | 'Experiment'
  label: string
  proof: string
  passages: Passage[]
  stale?: boolean
  missed?: boolean
  conflict?: boolean
  insertion?: string
}
export type Issue = { message: string; paragraph?: string; reference?: string }
export const checklist = [
  'Author order and contributions agreed',
  'Venue instructions, word limits and reference style checked',
  'Ethics, funding, conflicts and AI assistance disclosed as applicable',
  'Figures, permissions, data and code availability reviewed',
]
export const emptyReference: Reference = { title: '', authors: '', year: '', doi: '', confirmed: false }
export function newParagraph(section: Section, text = ''): Paragraph {
  return { id: crypto.randomUUID(), section, text, links: [], checked: false, narrative: false }
}
export function newDocument(title: string, draft: string): Manuscript {
  return {
    title,
    authors: '',
    venue: '',
    paragraphs: [newParagraph('Introduction', draft)],
    references: {},
    checks: [],
  }
}
export function citationKey(hash: string) {
  return 'ax' + hash.slice(0, 16)
}
export function ordered(doc: Manuscript) {
  return sections.flatMap((section) =>
    doc.paragraphs.filter((b) => b.section === section && b.text.trim()),
  )
}
export function attached(b: Paragraph, sources: WritingSource[]) {
  return sources.filter((s) => b.links.includes(s.key))
}
export function usedPapers(doc: Manuscript, sources: WritingSource[]) {
  const papers = new Map<string, Passage>()
  for (const block of ordered(doc))
    for (const source of attached(block, sources))
      for (const pin of source.passages) if (!papers.has(pin.hash)) papers.set(pin.hash, pin)
  return [...papers.values()]
}
export function metadataIssue(ref?: Reference) {
  if (!ref?.title.trim() || !ref.authors.trim() || !/^\d{4}$/.test(ref.year.trim()))
    return 'Add a title, authors and four-digit year.'
  if (ref.doi.trim() && !/^10\.\d{4,9}\/[^\s{}\\]+$/i.test(ref.doi.trim()))
    return 'Check the DOI format. Enter a bare DOI or leave it blank.'
  if (!ref.confirmed) return 'Check the reference against the original PDF.'
  return ''
}
function normalize(value: string) {
  return value.normalize('NFKC').replace(/\s+/g, ' ').trim().toLowerCase()
}
function percents(value: string) {
  return [...value.matchAll(/(?<![\d.,])([+\-−]?\d+(?:\.\d+)?)\s*%/g)].map((m) =>
    Number(m[1].replace('−', '-')),
  )
}
export function checkParagraph(block: Paragraph, sources: WritingSource[]): string[] {
  if (!block.text.trim()) return []
  const linked = attached(block, sources)
  const issues: string[] = []
  if (/\[@|\\cite\w*\{/.test(block.text))
    issues.push('Replace hand-typed citations with linked sources.')
  if (block.links.some((key) => !linked.some((l) => l.key === key)))
    issues.push('A linked source is missing or superseded. Replace its link.')
  if (linked.some((l) => l.stale))
    issues.push('Evidence changed after this source was recorded. Recheck the original.')
  if (!linked.length) {
    if (!block.narrative || percents(block.text).length || /[“"][^”"]+[”"]/.test(block.text))
      issues.push('This claim has no linked evidence.')
    return issues
  }
  const excerpts = linked.flatMap((l) => l.passages.map((p) => p.quote)).filter(Boolean)
  const observed = new Set(
    [...excerpts, ...linked.filter((l) => l.kind === 'Experiment').map((l) => l.proof)].flatMap(
      percents,
    ),
  )
  for (const number of new Set(percents(block.text)))
    if (!observed.has(number))
      issues.push(number + '% was not found in the linked passages or planned results.')
  for (const m of block.text.matchAll(/[“"]([^”"]+)[”"]/g)) {
    if (!excerpts.some((q) => normalize(q).includes(normalize(m[1]))))
      issues.push('Quoted text does not match a linked passage.')
  }
  if (
    linked.some((l) => l.missed) &&
    /\b(?:met|passed|exceeded|reached) (?:the |our )?(?:planned )?(?:threshold|target)\b/i.test(
      block.text,
    )
  )
    issues.push('A linked result missed its threshold. Check the direction of the claim.')
  if (!block.checked) issues.push('Confirm the wording and scope against the evidence.')
  return [...new Set(issues)]
}

export function auditDocument(doc: Manuscript, sources: WritingSource[]): Issue[] {
  const issues: Issue[] = []
  const blocks = ordered(doc)
  if (!doc.title.trim() || !doc.authors.trim()) issues.push({ message: 'Add a title and author line.' })
  if (!doc.venue.trim()) issues.push({ message: 'Choose a target venue.' })
  for (const section of ['Abstract', 'Methods', 'Results', 'Limitations'] as const) {
    if (!blocks.some((b) => b.section === section))
      issues.push({ message: 'Write the ' + section + ' section.' })
  }
  for (const b of blocks)
    for (const message of checkParagraph(b, sources)) issues.push({ paragraph: b.id, message })
  for (const s of sources) {
    if (s.conflict && !blocks.some((b) => b.links.includes(s.key)))
      issues.push({ message: 'Unaddressed conflict · ' + s.label })
    if (s.missed && !blocks.some((b) => b.links.includes(s.key)))
      issues.push({ message: 'Omitted result · ' + s.label + ' missed its planned threshold.' })
  }
  for (const paper of usedPapers(doc, sources)) {
    const problem = metadataIssue(doc.references[paper.hash])
    if (problem) issues.push({ reference: paper.hash, message: paper.name + ' · ' + problem })
  }
  return issues
}

function bibText(value: string) {
  return value
    .trim()
    .replace(/\s+/g, ' ')
    .replace(
      /[\\{}#$%&_~^]/g,
      (c) =>
        ({
          '\\': '\\textbackslash{}',
          '~': '\\textasciitilde{}',
          '^': '\\textasciicircum{}',
        })[c] ?? '\\' + c,
    )
}
export function bibliography(doc: Manuscript, sources: WritingSource[]) {
  return usedPapers(doc, sources)
    .map((paper) => {
      const r = doc.references[paper.hash] ?? emptyReference
      const fields = [
        ['title', r.title],
        ['author', r.authors],
        ['year', r.year],
        ['doi', r.doi],
      ]
      if (metadataIssue(r)) fields.push(['note', 'Unverified reference. Check before submission.'])
      return (
        '@misc{' +
        citationKey(paper.hash) +
        ',\n' +
        fields
          .filter(([, v]) => v.trim())
          .map(([k, v]) => '  ' + k + ' = {' + bibText(v) + '}')
          .join(',\n') +
        '\n}'
      )
    })
    .join('\n\n')
}
export function manuscriptText(doc: Manuscript, sources: WritingSource[]) {
  const issues = auditDocument(doc, sources)
  const pending = issues.length + checklist.filter((c) => !doc.checks.includes(c)).length
  const blocks = ordered(doc)
  const results = sources.filter(
    (s) => s.kind === 'Experiment' && blocks.some((b) => b.links.includes(s.key)),
  )
  const parts = [
    ...(usedPapers(doc, sources).length ? ['---\nbibliography: axion-references.bib\n---'] : []),
    '# ' + doc.title.trim(),
    doc.authors.trim(),
    pending ? '> Draft · ' + pending + ' open checks. Review before submission.' : '',
  ]
  for (const section of sections) {
    const content = blocks.filter((b) => b.section === section)
    if (!content.length) continue
    parts.push('## ' + section)
    for (const b of content) {
      const linked = attached(b, sources)
      const refs = new Set(
        linked.flatMap((s) => s.passages.map((q) => '@' + citationKey(q.hash) + ', p. ' + q.page)),
      )
      const experiments = results.flatMap((r, i) =>
        b.links.includes(r.key) ? ['Experiment ' + (i + 1)] : [],
      )
      const warning = issues.some((issue) => issue.paragraph === b.id) ? ' **[Review evidence]**' : ''
      parts.push(
        b.text.trim() +
          (refs.size ? ' [' + [...refs].join('; ') + ']' : '') +
          (experiments.length ? ' (' + experiments.join(', ') + ')' : '') +
          warning,
      )
    }
  }
  if (results.length) parts.push('## Planned experiment results')
  results.forEach((r, i) => {
    parts.push('### Experiment ' + (i + 1) + (r.stale ? ' · Evidence changed' : ''))
    parts.push(
      r.proof
        .split('\n')
        .map((v) => '- ' + v)
        .join('\n'),
    )
  })
  if (usedPapers(doc, sources).length) parts.push('## References')
  return parts.filter(Boolean).join('\n\n') + '\n'
}
