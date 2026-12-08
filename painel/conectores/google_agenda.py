"""Google Agenda real: lê os eventos da agenda principal, cria e remarca evento somente depois do clique em Salvar,
e apaga só o evento que o painel acabou de criar (Desfazer). Usa o escopo calendar.events.owned.

Ninguém é convidado por padrão: o cliente só vira participante (e recebe convite do Google) se o evento vier com
"convidar": True. Sem isso o Google é chamado com sendUpdates=none e sem participantes.
Horários entram e saem como no simulado (AAAA-MM-DDTHH:MM, horário de Brasília).
"""
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

from ._base import AindaNaoConectado
from ._google import ErroGoogle, cliente_da_raiz
from .agenda import Agenda

AGENDA = "primary"
POR_PAGINA = 250        # maxResults; valor máximo a confirmar
PAGINAS_NO_MAXIMO = 10
FUSO_PADRAO = "America/Sao_Paulo"


class Adaptador(Agenda):
    estado = "real"

    def __init__(self, raiz=None, config=None, cliente=None, **_):
        config = config or {}
        self._raiz = raiz
        self._cliente = cliente
        self.fuso_nome = config.get("fuso", FUSO_PADRAO)
        self.fuso = timezone(timedelta(hours=int(config.get("fuso_horas", -3))))
        self.aviso = ""

    # o cliente só é montado (e privado/ só é lido) na primeira chamada
    @property
    def cliente(self):
        if self._cliente is None:
            if self._raiz is None:
                raise AindaNaoConectado(self.sistema)
            self._cliente = cliente_da_raiz(self._raiz)
        return self._cliente

    def _url(self, *partes):
        return "/".join([self.cliente.calendar_url, "calendars", quote(AGENDA, safe="")] +
                        [quote(p, safe="") for p in partes])

    def _para_google(self, local):
        return datetime.strptime(local, "%Y-%m-%dT%H:%M").replace(tzinfo=self.fuso).isoformat()

    def _de_google(self, quando):
        if "dateTime" in quando:
            return datetime.fromisoformat(quando["dateTime"].replace("Z", "+00:00")).astimezone(self.fuso) \
                .strftime("%Y-%m-%dT%H:%M")
        return quando.get("date", "") + "T00:00"     # evento de dia inteiro

    def _evento(self, item):
        return {"event_id": item["id"], "titulo": item.get("summary", ""), "inicio": self._de_google(item.get("start", {})),
                "fim": self._de_google(item.get("end", {})), "local": item.get("location", ""),
                "participantes": [a["email"] for a in item.get("attendees", []) if a.get("email") and not a.get("self")],
                "descricao": item.get("description", "")}

    def _corpo(self, campos):
        corpo = {}
        if "titulo" in campos:
            corpo["summary"] = campos["titulo"]
        if "local" in campos:
            corpo["location"] = campos["local"]
        if "descricao" in campos:
            corpo["description"] = campos["descricao"]
        for nosso, deles in (("inicio", "start"), ("fim", "end")):
            if campos.get(nosso):
                corpo[deles] = {"dateTime": self._para_google(campos[nosso]), "timeZone": self.fuso_nome}
        return corpo

    def listar_eventos(self, inicio, fim):
        consulta = {"timeMin": self._para_google(inicio), "timeMax": self._para_google(fim), "singleEvents": "true",
                    "orderBy": "startTime", "maxResults": str(POR_PAGINA)}
        eventos = []
        for _ in range(PAGINAS_NO_MAXIMO):
            resposta = self.cliente.pedir("GET", self._url("events"), consulta)
            eventos += [self._evento(i) for i in resposta.get("items", []) if i.get("status") != "cancelled"]
            if not resposta.get("nextPageToken"):
                break
            consulta = dict(consulta, pageToken=resposta["nextPageToken"])
        return eventos

    def criar_evento(self, evento):
        corpo = self._corpo(evento)
        convidar = bool(evento.get("convidar")) and evento.get("participantes")
        if convidar:
            corpo["attendees"] = [{"email": e} for e in evento["participantes"]]
        resposta = self.cliente.pedir("POST", self._url("events"), {"sendUpdates": "all" if convidar else "none"}, corpo)
        return resposta["id"]

    def mudar_evento(self, event_id, campos):
        self.cliente.pedir("PATCH", self._url("events", event_id), {"sendUpdates": "none"}, self._corpo(campos))

    def apagar_evento(self, event_id):
        try:
            self.cliente.pedir("DELETE", self._url("events", event_id), {"sendUpdates": "none"})
        except ErroGoogle as e:
            if e.tipo != "nao_encontrado":      # já apagado: o Desfazer chegou ao mesmo lugar
                raise
