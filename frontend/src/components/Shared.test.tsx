import { describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import { DemoTag, DensityPill } from './Shared'

describe('traffic status labels', () => {
  it('clearly labels simulated data', () => {
    render(<DemoTag />)
    expect(screen.getByText('DEMO DATA')).toBeTruthy()
  })

  it('applies the severe congestion status class', () => {
    render(<DensityPill level="severe" />)
    expect(screen.getByText('severe').className).toContain('severe')
  })
})
