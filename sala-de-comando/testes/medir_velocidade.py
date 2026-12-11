"""Mede o tempo de abrir a Sala e o que ela baixa a cada minuto, com os arquivos reais do repositório
e um GitHub simulado que demora ATRASO_MS em cada leitura (como a conexão do Vini, que passa pela internet).
Uso: python3 sala-de-comando/testes/medir_velocidade.py [caminho/da/sala.html]
Falha se, sem commit novo, a cada minuto ela baixar arquivos, ou se ao abrir de novo não mostrar na hora o que já tinha.
Imprime: leituras e KB ao abrir, segundos até a tela mostrar dados, leituras e KB a cada minuto sem mudança.
"""
import asyncio, json, os, sys
from playwright.async_api import async_playwright

ATRASO_MS = 400
repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
pagina = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.join(repo, "sala-de-comando", "index.html")

def arquivos():
    fs, dirs = {}, {}
    for raiz in ["diario", "recados", "descoberta", "cenarios"]:
        for pasta, subpastas, nomes in os.walk(os.path.join(repo, raiz)):
            rel = os.path.relpath(pasta, repo)
            if "capturas" in rel: continue
            dirs[rel] = [{"name": n, "type": "dir", "path": rel + "/" + n} for n in sorted(subpastas)] + [{"name": n, "type": "file", "path": rel + "/" + n} for n in sorted(nomes)]
            for n in nomes:
                if n.endswith((".md", ".jsonl")): fs[rel + "/" + n] = open(os.path.join(pasta, n), encoding="utf-8").read()
    for n in ["lista-de-melhorias.md", "CLAUDE.md", "documento-do-produto.md", "ESTADO.md", "GERENTE.md"]:
        fs[n] = open(os.path.join(repo, n), encoding="utf-8").read()
    return fs, dirs

MOCK = """window.__FS=%s;window.__DIRS=%s;window.__N=0;window.__KB=0;window.__SHA='a'.repeat(40);
const __si=window.setInterval;window.__TICKS=[];window.setInterval=(f,ms)=>{window.__TICKS.push(f);return __si(f,ms*1000);};
const __dorme=ms=>new Promise(r=>setTimeout(r,ms));
const __resp=t=>{window.__KB+=t.length/1024;return {payload:{content:[{type:'text',text:t}]}};};
window.__DB={};const __dbm={doc:(p)=>({set:async(v)=>{window.__DB[p]=v;}}),collection:(c)=>{const q={orderBy:()=>q,limit:()=>q,get:async()=>{await __dorme(%d);return {docs:[]};}};return q;}};
window.claude={use:async(n)=>n==='db'?__dbm:n==='sample'?null:({callTool:async(s,t,i)=>{
 window.__N++; await __dorme(%d);
 if(t==='get_file_contents'){ if(window.__DIRS[i.path]) return __resp(JSON.stringify(window.__DIRS[i.path]));
   if(i.path in window.__FS){ window.__KB+=window.__FS[i.path].length/1024; return {payload:{content:[{type:'resource',resource:{text:window.__FS[i.path]}},{type:'text',text:'successfully downloaded text file (SHA: '+'a'.repeat(40)+')'}]}}; }
   throw Object.assign(new Error('Not Found'),{code:'tool_error'}); }
 if(t==='list_commits') return __resp(JSON.stringify([{sha:window.__SHA,html_url:'https://github.com/x/y/commit/1',commit:{message:'m',author:{date:'2026-12-11T16:00:00Z'}}}]));
 if(t==='list_pull_requests') return __resp('[]');
 if(t==='list_triggers') return __resp(JSON.stringify({data:[]}));
}})};window.__T0=performance.now();"""

async def main():
    fs, dirs = arquivos()
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={"width": 1200, "height": 900})
        await pg.add_init_script(MOCK % (json.dumps(fs), json.dumps(dirs), ATRASO_MS, ATRASO_MS))
        await pg.goto("file://" + pagina + "#tarefas")
        await pg.wait_for_function("/Dados reais|em cache|guardados/.test(document.getElementById('faixaTxt').textContent) && document.querySelectorAll('#vista-tarefas .ct, #vista-tarefas article').length > 0", timeout=60000)
        primeira = await pg.evaluate("(performance.now()-window.__T0)/1000")
        await pg.wait_for_function("/Dados reais/.test(document.getElementById('faixaTxt').textContent)", timeout=60000)
        # Tudo pronto: quando a segunda leva (dias antigos e propostas) termina e nenhuma leitura nova começa por 1,5 s.
        ant = -1
        while True:
            n = await pg.evaluate("window.__N")
            if n == ant: break
            ant = n; completa = await pg.evaluate("(performance.now()-window.__T0)/1000"); await pg.wait_for_timeout(1500)
        n0, kb0 = await pg.evaluate("[window.__N, window.__KB]")
        print("Abrir: %d leituras, %.0f KB, tela com dados em %.1f s, tudo pronto em %.1f s" % (n0, kb0, primeira, completa))
        await pg.evaluate("window.__N=0;window.__KB=0"); await pg.evaluate("Promise.all(window.__TICKS.map(f => f()))"); await pg.wait_for_timeout(ATRASO_MS * 25)
        n1, kb1 = await pg.evaluate("[window.__N, window.__KB]")
        print("A cada minuto, sem mudança no repositório: %d leituras, %.0f KB" % (n1, kb1))
        assert kb1 < 1 and n1 <= 3, "a cada minuto, sem commit novo, a Sala baixou de novo: %d leituras, %.0f KB" % (n1, kb1)
        assert primeira < 1.0, "a tela levou mais que 2 levas de leitura para ter dados: %.1f s" % primeira
        # Segunda abertura (o Vini fecha e abre a Sala): o que aparece antes de qualquer leitura terminar
        guardado = await pg.evaluate("localStorage.getItem('sala-de-comando-dados-v1')")
        pg2 = await b.new_page(viewport={"width": 1200, "height": 900}); await pg2.add_init_script(MOCK % (json.dumps(fs), json.dumps(dirs), ATRASO_MS, ATRASO_MS))
        # Em arquivo local o navegador não guarda entre páginas; aqui o que a primeira abertura guardou é posto de volta.
        if guardado: await pg2.add_init_script("try{localStorage.setItem('sala-de-comando-dados-v1', %s)}catch(e){}" % json.dumps(guardado))
        await pg2.goto("file://" + pagina + "#tarefas")
        await pg2.wait_for_function("document.querySelectorAll('#vista-tarefas article').length > 0", timeout=60000)
        faixa2 = await pg2.evaluate("document.getElementById('faixaTxt').textContent")
        assert faixa2.startswith("Mostrando o que li"), "ao abrir de novo, a Sala não mostrou o que já tinha: %s" % faixa2
        print("Abrir de novo: tela com dados em %.1f s" % (await pg2.evaluate("(performance.now()-window.__T0)/1000")))
        await b.close()

asyncio.run(main())
