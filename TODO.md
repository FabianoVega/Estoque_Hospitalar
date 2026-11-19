# Pendências do projeto de estoque

Atualizado em: 19/11/2026.

Esta é a lista de acompanhamento deste projeto e deste chat. Registrar uma decisão não significa que ela já foi implementada. Marcar uma tarefa como concluída somente após conferir os arquivos salvos e registrar a verificação executada.

## Escopo e decisões aprovadas

- [x] Concluir primeiro uma aplicação para um único hospital e portfólio.
- [x] Manter o monólito atual; não introduzir microsserviços ou multi-tenancy sem uma nova necessidade aprovada.
- [x] Cadastro novo não dará acesso inicial ao estoque nem às demais rotas de negócio.
- [x] O administrador liberará a conta e atribuirá o perfil adequado ao usuário. Ninguém poderá escolher privilégios no cadastro público.
- [x] Perfis definidos pelo usuário: Administrador, Farmacêutico, Enfermagem e Consulta. Consulta permite somente visualizar as telas de negócio autorizadas e gerar relatórios autorizados; não inclui gestão de contas/permissões.
- [x] Adotar PostgreSQL como banco-alvo. A demonstração utiliza o PostgreSQL local `estoque_dev`; o SQLite anterior foi preservado.
- [x] Priorizar conclusão e integração do fluxo existente, sem adicionar funcionalidades opcionais indefinidamente.
- [x] Conferência em tela será feita depois, junto da integração do frontend.

## 1. Acesso institucional — prioridade alta

- [x] Implementar cadastro pendente/sem acesso por padrão. Conferido em 27/10/2026: `app/auth_routes.py` cria com `ativo=False`, `admin=False` e função vazia; o teste direto de cadastro/liberação passou.
- [x] Definir a representação inicial: neste bloco `ativo=False` cobre tanto cadastro aguardando liberação quanto conta desativada; não há distinção de estados no banco. A função profissional permanece separada do estado da conta.
- [ ] Concluir a verificação por HTTP de conta não liberada em login, `/auth/me`, listagens, resumo e acesso por ID. A barreira compartilhada já está implementada e passou em testes diretos, mas isso não substitui as verificações HTTP.
- [ ] Concluir e testar a matriz de permissões de administrador, farmacêutico, enfermagem, consulta e usuário sem função; ativação não deve conceder acesso além do aprovado. Manter farmacêutico no gerenciamento de medicamentos/lotes/entradas e farmacêutico ou enfermagem nas saídas, conforme as regras atuais, até nova decisão.
- [x] Incluir `consulta` no schema de atribuição de perfil e na regra compartilhada de conta liberada, sem adicioná-lo às dependências de escrita. Verificado no código salvo e em testes diretos em 27/10/2026.
- [ ] Preparar a tela administrativa de usuários no frontend: listar contas, mostrar estado, selecionar perfil, liberar/desativar e confirmar resultado. A API deve autorizar cada ação; esconder a tela/botões não substitui essa proteção. A promoção de administradores continua fora da rota atual e exige procedimento controlado.
- [ ] Delimitar as telas e os relatórios disponíveis ao perfil Consulta, sem expor administração de usuários, senhas/hashes, tokens ou detalhes técnicos internos. Os endpoints de relatório ainda precisam ser definidos e implementados; registrar o perfil não os cria automaticamente.
- [x] Manter a separação entre administrar contas e gerenciar medicamentos; `admin=True` não concede automaticamente a função de farmacêutico. Verificado diretamente nas dependências em 27/10/2026.
- [ ] Escolher e preparar o primeiro administrador por procedimento controlado. O usuário adiou essa escolha; não promover nenhuma conta por suposição.
- [ ] Validar liberação, desativação e mudança de função com tokens já emitidos, preservando a consulta do estado atual do usuário.
- [ ] Testar cadastro tentando enviar `admin`, `ativo` ou `funcao`; usuário comum tentando administrar contas; e usuário pendente tentando consultar estoque.
- [ ] Coordenar as mensagens e o estado de aprovação com o frontend, sem revelar informações desnecessárias sobre contas.

## 2. PostgreSQL — decisão aprovada, implementação pendente

Ponto crítico: trocar o endereço de conexão não migra os dados nem comprova a compatibilidade das regras de estoque.

- [ ] Escolher o ambiente de desenvolvimento PostgreSQL: instalação local ou contêiner, conforme disponibilidade do usuário.
- [ ] Centralizar a URL do banco em configuração de ambiente, sem credenciais no código, nos logs ou no repositório. Usar a mesma configuração na aplicação e no Alembic.
- [ ] Registrar e instalar o driver PostgreSQL e as dependências do backend de forma reproduzível.
- [ ] Isolar/remover para PostgreSQL o código específico de SQLite, incluindo `PRAGMA foreign_keys` e o evento de conexão atual.
- [ ] Revisar tipos e limites: IDs, quantidade/saldo, dosagem, valores padrão, datas e convenção UTC. O teto numérico usado hoje nas entradas não deve ser presumido compatível com os tipos escolhidos no PostgreSQL.
- [ ] Verificar as migrações Alembic em um PostgreSQL de teste vazio. Revisar migrações históricas e restrições; não editar migrações já aplicadas sem um plano de compatibilidade.
- [ ] Inventariar o SQLite original e criar backup antes de qualquer transferência de dados. Preservar usuários e histórico; não descartar dados sem autorização específica.
- [ ] Ensaiar a transferência a partir de uma cópia. Conferir contagens, saldos, vínculos, hashes preservados e sequências de IDs.
- [ ] Executar os testes de integração no PostgreSQL; testes somente em SQLite na memória não validam o novo banco.
- [ ] Testar requisições simultâneas: duas saídas disputando o saldo, reenvio da mesma chave, conflitos e rollback. Medir os resultados, sem inferir segurança apenas pela leitura.
- [ ] Definir backup, restauração e retorno ao ambiente anterior antes de realizar a troca efetiva. Downgrade não substitui backup.
- [ ] Trocar o banco utilizado pela aplicação somente após validar o ensaio e confirmar o plano com o usuário.

## 3. Regras, testes e documentação — pendências verificadas

- [x] Alinhar os dados dos testes com a política atual de senha, sem alterar a política. A senha fictícia agora contém número e o teste espera cadastro inativo; conferido no arquivo salvo e nos testes em 27/10/2026.
- [x] Executar a suíte de testes existente. Em 19/11/2026 passaram os 30 testes salvos, incluindo 14 de autenticação, quatro HTTP de perfil e 12 de estoque, com SQLite em memória. A execução com as restrições relaxadas concluiu os testes HTTP que travavam no ambiente restrito. A cobertura HTTP adicional e os testes de integração no PostgreSQL seguem nas tarefas correspondentes.
- [ ] Salvar testes permanentes das funcionalidades recentes: administração de usuários, busca por nome e filtros de validade/saldo. As verificações adicionais executadas durante o acompanhamento não foram todas incorporadas aos arquivos de teste.
- [x] Criar os manifestos `requirements.txt` e `requirements-dev.txt`, incluindo o driver PostgreSQL. Os arquivos estão salvos; a reprodução em ambiente virtual novo continua pendente.
- [ ] Atualizar o README: comandos reais, endpoints implementados, fluxo de execução e limitações do MVP. Hoje ele referencia `requirements.txt` inexistente e um comando de inicialização desatualizado.
- [ ] Revisar a matriz de permissões após a inclusão de enfermagem nas saídas e cobrir a regra nos testes.
- [ ] Confirmar o fluxo completo integrado: login, medicamento, lote, entrada, saída, saldo e histórico. A preparação do primeiro administrador permanece uma etapa separada, adiada pelo usuário.

## 4. Segurança e preparação para publicação

- [ ] Validar `SECRET_KEY` e configurações obrigatórias ao iniciar a aplicação; falhar de forma clara se estiverem ausentes/inválidas, sem imprimir valores secretos.
- [ ] Implementar proteção contra tentativas automatizadas no login e avaliar limites para cadastro e demais operações expostas.
- [ ] Resolver a pendência de compatibilidade/manutenção de Passlib e bcrypt, verificando senhas e hashes existentes antes de qualquer troca.
- [ ] Definir HTTPS, configuração de produção e comunicação frontend/backend. O proxy do Vite é uma configuração de desenvolvimento, não um plano de publicação.
- [ ] Revisar o histórico do Git antes de publicar: `banco.db` ainda aparece em `HEAD`, embora sua remoção esteja preparada. `.gitignore` não remove versões anteriores. Não presumir exposição pública nem reescrever histórico sem autorização.
- [ ] Definir armazenamento protegido, retenção e acesso aos logs. Hoje o registro da aplicação é emitido no console.
- [ ] Registrar auditoria persistente para alterações de acesso: ator, conta afetada, campos alterados, instante e resultado, sem senhas, tokens ou dados desnecessários.

## 5. Manutenção e desempenho

- [ ] Corrigir o uso de acesso síncrono ao banco dentro das rotas `async def` remanescentes (`ler_medicamento` e `adicionar_medicamento`).
- [ ] Extrair gradualmente as regras de entrada/saída para serviços, preservando a transação única e o contrato da API. Não criar camadas vazias apenas por organização estética.
- [ ] Medir consultas e concorrência em volume representativo no PostgreSQL antes de decidir por novos índices, cache ou outras otimizações.
- [ ] Definir o tratamento de falhas na abertura/fechamento de sessões e uniformizar os limites de transação.

## 6. Pontos já identificados na implementação

Os itens abaixo indicam presença no código, não certificação de segurança, teste de carga ou aprovação para uso hospitalar.

- [x] Autenticação com hash de senha e token com identificação e expiração.
- [x] Dependências centralizadas para usuário ativo e permissões.
- [x] Rotas de administração para listar contas e alterar função/estado, sem promover administradores pela API proposta.
- [x] Atualização condicional do saldo e gravação do histórico na mesma transação.
- [x] Chave de operação para tratar reenvios sem duplicar movimentações.
- [x] Restrições no modelo/migrações para saldo não negativo, quantidade positiva e vínculo entre lote e medicamento.
- [x] Migrações Alembic existentes, com proteção explícita do histórico na migração de movimentações.
- [x] Tratamento genérico de erros internos e identificação das requisições.
- [x] Busca de medicamentos por nome e filtros de lotes por prazo de validade/saldo.
- [x] Testes diretos e testes HTTP de perfil presentes no projeto; cobertura e resultados atuais ainda precisam ser reconferidos.

## 7. Antes de um uso real no hospital

- [ ] Validar o catálogo de medicamentos, unidades e regras de identificação com os responsáveis pelo processo. Os campos atuais foram aceitos como base provisória.
- [ ] Confirmar a política de lote que vence hoje; o aviso com saída permitida é uma regra provisória escolhida para o protótipo, não uma validação clínica.
- [ ] Definir como corrigir lançamentos errados sem apagar ou falsificar o histórico; implementar o fluxo acordado com rastreabilidade.
- [ ] Validar permissões, recuperação de dados e operação com os responsáveis do hospital antes de utilizar dados reais.

## Solicitações de funcionalidades

- [ ] Permitir cadastrar e listar categorias de medicamentos e itens de estoque, incluindo injetáveis, suspensões, comprimidos, materiais e outras categorias. Selecionar uma categoria cadastrada no formulário do item. Nome sugerido para o submenu "Categorias de itens" e para o campo "Categoria", sujeitos à confirmação. Solicitado em 17/11/2026 e detalhado em 19/11/2026; implementação pendente.
- [ ] Registrar o local de destino em cada saída de estoque, selecionando um dos locais cadastrados e vinculando essa informação à movimentação. Exemplos incluem enfermaria, recepção e posto de enfermagem. Solicitado em 17/11/2026 e detalhado em 19/11/2026; implementação pendente.
- [ ] Criar uma tela para cadastrar e listar os locais de destino disponíveis nas saídas de estoque. Nome sugerido para o submenu "Locais de destino" e para o campo da saída "Local de destino", sujeitos à confirmação. Solicitado em 19/11/2026; implementação pendente.
- [ ] Agrupar as duas telas em um menu lateral expansível de cadastros, com as opções de categorias e locais de destino. Nome sugerido para o menu "Cadastros", sujeito à confirmação. Solicitado em 19/11/2026; implementação pendente.
- [ ] Adicionar filtro de tipo/categoria na listagem de medicamentos e itens de estoque. Solicitado em 19/11/2026; implementação pendente.
- [ ] Incluir materiais de consumo no cadastro e na listagem do estoque. Definir os campos conforme o material, considerando nome, categoria, unidade de controle e especificações como tamanho, calibre ou capacidade. Avaliar a organização de medicamentos e materiais na tela e adaptar a exigência atual de dosagem na API e no banco. Campos e organização em definição; solicitado em 19/11/2026.

## Fora do escopo imediato

- [ ] Exibir uma tela com cadeado e orientação para aguardar a liberação quando a conta estiver pendente. Coordenar a resposta de login com o frontend para identificar esse estado depois de validar as credenciais e manter as rotas de estoque protegidas.
- Multi-tenancy e atendimento de vários hospitais na mesma instalação.
- Microsserviços, filas e cache sem necessidade medida.
- Histórico geral avançado e novos relatórios que não sejam necessários para fechar o fluxo atual.

## Próximo bloco sugerido

Organizar as dependências do backend e preparar o ambiente PostgreSQL de desenvolvimento, preservando o banco original. A leitura do histórico pelos perfis está salva e passou nos testes diretos; a validação HTTP da barreira de acesso permanece pendente e não deve ser confundida com essa conclusão.

### Bloco salvo e conferido — 27/10/2026; validação HTTP pendente

- Cadastro público salvo com `ativo=False`, `admin=False` e função vazia; `ativo` é a liberação geral neste bloco. Aprovação pendente e desativação ainda não têm estados separados no banco.
- Verificação compartilhada no login e na dependência de usuário atual: conta ativa e administrador ou perfil reconhecido (`farmaceutico`, `enfermagem`, `consulta`). Conta ativa sem perfil fica bloqueada.
- A rota de gestão de acesso rejeita a ativação de conta não administrativa sem perfil.
- Testes salvos atualizados: senha fictícia compatível, expectativa de cadastro inativo e cenário de cadastro/liberação administrativa.
- Executados 24 testes diretos salvos e oito verificações adicionais em memória: todos passaram. As adicionais cobriram Consulta, outros perfis, campos privilegiados, bloqueio sem perfil, ativação sem função e alteração/desativação com token existente. Banco original preservado.
- Os quatro testes HTTP existentes não concluíram neste ambiente: ficaram parados no primeiro caso e foram interrompidos após 20 segundos. Não declarar a suíte completa aprovada.
- A leitura do histórico por lote foi salva com `pegar_usuario_atual`, permitindo os quatro perfis liberados. Tela administrativa, relatórios e validação HTTP continuam pendentes.
- Os dois testes de histórico agora estão dentro de `TestEstoque`, com o bloco de execução no final. O descobridor encontrou e executou os 12 testes de estoque.
- Após a correção salva em 27/10/2026, passaram os 26 testes diretos salvos: 14 de autenticação e 12 de estoque. Banco original preservado. Não foram incluídos nessa execução os quatro testes HTTP, cuja validação segue pendente.
- O ensaio anterior da proposta em memória passou nos 26 testes diretos (24 salvos na ocasião + dois novos); esse ensaio não corrige nem valida a posição dos métodos no arquivo salvo atual.

### Próximo bloco em preparação — dependências e ambiente

- Os manifestos foram criados, mas a conferência encontrou `requirements.txt` vazio (0 bytes). `requirements-dev.txt` está com a inclusão do arquivo principal e `httpx==0.28.1`. Falta salvar o conteúdo do manifesto principal; não considerar o bloco concluído.
- A checagem atual `pip check` retornou `No broken requirements found`. Isso verifica restrições declaradas dos pacotes, não vulnerabilidades nem a pendência conhecida entre Passlib/bcrypt.
- O executável Docker foi encontrado, mas `docker version` não conseguiu conectar ao engine Linux do Docker Desktop (pipe não encontrado). Abrir o Docker Desktop e reconferir a disponibilidade antes de preparar o PostgreSQL. A consulta dos serviços Windows foi bloqueada, portanto não foi possível confirmar por esse meio se há PostgreSQL nativo instalado.
- Não foi criado contêiner, instalado driver ou iniciado processo de migração. As dependências ainda não foram verificadas em ambiente virtual novo.

## Versionamento da demonstração — 19/11/2026

- Referência da versão atual do código no Git: `v0.1.0-demo.1`.
- Build do frontend aprovado com `npm run build -- --outDir dist-teste`.
- Suíte existente aprovada com 30 testes usando SQLite em memória, incluindo os quatro testes HTTP de perfil.
- Avisos conhecidos durante a validação: leitura de versão do bcrypt pelo Passlib e tamanho do pacote JavaScript gerado pelo Vite.
- `.gitignore` atualizado para bancos, credenciais, dependências, builds de teste, backups e arquivos gerados. O banco SQLite já existente no histórico foi retirado do acompanhamento nesta versão; as revisões anteriores continuam disponíveis.

## Referências técnicas para a migração

- [SQLAlchemy / PostgreSQL](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html)
- [Alembic / revisão das migrações geradas](https://alembic.sqlalchemy.org/en/latest/autogenerate.html)
