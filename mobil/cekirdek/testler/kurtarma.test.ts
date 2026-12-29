import test from 'node:test'
import assert from 'node:assert/strict'
import { spawn } from 'node:child_process'
import { mkdtempSync, writeFileSync, unlinkSync, readdirSync, rmdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { sahte, wav } from './ortakB.ts'

for(const mod of ['canli','kurtar']) test(mod+' her dış çağrıdan sonra süreç kesilir',async()=>{
  let iz:string[]=[],say=0
  async function dene(kes:number) {
    const kok=mkdtempSync(join(tmpdir(),'misola-b-'))
    if(mod==='kurtar') writeFileSync(join(kok,'a'.repeat(20)+'.wav'),wav(new Int16Array(4096).fill(3000)))
    try {
      const r=spawn(process.execPath,['--experimental-strip-types','--experimental-sqlite',
        fileURLToPath(new URL('ortakB.ts',import.meta.url)),'kes',kok,String(kes),mod],{timeout:8000,windowsHide:true})
      let cikti='',hata=''
      r.stdout.on('data',p=>{cikti+=p})
      r.stderr.on('data',p=>{hata+=p})
      const kod=await new Promise<number|null>((ok,red)=>{r.on('error',red);r.on('close',ok)})
      assert.equal(kod,kes?91:0,hata)
      if(!kes) {
        iz=JSON.parse(cikti)
        assert.ok(iz.includes('defter.ekle'))
        assert.ok(iz.indexOf('dosya.sil')>iz.indexOf('defter.ekle'))
      }
      const t=sahte(kok)
      try {
        const varMi=mod==='kurtar' || !kes || kes>iz.indexOf('wav')
        t.s.konu='Bahçe'
        await t.kayit.kurtar()
        await t.kayit.kurtar()
        const l=t.defter.notlar()
        assert.equal(l.length,Number(varMi),kes+' '+iz[kes-1])
        if(varMi) {
          assert.equal(l[0]!.metin,'Boru al')
          assert.ok(await t.kayit.sesYolu(l[0]!.id))
          if(l[0]!.kaynak==='kurtarıldı') assert.equal(t.defter.konuVar('Bahçe'),false)
          if(kes) say++
        }
        assert.equal(t.yerel.hepsi('select * from kayit_is').length,0)
        assert.deepEqual(await t.depo.tara(),[])
      } finally { t.kapat() }
    } finally {
      for(const ad of readdirSync(kok)) unlinkSync(join(kok,ad))
      rmdirSync(kok)
    }
  }
  await dene(0)
  for(let i=1;i<=iz.length;i+=4) {
    await Promise.all(iz.slice(i-1,i+3).map((_,j)=>dene(i+j)))
  }
  console.log(mod,iz.length,'kesinti,',say,'sesli, kayıp 0, çift 0')
})
