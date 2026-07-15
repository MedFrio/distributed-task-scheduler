"""Esclave utilisé avec le maître qui gère les timeouts."""

# Protocole enrichi : le maître répond avec un type de message
# ("TASK", ...) → travailler  |  ("WAIT",) → patienter  |  ("DONE",) → s'arrêter
# Ce protocole permet au maître de contrôler finement le cycle de vie des esclaves

import argparse
import os
import time

import rpyc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=18864)
    parser.add_argument("--name", default="slave-timeout")
    parser.add_argument(
        "--crash-after",
        type=int,
        default=0,
        help="Simule un crash après N tâches reçues. 0 désactive le crash.",
    )
    parser.add_argument(
        "--slow-first",
        type=float,
        default=0,
        help="Ajoute ce délai à la première tâche.",
    )
    args = parser.parse_args()

    received_count = 0
    print(f"[{args.name}] Connexion au maître {args.host}:{args.port}")

    with rpyc.connect(args.host, args.port) as conn:
        while True:
            response = conn.root.get_task(args.name)
            response_type = response[0]  # Premier élément = discriminant du message

            # Pas de tâche disponible pour l'instant (file vide, toutes en cours)
            if response_type == "WAIT":
                time.sleep(0.5)  # Polling léger pour ne pas surcharger le maître
                continue

            # Plus aucune tâche à traiter, le maître nous libère
            if response_type == "DONE":
                print(f"[{args.name}] Travail terminé, arrêt")
                break

            _, task_id, fruit, duree = response
            received_count += 1

            print(f"[{args.name}] Tâche {task_id} reçue : {fruit}")

            if (
                args.crash_after
                and received_count >= args.crash_after
            ):
                print(
                    f"[{args.name}] PANNE FRANCHE simulée",
                    flush=True,
                )
                os._exit(1)  # Mort brutale : la tâche sera récupérée par le timeout du maître

            # Simulation de lenteur sur la première tâche (pour tester le timeout)
            extra_delay = (
                args.slow_first
                if received_count == 1
                else 0
            )

            if extra_delay:
                print(
                    f"[{args.name}] Ralentissement simulé : "
                    f"+{extra_delay:.1f} s"
                )

            time.sleep(duree + extra_delay)
            result = f"{fruit} prêt par {args.name}"

            accepted = conn.root.submit_result(
                args.name,
                task_id,
                result,
            )

            if accepted:
                print(f"[{args.name}] Résultat {task_id} accepté")
            else:
                print(
                    f"[{args.name}] Résultat {task_id} ignoré, "
                    "c'était un doublon"
                )


if __name__ == "__main__":
    main()
