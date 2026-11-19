import { useEffect, useId, useRef, useState } from 'react'



import type { FormEvent } from 'react'
import {
  Alert, Box, Button, Dialog, DialogActions,
  DialogContent, DialogTitle, TextField, Typography,
} from '@mui/material'
import { SessaoRecusada } from '../services/auth'
import {
  cadastrarMedicamento, editarMedicamento, excluirMedicamento, ErroMedicamento,
} from '../services/medicamentos'
import type { Medicamento } from '../services/medicamentos'

export type AvisoMedicamento = {
  tipo: 'success' | 'warning'
  texto: string
}

type Props = {
  tokenAcesso: string
  onSair: () => void
  onConcluido: (aviso: AvisoMedicamento) => void
  medicamento?: Medicamento
}

const vazio = { nome: '', dosagem: '', unidade_dosagem: '', descricao: '' }
const campos = [
  { chave: 'nome', rotulo: 'Nome' },
  { chave: 'dosagem', rotulo: 'Dosagem' },
  { chave: 'unidade_dosagem', rotulo: 'Unidade (mg, mL, g…)' },
  { chave: 'descricao', rotulo: 'Descrição' },
] as const

export default function AcoesMedicamento({
  tokenAcesso, onSair, onConcluido, medicamento,
}: Props) {
  const [acao, setAcao] = useState<'salvar' | 'excluir' | null>(null)
  const [formulario, setFormulario] = useState(vazio)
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

  function abrir(proximaAcao: 'salvar' | 'excluir') {
    setFormulario(medicamento ? {
      nome: medicamento.nome,
      dosagem: String(medicamento.dosagem).replace('.', ','),
      unidade_dosagem: medicamento.unidade_dosagem,
      descricao: medicamento.descricao ?? '',
    } : vazio)
    setErro('')
    setIncerto(false)
    setAcao(proximaAcao)
  }

  function fechar() {
    if (emAndamento.current) return
    setAcao(null)
    if (incerto) {
      onConcluido({
        tipo: 'warning',
        texto: 'O resultado não foi confirmado. Confira a lista antes de repetir.',
      })
    }
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!acao || emAndamento.current || incerto) return
    if (acao === 'excluir' && !medicamento) return

    setErro('')
    const textoDosagem = formulario.dosagem.trim()
    const dosagem = Number(textoDosagem.replace(',', '.'))
    const dados = {
      nome: medicamento?.possui_lotes ? medicamento.nome : formulario.nome.trim(),
      dosagem: medicamento?.possui_lotes ? medicamento.dosagem : dosagem,
      unidade_dosagem: medicamento?.possui_lotes
        ? medicamento.unidade_dosagem
        : formulario.unidade_dosagem.trim(),
      descricao: formulario.descricao.trim(),
    }

    if (acao === 'salvar' && !medicamento?.possui_lotes) {
      if (!dados.nome || Array.from(dados.nome).length > 100) {
        setErro('Informe um nome de até 100 caracteres.')
        return
      }
      if (!dados.unidade_dosagem || Array.from(dados.unidade_dosagem).length > 50) {
        setErro('Informe uma unidade de até 50 caracteres.')
        return
      }
      if (!/^\d+(,\d+)?$/.test(textoDosagem) || !Number.isFinite(dosagem) || dosagem <= 0) {
        setErro('Informe uma dosagem maior que zero. Use vírgula para decimais, como 0,5.')
        return
      }
    }

    emAndamento.current = true
    setEnviando(true)
    try {
      let texto: string
      if (acao === 'excluir' && medicamento) {
        await excluirMedicamento(tokenAcesso, medicamento.id)
        texto = 'Medicamento excluído com sucesso.'
      } else if (medicamento) {
        await editarMedicamento(tokenAcesso, medicamento.id, dados)
        texto = 'Medicamento atualizado com sucesso.'
      } else {
        await cadastrarMedicamento(tokenAcesso, dados)
        texto = 'Medicamento cadastrado com sucesso.'
      }
      if (!montado.current) return
      setAcao(null)
      onConcluido({ tipo: 'success', texto })
    } catch (falha) {
      if (!montado.current) return
      if (falha instanceof SessaoRecusada) {
        onSair()
        return
      }
      setErro(falha instanceof ErroMedicamento
        ? falha.message
        : 'Não foi possível confirmar a operação.')
      setIncerto(!(falha instanceof ErroMedicamento) || falha.resultadoIncerto)
    } finally {
      emAndamento.current = false
      if (montado.current) setEnviando(false)
    }
  }

  const excluindo = acao === 'excluir'

  return (
    <>
      <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
  <Button
    variant={medicamento ? 'outlined' : 'contained'}
    disabled={enviando || medicamento?.possui_movimentacoes === true}
    onClick={() => abrir('salvar')}
  >
    {medicamento ? 'Editar' : 'Novo medicamento'}
  </Button>

  {medicamento && (
    <Button
      color="error"
      disabled={
        enviando ||
        medicamento.possui_lotes ||
        medicamento.possui_movimentacoes
      }
      onClick={() => abrir('excluir')}
    >
      Excluir
    </Button>
  )}
</Box>

{medicamento?.possui_movimentacoes ? (
  <Typography component="p" variant="caption" color="text.secondary" sx={{ mt: 1 }}>
    Edição e exclusão bloqueadas: existem movimentações.
  </Typography>
) : medicamento?.possui_lotes ? (
  <Typography component="p" variant="caption" color="text.secondary" sx={{ mt: 1 }}>
    Lote vinculado: somente a descrição pode ser editada.
  </Typography>
) : null}

      <Dialog open={acao !== null} onClose={fechar} aria-labelledby={tituloId} fullWidth maxWidth="sm">
        <Box component="form" onSubmit={enviar} aria-busy={enviando}>
          <DialogTitle id={tituloId}>
            {excluindo ? 'Excluir medicamento' : medicamento ? 'Editar medicamento' : 'Novo medicamento'}
          </DialogTitle>

          <DialogContent dividers>
            {excluindo && medicamento ? (
              <>
                <Typography sx={{ overflowWrap: 'anywhere' }}>
                  Confirma excluir <strong>{medicamento.nome}</strong>
                  {' — '}{String(medicamento.dosagem).replace('.', ',')}
                  {' '}{medicamento.unidade_dosagem} (código #{medicamento.id})?
                </Typography>
                <Alert severity="warning" sx={{ mt: 2 }}>
                  O cadastro será removido. Medicamentos com vínculos não podem ser excluídos.
                </Alert>
              </>
            ) : (
              <Box sx={{ display: 'grid', gap: 2, pt: 1 }}>
                {medicamento && (
                  <Alert severity="info">
                            Após qualquer entrada ou saída, nenhuma edição é permitida.
                            Se houver apenas lotes, sem movimentações, somente a descrição pode mudar.
                          </Alert>
                )}
                {campos.map(({ chave, rotulo }) => (
                  <TextField
                    key={chave}
                    label={rotulo}
                    value={formulario[chave]}
                    onChange={(evento) => {
                      const valor = evento.target.value
                      setFormulario((anterior) => ({ ...anterior, [chave]: valor }))
                    }}
                    required={chave !== 'descricao'}
                    multiline={chave === 'descricao'}
                    minRows={chave === 'descricao' ? 3 : undefined}
                    disabled={
                      enviando ||
                      incerto ||
                      (medicamento?.possui_lotes === true && chave !== 'descricao')
                    }
                    helperText={chave === 'dosagem' ? 'Ex.: 500 ou 0,5. Não use separador de milhar.' : undefined}
                    fullWidth
                  />
                ))}
              </Box>
            )}
            {erro && <Alert severity={incerto ? 'warning' : 'error'} sx={{ mt: 2 }}>{erro}</Alert>}
          </DialogContent>

          <DialogActions sx={{ flexWrap: 'wrap' }}>
            <Button type="button" onClick={fechar} disabled={enviando}>
              {incerto ? 'Fechar e atualizar lista' : 'Cancelar'}
            </Button>
            <Button
              type="submit"
              variant="contained"
              color={excluindo ? 'error' : 'primary'}
              disabled={enviando || incerto}
            >
              {enviando ? 'Aguarde…' : excluindo ? 'Confirmar exclusão' : 'Salvar'}
            </Button>
          </DialogActions>
        </Box>
      </Dialog>
    </>
  )
}