# Meu plano de estoque hospitalar

## O que já funciona na API

| Área | Resultado |
| --- | --- |
| Acesso | A conta nasce pendente. O administrador atribui o perfil. Cada alteração fica registrada com autor, conta, estado anterior e novo estado. |
| Estoque | Medicamentos e materiais têm lotes e saldo. Por exemplo, um material pode ser uma luva tamanho M em pares, com categoria Luvas. |
| Saídas | Farmacêutico e enfermagem escolhem um local ativo. O histórico mostra quem movimentou, quanto saiu e para onde foi. |
| Segurança do saldo | Se duas pessoas disputam as últimas unidades, o PostgreSQL confirma somente o que cabe no estoque. Repetir uma operação com a mesma chave reapresenta o registro. |
| Migração | Uma versão de teste com histórico e saldo anteriores foi atualizada e conferida. A demonstração segue identificada pela tag `v0.1.0-demo.1`. |

## O próximo bloco em tela

- [ ] Mostrar que a conta está aguardando liberação e preparar a tela administrativa de permissões.
- [ ] Integrar o menu **Cadastros** e as telas **Categorias de itens** e **Locais de destino**.
- [ ] Mostrar medicamentos e materiais com filtros de grupo e categoria.
- [ ] Registrar a saída com destino, mostrar o aviso de validade e consultar o histórico.
- [ ] Testar o fluxo em uma instalação separada antes de atualizar a demonstração.

O contrato da API e os comandos de execução estão no [README](README.md). Veja as validações técnicas e o que fica para a publicação no [TODO](TODO.md).
