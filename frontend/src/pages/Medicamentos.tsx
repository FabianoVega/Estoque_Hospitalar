import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Alert,
  Box,
  Button,
  Chip,
  LinearProgress,
  Paper,
  TextField,
  Typography,
} from '@mui/material'
import { SessaoRecusada } from '../services/auth'
import { listarMedicamentos } from '../services/medicamentos'
import type { PaginaMedicamentos } from '../services/medicamentos'
import AcoesMedicamento from '../components/AcoesMedicamento'
import type { AvisoMedicamento } from '../components/AcoesMedicamento'
type Props = {
  tokenAcesso: string
  onSair: () => void
  podeGerenciar: boolean
}

type EstadoLista =
  | { status: 'carregando' }
  | { status: 'erro' }
  | { status: 'pronto'; dados: PaginaMedicamentos }
  
export default function Medicamentos({ tokenAcesso, onSair, podeGerenciar }: Props) {
  const [busca, setBusca] = useState('')
  const [consulta, setConsulta] = useState({ nome: '', pagina: 0 })
  const [tentativa, setTentativa] = useState(0)
  const [aviso, setAviso] = useState<AvisoMedicamento | null>(null)
  const [estado, setEstado] = useState<EstadoLista>({
    status: 'carregando',
  })

  const carregando = estado.status === 'carregando'
  const buscaLonga = Array.from(busca.trim()).length > 100

  useEffect(() => {
    let ignorarResposta = false
    const controlador = new AbortController()
    const temporizador = window.setTimeout(() => controlador.abort(), 15000)

    setEstado({ status: 'carregando' })

    listarMedicamentos(
      tokenAcesso,
      consulta.nome,
      consulta.pagina,
      controlador.signal,
    )
      .then((dados) => {
        if (!ignorarResposta) {
          setEstado({ status: 'pronto', dados })
        }
      })
      .catch((erro: unknown) => {
        if (ignorarResposta) {
          return
        }

        if (erro instanceof SessaoRecusada) {
          onSair()
          return
        }

        setEstado({ status: 'erro' })
      })
      .finally(() => window.clearTimeout(temporizador))

    return () => {
      ignorarResposta = true
      window.clearTimeout(temporizador)
      controlador.abort()
    }
    
  }
    


  , [tokenAcesso, onSair, consulta.nome, consulta.pagina, tentativa])

  function buscar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    if (buscaLonga || carregando) {
      return
    }

    setConsulta({ nome: busca.trim(), pagina: 0 })
    setTentativa((anterior) => anterior + 1)
  }
  function concluirAlteracao(novoAviso: AvisoMedicamento) {
  setAviso(novoAviso)
  setBusca('')
  setConsulta({ nome: '', pagina: 0 })
  setTentativa((anterior) => anterior + 1)
}

  return (
    <Box>
      <Typography component="h1" variant="h4" sx={{ fontWeight: 750 }}>
        Medicamentos
      </Typography>

      <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
        Consulte os medicamentos cadastrados no sistema.
      </Typography>
      {podeGerenciar && (
        <Box sx={{ mb: 2 }}>
          <AcoesMedicamento
            tokenAcesso={tokenAcesso}
            onSair={onSair}
            onConcluido={concluirAlteracao}
          />
        </Box>
      )}

      {aviso && (
        <Alert
          severity={aviso.tipo}
          onClose={() => setAviso(null)}
          sx={{ mb: 2 }}
        >
          {aviso.texto}
        </Alert>
      )}

      <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 } }}>
        <Box
          component="form"
          role="search"
          onSubmit={buscar}
          sx={{
            display: 'flex',
            flexDirection: { xs: 'column', sm: 'row' },
            gap: 2,
          }}
        >
          <TextField
            label="Buscar pelo nome"
            type="search"
            value={busca}
            onChange={(evento) => setBusca(evento.target.value)}
            disabled={carregando}
            error={buscaLonga}
            helperText={
              buscaLonga
                ? 'Use até 100 caracteres.'
                : 'Deixe vazio para listar todos.'
            }
            size="small"
            fullWidth
          />

          <Button
            type="submit"
            variant="contained"
            disabled={carregando || buscaLonga}
            sx={{ minHeight: 40, alignSelf: { sm: 'flex-start' } }}
          >
            Buscar
          </Button>
        </Box>

        <Box aria-busy={carregando} sx={{ mt: 3 }}>
          {carregando && (
            <Box role="status">
              <LinearProgress />
              <Typography sx={{ mt: 2 }}>
                Carregando medicamentos…
              </Typography>
            </Box>
          )}

          {estado.status === 'erro' && (
            <>
              <Alert severity="error">
                Não foi possível consultar os medicamentos.
                Verifique a conexão e tente novamente.
              </Alert>

              <Button
                onClick={() => setTentativa((anterior) => anterior + 1)}
                sx={{ mt: 2 }}
              >
                Tentar novamente
              </Button>
            </>
          )}

          {estado.status === 'pronto' && (
            <>
              <Typography role="status" color="text.secondary" sx={{ mb: 2 }}>
                {consulta.nome
                  ? `Busca aplicada: ${consulta.nome}`
                  : 'Exibindo medicamentos cadastrados.'}
              </Typography>

              {estado.dados.itens.length === 0 ? (
                <Alert severity="info">
                  {consulta.nome
                    ? 'Nenhum medicamento encontrado para essa busca.'
                    : 'Nenhum medicamento nesta página.'}
                </Alert>
              ) : (
                <Box
                  component="ul"
                  sx={{
                    listStyle: 'none',
                    p: 0,
                    m: 0,
                    display: 'grid',
                    gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' },
                    gap: 2,
                  }}
                >
                  {estado.dados.itens.map((medicamento) => (
                    <Paper
                      component="li"
                      variant="outlined"
                      key={medicamento.id}
                      sx={{ p: 2, minWidth: 0, overflowWrap: 'anywhere' }}
                    >
                      <Chip
                        label={`Código #${medicamento.id}`}
                        size="small"
                        sx={{ mb: 1 }}
                      />

                      <Typography component="h2" variant="h6">
                        {medicamento.nome}
                      </Typography>

                      <Typography sx={{ mt: 1, fontWeight: 600 }}>
                        {medicamento.dosagem.toLocaleString('pt-BR')}{' '}
                        {medicamento.unidade_dosagem}
                      </Typography>

                      <Typography
                        color="text.secondary"
                        sx={{ mt: 1, whiteSpace: 'pre-line' }}
                      >
                        {medicamento.descricao?.trim() || 'Sem descrição.'}
                        
                      </Typography>
                          {podeGerenciar && (
                            <Box sx={{ mt: 2 }}>
                              <AcoesMedicamento
                                medicamento={medicamento}
                                tokenAcesso={tokenAcesso}
                                onSair={onSair}
                                onConcluido={concluirAlteracao}
                              />
                            </Box>
                          )}
                    </Paper>
                  ))}
                </Box>
              )}

              <Box
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                  gap: 1,
                  mt: 3,
                }}
              >
                <Button
                  disabled={consulta.pagina === 0}
                  onClick={() =>
                    setConsulta((anterior) => ({
                      ...anterior,
                      pagina: Math.max(0, anterior.pagina - 1),
                    }))
                  }
                >
                  Anterior
                </Button>

                <Typography variant="body2">
                  Página {consulta.pagina + 1}
                </Typography>

                <Button
                  disabled={!estado.dados.temProxima}
                  onClick={() =>
                    setConsulta((anterior) => ({
                      ...anterior,
                      pagina: anterior.pagina + 1,
                    }))
                  }
                >
                  Próxima
                </Button>
              </Box>
            </>
          )}
        </Box>
      </Paper>
    </Box>
  )
}