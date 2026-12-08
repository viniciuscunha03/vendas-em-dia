# Como ligar um CRM ou ERP novo

Para a Lumina. Guia curto para levar o Vendas em Dia a um sistema que não é o Bling. O que foi aprendido no Bling está aqui em forma genérica. O desenho dos dados está em `implantacao/formato-de-pedidos.md`.

## 1. O que o adaptador precisa entregar

Um arquivo novo na pasta `scripts/fontes/`, feito a partir do adaptador-modelo comentado (modelo.py, na mesma pasta). Ele entrega uma lista de registros de fonte, montados sempre pela função `registro()` do pacote. Só isso. Não grava arquivo, não calcula nada e não decide o que conta como venda.

Por pedido, o mínimo: código do pedido, data, valor total, situação e código do cliente no sistema (ou o nome, se não houver código). Opcional: tipo de pessoa, telefone, e-mail e cidade.

Depois de pronto, registre o nome em ADAPTADORES, no arquivo de entrada do pacote de fontes, e escreva um teste que compare a saída com a dos outros adaptadores para os mesmos pedidos (veja `testes/test_fontes.py`).

## 2. De onde vêm os dados

Três jeitos, do mais protegido para o mais simples:

1. API lida pelo computador da empresa (como o adaptador bling_api). É o modo protegido: o dado pessoal não passa pelo modelo de IA. Use HTTPS com verificação de certificado, só biblioteca padrão do Python, e guarde credenciais só em `privado/`, gravadas por um script que a própria pessoa roda no terminal.
2. Arquivo exportado (CSV). Serve para qualquer sistema. No modo protegido, o arquivo vai para `privado/importar/` e é convertido pelo `atualizar_pedidos.py importar-csv`. O agente só vê as contagens.
3. Conector do sistema dentro do Claude (como o conector do Bling). É o modo simples: tudo que o conector devolve passa pelo modelo, inclusive nome e documento.

## 3. O que mapear em cada conta

- Situações de pedido: código e nome de cada uma, e o que significa na empresa. Vai para situacoes_validas e situacoes_canceladas na aba Config.
- Filtros: vendedor, loja ou canal, se a rotina cobre só uma parte das vendas.
- Campo de tipo de pessoa: como o sistema escreve (F e J, PF e PJ, física e jurídica).
- Onde ficam telefone, e-mail e cidade do cliente: na listagem de pedidos ou só no cadastro do cliente (uma consulta a mais por cliente).

## 4. Armadilhas aprendidas no Bling, em forma genérica

- Paginação sem total. Muitos sistemas não dizem quantas páginas existem, e o sinal de "há mais" pode mentir. Pare quando a página vier com menos registros que o limite, ou vazia.
- Limite por página e por intervalo de datas. Peça páginas pequenas e intervalos que o sistema aceita inteiros. Resultado parcial tem de ser recusado, não aproveitado.
- Limite de requisições. Respeite o limite por segundo e por dia, espere quando o sistema pedir (resposta 429) e não repita chamada com erro em laço: alguns sistemas bloqueiam o endereço por excesso de erro.
- Documento sempre junto. É comum o cliente vir inteiro, com CPF ou CNPJ, sem como pedir só uma parte. O adaptador ignora o campo e a função `registro()` não tem lugar para ele.
- Situação que muda por conta. Os códigos de situação são diferentes em cada empresa, e há empresa em que pedido de loja virtual nunca sai da situação inicial. Não filtre situação na consulta: traga tudo e deixe a aba Config decidir, para situação esquecida virar aviso.
- Cancelamento depois da leitura. A leitura do que é novo busca pela data do pedido e não vê cancelamento de pedido antigo. Refaça a leitura completa a cada 30 dias.
- Filtro com valor zero ou vazio pode ser ignorado pelo sistema e devolver tudo. Recuse esses valores.
- Datas em formato único. Converta tudo para AAAA-MM-DD antes de pedir.
- Sem "última compra por cliente". O caminho é sempre listar os pedidos da janela e agrupar por cliente, que é o que os scripts fazem.
- Token com prazo. Credencial de API vence. Renove sozinho quando der e, quando não der, diga em linguagem simples que a pessoa precisa conectar de novo.

## 5. Lista de verificação

1. O adaptador usa só `registro()` e nunca lê o campo de documento.
2. O teste de adaptadores passa: mesmos pedidos, mesmo formato interno que o CSV e o Bling.
3. A paginação para por página menor que o limite, e a página cheia seguida de página vazia funciona.
4. Erro de rede, certificado inválido, credencial vencida e limite de requisições viram mensagem simples, sem rastro do Python, e nunca desligam a verificação de certificado.
5. As situações da conta estão na aba Config, conferidas com o dono.
6. No modo protegido, rode os testes de privacidade (`testes/test_privacidade.py`) com dados de mentira que imitem o sistema novo, e um servidor falso como o `testes/servidor_bling_falso.py`.
7. A primeira leitura real foi feita com a Lumina presente, e o número de pedidos bateu com o sistema de origem em um mês conferido a mão.
8. O que não foi confirmado na documentação do sistema está marcado como "a confirmar no primeiro uso real" no guia da fonte.
