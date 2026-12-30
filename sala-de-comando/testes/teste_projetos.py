"""Os dois sistemas na mesma Sala (pedido do Vini em 18/12, 13h33).
Abre a Sala no Financeiro em Dia com conexões simuladas e confere: lê o repositório certo, mostra o nome certo,
a equipe com o CFO de teste, só as sessões do Financeiro e só os recados do Financeiro; e volta ao Vendas em Dia."""
import asyncio, json, os, subprocess
from playwright.async_api import async_playwright

repo = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAGINA = "file://" + os.path.join(repo, "sala-de-comando", "index.html")
FIN = os.path.abspath(os.path.join(repo, "..", "financeiro-em-dia"))


def arquivos(raiz, nomes):
    fs = {}
    for n in nomes:
        caminho = os.path.join(raiz, n)
        if os.path.exists(caminho):
            fs[n] = open(caminho, encoding="utf-8").read()
    return fs


NOMES = ["lista-de-melhorias.md", "diario/registro.jsonl", "diario/conversas.jsonl", "CLAUDE.md", "ESTADO.md"]
FS = {"vendas-em-dia": arquivos(repo, NOMES), "financeiro-em-dia": arquivos(FIN, NOMES) if os.path.isdir(FIN) else {
    "lista-de-melhorias.md": "# Lista\n\n| Nº | Tarefa | Pronto quando | Estado |\n|---|---|---|---|\n| 3 | Painel do Financeiro | x | em andamento |\n",
    "CLAUDE.md": "# Financeiro", "ESTADO.md": "# Estado", "diario/registro.jsonl": "", "diario/conversas.jsonl": ""}}
TRIG = {"data": [{"name": "Vendas em Dia: sessão de construção da madrugada (4h)", "enabled": True, "next_run_at": "2026-12-19T07:03:00Z"},
                 {"name": "Financeiro em Dia: sessão de construção (18/12, 17h)", "enabled": True, "next_run_at": "2026-12-18T20:03:00Z"}]}
DB = {"recados/1-a": {"quando": "2026-12-18T15:00:00Z", "para": "sessao", "texto": "Recado do Vendas", "estado": "a ler"},
      "recados/2-b": {"quando": "2026-12-18T15:01:00Z", "para": "sessao", "texto": "Recado do Financeiro", "estado": "a ler", "projeto": "financeiro"}}

MOCK = """window.__DADOS_DE_TESTE=true;window.__FS=%s;window.__TRIG=%s;window.__DB=%s;window.__REPOS=[];
const __dbm={doc:(p)=>({set:async(v)=>{window.__DB[p]=v;}}),collection:(c)=>{const q={orderBy:()=>q,limit:()=>q,get:async()=>({docs:Object.entries(window.__DB).filter(([k])=>k.startsWith(c+'/')).map(([k,v])=>({id:k,data:()=>v}))})};return q;}};
window.claude={use:async(n)=>n==='db'?__dbm:n==='sample'?null:({callTool:async(s,t,i)=>{
 if(i && i.repo) window.__REPOS.push(i.repo);
 if(t==='get_file_contents'){ const f=(window.__FS[i.repo]||{}); if(i.path in f) return {payload:{content:[{type:'resource',resource:{text:f[i.path]}},{type:'text',text:'successfully downloaded text file (SHA: '+'a'.repeat(40)+')'}]}};
   throw Object.assign(new Error('Not Found'),{code:'tool_error'}); }
 if(t==='list_pull_requests') return {payload:{content:[{type:'text',text:'[]'}]}};
 if(t==='list_commits') return {payload:{content:[{type:'text',text:'[]'}]}};
 if(t==='list_triggers') return {payload:{content:[{type:'text',text:JSON.stringify(window.__TRIG)}]}};
}})};""" % (json.dumps(FS), json.dumps(TRIG), json.dumps(DB))


async def abrir(b, projeto, largura=1200):
    pg = await b.new_page(viewport={"width": largura, "height": 900})
    erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    await pg.add_init_script(MOCK + ("if(!sessionStorage.getItem('x')){sessionStorage.setItem('x','1');localStorage.setItem('sala-projeto','%s');}" % projeto if projeto else ""))
    await pg.goto(PAGINA)
    await pg.wait_for_timeout(1500)
    return pg, erros


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg, erros = await abrir(b, "financeiro")
        repos = set(await pg.evaluate("window.__REPOS"))
        marca = await pg.text_content("#marcaProjeto")
        apertado = await pg.get_attribute('.projetos button[data-projeto="financeiro"]', "aria-pressed")
        texto = await pg.evaluate("document.body.innerText")
        print("financeiro:", repos, marca, apertado, erros)
        assert erros == [], erros
        assert repos == {"financeiro-em-dia"}, "leu outro repositório: %s" % repos
        assert marca == "Financeiro em Dia" and apertado == "true"
        assert "CFO de teste" in texto, "equipe sem o CFO de teste"
        assert "Vendas em Dia: sessão" not in texto and "sessão de construção da madrugada" not in texto, "mostrou sessão do Vendas"
        assert "Abrir o Financeiro em Dia" in texto
        largura = await (await abrir(b, "financeiro", 390))[0].evaluate("document.documentElement.scrollWidth")
        assert largura <= 390, "largura no celular: %s" % largura
        recados = await pg.evaluate("SALA_TESTE.recadosDaSala()")
        corpo = json.dumps(recados, ensure_ascii=False)
        assert "Recado do Financeiro" in corpo and "Recado do Vendas" not in corpo, corpo
        await pg.evaluate("SALA_TESTE.gravarRecado('sessao','Teste novo')")
        novo = [v for v in (await pg.evaluate("window.__DB")).values() if v["texto"] == "Teste novo"][0]
        assert novo["projeto"] == "financeiro", novo
        # Voltar ao Vendas em Dia pelo botão.
        # 30/12: a causa da falha de 1 em 3 era a escolha gravada no navegador se perder no recarregar.
        # Aqui a gravação some de propósito: a troca tem de vir pelo endereço da página.
        await pg.evaluate("(()=>{const s=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k!=='sala-projeto')s.call(this,k,v);};})()")
        await pg.click('.projetos button[data-projeto="vendas"]')
        await pg.wait_for_function("document.getElementById('marcaProjeto') && document.getElementById('marcaProjeto').textContent === 'Vendas em Dia'", timeout=10000)
        assert await pg.evaluate("localStorage.getItem('sala-projeto')") == "vendas"
        assert "projeto=" not in await pg.evaluate("location.hash"), "o endereço ficou com a troca"
        # Sem escolha guardada, abre no Vendas em Dia e lê só o repositório dele
        pv, erros_v = await abrir(b, None)
        repos_v = set(await pv.evaluate("window.__REPOS"))
        assert erros_v == [] and repos_v == {"vendas-em-dia"}, (erros_v, repos_v)
        assert "Recado do Financeiro" not in json.dumps(await pv.evaluate("SALA_TESTE.recadosDaSala()"), ensure_ascii=False)
        # Nome que não é sistema no endereço ou guardado (por exemplo "constructor") abre no Vendas em Dia, sem erro
        for nome, guardado in (("constructor", None), ("toString", "constructor")):
            pe = await b.new_page(viewport={"width": 1200, "height": 900})
            erros_e = []
            pe.on("pageerror", lambda e: erros_e.append(str(e)))
            await pe.add_init_script(MOCK + ("localStorage.setItem('sala-projeto','%s');" % guardado if guardado else ""))
            await pe.goto(PAGINA + "#ajustes&projeto=" + nome)
            await pe.wait_for_timeout(1500)
            assert erros_e == [], (nome, erros_e)
            assert await pe.text_content("#marcaProjeto") == "Vendas em Dia", nome
            assert await pe.evaluate("localStorage.getItem('sala-projeto')") in (None, guardado), nome
        await b.close()
    print("ok: dois sistemas na mesma Sala")


asyncio.run(main())
