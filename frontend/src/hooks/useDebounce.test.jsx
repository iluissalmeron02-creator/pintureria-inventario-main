import { act, renderHook } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useDebounce } from './useDebounce.js'

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('useDebounce', () => {
  it('mantiene el valor anterior hasta que vence el retraso', () => {
    const { result, rerender } = renderHook(({ valor }) => useDebounce(valor, 300), {
      initialProps: { valor: 'a' },
    })

    expect(result.current).toBe('a')

    rerender({ valor: 'b' })
    expect(result.current).toBe('a')

    act(() => {
      vi.advanceTimersByTime(299)
    })
    expect(result.current).toBe('a')

    act(() => {
      vi.advanceTimersByTime(1)
    })
    expect(result.current).toBe('b')
  })

  it('cancela el temporizador anterior cuando cambia el valor', () => {
    const { result, rerender } = renderHook(({ valor }) => useDebounce(valor, 100), {
      initialProps: { valor: 'a' },
    })

    rerender({ valor: 'b' })
    rerender({ valor: 'c' })

    act(() => {
      vi.advanceTimersByTime(100)
    })

    expect(result.current).toBe('c')
  })
})
