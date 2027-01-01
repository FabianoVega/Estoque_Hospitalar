import { dataValida, ErroApi, idValido, inteiro, objeto, paginaDe, parametrosPagina, requisitar, TAMANHO, textoOuNulo } from './api'
import type { Grupo } from './cadastros'
import type { ReferenciaItem } from './itens'

export type FiltroEstoque = { grupo?: Grupo; busca: string; antes: number | null }
export type PaginaEstoque<T> = { itens: T[]; proximo_antes_id: number | null }
export type LoteListagem = {
  id: number
  numero_lote: string
  data_validade: string | null
  quantidade: number
  item: ReferenciaItem
}
export type MovimentacaoListagem = {
  id: number
  tipo_movimentacao: 'entrada' | 'saida'
  numero_lote: string
  quantidade: number
  data_movimentacao: string
  local_destino: string | null
  estorno_de_id?: number | null
  item: ReferenciaItem
}

function ehReferenciaItem(valor: unknown): valor is ReferenciaItem {
  if (!objeto(valor) || !idValido(valor.id) || typeof valor.nome !== 'string'
    || !textoOuNulo(valor.especificacao)
    || !textoOuNulo(valor.unidade_dosagem) || !textoOuNulo(valor.unidade_controle)) return false
  if (valor.grupo === 'medicamento') {
    return typeof valor.dosagem === 'number' && Number.isFinite(valor.dosagem)
      && typeof valor.unidade_dosagem === 'string'
  }
  return valor.grupo === 'material' && valor.dosagem === null && typeof valor.unidade_controle === 'string'
}

function ehLoteListagem(valor: unknown): valor is LoteListagem {
  return objeto(valor) && idValido(valor.id) && typeof valor.numero_lote === 'string'
    && (valor.data_validade === null || dataValida(valor.data_validade))
    && inteiro(valor.quantidade) && ehReferenciaItem(valor.item)
}

function idOpcional(valor: unknown) {
  return valor === undefined || valor === null || idValido(valor)
}

function ehMovimentacaoListagem(valor: unknown): valor is MovimentacaoListagem {
  return objeto(valor) && idValido(valor.id)
    && (valor.tipo_movimentacao === 'entrada' || valor.tipo_movimentacao === 'saida')
    && typeof valor.numero_lote === 'string' && inteiro(valor.quantidade) && valor.quantidade > 0
    && typeof valor.data_movimentacao === 'string' && valor.data_movimentacao.endsWith('Z')
    && Number.isFinite(Date.parse(valor.data_movimentacao))
    && textoOuNulo(valor.local_destino) && idOpcional(valor.estorno_de_id) && ehReferenciaItem(valor.item)
}

async function listarPaginaEstoque<T extends { id: number; item: ReferenciaItem }>(
  token: string, caminho: string, filtro: FiltroEstoque, signal: AbortSignal,
  validar: (valor: unknown) => valor is T,
  tipo?: 'entrada' | 'saida',
): Promise<PaginaEstoque<T>> {
  const parametros = new URLSearchParams({ limite: String(TAMANHO) })
  if (filtro.grupo) parametros.set('grupo', filtro.grupo)
  if (filtro.busca.trim()) parametros.set('busca', filtro.busca.trim())
  if (filtro.antes !== null) parametros.set('antes_id', String(filtro.antes))
  if (tipo) parametros.set('tipo', tipo)

  const resposta = await requisitar(token, `${caminho}?${parametros}`, { signal })
  if (!objeto(resposta) || !Array.isArray(resposta.itens) || resposta.itens.length > TAMANHO
    || !resposta.itens.every(validar)) throw new ErroApi('A API retornou uma lista inesperada.')

  const itens = resposta.itens
  const cursor = resposta.proximo_antes_id
  const ordemValida = itens.every((item, indice) => {
    const anterior = indice === 0 ? filtro.antes : itens[indice - 1].id
    return (anterior === null || item.id < anterior)
      && (!filtro.grupo || item.item.grupo === filtro.grupo)
  })
  if (!ordemValida || (cursor !== null && (!idValido(cursor) || itens.length !== TAMANHO || cursor !== itens.at(-1)?.id))) {
    throw new ErroApi('A API retornou uma página inesperada.')
  }
  return { itens, proximo_antes_id: cursor as number | null }
}

export function listarLotesEstoque(token: string, filtro: FiltroEstoque, signal: AbortSignal) {
  return listarPaginaEstoque(token, '/estoque/lotes', filtro, signal, ehLoteListagem)
}

export function listarMovimentacoesEstoque(
  token: string, tipo: 'entrada' | 'saida', filtro: FiltroEstoque, signal: AbortSignal,
) {
  return listarPaginaEstoque(
    token, '/estoque/movimentacoes', filtro, signal,
    (valor): valor is MovimentacaoListagem => ehMovimentacaoListagem(valor) && valor.tipo_movimentacao === tipo,
    tipo,
  )
}

export type Lote = { id: number; medicamento_id: number; numero_lote: string; data_validade: string | null; quantidade: number }
export const ehLote = (v: unknown): v is Lote => objeto(v) && idValido(v.id) && idValido(v.medicamento_id) && typeof v.numero_lote === 'string' && (v.data_validade === null || dataValida(v.data_validade)) && inteiro(v.quantidade)
export async function listarLotesItem(token: string, itemId: number, pagina: number, signal: AbortSignal) {
  const dados = await requisitar(token, `/estoque/itens/${itemId}/lotes?${parametrosPagina(pagina)}`, { signal })
  return paginaDe(dados, (v): v is Lote => ehLote(v) && v.medicamento_id === itemId)
}
export function criarLote(token: string, itemId: number, numero: string, validade: string | null) {
  return requisitar(token, `/estoque/itens/${itemId}/lotes`, { method: 'POST', dados: { numero_lote: numero.trim().normalize('NFC'), data_validade: validade }, esperados: [201], mensagens: { 409: 'Esse lote já existe ou o vínculo com o item mudou. Confira a lista.', 422: 'Confira o lote e a validade. Medicamentos exigem uma data futura; materiais podem não ter validade.' } })
}
export type Movimentacao = {
  id: number; lote_id: number; medicamento_id: number; usuario_id: number; chave_operacao: string
  tipo_movimentacao: 'entrada' | 'saida'; quantidade: number; descricao: string | null; data_movimentacao: string
  local_destino_id: number | null; local_destino: string | null; aviso?: string | null
  estorno_de_id?: number | null
  estorno_id?: number | null
}
export const ehMovimentacao = (v: unknown): v is Movimentacao => objeto(v) && idValido(v.id) && idValido(v.lote_id) && idValido(v.medicamento_id) && idValido(v.usuario_id) && typeof v.chave_operacao === 'string' &&
  (v.tipo_movimentacao === 'entrada' || v.tipo_movimentacao === 'saida') && inteiro(v.quantidade) && v.quantidade > 0 && textoOuNulo(v.descricao) && typeof v.data_movimentacao === 'string' && v.data_movimentacao.endsWith('Z') && Number.isFinite(Date.parse(v.data_movimentacao)) &&
  (v.local_destino_id === null || idValido(v.local_destino_id)) && textoOuNulo(v.local_destino) && (v.aviso === undefined || textoOuNulo(v.aviso))
  && idOpcional(v.estorno_de_id) && idOpcional(v.estorno_id)
export type OperacaoEstoque = { chave_operacao: string; quantidade: number; descricao: string; local_destino_id?: number }
export async function movimentar(token: string, loteId: number, tipo: 'entrada' | 'saida', dados: OperacaoEstoque): Promise<Movimentacao> {
  if (!idValido(loteId) || !Number.isInteger(dados.quantidade) || dados.quantidade < 1 || dados.quantidade > 1_000_000 || (tipo === 'saida' && !idValido(dados.local_destino_id))) throw new ErroApi('Confira a quantidade e o destino.')
  const resposta = await requisitar(token, `/estoque/lotes/${loteId}/${tipo === 'entrada' ? 'entradas' : 'saidas'}`, { method: 'POST', dados: { chave_operacao: dados.chave_operacao, quantidade: dados.quantidade, descricao: dados.descricao, ...(tipo === 'saida' ? { local_destino_id: dados.local_destino_id } : {}) }, esperados: [200, 201], mensagens: { 409: 'Movimentação bloqueada. Confira saldo, validade, destino e eventual uso anterior da operação.', 422: 'Informe de 1 a 1.000.000 de unidades, uma descrição de até 500 caracteres e um destino ativo para a saída.' } })
  if (!ehMovimentacao(resposta) || resposta.chave_operacao !== dados.chave_operacao || resposta.lote_id !== loteId || resposta.tipo_movimentacao !== tipo || resposta.quantidade !== dados.quantidade || resposta.descricao !== dados.descricao || resposta.local_destino_id !== (tipo === 'saida' ? dados.local_destino_id : null)) throw new ErroApi('Resposta da movimentação não confirmada. Reenvie a mesma operação para conferir.', 0, true)
  return resposta
}
export async function estornar(
  token: string, original: Movimentacao, chaveOperacao: string, motivo: string,
): Promise<Movimentacao> {
  const resposta = await requisitar(token, '/estoque/movimentacoes/' + original.id + '/estorno', {
    method: 'POST',
    dados: { chave_operacao: chaveOperacao, motivo },
    esperados: [200, 201],
    mensagens: {
      404: 'Movimentação não encontrada.',
      409: 'Estorno bloqueado. Atualize o histórico e confira o saldo e os registros do lote.',
      422: 'Informe um motivo válido de até 500 caracteres.',
    },
  })
  const tipoInverso = original.tipo_movimentacao === 'entrada' ? 'saida' : 'entrada'
  if (!ehMovimentacao(resposta) || resposta.id === original.id || resposta.estorno_de_id !== original.id
      || resposta.chave_operacao !== chaveOperacao || resposta.tipo_movimentacao !== tipoInverso
      || resposta.lote_id !== original.lote_id || resposta.medicamento_id !== original.medicamento_id
      || resposta.quantidade !== original.quantidade || resposta.descricao !== motivo
      || resposta.local_destino_id !== null) {
    throw new ErroApi('Resposta do estorno não confirmada. Reenvie a mesma operação para conferir.', 0, true)
  }
  return resposta
}

export async function historico(token: string, loteId: number, antes: number | null, signal: AbortSignal): Promise<{ itens: Movimentacao[]; proximo_antes_id: number | null }> {
  const p = new URLSearchParams({ limite: '10' }); if (antes) p.set('antes_id', String(antes))
  const d = await requisitar(token, `/estoque/lotes/${loteId}/movimentacoes?${p}`, { signal })
  if (!objeto(d) || !Array.isArray(d.itens) || d.itens.length > 10 || !d.itens.every(v => ehMovimentacao(v) && v.lote_id === loteId) || !(d.proximo_antes_id === null || idValido(d.proximo_antes_id))) throw new ErroApi('Histórico inesperado.')
  return { itens: d.itens as Movimentacao[], proximo_antes_id: d.proximo_antes_id }
}
export type ItemResumo = { id: number; nome: string; grupo: Grupo; categoria_id: number | null; dosagem: number | null; unidade_dosagem: string | null; unidade_controle: string | null; quantidade_total: number; quantidade_vencida: number; quantidade_nao_vencida: number; quantidade_vence_hoje: number }
export async function resumo(token: string, grupo: Grupo, apos: number | null, signal: AbortSignal): Promise<{ data_referencia: string; itens: ItemResumo[]; proximo_apos_id: number | null }> {
  const p = new URLSearchParams({ limite: '10', grupo }); if (apos) p.set('apos_id', String(apos))
  const d = await requisitar(token, `/estoque/resumo?${p}`, { signal })
  if (!objeto(d) || !dataValida(d.data_referencia) || !Array.isArray(d.itens) || d.itens.length > 10 || !(d.proximo_apos_id === null || idValido(d.proximo_apos_id)) || !d.itens.every(v => objeto(v) && idValido(v.id) && v.grupo === grupo && typeof v.nome === 'string' && (v.categoria_id === null || idValido(v.categoria_id)) && (v.dosagem === null || (typeof v.dosagem === 'number' && Number.isFinite(v.dosagem))) && textoOuNulo(v.unidade_dosagem) && textoOuNulo(v.unidade_controle) && inteiro(v.quantidade_total) && inteiro(v.quantidade_vencida) && inteiro(v.quantidade_nao_vencida) && inteiro(v.quantidade_vence_hoje) && v.quantidade_total === v.quantidade_vencida + v.quantidade_nao_vencida && v.quantidade_vence_hoje <= v.quantidade_nao_vencida)) throw new ErroApi('Resumo inesperado.')
  return { data_referencia: d.data_referencia, itens: d.itens as ItemResumo[], proximo_apos_id: d.proximo_apos_id }
}
