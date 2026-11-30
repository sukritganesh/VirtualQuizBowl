import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { isTauri } from '@tauri-apps/api/core'
import { connectDesktopApi } from './desktopApi'
import { Home, type RoundSession } from './Home'
import { AudioProvider } from './AudioSettings'
import { Session } from './Session'
import { FullscreenProvider } from './Fullscreen'
import '../../design/trivia-ui/mockups/screen.css'
import './game.css'

function App() {
  const [session, play] = useState<RoundSession | null>(null)
  return <div className="stage">{session ? <Session {...session} onQuit={() => play(null)}/>
    : <Home onPlay={play}/>}</div>
}

const root = createRoot(document.getElementById('root')!)
if (isTauri()) {
  connectDesktopApi()
  root.render(<FullscreenProvider><AudioProvider><App/></AudioProvider></FullscreenProvider>)
} else {
  root.render(<main><h1>Virtual Quiz Bowl</h1><p>Open the installed Windows app to play.</p></main>)
}
