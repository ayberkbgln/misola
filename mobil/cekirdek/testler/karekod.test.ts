import test from 'node:test'
import assert from 'node:assert/strict'
import { matris,sozcukler } from '../karekod.ts'

test('1-M veri ve Reed-Solomon',()=>{
  assert.equal(Buffer.from(sozcukler('HELLO WORLD').kod).toString('hex'),
    '205b0b78d172dc4d4340ec11ec11ec11c4232777ebd7e7e25d17')
})

// Biçim sözcüğünü tablodan bul, sabit alanları atla, veri bloklarını ayır.
function oku(a:boolean[][]){
  const n=a.length,v=(n-17)/4
  const bicim=parseInt(a[8]!.slice(-8).map(Number).join(''),2)
  const m=[0x5412,0x5125,0x5e7c,0x5b4b,0x45f9,0x40ce,0x4f97,0x4aa0].findIndex(x=>(x&255)===bicim)
  assert.ok(m>=0)
  const merkez=[[],[],[6,18],[6,22],[6,26],[6,30],[6,34],[6,22,38],[6,24,42],[6,26,46],[6,28,50]][v]!
  const bits:number[]=[]
  for(let h=0;h<n>>1;h++){
    for(let i=0;i<2*n;i++){
      const j=n-1-2*h,x=j-(j<=6?1:0)-i%2,y=h%2?i>>1:n-1-(i>>1)
      if(x===6||y===6||x<9&&y<9||x>=n-8&&y<9||x<9&&y>=n-8) continue
      if(v>=7&&(x<6&&y>=n-11||y<6&&x>=n-11)) continue
      if(merkez.some(c=>Math.abs(c-x)<=2&&merkez.some(r=>Math.abs(r-y)<=2&&
        !(c===6&&r===n-7||r===6&&c===n-7)))) continue
      const p=x*y
      const ters=[x%2===y%2,!(y%2),!(x%3),!((x+y)%3),!((Math.floor(x/3)+Math.floor(y/2))%2),
        p%6===0,p%2===p%3%2,(x+y)%2===p%3%2][m]
      bits.push(Number(a[y]![x]!==ters))
    }
  }
  const bloklar=[[],[16],[28],[44],[32,32],[43,43],[27,27,27,27],[31,31,31,31],[38,38,39,39],[36,36,36,37,37],[43,43,43,43,44]][v]!
  const l=bloklar.map(()=>[] as number[])
  for(let j=0;j<Math.max(...bloklar);j++)
    bloklar.forEach((k,i)=>{if(j<k) l[i]!.push(...bits.splice(0,8))})
  const b=l.flat(),al=(k:number)=>parseInt(b.splice(0,k).join(''),2)
  assert.equal(al(4),2)
  const boy=al(v<10?9:11),d='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:'
  let t=''
  while(t.length+1<boy){const u=al(11); t+=d.charAt(Math.floor(u/45))+d.charAt(u%45)}
  if(boy%2) t+=d.charAt(al(6))
  return t
}
test('Bağımsız okuyucu, on sürüm ve iki eşleştirme kodu',()=>{
  for(const [i,n] of [20,38,61,90,122,154,178,221,262,311].entries()){
    const t='AB:9'.repeat(80).slice(0,n),a=matris(t)
    assert.equal(a.length,21+4*i)
    assert.equal(oku(a),t)
  }
  for(const t of ['HELLO WORLD','MISOLA:A:'+'A'.repeat(32),'MISOLA:B:'+'B'.repeat(64)]) assert.equal(oku(matris(t)),t)
  assert.throws(()=>matris('a'))
  assert.throws(()=>matris('X'.repeat(312)))
})
