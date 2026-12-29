// SPDX-License-Identifier: Apache-2.0

import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { test } from 'node:test'
import { drawerModule, drawerStyle, styleOf } from '../build/drawer-style.ts'

const source = (text: string) => `a.appendChild(document.createTextNode('${text}')),document.head.appendChild(a)`

test('styleOf returns the exact text of the style element', () => {
  const text = ' [data-drawer]:after{content:"";color:red}  @media (x){a>b{top:0}} '
  assert.equal(styleOf(source(text)), text)
})

test('styleOf throws when the source adds no style or an empty one', () => {
  assert.throws(() => styleOf('export const a = 1'), /in a new way or not at all/)
  assert.throws(() => styleOf(source('')), /in a new way or not at all/)
})

test('styleOf throws when the style is added in another form', () => {
  assert.throws(() => styleOf(source(String.raw`a{content:"\'"}`)), /in a new way or not at all/)
  assert.throws(() => styleOf('a.textContent="a{color:red}"'), /in a new way or not at all/)
})

test('drawerStyle reads the browser module that the layer installs', () => {
  assert.match(drawerModule(), /\/vaul-vue\/dist\/index\.js$/)
  const text = drawerStyle()
  assert.match(text, /^\[data-vaul-drawer\]\{.*\}$/)
  assert.ok(readFileSync(drawerModule(), 'utf8').includes(source(text)))
})
