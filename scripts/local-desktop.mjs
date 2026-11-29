import { spawn } from 'node:child_process'
import { resolve } from 'node:path'

const root = process.cwd()
const child = spawn(resolve(root, 'src-tauri/target/debug/virtual-quiz-bowl.exe'), [], {
  cwd: root, stdio: 'inherit', env: { ...process.env, VQB_DEV_ROOT: root },
})
child.on('error', error => { console.error(error.message); process.exitCode = 1 })
child.on('exit', code => { process.exitCode = code ?? 1 })
