"""Onde mora, no computador, o que identifica um cliente: só na pasta privado/ (tarefa 1).

A trava do agente de vendas ("Read(**/privado/**)") nega toda pasta privado/ dentro da pasta onde ele roda; vale para esta desde 20/12,
quando o painel foi para dentro do agente (agente-de-vendas/painel-do-vendedor/, tarefa 1, etapa 4). O registro ficava em dados/painel.db, fora dela. Quem veio da versão antiga tem os arquivos mudados na primeira abertura.
A pasta é 0700 e os arquivos 0600. Isso não é um cofre: com o computador perdido, quem protege é a criptografia do disco.
"""
import os
import shutil

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = "privado"
BANCO = "painel.db"
PROCESSADAS = "reunioes-processadas"
ENTRADA = "reunioes-entrada"


def garantir(raiz=RAIZ):
    pasta = os.path.join(raiz, PASTA)
    os.makedirs(pasta, mode=0o700, exist_ok=True)
    os.chmod(pasta, 0o700)
    return pasta


def banco(raiz=RAIZ):
    """O arquivo do registro, já criado com permissão só para a pessoa. Muda o da versão antiga (dados/painel.db) de lugar."""
    novo, antigo = os.path.join(garantir(raiz), BANCO), os.path.join(raiz, "dados", BANCO)
    for fim in ("", "-journal", "-wal", "-shm"):  # os de apoio do SQLite vão junto, senão a última gravação se perde
        if os.path.isfile(antigo + fim):
            if os.path.exists(novo + fim):
                raise RuntimeError("Há dois registros do painel: %s e %s. Guarde uma cópia dos dois e chame a Lumina." % (antigo + fim, novo + fim))
            shutil.move(antigo + fim, novo + fim)
            os.chmod(novo + fim, 0o600)
    os.close(os.open(novo, os.O_RDWR | os.O_CREAT, 0o600))
    os.chmod(novo, 0o600)
    return novo


def _mudar_para(nova, antiga):
    """Muda tudo da pasta antiga para a nova, dentro de privado/. Nome repetido entra ao lado, em vez de ficar fora da trava."""
    os.makedirs(nova, mode=0o700, exist_ok=True)
    os.chmod(nova, 0o700)
    if os.path.isdir(antiga) and not os.path.islink(antiga):
        for nome in os.listdir(antiga):
            destino, n = os.path.join(nova, nome), 1
            while os.path.exists(destino):
                n += 1
                destino = os.path.join(nova, "copia-%d-%s" % (n, nome))
            shutil.move(os.path.join(antiga, nome), destino)
            os.chmod(destino, 0o600)
        if not os.listdir(antiga):
            os.rmdir(antiga)
    return nova


def processadas(raiz=RAIZ):
    """As transcrições já ligadas a uma reunião."""
    return _mudar_para(os.path.join(garantir(raiz), PROCESSADAS), os.path.join(raiz, "reunioes", "processadas"))


def entrada(raiz=RAIZ):
    """A conversa crua, como a ferramenta de reunião salvou, antes de ser ligada a uma reunião (tarefa 1, etapa 8).

    Até 21/12 ficava em reunioes/entrada/, fora da trava do agente; o que a pessoa deixou lá muda de lugar na primeira abertura."""
    return _mudar_para(os.path.join(garantir(raiz), ENTRADA), os.path.join(raiz, "reunioes", "entrada"))
