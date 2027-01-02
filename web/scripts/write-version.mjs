#!/usr/bin/env node
// S38: writes dist/version.json after `vite build`, so anyone (and the scheduled freshness
// check, scripts/check_live_freshness.py) can read which commit the live web app was built
// from. Until this existed the only way to tell was `vercel ls` plus a CSS-font comparison,
// which is how S37 found production stuck on the 2026-10-09 build for 69 days.
//
// Source of the SHA, in order: VERCEL_GIT_COMMIT_SHA (set on every Vercel git deployment),
// then `git rev-parse HEAD` (local and CI builds), else "unknown". A value that is not a
// full 40-hex SHA is recorded as "unknown" rather than trusted: the freshness check treats
// "unknown" as a failure, so a broken source shows up as an alert, never as a pass.
import { execFileSync } from 'node:child_process'
import { mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const SHA_RE = /^[0-9a-f]{40}$/

function gitHead() {
  try {
    return execFileSync('git', ['rev-parse', 'HEAD'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim()
  } catch {
    return ''
  }
}

export function resolveVersion({ env = process.env, git = gitHead, now = () => new Date() } = {}) {
  const fromVercel = String(env.VERCEL_GIT_COMMIT_SHA ?? '').trim().toLowerCase()
  let sha = fromVercel
  let source = 'vercel'
  if (!sha) {
    sha = String(git() ?? '').trim().toLowerCase()
    source = 'git'
  }
  if (!SHA_RE.test(sha)) {
    sha = 'unknown'
    source = 'none'
  }
  return { sha, source, built_at: now().toISOString() }
}

export function writeVersion(outDir, version) {
  mkdirSync(outDir, { recursive: true })
  writeFileSync(join(outDir, 'version.json'), `${JSON.stringify(version)}\n`)
}

if (process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1]) {
  const version = resolveVersion()
  writeVersion('dist', version)
  console.log(`version.json: sha=${version.sha} source=${version.source}`)
}
