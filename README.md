# Moteur de recherche d'information maison

## Présentation

Projet académique réalisé dans le cadre des TD3 à TD10. Il consiste à concevoir
et développer en Python un moteur de recherche d’information, de l’extraction
des documents à la recherche par mots-clés.

Le projet utilise des documents provenant de Hacker News et d’Arxiv. Il permet
notamment de constituer un corpus, d’analyser son vocabulaire et de rechercher
des documents à l’aide du score TF-IDF et de la similarité cosinus.

## Versions du projet

- **v1 — TD3 à TD5 :** constitution et gestion du corpus — terminé.
- **v2 — TD3 à TD7 :** analyse textuelle et moteur de recherche — terminé.
- **v3 — TD3 à TD10 :** interface et extensions — à compléter.

## How to run 

```bash
    python3 -m venv .venv # creation d'un environnement virtuel (optionnel)
    source .venv/bin/activate 
    
    pip install -r requirements.txt # installation des dependences externes a python

    python3 Extract.py # lancement du programme principal
```