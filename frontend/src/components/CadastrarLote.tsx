import { useEffect, useId, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import {
  Alert, Box, Button, Dialog, DialogActions,
  DialogContent, DialogTitle, TextField, Typography,
} from '@mui/material'
import AddRounded from '@mui/icons-material/AddRounded'
import { SessaoRecusada } from '../services/auth'
import { cadastrarLote, ErroCadastroLote } from '../services/Lotes'
import type { Medicamento } from '../services/medicamentos'

export type AvisoLote = {
  tipo: 'success' | 'warning'
  texto: string
}

type Props = {
  medicamento: Medicamento
  tokenAcesso: string
  onSair: () => void
  onConcluido: (aviso: AvisoLote) => void
}

export default function CadastrarLote({
  medicamento, tokenAcesso, onSair, onConcluido,
}: Props) {
  const [aberto, setAberto] = useState(false)
  const [numero, setNumero] = useState('')
  const [validade, setValidade] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [erro, setErro] = useState('')
  const [incerto, setIncerto] = useState(false)

  const emAndamento = useRef(false)
  const montado = useRef(false)
  const tituloId = useId()

  useEffect(() => {
    montado.current = true
    return () => { montado.current = false }
  }, [])

  function abrir() {
    setNumero('')
    setValidade('')
    setErro('')
    setIncerto(false)
    setAberto(true)
  }

  function fechar() {
    if (emAndamento.current) return

    setAberto(false)

    if (incerto) {
      onConcluido({
        tipo: 'warning',
        texto: 'Cadastro não confirmado. Confira os lotes antes de tentar novamente.',
      })
    }
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    if (emAndamento.current || incerto) return

    if (!numero.trim() || Array.from(numero.trim()).length > 100 || !validade) {
      setErro('Informe o número do lote, com até 100 caracteres, e a validade.')
      return
    }

    emAndamento.current = true
    setEnviando(true)
    setErro('')

    try {
      await cadastrarLote(tokenAcesso, medicamento.id, {
        numero_lote: numero,
        data_validade: validade,
      })

      if (!montado.current) return

      setAberto(false)

      onConcluido({
        tipo: 'success',
        texto: 'Lote cadastrado com sucesso. O saldo será registrado na entrada.',
      })
    } catch (falha: unknown) {
      if (!montado.current) return

      if (falha instanceof SessaoRecusada) {
        onSair()
        return
      }

      setErro(falha instanceof ErroCadastroLote
        ? falha.message
        : 'Não foi possível confirmar o cadastro. Confira a lista antes de repetir.')

      setIncerto(
        !(falha instanceof ErroCadastroLote) || falha.resultadoIncerto,
      )
    } finally {
      emAndamento.current = false
      if (montado.current) setEnviando(false)
    }
  }

  return (
    <>
      <Button variant="contained" startIcon={<AddRounded />} onClick={abrir}>
        Cadastrar lote
      </Button>

      <Dialog
        open={aberto}
        onClose={fechar}
        aria-labelledby={tituloId}
        fullWidth
        maxWidth="sm"
      >
        <Box component="form" onSubmit={enviar} aria-busy={enviando}>
          <DialogTitle id={tituloId}>Cadastrar lote</DialogTitle>

          <DialogContent dividers>
            <Box sx={{ display: 'grid', gap: 2, pt: 1 }}>
              <Box sx={{ bgcolor: '#eee8f3', p: 2, borderRadius: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  Medicamento
                </Typography>

                <Typography sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>
                  {medicamento.nome} — {String(medicamento.dosagem).replace('.', ',')}
                  {' '}{medicamento.unidade_dosagem}
                </Typography>
              </Box>

              <TextField
                label="Número do lote"
                value={numero}
                onChange={(evento) => setNumero(evento.target.value)}
                helperText="Use o número informado na embalagem. Até 100 caracteres."
                disabled={enviando || incerto}
                autoFocus
                required
                fullWidth
              />

              <TextField
                label="Validade"
                type="date"
                value={validade}
                onChange={(evento) => setValidade(evento.target.value)}
                slotProps={{ inputLabel: { shrink: true } }}
                helperText="Informe uma data futura. O servidor fará a validação."
                disabled={enviando || incerto}
                required
                fullWidth
              />

              <Alert severity="info">
                Este lote ficará vinculado ao medicamento acima, com saldo zero.
                A quantidade será registrada em uma entrada.
              </Alert>

              {erro && (
                <Alert severity={incerto ? 'warning' : 'error'}>
                  {erro}
                </Alert>
              )}
            </Box>
          </DialogContent>

          <DialogActions sx={{ p: 2, gap: 1, flexWrap: 'wrap' }}>
            <Button onClick={fechar} disabled={enviando}>
              {incerto ? 'Fechar e conferir lotes' : 'Cancelar'}
            </Button>

            <Button
              type="submit"
              variant="contained"
              disabled={enviando || incerto}
            >
              {enviando ? 'Cadastrando…' : 'Cadastrar lote'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>
    </>
  )
}
