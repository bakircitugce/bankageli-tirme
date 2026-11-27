/**
 * Ekrana gömülü metin yok — görünen her yazı sözlükten gelir (TR/EN).
 *
 * src altındaki her .tsx dosyası sözdizimi ağacıyla gezilir (metin araması değil). Bulgu sayılanlar: JSX içindeki harfli
 * düz metin (<p>Merhaba</p>) ve görünen özniteliklerde ya da JSX çocuklarında harfli sabit yazı, koşullu / birleştirilmiş /
 * şablon içinde olsa bile. Bulgu sayılmayanlar: çağrı argümanları (t('anahtar')), className gibi görünmeyen öznitelikler,
 * karşılaştırmalar. Kırılırsa: dil değiştirilince ekranın bir kısmı Türkçe kalır.
 */
import { readdirSync, readFileSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { parse } from '@babel/parser'
import { describe, expect, it } from 'vitest'

const KAYNAK = resolve(process.cwd(), 'src')
const GORUNEN_OZNITELIKLER = new Set(['placeholder', 'title', 'alt', 'aria-label', 'aria-description', 'label'])
const HARF = /\p{L}/u

interface Dugum {
  type: string
  loc?: { start: { line: number } }
  [alan: string]: unknown
}

const dugumMu = (deger: unknown): deger is Dugum =>
  !!deger && typeof deger === 'object' && typeof (deger as { type?: unknown }).type === 'string'

function tsxDosyalari(dizin: string): string[] {
  return readdirSync(dizin, { withFileTypes: true }).flatMap((oge) => {
    const yol = join(dizin, oge.name)
    if (oge.isDirectory()) return tsxDosyalari(yol)
    return oge.name.endsWith('.tsx') ? [yol] : []
  })
}

/** Bir ifadenin ekrana yazı olarak çıkabilecek sabit parçaları (çağrıların içine girilmez). */
function gorunurSabitler(ifade: unknown): string[] {
  if (!dugumMu(ifade)) return []
  switch (ifade.type) {
    case 'StringLiteral':
      return typeof ifade.value === 'string' && HARF.test(ifade.value) ? [ifade.value] : []
    case 'TemplateLiteral':
      return [
        ...((ifade.quasis as Dugum[]) ?? []).map((q) => (q.value as { cooked?: string } | undefined)?.cooked ?? '').filter((m) => HARF.test(m)),
        ...((ifade.expressions as Dugum[]) ?? []).flatMap(gorunurSabitler),
      ]
    case 'BinaryExpression':
      return ifade.operator === '+' ? [...gorunurSabitler(ifade.left), ...gorunurSabitler(ifade.right)] : []
    case 'ConditionalExpression':
      return [...gorunurSabitler(ifade.consequent), ...gorunurSabitler(ifade.alternate)]
    case 'LogicalExpression':
      return [...gorunurSabitler(ifade.left), ...gorunurSabitler(ifade.right)]
    case 'JSXExpressionContainer':
      return gorunurSabitler(ifade.expression)
    default:
      return []
  }
}

function bulgular(dosya: string): string[] {
  const agac = parse(readFileSync(dosya, 'utf8'), { sourceType: 'module', plugins: ['jsx', 'typescript'] })
  const sonuc: string[] = []
  const ad = relative(process.cwd(), dosya)
  const gez = (dugum: unknown): void => {
    if (Array.isArray(dugum)) {
      dugum.forEach(gez)
      return
    }
    if (!dugumMu(dugum)) return
    if (dugum.type === 'JSXText' && typeof dugum.value === 'string' && HARF.test(dugum.value)) {
      sonuc.push(`${ad}:${dugum.loc?.start.line}: "${dugum.value.trim()}"`)
    }
    if (dugum.type === 'JSXAttribute') {
      const isim = (dugum.name as Dugum | undefined)?.name
      if (typeof isim === 'string' && GORUNEN_OZNITELIKLER.has(isim)) {
        for (const metin of gorunurSabitler(dugum.value)) sonuc.push(`${ad}:${dugum.loc?.start.line}: ${isim}="${metin}"`)
      }
      return
    }
    if (dugum.type === 'JSXExpressionContainer') {
      for (const metin of gorunurSabitler(dugum.expression)) sonuc.push(`${ad}:${dugum.loc?.start.line}: {"${metin}"}`)
    }
    for (const [anahtar, deger] of Object.entries(dugum)) {
      if (anahtar === 'loc' || anahtar === 'type') continue
      gez(deger)
    }
  }
  gez(agac.program.body)
  return sonuc
}

describe('gömülü metin', () => {
  it('src altındaki hiçbir .tsx dosyasında ekrana çıkan sabit yazı yok', () => {
    const dosyalar = tsxDosyalari(KAYNAK)
    expect(dosyalar.length).toBeGreaterThan(0)
    expect(dosyalar.flatMap(bulgular)).toEqual([])
  })
})
