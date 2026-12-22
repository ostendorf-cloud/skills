// SPDX-License-Identifier: Apache-2.0

// `task landing:og-images`: makes the picture for link previews, one for each language.
//
// A link preview wants a picture of 1200 by 630 pixels from the own origin. The picture shows the
// name, the headline of the page, the three programs and the command of the skills CLI, drawn as SVG and saved as
// PNG. The texts come from the message files, so the picture says what the page says. The files are
// committed: a build needs no font. Run it again after the headline or the lines changed.
import { mkdir, readFile } from 'node:fs/promises'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import sharp from 'sharp'
import { locales } from '../shared/settings.ts'
import { ogHeight, ogName, ogWidth } from '../shared/og.ts'

const outDir = fileURLToPath(new URL('../public/og', import.meta.url))
const localeDir = fileURLToPath(new URL('../i18n/locales', import.meta.url))

// The colors of the light theme of the page. This script is the only place besides the token file.
const background = '#ffffff'
const foreground = '#1d2024'
const accent = '#b61537'
const muted = '#5c6670'
const panel = '#f1f3f5'

// Names and a command, the same in every language.
const programs = 'Claude Code · Codex · Antigravity'
const command = 'npx skills add ostendorf-cloud/skills'

const escape = (text: string) => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

/** Breaks a text into lines of at most `width` characters, at spaces. */
export function wrap(text: string, width: number): string[] {
  const out: string[] = []
  let line = ''
  for (const word of text.split(' ')) {
    if (line !== '' && `${line} ${word}`.length > width) {
      out.push(line)
      line = word
    } else {
      line = line === '' ? word : `${line} ${word}`
    }
  }
  if (line !== '') out.push(line)
  return out
}

function svg(title: string): string {
  const titleLines = wrap(title, 30)
    .map((text, i) => `<text x="72" y="${190 + i * 66}" font-size="56" font-weight="700" fill="${foreground}">${escape(text)}</text>`)
    .join('')
  const code = `<text x="104" y="450" font-size="28" font-weight="700" fill="${foreground}">${escape(programs)}</text>
<text x="104" y="498" font-family="Menlo, Consolas, monospace" font-size="24" fill="${foreground}">${escape(command)}</text>`
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${ogWidth}" height="${ogHeight}" viewBox="0 0 ${ogWidth} ${ogHeight}" font-family="-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif">
<defs>
<radialGradient id="glow" cx="0.15" cy="0" r="0.8"><stop offset="0" stop-color="${accent}" stop-opacity="0.2"/><stop offset="1" stop-color="${accent}" stop-opacity="0"/></radialGradient>
</defs>
<rect width="${ogWidth}" height="${ogHeight}" fill="${background}"/>
<rect width="${ogWidth}" height="${ogHeight}" fill="url(#glow)"/>
<g transform="translate(68 56) scale(1.5)" fill="none" stroke="${accent}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M9 4h10l6 6v16a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"/><path d="M19 4v6h6"/><path d="M11.5 19l3 3 6-6.5"/></g>
<text x="124" y="92" font-size="32" font-weight="700" fill="${accent}">skills</text>
${titleLines}
<rect x="72" y="396" width="1056" height="136" rx="16" fill="${panel}"/>
${code}
<text x="1128" y="60" text-anchor="end" font-size="24" fill="${muted}">Apache-2.0</text>
</svg>`
}

await mkdir(outDir, { recursive: true })
for (const locale of locales) {
  const messages = JSON.parse(await readFile(join(localeDir, `${locale}.json`), 'utf8')) as {
    hero: { title: string }
  }
  const target = join(outDir, ogName(locale))
  await sharp(Buffer.from(svg(messages.hero.title))).png({ compressionLevel: 9 }).toFile(target)
  console.log(`og-image: ${locale} -> ${target}`)
}
