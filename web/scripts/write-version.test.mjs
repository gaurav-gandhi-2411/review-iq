// Run: node --test scripts/
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { test } from 'node:test'

import { resolveVersion, writeVersion } from './write-version.mjs'

const SHA = 'b2302eda0123456789abcdef0123456789abcdef'
const OTHER = '60117920aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
const now = () => new Date('2026-12-18T00:00:00Z')

test('Vercel commit SHA wins over git', () => {
  const v = resolveVersion({ env: { VERCEL_GIT_COMMIT_SHA: SHA }, git: () => OTHER, now })
  assert.deepEqual(v, { sha: SHA, source: 'vercel', built_at: '2026-12-18T00:00:00.000Z' })
})

test('falls back to git HEAD when Vercel sets nothing', () => {
  const v = resolveVersion({ env: {}, git: () => `${OTHER}\n`, now })
  assert.equal(v.sha, OTHER)
  assert.equal(v.source, 'git')
})

test('a short, empty or non-hex SHA is recorded as unknown, never trusted', () => {
  for (const bad of ['', 'b2302eda', 'HEAD', `${SHA}x`, 'z'.repeat(40)]) {
    const v = resolveVersion({ env: { VERCEL_GIT_COMMIT_SHA: bad }, git: () => '', now })
    assert.equal(v.sha, 'unknown', bad)
    assert.equal(v.source, 'none', bad)
  }
})

test('uppercase SHA is normalised to lowercase', () => {
  const v = resolveVersion({ env: { VERCEL_GIT_COMMIT_SHA: SHA.toUpperCase() }, git: () => '', now })
  assert.equal(v.sha, SHA)
})

test('writes dist/version.json as one JSON line', () => {
  const dir = mkdtempSync(join(tmpdir(), 'ver-'))
  writeVersion(dir, { sha: SHA, source: 'vercel', built_at: 'x' })
  assert.deepEqual(JSON.parse(readFileSync(join(dir, 'version.json'), 'utf8')), {
    sha: SHA,
    source: 'vercel',
    built_at: 'x',
  })
})
