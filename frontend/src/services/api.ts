import { SessaoRecusada } from './auth'

export class ErroApi extends Error {
  readonly status: number
  readonly resultadoIncerto: boolean
  constructor(mensagem: string, status = 0, resultadoIncerto = false) {
    super(mensagem)
    this.status = status
    this.resultadoIncerto = resultadoIncerto
  }
}

export const objeto = (v: unknown): v is Record<string, unknown> =>
  typeof v === 'object' && v !== null
export const idValido = (v: unknown): v is number =>
  typeof v === 'number' && Number.isInteger(v) && v > 0 && v <= 2_147_483_647
export const inteiro = (v: unknown): v is number =>
  typeof v === 'number' && Number.isSafeInteger(v) && v >= 0
export const textoOuNulo = (v: unknown): v is string | null => v === null || typeof v === 'string'
export const dataValida = (v: unknown): v is string => {
  if (typeof v !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(v)) return false
  const data = new Date(`${v}T00:00:00Z`)
  return Number.isFinite(data.getTime()) && data.toISOString().slice(0, 10) === v
}

type Opcoes = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  dados?: unknown
  signal?: AbortSignal
  esperados?: number[]
  mensagens?: Record<number, string>
}

export async function requisitar(token: string, caminho: string, opcoes: Opcoes = {}): Promise<unknown> {
  const { method = 'GET', dados, signal, mensagens = {} } = opcoes
  const escrita = method !== 'GET'
  const controlador = new AbortController()
  const prazo = window.setTimeout(() => controlador.abort(), 15000)
  try {
    const resposta = await fetch(`/api${caminho}`, {
      method,
      headers: { Authorization: `Bearer ${token}`, ...(dados !== undefined ? { 'Content-Type': 'application/json' } : {}) },
      body: dados !== undefined ? JSON.stringify(dados) : undefined,
      signal: signal ? AbortSignal.any([signal, controlador.signal]) : controlador.signal,
      credentials: 'omit', cache: 'no-store', redirect: 'error',
    })
    if (resposta.status === 401) throw new SessaoRecusada('Sua sessão expirou. Entre novamente.')
    if (!(opcoes.esperados ?? [200]).includes(resposta.status)) {
      const padrao: Record<number, string> = {
        403: 'Você não tem permissão para esta operação.',
        404: 'Registro não encontrado. Atualize a consulta.',
        409: 'O cadastro possui vínculos, já existe ou foi alterado. Atualize a consulta.',
        422: 'Confira os campos informados e os cadastros selecionados.',
        429: 'Muitas tentativas. Aguarde antes de tentar novamente.',
      }
      const referencia = resposta.headers.get('x-request-id')
      const atendimento = referencia && /^[a-zA-Z0-9-]{1,64}$/.test(referencia)
        ? ` Código de atendimento: ${referencia}.` : ''
      throw new ErroApi(
        mensagens[resposta.status] ?? padrao[resposta.status] ??
          `${escrita ? 'Não foi possível confirmar a operação. Confira os registros antes de repetir.' : 'Não foi possível consultar os dados. Tente novamente.'}${atendimento}`,
        resposta.status,
        escrita && resposta.status >= 500,
      )
    }
    if (resposta.status === 204) return null
    return await resposta.json()
  } catch (erro) {
    if (erro instanceof SessaoRecusada || erro instanceof ErroApi) throw erro
    throw new ErroApi(
      escrita ? 'Resposta não confirmada. Confira os registros antes de repetir.' : 'Não foi possível consultar os dados. Verifique a conexão.',
      0, escrita,
    )
  } finally { window.clearTimeout(prazo) }
}

export const TAMANHO = 10
export type Pagina<T> = { itens: T[]; temProxima: boolean }
export function paginaDe<T>(dados: unknown, validar: (v: unknown) => v is T): Pagina<T> {
  if (!Array.isArray(dados) || dados.length > TAMANHO + 1 || !dados.every(validar)) {
    throw new ErroApi('O servidor retornou dados inesperados.')
  }
  return { itens: dados.slice(0, TAMANHO), temProxima: dados.length > TAMANHO }
}
export function parametrosPagina(pagina: number) {
  if (!inteiro(pagina) || !Number.isSafeInteger(pagina * TAMANHO)) throw new ErroApi('Página inválida.')
  return new URLSearchParams({ inicio: String(pagina * TAMANHO), limite: String(TAMANHO + 1) })
}
