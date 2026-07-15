"""Version séquentielle de la salade de fruits."""

# Référence de comparaison : toutes les tâches s'exécutent les unes après les autres
# Temps total = somme de toutes les durées (ici 4+3+4+5+6+4 = 26 s)
# Pas de parallélisme, pas de réseau : base pour mesurer le gain de la distribution

import time

# Chaque tuple : (id, fruit, durée en secondes)
TASKS = [
    (1, "pomme", 4),
    (2, "banane", 3),
    (3, "kiwi", 4),
    (4, "mangue", 5),
    (5, "ananas", 6),
    (6, "orange", 4),
]


def preparer_fruit(task):
    task_id, fruit, duree = task
    print(f"[{task_id}] Préparation de {fruit}, {duree} s")
    # Simule le temps de traitement (découpe, épluchage...)
    time.sleep(duree)
    return f"{fruit} prêt"


def main():
    debut = time.perf_counter()
    resultats = []

    # Traitement séquentiel : on attend la fin de chaque tâche avant de passer à la suivante
    for task in TASKS:
        resultats.append(preparer_fruit(task))

    duree_totale = time.perf_counter() - debut

    print("\nRésultats :")
    for resultat in resultats:
        print(f"- {resultat}")

    print(f"\nTemps total : {duree_totale:.1f} s")


if __name__ == "__main__":
    main()
