import { useCallback, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, TextField, Typography } from '@mui/material'
import { useConsulta } from '../hooks/useConsulta'
import { useOperacao } from '../hooks/useOperacao'
import { opcoesCadastros } from '../services/cadastros'
import type { Grupo } from '../services/cadastros'
import { excluirItem, rotuloItem, salvarItem } from '../services/itens'
import type { Item } from '../services/itens'
import type { Aviso } from './Consulta'
import { focoBotao } from '../styles/acessibilidade'
import { BotaoNovoCadastro } from './PainelCadastros'

type Props = { tokenAcesso: string; onSair: () => void; grupo: Grupo; item?: Item; onConcluido: (v: Aviso) => void }
export default function FormularioItem(props: Props) {
  const [acao, setAcao] = useState<'editar' | 'excluir' | null>(null)
  const item = props.item
  return (
    <>
      {item ? (
        <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 0.5, flexWrap: 'wrap' }}>
          <Button
            size="small"
            variant="outlined"
            aria-label={`Editar ${item.nome}`}
            onClick={() => setAcao('editar')}
            sx={focoBotao}
          >
            Editar
          </Button>
          <Button
            size="small"
            color="error"
            aria-label={`Excluir ${item.nome}`}
            disabled={item.possui_lotes || item.possui_movimentacoes}
            onClick={() => setAcao('excluir')}
            sx={focoBotao}
          >
            Excluir
          </Button>
        </Box>
      ) : (
        <BotaoNovoCadastro onClick={() => setAcao('editar')}>
          {props.grupo === 'medicamento' ? 'Novo medicamento' : 'Novo material'}
        </BotaoNovoCadastro>
      )}
      {acao && (
        <Editor key={acao} {...props} excluir={acao === 'excluir'} fechar={() => setAcao(null)} />
      )}
    </>
  )
}
function Editor({ tokenAcesso, onSair, grupo, item, onConcluido, excluir, fechar }: Props & { excluir: boolean; fechar: () => void }) {
  const [nome, setNome] = useState(item?.nome ?? '')
  const [descricao, setDescricao] = useState(item?.descricao ?? '')
  const [dosagem, setDosagem] = useState(item?.dosagem ? String(item.dosagem).replace('.', ',') : '')
  const [unidade, setUnidade] = useState(item?.unidade_dosagem ?? item?.unidade_controle ?? '')
  const [especificacao, setEspecificacao] = useState(item?.especificacao ?? '')
  const [categoria, setCategoria] = useState(item?.categoria_id ? String(item.categoria_id) : '')
  const [validacao, setValidacao] = useState('')
  const operacao = useOperacao(onSair)
  const titulo = useId()
  const carregar = useCallback((s: AbortSignal) => opcoesCadastros(tokenAcesso, 'categorias', s, grupo), [tokenAcesso, grupo])
  const categorias = useConsulta(carregar, onSair)
  const identidadeBloqueada = !!item?.possui_lotes || !!item?.possui_movimentacoes
  const fichaBloqueada = !!item?.possui_movimentacoes
  const bloqueado = operacao.enviando || operacao.incerto
  function encerrar() {
    if (operacao.enviando) return
    fechar()
    if (operacao.incerto) onConcluido({ tipo: 'warning', texto: 'Confira a lista antes de repetir a operação.' })
  }
  async function enviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (bloqueado) return
    setValidacao('')
    const tamanho = (v: string) => Array.from(v).length
    const dose = Number(dosagem.replace(',', '.'))
    if (!excluir && (!nome.trim() || tamanho(nome.trim()) > 100 || !unidade.trim() || tamanho(unidade.trim()) > 50 || tamanho(descricao) > 2000 || tamanho(especificacao) > 200 || (grupo === 'material' && !categoria) || (grupo === 'medicamento' && (!/^\d+([.,]\d+)?$/.test(dosagem.trim()) || !Number.isFinite(dose) || dose <= 0)))) {
      setValidacao('Confira nome, categoria, unidade e os limites dos campos. A dosagem deve ser maior que zero.'); return
    }
    const dados = {
      nome: identidadeBloqueada && item ? item.nome : nome.trim().normalize('NFC'),
      descricao: fichaBloqueada && item ? item.descricao : descricao,
      ...(categoria !== String(item?.categoria_id ?? '') ? { categoria_id: categoria ? Number(categoria) : null } : !item ? { categoria_id: categoria ? Number(categoria) : null } : {}),
      ...(grupo === 'medicamento' ? {
        dosagem: identidadeBloqueada && item ? item.dosagem : dose,
        unidade_dosagem: identidadeBloqueada && item ? item.unidade_dosagem : unidade.trim(),
      } : {
        categoria_id: Number(categoria),
        unidade_controle: identidadeBloqueada && item ? item.unidade_controle : unidade.trim(),
        especificacao: identidadeBloqueada && item ? item.especificacao ?? '' : especificacao.trim(),
      }),
    }
    await operacao.executar(() => excluir && item ? excluirItem(tokenAcesso, item) : salvarItem(tokenAcesso, grupo, dados, item?.id), () => {
      fechar(); onConcluido({ tipo: 'success', texto: excluir ? 'Item excluído com sucesso.' : 'Item salvo com sucesso.' })
    })
  }
  const opcoes = categorias.estado.tipo === 'pronto' ? categorias.estado.dados : []
  const categoriaFora = categoria && !opcoes.some(c => String(c.id) === categoria)
  return <Dialog open onClose={encerrar} fullWidth maxWidth="sm" aria-labelledby={titulo}>
    <Box component="form" onSubmit={enviar} aria-busy={operacao.enviando}>
      <DialogTitle id={titulo}>{excluir ? 'Excluir item' : item ? 'Editar item' : grupo === 'material' ? 'Novo material' : 'Novo medicamento'}</DialogTitle>
      <DialogContent dividers><Box sx={{ display: 'grid', gap: 2, pt: 1 }}>
        {excluir ? <Alert severity="warning">Confirma excluir {item && rotuloItem(item)}? A exclusão só é permitida sem lotes e movimentações.</Alert> : <>
          {identidadeBloqueada && <Alert severity="info">{fichaBloqueada ? 'Há movimentações: somente a categoria pode ser alterada.' : 'Há lotes: descrição e categoria podem ser alteradas.'}</Alert>}
          <TextField label="Nome" value={nome} onChange={e => setNome(e.target.value)} required disabled={bloqueado || identidadeBloqueada} helperText="Até 100 caracteres." fullWidth />
          <TextField select label="Categoria" value={categoria} onChange={e => setCategoria(e.target.value)} required={grupo === 'material'} disabled={bloqueado || categorias.estado.tipo !== 'pronto'} fullWidth>
            <MenuItem value="">{grupo === 'material' ? 'Selecione uma categoria' : 'Sem categoria'}</MenuItem>
            {categoriaFora && <MenuItem value={categoria} disabled>Categoria #{categoria} (inativa ou indisponível)</MenuItem>}
            {opcoes.map(c => <MenuItem key={c.id} value={String(c.id)}>{c.nome}</MenuItem>)}
          </TextField>
          {categorias.estado.tipo === 'erro' && <Alert severity="warning" action={<Button onClick={categorias.repetir}>Recarregar</Button>}>Não foi possível carregar as categorias.</Alert>}
          {grupo === 'medicamento' && <TextField label="Dosagem" value={dosagem} onChange={e => setDosagem(e.target.value)} required disabled={bloqueado || identidadeBloqueada} helperText="Ex.: 500 ou 0,5. Sem separador de milhar." />}
          <TextField label={grupo === 'material' ? 'Unidade de controle' : 'Unidade da dosagem'} value={unidade} onChange={e => setUnidade(e.target.value)} required disabled={bloqueado || identidadeBloqueada} helperText={grupo === 'material' ? 'Ex.: par, unidade ou caixa. Até 50 caracteres.' : 'Ex.: mg, mL ou g. Até 50 caracteres.'} />
          {grupo === 'material' && <TextField label="Especificação" value={especificacao} onChange={e => setEspecificacao(e.target.value)} disabled={bloqueado || identidadeBloqueada} helperText="Ex.: tamanho M. Até 200 caracteres." />}
          <TextField label="Descrição" value={descricao} onChange={e => setDescricao(e.target.value)} multiline minRows={3} disabled={bloqueado || fichaBloqueada} helperText="Até 2.000 caracteres. Use somente informações operacionais." />
        </>}
        {(validacao || operacao.erro) && <Alert severity={operacao.incerto ? 'warning' : 'error'}>{validacao || operacao.erro}</Alert>}
        {operacao.incerto && <Typography variant="body2">Feche e confira os registros antes de repetir.</Typography>}
      </Box></DialogContent>
      <DialogActions sx={{ p: 2, gap: 1 }}><Button onClick={encerrar} disabled={operacao.enviando}>{operacao.incerto ? 'Fechar e conferir' : 'Cancelar'}</Button><Button type="submit" variant="contained" color={excluir ? 'error' : 'primary'} disabled={bloqueado}>{operacao.enviando ? 'Salvando…' : excluir ? 'Excluir item' : 'Salvar'}</Button></DialogActions>
    </Box>
  </Dialog>
}
