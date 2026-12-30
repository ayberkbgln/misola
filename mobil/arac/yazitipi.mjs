// yazitipi/ içindeki değişken yazı tiplerinden telefonun kullandığı dört sabit kalınlığı üretir. Gerekir: harfbuzz (hb-subset). Kullanım: node arac/yazitipi.mjs
import { execFileSync } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const KOK = join(dirname(fileURLToPath(import.meta.url)), '..')
const L = [
  ['Geologica', 'Geologica', 'Light', 'wght=300 CRSV=0 SHRP=0 slnt=0'],
  ['HankenGrotesk', 'Hanken Grotesk', 'Regular', 'wght=400'],
  ['HankenGrotesk', 'Hanken Grotesk', 'Medium', 'wght=500'],
  ['HankenGrotesk', 'Hanken Grotesk', 'SemiBold', 'wght=600'],
]

const topla = (b) => {
  let t = 0
  for (let i = 0; i < b.length; i += 4) t = (t + ((b[i] << 24) | ((b[i + 1] ?? 0) << 16) | ((b[i + 2] ?? 0) << 8) | (b[i + 3] ?? 0))) >>> 0
  return t
}

/** iPhone yazı tipini dosya adıyla değil içindeki adla bulur, o yüzden ad tablosu yeniden yazılır. */
function adla(b, aile, kalinlik) {
  const n = b.readUInt16BE(4), T = Array.from({ length: n }, (_, i) => {
    const y = 12 + 16 * i, bas = b.readUInt32BE(y + 8)
    return [b.toString('latin1', y, y + 4), b.subarray(bas, bas + b.readUInt32BE(y + 12))]
  })
  const eski = T.find(([a]) => a === 'name')[1], metin = eski.readUInt16BE(4), adlar = new Map()
  for (let i = 0; i < eski.readUInt16BE(2); i++) {
    const [p, , dil, no, boy, yer] = Array.from({ length: 6 }, (_, k) => eski.readUInt16BE(6 + 12 * i + 2 * k))
    if (p === 3 && dil === 0x409) adlar.set(no, Buffer.from(eski.subarray(metin + yer, metin + yer + boy)).swap16().toString('utf16le'))
  }
  const ps = `${aile.replaceAll(' ', '')}-${kalinlik}`, tam = `${aile} ${kalinlik}`
  for (const no of adlar.keys()) if (![0, 5, 7, 8, 9, 11, 12, 13, 14].includes(no)) adlar.delete(no)
  for (const [no, y] of [[1, kalinlik === 'Regular' ? aile : tam], [2, 'Regular'], [3, `Misola;${ps}`], [4, tam], [6, ps], [16, aile], [17, kalinlik]]) adlar.set(no, y)
  const kayit = [], parca = []
  let yer = 0
  for (const [no, y] of [...adlar].sort((a, c) => a[0] - c[0])) {
    const m = Buffer.from(y, 'utf16le').swap16(), k = Buffer.alloc(12)
    ;[3, 1, 0x409, no, m.length, yer].forEach((v, i) => k.writeUInt16BE(v, 2 * i))
    kayit.push(k)
    parca.push(m)
    yer += m.length
  }
  const bas = Buffer.alloc(6)
  bas.writeUInt16BE(kayit.length, 2)
  bas.writeUInt16BE(6 + 12 * kayit.length, 4)
  T.find(([a]) => a === 'name')[1] = Buffer.concat([bas, ...kayit, ...parca])
  T.find(([a]) => a === 'head')[1] = Buffer.from(T.find(([a]) => a === 'head')[1])
  T.find(([a]) => a === 'head')[1].writeUInt32BE(0, 8)
  const dizin = Buffer.alloc(12 + 16 * n), govde = []
  b.copy(dizin, 0, 0, 12)
  let yazilan = dizin.length, head = 0
  T.forEach(([a, v], i) => {
    if (a === 'head') head = yazilan
    dizin.write(a, 12 + 16 * i, 'latin1')
    ;[topla(v), yazilan, v.length].forEach((s, k) => dizin.writeUInt32BE(s, 16 + 16 * i + 4 * k))
    const dolu = Buffer.concat([v, Buffer.alloc(-v.length & 3)])
    govde.push(dolu)
    yazilan += dolu.length
  })
  const s = Buffer.concat([dizin, ...govde])
  s.writeUInt32BE((0xB1B0AFBA - topla(s)) >>> 0, head + 8)
  return s
}

mkdirSync(join(KOK, 'yazitipi'), { recursive: true })
for (const [dosya, aile, kalinlik, eksen] of L) {
  const y = join(KOK, 'yazitipi', `${dosya}-${kalinlik}.ttf`)
  execFileSync('hb-subset', [join(KOK, '../yazitipi', `${dosya}.ttf`), '--unicodes=*', '--glyphs=*', '--layout-features=*', '--name-IDs=*', '--notdef-outline', '--glyph-names', `--variations=${eksen}`, `--output-file=${y}`])
  writeFileSync(y, adla(readFileSync(y), aile, kalinlik))
}
