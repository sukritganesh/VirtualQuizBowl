import { useEffect, useState } from 'react'
import { enableAi, readAiStatus, type AiStatus } from './desktopApi'

export function useLocalAi() {
  const [status, setStatus] = useState<Pick<AiStatus, 'phase' | 'message'>>({ phase: 'off', message: '' })
  useEffect(() => {
    let active = true
    let timer: number
    async function refresh() {
      try {
        const next = await readAiStatus()
        if (active) setStatus(previous => previous.phase === next.phase && previous.message === next.message
          ? previous : { phase: next.phase, message: next.message })
      } catch {
        if (active) setStatus({ phase: 'error', message: 'Local AI status is unavailable.' })
      }
      if (active) timer = window.setTimeout(refresh, 1000)
    }
    void refresh()
    return () => { active = false; window.clearTimeout(timer) }
  }, [])
  async function setup() {
    setStatus({ phase: 'working', message: 'Starting setup' })
    try { await enableAi() }
    catch (error) { setStatus({ phase: 'error', message: String(error) }) }
  }
  return { ...status, setup }
}

export function LocalAiSetup({ phase, message, setup }: ReturnType<typeof useLocalAi>) {
  return <section className="local-ai" aria-label="Local AI setup">
    <strong>{phase === 'working' ? 'Setting up local AI' : 'Spoken answer scoring'}</strong>
    <p role="status">{phase === 'off' ? 'Optional download · NVIDIA GPU required. Allow 20 GB of free space.' : message}</p>
    <div className="ai-setup-action">
      {phase !== 'working' && <button type="button" className="quiet" onClick={() => void setup()}>
        {phase === 'error' ? 'Retry setup' : 'Set up local AI'}</button>}
      <span>Manual scoring is ready to play.</span>
    </div>
  </section>
}
