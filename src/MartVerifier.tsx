import { useState } from 'react'
import { CheckCircle2, DatabaseZap, LoaderCircle } from 'lucide-react'
import { verifySessionRows } from './queryMart'
import type { Lang } from './types'

export function MartVerifier({ lang }: { lang: Lang }) {
  const [state, setState] = useState<'idle'|'loading'|'ready'|'error'>('idle')
  const [rows, setRows] = useState(0)
  const verify = async () => {
    setState('loading')
    try {
      setRows(await verifySessionRows())
      setState('ready')
    } catch { setState('error') }
  }
  return <button className={`mart-verify ${state}`} onClick={verify} disabled={state === 'loading'}>
    {state === 'loading' ? <LoaderCircle className="spin" size={17}/> : state === 'ready' ? <CheckCircle2 size={17}/> : <DatabaseZap size={17}/>}
    {state === 'ready' ? `${rows.toLocaleString()} ${lang === 'pt' ? 'linhas verificadas no navegador' : 'rows verified in-browser'}` : state === 'error' ? (lang === 'pt' ? 'Falha na verificação local' : 'Local verification failed') : (lang === 'pt' ? 'Verificar mart com DuckDB-WASM' : 'Verify mart with DuckDB-WASM')}
  </button>
}
