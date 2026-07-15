# Atelier, introduction aux systèmes distribués

Les scripts suivent les étapes du support de cours. Le domaine applicatif
est la préparation d'une tarte aux pommes dont les étapes sont distribuées
entre plusieurs travailleurs.

1. exécution séquentielle ;
2. appel RPC minimal ;
3. maître-esclave sans tolérance aux pannes ;
4. panne franche sans récupération (mise en évidence du problème) ;
5. timeout, redistribution et déduplication ;
6. bonus P1 : tâches avec dépendances (DAG) ;
7. bonus P2 : détection de la mort de tous les esclaves.

## Installation

```powershell
python -m pip install -r requirements.txt
```

## Étape 0, version séquentielle

```powershell
python 0_seq.py
```

Les tâches s'enchaînent une par une. Le temps total est la somme de toutes
les durées (référence pour mesurer le gain de la distribution).

## Étape 1, RPC minimal

Terminal 1 :

```powershell
python 1_server.py
```

Terminal 2 :

```powershell
python -c "import rpyc; c=rpyc.connect('localhost',18861); print(c.root.ping())"
```

Le serveur doit renvoyer `42`.

## Étape 2, maître-esclave de base

Terminal 1 :

```powershell
python 3_master.py
```

Terminal 2 :

```powershell
.\start_slaves.ps1 normal
```

Les esclaves utilisent un modèle pull : chacun demande une tâche au maître,
l'exécute et renvoie le résultat. Pas de gestion de panne.

## Étape 3, panne franche sans timeout

Terminal 1 :

```powershell
python 5_master_crash.py
```

Terminal 2 :

```powershell
.\start_slaves.ps1 crash
```

Le premier esclave meurt après avoir reçu une tâche. Sans timeout, le maître
ne redistribue jamais la tâche et reste bloqué indéfiniment.

## Étape 4, timeout et récupération

Terminal 1 :

```powershell
python 7_master_timeout.py
```

Terminal 2 :

```powershell
.\start_slaves.ps1 timeout
```

Cette démonstration lance :

- un esclave qui tombe en panne ;
- un esclave volontairement lent ;
- un esclave normal.

Après 8 secondes, le maître remet les tâches expirées dans la file.
Le premier résultat reçu est conservé et les doublons tardifs sont ignorés.

## Bonus P1, tâches avec dépendances

Certaines étapes de la tarte aux pommes ne peuvent pas démarrer avant
d'autres (on ne peut pas étaler la pâte avant de l'avoir préparée).
Le maître maintient un DAG et ne libère une tâche dans la file que lorsque
tous ses prérequis sont satisfaits.

Terminal 1 :

```powershell
python 8_master_p1.py
```

Terminal 2 :

```powershell
.\start_slaves.ps1 p1
```

## Bonus P2, mort de tous les esclaves

Si tous les esclaves meurent, le timeout par tâche remet les tâches dans la
file, mais personne ne les prend. Sans détection globale, le maître attend
indéfiniment.

Ce maître ajoute un timeout global : si aucun progrès n'est enregistré
depuis 15 secondes et qu'aucun esclave n'est actif, il déclare l'échec.

Terminal 1 :

```powershell
python 9_master_p2.py
```

Terminal 2 :

```powershell
.\start_slaves.ps1 p2
```

Tous les esclaves crashent après une tâche. Le maître détecte la situation
et s'arrête proprement en affichant les tâches non terminées.

## Exécution manuelle d'un esclave

```powershell
python 2_slave.py --name slave-1 --host localhost --port 18862
```

Pour utiliser plusieurs machines, remplace `localhost` par l'adresse IP
du maître et autorise le port concerné dans le pare-feu.
