import { readFile, writeFile } from 'node:fs/promises'
import Ajv from 'ajv/dist/2020.js'
import standalone from 'ajv/dist/standalone/index.js'

const schema = JSON.parse(await readFile('schemas/trivia-set.schema.json', 'utf8'))
const ajv = new Ajv({ code: { source: true } })
// WebView2 runs with a strict script policy. Generate the validator at build time.
await writeFile('web/src/validate-set.cjs', standalone(ajv, ajv.compile(schema)))
