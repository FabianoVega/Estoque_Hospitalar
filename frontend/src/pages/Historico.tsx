import { useCallback, useState } from 'react'
import { Alert, Box, Button, Chip, Paper, Typography } from '@mui/material'
import { Consulta, TituloPagina } from '../components/Consulta'
import SelecaoItem from '../components/SelecaoItem'
import EscolherLote from '../components/EscolherLote'
import { useConsulta } from '../hooks/useConsulta'
import { historico } from '../services/estoque'
import type { Lote } from '../services/estoque'
import type { Item } from '../services/itens'
export default function Historico({ tokenAcesso, onSair }: { tokenAcesso: string; onSair: () => void }) {
  const [item, setItem] = useState<Item | null>(null)
  const [lote, setLote] = useState<Lote | null>(null)
  return <><TituloPagina titulo="Histórico" descricao="Consulte as entradas, as saídas, o responsável e o destino de cada movimentação." /><SelecaoItem {...{ tokenAcesso, onSair }} selecionado={item} onSelecionar={v => { setItem(v); setLote(null) }} />{item && <EscolherLote key={item.id} {...{ tokenAcesso, onSair, lote }} itemId={item.id} onSelecionar={setLote} />}{lote && <Registros key={lote.id} {...{ tokenAcesso, onSair, lote }} />}</>
}
function Registros({ tokenAcesso, onSair, lote }: { tokenAcesso: string; onSair: () => void; lote: Lote }) {
  const [cursores, setCursores] = useState<(number | null)[]>([null])
  const antes = cursores[cursores.length - 1]
  const carregar = useCallback((s: AbortSignal) => historico(tokenAcesso, lote.id, antes, s), [tokenAcesso, lote.id, antes])
  const consulta = useConsulta(carregar, onSair)
  return <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 }, mt: 3 }}><Typography component="h2" variant="h6" sx={{ mb: 2 }}>Movimentações do lote {lote.numero_lote}</Typography><Consulta estado={consulta.estado} repetir={consulta.repetir}>{dados => <>
    <Box sx={{ display: 'grid', gap: 2 }}>{dados.itens.map(m => <Paper variant="outlined" component="article" key={m.id} sx={{ p: 2 }}>
      <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}><Chip size="small" label={m.tipo_movimentacao === 'entrada' ? 'Entrada' : 'Saída'} sx={{ bgcolor: m.tipo_movimentacao === 'entrada' ? '#def5e9' : '#fce7ef' }} /><Typography sx={{ fontWeight: 600 }}>{m.tipo_movimentacao === 'entrada' ? '+' : '−'}{m.quantidade.toLocaleString('pt-BR')}</Typography><Typography color="text.secondary">{new Intl.DateTimeFormat('pt-BR', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo' }).format(new Date(m.data_movimentacao))}</Typography></Box>
      <Typography sx={{ mt: 1 }}>Responsável: usuário #{m.usuario_id} · Registro #{m.id}</Typography>
      <Typography color="text.secondary">Destino: {m.local_destino ?? (m.tipo_movimentacao === 'entrada' ? 'Entrada no estoque' : 'Não informado no registro antigo')}</Typography>
      {m.descricao && <Typography sx={{ mt: 1, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>{m.descricao}</Typography>}
    </Paper>)}</Box>
    {!dados.itens.length && <Alert severity="info">Nenhuma movimentação nesta página.</Alert>}
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 2 }}><Button disabled={cursores.length === 1} onClick={() => setCursores(v => v.slice(0, -1))}>Mais recentes</Button><Typography variant="body2">Página {cursores.length}</Typography><Button disabled={dados.proximo_antes_id === null} onClick={() => setCursores(v => [...v, dados.proximo_antes_id])}>Mais antigas</Button></Box>
  </>}</Consulta></Paper>
}
