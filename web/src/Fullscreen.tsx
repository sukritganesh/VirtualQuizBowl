import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'
import { getCurrentWindow } from '@tauri-apps/api/window'

const storageKey = 'virtual-quiz-bowl.fullscreen'
const FullscreenContext = createContext<{ fullscreen: boolean; toggle: () => void; error: string } | null>(null)

export function FullscreenProvider({ children }: { children: ReactNode }) {
  const [fullscreen, setFullscreen] = useState(false)
  const [error, setError] = useState('')
  const pending = useRef(Promise.resolve())

  const changeMode = useCallback((mode: boolean | 'toggle') => {
    // A shortcut can arrive while Windows is still applying the previous change.
    pending.current = pending.current.then(async () => {
      const gameWindow = getCurrentWindow()
      const current = await gameWindow.isFullscreen()
      const next = mode === 'toggle' ? !current : mode
      if (current !== next) await gameWindow.setFullscreen(next)
      setFullscreen(next)
      setError('')
      if (mode === 'toggle') {
        try { localStorage.setItem(storageKey, String(next)) }
        catch { /* The window can still change mode without persistent storage. */ }
      }
    }).catch(() => setError('Couldn’t change the window mode. Please try again.'))
  }, [])

  useEffect(() => {
    let saved = false
    try { saved = localStorage.getItem(storageKey) === 'true' }
    catch { /* First launch and unavailable storage both start windowed. */ }
    changeMode(saved)

    function handleKey(event: KeyboardEvent) {
      if (event.key !== 'Enter' || !event.altKey || event.ctrlKey || event.shiftKey || event.metaKey) return
      event.preventDefault()
      event.stopPropagation()
      if (!event.repeat) changeMode('toggle')
    }
    window.addEventListener('keydown', handleKey, true)
    return () => window.removeEventListener('keydown', handleKey, true)
  }, [changeMode])

  return <FullscreenContext.Provider value={{ fullscreen, toggle: () => changeMode('toggle'), error }}>
    {children}
  </FullscreenContext.Provider>
}

export function FullscreenSetting() {
  const display = useContext(FullscreenContext)
  if (!display) throw new Error('FullscreenProvider is required.')
  return <div className="setting-row">
    <label className="setting-label fullscreen-setting">
      <span>Fullscreen</span>
      <kbd aria-hidden="true">Alt + Enter</kbd>
      <input type="checkbox" aria-keyshortcuts="Alt+Enter" checked={display.fullscreen} onChange={display.toggle}/>
    </label>
    {display.error && <p role="alert" className="file-error">{display.error}</p>}
  </div>
}
