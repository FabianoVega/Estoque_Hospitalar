import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Alert, Box, Button, Chip, Dialog, DialogActions, DialogContent,
  DialogContentText, DialogTitle, Paper, TextField, Typography,
} from '@mui/material'
import { Consulta, TituloPagina } from '../components/Consulta'
import SelecaoItem from '../components/SelecaoItem'
import EscolherLote from '../components/EscolherLote'
import { useConsulta } from '../hooks/useConsulta'
import { useOperacao } from '../hooks/useOperacao'
import { estornar, historico } from '../services/estoque'
import type { Lote, Movimentacao } from '../services/estoque'
import type { Item } from '../services/itens'

type Props = { tokenAcesso: string; onSair: () => void; podeEstornar: boolean }

const formatoData = new Intl.DateTimeFormat('pt-BR', {
  dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Sao_Paulo',
})

export default function Historico(props: Props) {
  const [item, setItem] = useState<Item | null>(null)
  const [lote, setLote] = useState<Lote | null>(null)
  const [revisaoLotes, setRevisaoLotes] = useState(0)
  return <>
    <TituloPagina
      titulo="Histórico"
      descricao="Consulte as entradas, as saídas, o responsável e o destino de cada movimentação."
    />
    <SelecaoItem
      tokenAcesso={props.tokenAcesso} onSair={props.onSair}
      selecionado={item} onSelecionar={valor => { setItem(valor); setLote(null) }}
    />
    {item && <EscolherLote
      key={item.id} tokenAcesso={props.tokenAcesso} onSair={props.onSair}
      lote={lote} itemId={item.id} onSelecionar={setLote} revisao={revisaoLotes}
    />}
    {lote && <Registros key={lote.id} {...props} lote={lote}
      onAtualizarLotes={() => setRevisaoLotes(revisao => revisao + 1)}
    />}
  </>
}

function Registros({ tokenAcesso, onSair, podeEstornar, lote, onAtualizarLotes }: Props & {
  lote: Lote; onAtualizarLotes: () => void
}) {
  const [cursores, setCursores] = useState<(number | null)[]>([null])
  const [original, setOriginal] = useState<Movimentacao | null>(null)
  const [confirmado, setConfirmado] = useState<Movimentacao | null>(null)
  const antes = cursores[cursores.length - 1]
  const carregar = useCallback(
    (signal: AbortSignal) => historico(tokenAcesso, lote.id, antes, signal),
    [tokenAcesso, lote.id, antes],
  )
  const consulta = useConsulta(carregar, onSair)
  function atualizarRegistros() {
    consulta.repetir()
    onAtualizarLotes()
  }

  return <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 }, mt: 3 }}>
    <Typography component="h2" variant="h6" sx={{ mb: 2 }}>
      Movimentações do lote {lote.numero_lote}
    </Typography>
    {confirmado && <Alert severity="success" sx={{ mb: 2 }}>
      Estorno #{confirmado.id} registrado para a movimentação #{confirmado.estorno_de_id}.
    </Alert>}
    <Consulta estado={consulta.estado} repetir={consulta.repetir}>{dados => <>
      <Box sx={{ display: 'grid', gap: 2 }}>
        {dados.itens.map(movimento => <Registro
          key={movimento.id} movimento={movimento}
          onEstornar={podeEstornar && movimento.estorno_de_id == null && movimento.estorno_id == null
            ? () => setOriginal(movimento)
            : undefined}
        />)}
      </Box>
      {!dados.itens.length && <Alert severity="info">Nenhuma movimentação nesta página.</Alert>}
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 2 }}>
        <Button disabled={cursores.length === 1} onClick={() => setCursores(v => v.slice(0, -1))}>
          Mais recentes
        </Button>
        <Typography variant="body2">Página {cursores.length}</Typography>
        <Button disabled={dados.proximo_antes_id === null}
          onClick={() => setCursores(v => [...v, dados.proximo_antes_id])}>
          Mais antigas
        </Button>
      </Box>
    </>}</Consulta>
    {original && <DialogoEstorno
      key={original.id} original={original} tokenAcesso={tokenAcesso} onSair={onSair}
      onFechar={() => { setOriginal(null); atualizarRegistros() }}
      onConfirmar={resultado => {
        setOriginal(null)
        setConfirmado(resultado)
        setCursores([null])
        atualizarRegistros()
      }}
    />}
  </Paper>
}

function Registro({ movimento, onEstornar }: { movimento: Movimentacao; onEstornar?: () => void }) {
  const entrada = movimento.tipo_movimentacao === 'entrada'
  const estornoDe = movimento.estorno_de_id
  return <Paper variant="outlined" component="article" sx={{ p: 2 }}>
    <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', alignItems: 'center' }}>
      <Chip size="small" label={entrada ? 'Entrada' : 'Saída'} sx={{ bgcolor: entrada ? '#def5e9' : '#fce7ef' }} />
      <Typography sx={{ fontWeight: 600 }}>
        {entrada ? '+' : '−'}{movimento.quantidade.toLocaleString('pt-BR')}
      </Typography>
      <Typography color="text.secondary">{formatoData.format(new Date(movimento.data_movimentacao))}</Typography>
      {estornoDe != null && <Chip size="small" variant="outlined" label={'Estorno de #' + estornoDe} />}
      {movimento.estorno_id != null && <Chip size="small" variant="outlined" label={'Estornado por #' + movimento.estorno_id} />}
    </Box>
    <Typography sx={{ mt: 1 }}>Responsável: usuário #{movimento.usuario_id} · Registro #{movimento.id}</Typography>
    {estornoDe == null && <Typography color="text.secondary">
      Destino: {movimento.local_destino ?? (entrada ? 'Entrada no estoque' : 'Não informado no registro antigo')}
    </Typography>}
    {movimento.descricao && <Typography sx={{ mt: 1, whiteSpace: 'pre-wrap', overflowWrap: 'anywhere' }}>
      {estornoDe != null && <strong>Motivo: </strong>}{movimento.descricao}
    </Typography>}
    {onEstornar && <Button size="small" sx={{ mt: 1 }} onClick={onEstornar}
      aria-label={'Estornar movimentação #' + movimento.id}>
      Estornar movimentação
    </Button>}
  </Paper>
}

type PropsEstorno = {
  original: Movimentacao; tokenAcesso: string; onSair: () => void
  onFechar: () => void; onConfirmar: (resultado: Movimentacao) => void
}

function DialogoEstorno({ original, tokenAcesso, onSair, onFechar, onConfirmar }: PropsEstorno) {
  const [motivo, setMotivo] = useState('')
  const [chave] = useState(() => crypto.randomUUID())
  const operacao = useOperacao(onSair)
  const normalizado = motivo.trim().normalize('NFC')
  const tamanhoMotivo = Array.from(normalizado).length
  const invalido = tamanhoMotivo < 5 || tamanhoMotivo > 500
  const quantidade = original.quantidade.toLocaleString('pt-BR')

  function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!invalido) void operacao.executar(() => estornar(tokenAcesso, original, chave, normalizado), onConfirmar)
  }

  return <Dialog open fullWidth maxWidth="sm" aria-labelledby="titulo-estorno"
    onClose={() => { if (!operacao.enviando) onFechar() }}>
    <Box component="form" onSubmit={enviar}>
      <DialogTitle id="titulo-estorno">Estornar movimentação #{original.id}</DialogTitle>
      <DialogContent>
        <DialogContentText>
          {original.tipo_movimentacao === 'entrada'
            ? quantidade + ' unidades serão retiradas do saldo do lote.'
            : quantidade + ' unidades voltarão ao saldo do lote.'}
          {' O histórico registra a correção e preserva o lançamento original.'}
        </DialogContentText>
        <TextField autoFocus fullWidth required sx={{ mt: 2 }} label="Motivo do estorno"
          value={motivo} onChange={evento => setMotivo(evento.target.value)}
          disabled={operacao.enviando || operacao.incerto}
          helperText="Use de 5 a 500 caracteres."
          error={tamanhoMotivo > 500}
        />
        {operacao.erro && <Alert severity={operacao.incerto ? 'warning' : 'error'} sx={{ mt: 2 }}>
          {operacao.erro}
        </Alert>}
      </DialogContent>
      <DialogActions>
        <Button onClick={onFechar} disabled={operacao.enviando}>
          {operacao.incerto ? 'Fechar e atualizar histórico' : 'Cancelar'}
        </Button>
        <Button type="submit" variant="contained" color="warning" disabled={invalido || operacao.enviando}>
          {operacao.incerto ? 'Reenviar estorno' : 'Confirmar estorno'}
        </Button>
      </DialogActions>
    </Box>
  </Dialog>
}
