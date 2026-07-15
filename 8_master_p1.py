"""P1 - Tâches avec dépendances. Thème : tarte aux pommes."""

# Problème : les tâches ne sont plus indépendantes
# On ne peut pas étaler la pâte avant de l'avoir préparée, ni disposer les
# pommes avant de les avoir coupées ET d'avoir foncé le moule.
#
# Algorithme : DAG (graphe orienté acyclique) de dépendances
#   - pending   : tâches dont toutes les dépendances sont satisfaites
#   - blocked   : tâches en attente de leurs prérequis
#   - À chaque résultat reçu, on appelle unlock_tasks() pour voir si de
#     nouvelles tâches sont maintenant débloquées

from collections import deque
import threading
import time

import rpyc
from rpyc.utils.server import ThreadedServer

PORT = 18865
TASK_TIMEOUT = 10.0

# Format : (id, nom, durée_en_s, [ids_des_dépendances])
TASKS_DEF = [
    (1, "pâte brisée",      5, []),       # Pas de dépendance → prête dès le départ
    (2, "éplucher pommes",  4, []),       # Idem
    (3, "étaler la pâte",   3, [1]),      # Nécessite : pâte brisée
    (4, "couper pommes",    2, [2]),      # Nécessite : éplucher pommes
    (5, "foncer le moule",  2, [3]),      # Nécessite : étaler la pâte
    (6, "disposer pommes",  3, [4, 5]),   # Nécessite : couper pommes ET foncer le moule
    (7, "enfourner",        6, [6]),      # Nécessite : disposer les pommes
]

# Tâches prêtes à être distribuées (dépendances satisfaites)
pending = deque()
# Tâches encore bloquées : id → (id, nom, durée, deps)
blocked = {t[0]: t for t in TASKS_DEF if t[3]}
in_progress = {}
results = {}

lock = threading.Lock()
all_done = threading.Event()
stop_monitor = threading.Event()


def unlock_tasks():
    """Déplace dans pending toute tâche dont les dépendances sont désormais satisfaites.
    Appelée à chaque fois qu'un résultat est accepté."""
    newly_unblocked = [
        task_id
        for task_id, task in list(blocked.items())
        if all(dep_id in results for dep_id in task[3])
    ]
    for task_id in newly_unblocked:
        task = blocked.pop(task_id)
        pending.append((task[0], task[1], task[2]))
        print(f"[MAÎTRE] Tâche {task[0]} ({task[1]}) débloquée ✓")


def remove_pending_task(task_id):
    remaining = [t for t in pending if t[0] != task_id]
    pending.clear()
    pending.extend(remaining)


# Initialisation : seules les tâches sans dépendances entrent dans pending
for t in TASKS_DEF:
    if not t[3]:
        pending.append((t[0], t[1], t[2]))


class MasterP1Service(rpyc.Service):
    def exposed_get_task(self, worker_name):
        with lock:
            if len(results) == len(TASKS_DEF):
                return ("DONE",)

            # Pas de tâche prête : des dépendances bloquent encore ou tout est en cours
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
        with lock:
            if task_id in results:
                print(f"[MAÎTRE] Doublon ignoré pour la tâche {task_id}")
                return False

            results[task_id] = str(result)
            in_progress.pop(task_id, None)

            print(f"[MAÎTRE] Résultat {task_id} accepté depuis {worker_name}")

            # Point clé P1 : chaque résultat peut débloquer de nouvelles tâches
            unlock_tasks()

            if len(results) == len(TASKS_DEF):
                all_done.set()

            return True


def timeout_monitor():
    while not stop_monitor.wait(1):
        now = time.monotonic()
        with lock:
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


def main():
    server = ThreadedServer(
        MasterP1Service,
        hostname="0.0.0.0",
        port=PORT,
        auto_register=False,
    )

    server_thread = threading.Thread(target=server.start, daemon=True)
    monitor_thread = threading.Thread(target=timeout_monitor, daemon=True)

    server_thread.start()
    monitor_thread.start()

    print(f"[MAÎTRE] Tarte aux pommes avec dépendances — port {PORT}")
    print(f"[MAÎTRE] Timeout par tâche : {TASK_TIMEOUT:.1f} s")
    print(f"[MAÎTRE] Tâches initiales prêtes : {[t[1] for t in TASKS_DEF if not t[3]]}")

    debut = time.perf_counter()
    all_done.wait()
    duree = time.perf_counter() - debut

    stop_monitor.set()

    print("\n[MAÎTRE] Tarte terminée !")
    for task_id in sorted(results):
        print(f"- {task_id} : {results[task_id]}")
    print(f"Temps total : {duree:.1f} s")
    server.close()


if __name__ == "__main__":
    main()
