// Real browser trials (Playwright driving the installed Microsoft Edge and Google Chrome).
//   node browser_trials.mjs <fixtures_dir> <out_json> <shots_dir> <base_url> <env_label>
// A "fake microphone" feeds a synthetic 12 s vowel (mic.wav) to getUserMedia, so the real MediaRecorder, countdown, waveform,
// auto-stop and upload code all run. Mobile runs are Chromium *emulation* (viewport, touch, user agent); they are NOT a real phone.
import { chromium } from 'playwright-core'
import fs from 'node:fs'

const [dir, outJson, shots, BASE, ENV] = process.argv.slice(2)
fs.mkdirSync(shots, { recursive: true })
const BROWSERS = [
  { name: 'Microsoft Edge', exe: 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe' },
  { name: 'Google Chrome', exe: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe' },
].filter((b) => fs.existsSync(b.exe))
const rows = [], timings = []
const row = (browser, device, input, expected, observed, secs, pass, notes = '') =>
  rows.push({ environment: ENV, browser: `${browser.name} ${browser.version || ''}`.trim(), device, input, expected, observed, seconds: secs == null ? null : +secs.toFixed(2), pass, notes })

const FAKE = (extra = []) => ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${dir}\\mic.wav`, ...extra]
const DESKTOP = { viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1 }
const MOBILE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true,
  userAgent: 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Mobile Safari/537.36' }
const bodyText = async (page) => (await page.locator('main').innerText()).replace(/\s+/g, ' ')
const errorsOf = (page, bag) => { page.on('console', (m) => { if (m.type() === 'error') bag.push(m.text()) }); page.on('pageerror', (e) => bag.push('pageerror: ' + e.message)) }

async function toVoice(page) {
  await page.goto(BASE + '/assessment'); await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Continue to voice assessment' }).click()
  await page.getByRole('button', { name: 'Prepare microphone' }).waitFor()
}
async function record(page, shot) {
  await page.getByRole('button', { name: 'Prepare microphone' }).click().catch(() => {})
  await page.getByRole('button', { name: 'Begin recording' }).waitFor({ timeout: 15000 })
  const t0 = Date.now()
  await page.getByRole('button', { name: 'Begin recording' }).click()
  // sample the on-screen countdown digits
  const seen = []
  const poll = setInterval(async () => { try { const t = await page.locator('main').innerText(); const m = t.match(/\b([123])\b/); if (m && seen[seen.length - 1] !== m[1]) seen.push(m[1]) } catch {} }, 120)
  if (shot) { await page.waitForTimeout(700); await page.screenshot({ path: `${shots}/${shot}-countdown.png` }) }
  await page.getByText('Keep saying').waitFor({ timeout: 8000 })
  clearInterval(poll)
  const tStart = Date.now()
  if (shot) { await page.waitForTimeout(4500); await page.screenshot({ path: `${shots}/${shot}-recording.png` }) }
  await page.getByRole('button', { name: 'Record again' }).waitFor({ timeout: 15000 })
  const tEnd = Date.now()
  const dur = await page.evaluate(async () => { const a = document.querySelector('audio'); if (!a) return null; if (!isFinite(a.duration)) { a.currentTime = 1e6; await new Promise((r) => setTimeout(r, 400)) } return a.duration })
  return { countdownMs: tStart - t0, recordMs: tEnd - tStart, seen, mediaDuration: dur }
}

for (const br of BROWSERS) {
  const probe = await chromium.launch({ executablePath: br.exe }); br.version = probe.version(); await probe.close()
  const tag = br.name.includes('Edge') ? 'edge' : 'chrome'

  // ---- 1. microphone permission DENIED ------------------------------------------------------------
  {
    const b = await chromium.launch({ executablePath: br.exe, args: ['--use-fake-device-for-media-stream', '--deny-permission-prompts'] })
    const c = await b.newContext({ ...DESKTOP, permissions: [] }); const p = await c.newPage()
    await toVoice(p); await p.getByRole('button', { name: 'Prepare microphone' }).click(); await p.waitForTimeout(2500)
    const t = await bodyText(p)
    const ok = /blocked|allow|permission/i.test(t) && (await p.getByRole('button', { name: /Prepare microphone|Try again/ }).count()) > 0
    row(br, 'Desktop 1280x900', 'microphone permission denied', 'plain-language explanation of how to allow the microphone; the button stays available to try again; nothing recorded', ok ? 'explanation shown; retry button present' : 'unexpected: ' + t.slice(0, 160), null, ok)
    await p.screenshot({ path: `${shots}/${tag}-mic-denied.png` }); await b.close()
  }

  // ---- 2. recording x3 on desktop (permission granted), countdown + auto-stop + playback -------------
  {
    const b = await chromium.launch({ executablePath: br.exe, args: FAKE() })
    const c = await b.newContext({ ...DESKTOP, permissions: ['microphone'] }); const p = await c.newPage(); const errs = []; errorsOf(p, errs)
    await toVoice(p)
    const instr = (await bodyText(p)).includes('Take a comfortable breath before the countdown ends. Immediately begin saying “ahhh” when recording starts and continue at a comfortable, steady pitch until recording stops.')
    row(br, 'Desktop 1280x900', 'voice step opened', 'exact required instruction sentence shown', instr ? 'exact sentence present' : 'sentence missing', null, instr)
    if (tag === 'edge') { await p.screenshot({ path: `${shots}/voice-prepare-desktop.png`, fullPage: true }) }
    for (let i = 1; i <= 3; i++) {
      const r = await record(p, i === 1 && tag === 'edge' ? 'voice' : null)
      const okCd = r.seen.join('') === '321' || r.seen.join('').includes('321') || (r.countdownMs > 2800 && r.countdownMs < 3900)
      row(br, 'Desktop 1280x900', `countdown, recording ${i}/3`, 'visible 3-2-1 countdown, then recording begins immediately at zero', `digits seen ${r.seen.join('→') || 'n/a'}; recording began ${r.countdownMs} ms after pressing Begin`, r.countdownMs / 1000, r.countdownMs > 2800 && r.countdownMs < 3900, 'expected about 3000 ms plus UI overhead')
      const okDur = r.recordMs > 9700 && r.recordMs < 10900 && (r.mediaDuration == null || (r.mediaDuration > 9.3 && r.mediaDuration < 10.8))
      row(br, 'Desktop 1280x900', `recording ${i}/3 (fake microphone, synthetic vowel)`, 'continuous recording that stops automatically at 10 s; playback offered', `stopped after ${r.recordMs} ms; recorded media duration ${r.mediaDuration == null ? 'n/a' : r.mediaDuration.toFixed(2)} s; playback present=${(await p.locator('audio').count()) === 1}`, r.recordMs / 1000, okDur && (await p.locator('audio').count()) === 1)
      if (i < 3) await p.getByRole('button', { name: 'Record again' }).click()
    }
    row(br, 'Desktop 1280x900', 'three recording sessions', 'no console errors', errs.length ? errs.join(' | ').slice(0, 200) : 'none', null, errs.length === 0)
    await b.close()
  }

  // ---- 3. full assessment: desktop, PNG upload --------------------------------------------------------
  async function fullFlow(label, ctxOpts, file, device, shotPrefix) {
    const b = await chromium.launch({ executablePath: br.exe, args: FAKE() })
    const c = await b.newContext({ ...ctxOpts, permissions: ['microphone'] }); const p = await c.newPage(); const errs = []; errorsOf(p, errs)
    await toVoice(p)
    if (shotPrefix) await p.screenshot({ path: `${shots}/${shotPrefix}-voice-prepare.png`, fullPage: true })
    await record(p, shotPrefix ? shotPrefix + '-voice' : null)
    await p.getByRole('button', { name: 'Continue' }).click()
    await p.getByRole('heading', { name: 'Hand movement assessment' }).waitFor()
    if (shotPrefix) await p.screenshot({ path: `${shots}/${shotPrefix}-drawing-instructions.png`, fullPage: true })
    const t = await bodyText(p)
    const mat = ['plain, unlined white paper', 'blue colored pencil or blue crayon', 'phone camera or scanner'].map((s) => new RegExp(s.replace(/ /g, '\\s'), 'i').test(t) || t.toLowerCase().includes(s.split(' ')[0]))
    const t0 = Date.now()
    await p.locator('input[type=file]').nth(1).setInputFiles(`${dir}\\${file}`)
    await p.getByAltText('Preview of your drawing').waitFor({ timeout: 60000 })
    const prevSecs = (Date.now() - t0) / 1000
    const shrink = await p.getByText('so we made it smaller').count()
    const colour = await p.evaluate(() => { const im = document.querySelector('img[alt="Preview of your drawing"]'); const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const g = c.getContext('2d'); g.drawImage(im, 0, 0); const d = g.getImageData(0, 0, c.width, c.height).data; let r = 0, gg = 0, bb = 0, n = 0, white = 0, tot = 0; for (let i = 0; i < d.length; i += 4 * 7) { tot++; if (d[i] > 225 && d[i + 1] > 225 && d[i + 2] > 225) { white++; continue } r += d[i]; gg += d[i + 1]; bb += d[i + 2]; n++ } return { meanInk: n ? [r / n, gg / n, bb / n].map(Math.round) : null, whiteFraction: white / tot } })
    const blueKept = colour.meanInk && colour.meanInk[2] > colour.meanInk[0] + 40
    if (shotPrefix) await p.screenshot({ path: `${shots}/${shotPrefix}-drawing-preview.png`, fullPage: true })
    for (const l of ['I used plain white paper.', 'I used a blue colored pencil or blue crayon.', 'My entire drawing is clearly visible.']) await p.getByLabel(l).check()
    await p.getByRole('button', { name: 'Use this drawing' }).click()
    await p.getByRole('heading', { name: 'Review' }).waitFor()
    if (shotPrefix) await p.screenshot({ path: `${shots}/${shotPrefix}-review.png`, fullPage: true })
    const ta = Date.now()
    await p.getByRole('button', { name: 'Analyze my submission' }).click()
    await p.getByRole('button', { name: 'See your results' }).waitFor({ timeout: 120000 })
    const anSecs = (Date.now() - ta) / 1000
    await p.getByRole('button', { name: 'See your results' }).click()
    await p.getByRole('heading', { name: 'Your results' }).waitFor()
    const rt = await bodyText(p)
    const sections = ['Voice assessment', 'Hand movement assessment', 'Combined output'].every((s) => rt.includes(s))
    const mentions = /voice recording did not change it|0%/.test(rt)
    const disclaimers = /not a diagnos|research/i.test(rt)
    if (shotPrefix) { await p.screenshot({ path: `${shots}/${shotPrefix}-results.png`, fullPage: true }) }
    row(br, device, `complete assessment, ${file}`, 'voice → drawing → review → results with three separate sections, contribution statement, disclaimers',
      `sections present=${sections}; combined-output weighting explained=${mentions}; disclaimers present=${disclaimers}; picture preview ${prevSecs.toFixed(1)} s${shrink ? ' (photo was shrunk in the browser)' : ''}; ink colour kept (mean ink RGB ${colour.meanInk}, blue>red=${blueKept}); analysis request ${anSecs.toFixed(1)} s; console errors ${errs.length}`,
      anSecs, sections && mentions && disclaimers && blueKept && errs.length === 0)
    timings.push({ environment: ENV, browser: br.name, device, file, analysis_s: +anSecs.toFixed(2), preview_s: +prevSecs.toFixed(2) })
    await b.close()
  }
  const first = tag === 'edge'
  await fullFlow('png', DESKTOP, 'drawing_blue_on_white.png', 'Desktop 1280x900', first ? 'desktop' : null)
  await fullFlow('pdf', DESKTOP, 'drawing_blue_on_white.pdf', 'Desktop 1280x900', null)
  await fullFlow('photo', MOBILE, 'phone_photo_large.jpg', 'Mobile emulation 390x844 (touch, Android UA) — NOT a physical phone', first ? 'mobile' : null)

  // ---- 4. invalid uploads in the browser --------------------------------------------------------------
  {
    const b = await chromium.launch({ executablePath: br.exe, args: FAKE() })
    const c = await b.newContext({ ...DESKTOP, permissions: ['microphone'] }); const p = await c.newPage()
    await toVoice(p); await record(p, null); await p.getByRole('button', { name: 'Continue' }).click()
    await p.getByRole('heading', { name: 'Hand movement assessment' }).waitFor()
    for (const [f, expect] of [['not_an_image.png', 'refused with a plain explanation'], ['oversize_6mb.png', 'refused: over the 4 MB limit'], ['blank_white.png', 'refused: no drawing found'], ['empty.png', 'refused']]) {
      await p.locator('input[type=file]').nth(1).setInputFiles(`${dir}\\${f}`); await p.waitForTimeout(3500)
      const t = await bodyText(p); const shown = (await p.getByAltText('Preview of your drawing').count()) > 0
      const alert = await p.locator('[role=alert]').allInnerTexts()
      row(br, 'Desktop 1280x900', `upload ${f}`, expect, shown ? 'a preview was shown (unexpected)' : `no preview; message: ${(alert.join(' ') || t.slice(0, 120)).replace(/\s+/g, ' ').slice(0, 150)}`, null, !shown && alert.length > 0)
      if (f === 'oversize_6mb.png' && tag === 'edge') await p.screenshot({ path: `${shots}/upload-too-large.png` })
    }
    await b.close()
  }

  // ---- 5. responsiveness ------------------------------------------------------------------------------
  {
    const b = await chromium.launch({ executablePath: br.exe, args: FAKE() })
    for (const [w, h] of [[375, 812], [768, 1024], [1280, 900], [1920, 1080]]) {
      const c = await b.newContext({ viewport: { width: w, height: h }, permissions: ['microphone'] }); const p = await c.newPage()
      const bad = []
      for (const path of ['/', '/assessment', '/research', '/resources', '/privacy']) {
        await p.goto(BASE + path).catch(() => {}); await p.waitForTimeout(500)
        const over = await p.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
        if (over > 1) bad.push(`${path} overflows by ${over}px`)
      }
      row(br, `Window ${w}x${h}`, 'home, assessment, research, resources, privacy pages', 'no horizontal scrolling at any width', bad.length ? bad.join('; ') : 'no overflow on all 5 pages', null, bad.length === 0)
      if (tag === 'edge' && w === 375) { await p.goto(BASE + '/'); await p.waitForTimeout(600); await p.screenshot({ path: `${shots}/mobile-home.png`, fullPage: true }) }
      if (tag === 'edge' && w === 1920) { await p.goto(BASE + '/'); await p.waitForTimeout(600); await p.screenshot({ path: `${shots}/homepage.png`, fullPage: false }) }
      if (tag === 'edge' && w === 1280) {
        await p.goto(BASE + '/resources'); await p.waitForTimeout(600); await p.screenshot({ path: `${shots}/educational-resources.png`, fullPage: true })
        await p.goto(BASE + '/assessment'); await p.waitForTimeout(600); await p.screenshot({ path: `${shots}/assessment-intro.png`, fullPage: true })
      }
      await c.close()
    }
    await b.close()
  }
}
fs.writeFileSync(outJson, JSON.stringify({ rows, timings }, null, 2))
console.log(`${rows.length} browser rows | pass ${rows.filter((r) => r.pass).length} | fail ${rows.filter((r) => !r.pass).length}`)
for (const r of rows.filter((r) => !r.pass)) console.log('FAIL:', r.browser, '|', r.input, '|', r.observed)
