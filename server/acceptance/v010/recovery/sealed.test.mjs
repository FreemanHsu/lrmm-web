import assert from 'node:assert/strict'
import { test } from 'node:test'
import { randomBytes } from 'node:crypto'
import { open, seal } from './sealed.mjs'

test('only the original context and key can restore both files',()=>{
  const key=randomBytes(32), context='pkg/test'
  const files=[Buffer.from('{"example":true}'),randomBytes(20003)]
  const sealed=seal(key, context, ...files)
  assert.deepEqual(open(key,context,sealed),files)
  assert.notDeepEqual(sealed,seal(key,context,...files))
  assert.throws(()=>open(key,context+'2',sealed))
  assert.throws(()=>open(randomBytes(32),context,sealed))
})

test('reject modified nonce, header, content, tag and truncation before exporting',()=>{
  const key=randomBytes(32)
  const blob=seal(key,'test',Buffer.from('123'),randomBytes(100))
  for(const n of [0,12,16,22,blob.length-1]){
    const bad=Buffer.from(blob)
    bad[n]^=1
    assert.throws(()=>open(key,'test',bad))
  }
  for(const n of [1,32,blob.length-1]) assert.throws(()=>open(key,'test',blob.subarray(0,n)))
  assert.throws(()=>seal(key,'test',Buffer.alloc(16384),Buffer.alloc(2)))
  assert.throws(()=>seal(key,'test',Buffer.alloc(3),Buffer.alloc(0)))
})
