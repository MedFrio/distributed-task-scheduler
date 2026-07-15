"""Esclave qui simule une panne franche après avoir reçu une tâche."""

# Rôle : démontrer le problème d'un maître sans mécanisme de récupération
# La tâche reçue est perdue : l'esclave meurt sans jamais envoyer de résultat

import argparse
import os
import time

import rpyc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=18863)
    parser.add_argument("--name", default="slave-crash")
    parser.add_argument(
        "--crash-after",
        type=int,
        default=1,
        help="Nombre de tâches reçues avant le crash. 0 désactive le crash.",
    )
    args = parser.parse_args()

    received_count = 0
    print(f"[{args.name}] Connexion au maître {args.host}:{args.port}")

    with rpyc.connect(args.host, args.port) as conn:
        while True:
            task = conn.root.get_task(args.name)

            if task is None:
                print(f"[{args.name}] Plus de tâche, arrêt")
                break

            received_count += 1
            task_id, fruit, duree = task
            print(f"[{args.name}] Tâche {task_id} reçue : {fruit}")

            if args.crash_after and received_count >= args.crash_after:
                print(
                    f"[{args.name}] PANNE FRANCHE simulée, "
                    "aucun résultat ne sera envoyé",
                    flush=True,
                )
                # os._exit bypasse tout nettoyage Python (finally, __del__, etc.)
                # Simule un crash brutal : coupure réseau, kill -9, crash matériel
                os._exit(1)

            time.sleep(duree)
            result = f"{fruit} prêt par {args.name}"
            conn.root.submit_result(args.name, task_id, result)


if __name__ == "__main__":
    main()
