// Acceptance fixture only. The mini holds opaque bytes, never the encryption key.
import assert from 'node:assert/strict'
import { createCipheriv, createDecipheriv, createHash, randomBytes } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, statSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { pathToFileURL } from 'node:url'

const pkg = '1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3'
const install = '/Users/jun/lrmm-v010'
const work = '/Users/jun/.codex/worktrees/server-v0-10/lrmm-web'
const max = 256 * 1024 * 1024
const hash = b => createHash('sha256').update(b).digest('hex')
const write = (path, body) => writeFileSync(path, body, {flag: 'wx', mode: 0o600})

export function seal(key, context, metadata, dump) {
  assert(metadata.length > 0 && metadata.length < 16384 && dump.length > 0 && dump.length <= max)
  const iv = randomBytes(12)
  const c = createCipheriv('aes-256-gcm', key, iv)
  c.setAAD(Buffer.from(context))
  const size = Buffer.alloc(4)
  size.writeUInt32BE(metadata.length)
  return Buffer.concat([iv, c.update(size), c.update(metadata), c.update(dump), c.final(), c.getAuthTag()])
}

export function open(key, context, blob) {
  assert(blob.length > 32 && blob.length <= max + 16416)
  const d = createDecipheriv('aes-256-gcm', key, blob.subarray(0,12))
  d.setAAD(Buffer.from(context))
  d.setAuthTag(blob.subarray(-16))
  const plain = Buffer.concat([d.update(blob.subarray(12,-16)), d.final()])
  const n = plain.readUInt32BE()
  assert(n > 0 && n < 16384 && plain.length > n+4)
  return [plain.subarray(4,n+4), plain.subarray(n+4)]
}

function privatePath(path, directory) {
  assert.equal(realpathSync(path), path)
  const s = statSync(path)
  assert.equal(s.uid, process.getuid())
  assert.equal(s.mode & 0o077, 0)
  if (directory) assert(s.isDirectory())
  else assert(s.isFile() && s.nlink === 1 && s.size <= max)
  return path
}

function roundtrip(name) {
  assert.equal(process.cwd(), work)
  assert.match(name, /^b-[0-9]{8}T[0-9]{6}Z-[0-9a-f]{16}$/)
  assert.equal(name.length, 35)
  process.umask(0o077)
  const src = privatePath(join(install,'var/s1/candidate/backups',name),true)
  const read = f => readFileSync(privatePath(join(src,f),false))
  assert.equal(hash(readFileSync(join(install,'SHA256SUMS'))), pkg)
  const meta = read('metadata.json')
  const m = JSON.parse(meta)
  assert(m.name === name && m.database === 'lrmm_s1_candidate' && m.accounts === 3 && m.characters === 3)
  assert(m.schema === 15 && m.manifest === JSON.parse(readFileSync('server/content/v010.json')).id)
  assert.equal(hash(readFileSync(join(install,'lrmm'))), m.software_sha256)
  const dump = read('database.dump')
  assert.equal(m.bytes, dump.length)
  assert.equal(hash(dump), m.sha256)
  const root = mkdtempSync(resolve('var/v010/sealed-'))
  console.log(root)
  const key = randomBytes(32)
  const context = pkg + '/' + name
  const file = join(root,'key.local')
  write(file, key)
  const blob = seal(key,context,meta,dump)
  const id = hash(blob)
  write(join(root,'receipt.json'), JSON.stringify({name,pkg,id,bytes:blob.length})+'\n')
  const guard = `set -eu
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
test "$(sysctl -n hw.model)" = Mac16,10
test "$(id -un)" = jun
cd ${install}
test "$(pwd -P)" = ${install}
test "$(shasum -a 256 SHA256SUMS|cut -d' ' -f1)" = ${pkg}
cmp var/s7/fixture.id var/s1/candidate/cluster.id
cd var/s7
test "$(pwd -P)" = ${install}/var/s7
test -O .
dir=sealed-${id}
`
  const ssh = (cmd,input) => execFileSync('/usr/bin/ssh', [
    '-T','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectTimeout=8',
    '-o','ServerAliveInterval=15','-o','ServerAliveCountMax=4','mini',guard+cmd
  ],{input,timeout:360000,maxBuffer:blob.length+1024,stdio:[input?'pipe':'ignore','pipe','inherit']})
  const verify = `
cd "$dir"
test "$(pwd -P)" = "${install}/var/s7/$dir"
test -O . && test -O snapshot && test ! -L snapshot && test -f snapshot || exit 5
test "$(stat -f %z snapshot)" = ${blob.length}
test "$(shasum -a 256 snapshot|cut -d' ' -f1)" = ${id}
`
  const start = Date.now()
  ssh('mkdir -m 700 "$dir"\nset -C\ncat > "$dir/snapshot"\n'+verify,blob)
  const stored = Date.now()
  const returned = ssh(verify+'cat snapshot')
  assert.equal(hash(returned),id)
  const [info, data] = open(readFileSync(privatePath(file,false)),context,returned)
  assert(info.equals(meta) && hash(data) === m.sha256)
  const dest = join(root,name)
  mkdirSync(dest,{mode:0o700})
  write(join(dest,'metadata.json'),info)
  write(join(dest,'database.dump'),data)
  const result = {name,id,bytes:blob.length,sha256:m.sha256,at:m.at,started:start,stored,verified:Date.now()}
  write(join(root,'verified.json'), JSON.stringify(result)+'\n')
  console.log(result)
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  assert.equal(process.argv.length,3)
  roundtrip(process.argv[2])
}
