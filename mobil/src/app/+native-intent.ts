import type { NativeIntent } from 'expo-router'
import { dinleAdresi, iste } from '../bag/istek.ts'

export const redirectSystemPath: NonNullable<NativeIntent['redirectSystemPath']> = ({ path, initial }) => {
  if (!dinleAdresi(path)) return path
  iste()
  return initial ? '/' : null
}
