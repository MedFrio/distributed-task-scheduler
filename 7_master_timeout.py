"""Maître robuste aux pannes franches grâce au timeout et à la déduplication."""

# Solution aux problèmes de 5_master_crash.py
# Deux mécanismes combinés :
#   1. Timeout : un thread surveille in_progress et remet les tâches expirées dans la file
#   2. Déduplication : submit_result rejette les résultats tardifs déjà enregistrés

from collections import deque
import threading
import time

import rpyc
from rpyc.utils.server import ThreadedServer

PORT = 18864
# Délai maximum accordé à un esclave pour rendre une tâche
# Doit être supérieur à la durée max d'une tâche pour éviter les faux positifs
TASK_TIMEOUT = 8.0

TASKS = [
    (1, "pomme", 4),
    (2, "banane", 3),
    (3, "kiwi", 4),
    (4, "mangue", 5),
    (5, "ananas", 6),
    (6, "orange", 4),
]

pending = deque(TASKS)
# in_progress stocke la tâche, le worker ET l'horodatage de début (clé du mécanisme timeout)
in_progress = {}
results = {}

lock = threading.Lock()
all_done = threading.Event()
# Signal d'arrêt propre pour le thread de surveillance
stop_monitor = threading.Event()


def remove_pending_task(task_id):
    # Nettoie la file si une tâche expirée a été réattribuée puis rendue tardivement
    remaining = [
        task
        for task in pending
        if task[0] != task_id
    ]
    pending.clear()
    pending.extend(remaining)


class MasterTimeoutService(rpyc.Service):
    def exposed_get_task(self, worker_name):
        with lock:
            # Toutes les tâches terminées : on libère l'esclave
            if len(results) == len(TASKS):
                return ("DONE",)

            # File vide mais des tâches sont en cours (potentiellement récupérables)
            if not pending:
                return ("WAIT",)

            task = pending.popleft()
            task_id, fruit, duree = task

            # started_at (monotonic) permet de mesurer l'âge de la tâche sans dérive d'horloge
            in_progress[task_id] = {
                "task": task,
                "worker": worker_name,
                "started_at": time.monotonic(),
            }

            print(
                f"[MAÎTRE] Tâche {task_id} ({fruit}) "
                f"donnée à {worker_name}"
            )

            return ("TASK", task_id, fruit, duree)

    def exposed_submit_result(self, worker_name, task_id, result):
        with lock:
            # Déduplication : un esclave lent peut rendre un résultat après le timeout
            # Un autre esclave a déjà traité la tâche → on ignore le doublon
            if task_id in results:
                print(
                    f"[MAÎTRE] Doublon ignoré pour la tâche {task_id}, "
                    f"envoyé par {worker_name}"
                )
                return False

            results[task_id] = str(result)
            in_progress.pop(task_id, None)
            remove_pending_task(task_id)  # Sécurité : supprime si réinjectée par erreur

            print(
                f"[MAÎTRE] Résultat de la tâche {task_id} "
                f"accepté depuis {worker_name}"
            )

            if len(results) == len(TASKS):
                all_done.set()

            return True


def timeout_monitor():
    # Thread de surveillance indépendant : tourne toutes les secondes
    while not stop_monitor.wait(1):
        now = time.monotonic()

        with lock:
            # Collecte les tâches dont le délai est dépassé
            expired_ids = [
                task_id
                for task_id, data in in_progress.items()
                if now - data["started_at"] > TASK_TIMEOUT
            ]

            for task_id in expired_ids:
                data = in_progress.pop(task_id)

                # Cas de course : le résultat est arrivé entre la détection et le traitement
                if task_id in results:
                    continue

                # Remise en tête de file : priorité aux tâches déjà tentées
                pending.appendleft(data["task"])

                print(
                    f"[TIMEOUT] Tâche {task_id} non rendue par "
                    f"{data['worker']}, remise dans la file"
                )


def main():
    server = ThreadedServer(
        MasterTimeoutService,
        hostname="0.0.0.0",
        port=PORT,
        auto_register=False,
    )

    server_thread = threading.Thread(target=server.start, daemon=True)
    monitor_thread = threading.Thread(
        target=timeout_monitor,
        daemon=True,
    )

    server_thread.start()
    monitor_thread.start()

    print(f"[MAÎTRE] Version avec timeout sur le port {PORT}")
    print(f"[MAÎTRE] Timeout fixé à {TASK_TIMEOUT:.1f} s")

    debut = time.perf_counter()
    all_done.wait()
    duree = time.perf_counter() - debut

    stop_monitor.set()

    print("\n[MAÎTRE] Toutes les tâches sont terminées")
    for task_id in sorted(results):
        print(f"- {task_id} : {results[task_id]}")
    print(f"Temps total : {duree:.1f} s")

    server.close()


if __name__ == "__main__":
    main()
