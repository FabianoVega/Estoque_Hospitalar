import { useCallback, useEffect, useState } from 'react'
import { Link as RouterLink } from 'react-router'
import { Alert, Box, Button, TableBody, TableCell, TableHead, TableRow, Typography } from '@mui/material'
import { Consulta, Paginacao, TituloPagina } from '../components/Consulta'
import FiltrosEstoque from '../components/FiltrosEstoque'
import FormularioMovimentacao from '../components/FormularioMovimentacao'
import { focoBotao } from '../styles/acessibilidade'
import { BotaoNovoCadastro, PainelCadastros, TabelaRegistros } from '../components/PainelCadastros'
import { useListaEstoque } from '../hooks/useListaEstoque'
import { ErroApi } from '../services/api'
import { listarMovimentacoesEstoque } from '../services/estoque'
import type { FiltroEstoque, Movimentacao, MovimentacaoListagem } from '../services/estoque'
import { rotuloItem } from '../services/itens'
import { lerPendente } from '../services/operacaoPendente'

type Props = {
  tokenAcesso: string
  onSair: () => void
  usuarioId: number
  tipo: 'entrada' | 'saida'
  permitido: boolean
}

const textos = {
  entrada: {
    titulo: 'Entradas',
    descricao: 'Consulte os recebimentos e registre novas entradas por lote.',
    novo: 'Nova entrada',
    permissao: 'Somente farmacêuticos podem acessar esta tela.',
  },
  saida: {
    titulo: 'Saídas',
    descricao: 'Consulte as retiradas e registre o destino de novas saídas.',
    novo: 'Nova saída',
    permissao: 'Somente farmacêuticos e enfermagem podem acessar esta tela.',
  },
}

export default function Movimentacoes({ permitido, ...props }: Props) {
  if (permitido) return <ListaMovimentacoes {...props} />
  const rotulos = textos[props.tipo]
  return (
    <>
      <TituloPagina titulo={rotulos.titulo} descricao={rotulos.descricao} />
      <Alert severity="warning">{rotulos.permissao}</Alert>
    </>
  )
}

function ListaMovimentacoes({ tokenAcesso, onSair, usuarioId, tipo }: Omit<Props, 'permitido'>) {
  const [aberto, setAberto] = useState(false)
  const [confirmacao, setConfirmacao] = useState<{ registro: Movimentacao; pendenciaRemovida: boolean } | null>(null)
  const [recuperacao] = useState(() => {
    try {
      return { pendente: lerPendente(usuarioId), erro: '' }
    } catch (erro) {
      return {
        pendente: null,
        erro: erro instanceof ErroApi ? erro.message : 'Não foi possível acessar as tentativas salvas nesta aba.',
      }
    }
  })
  const [pendente, setPendente] = useState(recuperacao.pendente)
  const carregar = useCallback(
    (filtro: FiltroEstoque, signal: AbortSignal) => listarMovimentacoesEstoque(tokenAcesso, tipo, filtro, signal),
    [tokenAcesso, tipo],
  )
  const lista = useListaEstoque(carregar, onSair)
  const rotulos = textos[tipo]
  const outraTela = pendente && pendente.tipo !== tipo

  useEffect(() => {
    if (!pendente) return
    const avisar = (evento: BeforeUnloadEvent) => {
      evento.preventDefault()
      evento.returnValue = ''
    }
    window.addEventListener('beforeunload', avisar)
    return () => window.removeEventListener('beforeunload', avisar)
  }, [pendente])

  function concluir(registro: Movimentacao, pendenciaRemovida: boolean) {
    setConfirmacao({ registro, pendenciaRemovida })
    setAberto(false)
    lista.atualizar(true)
  }

  return (
    <>
      <TituloPagina titulo={rotulos.titulo} descricao={rotulos.descricao} />
      <PainelCadastros
        filtros={<FiltrosEstoque {...lista.filtros} />}
        acao={pendente && !outraTela ? (
          <Button
            variant="contained"
            onClick={() => setAberto(true)}
            aria-haspopup="dialog"
            sx={{ ...focoBotao, flexShrink: 0, minHeight: 46 }}
          >
            Revisar operação pendente
          </Button>
        ) : (
          <BotaoNovoCadastro onClick={() => setAberto(true)} disabled={!!outraTela || !!recuperacao.erro}>
            {rotulos.novo}
          </BotaoNovoCadastro>
        )}
      >
        {confirmacao && (
          <>
            <Alert severity="success" onClose={() => setConfirmacao(null)} sx={{ m: 2 }}>
              Movimentação #{confirmacao.registro.id} confirmada. Quantidade {confirmacao.registro.quantidade.toLocaleString('pt-BR')}.
            </Alert>
            {confirmacao.registro.aviso && <Alert severity="warning" sx={{ m: 2 }}>{confirmacao.registro.aviso}</Alert>}
            {!confirmacao.pendenciaRemovida && (
              <Alert severity="warning" sx={{ m: 2 }}>
                A movimentação foi registrada. A tentativa salva nesta aba ainda precisa ser liberada.
              </Alert>
            )}
          </>
        )}
        {recuperacao.erro && <Alert severity="error" sx={{ m: 2 }}>{recuperacao.erro}</Alert>}
        {outraTela ? (
          <Alert
            severity="warning"
            sx={{ m: 2 }}
            action={<Button component={RouterLink} to={pendente.tipo === 'entrada' ? '/entradas' : '/saidas'}>Revisar tentativa</Button>}
          >
            Há uma movimentação pendente na outra seção.
          </Alert>
        ) : pendente && !confirmacao && (
          <Alert severity="warning" sx={{ m: 2 }}>
            Há uma movimentação aguardando confirmação. Revise a tentativa salva antes de fechar esta aba.
          </Alert>
        )}

        <Consulta estado={lista.estado} repetir={lista.repetir} recuo={2}>
          {(dados) => (
            <>
              {dados.itens.length > 0 ? (
                <TabelaMovimentacoes itens={dados.itens} tipo={tipo} />
              ) : (
                <Alert severity="info" sx={{ m: 2 }}>Nenhum registro encontrado com estes filtros.</Alert>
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

      {aberto && !outraTela && !recuperacao.erro && (
        <FormularioMovimentacao
          {...{ tokenAcesso, onSair, usuarioId, tipo, pendente }}
          onPendente={setPendente}
          onConfirmado={concluir}
          onFechar={() => setAberto(false)}
        />
      )}
    </>
  )
}

const colunaLote = { display: { xs: 'none', md: 'table-cell' }, width: '17%' }
const colunaDestino = { display: { xs: 'none', md: 'table-cell' }, width: '22%' }
const dataHospital = new Intl.DateTimeFormat('pt-BR', {
  timeZone: 'America/Sao_Paulo',
  dateStyle: 'short',
  timeStyle: 'short',
})

function TabelaMovimentacoes({ itens, tipo }: { itens: MovimentacaoListagem[]; tipo: Props['tipo'] }) {
  const saida = tipo === 'saida'
  return (
    <TabelaRegistros titulo={textos[tipo].titulo}>
      <TableHead>
        <TableRow>
          <TableCell scope="col">Item</TableCell>
          <TableCell scope="col" sx={colunaLote}>Lote</TableCell>
          <TableCell scope="col" sx={{ width: { xs: 103, sm: 150 } }}>Data</TableCell>
          {saida && <TableCell scope="col" sx={colunaDestino}>Destino</TableCell>}
          <TableCell scope="col" align="right" sx={{ width: { xs: 77, sm: 116 } }}>Qtd.</TableCell>
        </TableRow>
      </TableHead>
      <TableBody>
        {itens.map((movimento) => {
          const destino = movimento.estorno_de_id != null
            ? 'Ajuste de estoque'
            : movimento.local_destino ?? 'Sem destino registrado'
          const unidade = movimento.item.grupo === 'material' ? movimento.item.unidade_controle : 'un.'
          return (
            <TableRow key={movimento.id}>
              <TableCell component="th" scope="row">
                <Typography variant="body2" sx={{ fontWeight: 650 }}>{rotuloItem(movimento.item)}</Typography>
                {movimento.estorno_de_id != null && <Typography variant="body2" color="text.secondary">
                  Estorno de #{movimento.estorno_de_id}
                </Typography>}
                <Box sx={{ display: { md: 'none' }, mt: 0.5 }}>
                  <Typography variant="body2" color="text.secondary">Lote {movimento.numero_lote}</Typography>
                  {saida && <Typography variant="body2" color="text.secondary">{destino}</Typography>}
                </Box>
              </TableCell>
              <TableCell sx={colunaLote}>{movimento.numero_lote}</TableCell>
              <TableCell>
                <Typography component="time" dateTime={movimento.data_movimentacao} variant="body2">
                  {dataHospital.format(new Date(movimento.data_movimentacao))}
                </Typography>
              </TableCell>
              {saida && <TableCell sx={colunaDestino}>{destino}</TableCell>}
              <TableCell align="right">
                <Typography variant="body2" sx={{ fontWeight: 600, fontVariantNumeric: 'tabular-nums' }}>
                  {movimento.quantidade.toLocaleString('pt-BR')}
                </Typography>
                <Typography variant="body2" color="text.secondary">{unidade}</Typography>
              </TableCell>
            </TableRow>
          )
        })}
      </TableBody>
    </TabelaRegistros>
  )
}
