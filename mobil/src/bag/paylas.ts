import { File, Paths } from 'expo-file-system'
import { shareAsync } from 'expo-sharing'
import { zipYaz } from '../../cekirdek/zip.ts'
import type { MdDosya } from '../../cekirdek/defter.ts'

/** Notları Windows'taki klasör düzeninde, tek zip olarak paylaşır. */
export async function zipPaylas(L: Iterable<MdDosya>, ad: string) {
  const f = new File(Paths.cache, `${ad}.zip`), y = new TextEncoder()
  f.create({ overwrite: true })
  f.write(zipYaz([...L].map((d) => ({ yol: d.yol, icerik: y.encode(d.icerik) }))))
  try {
    await shareAsync(f.uri, { mimeType: 'application/zip', UTI: 'public.zip-archive' })
  } finally {
    if (Paths.cache.exists && f.exists) f.delete()
  }
}
