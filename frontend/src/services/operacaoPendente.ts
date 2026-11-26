import { ErroApi, idValido, objeto } from './api'
import type { OperacaoEstoque } from './estoque'
export type Pendente = { tipo: 'entrada' | 'saida'; loteId: number; itemNome: string; loteNumero: string; dados: OperacaoEstoque }
const chave = (usuarioId: number) => `estoque.operacao-pendente.${usuarioId}`
export function lerPendente(usuarioId: number): Pendente | null {
  const texto = window.sessionStorage.getItem(chave(usuarioId))
  if (!texto) return null
  let v: unknown
  try { v = JSON.parse(texto) }
  catch { throw new ErroApi('Não foi possível recuperar a tentativa salva. Confira o histórico antes de limpar os dados desta aba.') }
  if (!objeto(v) || (v.tipo !== 'entrada' && v.tipo !== 'saida') || !idValido(v.loteId) || typeof v.itemNome !== 'string' || typeof v.loteNumero !== 'string' || !objeto(v.dados) || typeof v.dados.chave_operacao !== 'string' || !/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(v.dados.chave_operacao) || typeof v.dados.quantidade !== 'number' || !Number.isInteger(v.dados.quantidade) || v.dados.quantidade < 1 || v.dados.quantidade > 1_000_000 || typeof v.dados.descricao !== 'string' || Array.from(v.dados.descricao).length > 500 || (v.tipo === 'saida' && !idValido(v.dados.local_destino_id))) throw new ErroApi('Não foi possível recuperar a operação pendente. Confira o histórico antes de limpar os dados desta aba.')
  return v as Pendente
}
// Não armazena token, senha ou identidade do paciente. A tentativa é isolada por usuário e aba.
export function guardarPendente(usuarioId: number, operacao: Pendente) {
  try { window.sessionStorage.setItem(chave(usuarioId), JSON.stringify(operacao)) }
  catch { throw new ErroApi('Não foi possível guardar a tentativa nesta aba. Libere o armazenamento do navegador antes de movimentar.') }
}
export function removerPendente(usuarioId: number) { window.sessionStorage.removeItem(chave(usuarioId)) }
