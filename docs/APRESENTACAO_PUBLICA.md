# Estoque hospitalar

**Medicamentos e materiais, da entrada à distribuição.**

Projeto de portfólio de Fabiano Vega para exercitar desenvolvimento com separação de ambientes, regras de acesso, migrações e validação automatizada. Código-fonte no [GitHub](https://github.com/FabianoVega/Estoque_Hospitalar).

## O problema

Um saldo isolado não explica o que aconteceu com um item. A proposta é acompanhar cada lote, sua validade e suas movimentações, identificando o usuário responsável e o local de destino da saída.

## Funcionalidades disponíveis

- Medicamentos e materiais com categorias, unidades de controle e especificações.
- Lotes, validades e saldos, incluindo consulta de estoque vencido e vencendo no dia.
- Entradas e saídas com destino obrigatório na distribuição.
- Histórico por lote, filtros e estornos com motivo, responsável e vínculo com o lançamento original.
- Perfis de administração, farmácia, enfermagem e consulta; liberação de contas e auditoria de alterações de acesso.
- Confirmação de e-mail configurável no cadastro, exercitada em homologação com captura local de mensagens.

## Decisões técnicas

**Integridade do estoque:** saldo e histórico são confirmados juntos. O PostgreSQL controla disputas pelo mesmo lote. A chave de operação permite reapresentar uma movimentação quando a resposta se perde, evitando uma nova baixa pelo mesmo envio.

**Permissões no servidor:** o menu acompanha o perfil, e a API verifica a autorização em cada operação. A administração não recebe automaticamente o papel de farmacêutico.

**Demonstração isolada:** dados fictícios em banco e volume próprios. O visitante consulta sem cadastro. As credenciais operacionais ficam com o responsável pelo projeto.

**Evolução verificável:** banco versionado com Alembic, testes de regras de negócio, HTTP e contratos do frontend. A integração com PostgreSQL verifica migrações, permissões e concorrência.

## Tecnologias

Python · FastAPI · SQLAlchemy · PostgreSQL · Alembic · React · TypeScript · Material UI · Vite · Docker Compose · GitHub Actions.

## Roteiro de três minutos

1. **Visão geral:** compare saldo não vencido, vencido e vencendo hoje.
2. **Medicamentos e materiais:** mostre os campos próprios de cada tipo de item.
3. **Lotes:** localize um item com dois lotes e explique a rastreabilidade por validade.
4. **Histórico:** acompanhe uma saída para uma unidade fictícia e o estorno que recompõe o saldo.
5. **Decisão técnica:** explique como uma operação repetida e duas retiradas simultâneas são tratadas, usando os testes como evidência.

## Estado

Demonstração local com dados fictícios. Relatórios e um endereço público estável para a aplicação são evoluções futuras.

## Previsão de consumo

Ao agregar consumo por item e data, exclua as saídas originais que foram estornadas e as movimentações de estorno, identificadas por `estorno_de_id`. Uma saída de cinco unidades na segunda, estornada na terça, fica fora do consumo dos dois dias.
