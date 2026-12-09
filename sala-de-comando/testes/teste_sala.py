"""Teste da Sala de comando com conexões simuladas (GitHub e tarefas agendadas falsos).
Uso: python3 sala-de-comando/testes/teste_sala.py  (precisa do Playwright com Chromium)
Capturas em /tmp/sala-*.png. Falha se a página der erro de script.
"""
import json, asyncio
from playwright.async_api import async_playwright
import os
repo=os.path.abspath(os.path.join(os.path.dirname(__file__),"..",".."))
PAGINA="file://"+os.path.join(repo,"sala-de-comando","index.html")
lista=open(repo+"/lista-de-melhorias.md",encoding="utf-8").read()
reg='\n'.join([json.dumps({"data":"2026-12-08","rodada":"13h45","agente":"vendedora","tarefa":0,"etapas_concluidas":1,"etapas_total":3,"testes":"","entregou":False,"inicio":"13:50","fim":"14:10","minutos":20,"travado":None}),
 json.dumps({"data":__import__("datetime").date.today().isoformat(),"rodada":"10h","agente":"designer","tarefa":4,"etapas_concluidas":1,"etapas_total":2,"hora":"10:14","agora":"Desenhando o modulo Agenda com a semana em colunas","testes":"passando","entregou":False,"inicio":"10:06","fim":None,"minutos":8,"travado":None}),
 json.dumps({"data":"2026-12-08","rodada":"13h45","agente":"cliente-lojista","tarefa":5,"etapas_concluidas":2,"etapas_total":4,"testes":"passando","entregou":True,"inicio":"13:46","fim":"13:58","minutos":12,"travado":None})])
diario="# Diário 08/12\n\n## Rodada 13h45\n- vendedora: viveu o dia\n\n## Respostas aos recados\n- 14:20, designer: Combinado, aumento o botão.\n\n## Boletim do dia\n- Descoberta feita, proposta pronta.\n"
recado="# Recados do Vini em 08/12/2026\n\n## 13:55 para Designer\n\nAumente o botão.\n\nEstado: lido na rodada das 14h\n"
fs={"painel/demo/painel-demo.html":open(repo+"/painel/demo/painel-demo.html",encoding="utf-8").read(),"lista-de-melhorias.md":lista,"diario/registro.jsonl":reg,"diario/2026-12-08.md":diario,"recados/2026-12-08.md":recado,"documento-do-produto.md":"# Doc\n\nTexto **forte**."}
dirs={"diario":[{"name":"2026-12-08.md","type":"file","path":"diario/2026-12-08.md"},{"name":"registro.jsonl","type":"file","path":"diario/registro.jsonl"}],"recados":[{"name":"2026-12-08.md","type":"file","path":"recados/2026-12-08.md"}],"descoberta":[{"name":"2026-12-08","type":"dir","path":"descoberta/2026-12-08"}],"cenarios/lojista":[],"cenarios/consumidor":[]}
trig={"data":[{"name":"Vendas em Dia: construção de hoje (15h)","enabled":True,"next_run_at":"2026-12-08T18:00:00Z","run_once_at":"2026-12-08T18:00:00Z"},{"name":"Vendas em Dia: descoberta de hoje (13h45)","enabled":False,"run_once_at":"2026-12-08T16:45:00Z","last_run":{"status":"ROUTINE_RUN_STATUS_PENDING"}}]}
mock="""window.__FS=%s;window.__DIRS=%s;window.__TRIG=%s;window.__ESCRITO=[];
window.__DB={};const __dbm={doc:(p)=>({set:async(v)=>{window.__DB[p]=v;}}),collection:(c)=>{const q={orderBy:()=>q,limit:()=>q,get:async()=>({docs:Object.entries(window.__DB).filter(([k])=>k.startsWith(c+'/')).map(([k,v])=>({id:k,data:()=>v}))})};return q;}};
window.claude={use:async(n)=>n==='db'?__dbm:n==='sample'?null:({callTool:async(s,t,i)=>{
 if(t==='get_file_contents'){ if(window.__DIRS[i.path]) return {payload:{content:[{type:'text',text:JSON.stringify(window.__DIRS[i.path])}]}};
   if(i.path in window.__FS) return {payload:{content:[{type:'resource',resource:{text:window.__FS[i.path]}},{type:'text',text:'successfully downloaded text file (SHA: '+'a'.repeat(40)+')'}]}};
   throw Object.assign(new Error('Not Found'),{code:'tool_error'}); }
 if(t==='list_pull_requests') return {payload:{content:[{type:'text',text:'[{"number":1,"title":"Tarefa 5: cenarios","state":"open","html_url":"https://github.com/x/y/pull/1"}]'}]}};
 if(t==='list_triggers') return {payload:{content:[{type:'text',text:JSON.stringify(window.__TRIG)}]}};
 if(t==='create_or_update_file'){ window.__ESCRITO.push(i); return {payload:{}}; }
}})};""" % (json.dumps(fs),json.dumps(dirs),json.dumps(trig))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(); pg=await b.new_page(viewport={"width":1200,"height":900})
    erros=[]; pg.on("pageerror",lambda e:erros.append(str(e))); pg.on("console",lambda m: m.type=="error" and erros.append(m.text))
    await pg.add_init_script(mock)
    await pg.goto(""+PAGINA+""); await pg.wait_for_timeout(1500)
    await pg.screenshot(path="/tmp/sala-geral.png",full_page=True)
    for v in ["tarefas","conversa","diario","consumo","ajustes"]:
      await pg.evaluate(f"location.hash='#{v}'"); await pg.wait_for_timeout(400); await pg.screenshot(path=f"/tmp/sala-{v}.png",full_page=True)
    await pg.evaluate("location.hash='#conversa'"); await pg.wait_for_timeout(300)
    await pg.click("text=Recado ao agente"); await pg.fill("#campoMsg","teste de recado"); await pg.click("#btnEnviarMsg"); await pg.wait_for_timeout(800)
    await pg.evaluate("location.hash='#geral'"); await pg.wait_for_timeout(500)
    await pg.click(".espera-item button:has-text('Aprovar')"); await pg.wait_for_timeout(800)
    aprov = await pg.evaluate("Object.values(window.__DB).some(r => (r.texto||'').startsWith('Aprovado pelo Vini: pedido de aprovação #1 '))")
    print("aprovacao gravada:", aprov); assert aprov, "a aprovacao do pedido nao foi gravada"
    if await pg.locator(".espera-item button:has-text('Aprovar')").count():
      await pg.click(".espera-item button:has-text('Aprovar')"); await pg.wait_for_timeout(800)
    aprovT = await pg.evaluate("Object.values(window.__DB).some(r => (r.texto||'').startsWith('Aprovado pelo Vini: tarefa '))")
    print("aprovacao de tarefa gravada:", aprovT)
    await pg.screenshot(path="/tmp/sala-aprovado.png")
    await pg.click("text=Abrir o Vendas em Dia >> nth=0"); await pg.wait_for_timeout(3000)
    await pg.screenshot(path="/tmp/sala-sistema.png")
    fr=pg.frame_locator("#dlgSistema iframe"); print("demo titulo:", await fr.locator("body").inner_text(timeout=5000)[:0] if False else "")
    await pg.keyboard.press("Escape")
    gravados = await pg.evaluate("Object.keys(window.__DB).length"); print("recados gravados na Sala:", gravados)
    assert gravados >= 1, "o recado nao foi gravado"
    m=await b.new_page(viewport={"width":390,"height":844}); await m.add_init_script(mock); await m.goto(""+PAGINA+"#geral"); await m.wait_for_timeout(1500); await m.screenshot(path="/tmp/sala-celular.png",full_page=True)
    agora_txt = await pg.evaluate("[...document.querySelectorAll('.agora-txt')].map(x=>x.textContent).join(' | ')"); print("agora:", agora_txt)
    assert "Desenhando o modulo Agenda" in agora_txt, "o agora do agente nao apareceu"
    print("tarefas:", await pg.evaluate("document.querySelectorAll('.agente .tarefa-atual')[4].textContent"));print("faixa:", await pg.inner_text("#faixaTxt")); print("erros:",erros)
    assert not erros, erros
    await b.close()
asyncio.run(main())
