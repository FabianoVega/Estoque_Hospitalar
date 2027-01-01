"""Configura a lista explícita de proxies que podem encaminhar o IP de origem."""

from ipaddress import ip_network
import os

from fastapi import FastAPI
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware


def configurar_proxy(app: FastAPI):
    configuracao = os.getenv("ESTOQUE_PROXIES_CONFIAVEIS", "").strip()
    if not configuracao:
        return

    proxies = []
    for endereco in configuracao.split(","):
        try:
            rede = ip_network(endereco.strip())
        except ValueError:
            raise RuntimeError("Configure ESTOQUE_PROXIES_CONFIAVEIS com IPs ou redes CIDR válidas.") from None
        if rede.prefixlen == 0:
            raise RuntimeError("ESTOQUE_PROXIES_CONFIAVEIS exige proxies específicos.")
        proxies.append(str(rede))

    app.add_middleware(ProxyHeadersMiddleware, trusted_hosts=proxies)
