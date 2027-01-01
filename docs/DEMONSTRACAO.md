# Executar e apresentar

## Iniciar

Com Docker Desktop no modo Linux iniciado, execute no PowerShell, na pasta do projeto:

```powershell
.\iniciar-portfolio.ps1
```

O script gera `.env.portfolio` somente na primeira execução, com senhas locais aleatórias. Esse arquivo é privado e já está coberto pelo `.gitignore`. Guarde-o: recriá-lo com outras senhas não altera a senha inicial de um volume PostgreSQL existente.

O Compose cria o banco, aplica migrações, insere dados fictícios e inicia API e frontend. Abra [localhost:8088](http://localhost:8088) e clique em **Explorar demonstração**. O primeiro build depende de internet e pode levar alguns minutos.

## Separação dos ambientes

| Ambiente | Configuração | Acesso |
| --- | --- | --- |
| Desenvolvimento | `compose.yaml` e `.env` | Conforme execução local do desenvolvedor. |
| Homologação | `compose.homologacao.yaml` e volume próprio | PostgreSQL local na porta 5434; API/frontend conforme a homologação. |
| Portfólio | `compose.portfolio.yaml`, banco `estoque_portfolio`, volume `estoque-portfolio_portfolio_dados` | Aplicação em `localhost:8088`; PostgreSQL sem porta publicada no computador. |
| Produção real | Não provisionada por este guia | Sem endereço configurado. |

O portfólio não lê `.env.homologacao` nem utiliza credenciais do desenvolvimento. O inicializador tem acesso de proprietário para migrar e carregar os dados. A API recebe somente o papel restrito `estoque_portfolio_app`.

## Contas fictícias

| E-mail | Papel |
| --- | --- |
| `visitante@portfolio.example.com` | Consulta pelo botão público. |
| `admin@portfolio.example.com` | Administração, sem papel operacional. |
| `farmacia@portfolio.example.com` | Farmácia: cadastros, entradas, saídas e estornos. |
| `enfermagem@portfolio.example.com` | Enfermagem: saídas com destino. |
| `pendente@portfolio.example.com` | Sem liberação. |
| `inativo@portfolio.example.com` | Consulta desativada. |

A senha das contas de equipe é `PORTFOLIO_SENHA_EQUIPE`, no arquivo local `.env.portfolio`. Mantenha esse arquivo privado. Para renovar a senha da equipe e invalidar as sessões anteriores, execute a partir da raiz do projeto.

~~~powershell
.\iniciar-portfolio.ps1 -RotacionarEquipe
~~~

O visitante continua disponível pelo botão público com acesso de consulta.

## Dados e reinicialização

A carga cria seis contas, nove categorias, quatro destinos, oito medicamentos, seis materiais, dezoito lotes e cinquenta e três movimentações. Cada saldo é reconciliado com entradas menos saídas. Há lote vencido, vencendo no dia da criação, zerado e material sem validade. Não há pacientes ou dados clínicos.

As datas são relativas à primeira carga e envelhecem normalmente. Uma reinicialização mantém validades e registros. A inicialização aplica às contas de equipe a senha configurada para a demonstração. A carga só aceita banco vazio ou demonstração identificada; recusa dados desconhecidos. Não há limpeza automática. Uma falha na carga reverte a transação inteira.

## Parar e diagnosticar

Parar preservando dados:

```powershell
docker compose --env-file .env.portfolio -f compose.portfolio.yaml stop
```

Consultar estado e logs:

```powershell
docker compose --env-file .env.portfolio -f compose.portfolio.yaml ps -a
docker compose --env-file .env.portfolio -f compose.portfolio.yaml logs --tail 60 inicializar sistema
```

Execute novamente `iniciar-portfolio.ps1` para voltar a abrir. Não remova volumes durante a apresentação.

## Conferência visual

No navegador, pelo responsável pelo projeto:

1. Entre pelo botão de demonstração, sem cadastrar conta.
2. Confira Visão geral, Medicamentos, Materiais, Lotes e Histórico; teste busca e paginação.
3. Reduza a janela para celular e confira menu, campos e tabelas.
4. Confira que o visitante não vê ações de cadastro, entrada, saída ou gestão de usuários.
5. Em apresentação guiada, registre uma entrada e uma saída. No Histórico, use o perfil Farmacêutico para estornar a saída e confira o motivo, o vínculo e a devolução ao saldo.

## Publicar a demonstração

O [repositório de portfólio](https://github.com/FabianoVega/Estoque_Hospitalar) reúne o código, as capturas e o vídeo. Use uma base dedicada com os dados fictícios para disponibilizar o aplicativo fora do computador local.

Para um endereço externo, a hospedagem precisa receber a API, o build do frontend e um PostgreSQL dedicado. O `Dockerfile` já reúne frontend e API. O `render.yaml` existente é um ponto de partida para publicação manual, mas **não inicializa os dados do portfólio**. Prepare banco `estoque_portfolio`, migrações, carga e papel restrito antes de ativar `ESTOQUE_PORTFOLIO=1` na API. O serviço web não deve executar a inicialização nem receber a senha do proprietário.

O Compose publica apenas no próprio computador. Um endereço público com HTTPS ainda está pendente. A CI valida mudanças; publicação contínua ainda não está configurada.
