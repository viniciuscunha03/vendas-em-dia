"""Senha, sessão e proteção contra requisição forjada.

- Senha definida no primeiro uso, guardada só como hash PBKDF2-SHA256 com sal aleatório (600.000 iterações).
- Sessão: cookie HttpOnly, SameSite=Strict, com expiração (8 horas no total, 30 minutos parado).
  No banco fica só o hash do token.
- CSRF: toda requisição que muda algo precisa do cabeçalho X-CSRF igual ao da sessão, e de Origin igual ao do painel.
"""
import hashlib
import hmac
import secrets
import time

ITERACOES = 600_000
DURACAO_MAX = 8 * 3600
DURACAO_PARADO = 30 * 60
MINIMO = 8


def _hash(senha, sal, iteracoes):
    return hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), bytes.fromhex(sal), iteracoes).hex()


class Guarda:
    def __init__(self, registro, iteracoes=ITERACOES, relogio=time.time):
        self.reg = registro
        self.iteracoes = iteracoes
        self.relogio = relogio
        self.falhas = []

    def senha_definida(self):
        return self._ler("SELECT COUNT(*) FROM usuario")[0] > 0

    def _ler(self, sql, args=()):
        """A conexão com o banco é uma só para todos os pedidos: ler sem a trava, com outro pedido gravando, falhava."""
        with self.reg.trava:
            return self.reg.db.execute(sql, args).fetchone()

    def definir_senha(self, senha):
        if self.senha_definida():
            raise PermissionError("A senha já foi definida.")
        if not isinstance(senha, str) or len(senha) < MINIMO:
            raise ValueError("A senha precisa de pelo menos %d letras ou números." % MINIMO)
        sal = secrets.token_hex(16)
        with self.reg.trava:
            self.reg.db.execute("INSERT INTO usuario(id, hash, sal, iteracoes, criado_em) VALUES(1,?,?,?,?)",
                                (_hash(senha, sal, self.iteracoes), sal, self.iteracoes, time.strftime("%Y-%m-%dT%H:%M")))
            self.reg.db.commit()

    def conferir(self, senha):
        r = self._ler("SELECT hash, sal, iteracoes FROM usuario WHERE id=1")
        if not r or not isinstance(senha, str):
            return False
        agora = self.relogio()
        self.falhas = [t for t in self.falhas if agora - t < 60]
        if len(self.falhas) >= 5:  # freio contra tentativa em série
            return False
        ok = hmac.compare_digest(_hash(senha, r["sal"], r["iteracoes"]), r["hash"])
        if not ok:
            self.falhas.append(agora)
        return ok

    def abrir_sessao(self):
        token = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(32)
        agora = self.relogio()
        with self.reg.trava:
            self.reg.db.execute("INSERT INTO sessoes(token_hash, csrf, criada, ultimo) VALUES(?,?,?,?)",
                                (hashlib.sha256(token.encode()).hexdigest(), csrf, agora, agora))
            self.reg.db.commit()
        return token, csrf

    def sessao(self, token):
        """Devolve o csrf da sessão válida, ou None. Renova o tempo parado."""
        if not token:
            return None
        h = hashlib.sha256(token.encode()).hexdigest()
        r = self._ler("SELECT * FROM sessoes WHERE token_hash=?", (h,))
        if not r:
            return None
        agora = self.relogio()
        if agora - r["criada"] > DURACAO_MAX or agora - r["ultimo"] > DURACAO_PARADO:
            self.fechar(token)
            return None
        with self.reg.trava:
            self.reg.db.execute("UPDATE sessoes SET ultimo=? WHERE token_hash=?", (agora, h))
            self.reg.db.commit()
        return r["csrf"]

    def fechar(self, token):
        if token:
            with self.reg.trava:
                self.reg.db.execute("DELETE FROM sessoes WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
                self.reg.db.commit()
