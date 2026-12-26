// Start Next locally, then run node tests/workspace.mjs [http://127.0.0.1:3000].
import { chromium } from 'playwright-core'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'

const url = new URL('/workspace', process.argv[2] || 'http://127.0.0.1:3000')
assert(['localhost', '127.0.0.1'].includes(url.hostname))
const browser = await chromium.launch({ channel: process.env.AXION_TEST_BROWSER || 'msedge' })
try {
  const ctx = await browser.newContext()
  const network = []
  const searches = []
  const errors = []
  await ctx.route('**/*', async (route) => {
    const req = new URL(route.request().url())
    if (req.origin === url.origin && !req.pathname.startsWith('/api/')) return route.continue()
    if (req.origin === 'https://api.crossref.org' && req.pathname === '/works') {
      const query = req.searchParams.get('query.bibliographic')
      searches.push(query)
      assert.deepEqual([...req.searchParams.keys()], ['query.bibliographic', 'select', 'rows'])
      assert.equal(route.request().headers().referer, undefined)
      if (query === 'offline') return route.abort()
      const record = { DOI: '10.1234/example', title: ['A synthetic paper'] }
      const items = query === 'empty' ? [] : [record, record, { title: ['Missing DOI'] }]
      return route.fulfill({
        headers: { 'Access-Control-Allow-Origin': '*' },
        json: { message: { items } },
      })
    }
    network.push(req.pathname)
    await route.abort()
  })
  const page = await ctx.newPage()
  page.setDefaultTimeout(12000)
  page.on('pageerror', (error) => errors.push(error.message))
  const button = (name) => page.getByRole('button', { name, exact: true })
  const click = (name) => button(name).click()
  const field = (name) =>
    page.getByRole(
      ['Page', 'Switch project', 'My decision'].includes(name)
        ? 'combobox'
        : name === 'Search papers'
          ? 'searchbox'
          : 'textbox',
      { name, exact: true },
    )
  const checkWidth = async () =>
    assert(await page.locator('#workspace').evaluate((el) => el.scrollWidth <= el.clientWidth + 1))
  await page.goto(url.href)
  await button('Explore questions').waitFor()
  await page.setViewportSize({ width: 320, height: 750 })
  await checkWidth()
  await field('Topic or question').fill('Sampling budgets')
  await field('Deadline or constraint (optional)').fill('One week')
  await click('Explore questions')
  const oldQuestion = await field('Working question').inputValue()
  await checkWidth()
  await click('Create project')
  await page.getByText(oldQuestion, { exact: true }).filter({ visible: true }).waitFor()
  await checkWidth()
  await click('I have 5 minutes')
  await button('Write a note').waitFor()
  await click('Edit plan')
  await field('Working question').fill('Which methods use a matched budget?')
  await click('Save revision')
  await page.reload()
  await page
    .getByText('Which methods use a matched budget?', { exact: true })
    .filter({ visible: true })
    .waitFor()
  await page.getByText('Previous plans (1)').click()
  await page.getByText(oldQuestion, { exact: true }).filter({ visible: true }).waitFor()
  await click('Find papers')
  assert.equal(await field('Public search terms').inputValue(), '')
  assert.deepEqual(searches, [])
  await field('Public search terms').fill('sampling comparison')
  await click('Search Crossref')
  await page.getByText('Keep or exclude').click()
  await field('Reason for this choice').fill('Reports a comparable baseline')
  await click('Keep')
  await page.getByText('Reading list (1)').waitFor()
  await checkWidth()
  await page.reload()
  await click('Papers')
  await click('Find papers')
  await page.getByText('Reading list (1)').waitFor()
  await page.getByText('Reconsider').click()
  await field('Reason for this choice').fill('Different population')
  await click('Exclude')
  await page.getByText('Reading list (0)').waitFor()
  await field('Public search terms').fill('empty')
  await click('Search Crossref')
  await page.getByText(/empty search cannot establish/).waitFor()
  await field('Public search terms').fill('offline')
  await click('Search Crossref')
  await page.getByText(/Search failed/).waitFor()
  await page.getByRole('button', { name: /sampling comparison/ }).click()
  await page.getByText('Exclude · Different population').waitFor()
  await click('New project')
  await click('I have a draft')
  await field('Project title (optional)').fill('Replication')
  await field('Draft claim').fill('Accuracy improved.')
  await click('Start review')
  await click('Papers')
  await checkWidth()
  // Browser-generated, offline two-page PDFs with known text. No private papers required.
  const generator = await ctx.newPage()
  const pdf = async (text) => {
    await generator.setContent('<p style="page-break-after:always">Opening page</p><p>' + text + '</p>')
    return { name: text + '.pdf', mimeType: 'application/pdf', buffer: await generator.pdf() }
  }
  const first = await pdf('First comparison')
  const upload = page.locator('input[type=file]')
  await upload.setInputFiles([first, await pdf('Second comparison')])
  await field('Search papers').waitFor()
  await upload.setInputFiles(first)
  await page.getByText(/Already in this project/).waitFor()
  await field('Search papers').fill('comparison')
  await page.getByText('2 matching pages').waitFor()
  await page.getByText('First comparison.pdf · p. 2', { exact: true }).click()
  await page.locator('canvas').waitFor()
  await checkWidth()
  await page.setViewportSize({ width: 1300, height: 820 })
  const text = page.locator('textarea[readonly]')
  await text.focus()
  await text.press('Control+a')
  await button('Pin passage').waitFor()
  await field('Your observation').fill('Private observation')
  await click('Pin passage')
  await click('Saved · Open notes')
  await field('New observation').fill('Private note content')
  await click('Save note')
  await page.getByText('Private note content', { exact: true }).filter({ visible: true }).waitFor()
  await click('Record a decision')
  assert.equal(await field('Claim or proposal').inputValue(), 'Accuracy improved.')
  await field('My decision').selectOption('Revise')
  await field('Revised wording').fill('Accuracy improved on this split.')
  await page.getByRole('checkbox').last().check()
  await field('Reason').fill('Evidence covers a single split.')
  await field('What would reopen this decision?').fill('New evaluation.')
  await click('Save decision')
  await click('Revisit decision')
  await field('Reason').fill('Another run is pending.')
  await field('What would reopen this decision?').fill('Results arrive.')
  await click('Save revision')
  await page.getByText('Previous decisions (1)').waitFor()
  await page.reload()
  await click('Decisions')
  await page.getByText('Previous decisions (1)').click()
  await page.getByText('Evidence covers a single split.').waitFor()
  await click('Preview brief')
  await page.getByText('Research companion', { exact: true }).click()
  await click('Where is evidence missing?')
  await page.getByText('Open check — Results arrive.').waitFor()
  await page.getByText('Research companion', { exact: true }).click()
  const download = page.waitForEvent('download')
  await click('Download brief')
  const report = await readFile(await (await download).path(), 'utf8')
  assert.match(report, /First comparison.pdf, PDF page 2/)
  assert.match(report, /Another run is pending/)
  assert.doesNotMatch(report, /Private observation|Private note content/)
  await page.getByText('Private project record').click()
  const record = page.waitForEvent('download')
  await click('Download private JSON')
  const project = JSON.parse(await readFile(await (await record).path(), 'utf8'))
  assert.equal(project.decisions.length, 2)
  assert.equal(project.notes[0].body, 'Private note content')
  assert.equal(project.papers.length, 2)
  assert.equal(project.papers[0].pages, undefined)
  await page
    .getByText('First comparison.pdf · p. 2', { exact: true })
    .filter({ visible: true })
    .first()
    .click()
  await page.locator('canvas').waitFor()
  assert.equal(await field('Page').inputValue(), '2')
  const other = await browser.newPage()
  await other.goto(url.href)
  await other.getByRole('button', { name: 'Explore questions' }).waitFor()
  assert.equal(await other.getByLabel('Switch project').count(), 0)
  const stale = await ctx.newPage()
  await stale.goto(url.href)
  await stale.getByRole('button', { name: 'Notes', exact: true }).click()
  page.once('dialog', (dialog) => dialog.accept())
  await click('Delete project')
  await button('Explore questions').waitFor()
  await stale.getByLabel('New observation').fill('stale')
  await stale.getByRole('button', { name: 'Save note' }).click()
  await stale.getByText(/changed in another tab/).waitFor()
  await field('Switch project').selectOption({ label: 'Sampling budgets' })
  await page
    .getByText('Which methods use a matched budget?', { exact: true })
    .filter({ visible: true })
    .waitFor()
  await click('Papers')
  await page.getByText('Start with one source').waitFor()
  assert.equal(
    await page.evaluate(
      () =>
        new Promise((resolve) => {
          const req = indexedDB.open('axion-workspace-v1')
          req.onsuccess = () => {
            const count = req.result.transaction('files').objectStore('files').count()
            count.onsuccess = () => resolve(count.result)
          }
        }),
    ),
    0,
  )
  assert.deepEqual(network, [])
  assert.deepEqual(searches, ['sampling comparison', 'empty', 'offline'])
  assert.deepEqual(errors, [])
  console.log(
    'PASS · onboarding, revision history, PDFs, search, pins, notes, decisions, export, browser isolation, stale writes, deletion and offline requests',
  )
} finally {
  await browser.close()
}
