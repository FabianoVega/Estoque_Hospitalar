import { useCallback, useEffect, useState } from 'react'
import { SessaoRecusada } from '../services/auth'
import { ErroApi } from '../services/api'

export type Estado<T> = { tipo: 'carregando' } | { tipo: 'erro'; mensagem: string } | { tipo: 'pronto'; dados: T }

export function useConsulta<T>(
  carregar: (signal: AbortSignal) => Promise<T>, onSair: () => void, revisao = 0,
) {
  const [tentativa, setTentativa] = useState(0)
  const [resultado, setResultado] = useState<{ carregar: typeof carregar; tentativa: number; revisao: number; estado: Estado<T> } | null>(null)
  const estado: Estado<T> = resultado?.carregar === carregar && resultado.tentativa === tentativa && resultado.revisao === revisao
    ? resultado.estado : { tipo: 'carregando' }
  useEffect(() => {
    let vigente = true
    const controlador = new AbortController()
    carregar(controlador.signal).then(dados => {
      if (vigente) setResultado({ carregar, tentativa, revisao, estado: { tipo: 'pronto', dados } })
    }).catch((erro: unknown) => {
      if (!vigente) return
      if (erro instanceof SessaoRecusada) { onSair(); return }
      setResultado({ carregar, tentativa, revisao, estado: { tipo: 'erro', mensagem: erro instanceof ErroApi ? erro.message : 'Não foi possível carregar os dados. Tente novamente.' } })
    })
    return () => { vigente = false; controlador.abort() }
  }, [carregar, tentativa, revisao, onSair])
  const repetir = useCallback(() => setTentativa(v => v + 1), [])
  return { estado, repetir }
}
