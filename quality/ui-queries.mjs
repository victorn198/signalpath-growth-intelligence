// Actual dashboard SQL; independent raw oracle is implemented separately in Python/SQL.
import { readFileSync } from 'node:fs'
import ts from 'typescript'
const path=new URL('../src/martQueries.ts',import.meta.url)
const js=ts.transpileModule(readFileSync(path,'utf8'),{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText
const {buildMartQueries}=await import('data:text/javascript;base64,'+Buffer.from(js).toString('base64'))
const scopes=JSON.parse(readFileSync(0,'utf8'))
process.stdout.write(JSON.stringify(scopes.map(scope=>buildMartQueries(scope,'retention'))))
