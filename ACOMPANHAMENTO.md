# Meu plano de estoque hospitalar

## Preparação para portfólio

A demonstração usa um ambiente exclusivo, iniciado por `iniciar-portfolio.ps1`, com dados fictícios e visitante somente para consulta. Veja a [apresentação para recrutadores](docs/APRESENTACAO_PUBLICA.md) e o [guia de execução e conferência](docs/DEMONSTRACAO.md). Endereço externo e validação visual continuam pendentes. A CI está preparada em arquivo e só executará no GitHub após o envio.

## O que já funciona na API

| Área | Resultado |
| --- | --- |
| Acesso | Na homologação, o cadastro começa pela confirmação do e-mail por código. A conta nasce pendente após definir nome e senha. O administrador atribui o perfil e libera o acesso com registro em auditoria. |
| Estoque | Medicamentos e materiais têm lotes e saldo. Por exemplo, um material pode ser uma luva tamanho M em pares, com categoria Luvas. |
| Saídas | Farmacêutico e enfermagem escolhem um local ativo. O histórico mostra quem movimentou, quanto saiu e para onde foi. |
| Segurança do saldo | Se duas pessoas disputam as últimas unidades, o PostgreSQL confirma somente o que cabe no estoque. Repetir uma operação com a mesma chave reapresenta o registro. |
| Migração | Uma versão de teste com histórico e saldo anteriores foi atualizada e conferida. A demonstração segue identificada pela tag `v0.1.0-demo.1`. |

## O próximo bloco em tela

- [x] Mostrar que a conta está aguardando liberação e integrar a tela administrativa de permissões.
- [x] Integrar o código por e-mail ao cadastro de homologação. A tela administrativa mostra quais e-mails foram confirmados.
- [x] Integrar o menu **Cadastros** e as telas **Categorias de itens** e **Locais de destino**.
- [x] Mostrar medicamentos e materiais com filtros de grupo e categoria.
- [x] Registrar entradas e saídas com destino, preservar a chave em reenvios, mostrar o aviso de validade e consultar o histórico.
- [ ] Testar o fluxo em uma instalação separada antes de atualizar a demonstração.

Em 24/11/2026, o frontend passou a consultar o resumo real. A ficha de materiais tem categoria, unidade de controle e especificação; lotes de material admitem validade ausente. O perfil `/auth/me` também informa `admin` para orientar a navegação, mantendo a autorização no servidor.

As tentativas de movimentação sem resposta confirmada são preservadas no `sessionStorage`, por usuário e aba, sem token ou senha. Antes de fechar a aba, é necessário confirmar a operação ou conferir o histórico. Os campos de descrição devem conter apenas informações operacionais.

A partir deste bloco, a conferência no navegador fica com o usuário; o agente realiza build, testes automatizados e revisão do código.

O contrato da API e os comandos de execução estão no [README](README.md). Veja as validações técnicas e o que fica para a publicação no [TODO](TODO.md).
