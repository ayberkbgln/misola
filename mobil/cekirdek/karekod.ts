const dizi='0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:'
// M düzeyinde veri, blok sayısı ve blok başına hata sözcüğü
const tablo:[number,number,number][]=[
  [16,1,10],[28,1,16],[44,1,26],[64,2,18],[86,2,24],
  [108,4,16],[124,4,18],[154,4,22],[182,5,22],[216,5,26]
]
function carp(a:number,b:number){
  let x=0
  while(b){
    if(b&1) x^=a
    a=(a<<1)^(a&128?285:0)
    b>>=1
  }
  return x
}
function hata(b:number[],n:number){
  let g=[1],x=1
  for(let i=0;i<n;i++){
    g=[...g,0].map((v,j)=>v^carp(g[j-1]??0,x))
    x=carp(x,2)
  }
  const r=b.concat(Array(n).fill(0))
  for(let i=0;i<b.length;i++){
    const c=r[i]!
    for(let j=0;j<=n;j++) r[i+j]=r[i+j]!^carp(g[j]!,c)
  }
  return r.slice(b.length)
}
export function sozcukler(t:string){
  const a=[...t].map(c=>dizi.indexOf(c))
  if(!a.length||a.includes(-1)) throw new RangeError()
  const boy=Math.ceil(a.length*5.5)
  const v=1+tablo.findIndex(([n],i)=>n*8>=boy+(i<9?13:15))
  if(!v) throw new RangeError()
  const [n,k,e]=tablo[v-1]!,bit:number[]=[],veri:number[]=[]
  function ekle(x:number,m:number){while(m) bit.push(x>>--m&1)}
  ekle(2,4); ekle(a.length,v<10?9:11)
  for(let i=0;i<a.length;i+=2){
    if(i+1<a.length) ekle(a[i]!*45+a[i+1]!,11)
    else ekle(a[i]!,6)
  }
  ekle(0,Math.min(4,8*n-bit.length))
  while(bit.length%8) bit.push(0)
  for(let i=0;i<bit.length;i+=8) veri.push(bit.slice(i,i+8).reduce((x,y)=>2*x+y))
  for(let i=0;veri.length<n;i++) veri.push(i%2?17:236)
  const blok=Array.from({length:k},(_,i)=>veri.splice(0,Math.floor(n/k)+Number(i>=k-n%k)))
  const kod:number[]=[]
  for(const l of [blok,blok.map(b=>hata(b,e))])
    for(let i=0;i<l[k-1]!.length;i++) for(const b of l) if(i<b.length) kod.push(b[i]!)
  return {v,kod}
}

function ceza(a:boolean[][]){
  const n=a.length
  let p=0,s=0
  function tara(l:boolean[]){
    const r=[n]
    let koyu=false
    for(const b of l){
      if(b!==koyu){koyu=b; r.push(0)}
      r[r.length-1]!++
    }
    r[0]!-=n
    for(const x of r) if(x>=5) p+=x-2
    r[0]!+=n
    if(koyu) r.push(0)
    r[r.length-1]!+=n
    for(let i=1;i+5<r.length;i+=2){
      const x=r[i]!
      if(r[i+1]!==x||r[i+2]!==3*x||r[i+3]!==x||r[i+4]!==x) continue
      if(r[i-1]!>=4*x&&r[i+5]!>=x) p+=40
      if(r[i+5]!>=4*x&&r[i-1]!>=x) p+=40
    }
  }
  for(let i=0;i<n;i++){
    tara(a[i]!)
    tara(a.map(l=>l[i]!))
    for(let j=0;j<n;j++){
      const b=a[i]![j]
      if(b) s++
      if(i&&j&&b===a[i-1]![j]&&b===a[i-1]![j-1]&&b===a[i]![j-1]) p+=3
    }
  }
  return p+10*Math.floor(Math.abs(20*s-10*n*n)/(n*n))
}
function bch(x:number,n:number,g:number){
  let r=x
  for(let i=0;i<n;i++) r=(r<<1)^((r>>(n-1))?g:0)
  return x<<n|r
}
export function matris(yazi:string):boolean[][]{
  const {v,kod}=sozcukler(yazi),n=v*4+17
  const a=Array.from({length:n},()=>new Array<boolean>(n))
  function koy(x:number,y:number,b:number){a[y]![x]=!!(b&1)}
  for(let i=0;i<n;i++){koy(6,i,1-i%2); koy(i,6,1-i%2)}
  function kare(x:number,y:number,k:number){
    for(let i=-k;i<=k;i++) for(let j=-k;j<=k;j++){
      if(x+i<0||y+j<0||x+i>=n||y+j>=n) continue
      const r=Math.max(Math.abs(i),Math.abs(j))
      koy(x+i,y+j,Number(k===4?r!==2&&r!==4:r!==1))
    }
  }
  kare(3,3,4); kare(n-4,3,4); kare(3,n-4,4)
  const merkez=v===1?[]:v<7?[6,n-7]:[6,2*v+8,n-7]
  for(const x of merkez) for(const y of merkez)
    if(!(x===6&&(y===6||y===n-7)||y===6&&x===n-7)) kare(x,y,2)
  if(v>=7){
    const h=bch(v,12,0x1f25)
    for(let i=0;i<18;i++){
      const x=n-11+i%3,y=Math.floor(i/3)
      koy(x,y,h>>i); koy(y,x,h>>i)
    }
  }
  function bicim(m:number){
    const h=bch(m,10,0x537)^0x5412
    for(let i=0;i<15;i++){
      if(i<8) koy(8,i<6?i:i+1,h>>i)
      else koy(i===8?7:14-i,8,h>>i)
      if(i<8) koy(n-1-i,8,h>>i)
      else koy(8,n-15+i,h>>i)
    }
    koy(8,n-8,1)
  }
  bicim(0)
  const hucre:[number,number,number][]=[]
  let yukari=true,i=0
  for(let j=n-1;j>0;j-=2){
    if(j===6) j--
    for(let r=0;r<n;r++) for(const x of [j,j-1]){
      const y=yukari?n-1-r:r
      if(a[y]![x]!==undefined) continue
      hucre.push([x,y,(kod[i>>3]??0)>>(7-i%8)&1])
      i++
    }
    yukari=!yukari
  }
  let en=Infinity,son:boolean[][]=[]
  for(let m=0;m<8;m++){
    bicim(m)
    for(const [x,y,b] of hucre){
      const t=x*y
      const maske=[(x+y)%2,y%2,x%3,(x+y)%3,((y>>1)+Math.floor(x/3))%2,
        t%2+t%3,(t%2+t%3)%2,(t%3+x+y)%2][m]
      koy(x,y,b^Number(maske===0))
    }
    const p=ceza(a)
    if(p<en){en=p; son=a.map(l=>l.slice())}
  }
  return son
}
