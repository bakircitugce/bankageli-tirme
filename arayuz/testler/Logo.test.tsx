/** Logo işareti: aynı sayfadaki iki işaret ayrı gradyan kimliği taşır. Kırılırsa: gizli bir daldaki ilk işaret ötekinin dolgusunu siler (giriş sayfasında boş kare). */
import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { LogoIsareti } from '../src/bilesenler/Logo'

describe('logo işareti', () => {
  it('her örnek kendi gradyanını tanımlar ve kullanır', () => {
    const { container } = render(
      <div>
        <LogoIsareti />
        <LogoIsareti />
      </div>,
    )
    const gradyanlar = Array.from(container.querySelectorAll('linearGradient')).map((g) => g.id)
    expect(gradyanlar).toHaveLength(2)
    expect(new Set(gradyanlar).size).toBe(2)
    const dolgular = Array.from(container.querySelectorAll('rect')).map((r) => r.getAttribute('fill'))
    expect(dolgular).toEqual(gradyanlar.map((g) => `url(#${g})`))
  })
})
