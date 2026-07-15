"""Maître-esclave de base, sans gestion des pannes."""

# Algorithme : distribution de tâches par file FIFO avec suivi d'état
# Limite : si un esclave crashe, sa tâche reste bloquée dans in_progress pour toujours

from collections import deque
import threading
import time

import rpyc
from rpyc.utils.server import ThreadedServer

PORT = 18862

TASKS = [
    (1, "pomme", 4),
    (2, "banane", 3),
    (3, "kiwi", 4),
    (4, "mangue", 5),
    (5, "ananas", 6),
    (6, "orange", 4),
]

# File des tâches en attente d'attribution
pending = deque(TASKS)
# Tâches actuellement en cours : task_id -> nom de l'esclave
in_progress = {}
# Résultats collectés : task_id -> résultat
results = {}

# Verrou unique pour protéger les trois structures partagées (accès multi-threadé)
lock = threading.Lock()
# Événement déclenché quand tous les résultats sont reçus
all_done = threading.Event()


class MasterService(rpyc.Service):
    def exposed_get_task(self, worker_name):
        # Section critique : on retire atomiquement une tâche de la file
        with lock:
            if not pending:
                return None  # Signal d'arrêt pour l'esclave

            task = pending.popleft()
            in_progress[task[0]] = worker_name  # On note qui traite quoi

            print(
                f"[MAÎTRE] Tâche {task[0]} ({task[1]}) "
                f"donnée à {worker_name}"
            )
            return task

    def exposed_submit_result(self, worker_name, task_id, result):
        with lock:
            # Déduplication : on rejette si le résultat est déjà enregistré
            if task_id in results:
                return False

            results[task_id] = str(result)
            in_progress.pop(task_id, None)

            print(
                f"[MAÎTRE] Résultat de la tâche {task_id} "
                f"reçu depuis {worker_name}"
            )

            # Si tous les résultats sont là, on débloque le thread principal
            if len(results) == len(TASKS):
                all_done.set()

            return True


def main():
    server = ThreadedServer(
        MasterService,
        hostname="0.0.0.0",
        port=PORT,
        auto_register=False,
    )

    # Le serveur RPC tourne dans un thread daemon pour ne pas bloquer le main
    server_thread = threading.Thread(target=server.start, daemon=True)
    server_thread.start()

    print(f"[MAÎTRE] En attente des esclaves sur le port {PORT}")
    debut = time.perf_counter()

    # Bloque ici jusqu'à ce que tous les résultats soient reçus
    all_done.wait()

    duree = time.perf_counter() - debut
    print("\n[MAÎTRE] Toutes les tâches sont terminées")

    for task_id in sorted(results):
        print(f"- {task_id} : {results[task_id]}")

    print(f"Temps distribué : {duree:.1f} s")
    server.close()


if __name__ == "__main__":
    main()
