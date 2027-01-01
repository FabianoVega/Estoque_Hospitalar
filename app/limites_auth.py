from collections import deque
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request


class LimiteRequisicoes:
    def __init__(self, periodo: int, por_origem: int, total: int):
        self.periodo = periodo
        self.por_origem = por_origem
        self.total = total
        self._recentes: deque[tuple[float, str]] = deque()
        self._lock = Lock()

    def __call__(self, request: Request):
        origem = request.client.host if request.client else ""
        with self._lock:
            agora = monotonic()
            while self._recentes and self._recentes[0][0] <= agora - self.periodo:
                self._recentes.popleft()

            da_origem = [instante for instante, host in self._recentes if host == origem]
            if len(self._recentes) >= self.total:
                proximo = self._recentes[0][0]
            elif len(da_origem) >= self.por_origem:
                proximo = da_origem[0]
            else:
                self._recentes.append((agora, origem))
                return

        raise HTTPException(
            status_code=429,
            detail="Muitas tentativas. Aguarde antes de tentar novamente.",
            headers={"Retry-After": str(ceil(proximo + self.periodo - agora))},
        )


limitar_login = LimiteRequisicoes(periodo=60, por_origem=20, total=120)
limitar_cadastro = LimiteRequisicoes(periodo=300, por_origem=5, total=30)
limitar_envio_codigo = LimiteRequisicoes(periodo=300, por_origem=12, total=60)
limitar_confirmacao_codigo = LimiteRequisicoes(periodo=60, por_origem=40, total=200)
