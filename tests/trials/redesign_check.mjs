// Browser checks for the redesign. Synthetic microphone and synthetic drawings only.
//   node redesign_check.mjs <fixtures_dir> <out_dir> [base_url]      (needs playwright-core and axe-core beside it)
import { chromium, webkit } from 'playwright-core'
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'

const [fix, out, BASE = 'http://127.0.0.1:7861'] = process.argv.slice(2)
fs.mkdirSync(out, { recursive: true })
const AXE = fs.readFileSync(createRequire(import.meta.url).resolve('axe-core/axe.min.js'), 'utf8')
const MIC = ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${path.join(fix, 'mic.wav')}`]
const PAGES = ['/', '/understanding-parkinsons', '/symptoms', '/diagnosis', '/treatment', '/resources', '/research', '/privacy', '/nowhere']
const VIEWS = { desktop: { viewport: { width: 1366, height: 860 } }, mobile: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } }
const results = []
const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); if (!ok) console.log('FAIL', name, detail) }

const watch = (page) => {
  const errors = []
  page.on('console', (m) => { if (m.type() === 'error' || m.type() === 'warning') errors.push(m.text()) })
  page.on('pageerror', (e) => errors.push(String(e)))
  return errors
}
// CSP blocks injected <script> tags, so axe is evaluated through the automation protocol instead.
async function axe(page, label) {
  await page.waitForTimeout(700) // let step transitions finish before measuring contrast
  await page.evaluate(AXE)
  const v = await page.evaluate(async () => (await window.axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice'] })).violations
    .map((x) => `${x.id} (${x.nodes.length}): ${x.nodes.slice(0, 2).map((n) => n.target.join(' ')).join(' | ')}`))
  check(`axe ${label}`, v.length === 0, v.join('; '))
}
const overflow = (page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
// elements whose text is wider than its box
const clipped = (page) => page.evaluate(() => [...document.querySelectorAll('h1,h2,h3,p,a,button,li,th,td,label')].filter((e) => {
  const s = getComputedStyle(e)
  return e.clientWidth > 4 && e.scrollWidth > e.clientWidth + 2 && s.overflowX !== 'visible' && !e.closest('.sr-only')
}).slice(0, 4).map((e) => e.textContent.trim().slice(0, 40)))

async function scrollAll(page) {
  const h = await page.evaluate(() => document.body.scrollHeight)
  for (let y = 0; y < h; y += 500) { await page.evaluate((v) => window.scrollTo(0, v), y); await page.waitForTimeout(60) }
  await page.evaluate(() => window.scrollTo(0, 0))
}

async function pages(browser, engine) {
  for (const [view, opts] of Object.entries(VIEWS)) {
    const ctx = await browser.newContext(opts)
    const page = await ctx.newPage()
    const errors = watch(page)
    for (const url of PAGES) {
      errors.length = 0
      await page.goto(BASE + url)
      await page.locator('h1').first().waitFor()
      await page.waitForTimeout(url === '/' ? 6500 : 700)
      const name = url === '/' ? 'home' : url.slice(1)
      if (engine === 'chrome') await page.screenshot({ path: `${out}/${view}-${name}-top.png` })
      await scrollAll(page)
      await page.waitForTimeout(400)
      check(`${engine} ${view} ${name}: no sideways scroll`, (await overflow(page)) <= 0, String(await overflow(page)))
      const cut = await clipped(page)
      check(`${engine} ${view} ${name}: no clipped text`, cut.length === 0, cut.join(' | '))
      check(`${engine} ${view} ${name}: no console errors`, errors.length === 0 || (name === 'nowhere' && errors.every((e) => e.includes('404'))), errors.slice(0, 2).join(' | '))
      if (engine === 'chrome') {
        await axe(page, `${view} ${name}`)
        if (url !== '/') await page.screenshot({ path: `${out}/${view}-${name}-full.png`, fullPage: true })
      } else if (url === '/') await page.screenshot({ path: `${out}/webkit-${view}-home-top.png` })
    }
    // homepage sections, one screen each
    await page.goto(BASE + '/')
    await page.waitForTimeout(6000)
    const targets = ['#condition', '#two', '#how', '#method', '#support', '#ready']
    for (const t of targets) {
      await page.locator(t).evaluate((e) => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - 40))
      await page.waitForTimeout(1300)
      await page.screenshot({ path: `${out}/${engine}-${view}-section-${t.slice(1)}.png` })
    }
    for (let i = 1; i <= 7; i++) {
      const b = page.getByRole('button', { name: new RegExp(`^Stage ${i}:`) })
      await b.click()
      await page.waitForTimeout(1600)
      check(`${engine} ${view} story stage ${i} selected by button`, (await b.getAttribute('aria-current')) === 'step')
      if (engine === 'chrome') await page.screenshot({ path: `${out}/${view}-story-${i}.png` })
    }
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight))
    await page.waitForTimeout(1500)
    await page.screenshot({ path: `${out}/${engine}-${view}-closing.png` })
    const toggle = page.getByRole('button', { name: /^Companion:/ })
    if (view === 'desktop') {
      check(`${engine} companion switch present`, await toggle.isVisible())
      // it must be sitting on one of its perches, not floating at the page corner
      const gap = await page.evaluate(() => {
        const drop = document.querySelector('[aria-hidden] > svg[viewBox="0 0 46 46"]').parentElement
        if (getComputedStyle(drop).visibility !== 'visible') return -1
        const d = drop.getBoundingClientRect()
        return Math.min(...[...document.querySelectorAll('[data-perch]')].map((p) => { const r = p.getBoundingClientRect(); return Math.hypot(d.left + d.width / 2 - r.left, d.bottom - r.top) }))
      })
      check(`${engine} companion sits on a perch`, gap >= 0 && gap < 12, String(gap))
      await toggle.click()
      check(`${engine} companion can be turned off`, (await toggle.textContent()).includes('off'))
    } else check(`${engine} no companion on mobile`, (await toggle.count()) === 0)
    await ctx.close()
  }

  const still = await browser.newContext({ ...VIEWS.desktop, reducedMotion: 'reduce' })
  const page = await still.newPage()
  await page.goto(BASE + '/')
  await page.waitForTimeout(800)
  check(`${engine} reduced motion: no companion`, (await page.getByRole('button', { name: /^Companion:/ }).count()) === 0)
  check(`${engine} reduced motion: no replay button`, (await page.getByRole('button', { name: 'Replay' }).count()) === 0)
  await page.screenshot({ path: `${out}/${engine}-reduced-motion-home.png` })
  await still.close()
}

async function intro(page) {
  await page.goto(BASE + '/assessment')
  await page.getByRole('checkbox').check()
}
async function addDrawing(page, file) {
  await page.getByRole('heading', { name: 'Hand movement assessment' }).waitFor()
  await page.locator('input[type=file]').nth(1).setInputFiles(path.join(fix, file))
  await page.getByAltText('Preview of your drawing').waitFor({ timeout: 90000 })
  for (const l of ['I used plain white paper.', 'I used a blue colored pencil or blue crayon.', 'My entire drawing is clearly visible.']) await page.getByLabel(l).check()
}
async function analyse(page) {
  const response = page.waitForResponse((r) => r.url().endsWith('/api/analyze'), { timeout: 120000 })
  const t0 = Date.now()
  await page.getByRole('button', { name: 'Analyze my submission' }).click()
  const data = await (await response).json()
  await page.getByRole('button', { name: 'See your result' }).click({ timeout: 120000 })
  await page.locator('#step-heading', { hasText: /Closer to|No assessment result/ }).waitFor()
  return { data, seconds: (Date.now() - t0) / 1000 }
}
async function checkResult(page, data, label, basis) {
  const heading = (await page.locator('#step-heading').textContent()).trim()
  const source = data.fused ?? data.wave
  const expected = basis === null ? 'No assessment result.'
    : source.classification === 'parkinson_associated' ? "Closer to the Parkinson's-associated training group." : 'Closer to the comparison training group.'
  check(`${label}: headline matches the server output`, heading === expected, `${heading} / ${expected}`)
  if (basis) check(`${label}: labelled experimental`, (await page.getByTestId('result-label').textContent()) === 'Experimental assessment result')
  if (basis) check(`${label}: says it relies on the drawing`, (await page.getByTestId('config-note').textContent()).includes('relies on drawing classification'))
  const body = await page.locator('main').innerText()
  if (basis) check(`${label}: short disclaimer shown`, (await page.getByTestId('disclaimer').textContent()).includes('not a medical diagnosis'))
  if (basis) check(`${label}: only one result block (no repeated sections)`, (await page.locator('main h2').count()) === 0)
  if (basis) {
    const expectedPct = (source.scores.parkinson_associated * 100).toFixed(2) + '%'   // the server's own number x 100, two decimals
    const shown = (await page.getByTestId('fused-score').textContent()).trim()
    check(`${label}: displayed percentage equals the backend score x 100`, shown === expectedPct, `${shown} / ${expectedPct} (backend ${source.scores.parkinson_associated})`)
    const box = await page.getByTestId('fused-score').boundingBox()
    const vp = page.viewportSize()
    check(`${label}: percentage is fully visible in the viewport width`, !!box && box.x >= 0 && box.x + box.width <= vp.width, JSON.stringify(box))
    const fontPx = await page.getByTestId('fused-score').evaluate((e) => parseFloat(getComputedStyle(e).fontSize))
    const headPx = await page.locator('#step-heading').evaluate((e) => parseFloat(getComputedStyle(e).fontSize))
    check(`${label}: percentage is large (${fontPx.toFixed(0)}px) and larger than the headline (${headPx.toFixed(0)}px)`, fontPx >= 64 && fontPx > headPx)
    check(`${label}: score label`, (await page.getByTestId('score-block').locator('.label').textContent()) === (data.fused ? 'Fused Model Score' : 'Model Score'))
    check(`${label}: not presented as a clinical probability`, (await page.getByTestId('score-note').textContent()).includes('not a clinically validated probability'))
  }
  const pcts = (body.match(/\d+(\.\d+)? ?%/g) ?? []).length
  check(`${label}: exactly one percentage on the page (no voice/drawing percentages)`, basis ? pcts === 1 : pcts === 0, String(pcts))
  check(`${label}: no weights or score tables`, !/Combined score|[Ww]eight|81 short|Research details|Based on your/.test(body))
}

async function flows(browser, engine, view) {
  const ctx = await browser.newContext({ ...VIEWS[view], acceptDownloads: true, ...(engine === 'chrome' ? { permissions: ['microphone'] } : {}) })
  const page = await ctx.newPage()
  const errors = watch(page)
  const label = `${engine} ${view}`
  const shot = (n) => page.screenshot({ path: `${out}/${engine}-${view}-assess-${n}.png`, fullPage: !['3-countdown', '4-recording'].includes(n) })

  if (engine === 'chrome') {
    await intro(page); await shot('1-intro'); await axe(page, `${label} intro`)
    await page.getByRole('button', { name: 'Continue to voice assessment' }).click()
    await page.getByRole('button', { name: 'Prepare microphone' }).waitFor(); await axe(page, `${label} voice instructions`)
    await page.getByRole('button', { name: 'Prepare microphone' }).click()
    await page.getByRole('button', { name: 'Begin recording' }).waitFor(); await page.waitForTimeout(500); await shot('2-microphone-ready')
    const t0 = Date.now()
    await page.getByRole('button', { name: 'Begin recording' }).click()
    await page.waitForTimeout(700); await shot('3-countdown')
    await page.getByText('Keep saying').waitFor()
    const countdown = (Date.now() - t0) / 1000
    check(`${label}: countdown about 3 s`, countdown > 2.8 && countdown < 4.2, countdown.toFixed(2))
    await page.waitForTimeout(6000); await shot('4-recording')
    await page.getByRole('button', { name: 'Record again' }).waitFor({ timeout: 15000 })
    const recorded = (Date.now() - t0) / 1000 - countdown
    check(`${label}: stops by itself after about 10 s`, recorded > 9.4 && recorded < 11.5, recorded.toFixed(2))
    await shot('5-playback')
    check(`${label}: playback offered`, await page.getByLabel('Playback of your recording').isVisible())
    await page.getByRole('button', { name: 'Record again' }).click()
    await page.getByRole('button', { name: 'Prepare microphone' }).click()
    await page.getByRole('button', { name: 'Begin recording' }).click()
    await page.getByRole('button', { name: 'Record again' }).waitFor({ timeout: 25000 })
    check(`${label}: retry records again`, true)
    await page.getByRole('button', { name: 'Continue' }).click()
    await addDrawing(page, 'drawing_blue_on_white.png'); await shot('6-drawing-preview'); await axe(page, `${label} drawing`)
    await page.getByRole('button', { name: 'Use this drawing' }).click()
    await page.getByRole('heading', { name: 'Review' }).waitFor(); await shot('7-review')
    const { data, seconds } = await analyse(page)
    await page.waitForTimeout(500); await shot('8-result'); await axe(page, `${label} result`)
    check(`${label}: result within 30 s`, seconds < 30, seconds.toFixed(1))
    check(`${label}: both inputs analyzed`, data.voice && data.wave && data.fused, JSON.stringify(data.errors))
    await checkResult(page, data, `${label} voice+drawing`, 'Based on your drawing')
    check(`${label}: no sideways scroll on result`, (await overflow(page)) <= 0)
    const [dl] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Download summary' }).click()])
    const text = fs.readFileSync(await dl.path(), 'utf8')
    check(`${label}: summary has the one result`, text.includes('EXPERIMENTAL ASSESSMENT RESULT') && text.includes('relies on drawing classification') && !text.includes('81 short') && !text.includes('Raw model output'))
    await page.getByRole('button', { name: 'Start another assessment' }).click()
    await page.getByRole('heading', { name: 'Before you begin' }).waitFor()
    check(`${label}: restart returns to the start`, true)

    // voice only: the excluded input must not produce a result on its own
    if (!(await page.getByRole('checkbox').isChecked())) await page.getByRole('checkbox').check()
    await page.getByRole('button', { name: 'Continue to voice assessment' }).click()
    await page.getByRole('button', { name: 'Prepare microphone' }).click()
    await page.getByRole('button', { name: 'Begin recording' }).click()
    await page.getByRole('button', { name: 'Record again' }).waitFor({ timeout: 25000 })
    await page.getByRole('button', { name: 'Continue' }).click()
    await page.getByRole('button', { name: 'Skip the hand movement assessment' }).click()
    const only = await analyse(page)
    await checkResult(page, only.data, `${label} voice only`, null)
    await shot('9-voice-only')
  }

  // drawing only, PDF scan and a large phone photo
  for (const [file, tag] of [['drawing_blue_on_white.pdf', 'pdf'], ['phone_photo_large.jpg', 'large photo']]) {
    await intro(page)
    await page.getByRole('button', { name: 'Skip to the drawing instead' }).click()
    await addDrawing(page, file)
    await page.getByRole('button', { name: 'Use this drawing' }).click()
    const { data } = await analyse(page)
    await checkResult(page, data, `${label} ${tag}`, 'Based on your drawing')
    if (engine === 'webkit') await page.screenshot({ path: `${out}/webkit-${view}-result.png`, fullPage: true })
  }
  await intro(page)
  await page.getByRole('button', { name: 'Skip to the drawing instead' }).click()
  await page.getByRole('heading', { name: 'Hand movement assessment' }).waitFor()
  await page.locator('input[type=file]').nth(1).setInputFiles(path.join(fix, 'not_an_image.png'))
  check(`${label}: bad file gives a clear error`, await page.getByRole('alert').waitFor({ timeout: 30000 }).then(() => true, () => false))
  // the deliberately bad upload logs one failed request
  check(`${label}: no unexpected console errors in the assessment`, errors.filter((e) => !/status of 4\d\d/.test(e)).length === 0, errors.slice(0, 3).join(' | '))
  await ctx.close()
}

const only = process.env.ONLY ?? 'chrome,webkit'
if (only.includes('chrome')) {
  const b = await chromium.launch({ executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', args: MIC })
  await pages(b, 'chrome')
  await flows(b, 'chrome', 'desktop')
  await flows(b, 'chrome', 'mobile')
  await b.close()
}
if (only.includes('webkit')) {
  const b = await webkit.launch(process.env.WEBKIT ? { executablePath: process.env.WEBKIT } : {})
  await pages(b, 'webkit')
  await flows(b, 'webkit', 'desktop')
  await flows(b, 'webkit', 'mobile')
  await b.close()
}
fs.writeFileSync(`${out}/checks-${only.replace(',', '-')}.json`, JSON.stringify(results, null, 1))
console.log(`${results.filter((r) => r.ok).length} of ${results.length} checks passed`)
