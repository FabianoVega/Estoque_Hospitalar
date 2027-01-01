# Validação do Estoque Hospitalar

| Verificação | Resultado |
| --- | --- |
| Backend | 64 testes aprovados, incluindo API, SQLite e PostgreSQL 18 descartável. |
| Migrações | Atualização e comparação com os modelos aprovadas. O histórico de uma base anterior foi preservado. |
| Concorrência | Duas saídas simultâneas respeitam o saldo. Dois estornos simultâneos geram um único registro inverso. |
| Frontend | 28 testes de contrato, lint e build aprovados. |
| Navegador | Login, consulta e estorno com confirmação do saldo, em uma prévia fictícia isolada. |
| Desenvolvimento | Backup conferido antes da atualização. Login e leitura do estoque existentes validados após a migração. |
| Portfólio | Docker saudável. A senha de equipe anterior foi recusada, a nova funcionou e o acesso de visitante continuou disponível. |

As capturas do README mostram a prévia com dados fictícios. O ensaio de concorrência verifica disputas sobre um lote. O build do Vite emite um aviso sobre o tamanho do pacote inicial.

## Repetir as verificações

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -p 'test_*.py' -v
Set-Location frontend
npm.cmd test
npm.cmd run lint
npm.cmd run build
```

O teste de integração do PostgreSQL exige `ESTOQUE_TEST_POSTGRES_OWNER_URL` e `ESTOQUE_TEST_POSTGRES_APP_URL` para o mesmo banco descartável e vazio, com nome iniciado por `estoque_teste_` e dois papéis distintos. O [workflow de validação](../.github/workflows/validacao.yml) provisiona esse ambiente.

Para repetir o teste no navegador, use os dados fictícios da [demonstração local](DEMONSTRACAO.md).
