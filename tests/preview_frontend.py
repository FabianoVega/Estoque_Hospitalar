"""API de conferência visual: somente SQLite temporário e dados fictícios.

Executar da raiz: .venv/Scripts/python.exe -m tests.preview_frontend
Não importa a configuração do banco do hospital nem persiste alterações.
"""
import os
import secrets
import atexit
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)

from datetime import datetime, timedelta
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from app.dependences import pegar_sessao
from app.main import app
from database.model import Base, CategoriaItem, LocalDestino, Usuario, Medicamento, Lote, ativar_chaves_estrangeiras

temporario = TemporaryDirectory(prefix="estoque_frontend_")
motor = create_engine(f"sqlite:///{Path(temporario.name) / 'preview.db'}", connect_args={"check_same_thread": False})
def encerrar_preview():
    motor.dispose()
    temporario.cleanup()
atexit.register(encerrar_preview)
event.listen(motor, "connect", ativar_chaves_estrangeiras)
Base.metadata.create_all(motor)
with Session(motor) as sessao:
    for perfil in ("admin", "farmaceutico", "enfermagem", "consulta", "pendente"):
        sessao.add(Usuario(
            nome=f"Teste {perfil}", email=f"{perfil}@example.com",
            senha="$2b$12$qw5yDhlpF8OtGmeTXC0JuOVShr5ImSOjjpRtBuUNjLsPzBk0vZl/e",
            admin=perfil == "admin", funcao=perfil if perfil not in ("admin", "pendente") else "",
            ativo=perfil != "pendente",
        ))
    categoria = CategoriaItem(nome="Comprimidos", nome_chave="comprimidos", grupo="medicamento", ativo=True)
    categoria_material = CategoriaItem(nome="Luvas", nome_chave="luvas", grupo="material", ativo=True)
    sessao.add_all([categoria, categoria_material, LocalDestino(nome="Enfermaria", nome_chave="enfermaria", ativo=True)])
    sessao.flush()
    medicamento = Medicamento(nome="Paracetamol", grupo="medicamento", categoria_id=categoria.id, dosagem=500, unidade_dosagem="mg", descricao="Item fictício para conferência visual.")
    material = Medicamento(nome="Luva de procedimento", grupo="material", categoria_id=categoria_material.id, unidade_controle="par", especificacao="Tamanho M", descricao="Material fictício para conferência visual.")
    sessao.add_all([medicamento, material]); sessao.flush()
    sessao.add_all([
        Lote(medicamento.id, "PAR-TESTE", datetime.now() + timedelta(days=365), 20),
        Lote(material.id, "LU-TESTE", None, 30),
    ])
    sessao.commit()

def sessao_preview():
    with Session(motor) as sessao:
        yield sessao

app.dependency_overrides[pegar_sessao] = sessao_preview

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8011, access_log=False, proxy_headers=False)
