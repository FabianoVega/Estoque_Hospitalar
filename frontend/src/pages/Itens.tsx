import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, MenuItem, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from '@mui/material'
import { Consulta, Paginacao, TituloPagina } from '../components/Consulta'
import type { Aviso } from '../components/Consulta'
import FormularioItem from '../components/FormularioItem'
import { PainelCadastros, TabelaRegistros } from '../components/PainelCadastros'
import { useConsulta } from '../hooks/useConsulta'
import { opcoesCadastros } from '../services/cadastros'
import type { Grupo } from '../services/cadastros'
import { listarItens, rotuloItem } from '../services/itens'

type Props = { tokenAcesso: string; onSair: () => void; podeGerenciar: boolean; grupo: Grupo }
const colunaCategoria = { display: { xs: 'none', sm: 'table-cell' }, width: '28%' }

export default function Itens({ tokenAcesso, onSair, podeGerenciar, grupo }: Props) {
  const [busca, setBusca] = useState('')
  const [categoria, setCategoria] = useState('')
  const [filtro, setFiltro] = useState({ nome: '', pagina: 0 })
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const carregar = useCallback(
    (signal: AbortSignal) => listarItens(tokenAcesso, {
      ...filtro, grupo, categoria: categoria ? Number(categoria) : undefined,
    }, signal),
    [tokenAcesso, filtro, grupo, categoria],
  )
  const consulta = useConsulta(carregar, onSair)
  const carregarCategorias = useCallback(
    (signal: AbortSignal) => opcoesCadastros(tokenAcesso, 'categorias', signal, grupo),
    [tokenAcesso, grupo],
  )
  const categorias = useConsulta(carregarCategorias, onSair)
  const opcoes = categorias.estado.tipo === 'pronto' ? categorias.estado.dados : []
  const buscaLonga = Array.from(busca.trim()).length > 100
  const titulo = grupo === 'medicamento' ? 'Medicamentos' : 'Materiais'

  function buscar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!buscaLonga) setFiltro({ nome: busca.trim(), pagina: 0 })
  }

  function concluir(resultado: Aviso) {
    setAviso(resultado)
    consulta.repetir()
  }

  return (
    <>
      <TituloPagina titulo={titulo} descricao="Consulte a ficha e a categoria dos itens do estoque." />
      <PainelCadastros
        acao={podeGerenciar && <FormularioItem {...{ tokenAcesso, onSair, grupo }} onConcluido={concluir} />}
        filtros={(
          <Box component="form" onSubmit={buscar} sx={{
            display: 'flex', flexWrap: 'wrap', alignItems: 'flex-start', gap: 1.5,
          }}>
            <TextField
              type="search"
              label="Buscar pelo nome"
              size="small"
              value={busca}
              onChange={(evento) => setBusca(evento.target.value)}
              error={buscaLonga}
              helperText={buscaLonga ? 'Use até 100 caracteres.' : undefined}
              sx={{ flex: '2 1 175px', minWidth: 0 }}
            />
            <TextField
              select
              label="Categoria"
              size="small"
              value={categoria}
              disabled={categorias.estado.tipo !== 'pronto'}
              onChange={(evento) => {
                setCategoria(evento.target.value)
                setFiltro((v) => ({ ...v, pagina: 0 }))
              }}
              slotProps={{ inputLabel: { shrink: true }, select: { displayEmpty: true } }}
              sx={{ flex: '1 1 155px', minWidth: 0, maxWidth: { sm: 205 } }}
            >
              <MenuItem value="">Todas as categorias</MenuItem>
              {opcoes.map((v) => <MenuItem key={v.id} value={String(v.id)}>{v.nome}</MenuItem>)}
            </TextField>
            <Button type="submit" variant="outlined" disabled={buscaLonga}>Buscar</Button>
          </Box>
        )}
      >
        {aviso && <Alert severity={aviso.tipo} onClose={() => setAviso(null)} sx={{ m: 2 }}>{aviso.texto}</Alert>}
        {categorias.estado.tipo === 'erro' && (
          <Alert severity="warning" sx={{ m: 2 }} action={<Button onClick={categorias.repetir}>Recarregar</Button>}>
            Categorias indisponíveis.
          </Alert>
        )}
        <Consulta estado={consulta.estado} repetir={consulta.repetir} recuo={2}>
          {(dados) => (
            <>
              {dados.itens.length > 0 ? (
                <TabelaRegistros titulo={titulo}>
                  <TableHead>
                    <TableRow>
                      <TableCell scope="col">Item</TableCell>
                      <TableCell scope="col" sx={colunaCategoria}>Categoria</TableCell>
                      {podeGerenciar && (
                        <TableCell scope="col" align="right" sx={{ width: { xs: 96, sm: 166 } }}>Ações</TableCell>
                      )}
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {dados.itens.map((item) => {
                      const categoriaItem = opcoes.find((v) => v.id === item.categoria_id)?.nome
                        ?? (item.categoria_id ? `Categoria #${item.categoria_id}` : 'Sem categoria')
                      const descricao = item.descricao?.trim()
                      return (
                        <TableRow key={item.id}>
                          <TableCell component="th" scope="row">
                            <Typography variant="body2" sx={{ fontWeight: 650 }}>{rotuloItem(item)}</Typography>
                            <Typography variant="body2" color="text.secondary">Código #{item.id}</Typography>
                            <Typography variant="body2" color="text.secondary" sx={{ display: { sm: 'none' } }}>
                              {categoriaItem}
                            </Typography>
                            {descricao && (
                              <Box component="details" sx={{ mt: 1, '& summary': { cursor: 'pointer', color: 'primary.main' } }}>
                                <summary>Ver descrição</summary>
                                <Typography variant="body2" sx={{ mt: 0.5, whiteSpace: 'pre-wrap' }}>{descricao}</Typography>
                              </Box>
                            )}
                          </TableCell>
                          <TableCell sx={colunaCategoria}>{categoriaItem}</TableCell>
                          {podeGerenciar && (
                            <TableCell align="right">
                              <FormularioItem {...{ tokenAcesso, onSair, grupo, item }} onConcluido={concluir} />
                            </TableCell>
                          )}
                        </TableRow>
                      )
                    })}
                  </TableBody>
                </TabelaRegistros>
              ) : (
                <Alert severity="info" sx={{ m: 2 }}>Nenhum item encontrado com estes filtros.</Alert>
              )}
              {(filtro.pagina > 0 || dados.temProxima) && (
                <Box sx={{ px: 2, pb: 1 }}>
                  <Paginacao
                    pagina={filtro.pagina}
                    temProxima={dados.temProxima}
                    onMudar={(pagina) => setFiltro((v) => ({ ...v, pagina }))}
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
