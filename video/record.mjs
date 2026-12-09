// Records a real Stillwell assessment from the first page to the result, frame by frame.
//
//   node video/record.mjs <voice.mp3> <drawing.jpg> <out_dir> [base_url]
//
// - The page is the real website and the real backend: nothing is mocked.
// - Chrome's fake microphone plays <voice.mp3> (silence is placed in front so the 10 s recording starts at its beginning).
// - Frames come from the browser's own screencast (JPEG, 1920x1080), so no browser window, tabs or desktop are visible.
// - A pointer and click ripple are drawn on top of the page so viewers can follow what is clicked. They exist only in the recording.
// - Writes frames/ , frames.json, markers.json (times of each step), analysis.json (the server's answer), recorded.webm (what the app recorded).
// Needs: playwright-core, ffmpeg on PATH, Chrome. Set LEAD (seconds of leading silence) and CHROME if needed.
import { chromium } from 'playwright-core'
import { execFileSync } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

const [audio, photo, out, base = 'http://127.0.0.1:7861'] = process.argv.slice(2)
if (!audio || !photo || !out) throw new Error('usage: node record.mjs <voice.mp3> <drawing.jpg> <out_dir> [base_url]')
const LEAD = Number(process.env.LEAD ?? 5.5)
const CHROME = process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe'
const fdir = path.join(out, 'frames')
fs.rmSync(out, { recursive: true, force: true })
fs.mkdirSync(fdir, { recursive: true })

// Leading silence + the untouched recording, as the "microphone".
const wav = path.join(out, 'mic.wav')
execFileSync('ffmpeg', ['-y', '-v', 'error', '-f', 'lavfi', '-t', String(LEAD), '-i', 'anullsrc=r=44100:cl=mono', '-i', audio,
  '-filter_complex', '[0:a][1:a]concat=n=2:v=0:a=1', '-c:a', 'pcm_s16le', wav])

const browser = await chromium.launch({
  executablePath: CHROME,
  args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', `--use-file-for-fake-audio-capture=${wav}`, '--hide-scrollbars'],
})
const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1.5, permissions: ['microphone'] })
// keep a copy of what the app's own MediaRecorder produced (for checking only; the page's security policy blocks fetching blob: URLs)
await ctx.addInitScript(() => {
  const start = MediaRecorder.prototype.start
  MediaRecorder.prototype.start = function (...a) {
    window.__chunks = []
    this.addEventListener('dataavailable', (e) => window.__chunks.push(e.data))
    return start.apply(this, a)
  }
})
await ctx.addInitScript(() => {
  addEventListener('DOMContentLoaded', () => {
    const cursor = document.createElement('div')
    cursor.style.cssText = 'position:fixed;left:0;top:0;width:30px;height:30px;z-index:2147483647;pointer-events:none;transform:translate(-100px,-100px)'
    cursor.innerHTML = '<svg width="30" height="30" viewBox="0 0 28 28"><path d="M4 2 L4 22 L9.5 17 L13 25 L16.5 23.5 L13 15.5 L21 15.5 Z" fill="#18271d" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>'
    document.documentElement.appendChild(cursor)
    addEventListener('mousemove', (e) => { cursor.style.transform = `translate(${e.clientX}px,${e.clientY}px)` }, true)
    addEventListener('mousedown', (e) => {
      const r = document.createElement('div')
      r.style.cssText = `position:fixed;left:${e.clientX - 22}px;top:${e.clientY - 22}px;width:44px;height:44px;border-radius:50%;background:rgba(47,96,67,.38);z-index:2147483646;pointer-events:none`
      document.documentElement.appendChild(r)
      r.animate([{ transform: 'scale(.3)', opacity: 0.9 }, { transform: 'scale(1.7)', opacity: 0 }], { duration: 520, easing: 'ease-out' }).onfinish = () => r.remove()
    }, true)
  })
})
const page = await ctx.newPage()

// ---- frame capture
const cdp = await ctx.newCDPSession(page)
const frames = []
cdp.on('Page.screencastFrame', async ({ data, metadata, sessionId }) => {
  const f = `f${String(frames.length).padStart(6, '0')}.jpg`
  fs.writeFileSync(path.join(fdir, f), Buffer.from(data, 'base64'))
  frames.push({ f, t: metadata.timestamp })
  await cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {})
})
await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 92, maxWidth: 1920, maxHeight: 1080, everyNthFrame: 1 })

const markers = {}
const mark = (name) => { markers[name] = Date.now() / 1000; console.log(name.padEnd(14), (markers[name] - markers.t0).toFixed(2)) }
markers.t0 = Date.now() / 1000
const pause = (ms) => page.waitForTimeout(ms)
let analysis = null
page.on('response', async (r) => { if (r.url().endsWith('/api/analyze') && r.request().method() === 'POST') analysis = await r.json().catch(() => null) })

async function glide(locator) {
  await locator.waitFor()
  const inView = await locator.evaluate((el) => { const b = el.getBoundingClientRect(); return b.top > 80 && b.bottom < innerHeight - 40 })
  if (!inView) { await locator.evaluate((el) => el.scrollIntoView({ behavior: 'smooth', block: 'center' })); await pause(750) }
  const b = await locator.boundingBox()
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2, { steps: 28 })
  await pause(160)
}
async function click(locator) { await glide(locator); await page.mouse.down(); await pause(70); await page.mouse.up() }
async function scrollTo(y, ms = 900) { await page.evaluate((v) => scrollTo({ top: v, behavior: 'smooth' }), y); await pause(ms) }

// ---- the assessment
await page.goto(base + '/')
await page.locator('h1').first().waitFor()
await page.evaluate(() => document.fonts.ready)
mark('home')
await page.mouse.move(980, 520)
await pause(6400)                                     // the hero animation plays once
await click(page.locator('main').getByRole('link', { name: 'Begin assessment' }).first())
mark('start_click')
await page.getByRole('heading', { name: 'Before you begin' }).waitFor()
mark('intro')
await pause(1000)
await scrollTo(260, 800)
await click(page.getByRole('checkbox'))
await pause(250)
await click(page.getByRole('button', { name: 'Continue to voice assessment' }))
await page.getByRole('button', { name: 'Prepare microphone' }).waitFor()
mark('voice_page')
await pause(1500)
await click(page.getByRole('button', { name: 'Prepare microphone' }))
mark('prepare')
const begin = page.getByRole('button', { name: 'Begin recording' })
await begin.waitFor()
await pause(1700)                                     // live microphone trace, nothing recorded yet
await click(begin)
mark('begin')
await page.getByText('Keep saying').waitFor()
mark('recording')
await page.getByRole('button', { name: 'Record again' }).waitFor({ timeout: 25000 })
mark('rec_done')
const recorded = await page.evaluate(async () => {
  const blob = new Blob(window.__chunks)
  return await new Promise((res) => { const r = new FileReader(); r.onload = () => res(String(r.result).split(',')[1]); r.readAsDataURL(blob) })
})
fs.writeFileSync(path.join(out, 'recorded.webm'), Buffer.from(recorded, 'base64'))
await pause(1100)
await click(page.getByRole('button', { name: 'Continue' }))
await page.getByRole('heading', { name: 'Hand movement assessment' }).waitFor()
mark('drawing_page')
await pause(1500)
await scrollTo(520, 1100)
await page.locator('input[type=file]').nth(1).setInputFiles(photo)
await page.getByAltText('Preview of your drawing').waitFor({ timeout: 90000 })
mark('preview')
await pause(900)
for (const l of ['I used plain white paper.', 'I used a blue colored pencil or blue crayon.', 'My entire drawing is clearly visible.']) { await click(page.getByLabel(l)); await pause(150) }
await click(page.getByRole('button', { name: 'Use this drawing' }))
await page.getByRole('heading', { name: 'Review' }).waitFor()
mark('review')
await pause(1000)
await click(page.getByRole('button', { name: 'Analyze my submission' }))
mark('analyze')
const see = page.getByRole('button', { name: 'See your result' })
await see.waitFor({ timeout: 120000 })
mark('analysis_done')
await pause(500)
await click(see)
await page.getByTestId('result-label').waitFor()
mark('result')
await pause(9000)                                      // the score and classification stay on screen
mark('end')

await cdp.send('Page.stopScreencast')
fs.writeFileSync(path.join(out, 'frames.json'), JSON.stringify(frames))
fs.writeFileSync(path.join(out, 'markers.json'), JSON.stringify(markers, null, 1))
fs.writeFileSync(path.join(out, 'analysis.json'), JSON.stringify(analysis, null, 1))
console.log('frames', frames.length, 'first frame offset vs clock', (frames[0].t - markers.t0).toFixed(2), 's')
console.log('result shown:', await page.locator('#step-heading').textContent())
await browser.close()
