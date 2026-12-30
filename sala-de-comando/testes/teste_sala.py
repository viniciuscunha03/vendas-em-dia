"""Teste da Sala de comando com conexões simuladas (GitHub e tarefas agendadas falsos).
Uso: python3 sala-de-comando/testes/teste_sala.py  (precisa do Playwright com Chromium)
Capturas em /tmp/sala-*.png. Falha se a página der erro de script.
"""
import json, asyncio, re
from playwright.async_api import async_playwright
import os
repo=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
PAGINA="file://"+os.path.join(repo,"sala-de-comando","index.html")
lista=open(repo+"/lista-de-melhorias.md",encoding="utf-8").read()
# Tarefa de teste: estado "esperando o Vini" com "revisor" e "em construção" depois (deve ir para Esperando)
lista+="\n### 99. Tarefa de teste da Sala\n- Agente: sessao\n- Estado: esperando o Vini (aprovada pelo revisor; antes estava em construção)\n- Objetivo: teste.\n- Etapas:\n  1. Uma etapa\n"
# C3 Gestão: tarefa 14 fixa no teste (a real é renomeada para não ser lida)
lista=lista.replace("### 14. ","### 14x. ",1)+("\n### 14. Redesenho de teste\n- Agente: sessao\n- Estado: em construção. Sobras esperando o Vini.\n"
 "- Telas aprovadas pelo Vini em 10/12: Sala (tarefa 4), Clientes, Agenda, Início, Tarefas, Caixa de entrada, Reuniões, Funil, Propostas, Bem-estar, Números do mês e Conexões.\n"
 "- Telas com mudança nova esperando o Vini: Números do mês, Conexões.\n"
 "- Rodada de teste: nota da vendedora para Agenda: 4\n"
 "\n### 97. Construção com parte esperando\n- Agente: sessao\n- Estado: em construção (a parte 1 está esperando o Vini)\n- Objetivo: teste.\n"
 "\n### 90. Parte com etapas\n- Agente: sessao\n- Estado: em construção. Etapa 8 esperando o Vini (21/12, aprovada). Etapa 4 esperando o Vini (20/12). Antes: etapa 2 esperando o Vini.\n- Objetivo: teste.\n"
 "\n### 91. Etapas marcadas na lista\n- Agente: sessao\n- Estado: em construção.\n- Objetivo: teste.\n- Etapas (escritas em 18/12):\n  1. Primeira (feito 18/12: pronta)\n  2. Segunda, em partes. Falta: o resto\n  3. Terceira: feita em 17/12\n"
 "\n### 96. Construção com histórico\n- Agente: sessao\n- Estado: em construção (falta a etapa 2). Antes: esperando o Vini na etapa 1.\n- Objetivo: teste.\n"
 "\n### 95. Faltas com espera\n- Agente: sessao\n- Estado: em construção desde 08/12. Faltam as etapas 5 e 7; a 12 (feita em 08/12) espera o revisor. Etapas 4 e 6 aprovadas.\n- Objetivo: teste.\n"
 "\n### 94. Falta com parêntese\n- Agente: sessao\n- Estado: em construção. Mudanças aprovadas pelo Vini em 11/12. Falta o item 2 e as sobras (e-mail em branco, Agenda). (histórico em outro arquivo)\n- Objetivo: teste.\n"
 "\n### 92. Esperando com resto\n- Agente: sessao\n- Estado: esperando o Vini também no tema escuro conferido e na Sala rápida, tarefa segue em construção (Revisor 11/12: APROVADO).\n- Objetivo: teste.\n"
 "\n### 93. Travada de teste\n- Agente: sessao\n- Estado: travada desde 10/12\n- Pergunta ao Vini: Posso usar a conta de teste?\n- Objetivo: teste.\n"
 "\n### 98. Revisão antiga de teste\n- Agente: construtor\n- Estado: em revisão (desde 08/12)\n- Objetivo: teste.\n")
import datetime
from zoneinfo import ZoneInfo
BR=ZoneInfo("America/Sao_Paulo")
# A Sala usa sempre a data e a hora de Brasília, qualquer que seja o fuso da máquina
HOJE=datetime.datetime.now(BR).date().isoformat()
ONTEM=(datetime.datetime.now(BR).date()-datetime.timedelta(days=1)).isoformat()
recado_ontem="# Recados\n\n## 00:02 para Sessão\n\nAprovado pelo Vini: tarefa 92 (Esperando com resto).\n\nEstado: lido na sessão das 04h\n\n## 00:02 para Sessão\n\nAprovado pelo Vini: parte pronta da tarefa 90 (Parte com etapas): Etapa 2. O resto da tarefa segue em construção.\n\nEstado: lido na sessão das 04h\n"
# Registro de hoje parecido com o real: várias linhas por agente na mesma rodada, minutos acumulados
def linha(rod,ag,tar,feitas,total,hora,mins,ini): return json.dumps({"data":HOJE,"rodada":rod,"agente":ag,"tarefa":tar,"etapas_concluidas":feitas,"etapas_total":total,"hora":hora,"agora":"Passo "+str(feitas)+" de "+ag,"testes":"passando","entregou":False,"inicio":ini,"fim":None,"minutos":mins,"travado":None})
reg_hoje=[
 # Item 12 (revisor, 10/12): o andamento da tarefa vem de quem a constrói; a linha do revisor (2 de 2) não pode virar "2 de 2 etapas"
 linha("9h","sessao",96,1,3,"09:10",0,"09:10"),
 # Tarefa 4, etapa 21 (revisor, 18/12): a 91 tem 2 etapas marcadas na lista; o registro diz 1 de 8, e vale a lista
 linha("9h","sessao",91,1,8,"09:12",0,"09:12"),linha("9h","revisor",96,2,2,"09:30",0,"09:30"),
 linha("11h","sessao",14,0,3,"11:04",0,"11:04"),linha("11h","sessao",14,1,3,"11:10",6,"11:04"),linha("11h","sessao",14,3,3,"11:25",21,"11:04"),
 linha("11h","revisor",4,0,2,"11:04",0,"11:04"),linha("11h","revisor",4,2,2,"11:20",16,"11:04"),
 # C1 item 12: segundo trecho do revisor na mesma rodada (outro início) soma aos minutos
 linha("11h","revisor",4,1,1,"11:30",5,"11:25"),
 json.dumps({"data":HOJE,"rodada":"11h","agente":"revisor","tarefa":4,"etapas_concluidas":1,"etapas_total":1,"hora":"11:31","agora":"Passo 1 de revisor","testes":"3 testes novos falham sem a mudança","entregou":False,"inicio":"11:25","fim":None,"minutos":5,"travado":None}),
 # Tarefa 4, etapa 36 (revisor, 26/12): nota da usuária vinda do registro. "Caixa" é a Caixa de entrada e conta (o diário
 # de hoje não tem nota dela); Conexões já tem nota no diário de hoje e não conta duas vezes; a de 08/12 passou dos 7 dias
 json.dumps({"data":HOJE,"rodada":"11h","agente":"usuario-de-teste","tarefa":14,"etapas_concluidas":None,"etapas_total":None,"hora":"11:01","agora":"Respondeu três e-mails: nota 3","testes":"","entregou":True,"inicio":"11:01","fim":"11:01","minutos":0,"travado":None,"tela":"Caixa"}),
 json.dumps({"data":HOJE,"rodada":"11h","agente":"usuario-de-teste","tarefa":4,"etapas_concluidas":None,"etapas_total":None,"hora":"11:02","agora":"Conferiu as conexões, nota 1","testes":"","entregou":True,"inicio":"11:02","fim":"11:02","minutos":0,"travado":None,"tela":"Conexões"}),
 json.dumps({"data":"2026-12-08","rodada":"11h","agente":"usuario-de-teste","tarefa":10,"etapas_concluidas":None,"etapas_total":None,"hora":"11:03","agora":"Funil antigo, nota 1","testes":"","entregou":True,"inicio":"11:03","fim":"11:03","minutos":0,"travado":None,"tela":"Funil"}),
 # C1: vendedora numa rodada que já passou, sem fim: não pode aparecer Trabalhando
 linha("11h","usuario-de-teste",14,0,2,"11:06",2,"11:06"),
 # Devolução do revisor (16h29): só é falha "FAILED" ou número maior que zero antes de falha/erro
 json.dumps({"data":HOJE,"rodada":"11h","agente":"usuario-de-teste","tarefa":14,"etapas_concluidas":0,"etapas_total":2,"hora":"11:07","agora":"Passo 0 de vendedora","testes":"FAILED (failures=1)","entregou":False,"inicio":"11:06","fim":None,"minutos":2,"travado":None}),
 # C3 (2): construtor terminou na rodada das 9h com teste falhando (conta em "Testes hoje")
 json.dumps({"data":HOJE,"rodada":"9h","agente":"construtor","tarefa":1,"etapas_concluidas":1,"etapas_total":2,"hora":"09:20","agora":"Parou","testes":"painel 2 falhando","entregou":False,"inicio":"09:05","fim":"09:20","minutos":15,"travado":None}),
 # C1: integracoes terminou o trecho na rodada atual (10h): Concluiu, não Trabalhando
 json.dumps({"data":HOJE,"rodada":"10h","agente":"auditor","tarefa":3,"etapas_concluidas":2,"etapas_total":2,"hora":"10:12","agora":"Terminou","testes":"unittest 0 falhas, sem erros","entregou":True,"inicio":"10:06","fim":"10:12","minutos":6,"travado":None})]
reg='\n'.join([json.dumps({"data":"2026-12-08","rodada":"13h45","agente":"usuario-de-teste","tarefa":0,"etapas_concluidas":1,"etapas_total":3,"testes":"","entregou":False,"inicio":"13:50","fim":"14:10","minutos":20,"travado":None}),
 # Tarefa 4, etapa 29 (revisor, 20/12): o cartão Aprovar da 92 diz o que traz desde o sim do Vini (ontem às 00:02): as 2 de ontem depois dele; a de antes do sim, a de 07/12 e a devolução não contam
 # revisor (27/12): na 90, o sim de uma parte (ontem às 00:02) também zera a conta: só a mudança de 00:05 conta no cartão
 *[json.dumps({"data":ONTEM,"rodada":"9h","agente":"revisor","tarefa":90,"etapas_concluidas":None,"etapas_total":None,"hora":h,"agora":"Aprovou a etapa","testes":"passando","entregou":True,"inicio":h,"fim":h,"minutos":0,"travado":None}) for h in ("00:01","00:05")],
 *[json.dumps({"data":d,"rodada":"9h","agente":"revisor","tarefa":92,"etapas_concluidas":None,"etapas_total":None,"hora":h,"agora":a,"testes":"passando","entregou":e,"inicio":h,"fim":h,"minutos":0,"travado":None})
   for d,h,a,e in (("2026-12-07","09:10","Aprovou a primeira",True),(ONTEM,"00:01","Aprovou antes do sim",True),(ONTEM,"00:03","Devolveu a segunda",False),(ONTEM,"00:04","Aprovou a segunda",True),(ONTEM,"00:05","Aprovou a terceira",True))],
 # Supervisão de 30/12: o cartão Aprovar da 92 diz as telas que a sessão mexeu depois do sim (Sala, de antes do sim, fica de fora; telas da linha de mudança nova, para não mexer na Gestão)
 *[json.dumps({"data":ONTEM,"rodada":"9h","agente":"sessao","tarefa":92,"tela":tl,"etapas_concluidas":None,"etapas_total":None,"hora":h,"agora":"Mexeu na tela","testes":"passando","entregou":True,"inicio":h,"fim":h,"minutos":0,"travado":None})
   for h,tl in (("00:01","Sala"),("00:04","Números"),("00:05","Números do mês"))],
 *reg_hoje, json.dumps({"data":HOJE,"rodada":"10h","agente":"sessao","tarefa":4,"etapas_concluidas":1,"etapas_total":2,"hora":"10:14","agora":"Desenhando o modulo Agenda com a semana em colunas","testes":"passando","entregou":False,"inicio":"10:06","fim":None,"minutos":8,"travado":None}),
 # C3 (6): trecho de 08/12 com o campo "tela" (custo por tela)
 json.dumps({"data":"2026-12-08","rodada":"9h","agente":"sessao","tarefa":14,"tela":"Agenda","etapas_concluidas":1,"etapas_total":1,"testes":"passando","entregou":False,"inicio":"09:01","fim":"09:11","minutos":10,"travado":None}),
 # Tarefa 4 (revisor, 11/12 07h13): "Por tela" junta as telas de todas as linhas do trecho (tela só na primeira linha; duas telas no mesmo trecho)
 json.dumps({"data":"2026-12-08","rodada":"10h","agente":"auditor","tarefa":98,"tela":"Reuniões","etapas_concluidas":0,"etapas_total":2,"testes":"-","entregou":False,"inicio":"10:01","fim":None,"minutos":3,"travado":None}),
 json.dumps({"data":"2026-12-08","rodada":"10h","agente":"auditor","tarefa":98,"etapas_concluidas":2,"etapas_total":2,"testes":"passando","entregou":True,"inicio":"10:01","fim":"10:13","minutos":12,"travado":None}),
 json.dumps({"data":"2026-12-08","rodada":"11h","agente":"auditor","tarefa":98,"tela":"Funil","etapas_concluidas":1,"etapas_total":2,"testes":"-","entregou":False,"inicio":"11:01","fim":None,"minutos":4,"travado":None}),
 json.dumps({"data":"2026-12-08","rodada":"11h","agente":"auditor","tarefa":98,"tela":"Clientes","etapas_concluidas":2,"etapas_total":2,"testes":"passando","entregou":True,"inicio":"11:01","fim":"11:10","minutos":9,"travado":None}),
 # Trecho com início e fim mas sem minutos: conta pelos horários (7 min); sem início, fica marcado "minutos não anotados"
 json.dumps({"data":"2026-12-08","rodada":"12h","agente":"auditor","tarefa":98,"tela":"Agenda","etapas_concluidas":1,"etapas_total":1,"testes":"passando","entregou":True,"inicio":"12:40","fim":"12:47","minutos":None,"travado":None}),
 json.dumps({"data":"2026-12-08","rodada":"12h","agente":"auditor","tarefa":98,"etapas_concluidas":1,"etapas_total":1,"testes":"-","entregou":True,"inicio":None,"fim":"12:50","minutos":0,"travado":None}),
 json.dumps({"data":"2026-12-08","rodada":"13h45","agente":"construtor","tarefa":98,"etapas_concluidas":1,"etapas_total":1,"testes":"passando","entregou":True,"inicio":"13:46","fim":"13:58","minutos":12,"travado":None}),
 json.dumps({"data":"2026-12-08","rodada":"13h45","agente":"cliente-lojista","tarefa":5,"etapas_concluidas":2,"etapas_total":4,"testes":"passando","entregou":True,"inicio":"13:46","fim":"13:58","minutos":12,"travado":None})])
diario="# Diário 08/12\n\n## Rodada 13h45\n- vendedora: viveu o dia\n\n## Respostas aos recados\n- 14:20, designer: Combinado, aumento o botão.\n\n## Boletim do dia\n- Descoberta feita, proposta pronta.\n"
recado="# Recados do Vini em 08/12/2026\n\n## 13:55 para Designer\n\nAumente o botão.\n\nEstado: lido na rodada das 14h\n"
diario_hoje=("# Diário\n\n## Rodada das 7h\n\n### Para o Vini\n\n- Aprovar o pedido velho (pedido #7) no main? Opções: A aprovar ou B devolver. Recomendamos: A, porque passou.\n"
 "- Liberar a pesquisa feita às 13h53? Opções: sim ou não. Recomendamos: sim, porque o Vini pediu.\n- Já respondida pela Sala? Opções: A ou B. Recomendamos: A, porque sim.\n\n"
 "## Rodada das 8h\n\n- Fora da seção: Pergunta solta? Opções: A ou B. Recomendamos: A, porque sim.\n\n### Para o Vini\n\nNenhuma pergunta nesta rodada.\n\n"
 "## Rodada das 9h\n\n### Para o Vini\n\n- Pergunta ainda aberta? Opções: A ou B. Recomendamos: A, porque sim.\n"
 "- As rodadas das 4h às 7h de hoje não rodaram; conferir o agendamento? Opções: A (sim, você confere) ou B (ignorar). Recomendamos: A, porque quatro rodadas sumiram sem aviso.\n\n"
 "## Rodada das 10h\n\n### Para o Vini\n\n- Pergunta já decidida no diário? Opções: A ou B. Recomendamos: A, porque sim.\n"
 "- Liberar o teste novo da agenda amanhã cedo? Opções: A ou B. Recomendamos: A, porque sim.\n\n"
 "## Rodada das 11h\n\n### Respostas aos recados\n\n- 11:05, de orquestrador: Resposta \"Pergunta já decidida no diário?\": A, feito.\n"
 "- 12:10, de orquestrador: Agendamento das 4h às 7h: as rodadas da madrugada estão pausadas por decisão sua de 09/12 às 12h26. Não é erro; não vamos perguntar de novo.\n\n"
 "### Para o Vini\n\n- Liberar o teste novo da agenda hoje? Opções: A (sim, hoje) ou B (depois). Recomendamos: A, porque sim.\n\n"
 "### Vendedora, teste de verdade\n\n- Conexões, tarefa \"está puxando?\": cumpriu, nota 5.\n- Números do mês: cumpriu em parte, nota 3 de 5.\n- **vendedora** (5 min): dois testes, nota 1 e 1.\n- Nos dois: nota 1 para o menu.\n\n"
 "### Notas da usuária de teste (para a Sala)\n\n- Início, Agenda e Números, dia inteiro: notas 4, 4 e 3\n  - Agenda, recuada: nota 1\n\n"
 "### De onde a rodada das 11h continua\n\n- Frente A (tarefa 15): plano velho que não vale mais.\n\n"
 "### De onde a rodada das 12h continua\n\n- Frente A (tarefa 15): integracoes leva a base a Tarefas.\n- Frente C (tarefa 4): designer segue a C3.\n\n"
 "## Nota\n\nA pesquisa das 13h53 foi autorizada; a pergunta pode ser encerrada.\n")
recado_hoje="# Recados\n\n## 09:30 para Orquestrador\n\nDecisão: Já respondida pela Sala? Resposta: A.\n\nEstado: a ler\n"
# C2 Bastidores: conversas entre agentes (uma de 08/12 fica fora dos últimos 7 dias quando o teste roda depois de 14/12)
conversas='\n'.join(json.dumps(x) for x in [
 {"data":HOJE,"rodada":"14h","hora":"14:04","de":"sessao","para":"sessao","tipo":"pedido","tarefa":4,"texto":"C1: tirar o que é falso da Sala"},
 {"data":HOJE,"rodada":"14h","hora":"14:12","de":"revisor","para":"sessao","tipo":"devolucao","tarefa":4,"texto":"Devolvi: a ficha mostra o aniversário duas vezes."},
 # Tarefa 4, etapa 41 (revisor, 28/12): devolução escrita dentro de uma resposta conta; "não devolvi" não conta
 {"data":HOJE,"rodada":"14h","hora":"14:13","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Aprovei a Agenda; devolvi o Funil."},
 {"data":HOJE,"rodada":"14h","hora":"14:14","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Aprovado; não devolvi nada."},
 # revisor (29/12): "Nada devolvido" e "nada a devolver" não contam; em "não devolvi Y, mas devolvi Z" o segundo pedaço conta
 {"data":HOJE,"rodada":"14h","hora":"14:14","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Aprovei os 3 commits. Nada devolvido."},
 {"data":HOJE,"rodada":"14h","hora":"14:14","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Aprovado, nada a devolver."},
 {"data":HOJE,"rodada":"14h","hora":"14:14","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Aprovei X; não devolvi Y, mas devolvi Z."},
 # revisor (29/12): "sem" longe do "devolvi" não tira a devolução; "Devolvi nada" não conta
 {"data":HOJE,"rodada":"14h","hora":"14:14","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Aprovei sem ressalvas e devolvi o Funil."},
 {"data":HOJE,"rodada":"14h","hora":"14:14","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Devolvi nada."},
 {"data":HOJE,"rodada":"14h","hora":"14:15","de":"sessao","para":"sessao","tipo":"decisao","tarefa":4,"texto":"Decidi manter o filtro em quatro botões."}])+'\nlinha quebrada\n'
D3=(datetime.datetime.now(BR).date()-datetime.timedelta(days=4)).isoformat()
DIARIO_3="# Diário\n\n## Rodada das 9h\n\n### Para o Vini\n\n- Pergunta de quatro dias atrás? Opções: A ou B. Recomendamos: A, porque sim.\n\n### Vendedora, teste de verdade\n\n- Funil, tarefa \"achar quem fechar\": cumpriu, nota 4.\n"
fs={"diario/"+D3+".md":DIARIO_3,"diario/conversas.jsonl":conversas,"diario/"+HOJE+".md":diario_hoje,"recados/"+HOJE+".md":recado_hoje,"recados/"+ONTEM+".md":recado_ontem,"agente-de-vendas/painel-do-vendedor/demo/painel-demo.html":open(repo+"/agente-de-vendas/painel-do-vendedor/demo/painel-demo.html",encoding="utf-8").read(),"lista-de-melhorias.md":lista,"diario/registro.jsonl":reg,"diario/2026-12-08.md":diario,"recados/2026-12-08.md":recado,"documento-do-produto.md":"# Doc\n\nTexto **forte**.","CLAUDE.md":open(repo+"/CLAUDE.md",encoding="utf-8").read()}
# Em 12/12 o diário de 4 dias atrás é o próprio 08/12: os dois textos ficam juntos no mesmo arquivo, senão um apaga o outro
if D3=="2026-12-08": fs["diario/2026-12-08.md"]=diario+"\n"+DIARIO_3
dirs={"diario":[{"name":HOJE+".md","type":"file","path":"diario/"+HOJE+".md"},{"name":"2026-12-08.md","type":"file","path":"diario/2026-12-08.md"},{"name":"registro.jsonl","type":"file","path":"diario/registro.jsonl"}],"recados":[{"name":HOJE+".md","type":"file","path":"recados/"+HOJE+".md"},{"name":ONTEM+".md","type":"file","path":"recados/"+ONTEM+".md"},{"name":"2026-12-08.md","type":"file","path":"recados/2026-12-08.md"}],"descoberta":[{"name":"2026-12-08","type":"dir","path":"descoberta/2026-12-08"}],"cenarios/lojista":[],"cenarios/consumidor":[]}
trig={"data":[{"name":"Vendas em Dia: rodadas de hora em hora","enabled":True,"cron_expression":"3 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23 * * *","next_run_at":"2026-12-08T18:00:00Z"},{"name":"Vendas em Dia: construção de hoje (15h)","enabled":True,"next_run_at":"2026-12-08T18:00:00Z","run_once_at":"2026-12-08T18:00:00Z"},{"name":"Vendas em Dia: descoberta de hoje (13h45)","enabled":False,"run_once_at":"2026-12-08T16:45:00Z","last_run":{"status":"ROUTINE_RUN_STATUS_PENDING"}}]}
mock="""window.__DADOS_DE_TESTE=true;window.__FS=%s;window.__DIRS=%s;window.__TRIG=%s;window.__ESCRITO=[];
window.__DB={};const __dbm={doc:(p)=>({set:async(v)=>{window.__DB[p]=v;}}),collection:(c)=>{const q={orderBy:()=>q,limit:()=>q,get:async()=>({docs:Object.entries(window.__DB).filter(([k])=>k.startsWith(c+'/')).map(([k,v])=>({id:k,data:()=>v}))})};return q;}};
window.claude={use:async(n)=>n==='db'?__dbm:n==='sample'?null:({callTool:async(s,t,i)=>{
 if(t==='get_file_contents'){ if(window.__DIRS[i.path]) return {payload:{content:[{type:'text',text:JSON.stringify(window.__DIRS[i.path])}]}};
   if(i.path in window.__FS) return {payload:{content:[{type:'resource',resource:{text:window.__FS[i.path]}},{type:'text',text:'successfully downloaded text file (SHA: '+'a'.repeat(40)+')'}]}};
   throw Object.assign(new Error('Not Found'),{code:'tool_error'}); }
 if(t==='list_pull_requests') return {payload:{content:[{type:'text',text:'[{"number":1,"title":"Tarefa 5: cenarios","state":"open","html_url":"https://github.com/x/y/pull/1"}]'}]}};
 if(t==='list_commits'){ if(i.perPage===100 && window.__LISTA_FALHA) throw Object.assign(new Error('falhou'),{code:'tool_error'});
   const l=(i.perPage===100 && window.__SEMANA) ? window.__SEMANA.slice((i.page-1)*100, i.page*100) : (window.__COMMITS||[]); return {payload:{content:[{type:'text',text:JSON.stringify(l)}]}}; }
 if(t==='get_commit'){ window.__LIDOS=(window.__LIDOS||0)+1; if(window.__SEM_GET_COMMIT) throw Object.assign(new Error('not granted'),{code:'not_granted'}); const f=(window.__ARQS||{})[i.sha]; if(!f) throw Object.assign(new Error('Not Found'),{code:'tool_error'}); return {payload:{content:[{type:'text',text:JSON.stringify({sha:i.sha,files:f.map(n=>({filename:n}))})}]}}; }
 if(t==='list_triggers') return {payload:{content:[{type:'text',text:JSON.stringify(window.__TRIG)}]}};
 if(t==='create_or_update_file'){ window.__ESCRITO.push(i); return {payload:{}}; }
}})};""" % (json.dumps(fs),json.dumps(dirs),json.dumps(trig))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1200,"height":900})
    erros=[]; pg.on("pageerror",lambda e:erros.append(str(e))); pg.on("console",lambda m: m.type=="error" and erros.append(m.text))
    await pg.add_init_script(mock)
    # Relógio parado às 10h20 de Brasília: a linha aberta da sessão (10:14) tem menos de 30 minutos (etapa 40)
    await pg.clock.set_fixed_time(datetime.datetime.fromisoformat(HOJE+"T10:20:00-03:00"))
    await pg.goto(""+PAGINA+""); await pg.wait_for_timeout(1500)
    fx0 = await pg.inner_text("#faixaTxt"); assert fx0.startswith("Dados de teste,"), "faixa das capturas diz dados reais (etapas 25 e 38): " + fx0
    await pg.screenshot(path="/tmp/sala-geral.png",full_page=True)
    # Etapa 4: minutos pela última linha de cada agente em cada rodada
    md = await pg.evaluate("['sessao','revisor'].map(id => document.querySelector('article.agente[aria-labelledby=ag-'+id+'] .ultima').textContent)"); print("minutos hoje (designer, revisor):", md)
    assert md == ["%d min hoje" % (21+8), "%d min hoje" % (16+5)], "minutos errados (somar todos os trechos, sem repetir linha): %s" % md
    # C1: só Trabalhando quem tem linha sem fim na rodada atual (10h); tarefa antiga parada não aparece
    est = await pg.evaluate("Object.fromEntries(['sessao','usuario-de-teste','auditor'].map(id => { const a = document.querySelector('article.agente[aria-labelledby=ag-'+id+']'); return [id, a.querySelector('.estado').textContent + ' | ' + a.querySelector('.tarefa-atual').textContent]; }))"); print("estados:", est)
    assert est["sessao"].startswith("Trabalhando"), "designer com linha aberta na rodada atual devia estar Trabalhando"
    assert not est["usuario-de-teste"].startswith("Trabalhando"), "vendedora sem linha na rodada atual aparece Trabalhando"
    assert est["auditor"].startswith("Concluiu"), "integracoes terminou o trecho e devia aparecer Concluiu"
    # construtor saiu da equipe em 11/12 (fábrica nova)
    # assert not est["construtor"].startswith("Trabalhando") and "Filtro de dado sensível" not in est["construtor"], "construtor aparece numa tarefa antiga: " + est["construtor"]
    await pg.evaluate("location.hash='#tarefas'"); await pg.wait_for_timeout(400)
    col = await pg.inner_text("section.grupo-t[aria-labelledby=col-esperando]"); print("grupo Esperando tem a tarefa 99:", "Tarefa de teste da Sala" in col)
    assert "Tarefa de teste da Sala" in col, "estado esperando o Vini lido errado"
    # Usuário de teste (11/12): o número da Visão geral e o da Tarefas batem, com o resto apontado para a Visão geral
    # Revisor (11/12): tarefa travada já é cartão aqui e não entra no "Mais N"; cartões + Mais N = número da Visão geral
    ncart = await pg.evaluate("document.querySelectorAll('#vista-tarefas .grupo-t[aria-labelledby=col-esperando] article.ct').length")
    nmais = await pg.evaluate("(() => { const b = document.querySelector('#vista-tarefas .mais-geral'); return b ? +b.textContent.match(/\\d+/)[0] : 0; })()")
    ngeral = await pg.evaluate("+(document.querySelector('.lateral [data-vista=geral] .selo, [data-vista=geral] .selo') || {}).textContent || 0")
    print("esperando: cartões", ncart, "mais", nmais, "Visão geral", ngeral)
    assert "93. Travada de teste" in col and ncart + nmais == ngeral, "Tarefas e Visão geral contam diferente: %d + %d contra %d" % (ncart, nmais, ngeral)
    # Devolução do Vini (11/12, 13h12): o que espera você vem primeiro, aprovação só num lugar, Entregue recolhida, cada cartão com a idade
    ordem = await pg.evaluate("[...document.querySelectorAll('#vista-tarefas .grupo-t')].map(s => s.getAttribute('aria-labelledby') || s.querySelector('summary').id)"); print("ordem dos grupos:", ordem)
    assert ordem[0] == "col-esperando" and ordem[-1] == "col-entregue", "Esperando você não vem primeiro ou Entregue não vem por último: %s" % ordem
    assert await pg.evaluate("document.querySelectorAll('#vista-tarefas .atencao').length") == 0, "faixa de aprovações repetida no topo"
    assert await pg.evaluate("!document.querySelector('#vista-tarefas details.entregues').open"), "Entregue devia vir recolhida"
    assert "Sessão de construção" not in await pg.inner_text("#vista-tarefas"), "cartão ainda diz Sessão de construção"
    cart = await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#vista-tarefas article.ct')].map(a => [a.querySelector('.abrir').textContent.split('.')[0], [(a.querySelector('.falta-ct')||{}).textContent || '', (a.querySelector('.idade')||{}).textContent || '']]))"); print("cartões:", {k: cart[k] for k in ['96','98','99','8'] if k in cart})
    assert all(v[0] for v in cart.values()), "cartão sem a linha do que falta"
    assert cart["98"][1].startswith("Parada há") and "dias" in cart["98"][1], "tarefa em revisão desde 08/12 sem a idade: %s" % cart["98"]
    assert cart["96"][0] == "Falta a etapa 2.", "linha do que falta errada: %s" % cart["96"]
    # Devolução do revisor (11/12): "falta" com parêntese não pode sair cortado, e o que espera depois do ";" aparece
    assert cart["95"][0] == "Faltam as etapas 5 e 7; a 12 (feita em 08/12) espera o revisor.", "linha do que falta cortada: %s" % cart["95"]
    assert cart["94"][0] == "Falta o item 2 e as sobras (e-mail em branco, Agenda)." , "parêntese cortado: %s" % cart["94"]
    cart98 = cart["98"][1]
    assert cart["99"][0].startswith("Abra para aprovar ou devolver") and cart["99"][1] == "Sem data anotada", "cartão esperando sem dizer o que espera: %s" % cart["99"]
    # Dados reais de 11/12: o que espera sai sem "tarefa segue em construção" e sem "também no"
    c92 = await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct')].filter(a => a.querySelector('.abrir').textContent.startsWith('92.')).map(a => a.querySelector('.falta-ct').textContent)[0]")
    assert c92 == "Abra para aprovar ou devolver: tema escuro conferido e Sala rápida.", "linha do que espera com sobra: %s" % c92
    # Etapa 9: estado que fala em "esperando o Vini" numa tarefa de outra coluna ganha aviso no cartão
    avisos = await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct')].filter(a => a.querySelector('.aviso-ct')).map(a => a.querySelector('.abrir').textContent)"); print("cartões com aviso de estado:", avisos)
    assert "97. Construção com parte esperando" in avisos and not any(a.startswith("99.") or a.startswith("96.") for a in avisos), "aviso de estado esperando o Vini em outra coluna errado: %s" % avisos
    # supervisão do revisor (27/12): a tarefa com parte pronta fica no grupo Esperando você da aba Tarefas, e uma vez só
    gr = await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#vista-tarefas section.grupo-t')].map(s => [s.querySelector('h2').id, [...s.querySelectorAll('article.ct .abrir')].map(b => b.textContent.split('.')[0])]))")
    print("grupos da aba Tarefas:", gr)
    assert "90" in gr.get("col-esperando", []) and "90" not in gr.get("col-construcao", []), "tarefa com parte pronta fora de Esperando você: %s" % gr
    a90 = await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct')].filter(a => a.querySelector('.abrir').textContent.startsWith('90.')).map(a => a.querySelector('.aviso-ct').textContent)[0]")
    assert a90 == "Pronto para o seu sim: Etapas 8 e 4. O resto segue em construção.", "aviso da parte pronta no cartão: %r" % a90
    # Item 12 (revisor, 10/12): o andamento da tarefa vem de quem a constrói, não da linha do revisor (2 de 2)
    await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct .abrir')].find(b => b.textContent.startsWith('96.')).click()"); await pg.wait_for_timeout(200)
    and96 = await pg.evaluate("(document.querySelector('#dlgTarefa .andamento .rot') || {}).textContent || ''"); print("andamento da tarefa 96:", and96)
    await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
    assert and96.startswith("1 de 3 etapas"), "andamento da tarefa veio da linha do revisor, não de quem constrói: %s" % and96
    await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct .abrir')].find(b => b.textContent.startsWith('91.')).click()"); await pg.wait_for_timeout(200)
    and91 = await pg.evaluate("[(document.querySelector('#dlgTarefa .andamento .rot') || {}).textContent || '', [...document.querySelectorAll('#dlgTarefa .etapas li')].map(l => l.className + ':' + ((l.querySelector('span:not(.marca-e)') || {}).textContent || ''))]"); print("andamento da tarefa 91:", and91)
    await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
    assert and91[0].startswith("2 de 3 etapas") and and91[1] == ["feita:18/12", "atual:Em andamento", "feita:17/12"], "andamento da 91 não veio das etapas marcadas na lista: %s" % and91
    await pg.evaluate("location.hash='#geral'"); await pg.wait_for_timeout(400)
    espera = await pg.inner_text("#vista-geral")
    assert await pg.inner_text("#h-geral") == "Rodada em andamento", "há rodada em andamento e o topo diz outra coisa"
    for velha in ["pedido velho","13h53","Já respondida","Pergunta solta"]: assert velha not in espera, "pergunta velha no Espera por você: " + velha
    assert "Pergunta ainda aberta?" in espera and "Tarefa de teste da Sala" in espera, "faltou pendencia valida no Espera por você"
    # C1: respondida no diário sai; repetida fica só a mais nova; opção com vírgula fica inteira
    assert "conferir o agendamento" not in espera, "pergunta respondida sem aspas no diário continua no Esperando você"
    assert "Pergunta já decidida no diário" not in espera, "pergunta respondida no diário continua no Esperando você"
    assert "amanhã cedo" not in espera and "agenda hoje?" in espera, "pergunta repetida aparece duas vezes ou sumiu a mais nova"
    assert "A (sim, hoje)" in espera, "opção com vírgula foi partida em dois botões"
    # Sala rápida (pedido do Vini, 11/12 13h19), devolução do revisor: o diário de 4 dias atrás ainda conta (nota da vendedora e pergunta aberta)
    await pg.evaluate("location.hash='#geral'"); await pg.wait_for_timeout(300)
    assert "Pergunta de quatro dias atrás?" in await pg.inner_text("#vista-geral"), "pergunta aberta no diário de 4 dias atrás sumiu da Visão geral"
    await pg.evaluate("location.hash='#gestao'"); await pg.wait_for_timeout(300)
    q3 = await pg.evaluate("[...document.querySelectorAll('#vista-gestao .qual-it')].map(li => li.innerText).find(x => /entendi sem pensar/.test(x)) || ''")
    assert "4 testes" in q3, "nota da vendedora do diário de 4 dias atrás não entrou na Qualidade (com a do registro, 4): %s" % q3
    # Cenários: só quando o Vini pede
    await pg.evaluate("location.hash='#geral'"); await pg.wait_for_timeout(300)
    assert "Proposta da descoberta de 08/12" in await pg.inner_text("#vista-geral"), "proposta da descoberta sumiu dos documentos"
    await pg.click("#vista-geral button:has-text('Cenários')"); await pg.wait_for_timeout(600)
    for v in ["tarefas","conversa","diario","consumo","ajustes"]:
      await pg.evaluate(f"location.hash='#{v}'"); await pg.wait_for_timeout(400); await pg.screenshot(path=f"/tmp/sala-{v}.png",full_page=True)
    # C2: Bastidores mostra as conversas, com filtro por tipo
    await pg.evaluate("location.hash='#bastidores'"); await pg.wait_for_timeout(400); await pg.screenshot(path="/tmp/sala-bastidores.png",full_page=True)
    bast = await pg.inner_text("#vista-bastidores"); print("bastidores:", bast.replace("\n"," / ")[:300])
    assert "C1: tirar o que é falso da Sala" in bast and "aniversário duas vezes" in bast and "Decidi manter" in bast, "Bastidores não mostrou as conversas"
    assert "Revisor para Sessão de construção" in bast and "Devolução" in bast, "Bastidores não diz quem falou com quem e o tipo"
    # C2a: mais novo em cima; C2b: nome Equipe no computador e no celular
    prim = await pg.evaluate("document.querySelector('#vista-bastidores .bast-lista li p').textContent"); print("primeira conversa:", prim)
    assert prim.startswith("Decidi manter"), "Bastidores não mostra o mais novo em cima"
    fdev = await pg.evaluate("[...document.querySelectorAll('#vista-bastidores .filtros button')].map(b => b.textContent).find(t => t.startsWith('Devoluções'))")
    rot = await pg.evaluate("[...document.querySelectorAll('#vista-bastidores .bast-lista li')].find(li => li.textContent.includes('devolvi o Funil')).querySelector('.tipo-m').textContent")
    assert rot == "Devolução", "resposta com devolução dentro sem o rótulo Devolução: " + rot
    nada = await pg.evaluate("[...document.querySelectorAll('#vista-bastidores .bast-lista li')].find(li => li.textContent.includes('Nada devolvido')).querySelector('.tipo-m').textContent")
    assert nada == "Resposta", "aprovação com Nada devolvido virou devolução: " + nada
    assert fdev == "Devoluções (4)", "filtro Devoluções não conta a devolução dentro da resposta: %s" % fdev
    # Devolução do revisor (10/12, 15h29): um nome só para Ajustes no computador e no celular
    assert await pg.inner_text("#navLateral [data-vista=ajustes] span") == "Ajustes" == await pg.inner_text("#btnAjustesTopo"), "menu do computador e topo do celular com nomes diferentes para Ajustes"
    await pg.evaluate("location.hash='#ajustes'"); await pg.wait_for_timeout(300)
    assert await pg.inner_text("#h-ajustes") == "Ajustes", "título da tela diferente de Ajustes"
    assert "Configurações" not in await pg.evaluate("document.querySelector('nav.lateral').innerText + document.querySelector('.faixa').innerText"), "Configurações ainda no menu"
    await pg.evaluate("location.hash='#bastidores'"); await pg.wait_for_timeout(300)
    assert await pg.inner_text("#h-bastidores") == "Equipe" and await pg.inner_text("#navLateral [data-vista=bastidores] span") == "Equipe", "tela de conversas da equipe com nome diferente de Equipe"
    await pg.click("#vista-bastidores .filtros button:has-text('Devoluções')"); await pg.wait_for_timeout(300)
    bast = await pg.inner_text("#vista-bastidores")
    assert "aniversário duas vezes" in bast and "C1: tirar" not in bast and "Decidi manter" not in bast, "filtro de devoluções mostra outros tipos"
    await pg.click("#vista-bastidores .filtros button:has-text('Tudo')"); await pg.wait_for_timeout(200)
    # C3: Gestão tela por tela, lida da tarefa 14
    await pg.evaluate("location.hash='#gestao'"); await pg.wait_for_timeout(400); await pg.screenshot(path="/tmp/sala-gestao.png",full_page=True)
    # Sugestão do revisor (16h): Pendências e Decisões antes das telas; aprovadas sem mudança nova recolhidas, um toque abre
    ordemSec = await pg.evaluate("[...document.querySelectorAll('#vista-gestao h2.gestao-sec')].map(h => h.id)"); print("ordem das partes:", ordemSec)
    assert ordemSec[:3] == ["g-pend","g-dec","g-telas"], "Pendências e Decisões deviam vir antes das telas: %s" % ordemSec
    vis = await pg.evaluate("[...document.querySelectorAll('#vista-gestao .tela-prod')].filter(li => li.offsetParent).map(li => li.querySelector('h3').textContent)"); print("telas abertas:", vis)
    assert sorted(vis) == ["Conexões","Números do mês"], "telas aprovadas sem mudança nova deviam vir recolhidas: %s" % vis
    btn = await pg.inner_text("#btnTelasAprov"); assert "aprovadas sem mudança nova (9)" in btn and await pg.get_attribute("#btnTelasAprov","aria-expanded") == "false", "botão de telas recolhidas errado: " + btn
    await pg.click("#btnTelasAprov"); await pg.wait_for_timeout(300)
    assert await pg.get_attribute("#btnTelasAprov","aria-expanded") == "true", "um toque devia abrir as telas aprovadas"
    ges = await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#vista-gestao .tela-prod')].map(li => [li.querySelector('h3').textContent, li.innerText.replace(/\\n/g,' | ')]))"); print("gestao:", ges)
    ordem = await pg.evaluate("[...document.querySelectorAll('#vista-gestao .tela-prod h3')].slice(0,2).map(h => h.textContent)")
    assert sorted(ordem) == ["Conexões","Números do mês"], "telas que esperam o sim deviam vir primeiro: %s" % ordem
    assert len(ges) == 11, "Gestão devia listar as 11 telas do produto (Propostas desde 19/12)"
    assert "Mudança nova esperando você" in ges["Números do mês"] and "Aprovar Números do mês" in ges["Números do mês"], "tela com mudança nova sem botão de aprovar"
    assert "Aprovada por você em 10/12" in ges["Agenda"] and "Aprovar" not in ges["Agenda"].replace("aprovou",""), "tela já aprovada mostra botão de aprovar"
    assert "Nota da vendedora: 4" in ges["Agenda"] and "Sem nota da vendedora ainda" in ges["Clientes"], "nota da vendedora inventada ou faltando"
    assert "Aprovada por você em 10/12" in ges["Bem-estar"] and "Aprovar" not in ges["Bem-estar"].replace("aprovou",""), "Bem-estar aprovada pelo Vini às 12h02 e a Gestão não reconhece: " + ges["Bem-estar"]
    assert not any("Sem situação escrita" in t for t in ges.values()), "tela sem situação, mas todas estão na lista aprovada: %s" % ges
    # C3 (2) qualidade e (4) pendências com idade, lidas do repositório
    assert not await pg.evaluate("[...document.querySelectorAll('#vista-gestao .atalhos-g')].some(n => n.offsetParent)"), "atalhos da Gestão deviam aparecer só no celular"
    qual = await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#vista-gestao .qual-it')].map(li => [li.querySelector('h3').textContent, li.innerText.replace(/\\n/g,' | ')]))"); print("qualidade:", qual)
    assert "4 hoje, 4 nos últimos 7 dias" in qual.get("Devoluções do revisor",""), "devoluções do revisor erradas (a escrita dentro da resposta conta): %s" % qual
    nota = [v for k,v in qual.items() if "entendi sem pensar" in k]
    assert nota and "Média 3,8 de 5" in nota[0] and "4 testes" in nota[0], "nota média da vendedora errada (Conexões 5, Números 3, Funil 4 de 4 dias atrás e Caixa 3 do registro): %s" % nota
    assert "Nota da vendedora: 3 (teste de" in ges["Caixa de entrada"], "nota da usuária vinda do registro não aparece na tela: " + ges["Caixa de entrada"]
    # Tarefa 4, etapa 13 (revisor, 15/12): a linha de nota que a Sala não entende aparece, em vez de sumir da média
    assert "2 linhas de nota do diário não entendidas, fora da média, a conferir: “Início, Agenda e Números" in nota[0], "a Sala não avisou da nota não entendida: %s" % nota
    th = qual.get("Testes hoje","")
    assert "2 falhando" in th and "Usuária de teste" in th and "Construtor" in th and "Revisor" not in th and "Auditor" not in th, "testes de hoje errados (só FAILED ou número antes de falha conta): %s" % qual
    assert "Nota da vendedora: 5 (teste de" in ges["Conexões"], "nota do teste de verdade no diário não aparece na tela: " + ges["Conexões"]
    pend = await pg.evaluate("[...document.querySelectorAll('#vista-gestao .pend-it')].map(li => li.innerText.replace(/\\n/g,' | '))"); print("pendências:", pend)
    p98 = [x for x in pend if "Revisão antiga de teste" in x]; p99 = [x for x in pend if "Tarefa de teste da Sala" in x]
    assert p98 and "Em revisão" in p98[0] and cart98 in p98[0], "idade da pendência diferente da tela Tarefas (%s): %s" % (cart98, p98)
    assert p99 and "Sem data anotada" in p99[0] and "Esperando você" in p99[0], "pendência sem registro devia dizer sem dado: %s" % p99
    assert pend.index(p98[0]) < pend.index(p99[0]), "pendência mais velha devia vir antes"
    # C3 (5): plano lido da seção "De onde a rodada ... continua" mais recente do diário de hoje; sem dado, diz
    plano = await pg.evaluate("[...document.querySelectorAll('#vista-gestao .plano-it')].map(li => li.innerText.replace(/\\n/g,' | '))"); print("plano:", plano)
    assert await pg.inner_text("#g-plano") == "Plano da rodada das 12h", "título do plano devia vir da seção mais recente"
    assert plano == ["Frente A (tarefa 15) | integracoes leva a base a Tarefas.","Frente C (tarefa 4) | designer segue a C3."], "plano errado ou com a seção velha: %s" % plano
    # C3 (5), sem dado: diário de hoje sem a parte "De onde a rodada continua" não inventa plano
    sp=await b.new_page(viewport={"width":1200,"height":900}); await sp.add_init_script(mock)
    await sp.add_init_script("window.__FS['diario/'+%s+'.md']='# Diário\\n\\n## Rodada das 7h\\n\\n- nada de plano\\n';" % json.dumps(HOJE))
    await sp.goto(""+PAGINA+"#gestao"); await sp.wait_for_timeout(1500)
    sd = await sp.evaluate("() => ({tit: (document.getElementById('g-plano') || {}).textContent, itens: document.querySelectorAll('#vista-gestao .plano-it').length, vazio: (document.querySelector('#vista-gestao .plano-vazio') || {}).textContent || ''})"); print("plano sem dado:", sd)
    await sp.close()
    assert sd["itens"] == 0 and sd["tit"] == "Plano das próximas rodadas" and sd["vazio"] == "Sem plano escrito ainda.", "plano sem dado devia dizer Sem plano escrito ainda: %s" % sd
    # Tarefa 4, etapa 1 (revisor, 11/12 16h13): com a lista real, nenhuma tela fica "Sem situação escrita"
    # 15/12 (revisor e auditor): a linha das telas mexidas muda a cada sessão; aqui ela é fixa, sem a Agenda, para o teste não
    # quebrar quando a lista muda
    lista_real=open(repo+"/lista-de-melhorias.md",encoding="utf-8").read()
    lista_real, trocas = re.subn(r"(?m)^(- Telas com mudança nova esperando o Vini:).*$", r"\1 Tarefas, Números do mês, Propostas (teste).", lista_real)  # Propostas (19/12) ainda não tem versão aprovada
    assert trocas == 1, "a linha fixa das telas com mudança nova sumiu da tarefa 14"
    rp=await b.new_page(viewport={"width":1200,"height":900}); await rp.add_init_script(mock)
    await rp.add_init_script("window.__FS['lista-de-melhorias.md']=%s;" % json.dumps(lista_real))
    # Tarefa 4, etapa 9 (14/12): a sessão mexeu na Agenda hoje sem pôr a tela na linha de mudança nova
    await rp.add_init_script("window.__FS['diario/registro.jsonl']+='\\n'+JSON.stringify({data:%s,rodada:'04h',agente:'sessao',tarefa:4,hora:'04:10',agora:'Mexeu na Agenda',tela:'Agenda',inicio:'04:00',fim:'04:10',minutos:10});" % json.dumps(HOJE))
    await rp.goto(PAGINA); await rp.wait_for_timeout(1500); await rp.evaluate("location.hash='#gestao'"); await rp.wait_for_timeout(400)
    if await rp.query_selector("#btnTelasAprov"): await rp.click("#btnTelasAprov"); await rp.wait_for_timeout(300)
    sit_real = await rp.evaluate("[...document.querySelectorAll('#vista-gestao .tela-prod')].map(li => li.textContent)"); print("telas com a lista real:", sit_real)
    anos = await rp.evaluate("(f => [f('11/12','2027-01-05'), f('11/12','2026-12-14'), f('11/12','2026-12-11'), f('01/01','2026-12-31')])(window.SALA_TESTE.isoDeDdmm)")
    assert anos == ["2026-12-11", "2026-12-11", "2026-12-11", "2026-01-01"], "ano da aprovação errado: %s" % anos
    await rp.close()
    # Tarefa 4, etapa 2: o plano vem do "Próximo objetivo" do ESTADO.md, com a hora em que foi escrito
    ep=await b.new_page(viewport={"width":1200,"height":900}); await ep.add_init_script(mock)
    await ep.add_init_script("window.__FS['ESTADO.md']=%s;" % json.dumps("# Estado\n\nÚltima atualização: 11/12/2026, 16h16, no fechamento.\n\n## Próximo objetivo\n\n1. Recados do Vini.\n2. Sobras acima.\n\n## Perguntas ao Vini\n\nNenhuma.\n"))
    await ep.goto(PAGINA); await ep.wait_for_timeout(1500); await ep.evaluate("location.hash='#gestao'"); await ep.wait_for_timeout(400)
    pe = await ep.evaluate("() => ({tit: document.getElementById('g-plano').textContent, itens: [...document.querySelectorAll('#vista-gestao .plano-it')].map(li => li.innerText), nota: document.querySelector('#g-plano ~ ul + p').textContent})"); print("plano do ESTADO:", pe)
    # Tarefa 4, etapa 3: sem "entregas hoje" (contava trechos); tarefas que andaram hoje contam só linhas com tarefa
    await ep.evaluate("location.hash='#geral'"); await ep.wait_for_timeout(300)
    tres = await ep.inner_text("#vista-geral .tres"); print("três números:", tres.replace("\n"," "))
    await ep.close()
    assert pe["tit"] == "Próximo objetivo" and pe["itens"] == ["Recados do Vini.","Sobras acima."] and "em 11/12 às 16h16" in pe["nota"], "plano devia vir do ESTADO.md com a hora: %s" % pe
    assert "a conferir" not in pe["nota"], "hora que já passou marcada a conferir: %s" % pe
    # Tarefa 4, etapa 8 (14/12): commit da sessão mais novo que a última anotação dela ganha o aviso
    cm=await b.new_page(viewport={"width":1200,"height":900}); await cm.add_init_script(mock)
    await cm.add_init_script("window.__COMMITS=[{sha:'b'.repeat(40),html_url:'x',commit:{message:'m',committer:{date:'%sT23:50:00-03:00'}}}];" % HOJE)
    await cm.goto(PAGINA); await cm.wait_for_timeout(1500)
    av = await cm.evaluate("() => { const e = document.querySelector('article.agente[aria-labelledby=ag-sessao] .sem-anot'); return e ? e.textContent : ''; }")
    outro = await cm.evaluate("() => document.querySelectorAll('article.agente:not([aria-labelledby=ag-sessao]) .sem-anot').length")
    await cm.close()
    assert av.startswith("Sem anotação desde ") and "último commit às" in av and not outro, "faltou o aviso de commit sem anotação: %r %r" % (av, outro)
    rg=await b.new_page(viewport={"width":1200,"height":900}); await rg.add_init_script(mock)
    await rg.add_init_script("window.__COMMITS=[{sha:'c'.repeat(40),html_url:'x',commit:{message:'Registro: fechamento',committer:{date:'%sT23:50:00-03:00'}}}];" % HOJE)
    await rg.goto(PAGINA); await rg.wait_for_timeout(1500)
    so_reg = await rg.evaluate("() => document.querySelectorAll('.sem-anot').length"); await rg.close()
    assert so_reg == 0, "commit só de registro acendeu o aviso"
    # Tarefa 4, etapa 10 (14/12): pergunta que está só no ESTADO.md também aparece em Esperando você
    qp=await b.new_page(viewport={"width":1200,"height":900}); await qp.add_init_script(mock)
    await qp.add_init_script("window.__FS['diario/'+%s+'.md']='# Diário\\n';window.__FS['ESTADO.md']=%s;" % (json.dumps(HOJE), json.dumps("# Estado\n\n## Perguntas ao Vini\n\n1. Levar a fábrica nova ao main? Opções: A sim ou B esperar. Recomendamos: A, porque a usuária roda improvisada.\n")))
    await qp.goto(PAGINA); await qp.wait_for_timeout(1500)
    esp_estado = await qp.inner_text("#vista-geral"); await qp.close()
    assert "Levar a fábrica nova ao main?" in esp_estado, "a pergunta do ESTADO.md não apareceu em Esperando você"
    # Tarefa 4, etapa 12 (14/12): trecho da sessão sem tarefa ganha o aviso "a conferir" ao lado de "tarefas andaram"
    sp2=await b.new_page(viewport={"width":1200,"height":900}); await sp2.add_init_script(mock)
    await sp2.add_init_script("window.__FS['diario/registro.jsonl']+='\\n'+JSON.stringify({data:%s,rodada:'04h',agente:'sessao',tarefa:null,hora:'04:12',agora:'Sem tarefa',inicio:'04:03',fim:'04:12',minutos:9});" % json.dumps(HOJE))
    await sp2.goto(PAGINA); await sp2.wait_for_timeout(1500)
    tres2 = await sp2.inner_text("#vista-geral .tres"); await sp2.close()
    assert "1 trecho da sessão sem tarefa: a conferir" in tres2.replace("\n", " "), "faltou o aviso de trecho sem tarefa: %s" % tres2
    assert "sem tarefa" not in tres.replace("\n", " "), "aviso de trecho sem tarefa sem motivo: %s" % tres
    # Tarefa 4, etapa 11 (15/12): trecho do revisor que passa por cima de uma devolução dele tem a espera pela correção dentro
    com_espera = lambda reg, conv: pg.evaluate("l => window.SALA_TESTE.revisorComEspera(l[0], l[1]).length", [reg, conv])
    rv = lambda ini, fim: {"data": HOJE, "rodada": "04h", "agente": "revisor", "tarefa": 4, "hora": fim, "inicio": ini, "fim": fim, "minutos": 12, "entregou": True}
    dv = {"data": HOJE, "rodada": "04h", "hora": "04:28", "de": "revisor", "para": "sessao", "tipo": "devolucao", "tarefa": 4, "texto": "Devolvi."}
    assert await com_espera([rv("04:16", "04:28"), rv("04:37", "04:49")], [dv]) == 0, "revisão longa de verdade, com a devolução no fim, não é espera"
    assert await com_espera([rv("04:16", "04:45")], [dv]) == 1, "faltou marcar o trecho com a espera dentro"
    assert await com_espera([rv("04:28", "04:45")], [dv]) == 0, "devolução anotada no minuto em que a revisão seguinte começa não é espera"
    assert await com_espera([rv("04:16", "04:45")], [dict(dv, de="usuario-de-teste")]) == 0, "devolução de outro agente não conta"
    assert await com_espera([rv("04:16", "04:45")], [dict(dv, tipo="resposta", texto="Aprovei a Agenda; devolvi o Funil.")]) == 1, "devolução dentro da resposta não marca a espera (etapa 41)"
    assert await com_espera([rv("04:16", "04:45")], [dict(dv, tipo="resposta", texto="Aprovado. Nada devolvido.")]) == 0, "aprovação marcou espera"
    sp3=await b.new_page(viewport={"width":390,"height":844}); await sp3.add_init_script(mock)
    await sp3.add_init_script("window.__FS['diario/registro.jsonl']+='\\n'+JSON.stringify(%s); window.__FS['diario/conversas.jsonl']+=JSON.stringify(%s)+'\\n';" % (json.dumps(rv("04:16", "04:45")), json.dumps(dv)))
    await sp3.goto(PAGINA); await sp3.wait_for_timeout(1500); await sp3.screenshot(path="/tmp/sala-espera-390.png")
    tres3 = (await sp3.inner_text("#vista-geral .tres")).replace("\n", " ")
    larg3 = await sp3.evaluate("document.documentElement.scrollWidth"); await sp3.close()
    assert "1 trecho do revisor com a espera pela correção dentro: minutos a conferir" in tres3 and larg3 <= 390, "aviso da espera do revisor: %s, largura %s" % (tres3, larg3)
    assert "espera pela correção" not in tres.replace("\n", " "), "aviso da espera do revisor sem motivo: %s" % tres

    # Tarefa 4, etapa 16 (17/12): falha que passou depois na mesma tarefa já foi arrumada, mesmo que quem passou seja outro agente
    ult = lambda *ls: pg.evaluate("l => window.SALA_TESTE.ultimosTestes(l[0], l[1])", [[dict(data=HOJE, agente=a_, tarefa=t_, testes=x) for a_, t_, x in ls], HOJE])
    assert await ult(("revisor", 11, "painel 703, 1 falha no teste novo"), ("sessao", 11, "painel 703 OK")) == {"revisor": "passando", "sessao": "passando"}, "falha arrumada ainda aparece"
    assert await ult(("sessao", 11, "painel 703 OK"), ("revisor", 11, "1 falha")) == {"revisor": "falhando", "sessao": "passando"}, "falha depois de passar sumiu"
    assert await ult(("revisor", 11, "1 falha"), ("sessao", 4, "sala OK")) == {"revisor": "falhando", "sessao": "passando"}, "passar em outra tarefa escondeu a falha"
    assert await ult(("revisor", None, "2 falhas"), ("auditor", None, "sala OK")) == {"revisor": "falhando", "auditor": "passando"}, "falha sem tarefa sumiu com o trabalho de outro"
    assert await ult(("revisor", None, "2 falhas"), ("revisor", None, "sala OK")) == {"revisor": "passando"}, "falha sem tarefa que o próprio agente arrumou"
    frases = ["44 ligados OK; teste_sala falhou", "2 testes falharam", "falhando", "painel 703, 1 falha no teste novo", "0 falhas", "painel 9 OK, 0 falhando", "OK; 3 testes novos falham sem a mudança", "painel 706 OK", ""]
    classes = await pg.evaluate("l => l.map(window.SALA_TESTE.classeTeste)", frases)
    assert classes == ["falhando"] * 4 + ["passando"] * 4 + [""], "frase de teste mal lida: %s" % list(zip(frases, classes))
    # Tarefa 4, etapa 37 (revisor, 27/12): a falha conhecida do ambiente não pinta o selo de vermelho; outra falha junto, sim
    frases = ["painel 911 OK; agente-de-vendas 1 falha do ambiente; teste_sala OK", "painel 875 OK; Sala OK; agente 1 falha antiga",
              "agente-de-vendas 397, 1 falha antiga do ambiente", "painel 2 falhando; agente 1 falha antiga", "1 falha nova no painel",
              "agente-de-vendas 5 falhas antigas", "2 falhas do ambiente", "11 falha antiga"]
    classes = await pg.evaluate("l => l.map(window.SALA_TESTE.classeTeste)", frases)
    assert classes == ["passando"] * 3 + ["falhando"] * 5, "falha do ambiente mal lida: %s" % list(zip(frases, classes))
    amb = await pg.evaluate("l => l.map(window.SALA_TESTE.soAmbiente)", frases)
    assert amb == [True, True, True, True, False, False, False, False], "falha do ambiente não reconhecida: %s" % list(zip(frases, amb))
    # Tarefa 4, etapa 18 (17/12): minuto negativo e agente que não existe ficam marcados na Visão geral
    er = lambda *ls: pg.evaluate("l => window.SALA_TESTE.errosDoRegistro(l[0], l[1])", [list(ls), HOJE])
    assert await er({"data": HOJE, "agente": "sessao", "minutos": 5}, {"data": "2026-12-08", "agente": "ninguem", "minutos": -3}) == [], "aviso do registro sem motivo"
    sp4=await b.new_page(viewport={"width":390,"height":844}); await sp4.add_init_script(mock)
    ruins = [dict(rv("04:16", "04:28"), tarefa=99, minutos=-3, testes="painel 2 falhando"), dict(rv("04:30", "04:31"), agente="revisora", minutos=1), dict(rv("04:40", "04:41"), agente="sessao", tarefa=99, minutos=1, testes="painel 9 OK")]
    await sp4.add_init_script("window.__FS['diario/registro.jsonl']+=%s;" % json.dumps("".join("\n" + json.dumps(x) for x in ruins)))
    await sp4.goto(PAGINA); await sp4.wait_for_timeout(1500); await sp4.screenshot(path="/tmp/sala-registro-390.png")
    assert await sp4.inner_text("#vista-geral .registro-erro") == "Anotação a conferir: 1 linha com minutos negativos; agente que não existe: revisora.", "aviso do registro errado"
    assert await sp4.evaluate("document.documentElement.scrollWidth") <= 390, "aviso do registro passa da largura"
    await sp4.evaluate("location.hash='#tarefas'"); await sp4.wait_for_timeout(400)
    t99 = await sp4.evaluate("[...document.querySelectorAll('#vista-tarefas .ct')].filter(c => c.textContent.includes('Tarefa de teste da Sala')).map(c => c.querySelectorAll('.testes.falhando').length)")
    assert t99 and not any(t99), "a tarefa arrumada aparece como falhando: %s" % t99
    await sp4.evaluate("location.hash='#geral'"); await sp4.wait_for_timeout(400)
    # Tarefa 4, etapa 17 (17/12): sem etapas, nada de barra com 0%
    zero = await sp4.evaluate("[...document.querySelectorAll('article.agente')].filter(a => /ainda sem etapas|Sem trabalho|Aguardando/.test(a.textContent)).map(a => [!!a.querySelector('.trilho'), /0%/.test(a.textContent)])")
    assert zero and all(x == [False, False] for x in zero), "quem não tem etapas ainda mostra barra: %s" % zero
    await sp4.close()
    assert await pg.locator("#vista-geral .registro-erro").count() == 0, "aviso do registro sem erro nenhum"

    # Tarefa 4, etapa 5 (14/12): hora do ESTADO.md que ainda não chegou fica marcada "a conferir"
    fp=await b.new_page(viewport={"width":1200,"height":900}); await fp.add_init_script(mock)
    await fp.add_init_script("window.__FS['ESTADO.md']=%s;" % json.dumps("# Estado\n\nÚltima atualização: 31/12/2099, 07h30, no fechamento.\n\n## Próximo objetivo\n\n1. Recados do Vini.\n"))
    await fp.goto(PAGINA); await fp.wait_for_timeout(1500); await fp.evaluate("location.hash='#gestao'"); await fp.wait_for_timeout(400)
    nota_f = await fp.evaluate("() => document.querySelector('#g-plano ~ ul + p').textContent"); await fp.close()
    assert "em 31/12 às 07h30 (hora que ainda não chegou, a conferir)" in nota_f, "hora no futuro sem aviso: %s" % nota_f
    # Tarefa 4, etapa 7 (14/12): com a lista real, as telas da linha "mudança nova" pedem o sim do Vini
    assert any("Números do mês" in x and "Mudança nova esperando você" in x for x in sit_real), "Números do mês devia esperar o Vini: %s" % sit_real
    assert any("Agenda" in x and "fora da lista: a conferir" in x for x in sit_real), "Agenda mexida fora da lista devia ficar a conferir: %s" % sit_real
    assert not any("Funil" in x and "a conferir" in x for x in sit_real), "Funil não mudou: %s" % sit_real
    # Tarefa 4, etapa 14 (16/12): cada tela com a sua data de aprovação, na frase e na conferência do registro
    # Etapa 15 (16/12): só a proposta mais nova pergunta, e três opções viram três botões
    op = lambda t: pg.evaluate("t => window.SALA_TESTE.separarOpcoes(t)", t)
    for texto, certo in (("todos, alguns ou nenhum", ["todos", "alguns", "nenhum"]), ("sim ou não", ["sim", "não"]), ("A ou B", ["A", "B"]), ("A Bia ou o dono", ["A Bia", "o dono"]),
                         ("A no painel, com giro ou custo, ou B no Bling", ["A no painel, com giro ou custo", "B no Bling"]),
                         ("A já, B em janeiro ou C nunca", ["A já", "B em janeiro", "C nunca"]),
                         ("A (sim, você confere) ou B (ignorar)", ["A (sim, você confere)", "B (ignorar)"]),
                         ("sim (hoje, ou amanhã) ou não", ["sim (hoje, ou amanhã)", "não"])):
        assert await op(texto) == certo, "opções de %r: %s" % (texto, await op(texto))
    q14=await b.new_page(viewport={"width":390,"height":844}); await q14.add_init_script(mock)
    nova = "# Proposta\n\n## Perguntas ao Vini\n\n1. Começar por qual pedaço? Opções: preço, prazo ou desconto. Recomendamos: preço, porque vem primeiro.\n"
    velha = "# Proposta\n\n## Perguntas ao Vini\n\n1. Pergunta da proposta velha? Opções: sim ou não. Recomendamos: sim, porque sim.\n"
    reg_antes = {"data": "2026-12-05", "rodada": "04h", "agente": "sessao", "tarefa": 14, "hora": "05:00", "agora": "Mexeu em Conexões", "inicio": "04:03", "fim": "05:00", "minutos": 57, "tela": "Conexões"}
    await q14.add_init_script("""(() => { const F = window.__FS, l = 'lista-de-melhorias.md';
      F[l] = F[l].replace(/^- Telas aprovadas pelo Vini em 10\\/12:.*$/m, '- Telas aprovadas pelo Vini em 10/12: Início, Funil (desde 02/12), Conexões (desde 02/12), Agenda.').replace(/^- Telas com mudança nova esperando o Vini: Números.*$/m, '- Telas com mudança nova esperando o Vini: nenhuma.');
      F['diario/registro.jsonl'] += '\\n' + JSON.stringify(%s); F['diario/' + %s + '.md'] = '# Diário\\n'; F['ESTADO.md'] = '# Estado\\n';
      F['descoberta/2026-12-08/proposta.md'] = %s; F['descoberta/2026-12-09/proposta.md'] = %s;
      window.__DIRS.descoberta.push({name:'2026-12-09', type:'dir', path:'descoberta/2026-12-09'}); })();""" % tuple(json.dumps(x) for x in (reg_antes, HOJE, velha, nova)))
    await q14.goto(PAGINA); await q14.wait_for_timeout(2500)
    esp14 = await q14.inner_text("#vista-geral")
    bts = await q14.evaluate("() => [...document.querySelectorAll('#vista-geral button')].map(x => x.textContent)")
    # revisor (30/12): "Ver na Gestão" leva direto a Telas do produto, e não ao topo da Gestão
    if "Ver na Gestão" in bts:
      await q14.click("#vista-geral button:has-text('Ver na Gestão')"); await q14.wait_for_timeout(400)
      topo_telas = await q14.evaluate("() => { const g = document.getElementById('g-telas'); return g && !document.getElementById('vista-gestao').hidden ? Math.round(g.getBoundingClientRect().top) : null; }")
      assert topo_telas is not None and 0 <= topo_telas < 200, "Ver na Gestão não chegou em Telas: %s" % topo_telas
      await q14.evaluate("location.hash='#geral'"); await q14.wait_for_timeout(400)
    await q14.evaluate("location.hash='#gestao'"); await q14.wait_for_timeout(400)
    if await q14.evaluate("() => { const x = document.getElementById('btnTelasAprov'); return !!x && x.getAttribute('aria-expanded') === 'false'; }"): await q14.click("#btnTelasAprov")
    sit14 = {n: s for n, s in await q14.evaluate("() => [...document.querySelectorAll('#vista-gestao .tela-it')].map(li => [li.querySelector('h3') ? li.querySelector('h3').textContent : '', li.innerText])")}
    await q14.close()
    assert "Começar por qual pedaço?" in esp14 and "Pergunta da proposta velha?" not in esp14, "só a proposta mais nova pergunta: %s" % esp14[:600]
    assert all(x in bts for x in ("Preço", "Prazo", "Desconto")), "três opções deviam ser três botões: %s" % bts
    assert "Aprovada por você em 02/12" in sit14["Funil"] and "Aprovada por você em 10/12" in sit14["Início"], "data de cada tela: %s" % sit14
    assert "fora da lista: a conferir" in sit14["Conexões"], "mexida depois da data dela devia ficar a conferir: %s" % sit14["Conexões"]
    # Supervisão de 30/12: a conferir há mais de 2 dias sobe para Esperando você, com a data e o botão para a Gestão
    assert "A conferir: a tela Conexões mudou em 05/12 e não está na lista de mudanças" in esp14 and "Ver na Gestão" in bts, "a conferir antigo não subiu: %s" % esp14[:800]
    # Tarefa 4, etapa 23 (o Vini disse sim em 21/12): tela cujo arquivo mudou num commit de hoje fica a conferir, sem o campo tela
    c23=await b.new_page(viewport={"width":1200,"height":900}); await c23.add_init_script(mock)
    await c23.add_init_script("""(() => { const F = window.__FS, l = 'lista-de-melhorias.md';
      F[l] = F[l].replace(/^- Telas aprovadas pelo Vini em 10\\/12:.*$/m, '- Telas aprovadas pelo Vini em 10/12: Início, Clientes, Funil.').replace(/^- Telas com mudança nova esperando o Vini: Números.*$/m, '- Telas com mudança nova esperando o Vini: nenhuma.');
      F['diario/registro.jsonl'] = ''; F['ESTADO.md'] = '# Estado\\n';
      window.__COMMITS = [{sha:'e'.repeat(40),html_url:'x',commit:{message:'Ficha',committer:{date:%s}}},
                          {sha:'f'.repeat(40),html_url:'x',commit:{message:'Base',committer:{date:%s}}},
                          {sha:'9'.repeat(40),html_url:'x',commit:{message:'Antigo',committer:{date:'2020-01-01T10:00:00-03:00'}}}];
      window.__ARQS = {['9'.repeat(40)]: ['agente-de-vendas/painel-do-vendedor/web/js/02a-inicio.js'], ['e'.repeat(40)]: ['agente-de-vendas/painel-do-vendedor/web/js/04-clientes.js', 'agente-de-vendas/painel-do-vendedor/web/app.js'],
                       ['f'.repeat(40)]: ['agente-de-vendas/painel-do-vendedor/web/js/01-base.js', 'agente-de-vendas/painel-do-vendedor/web/estilo.css']}; })();""" % (json.dumps(HOJE + "T05:10:00-03:00"), json.dumps(HOJE + "T05:20:00-03:00")))
    await c23.goto(PAGINA); await c23.wait_for_timeout(2500)
    geral23 = await c23.inner_text("#vista-geral")
    await c23.evaluate("location.hash='#gestao'"); await c23.wait_for_timeout(400)
    if await c23.evaluate("() => { const x = document.getElementById('btnTelasAprov'); return !!x && x.getAttribute('aria-expanded') === 'false'; }"): await c23.click("#btnTelasAprov")
    sit23 = {n: s_ for n, s_ in await c23.evaluate("() => [...document.querySelectorAll('#vista-gestao .tela-it')].map(li => [li.querySelector('h3') ? li.querySelector('h3').textContent : '', li.innerText])")}
    lidos23 = await c23.evaluate("window.__LIDOS || 0")
    fonte23 = await c23.inner_text("#telas-fonte")
    await c23.close()
    assert "pelos arquivos de 2 de 2 commits da semana" in fonte23 and "a conferir" not in fonte23, "rodapé das telas: %s" % fonte23
    # revisor (22/12): sem a ferramenta, com mais de 150 commits, e com a lista falhando, o rodapé diz que foi só pelo registro
    for nome, extra, certo in (("sem get_commit", "window.__SEM_GET_COMMIT=true; window.__SEMANA=Array.from({length:160},(_,k)=>({sha:String(k).padStart(40,'0'),commit:{committer:{date:%s}}}));" % json.dumps(HOJE + "T05:00:00-03:00"),
                                "só pelo registro: não consegui ler os arquivos dos commits"),
                               ("lista falhou", "window.__LISTA_FALHA=true;", "só pelo registro: não consegui ler a lista de commits"),
                               # revisor (22/12): semana sem commit dizia "não consegui ler"
                               ("semana sem commit", "window.__SEMANA=[];", "pelo registro: nenhum commit nos últimos 7 dias")):
      cx=await b.new_page(viewport={"width":390,"height":844}); await cx.add_init_script(mock); await cx.add_init_script(extra)
      await cx.goto(PAGINA); await cx.wait_for_timeout(2500); await cx.evaluate("location.hash='#gestao'"); await cx.wait_for_timeout(400)
      fx = await cx.inner_text("#telas-fonte"); await cx.close()
      assert certo in fx, "%s: %s" % (nome, fx)
    assert "fora da lista: a conferir" in sit23.get("Clientes", ""), "Clientes mudou num commit de hoje e devia ficar a conferir: %s" % sit23
    assert "A conferir: a tela Clientes" not in geral23, "a conferir de hoje não deve subir para Esperando você ainda"
    assert "a conferir" not in sit23.get("Início", "") and "a conferir" not in sit23.get("Funil", ""), "base e estilo não marcam tela: %s" % sit23
    assert lidos23 == 2, "cada commit da semana lido uma vez, e o de fora da semana não: %s" % lidos23
    assert "entregas" not in tres and "6 tarefas andaram" in tres.replace("\n"," "), "números do topo errados: %s" % tres
    assert len(sit_real) == 11 and not any("Sem situação escrita" in s for s in sit_real), "com a lista real, alguma tela ficou sem situação: %s" % sit_real
    # C3 (5), 11/12: lista numerada e linha sem "quem:" também são plano (antes sumiam e a tela dizia que não havia plano)
    dn = "# Diário\n\n### De onde a rodada das 6h continua\n\n1. Item (3) da ordem do Vini, próxima tela: Reuniões, depois Funil.\n2. Cada agente usa nome próprio nos scripts.\n- Tarefa 16 (construtor): pé da revisão dizendo o que cada botão faz; Confirmar do lado pessoal também no quadro Entrou agora; contador de Tarefas igual no ícone e no Início (16 contra 15). Depois o item 2.\n  - detalhe recuado não é item\n\n### Para o Vini\n\n- Nenhuma pergunta.\n"
    for larg in (390, 320):
      np_=await b.new_page(viewport={"width":larg,"height":800}); await np_.add_init_script(mock)
      await np_.add_init_script("window.__FS['diario/'+%s+'.md']=%s;" % (json.dumps(HOJE), json.dumps(dn)))
      await np_.goto(""+PAGINA+"#gestao"); await np_.wait_for_timeout(1500)
      pn = await np_.evaluate("() => ({tit: document.getElementById('g-plano').textContent, itens: [...document.querySelectorAll('#vista-gestao .plano-it')].map(li => li.innerText.replace(/\\n/g,' | ')), larga: document.documentElement.scrollWidth > innerWidth})")
      await np_.screenshot(path="/tmp/sala-plano-%d.png" % larg, full_page=True); await np_.close(); print("plano numerado (%d px):" % larg, pn)
      assert pn["tit"] == "Plano da rodada das 6h", "título do plano errado: %s" % pn
      assert pn["itens"] == ["Item (3) da ordem do Vini, próxima tela: Reuniões, depois Funil.", "Cada agente usa nome próprio nos scripts.", "Tarefa 16 (construtor) | pé da revisão dizendo o que cada botão faz; Confirmar do lado pessoal também no quadro Entrou agora; contador de Tarefas igual no ícone e no Início (16 contra 15). Depois o item 2."], "plano devia ter um item por linha, texto inteiro: %s" % pn
      assert not pn["larga"], "plano passa da largura em %d px" % larg
    # C3 (6): custo em minutos por tarefa (todos os trechos, última linha de cada) e por tela
    custo = await pg.evaluate("Object.fromEntries([...document.querySelectorAll('#vista-gestao .custo-it')].map(li => [li.querySelector('h3').textContent.split('.')[0], li.innerText.replace(/\\n/g,' | ')]))"); print("custo:", custo)
    assert "33 min" in custo.get("Tarefa 14","") and "3 trechos" in custo["Tarefa 14"], "custo da tarefa 14 errado (21 + 2 + 10): %s" % custo
    assert "29 min" in custo.get("Tarefa 4","") and "2 agentes" in custo["Tarefa 4"], "custo da tarefa 4 errado (8 + 16 + 5): %s" % custo
    # etapa 35 (26/12): o trecho de 08/12 é da tarefa 0 (a descoberta), e não "sem número"
    assert "20 min" in custo.get("Tarefa 0","") and "Descoberta" in custo["Tarefa 0"] and "Sem número de tarefa" not in custo, "trecho da tarefa 0 errado: %s" % custo
    ct = await pg.inner_text("#vista-gestao .custo-tela"); print("por tela:", ct.replace("\n"," | "))
    assert "Agenda: 17 min" in ct and "Sem dado" not in ct, "custo por tela errado (10 + 7 pelos horários): " + ct
    assert "Reuniões: 12 min" in ct, "Por tela ignorou a tela escrita só na primeira linha do trecho: " + ct
    assert "Funil: 4 min" in ct and "Clientes: 5 min" in ct, "trecho com duas telas somado errado (4 e 9 - 4): " + ct
    # sobra do revisor (13/12): nome de tela que a Sala não conhece era ignorado sem aviso; apelido antigo soma na tela certa
    assert not await pg.locator(".telas-fora").count(), "aviso de tela desconhecida sem motivo"
    tp = await b.new_page(); await tp.add_init_script(mock)
    reg2 = reg.replace(json.dumps("Funil"), json.dumps("Números")).replace(json.dumps("Reuniões"), json.dumps("Reunião"))
    await tp.add_init_script("window.__FS['diario/registro.jsonl']=%s;" % json.dumps(reg2))
    await tp.goto(""+PAGINA+"#gestao"); await tp.wait_for_timeout(1500)
    fora = await tp.locator(".telas-fora").all_inner_texts(); por = await tp.inner_text("#vista-gestao .custo-tela"); await tp.close()
    assert len(fora) == 1 and "“Reunião”" in fora[0] and "Números" not in fora[0] and "Números do mês: 4 min" in por, "nome de tela desconhecido sem aviso: %s %s" % (fora, por)
    assert "40 min" in custo.get("Tarefa 98","") and "4 trechos" in custo["Tarefa 98"], "custo da tarefa 98 errado (12 + 9 + 7 pelos horários + 12): %s" % custo
    gt = await pg.inner_text("#vista-gestao"); assert "1 trecho sem minutos anotados contado pelo início e fim" in gt and "1 trecho terminado com minutos não anotados" in gt, "trecho sem minutos não foi calculado nem marcado"
    # C3 (3): regras em vigor com data (CLAUDE.md) e decisões do Vini gravadas nos recados
    regras = await pg.evaluate("[...document.querySelectorAll('#vista-gestao .regra-it')].map(li => li.innerText.replace(/\\n/g,' | '))"); print("regras:", regras)
    decs = await pg.evaluate("[...document.querySelectorAll('#vista-gestao .dec-it')].map(li => li.innerText.replace(/\\n/g,' | '))"); print("decisões:", decs)
    assert any(r.startswith("Regra 9") and "08/12" in r for r in regras), "regra 9 (conectores, decisão de 08/12) não aparece com data"
    assert not any(r.startswith("Regra 2 ") or r.startswith("Regra 2 |") for r in regras), "regra sem data apareceu"
    assert any("09:30" in d and "Decisão: Já respondida pela Sala?" in d for d in decs) and not any("Aumente o botão" in d for d in decs), "decisões do Vini erradas: %s" % decs
    await pg.click("#vista-gestao button:has-text('Aprovar Números do mês')"); await pg.wait_for_timeout(800)
    aprovTela = await pg.evaluate("Object.values(window.__DB).some(r => (r.texto||'').startsWith('Aprovado pelo Vini: tela Números do mês (tarefa 14)') && r.para === 'sessao' && r.estado === 'a ler')")
    print("aprovacao de tela gravada:", aprovTela); assert aprovTela, "a aprovação da tela não foi gravada nos recados"
    ges2 = await pg.inner_text("#vista-gestao"); assert "Aprovar Números do mês" not in ges2 and "Aprovada por você nesta Sala" in ges2, "depois de aprovar, a tela segue pedindo o sim"
    ajustes = await pg.inner_text("#vista-ajustes")
    assert "Nada entra no principal sem sua aprovação" not in ajustes and "Principal parado" in ajustes, "Configurações não dizem que o principal está parado"
    assert "até 17h" not in ajustes and "madrugada estão pausadas" in ajustes, "Configurações com horário de boletim antigo"
    await pg.evaluate("location.hash='#conversa'"); await pg.wait_for_timeout(300)
    await pg.click("text=Recado ao agente"); await pg.fill("#campoMsg","teste de recado"); await pg.click("#btnEnviarMsg"); await pg.wait_for_timeout(800)
    await pg.evaluate("location.hash='#geral'"); await pg.wait_for_timeout(500)
    itens = await pg.evaluate("[...document.querySelectorAll('.espera-item .txt')].map(x => x.innerText)")
    i92 = [x for x in itens if "Esperando com resto" in x]; print("cartão Aprovar da 92:", i92)
    # Tarefa 4, etapa 36 (revisor, 26/12): em construção com uma parte esperando o Vini ganha cartão; "Antes: esperando" não
    i97 = [x for x in itens if "Construção com parte esperando" in x]; print("cartão da 97:", i97)
    assert i97 and i97[0].startswith("Aprovar a parte pronta: ") and "Tarefa 97: o resto segue em construção." in i97[0], "tarefa com parte esperando sem cartão: %s" % itens
    assert not any("Construção com histórico" in x for x in itens), "tarefa que esperou antes ganhou cartão: %s" % itens
    # devolução do revisor (27/12): o cartão diz o que está pronto, e o sim da parte tem recado próprio, que não é o sim da tarefa inteira
    assert "Pronto para o seu sim: a parte 1. Tarefa 97: o resto segue em construção." in i97[0], "o cartão não diz qual parte espera: %s" % i97
    i90 = [x for x in itens if "Parte com etapas" in x]
    assert i90 and "Pronto para o seu sim: Etapas 8 e 4. Tarefa 90:" in i90[0], "partes que esperam, do jeito da tarefa 1: %s" % i90
    assert i90[0].split("\n")[1].startswith("Traz 1 mudança aprovada pelo revisor: 1 de %s/%s. Pronto" % (ONTEM[8:10], ONTEM[5:7])), "o cartão da parte conta mudanças de antes do sim da parte: %s" % i90
    assert "Traz" not in i97[0], "cartão da parte sem mudanças do revisor inventou novidade: %s" % i97
    await pg.evaluate("[...document.querySelectorAll('.espera-item')].find(x => x.innerText.includes('Construção com parte esperando')).querySelector('button.primario').click()"); await pg.wait_for_timeout(800)
    rec97 = await pg.evaluate("Object.values(window.__DB).map(r => r.texto || '').filter(t => t.includes('tarefa 97'))"); print("recado da 97:", rec97)
    assert len(rec97) == 1 and rec97[0].startswith("Aprovado pelo Vini: parte pronta da tarefa 97 (Construção com parte esperando): a parte 1. O resto da tarefa segue em construção."), "recado do sim da parte: %s" % rec97
    assert not any(t.startswith("Aprovado pelo Vini: tarefa 97 ") for t in rec97), "o sim da parte virou sim da tarefa inteira"
    itens = await pg.evaluate("[...document.querySelectorAll('.espera-item .txt')].map(x => x.innerText)")
    assert not any("Construção com parte esperando" in x for x in itens), "depois do sim, o cartão da parte continua pedindo: %s" % itens
    # revisor (27/12): a janela da tarefa com a parte já aprovada não pede o sim de novo
    await pg.evaluate("location.hash='#tarefas'"); await pg.wait_for_timeout(300)
    await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct .abrir')].find(b => b.textContent.startsWith('97.')).click()"); await pg.wait_for_timeout(200)
    aviso97 = await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct')].filter(a => a.querySelector('.abrir').textContent.startsWith('97.')).map(a => (a.querySelector('.aviso-ct') || {}).textContent || '')[0]")
    pede = await pg.evaluate("!!document.querySelector('#dlgTarefa .decisao')"); await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
    await pg.evaluate("[...document.querySelectorAll('#vista-tarefas article.ct .abrir')].find(b => b.textContent.startsWith('90.')).click()"); await pg.wait_for_timeout(200)
    pede90 = await pg.evaluate("(document.querySelector('#dlgTarefa .decisao') || {}).innerText || ''"); await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
    await pg.evaluate("location.hash='#geral'"); await pg.wait_for_timeout(300)
    assert not pede, "a janela da 97 pede o sim da parte já aprovada"
    assert not aviso97, "depois do sim, o cartão da 97 ainda diz que a parte espera: %r" % aviso97
    assert "Uma parte espera você: Etapas 8 e 4." in pede90 and "Aprovar a parte" in pede90, "a janela da 90 não oferece o sim da parte: %r" % pede90
    assert i92 and "Traz 2 mudanças aprovadas pelo revisor: 2 de %s/%s." % (ONTEM[8:10], ONTEM[5:7]) in i92[0], "o cartão Aprovar não diz o que traz: %s" % i92
    assert "Tela que muda: Números do mês." in i92[0] and "Sala" not in i92[0], "o cartão Aprovar não diz quais telas mudam: %s" % i92
    assert any("Tarefa de teste da Sala" in x and "Tarefa 99, esperando o seu sim." in x for x in itens), "sem registro, o cartão devia seguir com a linha de antes: %s" % itens
    await pg.click(".espera-item button:has-text('Aprovar')"); await pg.wait_for_timeout(800)
    aprov = await pg.evaluate("Object.values(window.__DB).some(r => (r.texto||'').startsWith('Aprovado pelo Vini: pedido de aprovação #1 '))")
    print("aprovacao gravada:", aprov); assert aprov, "a aprovacao do pedido nao foi gravada"
    if await pg.locator(".espera-item button:has-text('Aprovar')").count():
      await pg.click(".espera-item button:has-text('Aprovar')"); await pg.wait_for_timeout(800)
    aprovT = await pg.evaluate("Object.values(window.__DB).some(r => (r.texto||'').startsWith('Aprovado pelo Vini: tarefa '))")
    print("aprovacao de tarefa gravada:", aprovT); assert aprovT, "a aprovacao da tarefa nao foi gravada"
    await pg.screenshot(path="/tmp/sala-aprovado.png")
    await pg.click("text=Abrir o Vendas em Dia >> nth=0"); await pg.wait_for_timeout(3000)
    await pg.screenshot(path="/tmp/sala-sistema.png")
    fr=pg.frame_locator("#dlgSistema iframe"); print("demo titulo:", await fr.locator("body").inner_text(timeout=5000)[:0] if False else "")
    await pg.keyboard.press("Escape")
    gravados = await pg.evaluate("Object.keys(window.__DB).length"); print("recados gravados na Sala:", gravados)
    assert gravados >= 1, "o recado nao foi gravado"
    m=await b.new_page(viewport={"width":390,"height":844}); await m.add_init_script(mock); await m.goto(""+PAGINA+"#geral"); await m.wait_for_timeout(1500); await m.screenshot(path="/tmp/sala-celular.png",full_page=True)
    for larg in (390, 320):
      await m.set_viewport_size({"width":larg,"height":844}); await m.reload(); await m.wait_for_timeout(1500)
      cx = await m.evaluate("[...document.querySelectorAll('.regua .rot-m')].map(e => { const r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; })")
      sob = [(a,b) for i,a in enumerate(cx) for b in cx[i+1:] if a[0] < b[1] and b[0] < a[1] and a[2] < b[3] and b[2] < a[3]]
      print("rotulos da regua em", larg, "px:", len(cx), "sobrepostos:", len(sob)); assert not sob, "rotulos da regua um em cima do outro em %d px" % larg
    await m.set_viewport_size({"width":390,"height":844}); await m.reload(); await m.wait_for_timeout(1500); await m.screenshot(path="/tmp/sala-celular-topo.png")
    for larg in (390, 320):
      await m.set_viewport_size({"width":larg,"height":844}); await m.wait_for_timeout(300)
      cort = await m.evaluate("[...document.querySelectorAll('#navBarra .nav-item')].filter(b => { const s = b.querySelector('span'); return s.scrollWidth > s.clientWidth + 1 || s.getBoundingClientRect().height > 20 || b.getBoundingClientRect().width < 44; }).map(b => b.querySelector('span').textContent)")
      print("barra de baixo em", larg, "px, itens cortados ou estreitos:", cort); assert not cort, "barra de baixo com item cortado ou menor que 44 px em %d px: %s" % (larg, cort)
    for larg in (390, 320):
      await m.set_viewport_size({"width":larg,"height":844}); await m.evaluate("location.hash='#bastidores'"); await m.wait_for_timeout(400); await m.screenshot(path="/tmp/sala-bastidores-%d.png" % larg,full_page=True)
      fora = await m.evaluate("[...document.querySelectorAll('#vista-bastidores .filtros button')].filter(b => { const r = b.getBoundingClientRect(); return r.right > innerWidth || r.left < 0 || r.height < 44; }).map(b => b.textContent)")
      print("filtros cortados em", larg, "px:", fora); assert not fora, "filtros da Equipe cortados em %d px: %s" % (larg, fora)
      assert await m.inner_text("#navBarra [data-vista=bastidores] span") == "Equipe"
      await m.evaluate("location.hash='#gestao'"); await m.wait_for_timeout(400); await m.screenshot(path="/tmp/sala-gestao-%d.png" % larg,full_page=True)
      peq = await m.evaluate("[...document.querySelectorAll('#vista-gestao button, #btnAjustesTopo, #navBarra .nav-item')].filter(b => { const r = b.getBoundingClientRect(); return r.height < 44 || r.width < 44 || r.right > innerWidth; }).map(b => b.textContent)")
      at = await m.evaluate("[...document.querySelectorAll('#vista-gestao .atalhos-g button')].filter(b => b.getBoundingClientRect().height >= 44 && b.getBoundingClientRect().right <= innerWidth).map(b => b.textContent)")
      assert at == ["Pendências","Decisões","Telas","Qualidade","Plano","Custo"], "atalhos da Gestão no celular faltando ou cortados em %d px: %s" % (larg, at)
      larga = await m.evaluate("document.documentElement.scrollWidth > innerWidth"); assert not larga, "Gestão passa da largura da tela em %d px" % larg
      print("alvos pequenos ou cortados na Gestão em", larg, "px:", peq); assert not peq, "alvos menores que 44 px ou cortados em %d px: %s" % (larg, peq)
      # Tela Tarefas no celular: nada passa da largura, Esperando você em cima, alvos de 44 px
      await m.evaluate("location.hash='#tarefas'"); await m.wait_for_timeout(400); await m.screenshot(path="/tmp/sala-tarefas-%d.png" % larg,full_page=True)
      assert not await m.evaluate("document.documentElement.scrollWidth > innerWidth"), "Tarefas passa da largura da tela em %d px" % larg
      pq = await m.evaluate("[...document.querySelectorAll('#vista-tarefas .ct .abrir, #vista-tarefas summary')].filter(b => { const r = (b.closest('.ct') || b).getBoundingClientRect(); return r.height < 44 || r.right > innerWidth; }).map(b => b.textContent)")
      assert not pq, "alvos pequenos ou cortados em Tarefas em %d px: %s" % (larg, pq)
    await m.click("#btnAjustesTopo"); await m.wait_for_timeout(300); assert await m.evaluate("!document.getElementById('vista-ajustes').hidden"), "Ajustes do topo não abre a tela Ajustes no celular"
    # Barra de baixo do celular: colada no fim da tela em qualquer ponto da rolagem, sem cobrir o fim da página
    await m.set_viewport_size({"width":390,"height":844})
    for v in ("geral","gestao","consumo"):
      await m.evaluate(f"location.hash='#{v}'"); await m.wait_for_timeout(400)
      for y in (0, 600, 99999):
        await m.evaluate(f"scrollTo(0,{y})"); await m.wait_for_timeout(150)
        bb = await m.evaluate("(() => { const r = document.getElementById('navBarra').getBoundingClientRect(); return [Math.round(r.bottom), innerHeight]; })()")
        assert abs(bb[0] - bb[1]) <= 1, "barra de baixo fora do fim da tela em #%s rolando %d: %s" % (v, y, bb)
      cobre = await m.evaluate("document.querySelector('.vista:not([hidden])').getBoundingClientRect().bottom > document.getElementById('navBarra').getBoundingClientRect().top + 1")
      assert not cobre, "barra de baixo cobre o fim da tela #%s" % v
    await m.evaluate("scrollTo(0,0)"); await m.screenshot(path="/tmp/sala-celular-tela.png")
    # Tarefa 4, sugestões do revisor (10/12, 18h31): navegador em outro fuso (Tóquio), rodada viva desde 12h03 de Brasília.
    # (1) Linha aberta da rodada das 11h não é "Trabalhando" nem "Agora"; (2) horas sempre de Brasília.
    ctx = await b.new_context(timezone_id="Asia/Tokyo", viewport={"width":1200,"height":900}); tk = await ctx.new_page()
    tk.on("pageerror",lambda e:erros.append(str(e)))
    trig_viva={"data":[{"name":"Vendas em Dia: rodadas de hora em hora","enabled":True,"cron_expression":"3 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23 * * *","next_run_at":HOJE+"T16:03:00Z","last_run":{"status":"ROUTINE_RUN_STATUS_RUNNING","fired_at":HOJE+"T15:03:00Z","session_id":"cse_teste"}}]}
    reg_viva='\n'.join(json.dumps(x) for x in [
     {"data":HOJE,"rodada":"12h","agente":"revisor","tarefa":4,"etapas_concluidas":0,"etapas_total":2,"hora":"12:10","agora":"Conferindo a Sala nesta rodada","testes":"-","entregou":False,"inicio":"12:05","fim":None,"minutos":5,"travado":None},
     {"data":HOJE,"rodada":"11h","agente":"sessao","tarefa":4,"etapas_concluidas":1,"etapas_total":3,"hora":"11:20","agora":"Linha aberta da rodada das 11h","testes":"-","entregou":False,"inicio":"11:04","fim":None,"minutos":16,"travado":None},
     {"data":HOJE,"rodada":"12h","agente":"usuario-de-teste","tarefa":4,"etapas_concluidas":None,"etapas_total":None,"hora":"12:15","agora":"Testou a tela","testes":"nota 4","entregou":False,"inicio":"12:12","fim":"12:15","minutos":3,"travado":None}])
    await tk.add_init_script(mock); await tk.add_init_script("window.__TRIG=%s;window.__FS['diario/registro.jsonl']=%s;" % (json.dumps(trig_viva), json.dumps(reg_viva)))
    agora_tk = datetime.datetime.fromisoformat(HOJE+"T12:20:00-03:00"); await tk.clock.set_fixed_time(agora_tk)
    await tk.goto(PAGINA+"#geral"); await tk.wait_for_timeout(1500); await tk.screenshot(path="/tmp/sala-toquio.png",full_page=True)
    ag = await tk.evaluate("Object.fromEntries(['sessao','revisor'].map(id => { const a = document.querySelector('article.agente[aria-labelledby=ag-'+id+']'); const t = a.querySelector('.agora-txt'); return [id, a.querySelector('.estado').textContent + ' | ' + (t ? t.textContent : '')]; }))"); print("rodada viva às 12h03:", ag)
    assert ag["revisor"].startswith("Trabalhando") and "Agora (12:10): Conferindo" in ag["revisor"], "revisor com linha da rodada atual devia estar Trabalhando com Agora: " + ag["revisor"]
    ut = await tk.evaluate("(document.querySelector('article.agente[aria-labelledby=ag-usuario-de-teste]') || {}).textContent || ''")
    assert "Sem etapas gravadas nesta rodada" in ut, "quem trabalhou sem etapas aparece sem trabalho (etapas 24 e 39): " + ut[:200]
    # Etapa 39 (revisor, 28/12): o topo diz quem anotou trabalho sem gravar etapas; quem gravou (revisor) não entra
    se = await tk.inner_text("#vista-geral .hero .sem-etapas"); assert se == "Sem etapas gravadas: Usuária de teste", "topo não diz quem ficou sem etapas: " + se
    # Etapa 40 (revisor, 28/12): a mesma linha aberta do revisor (12:10), vista às 12:41, já não é Trabalhando
    pz = await ctx.new_page(); await pz.add_init_script(mock); await pz.add_init_script("window.__TRIG=%s;window.__FS['diario/registro.jsonl']=%s;" % (json.dumps(trig_viva), json.dumps(reg_viva)))
    await pz.clock.set_fixed_time(datetime.datetime.fromisoformat(HOJE+"T12:41:00-03:00")); await pz.goto(PAGINA+"#geral"); await pz.wait_for_timeout(1500)
    await pz.screenshot(path="/tmp/sala-parado.png",full_page=True)
    er = await pz.inner_text("article.agente[aria-labelledby=ag-revisor] .estado"); assert er == "Sem registro desde 12:10", "linha aberta há mais de 30 minutos ainda aparece como: " + er
    ic = await pz.evaluate("document.querySelector('article.agente[aria-labelledby=ag-revisor] .estado svg path').getAttribute('d')")
    assert not str(ic).startswith("M9 6v12M15 6v12"), "Sem registro desde ainda usa o ícone de pausa"
    # Revisor (29/12): o selo mais longo do cartão cabe no celular, em uma linha, sem passar da largura
    for larg in (390, 320):
      await pz.set_viewport_size({"width":larg,"height":844}); await pz.wait_for_timeout(300)
      cab = await pz.evaluate("""() => { const a = document.querySelector('article.agente[aria-labelledby=ag-revisor]'), s = a.querySelector('.estado'), r = s.getBoundingClientRect(), c = a.getBoundingClientRect();
        return {larga: document.documentElement.scrollWidth > innerWidth, fora: r.right > c.right + 1 || r.left < c.left - 1, linhas: r.height > parseFloat(getComputedStyle(s).lineHeight || 20) * 1.6 + 8, txt: s.textContent}; }""")
      assert not cab["larga"] and not cab["fora"] and not cab["linhas"], "selo Sem registro desde não cabe em %d px: %s" % (larg, cab)
      await pz.evaluate("document.querySelector('article.agente[aria-labelledby=ag-revisor]').scrollIntoView({block:'center'})"); await pz.screenshot(path="/tmp/sala-parado-%d.png" % larg)
    await pz.set_viewport_size({"width":1200,"height":900})
    await pz.clock.set_fixed_time(datetime.datetime.fromisoformat(HOJE+"T12:40:00-03:00")); await pz.reload(); await pz.wait_for_timeout(1500)
    er = await pz.inner_text("article.agente[aria-labelledby=ag-revisor] .estado"); assert er.startswith("Trabalhando"), "com 30 minutos exatos ainda é Trabalhando: " + er
    await pz.close()
    assert not ag["sessao"].startswith("Trabalhando") and "Por último (11:20)" in ag["sessao"] and "Agora" not in ag["sessao"], "linha aberta de rodada passada aparece Trabalhando ou Agora: " + ag["sessao"]
    br = agora_tk.astimezone(BR); perto = {(br + datetime.timedelta(minutes=d)).strftime("%H:%M") for d in (-1, 0, 1)}
    l2 = await tk.inner_text("#vista-geral .linha2"); fx = await tk.inner_text("#faixaTxt"); dt = await tk.inner_text("#vista-geral .data")
    rg = await tk.get_attribute("#vista-geral .regua","aria-label"); print("Tóquio:", l2, "|", fx, "|", dt, "|", rg)
    assert l2 == "Começou às 12:03.", "título com hora fora de Brasília: " + l2
    assert any(fx.endswith(h + ".") for h in perto), "faixa com hora fora de Brasília: %s (Brasília agora %s)" % (fx, br.strftime("%H:%M"))
    assert any(dt.endswith(h) for h in perto), "data do topo fora de Brasília: " + dt
    assert any(("agora " + h + ",") in rg for h in perto), "linha do tempo com hora fora de Brasília: " + rg
    await ctx.close()
    # Tarefa 4 (revisor, 11/12 07h13): rodada chamada sem nenhuma linha no registro aparece "sem registro", não "em andamento"
    ctx2 = await b.new_context(viewport={"width":390,"height":844}); sr = await ctx2.new_page(); sr.on("pageerror",lambda e:erros.append(str(e)))
    reg_velho=json.dumps({"data":"2026-12-08","rodada":"9h","agente":"sessao","tarefa":4,"etapas_concluidas":1,"etapas_total":1,"testes":"-","entregou":True,"inicio":"09:01","fim":"09:11","minutos":10,"travado":None})
    await sr.add_init_script(mock); await sr.add_init_script("window.__TRIG=%s;window.__FS['diario/registro.jsonl']=%s;" % (json.dumps(trig_viva), json.dumps(reg_velho)))
    await sr.goto(PAGINA+"#geral"); await sr.wait_for_timeout(1500); await sr.screenshot(path="/tmp/sala-sem-registro.png",full_page=True)
    h1 = await sr.inner_text("#h-geral"); l2s = await sr.inner_text("#vista-geral .linha2"); print("rodada sem registro:", h1, "|", l2s)
    assert h1 == "Rodada chamada, sem registro" and "Nenhum agente anotou trabalho ainda." in l2s, "rodada chamada sem registro aparece como andando: " + h1
    trab = await sr.evaluate("[...document.querySelectorAll('article.agente .estado')].filter(e => e.textContent.startsWith('Trabalhando')).length"); assert trab == 0, "agente Trabalhando sem linha no registro"
    for larg in (390, 320):
      await sr.set_viewport_size({"width":larg,"height":844}); await sr.wait_for_timeout(200)
      assert not await sr.evaluate("document.documentElement.scrollWidth > innerWidth"), "topo sem registro passa da largura em %d px" % larg
    await ctx2.close()
    # Tarefa 4, etapa 20 (revisor, 18/12): fechamento gravado depois do começo da rodada viva: "Rodada fechada às"; um de antes não vale
    for msg, quando, esperado in (("Fechamento: estado e diário", "12:40", "Rodada fechada às 12:40"), ("Fechamento: da rodada anterior", "11:50", "Rodada em andamento")):
      ctx3 = await b.new_context(viewport={"width":390,"height":844}); fc = await ctx3.new_page(); fc.on("pageerror",lambda e:erros.append(str(e)))
      await fc.add_init_script(mock); await fc.add_init_script("window.__TRIG=%s;window.__FS['diario/registro.jsonl']=%s;window.__COMMITS=[{sha:'d'.repeat(40),html_url:'x',commit:{message:%s,committer:{date:'%sT%s:00-03:00'}}}];" % (json.dumps(trig_viva), json.dumps(reg_viva), json.dumps(msg), HOJE, quando))
      await fc.goto(PAGINA+"#geral"); await fc.wait_for_timeout(1500)
      h1f = await fc.inner_text("#h-geral"); print("topo com fechamento das %s:" % quando, h1f)
      assert h1f == esperado, "topo depois do fechamento das %s: %s" % (quando, h1f)
      bt = await fc.inner_text("#vista-geral .hero-sis")
      assert ("Ver a sessão" in bt) == (quando == "12:40") and ("Assistir ao vivo" in bt) == (quando != "12:40"), "botão da sessão com fechamento das %s: %s" % (quando, bt)
      l2f = await fc.inner_text("#vista-geral .linha2")  # sobra de 18/12: fechada, a linha de baixo diz a próxima, e não "Começou às"
      assert l2f.startswith("Próxima rodada") == (quando == "12:40") and ("Começou" in l2f) == (quando != "12:40"), "linha de baixo com fechamento das %s: %s" % (quando, l2f)
      if quando == "12:40": await fc.screenshot(path="/tmp/sala-fechada.png")
      await ctx3.close()
    # etapa 26 (revisor, 19/12): fechada e sem próxima rodada agendada
    trig_sem_prox = json.loads(json.dumps(trig_viva)); trig_sem_prox["data"][0]["next_run_at"] = None
    ctx4 = await b.new_context(viewport={"width":390,"height":844}); fs = await ctx4.new_page(); fs.on("pageerror",lambda e:erros.append(str(e)))
    await fs.add_init_script(mock); await fs.add_init_script("window.__TRIG=%s;window.__FS['diario/registro.jsonl']=%s;window.__COMMITS=[{sha:'d'.repeat(40),html_url:'x',commit:{message:'Fechamento: fim',committer:{date:'%sT12:40:00-03:00'}}}];" % (json.dumps(trig_sem_prox), json.dumps(reg_viva), HOJE))
    await fs.goto(PAGINA+"#geral"); await fs.wait_for_timeout(1500)
    l2s = await fs.inner_text("#vista-geral .linha2"); print("fechada sem próxima:", l2s)
    assert l2s == "Sem rodada agendada.", "fechada e sem próxima rodada: " + l2s
    await ctx4.close()
    # Tarefa 4, etapa 35 (revisor, 26/12): linha sem tarefa não vira a tarefa 0; aprovação do revisor sem tarefa vira aviso; recados mais novos primeiro
    reg35 = "\n".join(json.dumps(x) for x in (
      {"data":HOJE,"rodada":"10h","agente":"sessao","tarefa":0,"etapas_concluidas":None,"etapas_total":None,"hora":"09:30","agora":"Trecho da descoberta","testes":"","entregou":False,"inicio":"09:20","fim":"09:30","minutos":10,"travado":None},
      {"data":HOJE,"rodada":"10h","agente":"sessao","tarefa":None,"etapas_concluidas":None,"etapas_total":None,"hora":"10:05","agora":"Começo da sessão","testes":"","entregou":False,"inicio":"10:03","fim":None,"minutos":2,"travado":None},
      {"data":HOJE,"rodada":"10h","agente":"revisor","tarefa":None,"etapas_concluidas":None,"etapas_total":None,"hora":"10:06","agora":"Aprovou o ajuste sem número","testes":"passando","entregou":True,"inicio":"10:05","fim":"10:06","minutos":1,"travado":None}))
    db35 = "window.__REC=[];for(let i=0;i<310;i++){const d=new Date(Date.UTC(2026,0,1)+i*3600e3);window.__REC.push({id:'r'+i,v:{quando:d.toISOString(),para:'sessao',texto:'Recado numero '+i,estado:'lido'}});}" \
      "window.__DIR=null;const __db35={doc:(p)=>({set:async()=>{}}),collection:(c)=>{let dir='asc',lim=1e9;const q={orderBy:(f,d)=>{dir=d||'asc';window.__DIR=dir;return q;},limit:(n)=>{lim=n;return q;},get:async()=>{const l=window.__REC.slice().sort((a,b)=>a.v.quando.localeCompare(b.v.quando));if(dir==='desc')l.reverse();return {docs:l.slice(0,lim).map(x=>({id:x.id,data:()=>x.v}))};}};return q;}};" \
      "const __u=window.claude.use;window.claude={use:async(n)=>n==='db'?__db35:__u(n)};"
    ctx35 = await b.new_context(viewport={"width":1200,"height":900}); p35 = await ctx35.new_page(); p35.on("pageerror",lambda e:erros.append(str(e)))
    await p35.add_init_script(mock); await p35.add_init_script("window.__FS['diario/registro.jsonl']=%s;" % json.dumps(reg35)); await p35.add_init_script(db35)
    await p35.goto(PAGINA+"#geral"); await p35.wait_for_timeout(1500)
    t35 = await p35.inner_text("article.agente[aria-labelledby=ag-sessao] .tarefa-atual"); print("sessão sem tarefa mostra:", t35)
    assert "Descoberta de 08/12" not in t35, "linha sem tarefa virou a tarefa 0: " + t35
    h35 = await p35.inner_text("#vista-geral .tres"); print("topo com aprovação sem tarefa:", h35)
    assert "1 aprovação do revisor sem número de tarefa" in h35, "aprovação do revisor sem tarefa sem aviso: " + h35
    assert "1 trecho da sessão sem tarefa" in h35, "trecho da tarefa 0 contado como sem tarefa, ou a linha sem tarefa sumiu: " + h35
    await p35.evaluate("location.hash='#gestao'"); await p35.wait_for_timeout(400)
    c35 = await p35.evaluate("Object.fromEntries([...document.querySelectorAll('#vista-gestao .custo-it')].map(li => [li.querySelector('h3').textContent.split('.')[0], li.innerText.replace(/\\n/g,' | ')]))"); print("custo etapa 35:", c35)
    assert "3 min" in c35.get("Sem número de tarefa","") and "10 min" in c35.get("Tarefa 0",""), "custo errado (sem tarefa: 2 da sessão + 1 do revisor; tarefa 0: 10): %s" % c35
    rec35 = await p35.evaluate("window.SALA_TESTE.recadosDaSala().then(l => l.map(x => x[1]).join('\\n'))")
    assert await p35.evaluate("window.__DIR") == "desc" and "Recado numero 309" in rec35 and "Recado numero 0\n" not in rec35, "a Sala não leu os recados mais novos"
    assert rec35.index("Recado numero 308") < rec35.index("Recado numero 309"), "recados fora da ordem do dia"
    await ctx35.close()
    # revisor (29/12), sessão de 30/12: conversa que cita commit fora do homologacao ganha aviso; aprovação do revisor sem tarefa ganha marca.
    # Com a lista de commits falhando, não há como saber: nenhum aviso.
    conv_c = '\n'.join(json.dumps(x) for x in [
      {"data":HOJE,"rodada":"4h","hora":"04:10","de":"sessao","para":"revisor","tipo":"pedido","tarefa":4,"texto":"Pedi revisão do abc1234 e do 7b15494."},
      {"data":HOJE,"rodada":"4h","hora":"04:11","de":"revisor","para":"sessao","tipo":"resposta","texto":"Aprovei as duas entregas."},
      {"data":HOJE,"rodada":"4h","hora":"04:12","de":"revisor","para":"sessao","tipo":"resposta","tarefa":4,"texto":"Aprovado o abc1234, com decade sem número."}])
    for nome, extra, n_aviso in (("lista lida", "window.__SEMANA=[{sha:'abc1234'+'0'.repeat(33),commit:{committer:{date:%s}}}];" % json.dumps(HOJE + "T04:05:00-03:00"), 1),
                                 ("lista falhou", "window.__LISTA_FALHA=true;", 0)):
      cc=await b.new_page(viewport={"width":390,"height":844}); erros_c=[]; cc.on("pageerror", lambda e: erros_c.append(str(e)))
      await cc.add_init_script(mock); await cc.add_init_script(extra + "window.__FS['diario/conversas.jsonl']=%s;" % json.dumps(conv_c))
      await cc.goto(PAGINA + "#bastidores"); await cc.wait_for_timeout(2500)
      av = await cc.evaluate("[...document.querySelectorAll('#vista-bastidores .bast-lista li')].map(li => [li.querySelector('p').textContent, [...li.querySelectorAll('.aviso-m')].map(x => x.textContent)])")
      larga = await cc.evaluate("document.documentElement.scrollWidth > innerWidth")
      if n_aviso: await cc.screenshot(path="/tmp/sala-bastidores-avisos.png", full_page=True)
      await cc.close(); print("avisos de commit (%s):" % nome, av)
      assert not erros_c and not larga, (erros_c, larga)
      ped = [a for p_, a in av if p_.startswith("Pedi revisão")][0]
      assert [a for a in ped if "commit" in a] == (["O commit 7b15494 não está no homologacao."] if n_aviso else []), "%s: %s" % (nome, ped)
      assert [a for p_, a in av if p_.startswith("Aprovado o abc1234")][0] == [], "aviso indevido (commit conhecido, palavra sem número ou com tarefa): %s" % av
      assert [a for p_, a in av if p_.startswith("Aprovei as duas")][0] == ["Sem número de tarefa"], "aprovação sem tarefa sem marca: %s" % av
    agora_txt = await pg.evaluate("[...document.querySelectorAll('.agora-txt')].map(x=>x.textContent).join(' | ')"); print("agora:", agora_txt)
    assert "Desenhando o modulo Agenda" in agora_txt, "o agora do agente nao apareceu"
    print("tarefas:", await pg.evaluate("document.querySelectorAll('.agente .tarefa-atual')[0].textContent"));print("faixa:", await pg.inner_text("#faixaTxt")); print("erros:",erros)
    assert not erros, erros
    await b.close()
asyncio.run(main())
