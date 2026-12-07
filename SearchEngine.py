import math
from collections import Counter

import pandas as pd
from Corpus import nettoyer_texte


class SearchEngine:
    # Construit un moteur de recherche à partir d'un corpus
    def __init__(self, corpus):
        self.corpus = corpus

        mots_par_document = {}
        occurrences_totales = Counter()
        frequence_documentaire = Counter()

        # Nettoie chaque document et calcule les frequence
        for identifiant, document in corpus.id2doc.items():
            texte = str(document.text or "")
            mots = nettoyer_texte(texte).split()
            mots_par_document[identifiant] = mots

            compte_document = Counter(mots)
            occurrences_totales.update(compte_document)
            frequence_documentaire.update(compte_document.keys())

        # Les termes sont tries alphabetiquement et identifies par un numéro
        termes = sorted(occurrences_totales)
        self.vocab = {
            mot: {
                "id": identifiant,
                "occurrences": occurrences_totales[mot],
                "documents": frequence_documentaire[mot],
            }
            for identifiant, mot in enumerate(termes)
        }

        # Une ligne par document, une colonne par mot
        identifiants_documents = list(corpus.id2doc.keys())
        self.mat_TF = pd.DataFrame(
            0,
            index=identifiants_documents,
            columns=termes,
            dtype=int,
        )

        for identifiant, mots in mots_par_document.items():
            compte_document = Counter(mots)
            for mot, nombre in compte_document.items():
                self.mat_TF.at[identifiant, mot] = nombre

        # Calcule l'IDF de chaque mot, puis la matrice TF-IDF
        nombre_documents = len(identifiants_documents)

        if nombre_documents:
            self.idf = {
                mot: math.log(nombre_documents / infos["documents"])
                for mot, infos in self.vocab.items()
            }
        else:
            self.idf = {}

        poids_idf = pd.Series(self.idf)
        self.mat_TFxIDF = self.mat_TF.mul(poids_idf, axis="columns")

        # Memorise la norme de chaque document pour le calcul du cosinus
        self._normes_documents = {}

        for identifiant in identifiants_documents:
            ligne = self.mat_TFxIDF.loc[identifiant]
            self._normes_documents[identifiant] = math.sqrt(
                sum(float(poids) ** 2 for poids in ligne)
            )

    def search(self, mots_cles, nombre_documents):
        if nombre_documents < 0:
            raise ValueError("Le nombre de documents doit être positif ou nul.")

        colonnes = ["id", "titre", "auteur", "date", "url", "score"]

        # La requete est nettoyee comme les textes du corpus
        compte_requete = Counter(
            nettoyer_texte(str(mots_cles or "")).split()
        )

        # Les mots absents du vocabulaire sont ignorés
        vecteur_requete = {
            mot: nombre * self.idf[mot]
            for mot, nombre in compte_requete.items()
            if mot in self.vocab
        }

        norme_requete = math.sqrt(
            sum(poids ** 2 for poids in vecteur_requete.values())
        )

        if norme_requete == 0:
            return pd.DataFrame(columns=colonnes)

        resultats = []

        for identifiant, document in self.corpus.id2doc.items():
            norme_document = self._normes_documents[identifiant]

            if norme_document == 0:
                continue

            produit_scalaire = sum(
                poids_requete * self.mat_TFxIDF.at[identifiant, mot]
                for mot, poids_requete in vecteur_requete.items()
            )

            score = produit_scalaire / (norme_requete * norme_document)

            if score > 0:
                resultats.append({
                    "id": identifiant,
                    "titre": document.title,
                    "auteur": document.author,
                    "date": document.date,
                    "url": document.url,
                    "score": score,
                })

        return (
            pd.DataFrame(resultats, columns=colonnes)
            .sort_values("score", ascending=False)
            .head(nombre_documents)
            .reset_index(drop=True)
        )