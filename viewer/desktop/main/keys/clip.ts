import { createDecipheriv } from 'node:crypto'
import { AeadId, CipherSuite, KdfId, KemId } from 'hpke-js'

/**
 * 영상 암호 규격은 1/11 전에 정한다(HPKE가 폰에서 도는지 확인 뒤).
 * 바뀌면 이 파일만 고친다.
 */
const suite = new CipherSuite({ kem: KemId.DhkemX25519HkdfSha256, kdf: KdfId.HkdfSha256, aead: AeadId.Aes256Gcm })
const TAG = 16
export const clipInfo = (eventId: string) => new TextEncoder().encode(`viewongi clip ${eventId}`)
const own = (b: Uint8Array) => new Uint8Array(b).buffer

export type DeviceKeys = { publicKey: string; privateKey: string }

export async function createDeviceKeys(): Promise<DeviceKeys> {
  const pair = await suite.kem.generateKeyPair()
  const [pub, priv] = await Promise.all([suite.kem.serializePublicKey(pair.publicKey), suite.kem.serializePrivateKey(pair.privateKey)])
  return { publicKey: Buffer.from(pub).toString('base64'), privateKey: Buffer.from(priv).toString('base64') }
}

export async function openClip(
  p: { eventId: string; privateKey: string; enc: string; wrappedKey: string; nonce: string; cipher: Uint8Array },
): Promise<Buffer> {
  const info = clipInfo(p.eventId)
  const recipientKey = await suite.kem.importKey('raw', own(Buffer.from(p.privateKey, 'base64')), false)
  const clipKey = Buffer.from(
    await suite.open({ recipientKey, enc: own(Buffer.from(p.enc, 'base64')), info: own(info) }, own(Buffer.from(p.wrappedKey, 'base64'))),
  )
  try {
    const d = createDecipheriv('aes-256-gcm', clipKey, Buffer.from(p.nonce, 'base64'))
    d.setAAD(info)
    d.setAuthTag(p.cipher.subarray(p.cipher.length - TAG))
    const plain = d.update(p.cipher.subarray(0, p.cipher.length - TAG))
    // 여기서 틀리면 예외가 난다. 검사가 끝나기 전에는 plain을 밖으로 넘기지 않는다.
    d.final()
    return plain
  } finally {
    clipKey.fill(0)
  }
}

/** 시험과 더미가 집 엣지 자리를 대신할 때 쓴다. */
export async function sealKeyFor(publicKey: string, eventId: string, clipKey: Uint8Array) {
  const recipientPublicKey = await suite.kem.importKey('raw', own(Buffer.from(publicKey, 'base64')), true)
  const r = await suite.seal({ recipientPublicKey, info: own(clipInfo(eventId)) }, own(clipKey))
  return { enc: Buffer.from(r.enc).toString('base64'), wrappedKey: Buffer.from(r.ct).toString('base64') }
}
