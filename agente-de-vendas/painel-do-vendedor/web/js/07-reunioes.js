/* ===================================================================== REUNIÕES E COMBINADOS
   Lista de reuniões, a reunião (transcrição, análise, o que foi decidido ou o preparo), a leitura da conversa com a
   ligação de mão dupla para a sugestão, e os combinados (linha com marca de cumprido, usada em toda parte).
   Nada grava sem o toque da vendedora; a transcrição só entra com a confirmação do consentimento. */
var EST_ICONE = { sem: "transcricao", recebida: "transcricao", analisando: "relogio", sugestao: "sugestao", registrada: "check" };
function seloEstado(est, rotulo) {
  return el("span", { "class": "est est-" + est }, [icone(EST_ICONE[est] || "nota", 16), el("span", { text: rotulo })]);
}
var RE = { leitura: null, volta: null, auto: null };

/* ---------------------------------------------------------------- combinados (linha comum) */
function linhaCombinado(c, comOrigem) {
  var quando = c.tipo === "reuniao" && c.agenda ? "Reunião " + c.agenda.data_rotulo + " às " + c.agenda.inicio + (c.agenda.convite === "rascunho" ? ", convite não enviado" : "")
    : [c.data ? "Até " + c.data_rotulo : "Sem data", c.agenda ? "na agenda " + c.agenda.data_rotulo + " às " + c.agenda.inicio : null].filter(Boolean).join(", ");
  var meta = [quando, comOrigem && c.origem ? c.origem : null].filter(Boolean).join(". ");
  var marca = el("button", { type: "button", "class": "marca" + (c.cumprido ? " sim" : ""), role: "checkbox", "aria-checked": c.cumprido ? "true" : "false",
    "aria-label": (c.cumprido ? "Cumprido: " : "Marcar como cumprido: ") + c.texto, k: "comb:" + c.id,
    on: { click: function () { agir("POST", "/api/combinados/" + c.id, { cumprido: !c.cumprido }); } } }, el("i", null, icone("check", 20)));
  return el("li", { "class": "comb" + (c.cumprido ? " pronto" : "") + (c.atrasado ? " atrasado" : "") }, [
    el("div", { "class": "tx" }, [el("span", { "class": "t", text: c.texto }),
      el("span", { "class": "m" }, [c.atrasado ? el("span", { "class": "atr" }, [icone("alerta", 14), "Atrasado. "]) : null, meta])]),
    marca]);
}
function blocoCombinados(g, titulo, destaque) {
  var nos = g.nos, cli = g.cliente;
  var abertos = nos.abertos.length + cli.abertos.length, feitos = nos.cumpridos.length + cli.cumpridos.length;
  if (!abertos && !feitos) return null;
  function lado(nome, x) {
    if (!x.abertos.length && !x.cumpridos.length) return null;
    return el("div", { "class": "lado-comb" }, [el("h3", { text: nome }),
      x.abertos.length ? el("ul", { "class": "combs" }, x.abertos.map(function (c) { return linhaCombinado(c, true); })) : el("p", { "class": "nota", text: "Nada em aberto." }),
      x.cumpridos.length ? el("details", { "class": "dobra" }, [el("summary", null, "Cumpridos (" + x.cumpridos.length + ")"),
        el("ul", { "class": "combs" }, x.cumpridos.map(function (c) { return linhaCombinado(c, true); }))]) : null]);
  }
  return el("section", { "class": "bloco-f combinados" + (destaque ? " destaque" : ""), "aria-label": titulo }, [
    el("h2", null, [titulo, el("span", { "class": "dir", text: abertos ? plural(abertos, "aberto", "abertos") : "tudo cumprido" })]),
    lado("Nós", nos), lado("Cliente", cli)]);
}

/* ---------------------------------------------------------------- lista */
function linhaReuniaoL(x) {
  return el("li", null, el("a", { "class": "lin", href: "#/reunioes/" + x.id, k: "reu:" + x.id }, [
    el("div", { "class": "tx" }, [
      el("div", { "class": "t1" }, [el("span", { "class": "nome", text: x.cliente ? x.cliente.nome : x.titulo }), el("span", { "class": "q", text: x.data_rotulo + ", " + x.inicio })]),
      tituloQueDiz(x.titulo, x.cliente) ? el("div", { "class": "b", text: x.titulo }) : null,
      el("div", { "class": "chips" }, [x.passado ? seloEstado(x.estado, x.estado_rotulo) : (x.abertos ? el("span", { "class": "est est-sem" }, [icone("tarefa", 16), el("span", { text: plural(x.abertos, "combinado aberto", "combinados abertos") })]) : el("span", { "class": "est est-sem" }, [icone("agenda", 16), el("span", { text: "Preparar" })]))])
    ]), icone("seta", 18)]));
}
/* passada de usabilidade (09/12 20h): o título do evento só aparece quando diz algo além do nome do cliente
   ("Reunião Empório Aurora" embaixo de "Empório Aurora" repetia) */
function tituloQueDiz(titulo, cliente) {
  if (!titulo || !cliente) return !!titulo;
  var resto = titulo.replace(/^reuni[aã]o\s+(com\s+)?/i, "").trim().toLowerCase();
  return !resto || cliente.nome.toLowerCase().indexOf(resto) !== 0;
}
/* lista (passada de usabilidade, 09/12 20h): o que pede ação vem primeiro (Para registrar), depois Próximas, e as já
   registradas no fim. O topo não repete o número do menu. */
function telaListaReunioes() {
  return api("GET", "/api/reunioes").then(function (r) {
    var pend = r.passadas.filter(function (x) { return x.estado !== "registrada"; });
    var feitas = r.passadas.filter(function (x) { return x.estado === "registrada"; });
    var cab = topo("Reuniões", pend.length ? null : el("p", { "class": "sub-topo", text: r.passadas.length ? "Tudo registrado" : "Nenhuma reunião nos últimos 7 dias" }));
    function secao(id, titulo, itens, vazio) {
      if (!itens.length && !vazio) return null;
      return el("section", { "class": "sec", "aria-labelledby": id }, [el("h2", { "class": "sec-t", id: id, text: titulo }),
        itens.length ? el("ul", { "class": "lista" }, itens.map(linhaReuniaoL)) : vazio]);
    }
    return [cab, el("main", { "class": "estreita" }, [
      r.pasta_novos ? el("p", { "class": "aviso-pasta" }, [icone("pasta", 18), el("span", { text: plural(r.pasta_novos, "transcrição nova", "transcrições novas") + " na pasta. Abra a reunião e toque em Adicionar transcrição, ou registre uma conversa que não está na agenda." })]) : null,
      r.pasta_novos ? botao([icone("pasta", 18), "Registrar conversa da pasta"], { "class": "bt quieto", k: "reg-pasta" }, folhaRegistrarPasta) : null,
      secao("t-registrar", "Para registrar", pend, null),
      secao("t-proximas", "Próximas", r.proximas, el("div", { "class": "papel vazio" }, [el("b", { text: "Nada marcado" }), "Reuniões novas aparecem aqui."])),
      secao("t-registradas", "Registradas, últimos 7 dias", feitas, null)
    ])];
  });
}

/* tarefa 16, item 1 da vendedora: reunião que não está na agenda. Ela escolhe o arquivo da pasta e o cliente (sugerido
   pelo nome do arquivo e por quem fala); o painel cria a reunião passada com a data da conversa e segue o fluxo de sempre.
   Toques: Registrar conversa da pasta, arquivo, cliente, consentimento, Guardar e analisar. */
/* usuária de teste, 21/12: "não sei onde fica essa pasta privado no meu computador". O caminho inteiro, para copiar
   e colar na janela de salvar da ferramenta de reunião. */
function ondeFica(p) {
  if (!p.caminho) return null;
  var caminho = el("p", { "class": "caminho", text: p.caminho, k: "caminho" });
  return el("div", { "class": "onde-fica", k: "onde-fica" }, [
    el("p", { "class": "nota", text: "Salve as conversas das reuniões nesta pasta do seu computador:" }),
    caminho,
    botao("Copiar o caminho", { "class": "bt quieto pequeno", k: "copiar-caminho" }, function () { copiar(p.caminho, "o caminho", caminho); })]);
}
function folhaRegistrarPasta() {
  var corpo = el("div", { "class": "sec" });
  function arquivos() {
    api("GET", "/api/reunioes/pasta").then(function (p) {
      limpar(corpo);
      if (!p.arquivos.length) { junta(corpo, [el("div", { "class": "vazio" }, [el("b", { text: "Nenhum arquivo novo" }), "Salve a transcrição na pasta abaixo e volte aqui."]), ondeFica(p)]); return; }
      junta(corpo, [el("p", { "class": "nota", text: "Escolha a conversa. Arquivos novos na pasta:" }), el("div", { "class": "opcoes" }, p.arquivos.map(function (a) {
        return opcao(a.nome, a.formato + ", " + a.tamanho_rotulo, function () { cliente(a.nome); }, { k: "reg-arq:" + a.nome });
      })), ondeFica(p)]);
      var b = corpo.querySelector("button"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  function cabArquivo(cf) {
    return el("p", { "class": "arq-escolhido" }, [icone("pasta", 18), el("span", { text: cf.nome + (cf.data_rotulo ? ", conversa de " + cf.data_rotulo : "") })]);
  }
  function cliente(nome) {
    api("POST", "/api/reunioes/pasta/conferir", { origem: "pasta", nome: nome }).then(function (cf) {
      var busca = el("input", { type: "search", autocomplete: "off", k: "reg-busca", placeholder: "Nome da loja ou da pessoa" });
      var achados = el("div", { "class": "opcoes" });
      var tq = null;
      busca.addEventListener("input", function () {
        clearTimeout(tq);
        tq = setTimeout(function () {
          var q = busca.value.trim();
          if (q.length < 2) { limpar(achados); return; }
          api("GET", "/api/clientes?q=" + encodeURIComponent(q)).then(function (l) {
            junta(limpar(achados), l.clientes.slice(0, 6).map(function (c) {
              return opcao(c.nome, c.pessoa !== c.nome ? c.pessoa : "", function () { conferirCliente(nome, c); }, { k: "reg-cli:" + c.id });
            }));
            if (!l.clientes.length) achados.appendChild(el("p", { "class": "nota", text: "Nenhum cliente com esse nome." }));
          });
        }, 150);
      });
      junta(limpar(corpo), [cabArquivo(cf),
        cf.falantes.length ? el("p", { "class": "nota", text: "Quem fala: " + cf.falantes.join(", ") + "." }) : null,
        el("h3", { text: "De qual cliente é a conversa?" }),
        cf.sugerido ? el("div", { "class": "opcoes" }, [opcao(cf.sugerido.nome, (cf.sugerido.pessoa !== cf.sugerido.nome ? cf.sugerido.pessoa + ". " : "") + "Sugerido pela conversa", function () { conferirCliente(nome, cf.sugerido); }, { k: "reg-sugerido" })]) : null,
        campo(cf.sugerido ? "Ou busque outro cliente" : "Busque o cliente", busca), achados,
        botao("Escolher outro arquivo", { "class": "bt quieto pequeno", k: "reg-voltar" }, arquivos)]);
      var b = corpo.querySelector("[data-k=reg-sugerido]") || busca; b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  function conferirCliente(nome, cli) {
    api("POST", "/api/reunioes/pasta/conferir", { origem: "pasta", nome: nome, cliente_id: cli.id }).then(function (cf) {
      function seguir() {
        junta(limpar(corpo), [cabArquivo(cf), el("p", { "class": "nota", text: "Cliente: " + cli.nome + ". A reunião entra na lista com a data da conversa." })].concat(
          blocoConsentimento(function () { return { origem: "pasta", nome: nome, cliente_id: cli.id }; },
            cf.privacidade,
            function (c) { return api("POST", "/api/reunioes/registrar", c).then(function (x) { return x.id; }); })));
        var b = corpo.querySelector("#tx-ok"); if (b) b.focus();
      }
      if (cf.bate) { seguir(); return; }
      junta(limpar(corpo), [cabArquivo(cf), avisoConversa(cf, arquivos, seguir)]);
      var b = corpo.querySelector("[data-k=aviso-outro]"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  abrirFolha("Registrar conversa da pasta", [el("p", { "class": "nota", text: "Para a conversa que não está na agenda." }), corpo]);
  arquivos();
}

/* ---------------------------------------------------------------- trazer a transcrição */
function paraBase64(buf) {
  var b = new Uint8Array(buf), s = "", passo = 0x8000;
  for (var i = 0; i < b.length; i += passo) s += String.fromCharCode.apply(null, b.subarray(i, i + passo));
  return btoa(s);
}
/* consentimento e os dois botões; salvar(c) grava e devolve a reunião (usado na reunião da agenda e na conversa fora da agenda) */
function blocoConsentimento(montar, privacidade, salvar) {
  var ok = el("input", { type: "checkbox", id: "tx-ok", k: "tx-ok" });
  var erro = erroCampo();
  function pegar() { if (!ok.checked) return null; var c = montar(); if (!c) return null; c.consentimento = true; return c; }
  var tudo = botao("Guardar e analisar", { "class": "bt cheio", k: "tx-guardar-analisar", disabled: true }, function () {
    var c = pegar(); if (!c) return;
    tudo.disabled = true; guardar.disabled = true; erro.textContent = "";
    var eid;
    salvar(c).then(function (id) {
      eid = id; delete MARCAS_POS[id]; /* análise nova, marcas novas (revisor, 12/12 11h16) */ return api("POST", "/api/reunioes/" + id + "/analisar", {});
    }).then(function (x) {
      fecharFolha(); RE.auto = eid;
      avisar("Transcrição guardada. " + x.mensagem, false);
      if (ESTADO.rota !== "reunioes/" + eid) { location.hash = "#/reunioes/" + eid; return null; }
      return atualizar();
    }, function (e) { tudo.disabled = !ok.checked; guardar.disabled = !ok.checked; erro.textContent = e.message; atualizar(); });
  });
  var guardar = botao("Só guardar", { "class": "bt quieto", k: "tx-guardar", disabled: true }, function () {
    var c = pegar(); if (!c) return;
    guardar.disabled = true; tudo.disabled = true; erro.textContent = "";
    salvar(c).then(function (id) {
      fecharFolha(); avisar("Transcrição guardada", true);
      if (ESTADO.rota !== "reunioes/" + id) { location.hash = "#/reunioes/" + id; return null; }
      return atualizar();
    }, function (e) { guardar.disabled = !ok.checked; tudo.disabled = !ok.checked; erro.textContent = e.message; });
  });
  ok.addEventListener("change", function () { guardar.disabled = !ok.checked; tudo.disabled = !ok.checked; });
  return [el("label", { "class": "consente", "for": "tx-ok" }, [ok, el("span", { text: "Os participantes concordaram com a gravação" })]),
    el("p", { "class": "nota", text: "Sem essa confirmação, nada é guardado. A transcrição fica só neste computador." }),
    el("p", { "class": "nota", text: privacidade }),
    erro, el("div", { "class": "tx-botoes" }, [tudo, guardar])];
}
/* tarefa 16, item 7: antes de ligar a conversa, avisa se ela parece ser de outra reunião ou de outro cliente */
function avisoConversa(cf, outro, mesmoAssim) {
  return el("div", { "class": "conf-motivos", role: "alert", k: "aviso-conversa" }, [
    el("b", { text: "Esta conversa parece ser de outra reunião ou de outro cliente." }),
    el("ul", null, cf.motivos.map(function (m) { return el("li", { text: m }); })),
    cf.falantes.length ? el("p", { "class": "nota", text: "Quem fala: " + cf.falantes.join(", ") + "." }) : null,
    botao("Escolher outro arquivo", { "class": "bt cheio", k: "aviso-outro" }, outro),
    botao("Usar mesmo assim", { "class": "bt quieto", k: "aviso-usar" }, mesmoAssim)]);
}
/* meta da tarefa 7: no celular, colando o texto, no máximo 6 toques da lista de reuniões até a reunião registrada:
   reunião, Adicionar transcrição, colar, consentimento, Guardar e analisar (a revisão abre sozinha quando a análise chega), Confirmar tudo */
function folhaAdicionar(r) {
  var corpo = el("div", { "class": "sec" });
  var entrada = el("input", { type: "file", accept: ".vtt,.srt,.txt,.md,.docx", "class": "so-leitor", tabindex: "-1", "aria-hidden": "true", k: "tx-arquivo" });
  function confirmacao(montar) {
    return blocoConsentimento(montar, r.privacidade, function (c) {
      return api("POST", "/api/reunioes/" + r.evento.id + "/transcricao", c).then(function () { return r.evento.id; });
    });
  }
  function passo2(descricao, montar) {
    junta(limpar(corpo), [descricao].concat(confirmacao(montar)));
  }
  /* item 7 da vendedora (tarefa 16): a conferência roda no arquivo antes de ligar a conversa à reunião */
  function conferirAntes(c, descricao, outro) {
    function seguir() { passo2(descricao, function () { return c; }); }
    if (/\.docx$/i.test(c.nome)) { seguir(); return; }
    api("POST", "/api/reunioes/pasta/conferir", Object.assign({ evento_id: r.evento.id }, c)).then(function (cf) {
      if (cf.bate) { seguir(); return; }
      junta(limpar(corpo), [descricao, avisoConversa(cf, outro, seguir)]);
      var b = corpo.querySelector("[data-k=aviso-outro]"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  entrada.addEventListener("change", function () {
    var f = entrada.files && entrada.files[0];
    if (!f) return;
    if (f.size > 1024 * 1024) { avisar("O arquivo passou de 1 MB.", false); return; }
    var leitor = new FileReader();
    leitor.onload = function () {
      var b64 = paraBase64(leitor.result);
      var desc = el("p", { "class": "arq-escolhido" }, [icone("arquivo", 18), el("span", { text: f.name + ", " + Math.max(1, Math.round(f.size / 1024)) + " KB" })]);
      conferirAntes({ origem: "arquivo", nome: f.name, conteudo: b64 }, desc, function () { entrada.value = ""; entrada.click(); });
    };
    leitor.onerror = function () { avisar("Não deu para ler o arquivo.", false); };
    leitor.readAsArrayBuffer(f);
  });
  function pasta() {
    api("GET", "/api/reunioes/pasta").then(function (p) {
      limpar(corpo);
      if (!p.arquivos.length) { junta(corpo, [el("div", { "class": "vazio" }, [el("b", { text: "Nenhum arquivo novo" }), "Salve a transcrição na pasta abaixo e volte aqui."]), ondeFica(p)]); return; }
      junta(corpo, [el("p", { "class": "nota", text: "Arquivos novos na pasta:" }), el("div", { "class": "opcoes" }, p.arquivos.map(function (a) {
        return opcao(a.nome, a.formato + ", " + a.tamanho_rotulo, function () {
          conferirAntes({ origem: "pasta", nome: a.nome }, el("p", { "class": "arq-escolhido" }, [icone("pasta", 18), el("span", { text: a.nome })]), pasta);
        }, { k: "pasta:" + a.nome });
      })), ondeFica(p)]);
      var b = corpo.querySelector("button"); if (b) b.focus();
    }, function (e) { avisar(e.message, false); });
  }
  /* colar é o caminho do celular: o campo já vem aberto */
  var area = el("textarea", { id: "tx-texto", rows: "6", k: "tx-texto", placeholder: "Bia: Bom dia, Marta!\nMarta: Bom dia!" });
  junta(corpo, [campo("Cole aqui a conversa", area)].concat(confirmacao(function () { return { origem: "colado", texto: area.value }; }),
    [el("p", { "class": "nota", text: "Ou traga de um arquivo:" }), el("div", { "class": "opcoes" }, [
      opcao("Escolher arquivo", "vtt, srt, txt, md ou docx", function () { entrada.click(); }, { k: "tx-de-arquivo" }),
      opcao("Da pasta do computador", "e onde salvar", pasta, { k: "tx-de-pasta" })])]));
  abrirFolha("Adicionar transcrição", [el("p", { "class": "nota", text: r.evento.titulo + ", " + r.evento.data_rotulo }), corpo, entrada]);
}
function folhaApagar(r) {
  abrirFolha("Apagar a transcrição", [
    el("p", { text: "Apaga de vez o texto desta reunião neste computador. Não dá para desfazer. O que já foi registrado na ficha continua." }),
    botao("Apagar de vez", { "class": "bt perigo", k: "tx-apagar-sim" }, function () {
      fecharFolha(); agir("POST", "/api/reunioes/" + r.evento.id + "/transcricao/apagar", {});
    })]);
}

/* ---------------------------------------------------------------- a reunião */
function cartaoTranscricao(r, acoes) {
  var t = r.transcricao;
  return el("section", { "class": "bloco-f tx-cartao", "aria-label": "Transcrição" }, [
    el("h2", null, ["Transcrição", el("span", { "class": "dir", text: t.origem_rotulo })]),
    el("div", { "class": "tx-l1" }, [icone("transcricao", 20), el("b", { text: t.nome })]),
    el("p", { "class": "nota", text: [t.duracao_rotulo, plural(t.falantes.length, "falante", "falantes") + (t.falantes.length ? ": " + t.falantes.join(", ") : ""), plural(t.falas, "fala", "falas")].filter(Boolean).join(". ") }),
    el("p", { "class": "consentiu" }, [icone("check", 16), el("span", { text: t.consentimento })]),
    t.descartados ? el("p", { "class": "consentiu", k: "tx-descartados" }, [icone("check", 16), el("span", { text: plural(t.descartados, "trecho pessoal descartado", "trechos pessoais descartados") +
      " (saúde, religião, política e afins). " + (t.descartados === 1 ? "Não fica guardado nem vai" : "Não ficam guardados nem vão") + " para o assistente." })]) : null,
    acoes ? el("div", { "class": "fila" }, acoes) : null
  ]);
}
function lerLink(r) { return link([icone("transcricao", 18), "Ler a conversa"], "#/reunioes/" + r.evento.id + "/leitura", { "class": "bt quieto pequeno", k: "ler", on: { click: function () { RE.volta = null; } } }); }
function apagarBotao(r) { return botao([icone("lixo", 18), "Apagar transcrição"], { "class": "bt quieto pequeno", k: "tx-apagar" }, function () { folhaApagar(r); }); }
var ESPERA = null;
function telaReuniao(id) {
  clearTimeout(ESPERA);
  return api("GET", "/api/reunioes/" + id).then(function (r) {
    var ev = r.evento, est = r.estado;
    var cab = topo(r.cliente ? r.cliente.nome : ev.titulo, el("p", { "class": "sub-topo", text: (tituloQueDiz(ev.titulo, r.cliente) ? ev.titulo + ", " : "") + ev.data_rotulo + ", " + ev.inicio }), { href: "#/reunioes", rot: "Reuniões" });
    var corpo = [];
    if (!ev.passado) {
      /* preparo: o que ficou combinado dos dois lados, em destaque */
      if (ev.convite === "rascunho") corpo.push(el("div", { "class": "papel convite" }, [el("p", null, [el("b", { text: "Convite ainda não enviado. " }), "O evento está na sua agenda; o cliente ainda não recebeu."]),
        botao("Enviar convite para " + (r.cliente ? r.cliente.pessoa.split(" ")[0] : "o cliente"), { "class": "bt cheio", k: "convite" }, function () { agir("POST", "/api/agenda/" + ev.id + "/convite", {}); }),
        el("p", { "class": "nota sim", text: DEMO || (ESTADO.inicio && ESTADO.inicio.simulado) ? "Simulação: nada sai do computador." : "Só envia quando você toca em Enviar." })]));
      var bc = r.abertos ? blocoCombinados(r.abertos, "Combinados com " + (r.cliente ? r.cliente.nome : "o cliente"), true) : null;
      corpo.push(bc || el("div", { "class": "papel vazio" }, [el("b", { text: "Nenhum combinado em aberto" }), "Os combinados das reuniões registradas aparecem aqui."]));
      if (r.cliente) corpo.push(link("Abrir ficha de " + r.cliente.nome, "#/clientes/" + r.cliente.id, { "class": "ligacao", k: "reu-ficha" }));
    } else if (est === "sem") {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "Traga a transcrição" }),
        "Com ela, o assistente sugere o registro e os combinados. Você confere antes de gravar.",
        el("div", { "class": "fila" }, [botao("Adicionar transcrição", { "class": "bt cheio", k: "tx-adicionar" }, function () { folhaAdicionar(r); }),
          link("Registrar sem transcrição", "#/pos/" + ev.id, { "class": "bt quieto", k: "sem-tx" })])]));
    } else if (est === "recebida") {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "Pronta para analisar" }),
        el("p", { "class": "privacidade" }, [icone("sugestao", 16), el("span", { text: r.privacidade })]),
        el("div", { "class": "fila" }, [botao("Analisar", { "class": "bt cheio", k: "analisar" }, function () { delete MARCAS_POS[ev.id]; agir("POST", "/api/reunioes/" + ev.id + "/analisar", {}); }),
          link("Registrar sem análise", "#/pos/" + ev.id, { "class": "bt quieto", k: "sem-analise" })])]));
      corpo.push(cartaoTranscricao(r, [lerLink(r), apagarBotao(r)]));
    } else if (est === "analisando") {
      corpo.push(el("div", { "class": "papel vazio passo", role: "status" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "O assistente está lendo a conversa" }),
        el("p", { "class": "privacidade" }, [icone("sugestao", 16), el("span", { text: r.privacidade })]),
        el("span", { "class": "nota", text: "Pedido às " + (r.analise ? r.analise.hora : "") + ". A sugestão aparece aqui quando chegar" + (r.assistente === "simulado" ? " (no simulado, em alguns segundos)." : ".") })]));
      corpo.push(cartaoTranscricao(r, [lerLink(r)]));
      ESPERA = setTimeout(function () { if (ESTADO.rota === "reunioes/" + id && !(FOLHA && FOLHA.open)) atualizar(); }, 1500);
    } else if (est === "sugestao" && RE.auto === id) {
      /* pediu "Guardar e analisar": a revisão abre sozinha quando a análise chega */
      RE.auto = null;
      /* 10/12 17h (vendedora): o aviso "Transcrição guardada. Análise pedida" já cumpriu o papel e, no celular,
         cobria a revisão (o Resumo); some quando a revisão abre */
      var tor = document.getElementById("torrada");
      if (tor && !tor.hidden && /^Transcrição guardada/.test(tor.textContent)) { tor.hidden = true; clearTimeout(TORRADA_T); }
      setTimeout(function () { if (ESTADO.rota === "reunioes/" + id) location.replace("#/pos/" + id); }, 0);
      corpo.push(el("div", { "class": "papel vazio passo", role: "status" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "A sugestão chegou" }),
        link("Revisar e registrar", "#/pos/" + ev.id, { "class": "bt cheio", k: "revisar" })]));
    } else if (est === "sugestao") {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "A sugestão chegou" }),
        "Confira o resumo, os combinados e as datas. Cada item mostra de onde veio na conversa.",
        el("div", { "class": "fila" }, [link("Revisar e registrar", "#/pos/" + ev.id, { "class": "bt cheio", k: "revisar" }), r.transcricao ? lerLink(r) : null])]));
      if (r.transcricao) corpo.push(cartaoTranscricao(r, [apagarBotao(r)]));
    } else {
      corpo.push(el("div", { "class": "papel vazio passo" }, [seloEstado(est, r.estado_rotulo), el("b", { text: "Reunião registrada" }),
        r.decididos.length ? "Abaixo, o que foi decidido. Marque o que já foi cumprido." : "Ficou tudo na ficha do cliente."]));
      if (r.decididos.length) {
        var g = { nos: { abertos: [], cumpridos: [] }, cliente: { abertos: [], cumpridos: [] } };
        r.decididos.forEach(function (c) { g[c.quem === "Cliente" ? "cliente" : "nos"][c.cumprido ? "cumpridos" : "abertos"].push(c); });
        corpo.push(blocoCombinados(g, "O que foi decidido", false));
      }
      if (r.transcricao) corpo.push(cartaoTranscricao(r, [lerLink(r), apagarBotao(r)]));
    }
    return [cab, el("main", { "class": "estreita" }, corpo)];
  });
}

/* ---------------------------------------------------------------- leitura da conversa */
function semAcentoCar(c) { var x = c.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); return x.length === 1 ? x : c.toLowerCase(); }
function normalizado(t) { var s = ""; for (var i = 0; i < t.length; i++) s += semAcentoCar(t.charAt(i)); return s; }
function textoComBusca(no, texto, q) {
  limpar(no);
  if (!q) { no.textContent = texto; return 0; }
  var n = normalizado(texto), i = 0, achou = 0, j;
  while ((j = n.indexOf(q, i)) >= 0) {
    if (j > i) no.appendChild(document.createTextNode(texto.slice(i, j)));
    no.appendChild(el("mark", { text: texto.slice(j, j + q.length) }));
    i = j + q.length; achou++;
  }
  if (i < texto.length) no.appendChild(document.createTextNode(texto.slice(i)));
  return achou;
}
function telaLeitura(id, alvo) {
  return api("GET", "/api/reunioes/" + id + "/transcricao").then(function (r) {
    var largo = window.matchMedia("(min-width:900px)").matches;
    var porFala = {};
    r.itens.forEach(function (it) { it.falas.forEach(function (f) { (porFala[f] = porFala[f] || []).push(it); }); });
    var volta = RE.volta && RE.volta.id === id ? RE.volta : null;
    function irItem(it) {
      var no = document.getElementById("item-" + it.id);
      if (no) { no.scrollIntoView({ block: "center", behavior: semMovimento() ? "auto" : "smooth" }); no.focus({ preventScroll: true }); }
    }
    function irFala(fid) {
      document.querySelectorAll(".fala.alvo").forEach(function (x) { x.classList.remove("alvo"); });
      var no = document.getElementById("fala-" + fid);
      if (!no) return;
      no.classList.add("alvo");
      no.scrollIntoView({ block: "center", behavior: semMovimento() ? "auto" : "smooth" });
      no.focus({ preventScroll: true });
    }
    var textos = [];
    var falas = el("ol", { "class": "falas", "aria-label": "Transcrição" }, r.falas.map(function (f) {
      var its = porFala[f.id] || [];
      var tx = el("p", { "class": "fala-tx", text: f.texto });
      textos.push([tx, f.texto]);
      return el("li", { "class": "fala" + (its.length ? " marcada" : "") + (f.lado ? " " + f.lado : ""), id: "fala-" + f.id, tabindex: "-1", "data-fala": f.id }, [
        el("span", { "class": "hora-f", text: f.inicio ? f.inicio.replace(/^00:/, "") : "" }),
        el("div", { "class": "fala-c" }, [
          f.falante ? el("span", { "class": "quem-f cor" + f.cor, text: f.falante }) : null, tx,
          its.length ? el("div", { "class": "gerou" }, its.map(function (it) {
            var rot = [el("span", { "class": "so-leitor", text: "Gerou: " }), el("b", { text: it.rotulo + ": " }), it.texto];
            return largo ? el("button", { type: "button", "class": "gerou-it", k: "gerou:" + it.id, on: { click: function () { irItem(it); } } }, [icone("sugestao", 14), el("span", null, rot)])
              : el("span", { "class": "gerou-it" }, [icone("sugestao", 14), el("span", null, rot)]);
          })) : null
        ])
      ]);
    }));
    /* busca dentro da transcrição */
    var q = el("input", { type: "search", id: "busca-tx", autocomplete: "off", placeholder: "Buscar na conversa", k: "busca-tx" });
    var conta = el("span", { "class": "conta-busca", "aria-live": "polite" });
    var marcas = [], atual = -1;
    function mostrar(i) {
      if (!marcas.length) { conta.textContent = q.value.trim() ? "Nada encontrado" : ""; return; }
      atual = (i + marcas.length) % marcas.length;
      marcas.forEach(function (m, k) { m.classList.toggle("atual", k === atual); });
      conta.textContent = (atual + 1) + " de " + marcas.length;
      marcas[atual].scrollIntoView({ block: "center", behavior: semMovimento() ? "auto" : "smooth" });
    }
    function buscar() {
      var termo = normalizado(q.value.trim());
      textos.forEach(function (x) { textoComBusca(x[0], x[1], termo.length >= 2 ? termo : ""); });
      marcas = Array.prototype.slice.call(falas.querySelectorAll("mark"));
      atual = -1;
      if (termo.length >= 2) mostrar(0); else conta.textContent = "";
    }
    var tq = null;
    q.addEventListener("input", function () { clearTimeout(tq); tq = setTimeout(buscar, 150); });
    q.addEventListener("keydown", function (ev) { if (ev.key === "Enter") { ev.preventDefault(); clearTimeout(tq); if (!marcas.length) buscar(); else mostrar(atual + (ev.shiftKey ? -1 : 1)); } });
    var barra = el("div", { "class": "barra-busca" }, [
      el("div", { "class": "busca-caixa" }, [el("label", { "for": "busca-tx", "class": "so-leitor", text: "Buscar na conversa" }), icone("busca", 20), q]),
      conta,
      el("button", { type: "button", "class": "icb", "aria-label": "Anterior", k: "busca-ant", on: { click: function () { mostrar(atual - 1); } } }, icone("cima")),
      el("button", { type: "button", "class": "icb", "aria-label": "Próximo", k: "busca-prox", on: { click: function () { mostrar(atual + 1); } } }, icone("baixo")),
      !largo && r.itens.length ? el("button", { type: "button", "class": "bt quieto pequeno", k: "marcados", on: { click: function () {
        abrirFolha("Pontos marcados", [el("div", { "class": "opcoes" }, r.itens.map(function (it) {
          return opcao(it.texto, it.rotulo, function () { fecharFolha(); if (it.falas[0]) irFala(it.falas[0]); }, { k: "salto:" + it.id, disabled: it.falas.length ? null : true });
        }))]);
      } } }, [icone("sugestao", 18), "Marcados"]) : null
    ]);
    /* a busca mora no topo fixo: fica sempre à mão enquanto se lê */
    var cab = topo("Conversa", [el("p", { "class": "sub-topo", text: (r.cliente ? r.cliente.nome + ", " : "") + r.evento.data_rotulo + ", " + r.evento.inicio }), barra],
      volta ? { href: volta.href, rot: volta.rot } : { href: "#/reunioes/" + id, rot: "Reunião" });
    var esq = el("section", { "class": "leitura", "aria-label": "Conversa" }, [
      el("p", { "class": "nota falantes" }, r.falantes.map(function (f, i) { return el("span", null, [i ? ", " : "", el("span", { "class": "quem-f cor" + f.cor, text: f.nome }), f.lado === "nos" ? " (empresa)" : ""]); })),
      falas]);
    var conteudo;
    if (largo) {
      var lista = r.itens.length ? el("ul", { "class": "itens-sug" }, r.itens.map(function (it) {
        return el("li", { id: "item-" + it.id, tabindex: "-1", "class": "item-sug" }, [el("span", { "class": "rot-it", text: it.rotulo }), el("span", { "class": "tx-it", text: it.texto }),
          it.falas.length ? botao([icone("citar", 16), "Ver na conversa"], { "class": "bt quieto pequeno", k: "ver:" + it.id }, function () { irFala(it.falas[0]); })
            : el("span", { "class": "nota", text: "Sem trecho de origem" })]);
      })) : el("div", { "class": "vazio" }, [el("b", { text: "Sem sugestão" }), r.estado === "analisando" ? "A análise ainda não chegou." : "Analise a reunião para ver os itens aqui."]);
      conteudo = el("div", { "class": "leitura-grade" }, [esq, el("aside", { "class": "lado-sug", "aria-label": "Sugestão" }, [el("h2", { text: "Sugestão" }),
        el("p", { "class": "nota", text: "Cada item leva ao trecho da conversa de onde veio." }), lista,
        r.estado === "sugestao" ? link("Revisar e registrar", "#/pos/" + id, { "class": "bt cheio", k: "revisar" }) : null])]);
    } else conteudo = esq;
    if (alvo) setTimeout(function () { irFala(alvo); }, 60);
    return [cab, el("main", { "class": largo ? "" : "estreita" }, conteudo)];
  });
}

TELAS.reunioes = function (args) {
  if (!args[0]) return telaListaReunioes();
  var id = parseInt(args[0], 10);
  if (args[1] === "leitura") return telaLeitura(id, args[2] || null);
  return telaReuniao(id);
};

/* ---------------------------------------------------------------- cobrança: mensagem pronta para o cliente */
function folhaCobranca(kid) {
  api("GET", "/api/combinados/" + kid + "/cobranca").then(function (c) {
    var modo = c.whatsapp ? "whatsapp" : "email";
    var corpo = el("div", { "class": "sec" });
    var segs = el("div", { "class": "segs", role: "group", "aria-label": "Por onde" }, [["whatsapp", "WhatsApp"], ["email", "E-mail"]].map(function (m) {
      return el("button", { type: "button", "class": "seg", "aria-pressed": modo === m[0] ? "true" : "false", k: "cob-" + m[0], disabled: (m[0] === "whatsapp" ? c.whatsapp : !!c.email) ? null : true,
        on: { click: function () { modo = m[0]; segs.querySelectorAll(".seg").forEach(function (b, i) { b.setAttribute("aria-pressed", i === (modo === "whatsapp" ? 0 : 1) ? "true" : "false"); }); desenhar(); } } }, m[1]);
    }));
    function desenhar() {
      limpar(corpo);
      var erro = erroCampo();
      if (modo === "whatsapp") {
        var texto = el("textarea", { id: "cob-texto", rows: "5", k: "cob-texto", value: c.texto });
        var passo2 = el("div", { "class": "sec", hidden: true });
        var abrir = botao([icone("whats", 20), "Abrir no WhatsApp"], { "class": "bt cheio", k: "cob-abrir" }, function () {
          api("POST", "/api/clientes/" + c.cliente.id + "/whatsapp/abrir", { texto: texto.value }).then(function (w) {
            junta(limpar(passo2), [w.simulado ? el("div", { "class": "simulacao", role: "status" }, [el("b", { text: "Simulação: nada foi aberto." }), el("span", { text: "No aparelho, abriria a conversa com " + w.telefone + " com o texto pronto." })]) : null,
              el("p", { text: "Enviou a mensagem?" }),
              el("div", { "class": "grade-2" }, [botao("Mandei", { "class": "bt cheio", k: "cob-mandei" }, function (ev) { enviarFolha(ev.currentTarget, erro, "POST", "/api/clientes/" + c.cliente.id + "/whatsapp", { texto: texto.value, combinado_id: kid }); }),
                botao("Ainda não", { k: "cob-ainda" }, fecharFolha)])]);
            passo2.hidden = false; abrir.hidden = true;
            var m = passo2.querySelector("[data-k=cob-mandei]"); if (m) m.focus();
          }, function (e) { erro.textContent = e.message; });
        });
        junta(corpo, [el("label", { "for": "cob-texto", "class": "so-leitor", text: "Mensagem" }), texto, erro, abrir, passo2]);
      } else {
        var assunto = el("input", { type: "text", id: "cob-assunto", maxlength: "160", value: c.assunto, k: "cob-assunto" });
        var texto2 = el("textarea", { id: "cob-corpo", rows: "7", value: c.corpo, k: "cob-corpo" });
        var enviar = botao("Enviar", { "class": "bt cheio", k: "cob-enviar" }, function () { enviarFolha(enviar, erro, "POST", "/api/clientes/" + c.cliente.id + "/email", { assunto: assunto.value, corpo: texto2.value, combinado_id: kid }); });
        junta(corpo, [el("p", { "class": "nota", text: "Para: " + c.email }), campo("Assunto", assunto), campo("Texto", texto2), erro, enviar]);
      }
    }
    desenhar();
    abrirFolha("Cobrar " + c.cliente.nome, [el("p", { "class": "origem" }, [icone("sugestao", 16), el("span", { text: "Mensagem pronta a partir do combinado. Edite à vontade." })]), segs, corpo,
      botao("Chegou: marcar como cumprido", { "class": "bt quieto", k: "cob-chegou" }, function () { fecharFolha(); agir("POST", "/api/combinados/" + kid, { cumprido: true }); })]);
  }, function (e) { avisar(e.message, false); });
}

/* ---------------------------------------------------------------- relógio da demonstração */
function folhaRelogio() {
  var d = (ESTADO.inicio && ESTADO.inicio.desloc) || 0;
  function mudar(n, rot) { fecharFolha(); api("POST", "/api/relogio", { dias: n }).then(function (r) { avisar(r.mensagem, false); return iniciar(); }, function (e) { avisar(e.message, false); }); }
  abrirFolha("Relógio da demonstração", [el("p", { "class": "nota", text: "Hoje é " + ESTADO.inicio.dia_rotulo + ". Avance o relógio para ver o que aparece nos próximos dias, como as cobranças." }),
    el("div", { "class": "opcoes" }, [
      opcao("Avançar um dia", rotuloDia(dataMais(ESTADO.inicio.data, 1)), function () { mudar(d + 1); }, { k: "relogio-mais" }),
      opcao("Avançar três dias", rotuloDia(dataMais(ESTADO.inicio.data, 3)), function () { mudar(d + 3); }, { k: "relogio-tres" }),
      d ? opcao("Voltar ao começo", "", function () { mudar(0); }, { k: "relogio-zero" }) : null
    ])]);
}
