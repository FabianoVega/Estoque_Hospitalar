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
export class ErroCadastro extends Error {}

type DadosCadastro = {
  nome: string
  email: string
  senha: string
}

export async function criarConta(dados: DadosCadastro): Promise<void> {
  const controlador = new AbortController()
  const temporizador = window.setTimeout(() => controlador.abort(), 15000)

  try {
    const resposta = await fetch('/api/auth/criar_conta', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      signal: controlador.signal,
      body: JSON.stringify({
        nome: dados.nome.trim(),
        email: dados.email.trim(),
        senha: dados.senha,
      }),
    })

    if (resposta.status === 201) {
      return
    }

    const mensagens: Record<number, string> = {
      409: 'Já existe uma conta com esse e-mail. Tente entrar.',
      422: 'Confira o nome, o e-mail e as regras da senha.',
      429: 'Muitas tentativas. Aguarde antes de tentar novamente.',
    }

    throw new ErroCadastro(
      mensagens[resposta.status] ??
        'Não foi possível confirmar o cadastro. Tente entrar antes de cadastrar novamente.',
    )
  } catch (erro) {
    if (erro instanceof ErroCadastro) {
      throw erro
    }

    throw new ErroCadastro(
      controlador.signal.aborted
        ? 'O servidor demorou para responder. O cadastro pode ter sido concluído; tente entrar antes de repetir.'
        : 'Não foi possível confirmar o cadastro. Verifique a conexão e tente entrar antes de repetir.',
    )
  } finally {
    window.clearTimeout(temporizador)
  }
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
