import {expect,test} from '@playwright/test'
import {createServer} from 'node:http'
import {createReadStream,mkdtempSync,rmSync,statSync} from 'node:fs'
import {resolve,join,sep,extname} from 'node:path'
import {tmpdir} from 'node:os'
import {execFileSync} from 'node:child_process'
import type {AddressInfo} from 'node:net'

test('stakeholders audit the live denominator, history and frozen stage evidence in either language',async({page})=>{
  test.setTimeout(150000)
  await page.setViewportSize({width:390,height:844})
  await page.goto('/')
  const guide=page.locator('.methodology')
  await guide.locator('>summary').focus()
  await page.keyboard.press('Enter')
  const open=async(id:string)=>{const r=guide.locator('[data-rule="'+id+'"]'); await r.locator('summary').click();return r}
  await expect((await open('conversion')).locator('[data-live]')).toHaveText('1,057 / 92,825 = 1.14%')
  await expect((await open('return')).locator('[data-live]')).toHaveText('8,046 / 92,825 = 8.67%')
  await page.getByRole('button',{name:'History',exact:true}).click()
  await expect(page.locator('.scope-caption')).toContainText('2020-11-01')
  await guide.locator('>summary').click()
  await expect((await open('purchasingSessions')).locator('[data-live]')).toHaveText('4,848')
  await page.getByRole('button',{name:'PT',exact:true}).click()
  await expect(guide.locator('>summary')).toHaveText('Como estes números são calculados')
  await expect(await open('funnel')).toContainText('denominador exato do percentual original não foi arquivado')
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true)
})

test('rendered figures reconcile to independent, adversarial source events and USD item lines',async({page})=>{
  const dir=mkdtempSync(join(tmpdir(),'signalpath-synthetic-source-'))
  const root=resolve('dist')
  const mime:Record<string,string>={'.html':'text/html','.js':'text/javascript','.css':'text/css','.json':'application/json'}
  // Serve the real bundle with only the two fixture tables substituted.
  // A loopback server also serves the DuckDB worker's synchronous HEAD/Range requests.
  const server=createServer((req,res)=>{
    const name=new URL(req.url||'/','http://localhost').pathname
    const fixture=/^\/data\/(mart_growth_(?:sessions|products)\.parquet)$/.exec(name)
    const file=fixture?join(dir,fixture[1]):resolve(root,'.'+(name==='/'?'/index.html':name))
    if(!fixture&&!file.startsWith(root+sep)){res.writeHead(404).end();return}
    let size=0
    try {size=statSync(file).size}catch{res.writeHead(404).end();return}
    const match=/^bytes=(\d+)-(\d*)$/.exec(req.headers.range||'')
    const start=match?Number(match[1]):0,end=match&&match[2]?Math.min(size-1,Number(match[2])):size-1
    if(start>end){res.writeHead(416).end();return}
    res.writeHead(match?206:200,{'Content-Type':mime[extname(file)]||'application/octet-stream','Content-Length':end-start+1,'Accept-Ranges':'bytes',...(match?{'Content-Range':`bytes ${start}-${end}/${size}`}:{})})
    if(req.method==='HEAD'){res.end();return}
    createReadStream(file,{start,end}).on('error',()=>res.destroy()).pipe(res)
  })
  try{
    execFileSync(process.env.SIGNALPATH_PYTHON||'python',['-m','quality.generate_fixture',dir])
    await new Promise<void>(done=>server.listen(0,'127.0.0.1',done))
    const {port}=server.address() as AddressInfo
    await page.goto('http://127.0.0.1:'+port+'/')
    const cards=page.locator('.metric-card strong')
    // U1 has two transactions in one session; U2 shares U1's session ID.
    // U4 has a purchase but missing session ID; viewed items carry USD 830.11 (excluded).
    await expect(cards).toHaveText(['5','6','60%','3','$18'])
    const guide=page.locator('.methodology')
    await guide.locator('>summary').click()
    const rawReadout=async(id:string)=>{const row=guide.locator('[data-rule="'+id+'"]');await row.locator('summary').click();return row.locator('[data-live]')}
    await expect(await rawReadout('revenue')).toHaveText('USD 17.9')
    await expect(await rawReadout('return')).toHaveText('3 / 5 = 60%')
    await page.getByRole('combobox',{name:'Device',exact:true}).selectOption('desktop')
    await expect(cards).toHaveText(['3','4','33.3%','2','$16'])
    // Tablet exists as a filter choice in the release, but has no synthetic events.
    await page.getByRole('combobox',{name:'Device',exact:true}).selectOption('tablet')
    await expect(cards).toHaveText(['0','0','—','0','$0'])
  }finally{
    server.closeAllConnections()
    if(server.listening)await new Promise<void>(done=>server.close(()=>done()))
    rmSync(dir,{recursive:true,force:true})
  }
})
