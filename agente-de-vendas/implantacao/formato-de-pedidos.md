# Formato interno de pedidos

Para a Lumina. Este é o único desenho de pedido que a lista do dia, o placar, o resumo e o painel conhecem. Cada fonte (Bling pelo conector, Bling pela API, CSV, ou um sistema novo) tem um adaptador na pasta `scripts/fontes/` que converte o que o sistema entrega para este formato. Trocar de sistema é trocar de adaptador: os scripts da rotina não mudam.

## Duas etapas, dois desenhos

1. Registro de fonte. É o que o adaptador entrega, só na memória do computador, e pode trazer dado pessoal. É montado sempre pela função `registro()` do pacote de fontes, que não tem campo para documento: CPF e CNPJ não entram nem por engano. Quando um nome ou telefone traz algo com formato de CPF ou CNPJ, esse trecho é tirado.
2. Pedido no formato interno. É o que os scripts usam e o que fica em `dados/pedidos/`.

## Registro de fonte

| Campo | Obrigatório | O que é |
|---|---|---|
| id | sim, para tirar repetido | Código do pedido no sistema de origem |
| data | sim | Data do pedido, AAAA-MM-DD ou DD/MM/AAAA |
| total | não (sem valor vira R$ 0,00 com aviso) | Valor total, número ou texto com vírgula |
| situacao | não (sem situação conta como válido, com aviso) | Código ou texto da situação, como o sistema manda |
| cliente.id_origem | sim, ou o nome | Código do cliente no sistema de origem |
| cliente.nome | sim, se não houver id_origem | Nome ou razão social |
| cliente.tipo_pessoa | não | F, J ou vazio. Estrangeiro e outros viram vazio |
| cliente.telefone, cliente.email, cliente.cidade | não | Contato do cliente, usado só no painel com senha |

## Pedido no formato interno

| Campo | Modo simples | Modo protegido |
|---|---|---|
| id | código do pedido | código do pedido |
| data | AAAA-MM-DD | AAAA-MM-DD |
| total | número | número |
| situacao | texto | texto |
| contato_id | código do cliente no sistema de origem | código interno (C0042) |
| cliente | nome do cliente | o mesmo código interno |
| tipo_pessoa | F, J ou vazio | F, J ou vazio |

No modo protegido, nenhum campo deste desenho identifica uma pessoa. O nome, o telefone, o e-mail e a cidade ficam só em `privado/pessoas.json`, ligados ao código. O código não muda de uma leitura para outra: o cliente é reconhecido pelo código no sistema de origem (ou, sem ele, pelo nome).

## Arquivo de página

A leitura local (modo protegido) e a importação de CSV gravam uma página por arquivo em `dados/pedidos/`:

```
{"_meta": {"formato": "vendas-em-dia/pedidos", "versao": 1, "fonte": "bling_api",
           "modo_dados": "protegido", "registros": 2, "pagina_atual": 1, "has_more": false},
 "pedidos": [{"id": "9001", "data": "2026-11-30", "total": 1092.5, "situacao": "9",
              "contato_id": "C0042", "cliente": "C0042", "tipo_pessoa": "J"}]}
```

- `pagina_atual` só aparece na varredura completa. É o que a conferência de páginas faltando usa.
- `has_more` diz se a página veio cheia.
- Os scripts continuam lendo, sem mudança, as páginas antigas do conector (`{"_meta": ..., "data": [...]}`) e arquivos CSV. Os dois passam pelo adaptador na hora da leitura e viram este mesmo desenho.
- Arquivo cujo nome começa com `_` é rascunho e não é lido.
- Pedido repetido (mesmo id) em dois arquivos: vale a leitura mais nova.

## Versão do formato

O campo `versao` muda só se o desenho mudar. Arquivo de versão diferente é recusado com a orientação de refazer a leitura completa.
