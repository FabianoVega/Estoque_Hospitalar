import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, MenuItem, Paper, TextField } from '@mui/material'
import { useConsulta } from '../hooks/useConsulta'
import { opcoesCadastros } from '../services/cadastros'
import type { Grupo } from '../services/cadastros'
import { listarItens, rotuloItem } from '../services/itens'
import type { Item } from '../services/itens'
import { Consulta, Paginacao } from './Consulta'

export default function SelecaoItem({ tokenAcesso, onSair, selecionado, onSelecionar, noFormulario = false }: {
  tokenAcesso: string; onSair: () => void; selecionado: Item | null; onSelecionar: (item: Item | null) => void
  noFormulario?: boolean
}) {
  const [grupo, setGrupo] = useState<Grupo>('medicamento')
  const [categoria, setCategoria] = useState('')
  const [busca, setBusca] = useState('')
  const [filtro, setFiltro] = useState({ nome: '', pagina: 0 })
  const carregar = useCallback((s: AbortSignal) => listarItens(tokenAcesso, { ...filtro, grupo, categoria: categoria ? Number(categoria) : undefined }, s), [tokenAcesso, filtro, grupo, categoria])
  const consulta = useConsulta(carregar, onSair)
  const carregarCategorias = useCallback((s: AbortSignal) => opcoesCadastros(tokenAcesso, 'categorias', s, grupo), [tokenAcesso, grupo])
  const categorias = useConsulta(carregarCategorias, onSair)
  function buscar(e: FormEvent<HTMLFormElement>) { e.preventDefault(); if (Array.from(busca.trim()).length > 100) return; onSelecionar(null); setFiltro({ nome: busca.trim(), pagina: 0 }) }
  const conteudo = <>
    <Box component="form" onSubmit={buscar} sx={{
      display: 'grid',
      gridTemplateColumns: noFormulario
        ? { xs: '1fr', sm: 'repeat(2, minmax(0, 1fr))' }
        : { xs: '1fr', md: '160px 200px 1fr auto' },
      gap: 2,
    }}>
      <TextField select label="Grupo" value={grupo} onChange={e => { setGrupo(e.target.value as Grupo); setCategoria(''); onSelecionar(null); setFiltro({ nome: '', pagina: 0 }); setBusca('') }}>
        <MenuItem value="medicamento">Medicamentos</MenuItem><MenuItem value="material">Materiais</MenuItem>
      </TextField>
      <TextField select label="Categoria" value={categoria} disabled={categorias.estado.tipo !== 'pronto'} onChange={e => { setCategoria(e.target.value); onSelecionar(null); setFiltro(v => ({ ...v, pagina: 0 })) }}>
        <MenuItem value="">Todas as categorias</MenuItem>
        {categorias.estado.tipo === 'pronto' && categorias.estado.dados.map(c => <MenuItem key={c.id} value={String(c.id)}>{c.nome}</MenuItem>)}
      </TextField>
      <TextField label="Buscar item pelo nome" value={busca} onChange={e => setBusca(e.target.value)} error={Array.from(busca.trim()).length > 100} helperText={Array.from(busca.trim()).length > 100 ? 'Use até 100 caracteres.' : undefined} />
      <Button type="submit" variant={noFormulario ? 'outlined' : 'contained'} sx={{ alignSelf: 'start' }}>Buscar</Button>
    </Box>
    {categorias.estado.tipo === 'erro' && <Alert severity="warning" sx={{ mt: 2 }} action={<Button onClick={categorias.repetir}>Recarregar</Button>}>Não foi possível carregar as categorias.</Alert>}
    <Consulta estado={consulta.estado} repetir={consulta.repetir}>{dados => <>
      {dados.itens.length ? <TextField select label="Item" value={selecionado?.id ?? ''} onChange={e => onSelecionar(dados.itens.find(i => i.id === Number(e.target.value)) ?? null)} fullWidth sx={{ mt: 2 }}>
        <MenuItem value="">Selecione um item</MenuItem>{dados.itens.map(i => <MenuItem key={i.id} value={i.id}>{rotuloItem(i)}</MenuItem>)}
      </TextField> : <Alert severity="info" sx={{ mt: 2 }}>Nenhum item encontrado nesta página.</Alert>}
      <Paginacao pagina={filtro.pagina} temProxima={dados.temProxima} onMudar={pagina => { onSelecionar(null); setFiltro(v => ({ ...v, pagina })) }} />
    </>}</Consulta>
  </>
  return noFormulario ? conteudo : <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 } }}>{conteudo}</Paper>
}
