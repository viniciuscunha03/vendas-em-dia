# Sistema visual do painel

Tudo mora nas variáveis do topo de `web/estilo.css`. Uma tela nova usa só esses valores.

**Tipografia.** Fonte do sistema (nada baixado). Cinco tamanhos: `--t-meta` 13 (rótulo, hora, metadado), `--t-corpo` 16 (texto e campos; 16 evita o zoom do celular), `--t-item` 18 (título de seção ou de folha), `--t-tela` 22 (título da tela e números do topo), `--t-heroi` 28 (o Agora, o relógio e os números do mês). Três pesos: 400 texto, 600 rótulo e item, 750 título e número. O peso forte é raro de propósito.

**Espaço.** Escala de 4: `--e1` 4, `--e2` 8, `--e3` 12, `--e4` 16, `--e5` 24, `--e6` 32. Alvo de toque `--alvo` 44.

**Superfícies.** Página em `--fundo`; conteúdo em `--papel`, sem borda; `--faixa` para o que fica rebaixado (colunas do funil, filtros, controle segmentado). Só uma superfície elevada: `--elevado` com `--sombra`, usada no cartão Agora, nas folhas e nos avisos flutuantes. Separação por espaço e fundo primeiro; linha fina `--traco` só entre itens de lista. Borda só em campo de formulário (`--campo`, 3:1 contra o papel).

**Forma.** Um raio, `--raio` 12. Uma sombra. Movimento: `--rapido` 160 ms e `--medio` 220 ms, todos desligados com reduzir movimento.

**Cor.** `--acao` pinta só a ação principal de cada tela ou cartão (botão cheio). `--destaque` serve a texto de link, item ativo e foco. Secundárias são `.bt.quieto` (texto em destaque, fundo só ao passar). Estados, com parcimônia e sempre com texto ou ícone: `--urgente` (triângulo), `--feito` (visto), `--fixo` para compromisso marcado (ícone de agenda). Contraste medido: texto 4,5:1 ou mais em todas as combinações de fundo, nos dois temas.

**Ícones.** Um só estilo: traço de 2 px, cantos redondos, 24 de grade, em `ICONES` de `web/js/01-base.js`.

**Tema escuro.** Os mesmos papéis com valores próprios: o botão principal usa um verde azulado médio com texto branco (5:1), e não o tom claro de link, para não parecer desativado; `--faixa` fica mais escura que o papel, para os cartões continuarem por cima.

**Estados.** Carregando: barra fina no alto depois de 200 ms. Vazio: `.vazio` com título curto e uma frase. Erro: mesmo formato com "Tentar de novo". Sucesso: aviso com Desfazer.

**Reuniões e combinados.** Estado da reunião em `.est` (ícone e palavra, nunca só cor). Falantes na leitura com `--destaque` (empresa), `--feito` e `--tinta` (clientes), sempre com o nome escrito. Trecho que gerou item em `--destaque-fundo`; trecho de destino com contorno de 3 px em `--destaque`; busca com `mark` no mesmo par. Combinado é uma linha com a marca de cumprido de 44 px, a mesma do Hoje.

**Barra de baixo (celular).** Seis abas: Hoje, Caixa, Agenda, Reuniões, Clientes, Funil. O resto fica no Mais do topo. Rótulo em `--t-meta`, numa linha só; abaixo de 375 px cai para 12 px para caber até em 320 px.
