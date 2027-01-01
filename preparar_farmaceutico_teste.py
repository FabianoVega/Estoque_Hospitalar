from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from database.model import Usuario


def preparar_farmaceutico(session: Session):
    usuario = (
        session.query(Usuario)
        .filter(Usuario.email == "eu@email.com")
        .first()
    )

    if usuario is None:
        raise ValueError("Conta de teste não encontrada.")

    if usuario.id != 4:
        raise ValueError("A conta encontrada não possui o ID esperado.")

    if not usuario.ativo:
        raise ValueError("A conta está inativa.")

    if usuario.funcao not in ("", "farmaceutico"):
        raise ValueError("A conta já possui outra função.")

    try:
        usuario.funcao = "farmaceutico"
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise

    return {
        "id": usuario.id,
        "funcao": usuario.funcao
    }

if __name__ == "__main__":
    import sqlite3
    from contextlib import closing
    from pathlib import Path
    from uuid import uuid4
    from sqlalchemy import URL, create_engine, event
    from database.model import ativar_chaves_estrangeiras

    pasta = Path(__file__).resolve().parent
    banco = pasta / "banco.db"
    backup = pasta / f"banco-antes-farmaceutico-{uuid4().hex}.db"

    with closing(
        sqlite3.connect(banco.as_uri() + "?mode=ro", uri=True)
    ) as origem:
        with closing(sqlite3.connect(backup)) as copia:
            origem.backup(copia)

    print(f"Backup criado: {backup.name}")

    engine = create_engine(
        URL.create("sqlite", database=str(banco))
    )
    event.listen(engine, "connect", ativar_chaves_estrangeiras)

    try:
        with Session(engine) as session:
            resultado = preparar_farmaceutico(session)
            print(resultado)
    finally:
        engine.dispose()