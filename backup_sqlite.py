import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path


pasta_projeto = Path(__file__).resolve().parent
origem = pasta_projeto / "banco.db"

if not origem.is_file():
    raise FileNotFoundError("O banco.db não foi encontrado.")

pasta_backups = pasta_projeto / "backups"
pasta_backups.mkdir(exist_ok=True)

instante = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
destino = pasta_backups / f"banco_{instante}.db"

with (
    closing(
        sqlite3.connect(origem.as_uri() + "?mode=ro", uri=True)
    ) as conexao_origem,
    closing(sqlite3.connect(destino)) as conexao_destino,
):
    conexao_origem.backup(conexao_destino)

    integridade = conexao_destino.execute(
        "PRAGMA integrity_check"
    ).fetchall()

    if integridade != [("ok",)]:
        raise RuntimeError("A cópia não passou na verificação de integridade.")

print("Backup criado e integridade verificada:")
print(destino)