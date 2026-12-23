# Verificação da entrega local

Resultados executados nesta árvore de trabalho, antes de commit ou publicação:

| Verificação | Resultado |
| --- | --- |
| Backend: regras, HTTP e migrações SQLite | Incluídos na suíte aprovada. |
| Integração PostgreSQL 18 descartável | Migrações com preservação de dados, papel restrito e concorrência aprovados. |
| Suíte completa do backend | 58 testes aprovados, sem testes ignorados. |
| Contratos do frontend | 27 testes aprovados. |
| Análise de código do frontend | `npm run lint` aprovado. |
| Build de produção do frontend | `npm run build` aprovado. |
| Inicialização Docker | Banco e aplicação saudáveis; inicializador encerrado com código 0. |
| Repetir a inicialização | Dados preservados, sem nova carga. |
| HTTP da demonstração em execução | 31 verificações aprovadas, incluindo login, consultas e recusas de escrita do visitante. |
| Conciliação dos dados fictícios | Todos os 18 saldos iguais às entradas menos as saídas. |
| Configurações privadas | `.env`, `.env.portfolio` e arquivos de homologação ignorados pelo Git. |

O build ainda avisa que o pacote inicial supera 500 kB minificado. A otimização permanece nas pendências; o aviso não impede gerar ou executar a demonstração.

## Limites desta validação

A conferência visual e os fluxos de interação no navegador permanecem com o responsável pelo projeto, conforme o [roteiro](DEMONSTRACAO.md#conferência-visual). As verificações HTTP não substituem essa conferência. Não houve teste de carga nesta entrega.

O workflow está preparado no repositório local, mas ainda não executou no GitHub. Não houve push, criação de release, alteração da privacidade do repositório ou publicação em hospedagem. A demonstração em `localhost:8088` só pode ser acessada neste computador.

O ambiente descartável utilizado pelos testes foi removido ao final. O banco de portfólio permanece para apresentação. Os bancos de desenvolvimento e homologação não foram migrados ou populados por essa entrega.

## Repetir as verificações

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -v
```

Sem `ESTOQUE_TEST_POSTGRES_OWNER_URL` e `ESTOQUE_TEST_POSTGRES_APP_URL`, o teste de integração PostgreSQL será ignorado. Essas URLs devem apontar para um banco descartável vazio cujo nome comece com `estoque_teste_`, usando papéis de proprietário e aplicação distintos. Nunca use um banco com dados a preservar. O job de backend da CI provisiona esse banco.

Na pasta `frontend`:

```powershell
npm test
npm run lint
npm run build
```

As versões das ações do workflow foram conferidas nos projetos oficiais: [checkout](https://github.com/actions/checkout), [setup-python](https://github.com/actions/setup-python) e [setup-node](https://github.com/actions/setup-node).
