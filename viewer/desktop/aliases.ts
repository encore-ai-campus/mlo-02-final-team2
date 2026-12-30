import { resolve } from 'node:path'

// viewer/core, viewer/skeleton은 이 폴더 밖에 있어 three를 여기 node_modules에서 찾게 알려 준다.
export const aliases = {
  '@viewer': resolve('..'),
  '@shared': resolve('shared'),
  '@app': resolve('renderer/src/app'),
  '@pages': resolve('renderer/src/pages'),
  '@features': resolve('renderer/src/features'),
  '@common': resolve('renderer/src/common'),
  'three/addons': resolve('node_modules/three/examples/jsm'),
  three: resolve('node_modules/three/build/three.module.js'),
}
