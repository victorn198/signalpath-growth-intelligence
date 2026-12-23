import { useState } from 'react'
import type { Lang } from './types'
import type { MartResult } from './queryMart'
import catalog from '../docs/metric-rules.json'

const fileBase='https://github.com/victorn198/signalpath-growth-intelligence/blob/main/'
const paths:Record<string,string>={sessions:'public/data/mart_growth_sessions.parquet',products:'public/data/mart_growth_products.parquet',reference:'pipeline/reference-export.json',query:'src/martQueries.ts',lenses:'src/innovation.tsx',charts:'src/components.tsx'}
const liveIds=['users','sessions','purchasers','purchasingSessions','conversion','revenue','productUnits','rows','days','returningUsers','return','efficiency','checks']
export function Methodology({lang,mart}:{lang:Lang;mart:MartResult}){
  const [open,setOpen]=useState(false)
  const pt=lang==='pt', i=pt?1:0, c=mart.current
  const n=(x:number)=>Number.isFinite(x)?new Intl.NumberFormat(pt?'pt-BR':'en-US',{maximumFractionDigits:2}).format(x):'—'
  const rate=(a:number,b:number)=>b>0?n(100*a/b)+'%':'—'
  const ratio=(a:number,b:number)=>b>0?n(a/b):'—'
  const live:Record<string,string>={users:n(c.users),sessions:n(c.sessions),purchasers:n(c.purchasers),purchasingSessions:n(c.purchasingSessions),conversion:n(c.purchasers)+' / '+n(c.users)+' = '+rate(c.purchasers,c.users),revenue:'USD '+n(c.productRevenue),productUnits:n(c.productUnits),rows:n(c.rows),days:n(c.days),returningUsers:n(c.returningUsers),return:n(c.returningUsers)+' / '+n(c.users)+' = '+rate(c.returningUsers,c.users),efficiency:'USD '+n(c.productRevenue)+' / '+n(c.purchasingSessions)+' = '+ratio(c.productRevenue,c.purchasingSessions),checks:'USD '+n(c.sessionRevenue)+' − '+n(c.productRevenue)+' = '+n(c.sessionRevenue-c.productRevenue)}
  return <details className="methodology" open={open} onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary>{pt?'Como estes números são calculados':'How these numbers are calculated'}</summary>
    {open&&<div className="method-body"><h2>{pt?'Guia de métricas':'Metric guide'}</h2>
      <p>{catalog.scope[i]}</p><p>{catalog.limits[i]}</p>
      <p><strong>{pt?'O que foi confirmado na origem: ':'What the source independently confirms: '}</strong>
      {pt?'No histórico completo, o controle publicado pelo Google confirma 4.295.584 eventos, 270.154 usuários e 92 dias. Os outros números foram conferidos nos marts, mas não contra os eventos originais completos.':'Across all history, Google’s published control confirms 4,295,584 events, 270,154 users and 92 days. Other figures have been checked on the marts, not independently against the full original event export.'}
      {' '}<a href="https://developers.google.com/static/analytics/bigquery/images/gms-query-results.png">{pt?'Ver o controle do Google':'View Google’s control'}</a></p>
      <p><strong>{pt?'Neste recorte':'Current selection'}:</strong> {mart.context.currentStart} → {mart.context.currentEnd}. {pt?'Os exemplos de referência abaixo mantêm as datas indicadas.':'The worked examples below keep their stated dates.'}</p>
      {catalog.rules.map(r=><details className="method-rule" data-rule={r.id} key={r.id}><summary>{r.name[i]}</summary><dl>
        <dt>{pt?'O que conta':'What counts'}</dt><dd>{r.grain[i]}</dd>
        <dt>{pt?'Cálculo e unidade':'Calculation and unit'}</dt><dd>{r.formula[i]}</dd>
        <dt>{pt?'Limites e exceções':'Limits and exceptions'}</dt><dd>{r.boundary[i]}</dd>
        <dt>{pt?'Exemplo de referência':'Worked example'}</dt><dd>{r.example[i]}</dd>
        {liveIds.includes(r.id)&&<><dt>{pt?'Valor neste recorte':'Value in this selection'}</dt><dd data-live>{live[r.id]}</dd></>}
        <dt>{pt?'Conferir a fonte':'Check the source'}</dt><dd>{r.sources.map(k=><a key={k} href={paths[k].startsWith('public/data/')?'./data/'+paths[k].split('/').pop():fileBase+paths[k]}>{paths[k].split('/').pop()}</a>)}</dd>
      </dl></details>)}
    </div>}</details>
}
