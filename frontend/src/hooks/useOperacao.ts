import { useEffect, useRef, useState } from 'react'
import { SessaoRecusada } from '../services/auth'
import { ErroApi } from '../services/api'

// Uma escrita cuja resposta se perdeu não deve ser repetida automaticamente.
export function useOperacao(onSair: () => void) {
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState('')
  const [incerto, setIncerto] = useState(false)
  const ocupado = useRef(false)
  const montado = useRef(false)
  useEffect(() => { montado.current = true; return () => { montado.current = false } }, [])
  async function executar<T>(acao: () => Promise<T>, sucesso: (resultado: T) => void, recusada?: (erro: unknown) => void) {
    if (ocupado.current) return
    ocupado.current = true
    setEnviando(true); setErro('')
    try {
      const resultado = await acao()
      if (montado.current) { setIncerto(false); sucesso(resultado) }
    } catch (falha: unknown) {
      if (!montado.current) return
      if (falha instanceof SessaoRecusada) { onSair(); return }
      setErro(falha instanceof ErroApi ? falha.message : 'Não foi possível confirmar a operação. Confira os registros.')
      setIncerto(!(falha instanceof ErroApi) || falha.resultadoIncerto)
      recusada?.(falha)
    } finally {
      ocupado.current = false
      if (montado.current) setEnviando(false)
    }
  }
  function limpar() { setErro(''); setIncerto(false) }
  return { enviando, erro, incerto, executar, limpar }
}
