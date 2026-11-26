import { idValido, objeto, paginaDe, parametrosPagina, requisitar } from './api'
export type Perfil = '' | 'farmaceutico' | 'enfermagem' | 'consulta'
export type UsuarioAdministracao = { id: number; nome: string; email: string; funcao: string; ativo: boolean; admin: boolean }
export const nomesPerfis: Record<string, string> = { '': 'Sem perfil', farmaceutico: 'Farmacêutico', enfermagem: 'Enfermagem', consulta: 'Consulta' }
const ehUsuario = (v: unknown): v is UsuarioAdministracao => objeto(v) && idValido(v.id) && typeof v.nome === 'string' && typeof v.email === 'string' && typeof v.funcao === 'string' && typeof v.ativo === 'boolean' && typeof v.admin === 'boolean'
export function listarUsuarios(token: string, pagina: number, signal: AbortSignal) {
  return requisitar(token, `/usuarios/?${parametrosPagina(pagina)}`, { signal }).then(d => paginaDe(d, ehUsuario))
}
export function atualizarAcesso(token: string, id: number, funcao: Perfil, ativo: boolean) {
  return requisitar(token, `/usuarios/${id}/acesso`, { method: 'PUT', dados: { funcao, ativo }, mensagens: { 409: 'A conta é administrativa ou mudou durante a operação. Atualize a lista.', 422: 'Escolha um perfil antes de liberar o acesso.' } })
}
