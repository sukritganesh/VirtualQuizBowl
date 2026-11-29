import { invoke } from '@tauri-apps/api/core'

export type AiStatus = {
  phase: 'off' | 'working' | 'ready' | 'error'
  message: string
  port: number | null
  token: string | null
}

export const readAiStatus = () => invoke<AiStatus>('ai_status')
export const enableAi = () => invoke<void>('enable_ai')

// Tests can supply fetch directly. The installed app resolves the worker's private
// endpoint for every request so a successful retry can replace a failed worker.
export let fetchLocal: typeof fetch = (input, init) => fetch(input, init)
export function connectDesktopApi() {
  fetchLocal = async (input, init) => {
    const { phase, port, token } = await readAiStatus()
    if (phase !== 'ready' || !port || !token) throw new Error('Set up local AI on Home to use this feature.')
    const headers = new Headers(init?.headers)
    headers.set('X-VQB-Session', token)
    return fetch('http://127.0.0.1:' + port + input, { ...init, headers, redirect: 'error' })
  }
}
