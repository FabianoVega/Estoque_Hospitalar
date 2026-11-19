import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Alert, Box, Button, LinearProgress, MenuItem, Paper, TextField, Typography,
  Table, TableBody, TableCell, TableContainer, TableHead, TableRow,
} from '@mui/material'
import { SessaoRecusada } from '../services/auth'
import { listarMedicamentos } from '../services/medicamentos'
import type { Medicamento } from '../services/medicamentos'
import { ErroLotes, listarLotes } from '../services/Lotes'
import CadastrarLote from '../components/CadastrarLote'
import type { AvisoLote } from '../components/CadastrarLote'

type Props = {
  tokenAcesso: string
  onSair: () => void
  podeGerenciar: boolean
}

type Estado<T> =
  | { tipo: 'carregando' }
  | { tipo: 'erro'; mensagem: string }
  | { tipo: 'pronto'; dados: T }

function useConsulta<T>(
  carregar: (signal: AbortSignal) => Promise<T>,
  onSair: () => void,
) {
  const [tentativa, setTentativa] = useState(0)
  const [resultado, setResultado] = useState<{
    carregar: typeof carregar
    tentativa: number
    estado: Estado<T>
  } | null>(null)

  const estado: Estado<T> =
    resultado?.carregar === carregar && resultado.tentativa === tentativa
      ? resultado.estado
      : { tipo: 'carregando' }

  useEffect(() => {
    let vigente = true
    const controlador = new AbortController()
    const prazo = window.setTimeout(() => controlador.abort(), 15000)

    carregar(controlador.signal)
      .then((dados) => {
        if (vigente) {
          setResultado({ carregar, tentativa, estado: { tipo: 'pronto', dados } })
        }
      })
      .catch((erro: unknown) => {
        if (!vigente) return
        if (erro instanceof SessaoRecusada) {
          onSair()
          return
        }
        const mensagem = erro instanceof ErroLotes
          ? erro.message
          : 'Não foi possível concluir a consulta. Tente novamente.'
        setResultado({ carregar, tentativa, estado: { tipo: 'erro', mensagem } })
      })
      .finally(() => window.clearTimeout(prazo))

    return () => {
      vigente = false
      window.clearTimeout(prazo)
      controlador.abort()
    }
  }, [carregar, onSair, tentativa])

  return { estado, repetir: () => setTentativa((anterior) => anterior + 1) }
}

function AvisoConsulta({
  estado, repetir,
}: {
  estado: { tipo: 'carregando' } | { tipo: 'erro'; mensagem: string }
  repetir: () => void
}) {
  if (estado.tipo === 'carregando') {
    return <LinearProgress aria-label="Carregando consulta" sx={{ my: 2 }} />
  }

  return (
    <Box sx={{ mt: 2 }}>
      <Alert severity="error">{estado.mensagem}</Alert>
      <Button onClick={repetir} sx={{ mt: 1 }}>Tentar novamente</Button>
    </Box>
  )
}

function Paginacao({
  pagina, temProxima, onMudar,
}: {
  pagina: number
  temProxima: boolean
  onMudar: (pagina: number) => void
}) {
  return (
    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap', mt: 2 }}>
      <Button disabled={pagina === 0} onClick={() => onMudar(pagina - 1)}>
        Anterior
      </Button>
      <Typography variant="body2">Página {pagina + 1}</Typography>
      <Button disabled={!temProxima} onClick={() => onMudar(pagina + 1)}>
        Próxima
      </Button>
    </Box>
  )
}

function rotuloMedicamento(medicamento: Medicamento) {
  const dosagem = String(medicamento.dosagem).replace('.', ',')
  return `${medicamento.nome} — ${dosagem} ${medicamento.unidade_dosagem}`
}

function PainelLotes({
  medicamento, tokenAcesso, onSair, podeGerenciar,
}: Props & { medicamento: Medicamento }) {
  const [pagina, setPagina] = useState(0)
  const [aviso, setAviso] = useState<AvisoLote | null>(null)
  const id = medicamento.id

  const carregar = useCallback(
    (signal: AbortSignal) => listarLotes(tokenAcesso, id, pagina, signal),
    [tokenAcesso, id, pagina],
  )

  const { estado, repetir } = useConsulta(carregar, onSair)

  return (
    <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 }, mt: 3 }}>
      <Box
        sx={{
          display: 'flex',
          justifyContent: 'space-between',
          gap: 2,
          flexDirection: { xs: 'column', sm: 'row' },
          alignItems: { sm: 'center' },
        }}
      >
        <Typography component="h2" variant="h6">
          Estoque por lote
        </Typography>

        {podeGerenciar && (
          <CadastrarLote
            medicamento={medicamento}
            tokenAcesso={tokenAcesso}
            onSair={onSair}
            onConcluido={(novoAviso) => {
              setAviso(novoAviso)
              setPagina(0)
              repetir()
            }}
          />
        )}
      </Box>

      <Typography color="text.secondary" sx={{ mb: 2 }}>
        {rotuloMedicamento(medicamento)}
      </Typography>

      {aviso && (
        <Alert severity={aviso.tipo} sx={{ mb: 2 }}>
          {aviso.texto}
        </Alert>
      )}

      {estado.tipo !== 'pronto' ? (
        <AvisoConsulta estado={estado} repetir={repetir} />
      ) : (
        <>
          {estado.dados.itens.length === 0 ? (
            <Alert severity="info">Nenhum lote nesta página.</Alert>
          ) : (
            <TableContainer>
              <Table size="small" aria-label="Lotes do medicamento selecionado">
                <TableHead sx={{ bgcolor: '#eee8f3' }}>
                  <TableRow>
                    <TableCell>Lote</TableCell>
                    <TableCell>Validade</TableCell>
                    <TableCell align="right">Saldo</TableCell>
                  </TableRow>
                </TableHead>

                <TableBody>
                  {estado.dados.itens.map((lote) => (
                    <TableRow key={lote.id}>
                      <TableCell
                        component="th"
                        scope="row"
                        sx={{ overflowWrap: 'anywhere' }}
                      >
                        {lote.numero_lote}
                      </TableCell>

                      <TableCell sx={{ whiteSpace: 'nowrap' }}>
                        {lote.data_validade.split('-').reverse().join('/')}
                      </TableCell>

                      <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                        {lote.quantidade.toLocaleString('pt-BR')} un.
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          )}

          <Paginacao
            pagina={pagina}
            temProxima={estado.dados.temProxima}
            onMudar={setPagina}
          />
        </>
      )}
    </Paper>
  )
}

export default function Lotes({
  tokenAcesso, onSair, podeGerenciar,
}: Props) {
  const [busca, setBusca] = useState('')
  const [filtro, setFiltro] = useState({ nome: '', pagina: 0 })
  const [medicamento, setMedicamento] = useState<Medicamento | null>(null)
  const buscaLonga = Array.from(busca.trim()).length > 100

  const carregar = useCallback(
    (signal: AbortSignal) => listarMedicamentos(tokenAcesso, filtro.nome, filtro.pagina, signal),
    [tokenAcesso, filtro],
  )
  const { estado, repetir } = useConsulta(carregar, onSair)

  function buscar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (buscaLonga) return
    setMedicamento(null)
    setFiltro({ nome: busca.trim(), pagina: 0 })
  }

  return (
    <Box>
      <Typography component="h1" variant="h4" sx={{ fontWeight: 750 }}>
        Lotes
      </Typography>
      <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
        Escolha um medicamento para consultar seus lotes, saldos e validades.
      </Typography>

      <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 } }}>
        <Box
          component="form"
          onSubmit={buscar}
          sx={{ display: 'flex', flexDirection: { xs: 'column', sm: 'row' }, gap: 2 }}
        >
          <TextField
            label="Buscar medicamento pelo nome"
            value={busca}
            onChange={(evento) => setBusca(evento.target.value)}
            error={buscaLonga}
            helperText={buscaLonga ? 'Use até 100 caracteres.' : undefined}
            size="small"
            fullWidth
          />
          <Button type="submit" variant="contained" disabled={buscaLonga} sx={{ alignSelf: { sm: 'flex-start' } }}>
            Buscar
          </Button>
        </Box>

        {estado.tipo !== 'pronto' ? (
          <AvisoConsulta estado={estado} repetir={repetir} />
        ) : (
          <>
            {estado.dados.itens.length === 0 ? (
              <Alert severity="info" sx={{ mt: 2 }}>Nenhum medicamento nesta página.</Alert>
            ) : (
              <TextField
                select
                label="Medicamento"
                value={medicamento?.id ?? ''}
                onChange={(evento) => {
                  const id = Number(evento.target.value)
                  setMedicamento(estado.dados.itens.find((item) => item.id === id) ?? null)
                }}
                fullWidth
                size="small"
                sx={{ mt: 2 }}
              >
                <MenuItem value="">Selecione um medicamento</MenuItem>
                {estado.dados.itens.map((item) => (
                  <MenuItem key={item.id} value={item.id}>{rotuloMedicamento(item)}</MenuItem>
                ))}
              </TextField>
            )}

            <Paginacao
              pagina={filtro.pagina}
              temProxima={estado.dados.temProxima}
              onMudar={(pagina) => {
                setMedicamento(null)
                setFiltro((anterior) => ({ ...anterior, pagina }))
              }}
            />
          </>
        )}
      </Paper>

      {medicamento && (
        <PainelLotes
          key={medicamento.id}
          medicamento={medicamento}
          tokenAcesso={tokenAcesso}
          onSair={onSair}
          podeGerenciar={podeGerenciar}
        />
      )}
    </Box>
  )
}