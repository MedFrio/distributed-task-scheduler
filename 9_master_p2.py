"""P2 - Gestion de la mort de tous les esclaves. Thème : tarte aux pommes."""

# Problème : avec 7_master_timeout.py, un esclave crashé voit sa tâche remise
# dans la file. Mais si TOUS les esclaves meurent, personne ne prendra jamais
# ces tâches : le maître attend indéfiniment.
#
# Solution : timeout global
#   - last_progress_time : horodatage du dernier résultat accepté
#   - Si aucun progrès depuis GLOBAL_TIMEOUT secondes ET in_progress est vide
#     (plus personne ne travaille), on déclare l'échec

from collections import deque
import threading
import time

import rpyc
from rpyc.utils.server import ThreadedServer

PORT = 18866
TASK_TIMEOUT = 8.0      # Timeout par tâche : remet la tâche dans la file si un esclave plante
GLOBAL_TIMEOUT = 15.0   # Timeout global : si aucun progrès pendant ce délai → tous morts

TASKS = [
    (1, "pâte brisée",     5),
    (2, "éplucher pommes", 4),
    (3, "étaler la pâte",  3),
    (4, "couper pommes",   2),
    (5, "foncer le moule", 2),
    (6, "disposer pommes", 3),
    (7, "enfourner",       6),
]

pending = deque(TASKS)
in_progress = {}
results = {}

lock = threading.Lock()
all_done = threading.Event()
all_failed = threading.Event()   # Levé si le timeout global est atteint
stop_monitor = threading.Event()

# Référence temporelle du dernier progrès réel (résultat accepté)
last_progress_time = time.monotonic()


def remove_pending_task(task_id):
    remaining = [t for t in pending if t[0] != task_id]
    pending.clear()
    pending.extend(remaining)


class MasterP2Service(rpyc.Service):
    def exposed_get_task(self, worker_name):
        with lock:
            if len(results) == len(TASKS):
                return ("DONE",)
            if not pending:
                return ("WAIT",)

            task = pending.popleft()
            task_id, name, duree = task

            in_progress[task_id] = {
                "task": task,
                "worker": worker_name,
                "started_at": time.monotonic(),
            }

            print(f"[MAÎTRE] Tâche {task_id} ({name}) → {worker_name}")
            return ("TASK", task_id, name, duree)

    def exposed_submit_result(self, worker_name, task_id, result):
        global last_progress_time
        with lock:
            if task_id in results:
                print(f"[MAÎTRE] Doublon ignoré pour la tâche {task_id}")
                return False

            results[task_id] = str(result)
            in_progress.pop(task_id, None)
            remove_pending_task(task_id)

            # Progrès réel : on repart de zéro pour le timeout global
            last_progress_time = time.monotonic()

            print(f"[MAÎTRE] Résultat {task_id} accepté depuis {worker_name}")

            if len(results) == len(TASKS):
                all_done.set()

            return True


def timeout_monitor():
    while not stop_monitor.wait(1):
        now = time.monotonic()
        with lock:
            # 1. Timeout par tâche : esclave trop lent ou crashé → on réassigne
            expired_ids = [
                task_id
                for task_id, data in in_progress.items()
                if now - data["started_at"] > TASK_TIMEOUT
            ]
            for task_id in expired_ids:
                data = in_progress.pop(task_id)
                if task_id in results:
                    continue
                pending.appendleft(data["task"])
                print(f"[TIMEOUT] Tâche {task_id} remise dans la file")

            # 2. Timeout global : plus personne ne travaille ET aucun progrès récent
            #    → tous les esclaves sont probablement morts
            tasks_remaining = len(results) < len(TASKS)
            no_one_working = not in_progress
            stalled = now - last_progress_time > GLOBAL_TIMEOUT

            if tasks_remaining and no_one_working and stalled:
                print(
                    f"\n[MAÎTRE] Aucun progrès depuis {GLOBAL_TIMEOUT:.0f} s "
                    "et aucun esclave actif."
                )
                print("[MAÎTRE] Tous les esclaves sont morts. Abandon.")
                all_failed.set()
                stop_monitor.set()


def main():
    server = ThreadedServer(
        MasterP2Service,
        hostname="0.0.0.0",
        port=PORT,
        auto_register=False,
    )

    server_thread = threading.Thread(target=server.start, daemon=True)
    monitor_thread = threading.Thread(target=timeout_monitor, daemon=True)

    server_thread.start()
    monitor_thread.start()

    print(f"[MAÎTRE] Tarte aux pommes — détection mort totale des esclaves, port {PORT}")
    print(f"[MAÎTRE] Timeout par tâche  : {TASK_TIMEOUT:.1f} s")
    print(f"[MAÎTRE] Timeout global     : {GLOBAL_TIMEOUT:.1f} s")

    debut = time.perf_counter()

    # On attend soit la fin normale, soit l'échec global
    while not all_done.wait(timeout=0.5):
        if all_failed.is_set():
            break

    stop_monitor.set()
    duree = time.perf_counter() - debut

    if all_done.is_set():
        print("\n[MAÎTRE] Tarte terminée avec succès !")
        for task_id in sorted(results):
            print(f"- {task_id} : {results[task_id]}")
    else:
        done_ids = sorted(results.keys())
        missing = [t[0] for t in TASKS if t[0] not in results]
        print(f"\n[MAÎTRE] Échec : {len(results)}/{len(TASKS)} tâches complétées.")
        print(f"  Terminées : {done_ids}")
        print(f"  Non terminées : {missing}")

    print(f"Temps écoulé : {duree:.1f} s")
    server.close()


if __name__ == "__main__":
    main()
