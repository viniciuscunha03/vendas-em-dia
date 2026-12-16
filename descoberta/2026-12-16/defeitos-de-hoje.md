# Defeitos do painel de hoje, achados na descoberta (16/12/2026)

Os de 1 a 8 foram reproduzidos pelo revisor às 04h28. Não foram corrigidos, porque esta sessão não muda código. Recomendamos corrigir primeiro o defeito 1; o Vini decide a ordem.

1. **Quem pediu para não ser chamado ainda pode aparecer no Hoje** como "Proposta enviada há N dias". O servidor barra o envio, mas a sugestão aparece (`painel/servidor/nucleo.py`, bloco das propostas paradas). Corrigir primeiro.
2. Dois envios iguais seguidos do e-mail novo da ficha saem os dois e criam duas conversas.
3. Fechar o e-mail no meio apaga o texto sem perguntar.
4. Depois de enviar o e-mail prometido, a ficha segue mandando enviar, e ele fica atrasado.
5. Ver no funil abre na última aba usada, não na do cliente.
6. Confirmar a reunião da Aurora troca o próximo passo sobre as 50 caixas por "Enviar tabela". O problema segue urgente em Tarefas.
7. O rascunho da Rita promete tabela em anexo, e o painel não anexa (texto do exemplo).
8. A reunião da Aurora sugere a etapa Proposta enviada sem proposta enviada (análise de exemplo).
9. Na Sala: pergunta com três opções vira dois botões errados ("todos, alguns" e "nenhum"), e duas perguntas de 08/12 já respondidas voltaram a aparecer (a volta foi vista nos recados de 15/12; não reproduzida).
