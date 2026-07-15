"""Serveur RPC minimal. La méthode distante ping renvoie 42."""

# Preuve de concept RPyC : valider que l'appel de méthode à distance fonctionne
# avant de construire le vrai système maître-esclave

import rpyc
from rpyc.utils.server import ThreadedServer

PORT = 18861


class TestService(rpyc.Service):
    # Convention RPyC : les méthodes préfixées "exposed_" sont appelables à distance
    def exposed_ping(self):
        return 42


if __name__ == "__main__":
    print(f"Serveur RPC minimal démarré sur le port {PORT}")
    print(
        "Test client : python -c "
        "\"import rpyc; c=rpyc.connect('localhost',18861); print(c.root.ping())\""
    )

    # ThreadedServer : chaque connexion client est gérée dans un thread dédié
    # auto_register=False : pas de service de registre RPyC, connexion directe par IP/port
    server = ThreadedServer(
        TestService,
        hostname="0.0.0.0",
        port=PORT,
        auto_register=False,
    )
    server.start()
