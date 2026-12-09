// Renders the subtitle, label and closing-card images used by build.py, with the site's own fonts.
//   node video/overlays.mjs <spec.json> <out_dir>
import { chromium } from 'playwright-core'
import fs from 'node:fs'
import path from 'node:path'

const [specFile, out] = process.argv.slice(2)
const spec = JSON.parse(fs.readFileSync(specFile, 'utf8'))
fs.mkdirSync(out, { recursive: true })
const b64 = (f) => fs.readFileSync(f).toString('base64')
const fonts = `@font-face{font-family:Apfel;font-weight:500;src:url(data:font/woff2;base64,${b64(spec.fonts.sans)})}
@font-face{font-family:Mono;font-weight:100 900;src:url(data:font/woff2;base64,${b64(spec.fonts.mono)})}`
const MARK = '<svg width="{S}" height="{S}" viewBox="0 0 40 40"><rect x=".75" y=".75" width="38.5" height="38.5" fill="none" stroke="#18271d" stroke-width="1.5"/><path d="M4 20 C6 6 10 6 12 20 S17 32 19.5 20 S23 12 25 20 S28 23.5 30 20 L33 20" fill="none" stroke="#2f6043" stroke-width="2.6" stroke-linecap="round"/><circle cx="35" cy="20" r="2.1" fill="#18271d"/></svg>'

const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;')
const html = {
  sub: (t) => `<span id="x" style="display:inline-block;max-width:1560px;padding:16px 34px 18px;background:rgba(24,39,29,.93);color:#f5f0e4;font:500 40px/1.25 Apfel;letter-spacing:-.01em;text-align:center">${esc(t)}</span>`,
  tag: (t) => `<span id="x" style="display:inline-block;padding:9px 16px;background:#f5f0e4;border:1.5px solid #18271d;color:#18271d;font:500 22px/1.2 Mono;letter-spacing:.01em">${esc(t)}</span>`,
  badge: (t) => `<span id="x" style="display:inline-block;padding:7px 14px;background:#2f6043;color:#f5f0e4;font:500 21px/1.2 Mono">${esc(t)}</span>`,
  closing: (t) => `<div id="x" style="width:1920px;height:1080px;display:flex;flex-direction:column;align-items:center;justify-content:center;background:#f5f0e4;background-image:linear-gradient(#ebe4d2 1px,transparent 1px),linear-gradient(90deg,#ebe4d2 1px,transparent 1px);background-size:60px 60px;color:#18271d">
    <div style="display:flex;align-items:center;gap:56px">${MARK.replace(/\{S\}/g, '210')}<span style="font:500 230px/1 Apfel;letter-spacing:-.04em">Stillwell</span></div>
    <p style="margin:56px 0 0;font:500 30px/1.3 Mono;color:#48564a">${esc(t)}</p>
    <p style="margin:18px 0 0;font:500 26px/1.3 Mono;color:#2f6043">${esc(spec.url)}</p></div>`,
}

const browser = await chromium.launch({ executablePath: process.env.CHROME ?? 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } })
for (const it of spec.items) {
  await page.setContent(`<style>${fonts}html,body{margin:0;background:transparent}</style>${html[it.kind](it.text)}`)
  await page.evaluate(() => document.fonts.ready)
  await page.locator('#x').screenshot({ path: path.join(out, it.file), omitBackground: it.kind !== 'closing' })
}
await browser.close()
console.log('rendered', spec.items.length, 'images')
