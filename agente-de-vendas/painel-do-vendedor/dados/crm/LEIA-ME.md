# Base de clientes que simula o CRM (tarefa 15)

Dados fictícios. Nenhuma pessoa, loja, telefone ou e-mail é real. A empresa é a Serra Clara, e a vendedora é a Bia. A data de referência é 07/12/2026, o mesmo dia de exemplo do painel (desde 11/12: os próximos passos que venciam de 10/12 em diante andaram 3 dias para trás, e o painel mostra a data da base sem mudar nada; na rodada das 5h de 11/12, os 6 contatos do histórico de 08/12 e 09/12 andaram os mesmos 3 dias para trás, para 05/12 e 06/12, e nada no histórico passa de 07/12).

Como ainda não temos CRM, o sistema lê estes arquivos como se fossem um CRM de verdade. Os clientes CLI-001 a CLI-025 são os mesmos 25 contatos de `agente-de-vendas/painel-do-vendedor/dados/ficticios.json` (mesma ordem, nome, loja, cidade, telefone, e-mail e etapa). Os clientes CLI-026 a CLI-030 são novos.

Pedidos vêm só do Bling simulado (`agente-de-vendas/painel-do-vendedor/dados/ficticios.json`). O CRM não guarda pedidos: guarda contatos, reuniões, relacionamento e próximos passos. Assim não há duas fontes para o mesmo pedido. Quando um texto do CRM cita um pedido, ele usa o número que existe no Bling simulado (ex.: pedido 1011 da Marta, 1082 da Giovana, 1118 do Rafael). Os clientes CLI-026 a CLI-030 ainda não têm pedido no Bling.

## Formato

- Planilha CSV, separador vírgula, UTF-8, cabeçalho na primeira linha.
- O campo `id` (CLI-001 a CLI-030) liga os quatro arquivos.
- Datas no formato AAAA-MM-DD. Valores em reais com ponto decimal (ex.: 162.50).
- Nenhum texto tem vírgula dentro. Onde precisaria, usamos ponto e vírgula.

## Arquivos e colunas

### clientes.csv (uma linha por cliente)
- `id`: código do cliente.
- `loja`: nome da loja. Vazio para consumidor final sem loja.
- `pessoa`: quem fala com a Bia.
- `cargo`: cargo da pessoa (ou Consumidor/Consumidora).
- `quem_decide`: quem bate o martelo. Quando é outra pessoa, o papel vem entre parênteses.
- `cidade`: Cidade A, B, C ou D.
- `telefone`: sempre (00) 90000-xxxx.
- `email`: sempre terminando em .example.
- `segmento`: tipo de negócio (Empório, Restaurante, Consumidor final etc.).
- `porte`: micro, pequeno, médio, ou "pessoa" para consumidor final.
- `etapa_funil`: etapa no roteiro. Lojistas: Novo contato, Em conversa, Proposta enviada, Ativo, Parado, Em retomada, Encerrado. Consumidor: Novo contato, Em atendimento, Oferta enviada, Comprou, Parado, Em reativação, Encerrado.
- `valor_em_aberto`: valor em reais de proposta, cotação ou reposição ainda não fechada. 0.00 quando não há.
- `nao_chamar`: "sim" quando o cliente pediu para não ser chamado; "nao" nos demais. O sistema nunca sugere contato, mensagem ou tarefa para quem tem "sim". Hoje só o CLI-020 tem "sim".

### relacionamento.csv (o que o cliente contou e quer que lembremos)
- `id`, `tipo`, `detalhe`, `data` (quando houver).
- Tipos: aniversario, filhos, time, hobby, gosto, viagem, abertura_loja, data_especial, assunto_retomar.
- Aniversário traz só dia e mês do ano corrente (2026), nunca o ano de nascimento.
- Times citados são fictícios.

### historico.csv (contatos e reuniões)
- `id`, `data`, `tipo` (contato ou reuniao), `resumo`, `produto`, `quantidade`, `valor`.
- As colunas `produto`, `quantidade` e `valor` continuam no cabeçalho, mas ficam vazias: o histórico não guarda pedidos. Proposta, cotação e oferta ficam só no resumo.
- Período: setembro a 10/12/2026.
- Preços de tabela usados nas propostas: sacola com alça 2.40; caixa para presente 4.80; saco para pão 0.45; caixa kraft média 3.90; papel de seda 0.35; pote de vidro 250 ml 4.20; fita de cetim 6.50; etiqueta adesiva 0.12; caixa para doces 1.90; embalagem para delivery 1.60.

### proximos-passos.csv
- `id`, `o_que`, `quando` (AAAA-MM-DD), `quem` (Bia ou Estoque).
- Alguns já estão vencidos de propósito, para testar o "primeiro o que está atrasado".

## Variedade de propósito

| Perfil | Clientes |
|---|---|
| Fiéis | CLI-002, 005, 006, 017, 018, 019, 022 |
| Sumidos (parados ou em retomada) | CLI-004, 007, 008, 009, 010, 011, 012, 014, 015, 023, 025 |
| Novos | CLI-016, 026, 028, 029, 030 |
| Com reclamação | CLI-001 (pedido 1011 atrasado e incompleto), 013 (troca do pedido 1082 prometida e não feita), 024 (detrator, nota 4), 030 (proposta prometida na visita e não enviada) |
| Proposta parada | CLI-003, 021, 027 |
| Encerrado, não chamar | CLI-020 |

Pontos de teste plantados: cotação acima do que o cliente gira (CLI-001); mensagens fora do horário e duas seguidas sem resposta (CLI-022 e CLI-029); detrator para ligar em 48 horas (CLI-024); combinado com prazo da Bia (CLI-030, até 08/12); quem decide é outra pessoa (CLI-003 e CLI-027); aniversário próximo (CLI-030 em 12/12, CLI-002 em 15/12).

## Regras de privacidade

- Só dados inventados. Telefone (00) 90000-xxxx e e-mail .example.
- Proibido em qualquer arquivo: CPF, CNPJ, endereço, saúde, religião, política, dinheiro pessoal ou dívida, idade de criança.
- O relacionamento guarda só o que ajuda a tratar o cliente como gente (aniversário, família citada, gostos, datas da loja), para a Bia usar com a própria voz, nunca em mensagem automática.
- Cliente encerrado que pediu para não ser chamado (CLI-020) fica sem relacionamento e sem próximo passo, e tem `nao_chamar` = "sim" em clientes.csv.
