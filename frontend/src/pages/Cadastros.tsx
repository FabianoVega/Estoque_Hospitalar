import { useCallback, useId, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Alert, Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle,
  MenuItem, TableBody, TableCell, TableHead,
  TableRow, TextField, Typography,
} from '@mui/material'
import { Consulta, Paginacao, TituloPagina } from '../components/Consulta'
import type { Aviso } from '../components/Consulta'
import { focoBotao } from '../styles/acessibilidade'
import { BotaoNovoCadastro, PainelCadastros, TabelaRegistros } from '../components/PainelCadastros'
import { useConsulta } from '../hooks/useConsulta'
import { useOperacao } from '../hooks/useOperacao'
import { listarCadastros, mudarAtivo, salvarCadastro } from '../services/cadastros'
import type { Cadastro, Grupo, TipoCadastro } from '../services/cadastros'

const textos = {
  categorias: {
    titulo: 'Categorias de itens',
    descricao: 'Organize medicamentos e materiais por categoria.',
    novo: 'Nova categoria',
    criar: 'Criar categoria',
    nome: 'Nome da categoria',
    singular: 'categoria',
  },
  'locais-destino': {
    titulo: 'Locais de destino',
    descricao: 'Gerencie os locais que podem receber saídas do estoque.',
    novo: 'Novo local de destino',
    criar: 'Criar local',
    nome: 'Nome do local',
    singular: 'local de destino',
  },
}

const rotulosGrupo = { medicamento: 'Medicamentos', material: 'Materiais' }

type Props = { tokenAcesso: string; onSair: () => void; tipo: TipoCadastro }

export default function Cadastros({ tokenAcesso, onSair, tipo }: Props) {
  const [pagina, setPagina] = useState(0)
  const [inativos, setInativos] = useState(false)
  const [grupo, setGrupo] = useState<Grupo | 'todos'>('todos')
  const [editor, setEditor] = useState<Cadastro | 'novo' | null>(null)
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const carregar = useCallback(
    (signal: AbortSignal) => listarCadastros(
      tokenAcesso, tipo, pagina, inativos, signal, grupo === 'todos' ? undefined : grupo,
    ),
    [tokenAcesso, tipo, pagina, inativos, grupo],
  )
  const consulta = useConsulta(carregar, onSair)
  const mostrarGrupo = tipo === 'categorias'
  const rotulos = textos[tipo]
  const estiloFiltro = { flex: '1 1 136px', minWidth: 0, maxWidth: { sm: 188 } }

  function concluir(novoAviso: Aviso, grupoCriado?: Grupo) {
    if (editor === 'novo' && novoAviso.tipo === 'success') {
      setPagina(0)
      if (grupoCriado && grupo !== 'todos') setGrupo(grupoCriado)
    }
    setEditor(null)
    setAviso(novoAviso)
    consulta.repetir()
  }

  return (
    <>
      <TituloPagina titulo={rotulos.titulo} descricao={rotulos.descricao} />
      <PainelCadastros
        acao={<BotaoNovoCadastro onClick={() => setEditor('novo')}>{rotulos.novo}</BotaoNovoCadastro>}
        filtros={(
          <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1.5 }}>
            {mostrarGrupo && (
              <TextField
                id="cadastros-filtro-grupo"
                label="Grupo"
                select
                size="small"
                value={grupo}
                onChange={(evento) => {
                  setGrupo(evento.target.value as Grupo | 'todos')
                  setPagina(0)
                }}
                sx={estiloFiltro}
              >
                <MenuItem value="todos">Todos os grupos</MenuItem>
                <MenuItem value="medicamento">{rotulosGrupo.medicamento}</MenuItem>
                <MenuItem value="material">{rotulosGrupo.material}</MenuItem>
              </TextField>
            )}
            <TextField
              id="cadastros-filtro-situacao"
              label="Situação"
              select
              size="small"
              value={inativos ? 'todos' : 'ativos'}
              onChange={(evento) => {
                setInativos(evento.target.value === 'todos')
                setPagina(0)
              }}
              sx={estiloFiltro}
            >
              <MenuItem value="ativos">Somente ativos</MenuItem>
              <MenuItem value="todos">Ativos e inativos</MenuItem>
            </TextField>
          </Box>
        )}
      >

        {aviso && (
          <Alert severity={aviso.tipo} onClose={() => setAviso(null)} sx={{ m: 2 }}>
            {aviso.texto}
          </Alert>
        )}

        <Consulta estado={consulta.estado} repetir={consulta.repetir} recuo={2}>
          {(dados) => (
            <>
              {dados.itens.length > 0 ? (
                <TabelaCadastros
                  itens={dados.itens}
                  mostrarGrupo={mostrarGrupo}
                  titulo={rotulos.titulo}
                  onAlterar={setEditor}
                />
              ) : (
                <Alert severity="info" sx={{ m: 2 }}>Nenhum cadastro encontrado com estes filtros.</Alert>
              )}
              {(pagina > 0 || dados.temProxima) && (
                <Box sx={{ px: 2, pb: 1 }}>
                  <Paginacao pagina={pagina} temProxima={dados.temProxima} onMudar={setPagina} />
                </Box>
              )}
            </>
          )}
        </Consulta>
      </PainelCadastros>

      {editor && (
        <Editor
          tokenAcesso={tokenAcesso}
          onSair={onSair}
          tipo={tipo}
          cadastro={editor === 'novo' ? undefined : editor}
          grupoInicial={grupo === 'todos' ? 'medicamento' : grupo}
          fechar={() => setEditor(null)}
          onConcluido={concluir}
        />
      )}
    </>
  )
}

function TabelaCadastros({ itens, mostrarGrupo, titulo, onAlterar }: {
  itens: Cadastro[]
  mostrarGrupo: boolean
  titulo: string
  onAlterar: (cadastro: Cadastro) => void
}) {
  const colunaGrupo = { display: { xs: 'none', sm: 'table-cell' }, width: '24%' }

  return (
    <TabelaRegistros titulo={titulo}>
        <TableHead>
          <TableRow>
            <TableCell scope="col">Nome</TableCell>
            {mostrarGrupo && <TableCell scope="col" sx={colunaGrupo}>Grupo</TableCell>}
            <TableCell scope="col" sx={{ width: { xs: 80, sm: 120 } }}>Situação</TableCell>
            <TableCell scope="col" align="right" sx={{ width: { xs: 102, sm: 144 } }}>Ações</TableCell>
          </TableRow>
        </TableHead>
        <TableBody>
          {itens.map((cadastro) => {
            const grupo = cadastro.grupo ? rotulosGrupo[cadastro.grupo] : '—'
            const acao = cadastro.ativo ? 'Desativar' : 'Ativar'

            return (
              <TableRow key={cadastro.id}>
                <TableCell component="th" scope="row" sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>
                  {cadastro.nome}
                  {mostrarGrupo && cadastro.grupo && (
                    <Typography
                      variant="body2"
                      color="text.secondary"
                      sx={{ display: { xs: 'block', sm: 'none' }, mt: 0.5 }}
                    >
                      {grupo}
                    </Typography>
                  )}
                </TableCell>
                {mostrarGrupo && <TableCell sx={colunaGrupo}>{grupo}</TableCell>}
                <TableCell>
                  <Chip
                    size="small"
                    label={cadastro.ativo ? 'Ativo' : 'Inativo'}
                    sx={{
                      bgcolor: cadastro.ativo ? '#def5e9' : '#fff3d5',
                      color: cadastro.ativo ? '#16573b' : '#725000',
                      fontSize: '0.875rem',
                      fontWeight: 600,
                    }}
                  />
                </TableCell>
                <TableCell align="right">
                  <Button
                    type="button"
                    variant="outlined"
                    size="small"
                    onClick={() => onAlterar(cadastro)}
                    aria-label={`${acao} ${cadastro.nome}`}
                    sx={{ ...focoBotao, px: { xs: 1, sm: 1.75 }, minWidth: 0, fontSize: '0.875rem' }}
                  >
                    {acao}
                  </Button>
                </TableCell>
              </TableRow>
            )
          })}
        </TableBody>
    </TabelaRegistros>
  )
}

type EditorProps = Props & {
  cadastro?: Cadastro
  grupoInicial: Grupo
  fechar: () => void
  onConcluido: (aviso: Aviso, grupoCriado?: Grupo) => void
}

function Editor({ tokenAcesso, onSair, tipo, cadastro, grupoInicial, fechar, onConcluido }: EditorProps) {
  const [nome, setNome] = useState('')
  const [grupo, setGrupo] = useState<Grupo>(grupoInicial)
  const [validacao, setValidacao] = useState('')
  const op = useOperacao(onSair)
  const titulo = useId()
  const rotulos = textos[tipo]
  const acao = cadastro?.ativo ? 'Desativar' : 'Ativar'
  const desabilitado = op.enviando || op.incerto

  function encerrar() {
    if (op.enviando) return
    if (op.incerto) {
      onConcluido({ tipo: 'warning', texto: 'Confira os cadastros antes de repetir a operação.' })
    } else {
      fechar()
    }
  }

  function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (desabilitado) return
    if (!cadastro && (!nome.trim() || Array.from(nome.trim()).length > 100)) {
      setValidacao('Informe um nome de até 100 caracteres.')
      return
    }
    setValidacao('')

    void op.executar(
      () => cadastro
        ? mudarAtivo(tokenAcesso, tipo, cadastro.id, !cadastro.ativo)
        : salvarCadastro(tokenAcesso, tipo, { nome, grupo }),
      () => onConcluido(
        {
          tipo: 'success',
          texto: cadastro ? 'Situação atualizada com sucesso.' : 'Cadastro criado com sucesso.',
        },
        !cadastro && tipo === 'categorias' ? grupo : undefined,
      ),
    )
  }

  return (
    <Dialog open fullWidth maxWidth="sm" onClose={encerrar} aria-labelledby={titulo}>
      <Box component="form" onSubmit={enviar} aria-busy={op.enviando}>
        <DialogTitle id={titulo}>{cadastro ? `${acao} ${rotulos.singular}` : rotulos.novo}</DialogTitle>
        <DialogContent dividers>
          <Box sx={{ display: 'grid', gap: 2, pt: 1 }}>
            {cadastro ? (
              <>
                <Typography sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>{cadastro.nome}</Typography>
                <Alert severity={cadastro.ativo ? 'warning' : 'info'}>
                  {cadastro.ativo
                    ? 'O cadastro sairá das novas seleções. Os registros anteriores serão preservados.'
                    : 'O cadastro voltará a aparecer nas novas seleções.'}
                </Alert>
              </>
            ) : (
              <>
                <TextField
                  id="cadastro-nome"
                  label={rotulos.nome}
                  value={nome}
                  onChange={(evento) => { setNome(evento.target.value); setValidacao('') }}
                  required
                  autoFocus
                  disabled={desabilitado}
                  error={Boolean(validacao)}
                  helperText="Até 100 caracteres."
                />
                {tipo === 'categorias' && (
                  <TextField
                    id="cadastro-grupo"
                    label="Grupo"
                    select
                    value={grupo}
                    onChange={(evento) => setGrupo(evento.target.value as Grupo)}
                    disabled={desabilitado}
                  >
                    <MenuItem value="medicamento">{rotulosGrupo.medicamento}</MenuItem>
                    <MenuItem value="material">{rotulosGrupo.material}</MenuItem>
                  </TextField>
                )}
              </>
            )}
            {(validacao || op.erro) && (
              <Alert severity={op.incerto ? 'warning' : 'error'}>{validacao || op.erro}</Alert>
            )}
          </Box>
        </DialogContent>
        <DialogActions sx={{ p: 2 }}>
          <Button type="button" onClick={encerrar} disabled={op.enviando} sx={focoBotao}>
            {op.incerto ? 'Fechar e conferir' : 'Cancelar'}
          </Button>
          <Button type="submit" variant="contained" disabled={desabilitado} sx={focoBotao}>
            {op.enviando ? 'Salvando…' : cadastro ? acao : rotulos.criar}
          </Button>
        </DialogActions>
      </Box>
    </Dialog>
  )
}
