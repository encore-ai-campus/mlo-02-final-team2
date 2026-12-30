import { createCipheriv, randomBytes } from 'node:crypto'
import { readFile } from 'node:fs/promises'
import path from 'node:path'
import { clipInfo, sealKeyFor } from '../main/keys/clip'

/** 예시 영상 자리. 저장소에는 영상을 올리지 않으므로 파일을 따로 넣어야 한다(fake/assets/README.md). */
const places = () =>
  [
    process.env.VIEWONGI_SAMPLE_CLIP,
    process.resourcesPath && path.join(process.resourcesPath, 'sample/original.mp4'),
    // 개발할 때는 viewer/desktop에서 켠다.
    path.resolve('fake/assets/original.mp4'),
  ].filter((p): p is string => !!p)

export async function readSample(): Promise<Buffer | null> {
  for (const p of places()) {
    try {
      return await readFile(p)
    } catch {
      // 다음 자리를 본다.
    }
  }
  return null
}

/** 집 엣지가 할 일을 대신한다: 새 클립 키로 암호화하고 그 키를 이 PC의 공개키로 감싼다. */
export async function sealSample(sample: Buffer, eventId: string, publicKey: string) {
  const key = randomBytes(32)
  const nonce = randomBytes(12)
  const c = createCipheriv('aes-256-gcm', key, nonce)
  c.setAAD(clipInfo(eventId))
  const cipher = Buffer.concat([c.update(sample), c.final(), c.getAuthTag()])
  const { enc, wrappedKey } = await sealKeyFor(publicKey, eventId, key)
  return { cipher, enc, wrapped_key: wrappedKey, nonce: nonce.toString('base64') }
}
