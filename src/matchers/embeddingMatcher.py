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
DOCUMENTATION: https://sbert.net/index.html 
"""

from rdflib.namespace import OWL, RDFS
from sentence_transformers import SentenceTransformer
from AccessEntityLabels import OntologyAccessor
from sentence_transformers import util


# Change model if needed currently used default documentation used model.
MODEL = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def embeddingMatcher(o1, o2, threshold=0.90):
    model = MODEL
    mappings = []

    def matchPair(entities1, entities2, predicate, subPredicate):
        if not entities1 or not entities2:
            return

        # Getting all labels for both ontologies.
        entities1 = list(o1.getClasses())
        entities2 = list(o2.getClasses())

        print(f"entity1: {entities1}")

        labels1 = [" ".join(o1.getRDFSLabelsForEntity(e)) for e in entities1]
        labels2 = [" ".join(o2.getRDFSLabelsForEntity(e)) for e in entities2]

        embeddings1 = model.encode(labels1, show_progress_bar=True)
        embeddings2 = model.encode(labels2, show_progress_bar=True)

        # Compute cosine similarities
        similarity_scores = model.similarity(embeddings1, embeddings2)

        # Time complexity O(nxm)
        for i, ent1 in enumerate(entities1):
            for j, ent2 in enumerate(entities2):
                if similarity_scores[i][j] >= threshold:
                    mappings.append((ent1.iri, OWL.equivalentClass, ent2.iri))

    # For Classes.
    classes1, classes2 = list(o1.getClasses()), list(o2.getClasses())
    matchPair(classes1, classes2, predicate=OWL.equivalentClass, subPredicate=RDFS.subClassOf)

    # For data + object properties
    prop1, prop2 = list(o1.getDataProperties()) + list(o1.getObjectProperties()), list(o2.getDataProperties()) + list(o2.getObjectProperties())
    matchPair(prop1, prop2, OWL.equivalentProperty, RDFS.subPropertyOf)

    # For individuals.
    indiv1, indiv2 = list(o1.getIndividuals()), list(o2.getIndividuals())
    matchPair(indiv1, indiv2, OWL.sameAs, OWL.sameAs)


    return mappings



"""
Improvement to make is making a scaled version using util.semantic_search.
Sourced from: https://sbert.net/examples/sentence_transformer/applications/semantic-search/README.html
"""
def embeddingMatcherScaled(o1, o2, threshold=0.90, top_k=10):
    model = MODEL
    mappings = []


    def matchPair(entities1, entities2, predicate, subPredicate):
        # if empty i.e. [] return.
        if not entities1 or not entities2:
            return

        # Fall back to entity name if no label exists, avoids empty-string embeddings.
        labels1 = [" ".join(o1.getRDFSLabelsForEntity(e)) or e.name for e in entities1]
        labels2 = [" ".join(o2.getRDFSLabelsForEntity(e)) or e.name for e in entities2]

        embeddings1 = model.encode(labels1, show_progress_bar=True, convert_to_tensor=True)
        embeddings2 = model.encode(labels2, show_progress_bar=True, convert_to_tensor=True)

        # Using cosine-similarity and torch.topk to find the highest k scores.
        matches = util.semantic_search(embeddings1, embeddings2, top_k=top_k)

        # Time complexity O(nxm)
        for i, ent1 in enumerate(entities1):
            for match in matches[i]:
                ent2 = entities2[match['corpus_id']]
                score = match['score']
                if score >= threshold:
                    print(f"{ent1.name} <-> {ent2.name} : {match['score']:.3f} : {match['corpus_id']}")
                    mappings.append((ent1.iri, predicate, ent2.iri))
                elif score >= (threshold - 0.05): # Sub-threshold for sub-class & sub-property
                    mappings.append((ent1.iri, subPredicate, ent2.iri)) if subPredicate != OWL.sameAs else ...

    # For Classes.
    classes1, classes2 = list(o1.getClasses()), list(o2.getClasses())
    matchPair(classes1, classes2, predicate=OWL.equivalentClass, subPredicate=RDFS.subClassOf)

    # For data + object properties
    prop1, prop2 = list(o1.getDataProperties()) + list(o1.getObjectProperties()), list(o2.getDataProperties()) + list(o2.getObjectProperties())
    matchPair(prop1, prop2, OWL.equivalentProperty, RDFS.subPropertyOf)

    # For individuals.
    indiv1, indiv2 = list(o1.getIndividuals()), list(o2.getIndividuals())
    matchPair(indiv1, indiv2, OWL.sameAs, OWL.sameAs)

    return mappings