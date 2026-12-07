import { useEffect, useState } from 'react'

export function useDebounce(valor, retraso = 300) {
  const [valorDiferido, setValorDiferido] = useState(valor)

  useEffect(() => {
    const temporizador = setTimeout(() => setValorDiferido(valor), retraso)
    return () => clearTimeout(temporizador)
  }, [valor, retraso])

  return valorDiferido
}
