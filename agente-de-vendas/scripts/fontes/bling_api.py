# -*- coding: utf-8 -*-
"""
Adaptador bling_api: leitura dos pedidos de venda direto da API v3 do Bling, feita pelo computador
da empresa (modo protegido). Nada do que o Bling devolve passa pelo modelo de IA.

Regras fixas deste módulo:
  - só HTTPS, com verificação de certificado e de nome do servidor. Não existe opção para desligar.
    Endereço que não começa com https:// é recusado;
  - só leitura: as únicas chamadas são a listagem de pedidos de venda, a consulta de um contato
    e a troca e renovação do token. Nenhuma chamada grava no Bling;
  - ritmo: no máximo uma requisição a cada 0,4 segundo (o Bling aceita 3 por segundo por conta);
  - resposta 429 (limite de requisições): espera e tenta de novo, poucas vezes. Não insiste em laço,
    porque o Bling bloqueia o endereço por excesso de erro;
  - token vencido: renova uma vez com o refresh token. Se a renovação falhar, pede para a pessoa
    conectar de novo (scripts/conectar_bling.py);
  - o documento (CPF ou CNPJ) que vem junto com o contato nunca é lido.

O que está escrito aqui segue a documentação pública do Bling. O que não pôde ser confirmado nela
está marcado com "A CONFIRMAR" e listado no guia (implantacao/guia-do-bling.md).

Só usa a biblioteca padrão do Python (urllib e ssl).
"""
from __future__ import annotations

import base64
import json
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request

import vendas_core as vc
import fontes
from fontes import bling_conector

NOME = "bling_api"

# Endereços. A CONFIRMAR no primeiro uso real: o caminho exato de autorizar e de token
# (a documentação do Bling cita os pontos "authorize" e "token"; o endereço completo foi visto
# em integrações públicas, não na página oficial).
API_URL = "https://api.bling.com.br/Api/v3"
AUTORIZAR_URL = "https://www.bling.com.br/Api/v3/oauth/authorize"
TOKEN_URL = "https://www.bling.com.br/Api/v3/oauth/token"
CAMINHO_PEDIDOS = "/pedidos/vendas"
CAMINHO_CONTATO = "/contatos/{id}"

LIMITE_POR_PAGINA = 100          # máximo de registros por página (o mesmo do conector)
INTERVALO_MINIMO = 0.4           # segundos entre requisições: fica abaixo de 3 por segundo
TENTATIVAS = 4                   # para erro de rede, 429 e erro do servidor (5xx)
ESPERA_INICIAL = 1.0             # segundos; dobra a cada nova tentativa
ESPERA_MAXIMA = 30.0
TEMPO_LIMITE = 30                # segundos por requisição
FOLGA_DO_TOKEN = 120             # renova o token se faltar menos que isto para vencer
CABECALHO_JWT = ("enable-jwt", "1")   # A CONFIRMAR: cabeçalho citado por bibliotecas públicas para o token JWT


class ErroBling(vc.ErroVendas):
    """Erro da leitura do Bling, com a mensagem pronta para a pessoa e um tipo para os testes."""

    def __init__(self, mensagem: str, tipo: str):
        super().__init__(mensagem)
        self.tipo = tipo


def contexto_ssl() -> ssl.SSLContext:
    """Contexto TLS padrão do Python: verifica o certificado e o nome do servidor. Nunca é afrouxado."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = True
    ctx.verify_mode = ssl.CERT_REQUIRED
    if hasattr(ssl, "TLSVersion"):
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def exigir_https(url: str, o_que: str) -> str:
    if not str(url or "").lower().startswith("https://"):
        raise ErroBling(f"O endereço de {o_que} precisa começar com https://. A leitura foi recusada por segurança.", "configuracao")
    return str(url).rstrip("/")


class _SemRedirecionar(urllib.request.HTTPRedirectHandler):
    """Não segue redirecionamento: uma resposta da API que manda para outro lugar é tratada como erro."""

    def redirect_request(self, *args, **kwargs):
        return None


class ClienteBling:
    """Cliente mínimo da API v3, só leitura.

    cred: dicionário com client_id, client_secret, access_token, refresh_token, expira_em (segundos desde 1970)
          e, opcionalmente, api_url e token_url (usados nos testes com servidor falso; precisam ser https).
    ao_renovar: função chamada com o dicionário novo sempre que o token é renovado (grava em privado/).
    """

    def __init__(self, cred: dict, ao_renovar=None, contexto=None, dormir=time.sleep, relogio=time.time,
                 intervalo: float = INTERVALO_MINIMO, tentativas: int = TENTATIVAS, espera_inicial: float = ESPERA_INICIAL):
        for campo in ("client_id", "client_secret", "refresh_token"):
            if not cred.get(campo):
                raise ErroBling("As credenciais do Bling estão incompletas. A pessoa precisa rodar o conectar_bling.py "
                                "no terminal dela.", "reconectar")
        self.cred = dict(cred)
        self.api_url = exigir_https(cred.get("api_url") or API_URL, "leitura do Bling")
        self.token_url = exigir_https(cred.get("token_url") or TOKEN_URL, "autorização do Bling")
        self.ao_renovar = ao_renovar
        self.contexto = contexto or contexto_ssl()
        self.dormir, self.relogio = dormir, relogio
        self.intervalo, self.tentativas, self.espera_inicial = intervalo, tentativas, espera_inicial
        self._ultima = None
        self.requisicoes = 0
        self.abridor = urllib.request.build_opener(urllib.request.HTTPSHandler(context=self.contexto), _SemRedirecionar())

    # ------------------------------------------------------------------ transporte
    def _ritmo(self):
        if self._ultima is not None:
            falta = self.intervalo - (self.relogio() - self._ultima)
            if falta > 0:
                self.dormir(falta)
        self._ultima = self.relogio()

    def _enviar(self, metodo: str, url: str, cabecalhos: dict, corpo: bytes = None):
        """Uma requisição. Devolve (status, cabeçalhos, corpo). Erros de rede e de certificado viram ErroBling."""
        self._ritmo()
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
            motivo = getattr(e, "reason", e)
            if isinstance(motivo, ssl.SSLCertVerificationError) or isinstance(motivo, ssl.CertificateError):
                raise ErroBling(
                    "O certificado de segurança do servidor não foi aceito. A conexão foi recusada e nada foi lido. "
                    "Isso pode ser uma rede que intercepta o tráfego (Wi-Fi público, antivírus, proxy). "
                    "Tente em outra rede e, se continuar, chame a Lumina.", "certificado") from None
            if isinstance(motivo, ssl.SSLError):
                raise ErroBling("A conexão segura com o Bling falhou e nada foi lido. Tente de novo mais tarde ou chame a Lumina.",
                                "certificado") from None
            raise _ErroDeRede() from None
        except ssl.SSLCertVerificationError:
            raise ErroBling(
                "O certificado de segurança do servidor não foi aceito. A conexão foi recusada e nada foi lido. "
                "Tente em outra rede e, se continuar, chame a Lumina.", "certificado") from None
        except ssl.SSLError:
            raise ErroBling("A conexão segura com o Bling falhou e nada foi lido. Tente de novo mais tarde ou chame a Lumina.",
                            "certificado") from None
        except (socket.timeout, TimeoutError, ConnectionError, OSError):
            raise _ErroDeRede() from None

    def _com_tentativas(self, fazer):
        """Repete em erro de rede, 429 e 5xx, com espera crescente. Devolve (status, cabeçalhos, corpo)."""
        espera = self.espera_inicial
        for n in range(1, self.tentativas + 1):
            try:
                status, cab, corpo = fazer()
            except _ErroDeRede:
                if n == self.tentativas:
                    raise ErroBling("Não consegui falar com o Bling: a internet caiu ou o Bling não respondeu. "
                                    "Nada foi gravado. Confira a internet e tente de novo daqui a alguns minutos.", "rede") from None
                self.dormir(min(espera, ESPERA_MAXIMA))
                espera *= 2
                continue
            if status == 429 or 500 <= status < 600:
                if n == self.tentativas:
                    if status == 429:
                        raise ErroBling("O Bling pediu para esperar: o limite de consultas foi atingido. Nada foi gravado. "
                                        "Tente de novo daqui a alguns minutos.", "limite")
                    raise ErroBling(f"O Bling respondeu com erro ({status}) várias vezes. Nada foi gravado. "
                                    "Tente de novo mais tarde.", "servidor")
                pedido = _segundos(cab.get("Retry-After") or cab.get("retry-after"))
                self.dormir(min(pedido if pedido is not None else espera, ESPERA_MAXIMA))
                espera *= 2
                continue
            return status, cab, corpo
        raise ErroBling("Não consegui ler o Bling.", "rede")  # não chega aqui

    # ------------------------------------------------------------------ token
    def _basic(self) -> str:
        par = f'{self.cred["client_id"]}:{self.cred["client_secret"]}'.encode("utf-8")
        return "Basic " + base64.b64encode(par).decode("ascii")

    def _pedir_token(self, campos: dict) -> dict:
        corpo = urllib.parse.urlencode(campos).encode("ascii")
        cab = {"Authorization": self._basic(), "Content-Type": "application/x-www-form-urlencoded",
               "Accept": "application/json", CABECALHO_JWT[0]: CABECALHO_JWT[1]}
        status, _, dados = self._com_tentativas(lambda: self._enviar("POST", self.token_url, cab, corpo))
        if status != 200:
            raise ErroBling("O Bling não aceitou renovar o acesso (a autorização venceu ou foi revogada). "
                            "A pessoa responsável precisa conectar o Bling de novo, no terminal dela, com o "
                            "conectar_bling.py. Nada foi gravado.", "reconectar")
        obj = _json(dados)
        if not isinstance(obj, dict) or not obj.get("access_token"):
            raise ErroBling("O Bling respondeu a renovação do acesso num formato que não reconheço. Chame a Lumina.", "resposta")
        return obj

    def aplicar_token(self, obj: dict):
        self.cred["access_token"] = obj["access_token"]
        if obj.get("refresh_token"):
            self.cred["refresh_token"] = obj["refresh_token"]
        try:
            expira = int(obj.get("expires_in") or 0)
        except (TypeError, ValueError):
            expira = 0
        self.cred["expira_em"] = int(self.relogio()) + (expira if expira > 0 else 3600)
        if self.ao_renovar:
            self.ao_renovar(dict(self.cred))

    def trocar_codigo(self, codigo: str):
        """Troca o código de autorização pelos tokens (usado pelo conectar_bling.py)."""
        self.aplicar_token(self._pedir_token({"grant_type": "authorization_code", "code": codigo}))

    def renovar(self):
        self.aplicar_token(self._pedir_token({"grant_type": "refresh_token", "refresh_token": self.cred["refresh_token"]}))

    def _token(self) -> str:
        expira = self.cred.get("expira_em") or 0
        if not self.cred.get("access_token") or self.relogio() > float(expira) - FOLGA_DO_TOKEN:
            self.renovar()
        return self.cred["access_token"]

    # ------------------------------------------------------------------ leitura
    def ler(self, caminho: str, parametros: dict = None) -> dict:
        """GET na API. Renova o token uma vez se o Bling disser que ele não vale mais."""
        url = self.api_url + caminho
        if parametros:
            url += "?" + urllib.parse.urlencode([(k, v) for k, v in parametros.items() if v is not None], doseq=True)
        renovou = False
        while True:
            cab = {"Authorization": "Bearer " + self._token(), "Accept": "application/json"}
            status, _, dados = self._com_tentativas(lambda: self._enviar("GET", url, cab))
            if status == 401 and not renovou:
                renovou = True
                self.renovar()
                continue
            if status == 401:
                raise ErroBling("O Bling recusou o acesso mesmo depois de renovar. A pessoa responsável precisa conectar "
                                "o Bling de novo com o conectar_bling.py. Nada foi gravado.", "reconectar")
            if status == 403:
                raise ErroBling("O aplicativo do Bling não tem permissão para ler este dado. Confira os escopos do "
                                "aplicativo (pedidos de venda e contatos, só leitura). Nada foi gravado.", "permissao")
            if status == 404:
                return {"data": []}
            if status != 200:
                raise ErroBling(f"O Bling respondeu com um erro que não reconheço ({status}). Nada foi gravado. Chame a Lumina.",
                                "resposta")
            obj = _json(dados)
            if not isinstance(obj, dict):
                raise ErroBling("O Bling respondeu num formato que não reconheço. Nada foi gravado. Chame a Lumina.", "resposta")
            return obj

    def pagina_de_pedidos(self, data_inicial: str, data_final: str, pagina: int, limite: int = LIMITE_POR_PAGINA,
                          id_vendedor=None, id_loja=None) -> list:
        """Uma página da listagem de pedidos de venda. Devolve a lista de pedidos como o Bling manda."""
        if not 1 <= int(limite) <= LIMITE_POR_PAGINA:
            raise ErroBling(f"O limite por página vai de 1 a {LIMITE_POR_PAGINA}.", "configuracao")
        obj = self.ler(CAMINHO_PEDIDOS, {"pagina": pagina, "limite": limite, "dataInicial": data_inicial,
                                         "dataFinal": data_final, "idVendedor": id_vendedor, "idLoja": id_loja})
        itens = obj.get("data")
        if not isinstance(itens, list):
            raise ErroBling('A resposta do Bling não trouxe a lista "data" de pedidos. Nada foi gravado. Chame a Lumina.', "resposta")
        if len(itens) > limite:
            raise ErroBling(f"O Bling devolveu {len(itens)} pedidos numa página de {limite}. Nada foi gravado. Chame a Lumina.",
                            "resposta")
        return itens

    def contato(self, id_contato) -> dict:
        """Dados de um contato (telefone, e-mail, cidade). O documento que vier junto é ignorado."""
        obj = self.ler(CAMINHO_CONTATO.format(id=urllib.parse.quote(vc.normalizar_id(id_contato), safe="")))
        dados = obj.get("data") if isinstance(obj.get("data"), dict) else {}
        return dados_do_contato(dados)


class _ErroDeRede(Exception):
    pass


def _segundos(valor):
    try:
        n = float(str(valor).strip())
        return n if n >= 0 else None
    except (TypeError, ValueError):
        return None


def _json(dados: bytes):
    try:
        return json.loads(dados.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError, AttributeError):
        raise ErroBling("O Bling respondeu algo que não é JSON. Nada foi gravado. Tente de novo mais tarde.", "resposta") from None


def dados_do_contato(dados: dict) -> dict:
    """Telefone, e-mail e cidade de um contato da API. A CONFIRMAR no primeiro uso real: nomes dos campos.

    Desenho esperado: {"telefone": "...", "celular": "...", "email": "...", "endereco": {"geral": {"municipio": "..."}}}
    """
    endereco = dados.get("endereco") if isinstance(dados.get("endereco"), dict) else {}
    geral = endereco.get("geral") if isinstance(endereco.get("geral"), dict) else {}
    return {
        "telefone": fontes.sem_documento(dados.get("celular") or dados.get("telefone") or ""),
        "email": fontes.sem_documento(dados.get("email") or ""),
        "cidade": fontes.sem_documento(geral.get("municipio") or ""),
    }


def registros(itens: list, onde: str = "API do Bling") -> list:
    """Pedidos como a API manda -> registros de fonte. O desenho do pedido é o mesmo do conector."""
    saida = []
    for i, it in enumerate(itens, start=1):
        if not isinstance(it, dict):
            raise ErroBling(f"O item {i} da página do Bling não é um pedido. Nada foi gravado.", "resposta")
        saida.append(bling_conector.registro_do_item(it, f"{onde}, pedido id {it.get('id', '?')}"))
    return saida


def endereco_de_autorizacao(client_id: str, state: str, autorizar_url: str = AUTORIZAR_URL) -> str:
    """Endereço que a pessoa abre no navegador para autorizar o aplicativo."""
    url = exigir_https(autorizar_url, "autorização do Bling")
    return url + "?" + urllib.parse.urlencode({"response_type": "code", "client_id": client_id, "state": state})
