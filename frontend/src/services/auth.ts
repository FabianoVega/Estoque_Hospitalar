export class ErroLogin extends Error {}
export class AvisoAcesso extends ErroLogin {}
export async function fazerLogin(
  email: string,
  senha: string,
): Promise<string> {
  const controlador = new AbortController()
  const temporizador = window.setTimeout(() => controlador.abort(), 15000)

  try {
    const resposta = await fetch('/api/auth/login', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal: controlador.signal,
      body: JSON.stringify({
        email: email.trim(),
        senha,
      }),
    })
    if (resposta.status === 403) {
      const dados: unknown = await resposta.json().catch(() => null)

      if (
        typeof dados === 'object' &&
        dados !== null &&
        'detail' in dados &&
        typeof dados.detail === 'object' &&
        dados.detail !== null &&
        'codigo' in dados.detail &&
        dados.detail.codigo === 'ACESSO_NAO_LIBERADO'
      ) {
        throw new AvisoAcesso(
          'Acesso não liberado. Aguarde a liberação de um administrador.',
        )
      }
    }
    if (!resposta.ok) {
      const mensagens: Record<number, string> = {
        401: 'E-mail ou senha inválidos.',
        422: 'Confira o formato do e-mail e os dados da senha.',
        429: 'Muitas tentativas. Aguarde antes de tentar novamente.',
      }

      throw new ErroLogin(
        mensagens[resposta.status] ??
          'Não foi possível entrar. O serviço pode estar indisponível.',
      )
    }

    const dados: unknown = await resposta.json()

    if (
      typeof dados !== 'object' ||
      dados === null ||
      !('access_token' in dados) ||
      typeof dados.access_token !== 'string' ||
      dados.access_token.trim() === '' ||
      !('token_type' in dados) ||
      dados.token_type !== 'bearer'
    ) {
      throw new ErroLogin('O servidor retornou uma resposta inesperada.')
    }

    return dados.access_token
  } catch (erro) {
    if (erro instanceof ErroLogin) {
      throw erro
    }

    throw new ErroLogin(
      controlador.signal.aborted
        ? 'O servidor demorou para responder. Tente novamente.'
        : 'Não foi possível concluir o login. Verifique a conexão e o servidor.',
    )
  } finally {
    window.clearTimeout(temporizador)
  }
}
export class ErroCadastro extends Error {
  readonly codigo?: string
  constructor(mensagem: string, codigo?: string) {
    super(mensagem)
    this.codigo = codigo
  }
}

type DadosCadastro = {
  nome: string
  email: string
  senha: string
  comprovante_email?: string
}

async function requisicaoCadastro(caminho: string, dados?: unknown, signal?: AbortSignal) {
  const controlador = new AbortController()
  const temporizador = window.setTimeout(() => controlador.abort(), 15000)
  try {
    return await fetch(`/api/auth${caminho}`, {
      method: dados === undefined ? 'GET' : 'POST',
      headers: dados === undefined ? undefined : { 'Content-Type': 'application/json' },
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal: signal ? AbortSignal.any([signal, controlador.signal]) : controlador.signal,
      body: dados === undefined ? undefined : JSON.stringify(dados),
    })
  } catch {
    throw new ErroCadastro('A conexão falhou. Tente novamente.', 'RESPOSTA_INCERTA')
  } finally {
    window.clearTimeout(temporizador)
  }
}

async function codigoErroCadastro(resposta: Response): Promise<string | undefined> {
  const dados = await resposta.json().catch(() => null)
  return typeof dados?.detail?.codigo === 'string' ? dados.detail.codigo : undefined
}

const mensagemLimite = 'Muitas tentativas. Aguarde antes de tentar novamente.'

export async function obterConfiguracaoCadastro(signal: AbortSignal): Promise<boolean> {
  const resposta = await requisicaoCadastro('/cadastro/configuracao', undefined, signal)
  const dados = await resposta.json().catch(() => null)
  if (!resposta.ok || typeof dados?.confirmacao_email !== 'boolean') {
    throw new ErroCadastro('Não foi possível carregar o cadastro. Tente novamente.')
  }
  return dados.confirmacao_email
}

export async function solicitarCodigoCadastro(email: string, desafio?: string) {
  const resposta = await requisicaoCadastro('/cadastro/enviar_codigo', { email: email.trim(), desafio })
  if (resposta.status !== 202) {
    throw new ErroCadastro(resposta.status === 429 ? mensagemLimite
      : resposta.status === 422 ? 'Confira o endereço de e-mail.'
      : 'Não foi possível solicitar o código. Tente novamente.')
  }
  const dados = await resposta.json().catch(() => null)
  if (typeof dados?.desafio !== 'string' || !/^[A-Za-z0-9_-]{32}$/.test(dados.desafio) ||
      !Number.isInteger(dados?.reenviar_em_segundos) ||
      dados.reenviar_em_segundos < 1 || dados.reenviar_em_segundos > 900) {
    throw new ErroCadastro('O servidor retornou uma resposta inesperada.')
  }
  return { desafio: dados.desafio as string, reenviarEm: dados.reenviar_em_segundos as number }
}

export async function confirmarEmailCadastro(email: string, desafio: string, codigo: string): Promise<string> {
  const resposta = await requisicaoCadastro('/cadastro/confirmar_email', { email: email.trim(), desafio, codigo })
  if (!resposta.ok) {
    throw new ErroCadastro(resposta.status === 429 ? mensagemLimite
      : resposta.status === 422 ? 'Código inválido ou vencido. Confira os números ou solicite outro.'
      : 'Não foi possível confirmar o e-mail. Tente novamente.')
  }
  const dados = await resposta.json().catch(() => null)
  if (typeof dados?.comprovante_email !== 'string' || !/^[A-Za-z0-9_-]{43}$/.test(dados.comprovante_email)) {
    throw new ErroCadastro('O servidor retornou uma resposta inesperada.')
  }
  return dados.comprovante_email
}

export async function criarConta(dados: DadosCadastro): Promise<void> {
  let resposta: Response
  try {
    resposta = await requisicaoCadastro('/criar_conta', {
      ...dados, nome: dados.nome.trim(), email: dados.email.trim(),
    })
  } catch {
    throw new ErroCadastro('O cadastro pode ter sido concluído. Tente entrar antes de repetir.', 'RESPOSTA_INCERTA')
  }
  if (resposta.status === 201) return
  const codigo = await codigoErroCadastro(resposta)
  if (codigo === 'CONFIRMACAO_EMAIL_NECESSARIA') {
    throw new ErroCadastro('Solicite um novo código para confirmar o e-mail.', codigo)
  }
  const mensagens: Record<number, string> = {
    409: 'Já existe uma conta com esse e-mail. Tente entrar.',
    422: 'Confira o nome, o e-mail e as regras da senha.',
    429: mensagemLimite,
  }
  throw new ErroCadastro(
    mensagens[resposta.status] ??
      'Não foi possível confirmar o cadastro. Tente entrar antes de cadastrar novamente.',
  )
}

export type UsuarioAtual = {
  id: number
  nome: string
  funcao: string
  admin: boolean
}

export class SessaoRecusada extends Error {}

export async function obterUsuarioAtual(
  token: string,
  signal: AbortSignal,
): Promise<UsuarioAtual> {
  const resposta = await fetch('/api/auth/me', {
    method: 'GET',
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
    throw new Error('Não foi possível consultar o perfil.')
  }

  const dados: unknown = await resposta.json()

  if (
    typeof dados !== 'object' ||
    dados === null ||
    !('id' in dados) ||
    typeof dados.id !== 'number' ||
    !Number.isSafeInteger(dados.id) ||
    dados.id <= 0 ||
    !('nome' in dados) ||
    typeof dados.nome !== 'string' ||
    dados.nome.trim() === '' ||
    !('funcao' in dados) ||
    typeof dados.funcao !== 'string' ||
    !('admin' in dados) ||
    typeof dados.admin !== 'boolean'
  ) {
    throw new Error('O servidor retornou um perfil inesperado.')
  }

  return {
    id: dados.id,
    nome: dados.nome,
    funcao: dados.funcao,
    admin: dados.admin,
  }
}
