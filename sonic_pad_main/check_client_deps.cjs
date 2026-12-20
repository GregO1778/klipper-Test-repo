// Run from either client root after npm ci.
const assert = require('node:assert/strict')
const req = require('node:module').createRequire(process.cwd() + '/package.json')
const fs = require('node:fs')
const Vue = req('vue')
const compiler = req('vue-template-compiler')
const sfc = req('vue/compiler-sfc')
const I18n = req('vue-i18n')
const { packages } = req('./package-lock.json')
for (const name of ['vue', 'vue-i18n', 'vue-template-compiler', 'vuetify', '@vue/compiler-sfc', 'vue-echarts']) {
  const copies = Object.entries(packages).filter(([key]) => key.endsWith('/node_modules/' + name) || key === 'node_modules/' + name)
  const current = copies.filter(([, p]) => !(name === '@vue/compiler-sfc' && p.version.startsWith('3.')))
  assert.equal(current.length, 1, name)
  assert.match(current[0][1].name, /^@sonic-pad-local\//)
  assert.match(current[0][1].integrity, /^sha512-/)
}
assert.equal(compiler.compile('<div class="a" :style="theme"/>').errors.length, 0)
const raw = '<textarea>before < after</textarea>'
assert.equal(compiler.compile(raw).ast.children[0].text, 'before < after')
assert.equal(sfc.parse({source:'<template><div/></template><script>export default {}</script>'}).template.content, '<div/>')
Vue.use(I18n)
const i18n = new I18n({ locale: 'en', messages: { en: { status: 'ready' } } })
i18n.mergeLocaleMessage('en', { button: { ok: 'OK' } })
assert.equal(i18n.t('button.ok'), 'OK')
assert.equal(i18n.t('status'), 'ready')
for (const method of ['mergeLocaleMessage', 'mergeDateTimeFormat', 'mergeNumberFormat']) {
  for (const key of ['constructor', '__proto__', 'prototype', 'toString']) {
    assert.throws(() => i18n[method](key, {}), /Invalid locale key/)
  }
}
const title = fs.readFileSync(req.resolve('vuetify/lib/components/VDatePicker/VDatePickerTitle.js'), 'utf8')
assert.match(title, /textContent: this.date/)
assert.doesNotMatch(title, /innerHTML:/)
const Vuetify = req('vuetify')
Vue.use(Vuetify)
const ui = new Vuetify({ theme: { dark: true } })
assert.equal(ui.framework.theme.dark, true)
const echarts = req('echarts')
const chart = echarts.init(null, null, {renderer: 'svg', ssr: true, width: 480, height: 320})
chart.setOption({ xAxis: { type: 'category', data: ['a','b'] }, yAxis: {}, series: [{ type: 'line', data: [5,7] }] })
assert.match(chart.renderToSVGString(), /<svg/)
chart.dispose()
console.log('Client dependencies checked')
