import { type RefObject, useEffect } from 'react'
import { replay, useReplay } from '@features/replay'

/** 원본을 보는 동안에는 영상의 시각을 t로 쓴다. 타임라인을 끌면 영상을 그 자리로 옮긴다. */
export function useVideoClock(ref: RefObject<HTMLVideoElement | null>): void {
  useEffect(() => {
    const video = ref.current!
    let mine = false
    let frame = 0
    const follow = () => {
      if (!video.paused && !video.seeking) {
        mine = true
        replay.seek(video.currentTime)
        mine = false
      }
      frame = requestAnimationFrame(follow)
    }
    const now = useReplay.getState()
    replay.videoLeads(true)
    video.playbackRate = now.speed
    video.currentTime = now.t
    if (now.playing) void video.play().catch(replay.pause)
    video.onended = replay.pause
    const off = useReplay.subscribe((a, b) => {
      if (a.t !== b.t && !mine) video.currentTime = a.t
      if (a.speed !== b.speed) video.playbackRate = a.speed
      if (a.playing !== b.playing) a.playing ? void video.play().catch(replay.pause) : video.pause()
    })
    frame = requestAnimationFrame(follow)
    return () => {
      cancelAnimationFrame(frame)
      off()
      video.onended = null
      video.pause()
      replay.videoLeads(false)
    }
  }, [ref])
}
