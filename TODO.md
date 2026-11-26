# Pendências do projeto de estoque

Atualizado em 24/11/2026. O escopo desta entrega é o backend para um hospital, com PostgreSQL como banco-alvo. A demonstração anterior está marcada com a tag `v0.1.0-demo.1`.

## Backend concluído para integração

- [x] Cadastro público pendente até a aprovação, com privilégios definidos no servidor.
- [x] Administrador gerencia acessos. Administrador e farmacêutico gerenciam categorias e locais de destino. Farmacêutico gerencia medicamentos, materiais, lotes e entradas. Saídas são autorizadas para farmacêutico e enfermagem. Consulta tem acesso de leitura.
- [x] Aprovação, mudança de perfil e desativação, com auditoria persistente da alteração. O teste HTTP confirmou reversão da mudança quando a auditoria falha e bloqueio do token enquanto a conta está desativada.
- [x] Categorias por grupo e locais de destino cadastráveis. Registros inativos permanecem identificáveis e ficam fora das listas padrão.
- [x] Materiais com unidade de controle, especificação opcional e categoria. Listagem de itens com filtros de grupo, categoria e nome.
- [x] Destino exigido em novas saídas. O destino aparece no histórico e faz parte da comparação usada em reenvios. Movimentações antigas sem destino foram preservadas no ensaio.
- [x] Limite de saldo compatível com `Integer` no PostgreSQL, validação de validade no fuso do hospital e transação única para saldo e histórico.
- [x] Ensaio da migração `68af68a200c1` em SQLite temporário e PostgreSQL descartável, incluindo banco vazio, atualização com registros fictícios antigos e checagem Alembic.
- [x] Fluxo HTTP no PostgreSQL com papel restrito. Testados bloqueio de alteração direta do histórico, duas saídas concorrentes para o mesmo lote e reenvio simultâneo com a mesma chave.
- [x] Validação da configuração, limite de login e cadastro por origem e por processo, mensagens de falha com código de atendimento e compatibilidade com hash bcrypt legado.
- [x] Atualização pontual das versões de FastAPI e Starlette por avisos oficiais. Instruções para reproduzir o ambiente, aplicar permissões e integrar a API no README. [FastAPI](https://github.com/fastapi/fastapi/security/advisories/GHSA-f56c-v883-vx8r) e [Starlette](https://github.com/Kludex/starlette/security/advisories/GHSA-82w8-qh3p-5jfq).
- [x] Substituição de python-jose por PyJWT após aviso da base PyPA. O formato dos tokens HS256 foi preservado. [Aviso da PyPA](https://github.com/pypa/advisory-database/blob/main/vulns/python-jose/PYSEC-2026-4298.yaml).
- [x] Suíte final de 41 testes aprovada em ambiente virtual novo, incluindo PostgreSQL descartável. A consulta à base PyPI via `pip-audit` em 24/11/2026 encontrou zero avisos para as versões instaladas nesse ensaio.

## Frontend e demonstração

- [x] Integrar a tela administrativa de usuários com liberação e atribuição de perfil.
- [x] Exibir a tela de conta aguardando liberação a partir de `ACESSO_NAO_LIBERADO`.
- [x] Adicionar o menu expansível **Cadastros** com **Categorias de itens** e **Locais de destino**.
- [x] Exibir o grupo, a categoria e os filtros no estoque. Integrar o formulário de materiais e as unidades de controle.
- [x] Selecionar o local de destino na saída, reutilizar o UUID em reenvios e mostrar o destino no histórico.
- [ ] Conferir em tela o fluxo completo com os quatro perfis e a conta pendente.
- [ ] Reduzir o pacote inicial do frontend, que ainda gera aviso de tamanho no build. As seções já são carregadas sob demanda.

## Antes de atualizar o ambiente de demonstração ou publicar

- [ ] Fazer o backup e ensaiar a restauração do PostgreSQL do ambiente de destino. Conferir usuários, lotes, saldos, vínculos e histórico.
- [ ] Migrar o banco de destino em janela acordada e reaplicar os privilégios do papel da aplicação. Preparar o primeiro administrador por procedimento controlado em instalações novas.
- [ ] Definir HTTPS, proxy confiável, limites compartilhados quando houver vários processos e tamanho máximo de requisição.
- [ ] Definir acesso e retenção de logs e backups. Revisar as revisões antigas do Git antes de abrir o repositório, pois o SQLite fazia parte do histórico.
- [ ] Medir latência e concorrência em volume representativo do hospital.

## Evolução depois da demonstração

- [ ] Validar com o hospital os campos, as unidades, as categorias e a regra de validade dos itens.
- [ ] Definir estorno de movimentações com motivo e trilha de auditoria.
- [ ] Definir relatórios e filtros autorizados para o perfil Consulta.
- [ ] Validar rotina de recuperação e operação antes de cadastrar dados reais.
