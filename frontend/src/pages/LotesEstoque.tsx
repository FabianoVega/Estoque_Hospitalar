import { useCallback, useState } from 'react'
import { Alert, Box, Chip, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material'
import { dataBR } from '../utils/formatacao'
import { Consulta, Paginacao, TituloPagina } from '../components/Consulta'
import type { Aviso } from '../components/Consulta'
import FiltrosEstoque from '../components/FiltrosEstoque'
import FormularioLote from '../components/FormularioLote'
import { PainelCadastros, TabelaRegistros } from '../components/PainelCadastros'
import { useListaEstoque } from '../hooks/useListaEstoque'
import { listarLotesEstoque } from '../services/estoque'
import type { FiltroEstoque } from '../services/estoque'
import { rotuloItem } from '../services/itens'

type Props = { tokenAcesso: string; onSair: () => void; podeGerenciar: boolean }
const colunaLote = { display: { xs: 'none', sm: 'table-cell' }, width: '23%' }

export default function LotesEstoque({ tokenAcesso, onSair, podeGerenciar }: Props) {
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const carregar = useCallback(
    (filtro: FiltroEstoque, signal: AbortSignal) => listarLotesEstoque(tokenAcesso, filtro, signal),
    [tokenAcesso],
  )
  const lista = useListaEstoque(carregar, onSair)

  function concluir(resultado: Aviso) {
    setAviso(resultado)
    lista.atualizar(resultado.tipo === 'success')
  }

  return (
    <>
      <TituloPagina titulo="Lotes" descricao="Acompanhe a validade e o saldo por lote de medicamentos e materiais." />
      <PainelCadastros
        filtros={<FiltrosEstoque {...lista.filtros} />}
        acao={podeGerenciar && <FormularioLote tokenAcesso={tokenAcesso} onSair={onSair} onConcluido={concluir} />}
      >
        {aviso && <Alert severity={aviso.tipo} onClose={() => setAviso(null)} sx={{ m: 2 }}>{aviso.texto}</Alert>}
        <Consulta estado={lista.estado} repetir={lista.repetir} recuo={2}>
          {(dados) => (
            <>
              {dados.itens.length > 0 ? (
                <TabelaRegistros titulo="Estoque por lote">
                  <TableHead>
                    <TableRow>
                      <TableCell scope="col">Item</TableCell>
                      <TableCell scope="col" sx={colunaLote}>Lote</TableCell>
                      <TableCell scope="col" sx={{ width: { xs: 88, sm: 132 } }}>Validade</TableCell>
                      <TableCell scope="col" align="right" sx={{ width: { xs: 71, sm: 126 } }}>Saldo</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {dados.itens.map((lote) => (
                      <TableRow key={lote.id}>
                        <TableCell component="th" scope="row">
                          <Typography variant="body2" sx={{ fontWeight: 650 }}>{rotuloItem(lote.item)}</Typography>
                          <Typography variant="body2" color="text.secondary" sx={{ display: { sm: 'none' }, mt: 0.5 }}>
                            Lote {lote.numero_lote}
                          </Typography>
                        </TableCell>
                        <TableCell sx={colunaLote}>{lote.numero_lote}</TableCell>
                        <TableCell>{dataBR(lote.data_validade)}</TableCell>
                        <TableCell align="right">
                          <Chip
                            size="small"
                            label={lote.quantidade.toLocaleString('pt-BR')}
                            sx={{
                              bgcolor: lote.quantidade > 0 ? '#def5e9' : '#eee8f3',
                              color: lote.quantidade > 0 ? '#16573b' : 'text.primary',
                              maxWidth: '100%',
                              height: 'auto',
                              minHeight: 24,
                              fontSize: '0.875rem',
                              fontWeight: 600,
                              '& .MuiChip-label': { whiteSpace: 'normal', overflowWrap: 'anywhere' },
                            }}
                          />
                          <Typography variant="body2" color="text.secondary">
                            {lote.item.grupo === 'material' ? lote.item.unidade_controle : 'un.'}
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </TabelaRegistros>
              ) : (
                <Alert severity="info" sx={{ m: 2 }}>Nenhum lote encontrado com estes filtros.</Alert>
              )}
              {(lista.pagina > 0 || dados.proximo_antes_id !== null) && (
                <Box sx={{ px: 2, pb: 1 }}>
                  <Paginacao
                    pagina={lista.pagina}
                    temProxima={dados.proximo_antes_id !== null}
                    onMudar={(pagina) => lista.mudarPagina(pagina, dados.proximo_antes_id)}
                  />
                </Box>
              )}
            </>
          )}
        </Consulta>
      </PainelCadastros>
    </>
  )
}
