export type Demonstracao = { email: string; senha: string }

export async function obterDemonstracao(signal: AbortSignal): Promise<Demonstracao | null> {
  const resposta = await fetch('/api/apresentacao', {
    signal, credentials: 'omit', cache: 'no-store', redirect: 'error',
  })
  if (!resposta.ok) throw new Error('Demonstração indisponível.')
  const dados: unknown = await resposta.json()
  if (typeof dados !== 'object' || dados === null || !('demonstracao' in dados)) {
    throw new Error('Apresentação inesperada.')
  }
  if (dados.demonstracao === false) return null
  if (dados.demonstracao !== true || !('email' in dados) || typeof dados.email !== 'string'
    || !('senha' in dados) || typeof dados.senha !== 'string' || !dados.email || !dados.senha) {
    throw new Error('Apresentação inesperada.')
  }
  return { email: dados.email, senha: dados.senha }
}
