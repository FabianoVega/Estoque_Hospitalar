import { SessaoRecusada } from './auth'

export const TAMANHO_PAGINA = 10

export type Medicamento = {
  id: number
  nome: string
  descricao: string | null
  dosagem: number
  unidade_dosagem: string
  possui_lotes: boolean
  possui_movimentacoes: boolean
}

export type PaginaMedicamentos = {
  itens: Medicamento[]
  temProxima: boolean
}

function ehMedicamento(valor: unknown): valor is Medicamento {
  if (typeof valor !== 'object' || valor === null) {
    return false
  }

  return (
    'id' in valor &&
    typeof valor.id === 'number' &&
    Number.isSafeInteger(valor.id) &&
    valor.id > 0 &&
    'nome' in valor &&
    typeof valor.nome === 'string' &&
    'descricao' in valor &&
    (valor.descricao === null || typeof valor.descricao === 'string') &&
    'dosagem' in valor &&
    typeof valor.dosagem === 'number' &&
    Number.isFinite(valor.dosagem) &&
    'unidade_dosagem' in valor &&
    typeof valor.unidade_dosagem === 'string' &&
    'possui_lotes' in valor &&
    typeof valor.possui_lotes === 'boolean' &&
    'possui_movimentacoes' in valor &&
    typeof valor.possui_movimentacoes === 'boolean'
  )
}

export async function listarMedicamentos(
  token: string,
  nome: string,
  pagina: number,
  signal: AbortSignal,
): Promise<PaginaMedicamentos> {
  const parametros = new URLSearchParams({
    limite: String(TAMANHO_PAGINA + 1),
    inicio: String(pagina * TAMANHO_PAGINA),
  })

  if (nome.trim()) {
    parametros.set('nome', nome.trim())
  }

  const resposta = await fetch(`/api/estoque/medicamentos?${parametros}`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
    credentials: 'omit',
    cache: 'no-store',
    redirect: 'error',
    signal,
  })

  if (resposta.status === 401 || resposta.status === 403) {
    throw new SessaoRecusada('A sessão não foi aceita.')
  }

  if (!resposta.ok) {
    throw new Error('Não foi possível consultar os medicamentos.')
  }

  const dados: unknown = await resposta.json()

  if (
    !Array.isArray(dados) ||
    !dados.every(ehMedicamento) ||
    dados.length > TAMANHO_PAGINA + 1
  ) {
    throw new Error('A API retornou uma lista inesperada.')
  }

  return {
    itens: dados.slice(0, TAMANHO_PAGINA),
    temProxima: dados.length > TAMANHO_PAGINA,
  }
}
export type DadosMedicamento = Pick<
  Medicamento,
  'nome' | 'descricao' | 'dosagem' | 'unidade_dosagem'
>

export class ErroMedicamento extends Error {
  readonly resultadoIncerto: boolean

  constructor(mensagem: string, resultadoIncerto = false) {
    super(mensagem)
    this.resultadoIncerto = resultadoIncerto
  }
}

async function alterarMedicamento(
  token: string,
  metodo: 'POST' | 'PUT' | 'DELETE',
  caminho: string,
  dados?: DadosMedicamento,
): Promise<void> {
  const controlador = new AbortController()
  const temporizador = window.setTimeout(() => controlador.abort(), 15000)

  try {
    const resposta = await fetch(`/api${caminho}`, {
      method: metodo,
      headers: {
        Authorization: `Bearer ${token}`,
        ...(dados ? { 'Content-Type': 'application/json' } : {}),
      },
      body: dados
        ? JSON.stringify({
            nome: dados.nome,
            descricao: dados.descricao,
            dosagem: dados.dosagem,
            unidade_dosagem: dados.unidade_dosagem,
          })
        : undefined,
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal: controlador.signal,
    })

    const statusEsperado =
      metodo === 'POST' ? 201 : metodo === 'PUT' ? 200 : 204

    if (resposta.status === statusEsperado) return

    if (resposta.status === 401) {
      throw new SessaoRecusada('A sessão não foi aceita.')
    }

    const conflitos = {
      POST: 'Conflito no cadastro. Confira se esse nome e dosagem já existem.',
      PUT: 'Não foi possível editar: pode haver movimentações, duplicidade ou alteração no cadastro. Após entrada ou saída, a edição fica bloqueada. Com apenas lotes, altere somente a descrição.',
      DELETE: 'Não foi possível excluir: existem vínculos ou o cadastro mudou. Atualize a lista.',
    }

    const mensagens: Record<number, string> = {
      403: 'Você não tem permissão para essa operação.',
      404: 'Medicamento não encontrado. Atualize a lista.',
      409: conflitos[metodo],
      422: 'Confira o nome, a dosagem e a unidade informados.',
      429: 'Muitas tentativas. Aguarde antes de tentar novamente.',
    }

    const mensagem = mensagens[resposta.status]
    if (mensagem) throw new ErroMedicamento(mensagem)

    throw new ErroMedicamento(
      'Não foi possível confirmar a operação. Confira a lista antes de repetir.',
      true,
    )
  } catch (erro) {
    if (erro instanceof SessaoRecusada || erro instanceof ErroMedicamento) {
      throw erro
    }

    throw new ErroMedicamento(
      'Não foi possível confirmar a operação. Confira a lista antes de repetir.',
      true,
    )
  } finally {
    window.clearTimeout(temporizador)
  }
}

export function cadastrarMedicamento(
  token: string,
  dados: DadosMedicamento,
) {
  return alterarMedicamento(token, 'POST', '/estoque/adicionar_medicamento', dados)
}

export function editarMedicamento(
  token: string,
  id: number,
  dados: DadosMedicamento,
) {
  return alterarMedicamento(token, 'PUT', `/estoque/medicamentos/${id}`, dados)
}

export function excluirMedicamento(token: string, id: number) {
  return alterarMedicamento(token, 'DELETE', `/estoque/medicamentos/${id}`)
}