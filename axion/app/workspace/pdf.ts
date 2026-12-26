import type { Paper } from './model'

export async function openPdf(blob: Blob) {
  const pdf = await import('pdfjs-dist')
  pdf.GlobalWorkerOptions.workerSrc = new URL(
    'pdfjs-dist/build/pdf.worker.min.mjs',
    import.meta.url,
  ).toString()
  const request = pdf.getDocument({
    data: new Uint8Array(await blob.arrayBuffer()),
    useWasm: false,
    useSystemFonts: true,
  })
  try {
    return await request.promise
  } catch (err) {
    await request.destroy()
    throw err
  }
}

export async function indexPdf(
  file: File,
  known: Set<string>,
  progress: (label: string) => void,
): Promise<Paper> {
  if (file.size > 30 * 1024 * 1024) throw new Error('Choose a PDF under 30 MB.')
  const digest = await crypto.subtle.digest('SHA-256', await file.arrayBuffer())
  const hash = Array.from(new Uint8Array(digest), (x) => x.toString(16).padStart(2, '0')).join('')
  if (known.has(hash)) throw new Error('Already in this project.')
  const doc = await openPdf(file)
  const pages: string[] = []
  try {
    if (doc.numPages > 300) throw new Error('Choose a PDF with 300 pages or fewer.')
    for (let n = 1; n <= doc.numPages; n++) {
      progress(file.name + ' · page ' + n + ' of ' + doc.numPages)
      const page = await doc.getPage(n)
      const text = await page.getTextContent()
      pages.push(
        text.items
          .map((i) => ('str' in i ? i.str : ''))
          .join(' ')
          .replace(/\s+/g, ' ')
          .trim(),
      )
      page.cleanup()
    }
    return { hash, name: file.name, pages }
  } finally {
    await doc.loadingTask.destroy()
  }
}
