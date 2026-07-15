"""Maître sans timeout. Une tâche perdue après un crash reste bloquée."""

# Rôle : mettre en évidence le deadlock applicatif causé par l'absence de timeout
# Quand un esclave crashe, sa tâche reste dans in_progress indéfiniment
# all_done n'est jamais déclenché → le maître attend pour toujours

from collections import deque
import threading

import rpyc
from rpyc.utils.server import ThreadedServer

PORT = 18863

TASKS = [
    (1, "pomme", 4),
    (2, "banane", 3),
    (3, "kiwi", 4),
    (4, "mangue", 5),
    (5, "ananas", 6),
    (6, "orange", 4),
]

pending = deque(TASKS)
# in_progress stocke ici aussi la tâche complète pour pouvoir afficher l'état
in_progress = {}
results = {}

lock = threading.Lock()
all_done = threading.Event()


class MasterCrashService(rpyc.Service):
    def exposed_get_task(self, worker_name):
        with lock:
            if not pending:
                return None

            task = pending.popleft()
            # On mémorise qui traite quoi, mais sans horodatage → pas de détection de timeout
            in_progress[task[0]] = {
                "worker": worker_name,
                "task": task,
            }

            print(
                f"[MAÎTRE] Tâche {task[0]} ({task[1]}) "
                f"donnée à {worker_name}"
            )
            return task

    def exposed_submit_result(self, worker_name, task_id, result):
        with lock:
            if task_id in results:
                return False

            results[task_id] = str(result)
            in_progress.pop(task_id, None)

            print(
                f"[MAÎTRE] Résultat de la tâche {task_id} "
                f"reçu depuis {worker_name}"
            )

            if len(results) == len(TASKS):
                all_done.set()

            return True


def print_status():
    with lock:
        active = {
            task_id: data["worker"]
            for task_id, data in in_progress.items()
        }

        print("\n[MAÎTRE] État actuel")
        print(f"- À faire : {[task[0] for task in pending]}")
        print(f"- En cours : {active}")
        print(f"- Terminées : {sorted(results)}")


def main():
    server = ThreadedServer(
        MasterCrashService,
        hostname="0.0.0.0",
        port=PORT,
        auto_register=False,
    )

    server_thread = threading.Thread(target=server.start, daemon=True)
    server_thread.start()

    print(f"[MAÎTRE] Version sans timeout sur le port {PORT}")
    print("[MAÎTRE] Après un crash, la tâche n'est jamais remise dans la file")

    try:
        while not all_done.wait(timeout=5):
            print_status()
            print(
                "[MAÎTRE] Le maître attend toujours les résultats. "
                "Ctrl+C pour arrêter."
            )
    except KeyboardInterrupt:
        print("\n[MAÎTRE] Arrêt manuel")
    finally:
        server.close()


if __name__ == "__main__":
    main()
