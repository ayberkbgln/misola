/** Ekranların dinlediği tek değer. React tarafı: kanca.ts */
export interface Depo<T> {
  al(): T
  koy(v: T): void
  dinle(f: () => void): () => void
}

export function depo<T>(ilk: T): Depo<T> {
  let v = ilk
  const L = new Set<() => void>()
  return {
    al: () => v,
    koy(y) {
      v = y
      L.forEach((f) => f())
    },
    dinle(f) {
      L.add(f)
      return () => void L.delete(f)
    },
  }
}
