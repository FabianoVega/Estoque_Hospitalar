const { test, beforeEach, afterEach } = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const ts = require('typescript')

// Executa os serviços reais sem bundler ou dependências adicionais de testes.
let cache, armazenados, chamadas
const fetchOriginal = global.fetch
const windowOriginal = global.window
function carregar(nome) {
  const arquivo = path.resolve(__dirname, '../src', nome)
  if (cache.has(arquivo)) return cache.get(arquivo)
  const modulo = { exports: {} }
  cache.set(arquivo, modulo.exports)
  const codigo = ts.transpileModule(fs.readFileSync(arquivo, 'utf8'), {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2023 },
  }).outputText
  const importar = ref => ref.startsWith('.')
    ? carregar(path.relative(path.resolve(__dirname, '../src'), path.resolve(path.dirname(arquivo), ref + '.ts')))
    : require(ref)
  new Function('require', 'module', 'exports', codigo)(importar, modulo, modulo.exports)
  return modulo.exports
}
function responder(dados, status = 200, headers = {}) {
  global.fetch = async (url, opcoes) => {
    chamadas.push({ url, opcoes })
    return new Response(status === 204 ? null : JSON.stringify(dados), { status, headers })
  }
}
beforeEach(() => {
  cache = new Map(); armazenados = new Map(); chamadas = []
  global.window = { setTimeout, clearTimeout, sessionStorage: {
    getItem: k => armazenados.get(k) ?? null,
    setItem: (k, v) => armazenados.set(k, v),
    removeItem: k => armazenados.delete(k),
  } }
})
afterEach(() => { global.fetch = fetchOriginal; global.window = windowOriginal })
const med = { id: 1, grupo: 'medicamento', nome: 'Paracetamol', dosagem: 500, unidade_dosagem: 'mg', unidade_controle: null, especificacao: null, categoria_id: null, descricao: '', possui_lotes: false, possui_movimentacoes: false }
const material = { ...med, id: 2, grupo: 'material', nome: 'Luva', dosagem: null, unidade_dosagem: null, unidade_controle: 'par', especificacao: 'M', categoria_id: 8 }
const chave = 'cbeea461-0590-4e57-9310-d9e189374b19'
const dados = { chave_operacao: chave, quantidade: 5, descricao: 'Distribuição', local_destino_id: 3 }
const movimento = { id: 7, lote_id: 2, medicamento_id: 1, usuario_id: 4, tipo_movimentacao: 'saida', ...dados, data_movimentacao: '2026-11-24T12:00:00Z', local_destino: 'Enfermaria', aviso: 'Este lote vence hoje.' }

test('lista geral de lotes preserva filtros e rejeita um cursor que repete registros', async () => {
  const { listarLotesEstoque } = carregar('services/estoque.ts')
  const lote = { id: 29, item: material, numero_lote: 'LUV-37%', data_validade: null, quantidade: 0 }
  const filtro = { grupo: 'material', busca: ' LUV-37% ', antes: 30 }
  const signal = new AbortController().signal
  responder({ itens: [lote], proximo_antes_id: null })
  const pagina = await listarLotesEstoque('x', filtro, signal)
  assert.equal(pagina.itens[0].data_validade, null)
  const url = new URL(chamadas[0].url, 'http://localhost')
  assert.equal(url.pathname, '/api/estoque/lotes')
  assert.equal(url.searchParams.get('grupo'), 'material')
  assert.equal(url.searchParams.get('busca'), 'LUV-37%')
  assert.equal(url.searchParams.get('antes_id'), '30')
  responder({ itens: [{ ...lote, id: 30 }], proximo_antes_id: null })
  await assert.rejects(listarLotesEstoque('x', filtro, signal), /página inesperada/)
})

test('lista de saídas aceita registros antigos sem destino e recusa entradas na mesma página', async () => {
  const { listarMovimentacoesEstoque } = carregar('services/estoque.ts')
  const registro = { ...movimento, item: med, numero_lote: 'PAR-01', local_destino: null }
  const sinal = new AbortController().signal
  const filtro = { busca: '', antes: null }
  responder({ itens: [registro], proximo_antes_id: null })
  const pagina = await listarMovimentacoesEstoque('x', 'saida', filtro, sinal)
  assert.equal(pagina.itens[0].local_destino, null)
  assert.equal(new URL(chamadas[0].url, 'http://localhost').searchParams.get('tipo'), 'saida')
  responder({ itens: [{ ...registro, tipo_movimentacao: 'entrada' }], proximo_antes_id: null })
  await assert.rejects(listarMovimentacoesEstoque('x', 'saida', filtro, sinal), /lista inesperada/)
})

test('perfil exige o indicador administrativo e devolve só os campos usados', async () => {
  responder({ id: 1, nome: 'Teste', funcao: 'consulta', admin: false, senha: 'nao-repassar' })
  const u = await carregar('services/auth.ts').obterUsuarioAtual('ficticio', new AbortController().signal)
  assert.deepEqual(u, { id: 1, nome: 'Teste', funcao: 'consulta', admin: false })
  responder({ id: 1, nome: 'Teste', funcao: 'consulta' })
  await assert.rejects(carregar('services/auth.ts').obterUsuarioAtual('x', new AbortController().signal))
})
test('credenciais corretas de conta pendente são distinguidas de senha incorreta', async () => {
  const auth = carregar('services/auth.ts')
  responder({ detail: { codigo: 'ACESSO_NAO_LIBERADO' } }, 403)
  await assert.rejects(auth.fazerLogin('teste@example.com', 'ficticia'), auth.AvisoAcesso)
  responder({}, 401)
  await assert.rejects(auth.fazerLogin('teste@example.com', 'ficticia'), e => e instanceof auth.ErroLogin && !(e instanceof auth.AvisoAcesso))
})

test('cadastro consulta o modo do backend e confirma o código com os zeros iniciais', async () => {
  const auth = carregar('services/auth.ts')
  responder({ confirmacao_email: true })
  assert.equal(await auth.obterConfiguracaoCadastro(new AbortController().signal), true)
  const desafio = 'd'.repeat(32)
  responder({ desafio, reenviar_em_segundos: 60 }, 202)
  assert.deepEqual(await auth.solicitarCodigoCadastro(' teste@example.com ', desafio), { desafio, reenviarEm: 60 })
  const comprovante = 'c'.repeat(43)
  responder({ comprovante_email: comprovante })
  assert.equal(await auth.confirmarEmailCadastro('teste@example.com', desafio, '012345'), comprovante)
  assert.deepEqual(JSON.parse(chamadas[2].opcoes.body), { email: 'teste@example.com', desafio, codigo: '012345' })
  assert.equal(chamadas[2].opcoes.cache, 'no-store')
  responder({ message: 'Cadastro recebido.' }, 201)
  await auth.criarConta({ nome: ' Exemplo ', email: 'teste@example.com', senha: 'Ficticia!123', comprovante_email: comprovante })
  assert.deepEqual(JSON.parse(chamadas[3].opcoes.body), {
    nome: 'Exemplo', email: 'teste@example.com', senha: 'Ficticia!123', comprovante_email: comprovante,
  })
  assert.equal(armazenados.size, 0)
})

test('cadastro solicita novo código quando a confirmação já venceu', async () => {
  const auth = carregar('services/auth.ts')
  responder({ detail: { codigo: 'CONFIRMACAO_EMAIL_NECESSARIA' } }, 422)
  await assert.rejects(auth.criarConta({ nome: 'Exemplo', email: 'teste@example.com', senha: 'Ficticia!123' }), {
    codigo: 'CONFIRMACAO_EMAIL_NECESSARIA',
  })
  responder({ confirmacao_email: 'indefinido' })
  await assert.rejects(auth.obterConfiguracaoCadastro(new AbortController().signal), auth.ErroCadastro)
})
test('validação diferencia medicamentos e materiais', () => {
  const { ehItem } = carregar('services/itens.ts')
  assert.ok(ehItem(med)); assert.ok(ehItem(material))
  assert.equal(ehItem({ ...material, categoria_id: null }), false)
  assert.equal(ehItem({ ...med, dosagem: null }), false)
})
test('filtros de grupo, categoria, nome e paginação são enviados à API', async () => {
  responder([material])
  await carregar('services/itens.ts').listarItens('x', { grupo: 'material', categoria: 8, nome: 'Luva M', pagina: 2 }, new AbortController().signal)
  const u = new URL(chamadas[0].url, 'http://localhost')
  assert.equal(u.searchParams.get('grupo'), 'material'); assert.equal(u.searchParams.get('categoria_id'), '8')
  assert.equal(u.searchParams.get('nome'), 'Luva M'); assert.equal(u.searchParams.get('inicio'), '20')
})
test('seletor percorre páginas de opções e não trunca a centésima', async () => {
  global.fetch = async (url, opcoes) => {
    chamadas.push({ url, opcoes })
    const inicio = Number(new URL(url, 'http://localhost').searchParams.get('inicio'))
    return new Response(JSON.stringify(Array.from({ length: inicio === 0 ? 100 : 1 }, (_, i) => ({ id: inicio + i + 1, nome: `C${inicio + i}`, grupo: 'material', ativo: true }))))
  }
  const lista = await carregar('services/cadastros.ts').opcoesCadastros('x', 'categorias', new AbortController().signal, 'material')
  assert.equal(lista.length, 101); assert.equal(chamadas.length, 2)
})
test('seletor rejeita categorias inativas ou de outro grupo', async () => {
  responder([{ id: 1, nome: 'Categoria', grupo: 'material', ativo: false }])
  await assert.rejects(carregar('services/cadastros.ts').opcoesCadastros('x', 'categorias', new AbortController().signal, 'material'))
})
test('material sem validade envia null e nunca envia quantidade', async () => {
  responder({}, 201)
  await carregar('services/estoque.ts').criarLote('x', 2, ' LU-01 ', null)
  assert.equal(chamadas[0].url, '/api/estoque/itens/2/lotes')
  assert.deepEqual(JSON.parse(chamadas[0].opcoes.body), { numero_lote: 'LU-01', data_validade: null })
})
test('lista de lotes aceita validade nula e rejeita vínculo com outro item', async () => {
  const s = carregar('services/estoque.ts')
  responder([{ id: 1, medicamento_id: 2, numero_lote: 'LU-01', data_validade: null, quantidade: 0 }])
  assert.equal((await s.listarLotesItem('x', 2, 0, new AbortController().signal)).itens.length, 1)
  await assert.rejects(s.listarLotesItem('x', 3, 0, new AbortController().signal))
})
test('validade rejeita datas impossíveis sem converter dia por fuso', () => {
  const { dataValida } = carregar('services/api.ts')
  assert.ok(dataValida('2028-02-29')); assert.equal(dataValida('2027-02-29'), false)
})
for (const status of [200, 201]) test(`saída confirma status ${status} e preserva o aviso de vencimento`, async () => {
  responder(movimento, status)
  const v = await carregar('services/estoque.ts').movimentar('x', 2, 'saida', dados)
  assert.equal(v.aviso, 'Este lote vence hoje.')
  assert.deepEqual(JSON.parse(chamadas[0].opcoes.body), dados)
})
test('estorno confirma a operação inversa e sua referência ao original', async () => {
  const { estornar } = carregar('services/estoque.ts')
  const chaveEstorno = '86ec30cb-b4dd-4ff0-a506-206b0c80a137'
  const motivo = 'Correção do lançamento'
  const inverso = {
    ...movimento, id: 9, tipo_movimentacao: 'entrada', chave_operacao: chaveEstorno,
    descricao: motivo, local_destino_id: null, local_destino: null, estorno_de_id: movimento.id,
  }
  responder(inverso, 201)
  assert.deepEqual(await estornar('x', movimento, chaveEstorno, motivo), inverso)
  assert.equal(chamadas[0].url, '/api/estoque/movimentacoes/7/estorno')
  assert.deepEqual(JSON.parse(chamadas[0].opcoes.body), { chave_operacao: chaveEstorno, motivo })
  responder({ ...inverso, estorno_de_id: 8 }, 200)
  await assert.rejects(estornar('x', movimento, chaveEstorno, motivo), e => e.resultadoIncerto === true)
})

test('saída sem destino é recusada antes de enviar', async () => {
  responder(movimento, 201)
  await assert.rejects(carregar('services/estoque.ts').movimentar('x', 2, 'saida', { ...dados, local_destino_id: undefined }))
  assert.equal(chamadas.length, 0)
})
test('retorno de outra operação não confirma a saída', async () => {
  responder({ ...movimento, chave_operacao: 'outra' }, 201)
  await assert.rejects(carregar('services/estoque.ts').movimentar('x', 2, 'saida', dados), e => e.resultadoIncerto === true)
})
test('falha de conexão mantém resultado incerto e não reenvia automaticamente', async () => {
  global.fetch = async (...args) => { chamadas.push(args); throw new Error('rede indisponivel') }
  await assert.rejects(carregar('services/estoque.ts').movimentar('x', 2, 'saida', dados), e => e.resultadoIncerto === true)
  assert.equal(chamadas.length, 1)
})
test('tentativa recuperada da aba mantém a mesma chave e o mesmo destino', () => {
  const s = carregar('services/operacaoPendente.ts')
  const operacao = { tipo: 'saida', loteId: 2, itemNome: 'Luva', loteNumero: 'LU-01', dados }
  s.guardarPendente(4, operacao)
  cache.clear()
  const recuperado = carregar('services/operacaoPendente.ts').lerPendente(4)
  assert.deepEqual(recuperado, operacao)
  assert.equal(carregar('services/operacaoPendente.ts').lerPendente(5), null)
  assert.equal(JSON.stringify([...armazenados.values()]).includes('Bearer'), false)
})
test('HTTP 403 não é confundido com token expirado', async () => {
  responder({}, 403)
  await assert.rejects(carregar('services/api.ts').requisitar('x', '/usuarios/'), e => e.status === 403 && e.constructor.name === 'ErroApi')
  responder({}, 401)
  await assert.rejects(carregar('services/api.ts').requisitar('x', '/usuarios/'), e => e instanceof carregar('services/auth.ts').SessaoRecusada)
})
test('erros internos não expõem SQL e mostram código de atendimento', async () => {
  responder({ detail: 'SELECT senha FROM usuarios' }, 500, { 'x-request-id': 'codigo-ficticio' })
  await assert.rejects(carregar('services/api.ts').requisitar('x', '/estoque/materiais', { method: 'POST', dados: {} }), e => e.resultadoIncerto && e.message.includes('codigo-ficticio') && !e.message.includes('SELECT'))
})
test('histórico preserva registros antigos sem descrição e destino', async () => {
  responder({ itens: [{ ...movimento, descricao: null, local_destino: null, local_destino_id: null }], proximo_antes_id: null })
  const d = await carregar('services/estoque.ts').historico('x', 2, null, new AbortController().signal)
  assert.equal(d.itens[0].local_destino, null)
})
test('resumo usa data de referência do servidor e valida os saldos', async () => {
  const item = { ...med, quantidade_total: 15, quantidade_vencida: 5, quantidade_nao_vencida: 10, quantidade_vence_hoje: 2 }
  responder({ itens: [item], data_referencia: '2026-11-24', proximo_apos_id: null })
  const s = carregar('services/estoque.ts')
  assert.equal((await s.resumo('x', 'medicamento', null, new AbortController().signal)).data_referencia, '2026-11-24')
  responder({ itens: [{ ...item, quantidade_total: 9 }], data_referencia: '2026-11-24', proximo_apos_id: null })
  await assert.rejects(s.resumo('x', 'medicamento', null, new AbortController().signal))
})
test('atualização de acesso envia somente perfil e estado', async () => {
  responder({})
  await carregar('services/usuarios.ts').atualizarAcesso('x', 2, 'enfermagem', true)
  assert.deepEqual(JSON.parse(chamadas[0].opcoes.body), { funcao: 'enfermagem', ativo: true })
})

test('demonstração habilitada usa somente as credenciais públicas anunciadas', async () => {
  responder({ demonstracao: true, email: 'visitante@portfolio.example.com', senha: 'publica', segredo: 'descartar' })
  const sinal = new AbortController().signal
  const dados = await carregar('services/apresentacao.ts').obterDemonstracao(sinal)
  assert.deepEqual(dados, { email: 'visitante@portfolio.example.com', senha: 'publica' })
  assert.equal(chamadas[0].url, '/api/apresentacao')
  assert.equal(chamadas[0].opcoes.cache, 'no-store')
  assert.equal(chamadas[0].opcoes.credentials, 'omit')
  assert.equal(chamadas[0].opcoes.signal, sinal)
})

test('ambiente comum não apresenta acesso de demonstração', async () => {
  responder({ demonstracao: false })
  assert.equal(await carregar('services/apresentacao.ts').obterDemonstracao(new AbortController().signal), null)
})

test('configuração de demonstração incompleta ou indisponível é rejeitada', async () => {
  const { obterDemonstracao } = carregar('services/apresentacao.ts')
  for (const dados of [{}, { demonstracao: 'true' }, { demonstracao: true, email: 'x' }, { demonstracao: true, email: '', senha: 'x' }]) {
    responder(dados)
    await assert.rejects(obterDemonstracao(new AbortController().signal))
  }
  responder({ detail: 'Indisponível' }, 503)
  await assert.rejects(obterDemonstracao(new AbortController().signal))
})
