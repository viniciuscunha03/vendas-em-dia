# Evolução do painel: guia da Lumina

O agente de cada cliente pode melhorar o painel de três jeitos, do mais seguro para o mais livre. Este guia diz como acompanhar isso, como voltar atrás e como levar uma melhoria para o modelo de todos os clientes.

| Camada | O que o agente faz | Onde fica o rastro |
|---|---|---|
| 1. Aparência | Muda opções (blocos, ordem, cor, letra, títulos, impressão) pelo `painel_config.py`. Não toca em código | `painel/config.json` e `painel/historico-config.jsonl` |
| 2. Código, com trilho | Altera só o `scripts/painel.py`, pelo `painel_versoes.py`: guardar, conferir, prévia, promover ou restaurar, registrar | `painel/versoes/` e `painel/alteracoes.md` |
| 3. Ideias | Anota o que não pôde ou não conseguiu fazer, e toda mudança promovida | `painel/ideias.md` |

## Como ler os arquivos de cada cliente

- `painel/alteracoes.md`: uma linha por mudança de código que valeu. Traz a data, o pedido nas palavras do vendedor, o que mudou, a versão anterior e a versão nova. Os nomes das versões são data e hora (AAAAMMDD-HHMMSS).
- `painel/ideias.md`: uma linha por ideia. Os tipos são: pedido que o painel não pode atender (fere regra fixa), pedido que o agente não conseguiu atender (reprovou no conferir ou faltou dado), sugestão, e mudança feita neste cliente.
- `painel/historico-config.jsonl`: uma linha por ajuste de aparência, com a configuração de antes e a de depois.
- `python3 scripts/painel_versoes.py listar`: todas as versões guardadas. Tipo "tentativa" é código que foi descartado em um restaurar: vale olhar para entender o que o agente tentou.
- `python3 scripts/painel_versoes.py situacao --json`: diz se há mudança pela metade e traz a impressão digital do `testes/test_painel_regras.py` e do `scripts/painel_versoes.py`. Compare com a do modelo. Se for diferente, alguém mexeu no que não podia: troque os dois arquivos pelos do modelo e rode o conferir.

Na visita de acompanhamento, leia os três arquivos e pergunte ao vendedor se as mudanças ajudaram.

## Como restaurar uma versão

1. `python3 scripts/painel_versoes.py listar` e escolha a versão pela data e pela descrição.
2. `python3 scripts/painel_versoes.py restaurar --versao <nome da versão>`. O arquivo volta byte a byte. O código que estava no lugar é guardado antes, e nenhuma versão é apagada.
3. `python3 scripts/painel_versoes.py conferir` para confirmar que o painel restaurado passa.
4. Para voltar só a aparência: `python3 scripts/painel_config.py desfazer` (uma mudança por vez) ou `python3 scripts/painel_config.py padrao`.

## Como levar uma melhoria para o modelo

1. Ache a linha em `painel/alteracoes.md` e compare a versão anterior com a versão nova (os dois arquivos estão em `painel/versoes/`).
2. Leia a mudança como revisão de código: escape, nenhuma conta, nenhum recurso de fora, texto em linguagem simples.
3. Aplique no `scripts/painel.py` do modelo. Se a mudança merece virar opção de aparência, acrescente a chave na parte de configuração do `painel.py`.
4. Atualize os testes do modelo: `testes/test_painel.py` e `testes/test_painel_config.py`. Se a mudança altera o HTML de fábrica, atualize também o arquivo de referência em `testes/referencia/`.
5. Rode a suíte inteira (`python3 -m unittest discover`) e o ensaio (`python3 testes/ensaio.py`).
6. Regra fixa nova entra em `testes/test_painel_regras.py`, junto com uma mutação em `testes/test_painel_mutacao.py` que prove que a regra reprova.
7. Para ideias do tipo "não pode": são decisão de produto. Leve ao dono do produto antes de mexer em qualquer regra.

## Como desligar a evolução pelo agente

Há duas chaves, e basta uma dizer "não" para o agente só anotar ideias:

- Na ficha da empresa (`referencias/perfil-da-empresa.md`, seção 11): na linha de `evolucao_do_painel_pelo_agente`, troque "sim" por "não".
- Na configuração: `python3 scripts/painel_config.py mudar evolucao_do_painel_pelo_agente nao`.

Para ligar de novo, volte a ficha para "sim" e rode `python3 scripts/painel_config.py mudar evolucao_do_painel_pelo_agente sim --pela-lumina`. O agente não usa essa opção, e nem o desfazer nem o padrao religam a chave. Com a evolução desligada, os ajustes de aparência e o restaurar continuam funcionando.

## O que o conferir garante, e o que não garante

O conferir roda as regras fixas (`testes/test_painel_regras.py`) e os testes do painel. As regras fixas valem para qualquer versão do `painel.py`: nenhum recurso de fora; nenhum formulário, campo ou link de envio; JavaScript sem rede; escape em todos os campos; nenhum CPF ou CNPJ; faixa de protótipo; hora de geração; avisos visíveis; números iguais aos recebidos e nenhum número que não veio pronto; só módulos permitidos; um arquivo só, em `saidas/`; nenhuma leitura da base ou dos pedidos; entrada ausente ou quebrada vira aviso.

Limites: as regras olham o código e o HTML, não um navegador de verdade. Elas pegam erro e descuido, não um código escrito de propósito para enganar o teste. Um número de 1 a 9 calculado pelo painel passa, porque se confunde com numeração de itens. E os testes do painel de fábrica (`testes/test_painel.py`) reprovam mudança que tire ou reordene os blocos de fábrica: nesses casos o agente restaura e a ideia vem para a Lumina. Desde a versão 0.2, o `.claude/settings.json` do projeto nega ao agente editar os testes de regras fixas, o teste de mutação, o `painel_versoes.py` e os scripts de proteção do modo protegido. Outros arquivos ainda podem ser editados se a pessoa aprovar o pedido de permissão. No modo protegido, as regras fixas também rodam sobre o painel decifrado (`testes/test_painel_cifrado.py`), e a prévia sai cifrada.
