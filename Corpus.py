import pandas as pd
from Document import DocumentFactory
from Author import Author
import re
from collections import Counter

class Corpus: 
    # Instance unique utilisée par le patron Singleton
    instance = None
    def __init__(self, name):
        self.name = name
        self.authors = {}
        self.id2doc = {}
        self.ndoc = 0
        self.naut = 0
        self._texte_concatene = None
        self.vocabulaire = {}
        self.freq = pd.DataFrame(columns=["mot", "occurrences", "documents"])

    @classmethod
    def get_instance(cls, name="climate"):
        # Crée le Corpus une seule fois puis renvoie toujours la même instance
        if cls.instance is None:
            cls.instance = cls(name)
        return cls.instance

    def display(self):
        print(f"Corpus: {self.name}")
        print(f"Number of documents: {self.ndoc}")
        print(f"Number of authors: {self.naut}")
        print("Authors:")
        for author_name, author in self.authors.items():
            print(f"  {author_name}: {author.ndoc} document(s)")

    # Construit et conserve une chaîne regroupant les textes du corpus
    def _get_texte_concatene(self):
        if self._texte_concatene is None:
            self._texte_concatene = "\n".join(
                str(document.text or "")
                for document in self.id2doc.values()
            )
        return self._texte_concatene

    # Recherche une expression dans le corpus
    def search(self, expression):
        texte = self._get_texte_concatene()
        return [
            match.group(0)
            for match in re.finditer(expression, texte, re.IGNORECASE)
        ]

    # Affiche les occurrences avec leur contexte gauche et droit
    def concorde(self, expression, taille_contexte):
        if taille_contexte < 0:
            raise ValueError("La taille du contexte doit être positive ou nulle.")

        texte = self._get_texte_concatene()
        resultats = []

        for match in re.finditer(expression, texte, re.IGNORECASE):
            debut, fin = match.span()
            resultats.append({
                "contexte gauche": texte[max(0, debut - taille_contexte):debut],
                "motif trouvé": match.group(0),
                "contexte droit": texte[fin:fin + taille_contexte],
            })

        return pd.DataFrame(
            resultats,
            columns=["contexte gauche", "motif trouvé", "contexte droit"],
        )

    # Affiche le vocabulaire et les n mots les plus fréquents
    def stats(self, n=10):
        """."""
        if n < 0:
            raise ValueError("n doit être positif ou nul.")

        frequences = Counter()
        frequences_documents = Counter()
        for document in self.id2doc.values():
            texte = str(document.text or "")
            mots = nettoyer_texte(texte).split()
            frequences.update(mots)
            frequences_documents.update(set(mots))

        self.vocabulaire = {
            mot: identifiant
            for identifiant, mot in enumerate(frequences)
        }

        lignes = [
            {
                "mot": mot,
                "occurrences": nombre,
                "documents": frequences_documents[mot],
            }
            for mot, nombre in frequences.items()
        ]

        self.freq = (
            pd.DataFrame(
                lignes,
                columns=["mot", "occurrences", "documents"],
            )
            .sort_values("occurrences", ascending=False)
            .reset_index(drop=True)
        )

        print("Nombre de mots différents :", len(self.vocabulaire))
        print(f"Les {n} mots les plus fréquents :")
        print(self.freq.head(n).to_string(index=False))

        return self.freq

    # Affiche les documents dans l'ordre chronologique
    def display_by_date(self, nombre):
        documents = sorted(
            self.id2doc.values(),
            key=lambda document: document.date,
        )

        for document in documents[:nombre]:
            print(document.getType(), "-", document.date, "-", document)

    # Affiche les documents sans tenir compte des majuscules
    def display_by_title(self, nombre):
        documents = sorted(
            self.id2doc.values(),
            key=lambda document: document.title.lower(),
        )

        for document in documents[:nombre]:
            print(document.getType(), "-", document.title)

    def __repr__(self):
        return f"Corpus(name={self.name}, ndoc={self.ndoc}, naut={self.naut})"

    # Sérialise les métadonnées nécessaires au rechargement des sous-classes
    def save(self, filename="corpus.csv"):
        data = []
        for identifiant, document in self.id2doc.items():
            source = document.getType()
            nb_comments = 0
            coauthors = ""
            if hasattr(document, "nb_comments"):
                nb_comments = document.nb_comments

            if hasattr(document, "coauthors"):
                coauthors = " | ".join(document.coauthors)
            data.append({
                "id": identifiant,
                "titre": document.title,
                "auteur": document.author,
                "date": document.date,
                "url": document.url,
                "texte": document.text,
                "source": source,
                "nb_comments": nb_comments,
                "coauthors": coauthors,
            })

        df = pd.DataFrame(data)
        df.to_csv(filename, sep="\t", index=False)
        print("Corpus sauvegardé dans", filename)

    # Reconstruit le corpus, ses auteurs et ses documents spécialisés
    @classmethod
    def load(cls, filename="corpus.csv", name="Corpus"):
        new_corpus = cls.get_instance(name)
        df = pd.read_csv(filename, sep="\t")
        new_corpus.id2doc = {}
        new_corpus._texte_concatene = None
        new_corpus.authors = {}
        for _, ligne in df.iterrows():
            identifiant = int(ligne["id"])
            source = str(ligne.get("source", "Document"))
            if source == "Hacker News":
                nb_comments = int(ligne.get("nb_comments", 0))
                coauthors = []
                document = DocumentFactory.create(
                    "hackernews",
                    str(ligne["titre"]),
                    str(ligne["auteur"]),
                    str(ligne["date"]),
                    str(ligne["url"]),
                    str(ligne["texte"]),
                    nb_comments=nb_comments,
                )
            elif source == "Arxiv":
                coauthors = str(ligne.get("coauthors", ""))
                if coauthors and coauthors != "nan":
                    coauthors = [
                        auteur.strip()
                        for auteur in coauthors.split(" | ")
                        if auteur.strip()
                    ]
                else:
                    coauthors = str(ligne["auteur"]).split(",")
                document = DocumentFactory.create(
                    "arxiv",
                    str(ligne["titre"]),
                    str(ligne["auteur"]),
                    str(ligne["date"]),
                    str(ligne["url"]),
                    str(ligne["texte"]),
                    coauthors=coauthors,
                )
            else:
                document = DocumentFactory.create(
                    "document",
                    str(ligne["titre"]),
                    str(ligne["auteur"]),
                    str(ligne["date"]),
                    str(ligne["url"]),
                    str(ligne["texte"]),
                )
            new_corpus.id2doc[identifiant] = document
            for nom_auteur in str(document.author).split(","):
                nom_auteur = nom_auteur.strip()
                if nom_auteur and nom_auteur != "Auteur inconnu":
                    if nom_auteur not in new_corpus.authors:
                        new_corpus.authors[nom_auteur] = Author(nom_auteur)
                    new_corpus.authors[nom_auteur].add(
                        identifiant,
                        document,
                    )
        new_corpus.ndoc = len(new_corpus.id2doc)
        new_corpus.naut = len(new_corpus.authors)
        print("Corpus chargé depuis", filename)
        return new_corpus

# Remplace les balises HTML par des espaces
def supprimer_balises(texte):
    return re.sub(r"<[^>]*>", " ", texte)

# Nettoie un texte pour pouvoir en compter les mots
def nettoyer_texte(texte):
    texte = supprimer_balises(texte).lower()
    texte = texte.replace("\n", " ").replace("\r", " ")
    texte = re.sub(r"[^\w\s]", " ", texte)
    texte = re.sub(r"\d+", " ", texte)
    return re.sub(r"\s+", " ", texte).strip()