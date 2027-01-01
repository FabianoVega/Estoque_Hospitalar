# Estoque hospitalar

**Medicamentos e materiais, da entrada à distribuição.**

Esse Projeto foi criado para resolver um problema real do hospital local onde eu moro, inicialmente o controle de medicamentos, materiais e suas movimentações era feito via excel e ate mesmo em papel, apresentei a ideia do sistema e criei um MVP simples para apresentar, a avaliação foi satisfatória e foi pedido para adicionar novas funções, no inicio apenas havia controle de medicamentos, porem foi solicitado a adição de materiais e criação de uma tela para criar os locais de saida, esse sistema foi criado com base minha experiencia em suporte, então eu consigo saber as dificuldades dos usuários mesmo antes de liberar o sistema, o resultado é um sistema intuitivo, fácil de se localizar e seguro para o usuario.

Link do video de visao geral do sistema e construção: https://youtu.be/85lomGYff1U

Inicialmente por ser um projeto autoral o sistema se encontra com servidor em minha maquina e sem domínio, mas futuramente quero criar um domínio e trabalhar com multi-tenant para quem sabe atender outros hospitais

## O problema

Um saldo isolado não explica o que aconteceu com um item. A proposta é acompanhar cada lote, sua validade e suas movimentações, identificando o usuário responsável e o local de destino da saída.

## Funcionalidades disponíveis

- Medicamentos e materiais com categorias, unidades de controle e especificações.
- Lotes, validades e saldos, incluindo consulta de estoque vencido e vencendo no dia.
- Entradas e saídas com destino obrigatório na distribuição.
- Histórico por lote e filtros para localizar itens e movimentações.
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
4. **Histórico:** acompanhe uma entrada e uma distribuição para uma unidade fictícia.
5. **Decisão técnica:** explique como uma operação repetida e duas retiradas simultâneas são tratadas, usando os testes como evidência.


