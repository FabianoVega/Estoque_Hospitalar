import { ErroApi, idValido, objeto, paginaDe, parametrosPagina, requisitar, textoOuNulo } from './api'
import type { Grupo } from './cadastros'
export type Item = {
  id: number; nome: string; descricao: string | null; grupo: Grupo; categoria_id: number | null
  dosagem: number | null; unidade_dosagem: string | null; unidade_controle: string | null; especificacao: string | null
  possui_lotes: boolean; possui_movimentacoes: boolean
}
export type ReferenciaItem = Pick<Item,
  'id' | 'nome' | 'grupo' | 'dosagem' | 'unidade_dosagem' | 'unidade_controle' | 'especificacao'
>
export const ehItem = (v: unknown): v is Item => objeto(v) && idValido(v.id) && typeof v.nome === 'string' && textoOuNulo(v.descricao) &&
  (v.categoria_id === null || idValido(v.categoria_id)) && typeof v.possui_lotes === 'boolean' && typeof v.possui_movimentacoes === 'boolean' &&
  textoOuNulo(v.especificacao) && textoOuNulo(v.unidade_controle) && textoOuNulo(v.unidade_dosagem) &&
  ((v.grupo === 'medicamento' && typeof v.dosagem === 'number' && Number.isFinite(v.dosagem) && v.dosagem > 0 && typeof v.unidade_dosagem === 'string') ||
   (v.grupo === 'material' && v.dosagem === null && idValido(v.categoria_id) && typeof v.unidade_controle === 'string'))
export function listarItens(token: string, filtro: { grupo?: Grupo; nome: string; categoria?: number; pagina: number }, signal: AbortSignal) {
  const p = parametrosPagina(filtro.pagina)
  if (filtro.grupo) p.set('grupo', filtro.grupo)
  if (filtro.nome.trim()) p.set('nome', filtro.nome.trim())
  if (filtro.categoria) p.set('categoria_id', String(filtro.categoria))
  return requisitar(token, `/estoque/itens?${p}`, { signal }).then(d => paginaDe(d, ehItem))
}
export function rotuloItem(item: ReferenciaItem) {
  return item.grupo === 'medicamento' ? `${item.nome} — ${String(item.dosagem).replace('.', ',')} ${item.unidade_dosagem}` : `${item.nome}${item.especificacao ? ` — ${item.especificacao}` : ''} (${item.unidade_controle})`
}
export function salvarItem(token: string, grupo: Grupo, dados: Record<string, unknown>, id?: number) {
  const caminho = id ? `/estoque/${grupo === 'material' ? 'materiais' : 'medicamentos'}/${id}` : grupo === 'material' ? '/estoque/materiais' : '/estoque/adicionar_medicamento'
  return requisitar(token, caminho, { method: id ? 'PUT' : 'POST', dados, esperados: [id ? 200 : 201], mensagens: { 409: 'Não foi possível salvar: há duplicidade, vínculos ou alteração concorrente. Atualize a lista.', 422: 'Confira os campos. A categoria deve estar ativa e pertencer ao grupo do item.' } })
}
export function excluirItem(token: string, item: Item) {
  if (item.possui_lotes || item.possui_movimentacoes) throw new ErroApi('Item com vínculos não pode ser excluído.')
  return requisitar(token, `/estoque/${item.grupo === 'material' ? 'materiais' : 'medicamentos'}/${item.id}`, { method: 'DELETE', esperados: [204] })
}
