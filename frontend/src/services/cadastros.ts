import { ErroApi, idValido, objeto, paginaDe, parametrosPagina, requisitar, TAMANHO } from './api'
export type Grupo = 'medicamento' | 'material'
export type Cadastro = { id: number; nome: string; ativo: boolean; grupo?: Grupo }
export type TipoCadastro = 'categorias' | 'locais-destino'
export const ehCadastro = (v: unknown): v is Cadastro => objeto(v) && idValido(v.id) && typeof v.nome === 'string' && typeof v.ativo === 'boolean' && (v.grupo === undefined || v.grupo === 'material' || v.grupo === 'medicamento')
export function listarCadastros(token: string, tipo: TipoCadastro, pagina: number, inativos: boolean, signal: AbortSignal, grupo?: Grupo) {
  const p = parametrosPagina(pagina)
  if (inativos) p.set('incluir_inativos', 'true')
  if (grupo) p.set('grupo', grupo)
  return requisitar(token, `/cadastros/${tipo}?${p}`, { signal }).then(d => paginaDe(d, ehCadastro))
}
// Percorre páginas somente quando um seletor precisa de todas as opções ativas.
export async function opcoesCadastros(token: string, tipo: TipoCadastro, signal: AbortSignal, grupo?: Grupo): Promise<Cadastro[]> {
  const itens: Cadastro[] = []
  for (let inicio = 0; ; inicio += 100) {
    const p = new URLSearchParams({ inicio: String(inicio), limite: '100' })
    if (grupo) p.set('grupo', grupo)
    const dados = await requisitar(token, `/cadastros/${tipo}?${p}`, { signal })
    if (!Array.isArray(dados) || dados.length > 100 || !dados.every(ehCadastro) || dados.some(v => !v.ativo || (grupo && v.grupo !== grupo))) throw new ErroApi('Lista de opções inesperada.')
    itens.push(...dados)
    if (dados.length < 100) return itens
    if (inicio >= TAMANHO * 1000) throw new ErroApi('Há muitas opções. Refine o cadastro antes de continuar.')
  }
}
export function salvarCadastro(token: string, tipo: TipoCadastro, dados: { nome: string; grupo?: Grupo }) {
  return requisitar(token, `/cadastros/${tipo}`, { method: 'POST', dados: { nome: dados.nome.trim().normalize('NFC'), ...(tipo === 'categorias' ? { grupo: dados.grupo } : {}) }, esperados: [201], mensagens: { 409: 'Já existe um cadastro com esse nome. Confira também os inativos.' } })
}
export function mudarAtivo(token: string, tipo: TipoCadastro, id: number, ativo: boolean) {
  return requisitar(token, `/cadastros/${tipo}/${id}/ativo`, { method: 'PATCH', dados: { ativo } })
}
