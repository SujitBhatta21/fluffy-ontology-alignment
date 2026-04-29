from rdflib.namespace import OWL, RDFS
from AccessEntityLabels import OntologyAccessor
from isub import isub

"""Non scaled lexical matcher"""
def lexicalMatcher(o1, o2, threshold=0.90):
    mappings = []
    lowSubThreshold = max(threshold - 0.10, 0.70)

    def matchPair(e1, e2, mainPredicate, subPredicate):
        for l1 in o1.getRDFSLabelsForEntity(e1):
            for l2 in o2.getRDFSLabelsForEntity(e2):
                score = isub(l1, l2)
                if score >= threshold:
                    mappings.append((e1.iri, mainPredicate, e2.iri))
                    return
                if score >= lowSubThreshold:
                    mappings.append((e1.iri, subPredicate, e2.iri))
                    return

    for cls1 in o1.getClasses():
        for cls2 in o2.getClasses():
            matchPair(cls1, cls2, OWL.equivalentClass, RDFS.subClassOf)

    for p1 in list(o1.getObjectProperties()) + list(o1.getDataProperties()):
        for p2 in list(o2.getObjectProperties()) + list(o2.getDataProperties()):
            matchPair(p1, p2, OWL.equivalentProperty, RDFS.subPropertyOf)

    for i1 in o1.getIndividuals():
        for i2 in o2.getIndividuals():
            matchPair(i1, i2, OWL.sameAs, OWL.sameAs)

    return mappings



"""Scaled lexical matcher using token-based matching"""
def lexicalMatcherScaled(o1, o2, threshold=0.90, max_per_token=10):
    classIndex = {}
    propertyIndex = {}
    individualIndex = {}
    mappings = []
    lowSubThreshold = max(threshold - 0.10, 0.70)

    def buildIndex(entities, index, predicate):
        for entity in entities:
            for label in o2.getRDFSLabelsForEntity(entity):
                for token in label.lower().split():
                    if token not in index:
                        index[token] = []
                    index[token].append((entity, predicate))

    buildIndex(o2.getClasses(), classIndex, OWL.equivalentClass)
    buildIndex(list(o2.getDataProperties()) + list(o2.getObjectProperties()), propertyIndex, OWL.equivalentProperty)
    buildIndex(o2.getIndividuals(), individualIndex, OWL.sameAs)

    def matchPair(source_entities, index, mainPredicate, subPredicate):
        for entity1 in source_entities:
            candidates = set()
            for l1 in o1.getRDFSLabelsForEntity(entity1):
                for token in l1.lower().split():
                    if token in index and len(index[token]) <= max_per_token:
                        candidates.update(index[token])

            seen = set()
            for (entity2, predicate) in candidates:
                if (entity1.iri, entity2.iri) in seen:
                    continue
                matched, subMatched = False, False
                for l1 in o1.getRDFSLabelsForEntity(entity1):
                    for l2 in o2.getRDFSLabelsForEntity(entity2):
                        score = isub(l1, l2)
                        if score >= threshold:
                            matched = True
                            break
                        if score >= lowSubThreshold:
                            subMatched = True
                    if matched:
                        break
                if matched:
                    mappings.append((entity1.iri, predicate, entity2.iri))
                    seen.add((entity1.iri, entity2.iri))
                elif subMatched:
                    if subPredicate != OWL.sameAs:  # Ignore Individual if matched at lower threshold cause it has no subPredicate.
                        mappings.append((entity1.iri, subPredicate, entity2.iri))
                        seen.add((entity1.iri, entity2.iri))

    matchPair(o1.getClasses(), classIndex, OWL.equivalentClass, RDFS.subClassOf)
    matchPair(list(o1.getObjectProperties()) + list(o1.getDataProperties()), propertyIndex, OWL.equivalentProperty, RDFS.subPropertyOf)
    matchPair(o1.getIndividuals(), individualIndex, OWL.sameAs, OWL.sameAs)

    return mappings
