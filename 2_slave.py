"""Esclave normal. Il demande une tâche au maître, l'exécute et renvoie le résultat."""

# Modèle pull : c'est l'esclave qui sollicite le maître (et non l'inverse)
# Avantage : équilibrage de charge naturel, les esclaves rapides prennent plus de tâches

import argparse
import time

import rpyc


def preparer_fruit(task, worker_name):
    task_id, fruit, duree = task
    print(f"[{worker_name}] Tâche {task_id} reçue : {fruit}")
    # Simule le traitement local (indépendant du réseau)
    time.sleep(duree)
    return f"{fruit} prêt par {worker_name}"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=18862)
    parser.add_argument("--name", default="slave")
    args = parser.parse_args()

    print(f"[{args.name}] Connexion au maître {args.host}:{args.port}")

    with rpyc.connect(args.host, args.port) as conn:
        # Boucle pull : demande → exécute → rend → recommence
        while True:
            task = conn.root.get_task(args.name)

            # None = file vide, le maître n'a plus rien à distribuer
            if task is None:
                print(f"[{args.name}] Plus de tâche, arrêt")
                break

            result = preparer_fruit(task, args.name)

            # submit_result retourne False si le résultat est un doublon (déduplication)
            accepted = conn.root.submit_result(
                args.name,
                task[0],
                result,
            )

            if accepted:
                print(f"[{args.name}] Résultat envoyé")
            else:
                print(f"[{args.name}] Résultat refusé")


if __name__ == "__main__":
    main()
