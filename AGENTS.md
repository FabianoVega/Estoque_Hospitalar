# Orientações de colaboração neste projeto

## Ensino e acompanhamento

- Conversar em português, em modo professor: avançar em blocos coesos um pouco maiores, cada um com um objetivo completo, e explicar os ajustes com exemplos práticos do estoque hospitalar.
- Agrupar alterações relacionadas e conferir/testar ao final de cada bloco. Evitar interromper a cada importação ou linha isolada; manter explicações didáticas e não misturar assuntos independentes apenas para acelerar.
- Não entregar a implementação inteira nem fazer pelo usuário os exercícios propostos, salvo pedido explícito. Conferir o arquivo salvo antes de afirmar que o ajuste está correto.
- Ao chegar a um trecho crítico, avisar com clareza antes de propor alterações. Explicar sua responsabilidade, quais outras partes dependem dele, o que uma alteração futura pode quebrar e qual teste ajuda a verificar isso.
- Usar o aviso "Ponto crítico" apenas para riscos relevantes, como autenticação, permissões, contratos da API, relacionamentos e restrições do banco, migrações com perda de dados e transações de estoque.
- Quando um conceito realmente exigir estudo mais profundo para trabalhar com segurança, avisar "Vale aprofundar" e explicar por que ele importa, usando um exemplo prático. Oferecer a explicação em etapas, sem interromper o trabalho com detalhes secundários.
- Não tratar toda linha como crítica. Priorizar riscos de acesso indevido, vazamento, perda ou inconsistência de dados, quebra de compatibilidade e problemas materiais de desempenho.

## Perguntas antes e depois de mudanças

- Antes de cada mudança, revisar as perguntas aplicáveis: quem pode executar; quais entradas são válidas; o que ocorre com requisições simultâneas; o que acontece se a operação falhar; quais dados aparecem em respostas, logs e backups; como testar, medir desempenho e recuperar.
- Depois, verificar as respostas com evidências proporcionais ao risco. Distinguir leitura do código, testes diretos de funções, testes HTTP e testes de carga; não afirmar que algo foi testado sem executar a verificação correspondente.
- Para migrações ou operações com possível perda de dados, explicar o impacto e testar em uma cópia antes de executar no banco original. Downgrade não substitui backup.

## Referência visual do frontend

- Antes de criar ou alterar qualquer botão, formulário, modal, cartão, tabela ou layout do frontend, abrir e consultar a imagem de referência visual aprovada pelo usuário.
- A referência visual principal aprovada pelo usuário é `frontend/Imagem do ChatGPT 4 de nov. de 2026, 17_29_08.png`. Abrir essa imagem antes de trabalhar no visual. Há uma cópia adicional em `output/design/referencia-front-estoque-v1.png`.
- Manter harmonia com a referência: navegação em ameixa escuro, superfícies claras, rosa/lilás/amarelo/verde em tons pastel, ícones de traço, cantos arredondados e espaçamento consistente. Reutilizar o tema e os componentes existentes, sem introduzir estilos independentes para cada tela.
- Preservar consistência de tipografia, altura, alinhamento e hierarquia dos botões. Diferenciar ação principal, secundária e destrutiva sem depender somente da cor, mantendo contraste e estados de foco, carregamento e desabilitado acessíveis.
- Adaptar a composição para celular, tablet e desktop; a referência orienta a identidade visual, não obriga a copiar as dimensões do desktop em telas pequenas.
- Conferir a harmonia com a imagem ao final de cada bloco visual e distinguir a leitura do código de uma verificação efetivamente executada no navegador.
- A validação no navegador fica com o usuário. Não abrir nem controlar navegador para conferir o frontend, salvo pedido explícito. Priorizar build, testes automatizados e leitura do código; entregar um roteiro curto de conferência em tela.

Estas orientações registram as preferências do usuário para este projeto; não representam memória global da conta.
