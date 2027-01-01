import { useId, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, TextField, Typography } from '@mui/material'
import { useOperacao } from '../hooks/useOperacao'
import { criarLote } from '../services/estoque'
import { rotuloItem } from '../services/itens'
import type { Item } from '../services/itens'
import type { Aviso } from './Consulta'
import { focoBotao } from '../styles/acessibilidade'
import { BotaoNovoCadastro } from './PainelCadastros'
import SelecaoItem from './SelecaoItem'

type Props = { tokenAcesso: string; onSair: () => void; onConcluido: (aviso: Aviso) => void }

export default function FormularioLote(props: Props) {
  const [aberto, setAberto] = useState(false)
  return (
    <>
      <BotaoNovoCadastro onClick={() => setAberto(true)}>Novo lote</BotaoNovoCadastro>
      {aberto && <Editor {...props} fechar={() => setAberto(false)} />}
    </>
  )
}

function Editor({ tokenAcesso, onSair, onConcluido, fechar }: Props & { fechar: () => void }) {
  const [item, setItem] = useState<Item | null>(null)
  const [numero, setNumero] = useState('')
  const [validade, setValidade] = useState('')
  const [validacao, setValidacao] = useState('')
  const operacao = useOperacao(onSair)
  const titulo = useId()
  const formulario = useId()
  const bloqueado = operacao.enviando || operacao.incerto

  function selecionarItem(novoItem: Item | null) {
    setItem(novoItem)
    setNumero('')
    setValidade('')
    setValidacao('')
    operacao.limpar()
  }

  function encerrar() {
    if (operacao.enviando) return
    fechar()
    if (operacao.incerto) onConcluido({ tipo: 'warning', texto: 'Confira os lotes antes de repetir o cadastro.' })
  }

  function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (bloqueado || !item) return
    if (!numero.trim() || Array.from(numero.trim()).length > 100 || (item.grupo === 'medicamento' && !validade)) {
      setValidacao('Informe o número do lote com até 100 caracteres e a validade aplicável.')
      return
    }
    setValidacao('')
    void operacao.executar(
      () => criarLote(tokenAcesso, item.id, numero, validade || null),
      () => {
        fechar()
        onConcluido({ tipo: 'success', texto: 'Lote cadastrado com saldo zero. Registre o recebimento em Entradas.' })
      },
    )
  }

  return (
    <Dialog open fullWidth maxWidth="sm" onClose={encerrar} aria-labelledby={titulo}>
      <DialogTitle id={titulo}>Novo lote</DialogTitle>
      <DialogContent dividers>
        {!item ? (
          <SelecaoItem {...{ tokenAcesso, onSair }} selecionado={null} onSelecionar={selecionarItem} noFormulario />
        ) : (
          <>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 1, p: 1.5, mb: 2, bgcolor: '#eee8f3', borderRadius: 2 }}>
              <Typography sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>{rotuloItem(item)}</Typography>
              <Button onClick={() => selecionarItem(null)} disabled={bloqueado}>Trocar item</Button>
            </Box>
            <Box component="form" id={formulario} onSubmit={enviar} aria-busy={operacao.enviando} sx={{ display: 'grid', gap: 2 }}>
              <TextField
                label="Número do lote"
                value={numero}
                onChange={(evento) => setNumero(evento.target.value)}
                helperText="Use o número da embalagem. Até 100 caracteres."
                required
                disabled={bloqueado}
              />
              <TextField
                label="Validade"
                type="date"
                value={validade}
                onChange={(evento) => setValidade(evento.target.value)}
                slotProps={{ inputLabel: { shrink: true } }}
                required={item.grupo === 'medicamento'}
                helperText={item.grupo === 'material' ? 'Deixe em branco se o material não tiver validade.' : 'Informe uma data futura.'}
                disabled={bloqueado}
              />
              <Alert severity="info">O saldo começa em zero. Use Entradas para registrar o recebimento.</Alert>
              {(validacao || operacao.erro) && (
                <Alert severity={operacao.incerto ? 'warning' : 'error'}>{validacao || operacao.erro}</Alert>
              )}
            </Box>
          </>
        )}
      </DialogContent>
      <DialogActions sx={{ p: 2 }}>
        <Button type="button" onClick={encerrar} disabled={operacao.enviando} sx={focoBotao}>
          {operacao.incerto ? 'Fechar e conferir' : 'Cancelar'}
        </Button>
        <Button type="submit" form={formulario} variant="contained" disabled={!item || bloqueado} sx={focoBotao}>
          {operacao.enviando ? 'Cadastrando…' : 'Cadastrar lote'}
        </Button>
      </DialogActions>
    </Dialog>
  )
}
