# Estoque hospitalar

Projeto individual de estudo aplicado para acompanhar medicamentos e materiais por lote, controlar validade e registrar quem movimentou o estoque e para onde enviou os itens.

**Conheça o projeto:** [apresentação para recrutadores](docs/APRESENTACAO_PUBLICA.md) · [guia da demonstração](docs/DEMONSTRACAO.md) · [validação executada](docs/VALIDACAO_PORTFOLIO.md) · [histórico de versões](CHANGELOG.md).

## Demonstração local

Com o Docker Desktop iniciado, execute na pasta do projeto:

```powershell
.\iniciar-portfolio.ps1
```

Abra [localhost:8088](http://localhost:8088) e escolha **Explorar demonstração**. O visitante consulta dados fictícios sem criar conta e sem permissão para alterar estoque. A primeira execução constrói a aplicação, aplica migrações e prepara 14 itens, 18 lotes e 53 movimentações em um PostgreSQL exclusivo.

## O que o projeto demonstra

| Necessidade | Implementação |
| --- | --- |
| Rastrear estoque | Itens, categorias, lotes, validades, saldos e histórico com usuário e destino. |
| Separar responsabilidades | Administração, farmácia, enfermagem e consulta, com autorização na API. |
| Manter saldo consistente | Saldo e histórico na mesma transação, bloqueio de lote no PostgreSQL e chave para reenvio seguro. |
| Evoluir o banco | Migrações Alembic e testes de preservação de dados. |
| Demonstrar sem dados reais | Banco e volume exclusivos, visitante de consulta e contas operacionais locais. |
| Validar mudanças | Testes unitários, HTTP e contratos do frontend; workflow de CI preparado para o GitHub. |

**Stack:** Python, FastAPI, SQLAlchemy, PostgreSQL, Alembic, React, TypeScript, Material UI, Vite e Docker Compose.

```mermaid
flowchart LR
    V[Visitante] --> S[React + FastAPI / mesmo endereço]
    S --> A[Autenticação e permissões]
    A --> E[Operações de estoque]
    E --> P[(PostgreSQL / papel restrito)]
    I[Inicialização / proprietário] --> M[Migrações + carga fictícia]
    M --> P
```

**Estado:** demonstração de portfólio em desenvolvimento, com código privado. A apresentação pode ser publicada separadamente. Endereço público, validação visual, relatórios e estorno continuam pendentes. O projeto não é apresentado como sistema homologado para uso real em hospital.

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
| `GET /auth/cadastro/configuracao`, `POST /auth/cadastro/enviar_codigo`, `POST /auth/cadastro/confirmar_email` | Quando a confirmação está ativada, solicite o código, confirme o e-mail e envie o `comprovante_email` no cadastro. |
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

## Cadastro com código em homologação

O Compose de homologação usa o PostgreSQL local na porta `5434` e o Mailpit para
capturar e-mails de teste. As duas portas do Mailpit ficam ligadas ao endereço
local. O serviço SMTP recebe na porta `1026` e a caixa de entrada abre na porta `8026`.
[Documentação do Mailpit](https://mailpit.axllent.org/docs/install/docker/)

Em uma instalação nova, defina `POSTGRES_PASSWORD` no arquivo local
`.env.postgres-homologacao`, que é ignorado pelo Git.

```powershell
docker compose -f compose.homologacao.yaml up -d postgres mailpit
```

Depois de validar a migração `bf698f4a3e10` e aplicar as permissões no banco
`estoque_homologacao`, configure um `.env.homologacao` local a partir das opções de
`.env.example`. Aponte `DATABASE_URL` para `127.0.0.1:5434/estoque_homologacao` com o
driver PostgreSQL e defina um papel restrito e uma chave JWT próprios. Use
`CADASTRO_CONFIRMAR_EMAIL=1`, `SMTP_HOST=127.0.0.1`, `SMTP_PORT=1026`,
`SMTP_REMETENTE=estoque@example.com` e `SMTP_TLS=0` para a caixa de teste.
Envios fora do localhost exigem SMTP com STARTTLS.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --env-file .env.homologacao --host 127.0.0.1 --port 8012 --no-access-log --no-proxy-headers
```

No terminal do frontend, aponte o proxy para essa API.

```powershell
$env:ESTOQUE_API_PROXY = 'http://127.0.0.1:8012'
npm.cmd run dev -- --port 5176
```

Abra [o cadastro de homologação](http://127.0.0.1:5176/criar-conta). Solicite o
código com um endereço fictício, consulte a [caixa de teste](http://127.0.0.1:8026)
e informe o código na mesma aba. Depois de confirmar e-mail, nome e senha, a conta
fica pendente. Um administrador libera o perfil em **Acessos e usuários**.

O código e o comprovante de confirmação têm validade de 10 minutos cada e são
consumidos uma única vez. O código aceita até cinco erros. Há intervalo de
60 segundos entre envios e cota de três mensagens por endereço a cada 15 minutos.
O servidor mantém a prova da confirmação no banco. A liberação de perfil continua
sendo uma operação autorizada e auditada, e as contas anteriores preservam o
acesso e a data de confirmação ausente. O fluxo de código é ativado por ambiente.

## Publicar a demonstração

A imagem Docker serve o React e a API em um endereço HTTPS. O navegador chama
`/api` no próprio site e o FastAPI aplica as permissões de cada perfil. A
publicação admite até 64 KiB nas requisições de cadastro e atualização.

1. Crie um PostgreSQL novo chamado `estoque_demo` no Neon, com dados fictícios.
   Em um terminal dedicado, configure `DATABASE_URL` com a conexão direta do
   proprietário do banco e TLS. Rode `python -m alembic upgrade head` e
   `python -m alembic check`. [Conexões no Neon](https://neon.com/docs/connect/connect-from-any-app)
2. Abra o `psql` na raiz do repositório com a conexão do proprietário. Crie
   o papel da API e aplique as permissões usando o script do projeto.

   ```sql
   \set ON_ERROR_STOP on
   CREATE ROLE estoque_demo_app LOGIN;
   \password estoque_demo_app
   \set papel estoque_demo_app
   \i database/permissoes_postgres.sql
   ```

3. Crie um Blueprint no Render a partir da branch que contém `render.yaml`.
   No painel do serviço, informe `DATABASE_URL` com a conexão TLS do papel
   `estoque_demo_app`. O Render gera a chave JWT e atribui um endereço
   `onrender.com`. A configuração da demonstração usa cadastro pendente e
   mantém o envio de códigos na homologação. [Blueprints do Render](https://render.com/docs/infrastructure-as-code)
4. Cadastre a primeira conta administrativa no endereço publicado. O operador do
   banco deve confirmar a identidade do responsável e promover apenas essa conta,
   conferindo seu ID e e-mail. Depois teste a aprovação de uma conta comum e uma
   saída de lote fictício para um local de destino.

O plano gratuito é adequado para demonstração. Depois de 15 minutos sem
tráfego, o primeiro acesso pode levar cerca de um minuto. O serviço roda com
um processo e a origem usada pelo limite de autenticação pode ser compartilhada
pelo proxy. O deploy automático fica desligado para publicar cada versão
validada por decisão do operador. [Limites do plano gratuito](https://render.com/docs/free)

## Testes e atualização de uma instalação

```powershell
$env:DATABASE_URL = 'sqlite://'
.\.venv\Scripts\python.exe -m unittest discover -s tests
Remove-Item Env:DATABASE_URL
```

Os testes HTTP usam dados fictícios com SQLite em memória. O ensaio de migração SQLite usa um arquivo temporário. Para incluir PostgreSQL, forneça `ESTOQUE_TEST_POSTGRES_OWNER_URL` e `ESTOQUE_TEST_POSTGRES_APP_URL` apontando para o mesmo banco descartável e vazio, com nome iniciado por `estoque_teste_` e usuários distintos. O teste cria dados no banco de ensaio.

Para atualizar uma instalação, preserve a versão e a configuração em uso. Faça um backup com `pg_dump -Fc`, ensaie o `pg_restore` em um banco separado e confira usuários, saldos, histórico e permissões antes de aplicar a migração no ambiente de destino. A revisão `68af68a200c1` preserva o estoque existente e impede downgrade após o uso dos novos cadastros ou da auditoria.

O limite de autenticação funciona por processo e por origem. Login admite 20 requisições por minuto por origem e 120 no total. Cadastro admite cinco por origem a cada cinco minutos e 30 no total. Onde houver proxy ou vários processos, configure limites compartilhados e confie em cabeçalhos de origem somente de proxies controlados. Antes da publicação, defina também HTTPS, limites de tamanho de requisição e acesso e retenção dos logs. A API registra rota, status, duração e código de atendimento. Use as descrições de estoque para informação operacional.
