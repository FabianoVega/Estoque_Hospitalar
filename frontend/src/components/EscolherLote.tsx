import { useCallback, useState } from 'react'
import { Alert, MenuItem, Paper, TextField } from '@mui/material'
import { useConsulta } from '../hooks/useConsulta'
import { listarLotesItem } from '../services/estoque'
import type { Lote } from '../services/estoque'
import { dataBR } from '../utils/formatacao'
import { Consulta, Paginacao } from './Consulta'

export default function EscolherLote({ tokenAcesso, onSair, itemId, lote, onSelecionar, noFormulario = false, revisao = 0 }: {
  tokenAcesso: string
  onSair: () => void
  itemId: number
  lote: Lote | null
  onSelecionar: (lote: Lote | null) => void
  noFormulario?: boolean
  revisao?: number
}) {
  const [pagina, setPagina] = useState(0)
  const carregar = useCallback(
    (signal: AbortSignal) => listarLotesItem(tokenAcesso, itemId, pagina, signal),
    [tokenAcesso, itemId, pagina],
  )
  const consulta = useConsulta(carregar, onSair, revisao)
  const conteudo = (
    <Consulta estado={consulta.estado} repetir={consulta.repetir}>
      {(dados) => (
        <>
          {dados.itens.length > 0 ? (
            <TextField
              select
              label="Lote"
              value={lote?.id ?? ''}
              onChange={(evento) => onSelecionar(dados.itens.find((v) => v.id === Number(evento.target.value)) ?? null)}
              fullWidth
            >
              <MenuItem value="">Selecione um lote</MenuItem>
              {dados.itens.map((v) => (
                <MenuItem key={v.id} value={v.id}>
                  {v.numero_lote} · {dataBR(v.data_validade)} · saldo {v.quantidade.toLocaleString('pt-BR')}
                </MenuItem>
              ))}
            </TextField>
          ) : (
            <Alert severity="info">Nenhum lote nesta página. Cadastre o lote na seção Lotes.</Alert>
          )}
          {(pagina > 0 || dados.temProxima) && (
            <Paginacao
              pagina={pagina}
              temProxima={dados.temProxima}
              onMudar={(novaPagina) => {
                onSelecionar(null)
                setPagina(novaPagina)
              }}
            />
          )}
        </>
      )}
    </Consulta>
  )
  return noFormulario ? conteudo : <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 }, mt: 2 }}>{conteudo}</Paper>
}
