// 插件契约测试：确认 bundle 真的能把 skills/csmar-data/SKILL.md 注册到 ctx.skills。
// 用 `node --test tests/bundle.test.mjs` 运行（Node 20+）。
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

import * as bundle from '../index.js'

const pkg = JSON.parse(
  await readFile(new URL('../package.json', import.meta.url), 'utf8'),
)
const skillFile = fileURLToPath(new URL('../skills/csmar-data/SKILL.md', import.meta.url))

/** 用一个假的 ctx.skills 捕获 index.js 注册的 provider。 */
function capture() {
  let provider
  const ctx = {
    skills: {
      registerProvider(factory) {
        provider = factory()
      },
    },
  }
  bundle.apply(ctx)
  assert.ok(provider, 'apply() 应当向 ctx.skills 注册一个 provider')
  return provider
}

test('exports the DSH bundle contract', () => {
  assert.equal(bundle.name, 'dsh-csmar')
  assert.deepEqual(bundle.inject, ['skills'])
  assert.equal(typeof bundle.apply, 'function')
})

test('package.json agrees with the bundle entry', () => {
  assert.equal(pkg.name, bundle.name)
  assert.equal(pkg.dsh.bundle.patch, './cordis.patch.yml')
  assert.equal(pkg.main, 'index.js')
})

test('provider lists csmar-data with parsed frontmatter', async () => {
  const provider = capture()
  assert.equal(provider.name, 'dsh-csmar')

  const candidates = await provider.list()
  assert.equal(candidates.length, 1)

  const [candidate] = candidates
  assert.equal(candidate.name, 'csmar-data')
  assert.equal(candidate.source, 'bundled')
  assert.equal(candidate.provider, 'dsh-csmar')
  assert.ok(candidate.description.length > 20, 'description 太短，可能是 frontmatter 没解析到')
  assert.ok(candidate.invocation.modelInvocable)
  assert.equal(candidate.path, skillFile)
})

test('get() returns the skill body without frontmatter', async () => {
  const provider = capture()
  const definition = await provider.get({ name: 'csmar-data' })

  assert.ok(definition, '应该能按名字取到技能')
  assert.ok(!definition.content.startsWith('---'), '正文不应包含 frontmatter')
  assert.match(definition.content, /## 硬限制/)
  assert.match(definition.content, /token\.txt/)
})

test('unknown skill name yields undefined', async () => {
  const provider = capture()
  assert.equal(await provider.get({ name: 'does-not-exist' }), undefined)
})

test('list() honours an aborted signal', async () => {
  const provider = capture()
  const controller = new AbortController()
  controller.abort()
  await assert.rejects(() => provider.list({ signal: controller.signal }))
})
