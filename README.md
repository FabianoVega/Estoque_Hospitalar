# Estoque Hospitalar

Controle de medicamentos, materiais, lotes e movimentações. O projeto nasceu de uma necessidade observada em um hospital local, onde parte do controle era feita em planilhas e em papel. Após a apresentação do MVP, o catálogo passou a incluir materiais e locais de destino cadastráveis.

**Estado do projeto** — Demonstração de portfólio com dados fictícios. Uma implantação no hospital é uma possibilidade futura.

[Vídeo de apresentação do projeto](https://youtu.be/85lomGYff1U) · [Abrir demonstração local](http://localhost:8088) · [Guia da demonstração](docs/DEMONSTRACAO.md)

## Telas

![Visão geral com saldos e validades de itens fictícios](docs/imagens/visao-geral.jpg)

![Histórico de um lote fictício com registro original e seu estorno](docs/imagens/historico-estorno.jpg)

## Rodar a demonstração

Com o Docker Desktop iniciado, execute no PowerShell.

```powershell
git clone https://github.com/FabianoVega/Estoque_Hospitalar.git
Set-Location Estoque_Hospitalar
.\iniciar-portfolio.ps1
```

Abra [localhost:8088](http://localhost:8088) e clique em **Explorar demonstração**. O Compose monta a interface, aplica as migrações e prepara uma base fictícia em um PostgreSQL exclusivo. O visitante pode consultar o estoque sem criar conta.

## O que o sistema faz

- Acompanha medicamentos e materiais por categoria, lote, saldo e validade. `1 mg` e `1 g` são apresentações distintas.
- Registra entradas e saídas por lote, com destino cadastrado para a distribuição.
- Permite ao farmacêutico estornar um lançamento pelo **Histórico**. O estorno exige motivo, registra o movimento inverso, aponta para o original e guarda o responsável.
- Permite ao administrador liberar contas e atribuir perfis, com registro de quem fez cada alteração.

| Perfil | Acesso no estoque |
| --- | --- |
| Administrador | Gerencia contas, categorias e locais de destino e consulta o estoque. |
| Farmacêutico | Gerencia itens e lotes, registra entradas e saídas, estorna lançamentos e gerencia cadastros auxiliares. |
| Enfermagem | Consulta o estoque e registra saídas com destino ativo. |
| Consulta | Visualiza o estoque e o histórico. |

## Como o código está organizado

| Pasta | Responsabilidade |
| --- | --- |
| `app/` | API FastAPI, autenticação, permissões e serviços. As rotas de estoque traduzem HTTP e delegam as transações a `estoque_servico.py`. |
| `database/` | Modelos SQLAlchemy, conexão PostgreSQL e permissões do papel da API. |
| `alembic/` | Migrações versionadas que atualizam um banco existente. |
| `frontend/` | Interface React com TypeScript, construída pelo Vite. |
| `tests/` | Testes da API, regras de negócio, migrações e concorrência no PostgreSQL. |

Python foi escolhido também para permitir reaproveitar as regras de estoque em futuras automações. O PostgreSQL mantém saldo e histórico na mesma transação. A trava por lote e a chave de operação protegem registros simultâneos e reenvios. A conta da API pode acrescentar movimentações ao histórico. O estorno é uma segunda movimentação, com vínculo único ao original.

## Desenvolvimento no Windows

Use Python 3.14, Node.js, npm e Docker Desktop. Para criar um ambiente novo, copie `.env.example` para `.env` e preencha as senhas e a chave JWT com valores locais.

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
docker compose up -d --wait postgres
docker compose exec postgres psql -U postgres -d estoque_dev
```

No `psql`, crie o papel com o nome e a senha configurados em `POSTGRES_APP_USER` e `POSTGRES_APP_PASSWORD`.

```sql
CREATE ROLE estoque_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password estoque_app
\q
```

Aplique as migrações com o proprietário do esquema. Os comandos abaixo usam o PostgreSQL local da porta 5433.

```powershell
$env:DATABASE_URL = 'postgresql+psycopg://127.0.0.1:5433/estoque_dev'
$env:POSTGRES_APP_USER = 'postgres'
$senhaMigracao = Read-Host 'Senha do postgres local' -AsSecureString
$env:POSTGRES_APP_PASSWORD = [System.Net.NetworkCredential]::new('', $senhaMigracao).Password
try {
    .\.venv\Scripts\python.exe -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao aplicar as migrações.' }
    .\.venv\Scripts\python.exe -m alembic check
    if ($LASTEXITCODE -ne 0) { throw 'Os modelos e o banco estão diferentes.' }
} finally {
    Remove-Item Env:DATABASE_URL, Env:POSTGRES_APP_USER, Env:POSTGRES_APP_PASSWORD
}
Get-Content -Raw database/permissoes_postgres.sql |
    docker compose exec -T postgres psql -U postgres -d estoque_dev -v ON_ERROR_STOP=1 -v papel=estoque_app
```

Em terminais separados, suba a API e a interface.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers
```

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

A interface abre na [porta 5173](http://127.0.0.1:5173) e a API tem [Swagger na porta 8000](http://127.0.0.1:8000/docs). Se usar outra porta para a API, ajuste `ESTOQUE_API_PROXY` no terminal do frontend antes de iniciar o Vite. Um operador autorizado prepara a primeira conta administrativa. Os cadastros públicos ficam pendentes até a liberação.

### API e implantação

- A rota `POST /estoque/movimentacoes/{id}/estorno` recebe `chave_operacao` (UUID) e `motivo`. Um reenvio idêntico devolve o estorno já gravado. Se o saldo atual não permitir corrigir uma entrada, a API devolve `409`.
- O limite de login usa o endereço da conexão por padrão. Atrás de um proxy que mantém a cadeia de origens, configure `ESTOQUE_PROXIES_CONFIAVEIS` com os IPs ou CIDRs confirmados desse proxy, separados por vírgula. Mantenha `--no-proxy-headers` no Uvicorn para que a API faça a validação. [Documentação do FastAPI em português](https://fastapi.tiangolo.com/pt/advanced/behind-a-proxy/)
- A configuração e as credenciais locais ficam nos arquivos `.env`. Para renovar a senha da equipe fictícia e invalidar as sessões anteriores, use `.\iniciar-portfolio.ps1 -RotacionarEquipe`. [Guia de segurança do GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)

### Testes

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -v
Set-Location frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

O GitHub Actions roda também o ensaio em PostgreSQL descartável, com um papel limitado para a API. Consulte o [workflow de validação](.github/workflows/validacao.yml) e o [guia de validação](docs/VALIDACAO_PORTFOLIO.md).
