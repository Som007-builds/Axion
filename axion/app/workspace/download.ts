import type { Project } from './model'

export function downloadText(filename: string, content: string) {
  const type = filename.endsWith('.json') ? 'application/json' : 'text/plain;charset=utf-8'
  const url = URL.createObjectURL(new Blob([content], { type }))
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 30000)
}

export function exportRecord(p: Project) {
  const papers = p.papers.map(({ name, hash, pages }) => ({ name, hash, pageCount: pages.length }))
  const record = { format: 'axion-research-record-v1', ...p, papers }
  downloadText('axion-private-' + p.id + '.json', JSON.stringify(record, null, 2))
}
