import { openDatabaseSync } from 'expo-sqlite'
import type { Vt } from '../../cekirdek/temel.ts'

export interface AcikVt extends Vt {
  /** Bekleyen yazıları ana dosyaya geçirir: telefon yedeği tek ve tam bir dosya görsün. */
  topla(): void
}

export function vtAc(ad: string, klasor: string): AcikVt {
  const db = openDatabaseSync(ad, undefined, klasor)
  db.execSync('pragma journal_mode=wal; pragma synchronous=full; pragma secure_delete=on; pragma foreign_keys=on')
  return {
    calistir(sql, ...p) {
      const r = db.runSync(sql, p)
      return { degisen: r.changes, sonId: r.lastInsertRowId }
    },
    tek: <T>(sql: string, ...p: (string | number | null | Uint8Array)[]) => db.getFirstSync<T>(sql, p),
    hepsi: <T>(sql: string, ...p: (string | number | null | Uint8Array)[]) => db.getAllSync<T>(sql, p),
    islem(f) {
      db.execSync('begin immediate')
      try {
        const r = f()
        db.execSync('commit')
        return r
      } catch (e) {
        db.execSync('rollback')
        throw e
      }
    },
    topla() {
      db.getFirstSync('pragma wal_checkpoint(truncate)')
    },
  }
}
