"""Cliente mínimo das APIs do Google, usado pelos adaptadores reais google_agenda e gmail.

Regras deste módulo:
  - só HTTPS, com verificação de certificado e de nome do servidor. Endereço sem https:// é recusado;
  - não segue redirecionamento;
  - renova o token de acesso uma vez com o refresh token; se não der, pede para conectar de novo;
  - 429 (o Google pediu para esperar): espera e tenta poucas vezes, nunca em laço;
  - erro do servidor (5xx): só repete pedido de leitura (GET) e a renovação do token. Envio de e-mail, criação
    de evento e qualquer outra gravação têm uma tentativa só, porque o Google pode ter feito o pedido antes de
    falhar e repetir mandaria e-mail ou convite em dobro;
  - credenciais vêm de privado/google-credenciais.json, gravado pela própria pessoa com
    ferramentas/conectar_google.py. Este módulo só lê o arquivo na hora de usar e nunca mostra o conteúdo.

Endereços da Agenda e do Gmail: a confirmar na documentação oficial no primeiro uso real (ver docs/conectar-google-teste.md).
Só usa a biblioteca padrão do Python.
"""
import json
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

# Confirmados em https://developers.google.com/identity/protocols/oauth2/native-app (08/12/2026)
TOKEN_URL = "https://oauth2.googleapis.com/token"
AUTORIZAR_URL = "https://accounts.google.com/o/oauth2/v2/auth"
CALENDAR_URL = "https://www.googleapis.com/calendar/v3"       # a confirmar
GMAIL_URL = "https://gmail.googleapis.com/gmail/v1"            # a confirmar

ESCOPO_AGENDA = "https://www.googleapis.com/auth/calendar.events.owned"
ESCOPO_ENVIO = "https://www.googleapis.com/auth/gmail.send"

TENTATIVAS = 3
ESPERA_INICIAL = 1.0
ESPERA_MAXIMA = 20.0
TEMPO_LIMITE = 20
FOLGA_DO_TOKEN = 120
ARQUIVO_CREDENCIAIS = os.path.join("privado", "google-credenciais.json")


class ErroGoogle(Exception):
    """Erro com mensagem pronta para a pessoa e um tipo: reconectar, certificado, rede, limite, recusado, configuracao."""

    def __init__(self, mensagem, tipo):
        super().__init__(mensagem)
        self.tipo = tipo


def contexto_ssl(cafile=None):
    ctx = ssl.create_default_context(cafile=cafile)
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def exigir_https(url):
    if not str(url or "").lower().startswith("https://"):
        raise ErroGoogle("O endereço do Google precisa começar com https://. A conexão foi recusada por segurança.",
                         "configuracao")
    return str(url).rstrip("/")


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def ler_credenciais(raiz):
    """Lê privado/google-credenciais.json do computador da pessoa. Sem o arquivo: pede para conectar."""
    caminho = os.path.join(raiz or ".", ARQUIVO_CREDENCIAIS)
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f), caminho
    except FileNotFoundError:
        raise ErroGoogle("O Google ainda não foi conectado neste computador. Rode ferramentas/conectar_google.py no "
                         "terminal.", "reconectar") from None
    except ValueError:
        raise ErroGoogle("O arquivo de conexão do Google está estragado. Conecte de novo no terminal.",
                         "reconectar") from None


def gravar_credenciais(caminho, cred):
    """Grava com permissão só do usuário (pasta 0700, arquivo 0600)."""
    pasta = os.path.dirname(caminho)
    os.makedirs(pasta, mode=0o700, exist_ok=True)
    temporario = caminho + ".novo"
    fd = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(cred, f)
    os.replace(temporario, caminho)
    os.chmod(caminho, 0o600)


class ClienteGoogle:
    """cred: client_id, client_secret (o Google entrega um para app de computador; não é segredo de verdade),
    refresh_token, access_token, expira_em; nos testes também token_url, calendar_url, gmail_url e cafile."""

    def __init__(self, cred, ao_renovar=None, dormir=time.sleep, relogio=time.time,
                 tentativas=TENTATIVAS, espera_inicial=ESPERA_INICIAL):
        if not cred.get("client_id") or not cred.get("refresh_token"):
            raise ErroGoogle("A conexão do Google está incompleta. Conecte de novo no terminal.", "reconectar")
        self.cred = dict(cred)
        self.token_url = exigir_https(cred.get("token_url") or TOKEN_URL)
        self.calendar_url = exigir_https(cred.get("calendar_url") or CALENDAR_URL)
        self.gmail_url = exigir_https(cred.get("gmail_url") or GMAIL_URL)
        self.ao_renovar = ao_renovar
        self.dormir, self.relogio = dormir, relogio
        self.tentativas, self.espera_inicial = tentativas, espera_inicial
        self.requisicoes = 0
        ctx = contexto_ssl(cred.get("cafile"))
        self.abridor = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), _SemRedirecionar())

    # transporte
    def _enviar(self, metodo, url, cabecalhos, corpo=None):
        self.requisicoes += 1
        req = urllib.request.Request(url, data=corpo, method=metodo, headers=cabecalhos)
        try:
            with self.abridor.open(req, timeout=TEMPO_LIMITE) as resp:
                return resp.status, dict(resp.headers.items()), resp.read()
        except urllib.error.HTTPError as e:
            try:
                dados = e.read()
            except Exception:
                dados = b""
            return e.code, dict(e.headers.items()) if e.headers else {}, dados
        except urllib.error.URLError as e:
            if isinstance(getattr(e, "reason", None), ssl.SSLError):
                raise ErroGoogle("O certificado do servidor não foi aceito e nada foi lido nem gravado. Tente em outra "
                                 "rede e, se continuar, chame a Lumina.", "certificado") from None
            raise ErroGoogle("Sem conexão com o Google agora. O painel segue com o que já tem.", "rede") from None
        except ssl.SSLError:
            raise ErroGoogle("O certificado do servidor não foi aceito e nada foi lido nem gravado.",
                             "certificado") from None
        except (OSError, TimeoutError):
            raise ErroGoogle("Sem conexão com o Google agora. O painel segue com o que já tem.", "rede") from None

    def _com_espera(self, metodo, url, cabecalhos, corpo=None, repetir_5xx=None):
        if repetir_5xx is None:
            repetir_5xx = metodo in ("GET", "HEAD")
        espera = self.espera_inicial
        for tentativa in range(self.tentativas):
            status, cab, dados = self._enviar(metodo, url, cabecalhos, corpo)
            if status >= 500 and not repetir_5xx:
                break           # gravação: uma tentativa só, para não duplicar e-mail ou convite
            if status == 429 or status >= 500:
                if tentativa == self.tentativas - 1:
                    break
                pedido = cab.get("Retry-After") or cab.get("retry-after")
                try:
                    pausa = float(pedido) if pedido else espera
                except ValueError:
                    pausa = espera
                self.dormir(min(pausa, ESPERA_MAXIMA))
                espera = min(espera * 2, ESPERA_MAXIMA)
                continue
            return status, cab, dados
        if status == 429:
            raise ErroGoogle("O Google pediu para esperar. Tente de novo em alguns minutos.", "limite")
        if not repetir_5xx:
            raise ErroGoogle("O Google falhou no meio do pedido. Confira no Google se ele foi feito antes de "
                             "tentar de novo.", "rede")
        raise ErroGoogle("O Google está fora do ar agora. Tente de novo mais tarde.", "rede")

    # token
    def _renovar(self):
        campos = {"client_id": self.cred["client_id"], "refresh_token": self.cred["refresh_token"],
                  "grant_type": "refresh_token"}
        if self.cred.get("client_secret"):
            campos["client_secret"] = self.cred["client_secret"]
        corpo = urllib.parse.urlencode(campos).encode()
        status, _, dados = self._com_espera("POST", self.token_url,
                                            {"Content-Type": "application/x-www-form-urlencoded"}, corpo,
                                            repetir_5xx=True)    # renovar token não muda nada para o cliente
        if status != 200:
            # invalid_grant: autorização vencida (7 dias em modo de teste), revogada ou senha trocada
            raise ErroGoogle("A autorização do Google venceu ou foi retirada. Conecte de novo no terminal "
                             "(ferramentas/conectar_google.py).", "reconectar")
        novo = json.loads(dados.decode("utf-8"))
        self.cred["access_token"] = novo["access_token"]
        self.cred["expira_em"] = int(self.relogio()) + int(novo.get("expires_in", 3600))
        if novo.get("refresh_token"):
            self.cred["refresh_token"] = novo["refresh_token"]
        if self.ao_renovar:
            self.ao_renovar(dict(self.cred))

    def _token(self):
        if not self.cred.get("access_token") or self.relogio() > float(self.cred.get("expira_em", 0)) - FOLGA_DO_TOKEN:
            self._renovar()
        return self.cred["access_token"]

    def pedir(self, metodo, url, consulta=None, corpo_json=None):
        """Chama a API com o token. Devolve o JSON (ou {} se vazio). 401: renova uma vez e tenta de novo."""
        if consulta:
            url = url + "?" + urllib.parse.urlencode(consulta)
        corpo = json.dumps(corpo_json).encode("utf-8") if corpo_json is not None else None
        for vez in range(2):
            cab = {"Authorization": "Bearer " + self._token(), "Accept": "application/json"}
            if corpo is not None:
                cab["Content-Type"] = "application/json; charset=utf-8"
            status, _, dados = self._com_espera(metodo, url, cab, corpo)
            if status == 401 and vez == 0:
                self.cred["access_token"] = ""
                continue
            break
        if status == 401:
            raise ErroGoogle("A autorização do Google venceu. Conecte de novo no terminal.", "reconectar")
        if status == 403:
            raise ErroGoogle("O Google recusou o pedido (permissão ou cota). Nada foi gravado.", "recusado")
        if status == 404 or status == 410:
            raise ErroGoogle("O item não existe mais no Google.", "nao_encontrado")
        if status >= 400:
            raise ErroGoogle("O Google recusou o pedido (código %d). Nada foi gravado." % status, "recusado")
        return json.loads(dados.decode("utf-8")) if dados.strip() else {}


def cliente_da_raiz(raiz, **k):
    """Monta o cliente com as credenciais de privado/ e grava de volta quando o token é renovado."""
    cred, caminho = ler_credenciais(raiz)
    return ClienteGoogle(cred, ao_renovar=lambda novo: gravar_credenciais(caminho, novo), **k)
