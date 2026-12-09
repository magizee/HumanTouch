import { execFileSync } from 'node:child_process'
import { cpSync, mkdtempSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('..', import.meta.url))
const project = JSON.parse(readFileSync(join(root, '.vercel/project.json'), 'utf8'))
execFileSync('npm', ['run', 'build'], { cwd: root, stdio: 'inherit' })
const stage = mkdtempSync(join(tmpdir(), 'humantouch-static-'))
mkdirSync(join(stage, '.vercel/output'), { recursive: true })
writeFileSync(join(stage, '.vercel/project.json'), JSON.stringify(project))
writeFileSync(join(stage, '.vercel/output/config.json'), JSON.stringify({ version: 3, routes: [{ handle: 'filesystem' }, { src: '/.*', dest: '/index.html' }] }))
writeFileSync(join(stage, 'vercel.json'), JSON.stringify({ version: 2 }))
cpSync(join(root, 'dist'), join(stage, '.vercel/output/static'), { recursive: true })
execFileSync('vercel', ['deploy', stage, '--prebuilt', '--prod', '--yes', '--project', project.projectId, '--scope', project.orgId], { stdio: 'inherit' })
