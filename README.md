# Estoque hospitalar

Aplicação para um hospital acompanhar medicamentos e materiais de consumo por lote, controlar validade e registrar quem movimentou o estoque. O backend usa FastAPI, SQLAlchemy, PostgreSQL e Alembic. O frontend usa React.

## Perfis e regras

| Perfil | Permissões na API |
| --- | --- |
| Administrador | Consulta o estoque, libera contas, atribui perfis e mantém categorias e locais de destino. |
| Farmacêutico | Consulta e gerencia itens, lotes, categorias e locais de destino. Registra entradas e saídas. |
| Enfermagem | Consulta o estoque e registra saídas. |
| Consulta | Visualiza itens, lotes, saldos e histórico. |
| Conta sem liberação | Aguarda aprovação para acessar o estoque. |

Os privilégios são consultados no banco a cada requisição protegida. Uma conta administrativa só pode movimentar estoque se também tiver o perfil operacional correspondente. A rota de gestão de acesso altera apenas contas comuns e grava cada mudança efetiva em `auditoria_acessos` na mesma transação. O registro guarda IDs, estado, função e horário. Operadores consultam a tabela com credenciais administrativas.

Categorias pertencem ao grupo `medicamento` ou `material`. Por exemplo, Comprimidos é uma categoria de medicamento e Luvas é uma categoria de material. Um material pode ser cadastrado como “Luva de procedimento”, categoria Luvas, unidade `par` e especificação `tamanho M`. Os lotes de medicamento exigem validade futura no fuso `America/Sao_Paulo`. Um lote de material pode prescindir de validade quando o item não tiver prazo.

**Ponto crítico.** A saída exige um local ativo e usa uma chave de operação. Se a enfermagem retirar cinco pares para a Enfermaria e repetir a requisição com os mesmos dados e a mesma chave, recebe a movimentação gravada com `200`. Alterar o destino, a quantidade ou o usuário com a mesma chave resulta em `409`. Saldo e histórico são confirmados juntos. A saída de lote vencido é bloqueada. No dia do vencimento, a resposta inclui um aviso.

## Executar o backend no Windows

Use Python 3.14, Docker Desktop e PowerShell. Em um ambiente novo, crie `.env` a partir de `.env.example`, defina os valores e mantenha esse arquivo local. A chave JWT deve ser aleatória e ter ao menos 32 bytes. Uma troca de chave invalida tokens emitidos com a chave anterior.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
docker compose up -d postgres
```

O Compose publica o PostgreSQL local em `127.0.0.1:5433`. Em um banco novo, crie um papel dedicado para a aplicação. Use o mesmo nome e a mesma senha de `POSTGRES_APP_USER` e `POSTGRES_APP_PASSWORD` no `.env`.

```powershell
docker compose exec postgres psql -U postgres -d estoque_dev
```

```sql
CREATE ROLE estoque_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password estoque_app
\q
```

Em um terminal dedicado à migração, aponte a URL para o banco desejado e use o proprietário do esquema. Os comandos abaixo usam o banco local do exemplo. Para um banco com dados, ensaie antes em uma cópia restaurada.

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://127.0.0.1:5433/estoque_dev'
$env:POSTGRES_APP_USER = 'postgres'
$senhaMigracao = Read-Host 'Senha do postgres local' -AsSecureString
$env:POSTGRES_APP_PASSWORD = [System.Net.NetworkCredential]::new('', $senhaMigracao).Password
try {
    .\.venv\Scripts\python.exe -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao aplicar as migrações.' }
    .\.venv\Scripts\python.exe -m alembic check
} finally {
    Remove-Item Env:DATABASE_URL, Env:POSTGRES_APP_USER, Env:POSTGRES_APP_PASSWORD
}
```

Aplique as permissões depois da migração. O script substitui as concessões diretas nas tabelas e sequências da aplicação. Use um papel dedicado, sem privilégios herdados de papéis administrativos.

```powershell
Get-Content -Raw database/permissoes_postgres.sql |
    docker compose exec -T postgres psql -U postgres -d estoque_dev -v ON_ERROR_STOP=1 -v papel=estoque_app
```

Inicie a API em um terminal com a configuração normal do `.env`.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

O [Swagger local](http://127.0.0.1:8000/docs) mostra o contrato e permite enviar requisições. Faça o login, copie o token para **Authorize** e use a conta do perfil exigido pela rota. Em uma instalação nova, a primeira conta administrativa precisa ser preparada por um operador do banco que tenha confirmado a identidade da conta. Cadastros públicos começam pendentes.

## Rotas para integrar no frontend

| Método e caminho | Uso |
| --- | --- |
| `POST /auth/criar_conta`, `POST /auth/login`, `GET /auth/me` | Cadastro pendente, login e perfil. Credenciais corretas de conta pendente retornam `403` com o código `ACESSO_NAO_LIBERADO`. |
| `GET /usuarios/`, `PUT /usuarios/{id}/acesso` | Listagem administrativa e atribuição de função e estado. |
| `GET/POST /cadastros/categorias` | Listar ou cadastrar com `nome` e `grupo`. A lista aceita filtro por grupo. |
| `GET/POST /cadastros/locais-destino` | Listar ou cadastrar com `nome`. |
| `PATCH /cadastros/categorias/{id}/ativo`, `PATCH /cadastros/locais-destino/{id}/ativo` | Ativar ou desativar com `{"ativo": false}` ou `{"ativo": true}`. Os registros inativos podem ser listados com `incluir_inativos=true`. |
| `GET /estoque/itens`, `GET /estoque/itens/{id}` | Lista geral e ficha do item. A lista aceita `grupo`, `categoria_id`, `nome`, `inicio` e `limite`. |
| `POST /estoque/adicionar_medicamento`, `GET/PUT/DELETE /estoque/medicamentos/{id}` | Cadastro, leitura, atualização e exclusão de medicamento. A lista `GET /estoque/medicamentos` aceita `categoria_id`. |
| `POST /estoque/materiais`, `PUT/DELETE /estoque/materiais/{id}` | Gerenciar materiais com `nome`, `categoria_id`, `unidade_controle`, `especificacao` e `descricao`. Categoria e unidade são obrigatórias. |
| `GET/POST /estoque/itens/{id}/lotes` | Consultar lotes e cadastrar com `numero_lote` e a validade aplicável. As rotas anteriores em `/estoque/medicamentos/{id}/lotes` continuam disponíveis. |
| `POST /estoque/lotes/{id}/entradas`, `POST /estoque/lotes/{id}/saidas` | Movimentar com `chave_operacao` UUID, `quantidade` e `descricao` opcional. A saída exige `local_destino_id`. |
| `GET /estoque/lotes/{id}/movimentacoes`, `GET /estoque/resumo` | Histórico com `local_destino_id` e `local_destino`, e resumo paginado de saldos. O resumo usa `grupo=medicamento` por padrão e aceita `grupo=material`. |

O `medicamento_id` das respostas de lote e movimentação é o ID do item e também identifica materiais. O cadastro de medicamentos aceita a ficha anterior, com `categoria_id` opcional. Um `PUT` que omite essa categoria preserva o valor atual. Lotes e movimentações restringem alterações de identidade e exclusões. A classificação por categoria pode ser atualizada com o restante da ficha preservado.

Cadastros auxiliares têm nomes estáveis para preservar a leitura dos históricos. Para substituir um destino, crie o novo e desative o antigo. Saídas anteriores à migração apresentam `null` no destino e permanecem consultáveis.

## Executar e conferir o frontend

Reinicie a API ao atualizar o backend: o perfil `GET /auth/me` agora inclui `admin`.
Na pasta `frontend`, execute `npm.cmd install` na primeira instalação e
`npm.cmd run dev` para abrir a interface local. O proxy padrão usa a API da porta 8000.

O menu respeita o perfil operacional e o indicador administrativo. Farmacêuticos e
administradores podem criar, ativar e desativar categorias e locais de destino em
**Cadastros**. **Acessos e usuários** exige o perfil de administrador. Farmacêuticos
gerenciam medicamentos, materiais e lotes. Enfermagem pode registrar saídas com
destino ativo. O backend confere as permissões de cada operação.

Execute `npm.cmd test` para os testes de contrato dos serviços e `npm.cmd run build`
para conferir TypeScript e gerar o frontend. Os testes de contrato simulam as respostas
HTTP, sem acessar o banco. A conferência no navegador fica com o usuário.

Uma movimentação cuja resposta se perdeu fica guardada na mesma aba, por usuário,
sem token ou senha. O botão de reenvio preserva chave, lote, quantidade, descrição e
destino. Confirme a operação antes de fechar a aba. A visão geral usa a data do servidor
e identifica que seus indicadores são limitados à página consultada.

Para uma conferência isolada, `python -m tests.preview_frontend` usa somente um banco
SQLite temporário com dados fictícios, na porta 8011. Nesse terminal de frontend,
defina `$env:ESTOQUE_API_PROXY='http://127.0.0.1:8011'` antes de `npm.cmd run dev`.
As contas fictícias são `admin@example.com`, `farmaceutico@example.com`,
`enfermagem@example.com`, `consulta@example.com` e `pendente@example.com`, com senha
`123`. Essas contas só existem nesse ambiente de conferência. Feche os dois processos
ao terminar e remova a variável de proxy para voltar à API normal.

## Testes e atualização de uma instalação

```powershell
$env:DATABASE_URL = 'sqlite://'
.\.venv\Scripts\python.exe -m unittest discover -s tests
Remove-Item Env:DATABASE_URL
```

Os testes HTTP usam dados fictícios com SQLite em memória. O ensaio de migração SQLite usa um arquivo temporário. Para incluir PostgreSQL, forneça `ESTOQUE_TEST_POSTGRES_OWNER_URL` e `ESTOQUE_TEST_POSTGRES_APP_URL` apontando para o mesmo banco descartável e vazio, com nome iniciado por `estoque_teste_` e usuários distintos. O teste cria dados no banco de ensaio.

Para atualizar uma instalação, preserve a versão e a configuração em uso. Faça um backup com `pg_dump -Fc`, ensaie o `pg_restore` em um banco separado e confira usuários, saldos, histórico e permissões antes de aplicar a migração no ambiente de destino. A revisão `68af68a200c1` preserva o estoque existente e impede downgrade após o uso dos novos cadastros ou da auditoria.

O limite de autenticação funciona por processo e por origem. Login admite 20 requisições por minuto por origem e 120 no total. Cadastro admite cinco por origem a cada cinco minutos e 30 no total. Onde houver proxy ou vários processos, configure limites compartilhados e confie em cabeçalhos de origem somente de proxies controlados. Antes da publicação, defina também HTTPS, limites de tamanho de requisição e acesso e retenção dos logs. A API registra rota, status, duração e código de atendimento. Use as descrições de estoque para informação operacional.
