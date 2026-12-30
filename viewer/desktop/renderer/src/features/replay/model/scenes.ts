import { SkeletonView } from '@viewer/skeleton/SkeletonView'

/**
 * 리얼리티뷰 부품을 끼우는 자리. SceneView 약속을 지키는 부품을 viewer/reality에 만들고
 * 여기에 넣으면 된다. 비어 있는 동안에는 3D 모델링 뷰로 바꿔 보여 준다.
 */
export const REALITY: ((box: HTMLElement) => SkeletonView) | null = null
export const openSkeleton = (...args: ConstructorParameters<typeof SkeletonView>) => new SkeletonView(...args)
