# Meu plano — Estoque hospitalar

**Objetivo:** concluir uma primeira versão para um único hospital e portfólio, sem ampliar o projeto a cada etapa.

**Base deste acompanhamento:** 26/10/2026. Perfis atualizados em 27/10/2026. A lista técnica completa está em [TODO.md](C:/Users/VEGA/Desktop/OpenAi/TODO.md), que foi preservada.

## As decisões que já tomamos

| Decisão | Situação real |
| --- | --- |
| A pessoa cria a conta, mas aguarda liberação do administrador para acessar as rotas de negócio. | Código salvo e testes diretos aprovados em 27/10/2026; conferência HTTP pendente. |
| O administrador atribui o perfil adequado. A pessoa não escolhe os próprios privilégios. | Aprovado; falta fechar as regras e os testes. |
| Teremos Administrador, Farmacêutico, Enfermagem e Consulta. Consulta apenas visualiza as telas de negócio e gera relatórios autorizados. | Consulta incluído na API; leitura do histórico configurada para os quatro perfis liberados e os 12 testes diretos de estoque passaram. Relatórios e validação HTTP continuam pendentes. |
| Teremos uma tela para o administrador liberar contas e atribuir perfis. | Planejado para o frontend; nenhuma tela criada neste bloco. |
| Vamos usar PostgreSQL. | Aprovado; a aplicação ainda usa SQLite. |
| Primeiro atender um hospital e concluir o portfólio. | Escopo definido; sem multi-tenancy ou microsserviços agora. |

## Como ler os estados

- **Pendente:** precisa ser feito e verificado.
- **Adiado por mim:** depende de uma escolha que preferi deixar para depois.
- **Existe no código:** a implementação foi identificada; isso não equivale a testes atuais aprovados.
- **A reconferir:** existem testes ou verificações anteriores, mas o estado atual precisa de nova execução.

As caixas abaixo começam desmarcadas porque estas etapas ainda não foram confirmadas como concluídas. Se você marcar algo pessoalmente no painel, isso significa **“fiz; falta conferir”**, não certificação técnica. As marcações pessoais não atualizam automaticamente este arquivo nem o TODO técnico.

## 1. Concluir a primeira versão

### Próximo passo: acesso só depois da aprovação

- [ ] **M1 · Cadastro aguardando liberação** — prioridade alta.
  - A conta nova não deve acessar estoque, resumo ou outras rotas de negócio.
  - A barreira deve funcionar também por requisição direta à API, não apenas na tela.
  - Definir a representação de aprovação pendente e desativação, sem misturar estado da conta com profissão.
  - Conferir o comportamento no login e em `/auth/me`, com mensagens adequadas.

- [ ] **M2 · Cada perfil com o acesso certo** — prioridade alta.
  - Concluir a matriz de administrador, farmacêutico, enfermagem, consulta e usuário sem função, com verificação de cada ação no backend.
  - Consulta não pode cadastrar, editar, excluir, movimentar estoque nem administrar contas; apenas visualizar as telas de negócio e gerar relatórios autorizados.
  - Preparar a tela administrativa para listar usuários, atribuir perfis e liberar/desativar contas. Não abrir promoção de administradores pela rota atual.
  - Administrar contas não concede automaticamente a função de farmacêutico.
  - Conferir liberação, mudança de função, desativação e tokens já emitidos.
  - Rejeitar tentativas de escolher `admin`, `ativo` ou `funcao` pelo cadastro público.

- [ ] **M3 · Preparar o primeiro administrador** — adiado por mim.
  - Escolher a conta antes de qualquer promoção.
  - Usar um procedimento controlado; não abrir promoção de administrador no cadastro público.
  - Esta escolha está adiada e não foi feita por suposição.

- [ ] **M4 · Regras e testes falando a mesma língua** — prioridade alta.
  - Alinhar os dados dos testes à política de senha aprovada, sem mudar a política silenciosamente.
  - A senha-base dos testes já foi corrigida para atender à regra atual; a expectativa de cadastro também passou a ser inativa.
  - Salvar testes permanentes das funções recentes: administração, busca por nome e filtros de lotes.
  - Em 27/10/2026 passaram os 24 testes diretos salvos e oito verificações adicionais temporárias. Os quatro testes HTTP ficaram parados no primeiro caso e foram interrompidos após 20 segundos; essa parte segue inconclusiva.
  - Não usar resultados anteriores como prova de que tudo passa hoje.

- [ ] **M5 · Conseguir executar seguindo o README** — prioridade alta.
  - Registrar as dependências e versões compatíveis do backend.
  - Atualizar comandos, endpoints, limitações e instruções de execução.
  - O README hoje referencia um `requirements.txt` que não foi encontrado na revisão.

- [ ] **M6 · Preparar o PostgreSQL** — planejado.
  - Escolher instalação local ou contêiner com o usuário.
  - Configurar conexão e driver sem credenciais no código; aplicação e Alembic devem usar a configuração correta.
  - Rever o código específico de SQLite, tipos, limites de saldo e convenção das datas.
  - Verificar as migrações em PostgreSQL de teste vazio antes de transferir dados.

- [ ] **M7 · Migrar com segurança, primeiro numa cópia** — planejado.
  - Inventariar e fazer backup do SQLite antes da transferência.
  - Ensaiar a cópia, preservando usuários, hashes, vínculos, movimentações e saldos.
  - Conferir sequências de IDs e executar testes de integração no PostgreSQL.
  - Testar duas saídas disputando saldo, reenvio da mesma chave, conflitos e rollback no novo banco.
  - Definir restauração/retorno antes da troca efetiva. Downgrade não substitui backup.
  - Não apagar nem migrar o banco original sem confirmar o plano.

- [ ] **M8 · Fechar o fluxo completo com o frontend** — conferência em tela depois.
  - Login → medicamento → lote → entrada → saída → saldo e histórico.
  - Coordenar a experiência da conta aguardando liberação.
  - Corrigir os problemas encontrados na integração antes de adicionar recursos opcionais.

## 2. Preparar a publicação

- [ ] **P1 · Segredos e configuração de produção**.
  - Validar chave JWT e configurações obrigatórias ao iniciar, sem imprimir segredos.
  - Configurar HTTPS e a comunicação frontend/backend; o proxy do Vite é apenas de desenvolvimento.

- [ ] **P2 · Proteger o login e manter senhas compatíveis**.
  - Limitar tentativas automatizadas e avaliar limites para cadastro/operações expostas.
  - Resolver a manutenção/compatibilidade de Passlib e bcrypt, preservando a verificação dos hashes existentes.

- [ ] **P3 · Revisar o repositório antes de torná-lo público**.
  - `banco.db` apareceu em `HEAD` na revisão, embora sua remoção esteja preparada.
  - `.gitignore` não remove versões anteriores.
  - Revisar sem presumir vazamento público e sem reescrever histórico sem autorização.

- [ ] **P4 · Guardar logs e alterações de acesso com segurança**.
  - Definir onde os logs ficam, por quanto tempo e quem pode consultar.
  - Guardar auditoria de mudanças de acesso: ator, conta, mudança, instante e resultado.
  - Não registrar senhas, tokens ou dados desnecessários.

- [ ] **P5 · Conseguir recuperar os dados**.
  - Definir cópias protegidas, rotina e recuperação do PostgreSQL.
  - Ensaiar a restauração; ter um arquivo de backup não comprova recuperação.

- [ ] **P6 · Conferir desempenho e sessões**.
  - Corrigir as rotas `async def` que ainda usam banco síncrono.
  - Uniformizar falhas de abertura/fechamento de sessões e limites de transação.
  - Medir consultas e concorrência no PostgreSQL com volume representativo antes de escolher novos índices ou cache.

## 3. Antes de usar no hospital de verdade

- [ ] **H1 · Validar o cadastro de medicamentos e a regra de validade**.
  - Conferir catálogo, unidades e identificação com os responsáveis pelo processo.
  - A saída permitida com aviso no dia do vencimento é uma regra provisória do protótipo, não aprovação clínica.

- [ ] **H2 · Corrigir lançamentos sem apagar o histórico**.
  - Definir e implementar o fluxo de correção acordado, com motivo e rastreabilidade.
  - Não apagar nem falsificar uma movimentação para corrigir saldo.

- [ ] **H3 · Validar a operação com os responsáveis**.
  - Conferir permissões, recuperação de dados e operação antes de introduzir dados reais.
  - Funcionar no portfólio não significa estar aprovado para uso hospitalar.

## Funcionalidades solicitadas

- [ ] Cadastrar e listar categorias, incluindo injetáveis, suspensões, comprimidos, materiais e outras opções, para seleção no cadastro do item. Nomes sugeridos "Categorias de itens" para o submenu e "Categoria" para o campo, sujeitos à confirmação. Solicitado em 17/11/2026 e detalhado em 19/11/2026.
- [ ] Selecionar um local cadastrado em cada saída de estoque, como enfermaria, recepção ou posto de enfermagem, e guardar o destino junto da movimentação. Solicitado em 17/11/2026 e detalhado em 19/11/2026.
- [ ] Cadastrar e listar os locais de destino utilizados nas saídas. Nomes sugeridos "Locais de destino" para o submenu e "Local de destino" para o campo, sujeitos à confirmação. Solicitado em 19/11/2026.
- [ ] Criar um menu lateral expansível que agrupe os cadastros de categorias e locais de destino. Nome sugerido "Cadastros", sujeito à confirmação. Solicitado em 19/11/2026.
- [ ] Filtrar a listagem de itens por tipo/categoria. Solicitado em 19/11/2026.
- [ ] Incluir materiais de consumo e definir seus campos de cadastro, considerando nome, categoria, unidade de controle e especificações próprias de cada material. Organização da tela e campos em definição. Solicitado em 19/11/2026.

## A base que já construímos

**Estado: existe no código.** A lista técnica descreve a evidência e as pendências; esta seção não certifica o funcionamento atual.

- Cadastro, login, hash de senha e token com identificação/expiração.
- Verificação de usuário ativo e dependências de permissão.
- Cadastro, consulta, alteração, exclusão e busca de medicamentos.
- Lotes, filtros de validade/saldo e resumo de estoque.
- Entradas e saídas com atualização condicional do saldo, transação e chave contra duplicação.
- Restrições de banco e migrações com proteção do histórico.
- Rotas de administração, tratamento de erros e identificação de requisições.
- Testes de funções e testes HTTP de perfil presentes; resultados atuais a reconferir.

## Deixar para uma necessidade real

- Extrair gradualmente as regras de estoque para serviços, preservando contratos e transações.
- Multi-tenancy, microsserviços, filas, cache e relatórios extras não são requisitos imediatos para fechar o fluxo atual.

## Regra de acompanhamento

Este chat organiza a lista. O chat original continua o desenvolvimento do backend. Atualizar este resumo com base no TODO técnico e em evidências, sem inventar porcentagens, datas de entrega ou resultados de testes.
