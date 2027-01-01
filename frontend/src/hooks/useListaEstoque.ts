import { useCallback, useState } from 'react'
import type { Grupo } from '../services/cadastros'
import type { FiltroEstoque, PaginaEstoque } from '../services/estoque'
import { useConsulta } from './useConsulta'

export function useListaEstoque<T>(
  listar: (filtro: FiltroEstoque, signal: AbortSignal) => Promise<PaginaEstoque<T>>,
  onSair: () => void,
) {
  const [grupo, setGrupo] = useState<Grupo | ''>('')
  const [texto, setTexto] = useState('')
  const [busca, setBusca] = useState('')
  const [cursores, setCursores] = useState<(number | null)[]>([null])
  const pagina = cursores.length - 1
  const antes = cursores[pagina]
  const carregar = useCallback(
    (signal: AbortSignal) => listar({ grupo: grupo || undefined, busca, antes }, signal),
    [listar, grupo, busca, antes],
  )
  const consulta = useConsulta(carregar, onSair)

  function mudarGrupo(novoGrupo: Grupo | '') {
    setGrupo(novoGrupo)
    setCursores([null])
  }

  function buscar() {
    setBusca(texto.trim())
    setCursores([null])
  }

  function mudarPagina(destino: number, proximoCursor: number | null) {
    setCursores((atual) => {
      if (destino >= 0 && destino < atual.length) return atual.slice(0, destino + 1)
      if (destino === atual.length && proximoCursor !== null) return [...atual, proximoCursor]
      return atual
    })
  }

  function atualizar(limparFiltros = false) {
    if (limparFiltros) {
      setGrupo('')
      setBusca('')
      setTexto('')
    }
    setCursores([null])
    consulta.repetir()
  }

  return {
    ...consulta, pagina, mudarPagina, atualizar,
    filtros: { grupo, onGrupo: mudarGrupo, texto, onTexto: setTexto, onBuscar: buscar },
  }
}
