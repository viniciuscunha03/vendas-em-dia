"""Teste da caixa Gerente da Sala (pedido do Vini em 11/12).

Abre a Sala com GitHub e Claude falsos, no computador e no celular, e confere:
- o botão abre e fecha a caixa, separada da Conversa;
- a pergunta vai ao Claude com o caderno do gerente, o estado e a skill;
- a resposta aparece como texto, não como HTML;
- "Mandar como recado" grava um recado para a sessão, só com o clique;
- sem permissão de consultar o Claude, a caixa diz isso em vez de travar.
Capturas em /tmp/sala-gerente*.png.
"""
import asyncio, json, os, re
from playwright.async_api import async_playwright

repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAGINA = "file://" + repo + "/sala-de-comando/index.html"
fs = {
    "GERENTE.md": "# Caderno\n\nDecisão de teste: madrugada religada.\n",
    "ESTADO.md": "# Estado\n\nPróximo objetivo: e-mail em branco.\n",
    ".claude/skills/gerente/SKILL.md": "# Gerente\n\nComece pela resposta.\n",
    "lista-de-melhorias.md": "# Lista\n\n## Tarefas\n\n### 1. Teste\n- Agente: sessao\n- Estado: a fazer\n\n### 7. Mudança nova depois de aprovada\n- Agente: sessao\n- Estado: esperando o Vini nas mudanças novas\n",
    "diario/registro.jsonl": "",
}

def mock(com_sample):
    sample = ("async(turnos,o)=>{window.__TURNOS=turnos; const q=turnos[turnos.length-1].content; const t= /pausa/.test(q) ? 'Vou pausar a madrugada.\\nAÇÃO: {\\\"tipo\\\":\\\"pausar\\\",\\\"sessao\\\":\\\"madrugada\\\"}' : /chama/.test(q) ? 'Uma sessão resolve.\\nAÇÃO: {\\\"tipo\\\":\\\"chamar_sessao\\\",\\\"pedido\\\":\\\"Arrumar a tela Tarefas\\\"}' : /hack/.test(q) ? 'Pronto.\\nAÇÃO: {\\\"tipo\\\":\\\"pausar\\\",\\\"sessao\\\":\\\"trig_qualquer\\\"}' : '<b>negrito</b> O próximo objetivo é o e-mail em branco.'; if(o&&o.onText)o.onText({text:t}); return {text:t};}"
              if com_sample else "null")
    return """window.__DADOS_DE_TESTE=true;window.__FS=%s;window.__DB={"recados/velho":{"quando":"2026-12-10T12:00:00.000Z","para":"sessao","texto":"Aprovado pelo Vini: tarefa 7 (Mudança). Sessão: aplique.","estado":"lido na sessão das 4h"}};
const __dbm={doc:(p)=>({set:async(v)=>{window.__DB[p]=v;}}),collection:(c)=>{const q={orderBy:()=>q,limit:()=>q,get:async()=>({docs:Object.entries(window.__DB).filter(([k])=>k.startsWith(c+'/')).map(([k,v])=>({id:k,data:()=>v}))})};return q;}};
const __sample=%s;
window.claude={use:async(n)=>n==='db'?__dbm:n==='sample'?__sample:({callTool:async(s,t,i)=>{
 if(t==='get_file_contents'){ if(i.path in window.__FS) return {payload:{content:[{type:'resource',resource:{text:window.__FS[i.path]}},{type:'text',text:'successfully downloaded text file (SHA: '+'a'.repeat(40)+')'}]}};
   if(i.path.endsWith('/')||!i.path.includes('.')) return {payload:{content:[{type:'text',text:'[]'}]}};
   throw Object.assign(new Error('Not Found'),{code:'tool_error'}); }
 if(t==='list_pull_requests') return {payload:{content:[{type:'text',text:'[]'}]}};
 if(t==='list_triggers') return {payload:{content:[{type:'text',text:'{"data":[]}'}]}};
 if(t==='update_trigger'||t==='fire_trigger'){ (window.__CALLS=window.__CALLS||[]).push([t,i]); return {payload:{content:[{type:'text',text:'{}'}]}}; }
 return {payload:{}};
}})};""" % (json.dumps(fs), sample)

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for w, h, suf in [(1280, 900, ""), (390, 844, "-390")]:
            pg = await b.new_page(viewport={"width": w, "height": h})
            erros = []; pg.on("pageerror", lambda e: erros.append(str(e)))
            await pg.add_init_script(mock(True))
            await pg.goto(PAGINA); await pg.wait_for_timeout(1500)
            assert await pg.is_hidden("#gerCaixa"), "caixa do gerente aberta sem clique"
            fx = await pg.inner_text("#faixaTxt"); assert fx.startswith("Dados de teste,"), "faixa das capturas do Gerente diz dados reais (etapa 38): " + fx
            if not suf:
                await pg.evaluate("window.__DB['recados/novo']={quando:new Date().toISOString(),para:'sessao',texto:'Aprovado pelo Vini: tarefa 7 (Mudança). Sessão: aplique.',estado:'a ler'}")
                await pg.click("button:has-text('Atualizar')"); await pg.wait_for_timeout(1200)
                esp2 = await pg.inner_text("body")
                assert "Aprovar: Mudança nova" not in esp2 and "Você já decidiu 1 item" in esp2, "aprovado continua em Esperando você ou sem a linha de resumo"
                del_ = await pg.evaluate("delete window.__DB['recados/novo']")
            if not suf:
                esp = await pg.inner_text("body")
                assert "Mudança nova depois de aprovada" in esp and "Você aprovou" not in esp, "aprovação antiga, já lida, aparece como aprovação da mudança nova"
            await pg.click("#gerBotao"); await pg.wait_for_timeout(200)
            assert await pg.is_visible("#gerCaixa"), "botão não abriu a caixa"
            assert await pg.get_attribute("#gerBotao", "aria-expanded") == "true"
            await pg.fill("#gerCampo", "Qual o próximo objetivo?"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(800)
            ctx = await pg.evaluate("window.__TURNOS[0].content")
            assert "madrugada religada" in ctx and "e-mail em branco" in ctx and "Comece pela resposta" in ctx, "contexto sem caderno, estado ou skill"
            resp = await pg.evaluate("[...document.querySelectorAll('#gerMsgs .ger-m.ger')].pop().textContent")
            assert "<b>negrito</b>" in resp, "resposta virou HTML em vez de texto: " + resp
            assert await pg.evaluate("document.querySelectorAll('#gerMsgs b').length") == 0
            assert not any(r for r in (await pg.evaluate("Object.values(window.__DB)")) if "Pedido do Vini" in (r.get("texto") or "")), "gravou recado sem clique"
            await pg.click("#gerAcoes button"); await pg.wait_for_timeout(400)
            recs = await pg.evaluate("Object.values(window.__DB)")
            assert any(r.get("para") == "sessao" and r.get("texto") == "Pedido do Vini pelo gerente: Qual o próximo objetivo?" and r.get("estado") == "a ler" for r in recs), "recado errado: %s" % recs
            assert await pg.evaluate("document.querySelectorAll('#gerAcoes button').length") == 0, "botão de recado continua depois de gravar"
            caixa = await pg.evaluate("(()=>{const r=document.getElementById('gerCaixa').getBoundingClientRect();return [r.left,r.right,r.top,r.bottom]})()")
            assert caixa[0] >= 0 and caixa[1] <= w + 0.5 and caixa[2] >= 0 and caixa[3] <= h + 0.5, "caixa sai da tela: %s" % caixa
            # ação com confirmação: nada acontece sem o clique
            await pg.fill("#gerCampo", "pausa a madrugada"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(800)
            assert await pg.evaluate("(window.__CALLS||[]).length") == 0, "agiu sem confirmação"
            corpo = await pg.inner_text("#gerCaixa")
            assert "AÇÃO" not in corpo and "Pausar a sessão de construção da madrugada" in corpo, "cartão de confirmação errado: " + corpo
            await pg.screenshot(path="/tmp/sala-gerente-acao%s.png" % suf)
            await pg.click("#gerAcoes button:has-text('Confirmar')"); await pg.wait_for_timeout(800)
            calls = await pg.evaluate("window.__CALLS")
            assert calls == [["update_trigger", {"trigger_id":"trig_01HEsAtzZcKcUCfnnJXTJobm","enabled":False}]], calls
            assert any("pausou" in (r.get("texto") or "") for r in await pg.evaluate("Object.values(window.__DB)")), "pausa sem registro para a sessão"
            await pg.fill("#gerCampo", "chama uma sessão"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(800)
            await pg.click("#gerAcoes button:has-text('Cancelar')"); await pg.wait_for_timeout(300)
            assert len(await pg.evaluate("window.__CALLS")) == 1, "cancelar executou a ação"
            await pg.fill("#gerCampo", "chama de novo"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(800)
            await pg.click("#gerAcoes button:has-text('Confirmar')"); await pg.wait_for_timeout(800)
            c2 = (await pg.evaluate("window.__CALLS"))[-1]
            assert c2[0] == "fire_trigger" and c2[1]["trigger_id"] == "trig_01PvrZfSt5dgyRoZF4Cahpuh" and "Arrumar a tela Tarefas" in c2[1]["text"], c2
            await pg.fill("#gerCampo", "hack"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(800)
            assert await pg.evaluate("document.querySelectorAll('.ger-acao').length") == 0, "ação fora da lista virou botão"
            await pg.evaluate("window.__CALLS=[]")
            await pg.screenshot(path="/tmp/sala-gerente%s.png" % suf)
            await pg.keyboard.press("Escape"); await pg.wait_for_timeout(200)
            assert await pg.is_hidden("#gerCaixa"), "Esc não fechou"
            assert not erros, erros
            print(suf or "1280", "ok")
        pg = await b.new_page(viewport={"width": 1280, "height": 900})
        await pg.add_init_script(mock(False)); await pg.goto(PAGINA); await pg.wait_for_timeout(1200)
        await pg.click("#gerBotao"); await pg.fill("#gerCampo", "Oi"); await pg.keyboard.press("Enter"); await pg.wait_for_timeout(500)
        txt = await pg.evaluate("[...document.querySelectorAll('#gerMsgs .ger-m.ger')].pop().textContent")
        assert "permissão" in txt, "sem Claude a caixa não avisou: " + txt
        print("sem sample ok")
        await b.close()

asyncio.run(main())
