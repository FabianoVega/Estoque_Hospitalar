import { SessaoRecusada } from './auth'

import { TAMANHO_PAGINA } from './medicamentos'

export type Lote = {
  id: number
  medicamento_id: number
  numero_lote: string
  data_validade: string
  quantidade: number
}

export type PaginaLotes = {
  itens: Lote[]
  temProxima: boolean
}

export class ErroLotes extends Error {}

function ehLote(valor: unknown, medicamentoId: number): valor is Lote {
  if (typeof valor !== 'object' || valor === null) return false

  return (
    'id' in valor &&
    typeof valor.id === 'number' &&
    Number.isSafeInteger(valor.id) &&
    valor.id > 0 &&
    'medicamento_id' in valor &&
    valor.medicamento_id === medicamentoId &&
    'numero_lote' in valor &&
    typeof valor.numero_lote === 'string' &&
    'data_validade' in valor &&
    typeof valor.data_validade === 'string' &&
    /^\d{4}-\d{2}-\d{2}$/.test(valor.data_validade) &&
    'quantidade' in valor &&
    typeof valor.quantidade === 'number' &&
    Number.isSafeInteger(valor.quantidade) &&
    valor.quantidade >= 0
  )
}

export async function listarLotes(
  token: string,
  medicamentoId: number,
  pagina: number,
  signal: AbortSignal,
): Promise<PaginaLotes> {
  const inicio = pagina * TAMANHO_PAGINA

  if (
    !Number.isSafeInteger(medicamentoId) || medicamentoId < 1 ||
    !Number.isSafeInteger(pagina) || pagina < 0 ||
    !Number.isSafeInteger(inicio)
  ) {
    throw new ErroLotes('Medicamento ou página inválida.')
  }

  const limite = TAMANHO_PAGINA + 1
  const parametros = new URLSearchParams({
    limite: String(limite),
    inicio: String(inicio),
  })

  const resposta = await fetch(
    `/api/estoque/medicamentos/${medicamentoId}/lotes?${parametros}`,
    {
      headers: { Authorization: `Bearer ${token}` },
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal,
    },
  )

  if (resposta.status === 401 || resposta.status === 403) {
    throw new SessaoRecusada('A sessão não foi aceita.')
  }
  if (resposta.status === 404) {
    throw new ErroLotes('Medicamento não encontrado. Selecione outro.')
  }
  if (!resposta.ok) {
    throw new ErroLotes('Não foi possível consultar os lotes.')
  }

  const dados: unknown = await resposta.json()
  if (
    !Array.isArray(dados) ||
    dados.length > limite ||
    !dados.every((item): item is Lote => ehLote(item, medicamentoId))
  ) {
    throw new ErroLotes('A API retornou uma lista de lotes inesperada.')
  }

  return {
    itens: dados.slice(0, TAMANHO_PAGINA),
    temProxima: dados.length > TAMANHO_PAGINA,
  }
}
export type DadosLote = {
  numero_lote: string
  data_validade: string
}

export class ErroCadastroLote extends ErroLotes {
  readonly resultadoIncerto: boolean

  constructor(mensagem: string, resultadoIncerto = false) {
    super(mensagem)
    this.resultadoIncerto = resultadoIncerto
  }
}

export async function cadastrarLote(
  token: string,
  medicamentoId: number,
  dados: DadosLote,
): Promise<void> {
  const numero = dados.numero_lote.trim()

  if (
    !Number.isSafeInteger(medicamentoId) || medicamentoId < 1 ||
    !numero || Array.from(numero).length > 100 ||
    !/^\d{4}-\d{2}-\d{2}$/.test(dados.data_validade)
  ) {
    throw new ErroCadastroLote(
      'Confira o medicamento, o número do lote e a validade.',
    )
  }

  const controlador = new AbortController()
  const prazo = window.setTimeout(() => controlador.abort(), 15000)

  try {
    const resposta = await fetch(
      `/api/estoque/medicamentos/${medicamentoId}/lotes`,
      {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          numero_lote: numero,
          data_validade: dados.data_validade,
        }),
        credentials: 'omit',
        cache: 'no-store',
        redirect: 'error',
        signal: controlador.signal,
      },
    )

    if (resposta.status === 201) return

    if (resposta.status === 401) {
      throw new SessaoRecusada('A sessão não foi aceita.')
    }

    const mensagens: Record<number, string> = {
      403: 'Somente farmacêuticos podem cadastrar lotes.',
      404: 'Medicamento não encontrado. Selecione outro.',
      409: 'Conflito no cadastro. Confira se esse lote já existe para o medicamento.',
      422: 'Informe um lote de até 100 caracteres e uma validade futura.',
      429: 'Muitas tentativas. Aguarde antes de tentar novamente.',
    }

    if (mensagens[resposta.status]) {
      throw new ErroCadastroLote(mensagens[resposta.status])
    }

    throw new ErroCadastroLote(
      'Não foi possível confirmar o cadastro. Confira a lista antes de repetir.',
      true,
    )
  } catch (erro) {
    if (erro instanceof SessaoRecusada || erro instanceof ErroCadastroLote) {
      throw erro
    }

    throw new ErroCadastroLote(
      'Não foi possível confirmar o cadastro. Confira a lista antes de repetir.',
      true,
    )
  } finally {
    window.clearTimeout(prazo)
  }
}