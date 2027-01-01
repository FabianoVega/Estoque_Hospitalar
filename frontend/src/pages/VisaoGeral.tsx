import { useCallback, useState } from 'react'
import { Link as RouterLink } from 'react-router'
import { Alert, Box, Button, MenuItem, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography } from '@mui/material'
import { Inventory2Outlined, EventOutlined, WarningAmberOutlined, MedicationOutlined } from '@mui/icons-material'
import { dataBR } from '../utils/formatacao'
import { Consulta, TituloPagina } from '../components/Consulta'
import { useConsulta } from '../hooks/useConsulta'
import { resumo } from '../services/estoque'
import type { Grupo } from '../services/cadastros'

export default function VisaoGeral({ tokenAcesso, onSair }: { tokenAcesso: string; onSair: () => void }) {
  const [grupo, setGrupo] = useState<Grupo>('medicamento')
  const [cursores, setCursores] = useState<(number | null)[]>([null])
  const apos = cursores[cursores.length - 1]
  const carregar = useCallback((s: AbortSignal) => resumo(tokenAcesso, grupo, apos, s), [tokenAcesso, grupo, apos])
  const consulta = useConsulta(carregar, onSair)
  return <>
    <TituloPagina titulo="Visão geral" descricao="Saldos e validades consultados no estoque do hospital." acao={<Button component={RouterLink} to="/lotes" variant="contained">Consultar lotes</Button>} />
    <Box sx={{ display: 'flex', gap: 2, mb: 3, flexWrap: 'wrap' }}><TextField select label="Grupo" value={grupo} onChange={e => { setGrupo(e.target.value as Grupo); setCursores([null]) }} sx={{ minWidth: 220 }}><MenuItem value="medicamento">Medicamentos</MenuItem><MenuItem value="material">Materiais</MenuItem></TextField><Button onClick={consulta.repetir}>Atualizar resumo</Button></Box>
    <Consulta estado={consulta.estado} repetir={consulta.repetir}>{dados => {
      const indicadores = [
        { nome: 'Itens nesta página', valor: dados.itens.length, fundo: '#fce7ef', Icone: MedicationOutlined },
        { nome: 'Itens com saldo', valor: dados.itens.filter(i => i.quantidade_total > 0).length, fundo: '#eee7ff', Icone: Inventory2Outlined },
        { nome: 'Itens que vencem hoje', valor: dados.itens.filter(i => i.quantidade_vence_hoje > 0).length, fundo: '#fff3d5', Icone: EventOutlined },
        { nome: 'Itens com saldo vencido', valor: dados.itens.filter(i => i.quantidade_vencida > 0).length, fundo: '#def5e9', Icone: WarningAmberOutlined },
      ]
      return <>
        <Typography color="text.secondary" sx={{ mb: 2 }}>Referência do hospital: {dataBR(dados.data_referencia)}. Indicadores limitados aos itens desta página.</Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', lg: 'repeat(4, 1fr)' }, gap: 2, mb: 3 }}>
          {indicadores.map(({ nome, valor, fundo, Icone }) => <Paper key={nome} elevation={0} sx={{ p: 3, bgcolor: fundo }}><Icone sx={{ fontSize: 30, mb: 1 }} /><Typography>{nome}</Typography><Typography sx={{ fontSize: '2.25rem', fontWeight: 750, mt: 1 }}>{valor}</Typography></Paper>)}
        </Box>
        <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 } }}>
          <Typography component="h2" variant="h6" sx={{ mb: 2 }}>Estoque por item</Typography>
          {!dados.itens.length ? <Alert severity="info">Nenhum item nesta página.</Alert> : <TableContainer><Table aria-label="Saldos reais do estoque">
            <TableHead><TableRow><TableCell>Item</TableCell><TableCell align="right">Saldo total</TableCell><TableCell align="right">Não vencido</TableCell><TableCell align="right">Vencido</TableCell><TableCell align="right">Vence hoje</TableCell></TableRow></TableHead>
            <TableBody>{dados.itens.map(i => <TableRow key={i.id}><TableCell component="th" scope="row" sx={{ minWidth: 160, overflowWrap: 'anywhere' }}>{i.nome}<Typography variant="body2" color="text.secondary">{i.grupo === 'material' ? i.unidade_controle : `${String(i.dosagem).replace('.', ',')} ${i.unidade_dosagem}`}</Typography></TableCell>{[i.quantidade_total, i.quantidade_nao_vencida, i.quantidade_vencida, i.quantidade_vence_hoje].map((n, index) => <TableCell key={index} align="right">{n.toLocaleString('pt-BR')}</TableCell>)}</TableRow>)}</TableBody>
          </Table></TableContainer>}
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', mt: 2 }}><Button disabled={cursores.length === 1} onClick={() => setCursores(v => v.slice(0, -1))}>Anterior</Button><Typography variant="body2">Página {cursores.length}</Typography><Button disabled={dados.proximo_apos_id === null} onClick={() => setCursores(v => [...v, dados.proximo_apos_id])}>Próxima</Button></Box>
        </Paper>
      </>
    }}</Consulta>
  </>
}
