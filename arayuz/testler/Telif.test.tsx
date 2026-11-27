/**
 * Yazılı koruma notu (T-31 (3)): giriş sayfasında ve kabukta telif satırı, iki dilde sözlükten; sahibin adı tek yerden (package.json
 * "author", __SAHIP__) gelir ve depo kökündeki LICENSE aynı adı taşır; paket kaydı açık kaynak lisansı söylemez (UNLICENSED).
 * T-42: telif notunun gösterildiği iki yerde açık kaynak satırı da var (psycopg'nin telif notu ve lisans metinlerinin yeri — LGPL-3.0
 * md. 4(c): telif notu gösteren program kitaplığın telif notunu da gösterir). T-52 (K-85): lxml'in içindeki GNU libiconv'un telif notu
 * da (LGPL-2.1 md. 6, aynı kural). K-76 e (Mehmet 23.11 "Evet, ekle"): LICENSE iki dilde
 * LGPL istisnasını taşır — LGPL-3.0 md. 4: birleşik eserin koşulları kitaplığın değiştirilmesini ve bu değişikliklerin hatasını
 * ayıklamak için tersine mühendisliği kısıtlamamalı; cümle yalnız Mehmet'in kararıyla değişir.
 * Kırılırsa: ekranda telif notu görünmez, İngilizce ekranda Türkçe kalır, sahibin adı değişince LICENSE eski adla kalır, ya da paket
 * LGPL'in istediği notu ya da istisnayı taşımadan dağıtılır (telif notu kitaplığın değiştirilmesini de yasaklamış olur).
 */
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Kabuk from '../src/bilesenler/Kabuk'
import Uygulama from '../src/Uygulama'
import { oturumluCiz, sahteFetch } from './yardimci'

const paket = JSON.parse(readFileSync(resolve(process.cwd(), 'package.json'), 'utf8')) as { author?: string; license?: string }
const LISANS_METNI = readFileSync(resolve(process.cwd(), '..', 'LICENSE'), 'utf8')
const SAHIP = paket.author ?? ''
const ACIK_KAYNAK_TR =
  'Açık kaynak bileşenler: psycopg © 2020 The Psycopg Team (LGPL-3.0), GNU libiconv © 1999-2024 Free Software Foundation, Inc. ' +
  '(LGPL-2.1; lxml içinde) ve diğerleri · lisanslar: UCUNCU-TARAF-LISANSLARI.txt'
const ACIK_KAYNAK_EN =
  'Open-source components: psycopg © 2020 The Psycopg Team (LGPL-3.0), GNU libiconv © 1999-2024 Free Software Foundation, Inc. ' +
  '(LGPL-2.1; in lxml) and others · licenses: UCUNCU-TARAF-LISANSLARI.txt'
const LGPL_ISTISNASI_TR =
  'LGPL lisanslı bileşenleri (ör. psycopg) değiştirmek ve bu değişikliklerin hatalarını ayıklamak için gereken ölçüde tersine ' +
  'mühendislik bu notla yasaklanmış sayılmaz; bileşenlerin listesi ve lisansları UCUNCU-TARAF-LISANSLARI.txt dosyasındadır.'
const LGPL_ISTISNASI_EN =
  'Modifying LGPL-licensed components (e.g. psycopg), and reverse engineering to the extent necessary to debug such modifications, ' +
  'are not prohibited by this notice; the components and their licenses are listed in UCUNCU-TARAF-LISANSLARI.txt.'

describe('telif notu', () => {
  it('giriş sayfasının altında telif satırı; İngilizce ekranda İngilizce', async () => {
    sahteFetch([{ yol: '/api/oturum', durum: 401, govde: { kod: 'oturum_yok', mesaj: '' } }])
    render(<Uygulama />)
    expect(await screen.findByText(`© 2026 ${SAHIP} · Tüm hakları saklıdır`)).toBeInTheDocument()
    expect(screen.getByText(ACIK_KAYNAK_TR)).toBeInTheDocument()
    await userEvent.selectOptions(screen.getByRole('combobox'), 'en')
    expect(await screen.findByText(`© 2026 ${SAHIP} · All rights reserved`)).toBeInTheDocument()
    expect(screen.getByText(ACIK_KAYNAK_EN)).toBeInTheDocument()
  })

  it('kabuğun sol rayının en altında telif satırı', () => {
    sahteFetch([])
    oturumluCiz(<Kabuk />)
    expect(screen.getByText(`© 2026 ${SAHIP} · Tüm hakları saklıdır`)).toBeInTheDocument()
    expect(screen.getByText(ACIK_KAYNAK_TR)).toBeInTheDocument()
  })

  it('sahibin adı tek yerden: LICENSE aynı adı taşır; paket açık kaynak lisansı söylemez', () => {
    expect(SAHIP).not.toBe('')
    expect(LISANS_METNI).toContain(`Telif hakkı © 2026 ${SAHIP}. Tüm hakları saklıdır.`)
    expect(LISANS_METNI).toContain(`Copyright © 2026 ${SAHIP}. All rights reserved.`)
    expect(paket.license).toBe('UNLICENSED')
  })

  it('LGPL istisnası: telif notu LGPL bileşenlerini değiştirmeyi ve bunun için tersine mühendisliği yasaklamaz (iki dilde)', () => {
    const duzMetin = LISANS_METNI.replace(/\s+/g, ' ') // satır kırılımı cümleyi bölmesin
    expect(duzMetin).toContain(LGPL_ISTISNASI_TR)
    expect(duzMetin).toContain(LGPL_ISTISNASI_EN)
  })
})
