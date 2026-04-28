"""
This file uses Sentence-Transformers based on the following research.

@inproceedings{reimers-2019-sentence-bert,
  title = "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks",
  author = "Reimers, Nils and Gurevych, Iryna",
  booktitle = "Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing",
  month = "11",
  year = "2019",
  publisher = "Association for Computational Linguistics",
  url = "https://arxiv.org/abs/1908.10084",
}
"""

from rdflib.namespace import OWL
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from AccessEntityLabels import OntologyAccessor
from sentence_transformers import util


# Change model if needed currently used default documentation used model.
MODEL = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

def embeddingMatcher(o1, o2, threshold=0.90):
    model = MODEL
    mappings = []

    # Getting all labels for both ontologies.
    entities1 = (o1.getClasses())
    entities2 = (o2.getClasses())

    print(f"entity1: {entities1}")

    labels1 = [" ".join(o1.getRDFSLabelsForEntity(e)) for e in entities1]
    labels2 = [" ".join(o2.getRDFSLabelsForEntity(e)) for e in entities2]

    embedding1 = model.encode(labels1, show_progress_bar=True)
    embedding2 = model.encode(labels2, show_progress_bar=True)

    scores = cosine_similarity(embedding1, embedding2)

    # Time complexity O(nxm)
    for i, cls1 in enumerate(entities1):
        for j, cls2 in enumerate(entities2):
            if scores[i][j] >= threshold:
                mappings.append((cls1.iri, OWL.equivalentClass, cls2.iri))

    return mappings


"""
Improvement to make is making a scaled version using util.semantic_search.
"""
def embeddingMatcherScaled(o1, o2, threshold=0.90, top_k=10):
    model = MODEL
    mappings = []

    # Getting all labels for both ontologies.
    entities1 = list(o1.getClasses())
    entities2 = list(o2.getClasses())

    print(f"entity1: {entities1}")

    labels1 = [" ".join(o1.getRDFSLabelsForEntity(e)) for e in entities1]
    labels2 = [" ".join(o2.getRDFSLabelsForEntity(e)) for e in entities2]

    embedding1 = model.encode(labels1, show_progress_bar=True)
    embedding2 = model.encode(labels2, show_progress_bar=True)

    matches = util.semantic_search(embedding1, embedding2, top_k=top_k)
    print(f"Labels1: {labels1}")
    print(f"Scores: {matches}")

    # Time complexity O(nxm)
    for i, cls1 in enumerate(entities1):
        for match in matches[i]:
            if match['score'] >= threshold:
                cls2 = entities2[match['corpus_id']]
                mappings.append((cls1.iri, OWL.equivalentClass, cls2.iri))

    return mappings