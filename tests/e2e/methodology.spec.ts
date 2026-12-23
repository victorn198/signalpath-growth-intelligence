import {expect,test} from '@playwright/test'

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
