import { useCallback, useId, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, TextField, Typography } from '@mui/material'
import { useConsulta } from '../hooks/useConsulta'
import { useOperacao } from '../hooks/useOperacao'
import { ErroApi } from '../services/api'
import { opcoesCadastros } from '../services/cadastros'
import { movimentar } from '../services/estoque'
import type { Lote, Movimentacao } from '../services/estoque'
import { rotuloItem } from '../services/itens'
import type { Item } from '../services/itens'
import { guardarPendente, removerPendente } from '../services/operacaoPendente'
import type { Pendente } from '../services/operacaoPendente'
import { Consulta } from './Consulta'
import EscolherLote from './EscolherLote'
import { focoBotao } from '../styles/acessibilidade'
import SelecaoItem from './SelecaoItem'

type Props = {
  tokenAcesso: string
  onSair: () => void
  usuarioId: number
  tipo: 'entrada' | 'saida'
  pendente: Pendente | null
  onPendente: (tentativa: Pendente | null) => void
  onConfirmado: (resultado: Movimentacao, pendenciaRemovida: boolean) => void
  onFechar: () => void
}

export default function FormularioMovimentacao({
  tokenAcesso, onSair, usuarioId, tipo, pendente, onPendente, onConfirmado, onFechar,
}: Props) {
  const [item, setItem] = useState<Item | null>(null)
  const [lote, setLote] = useState<Lote | null>(null)
  const [quantidade, setQuantidade] = useState('')
  const [descricao, setDescricao] = useState('')
  const [destino, setDestino] = useState('')
  const [validacao, setValidacao] = useState('')
  const [revisaoLotes, setRevisaoLotes] = useState(0)
  const ocupado = useRef(false)
  const operacao = useOperacao(onSair)
  const tituloId = useId()
  const formularioId = useId()
  const saida = tipo === 'saida'
  const carregarDestinos = useCallback(
    (signal: AbortSignal) => saida ? opcoesCadastros(tokenAcesso, 'locais-destino', signal) : Promise.resolve([]),
    [tokenAcesso, saida],
  )
  const locais = useConsulta(carregarDestinos, onSair)
  const destinoAtivo = locais.estado.tipo === 'pronto'
    ? locais.estado.dados.find((local) => String(local.id) === destino)
    : undefined
  const destinoPendente = pendente?.dados.local_destino_id
  const nomeDestinoPendente = destinoPendente && locais.estado.tipo === 'pronto'
    ? locais.estado.dados.find((local) => local.id === destinoPendente)?.nome
    : undefined

  function selecionarItem(novoItem: Item | null) {
    setItem(novoItem)
    setLote(null)
    setQuantidade('')
    setValidacao('')
    operacao.limpar()
  }

  function removerTentativa() {
    try {
      removerPendente(usuarioId)
    } catch {
      return false
    }
    onPendente(null)
    return true
  }

  function fechar() {
    if (!ocupado.current && !operacao.enviando) onFechar()
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (ocupado.current || (pendente && pendente.tipo !== tipo)) return
    setValidacao('')

    const reenvio = pendente !== null
    let tentativa = pendente
    if (!tentativa) {
      const unidades = Number(quantidade)
      if (!item || !lote || !/^\d+$/.test(quantidade) || unidades < 1 || unidades > 1_000_000) {
        setValidacao('Selecione o lote e informe uma quantidade inteira de 1 a 1.000.000.')
        return
      }
      if (saida && !destinoAtivo) {
        setValidacao('Selecione um local de destino ativo.')
        return
      }
      if (Array.from(descricao).length > 500) {
        setValidacao('A descrição admite até 500 caracteres.')
        return
      }
      try {
        tentativa = {
          tipo,
          loteId: lote.id,
          itemNome: rotuloItem(item),
          loteNumero: lote.numero_lote,
          dados: {
            chave_operacao: crypto.randomUUID(),
            quantidade: unidades,
            descricao,
            ...(saida && destinoAtivo ? { local_destino_id: destinoAtivo.id } : {}),
          },
        }
        guardarPendente(usuarioId, tentativa)
        onPendente(tentativa)
      } catch (erro) {
        setValidacao(erro instanceof ErroApi ? erro.message : 'Não foi possível preparar a movimentação.')
        return
      }
    }

    ocupado.current = true
    const atual = tentativa
    try {
      await operacao.executar(
        () => movimentar(tokenAcesso, atual.loteId, atual.tipo, atual.dados),
        (resultado) => onConfirmado(resultado, removerTentativa()),
        (erro) => {
          if (!(erro instanceof ErroApi) || erro.resultadoIncerto) return
          // Se a tentativa anterior é incerta, uma recusa antes da rota (ex.: 403/429)
          // não resolve o estado da escrita original.
          if (reenvio && ![404, 409, 422].includes(erro.status)) return
          if (removerTentativa()) {
            setLote(null)
            setRevisaoLotes((valor) => valor + 1)
          }
        },
      )
    } finally {
      ocupado.current = false
    }
  }

  const unidade = item?.grupo === 'material' ? item.unidade_controle : 'un.'
  const podeEnviar = !!pendente || (!!lote && (!saida || !!destinoAtivo))
  const textoEnviar = pendente ? 'Reenviar a mesma operação' : saida ? 'Registrar saída' : 'Registrar entrada'

  return (
    <Dialog open fullWidth maxWidth="sm" aria-labelledby={tituloId} onClose={fechar}>
      <DialogTitle id={tituloId}>
        {pendente ? 'Confirmar movimentação pendente' : saida ? 'Nova saída' : 'Nova entrada'}
      </DialogTitle>
      <DialogContent dividers>
        {!pendente && (
          item ? (
            <Box sx={{ display: 'grid', gap: 2, mb: 2 }}>
              <Box sx={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', gap: 1, p: 1.5, bgcolor: '#eee8f3', borderRadius: 2 }}>
                <Typography sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>{rotuloItem(item)}</Typography>
                <Button onClick={() => selecionarItem(null)}>Trocar item</Button>
              </Box>
              <EscolherLote
                key={`${item.id}-${revisaoLotes}`}
                {...{ tokenAcesso, onSair, lote }}
                itemId={item.id}
                onSelecionar={(novoLote) => {
                  setLote(novoLote)
                  setValidacao('')
                }}
                noFormulario
              />
            </Box>
          ) : (
            <SelecaoItem {...{ tokenAcesso, onSair }} selecionado={null} onSelecionar={selecionarItem} noFormulario />
          )
        )}
        <Box component="form" id={formularioId} onSubmit={enviar} aria-busy={operacao.enviando} sx={{ display: 'grid', gap: 2 }}>
          {pendente && (
            <Alert severity={operacao.enviando ? 'info' : 'warning'} sx={{ overflowWrap: 'anywhere' }}>
              <strong>{pendente.itemNome}</strong> · lote {pendente.loteNumero} · quantidade {pendente.dados.quantidade.toLocaleString('pt-BR')}.
              {destinoPendente && (
                <Typography variant="body2">Destino: {nomeDestinoPendente ?? `local #${destinoPendente}`}</Typography>
              )}
              {' '}O reenvio usa os dados da tentativa salva nesta aba.
            </Alert>
          )}
          {!pendente && lote && (
            <>
              <TextField
                label="Quantidade"
                value={quantidade}
                onChange={(evento) => setQuantidade(evento.target.value)}
                slotProps={{ htmlInput: { inputMode: 'numeric' } }}
                required
                helperText={`Saldo consultado: ${lote.quantidade.toLocaleString('pt-BR')} ${unidade}`}
              />
              {saida && (
                <Consulta estado={locais.estado} repetir={locais.repetir}>
                  {(opcoes) => opcoes.length > 0 ? (
                    <TextField
                      select
                      label="Local de destino"
                      value={destinoAtivo ? destino : ''}
                      onChange={(evento) => setDestino(evento.target.value)}
                      required
                    >
                      <MenuItem value="">Selecione um destino</MenuItem>
                      {opcoes.map((local) => <MenuItem key={local.id} value={String(local.id)}>{local.nome}</MenuItem>)}
                    </TextField>
                  ) : (
                    <Alert severity="warning">Nenhum local está ativo. Um farmacêutico ou administrador pode cadastrar ou ativar um local em Cadastros.</Alert>
                  )}
                </Consulta>
              )}
              <TextField
                label="Descrição (opcional)"
                value={descricao}
                onChange={(evento) => setDescricao(evento.target.value)}
                multiline
                minRows={2}
                helperText="Até 500 caracteres. Informe apenas dados operacionais, sem dados de pacientes."
              />
            </>
          )}
          {(validacao || operacao.erro) && (
            <Alert severity={pendente || operacao.incerto ? 'warning' : 'error'}>
              {validacao || operacao.erro}
            </Alert>
          )}
        </Box>
      </DialogContent>
      <DialogActions sx={{ p: 2 }}>
        <Button type="button" onClick={fechar} disabled={operacao.enviando} sx={focoBotao}>
          {pendente ? 'Voltar à lista' : 'Cancelar'}
        </Button>
        <Button
          type="submit"
          form={formularioId}
          variant="contained"
          disabled={operacao.enviando || !podeEnviar}
          sx={focoBotao}
        >
          {operacao.enviando ? 'Confirmando…' : textoEnviar}
        </Button>
      </DialogActions>
    </Dialog>
  )
}
