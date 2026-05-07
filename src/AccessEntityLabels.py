"""
CLASS TO GET ENTITY LABELS FOR ONTOLOGY.
"""
from owlready2 import *
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, OWL, RDFS, SKOS


class OntologyAccessor:
    def __init__(self, onto):
        self.onto = onto

    def getClasses(self):
        return self.onto.classes()

    def getDataProperties(self):
        return self.onto.data_properties()

    def getObjectProperties(self):
        return self.onto.object_properties()

    def getIndividuals(self):
        return self.onto.individuals()

    def getRDFSLabelsForEntity(self, entity):
        # In Source onto: label = [locstr('Ort', 'de'), locstr('Place', 'en')] only keeping 'en' lang label.
        label = entity.label
        if len(label) > 0:
            extract_en = [str(l) for l in label if hasattr(l, 'lang') and l.lang=='en']
            return extract_en if extract_en else [str(label[0])]
        else:
            return [entity.name]

# ============================================================================= #

class SKOSEntityWrapper:
    """Minimal entity wrapper for SKOS concepts i.e. compatible with matcher interface."""
    def __init__(self, uri, labels):
        self.iri = str(uri)
        self.name = str(uri).split('/')[-1].split('#')[-1]
        self.labels = labels  # list of rdflib Literal objects


class SKOSAccessor:
    """
    Accessor for SKOS thesauri (e.g. digital-humanities) where entities are
    skos:Concept instances with skos:prefLabel, not owl:NamedIndividual with rdfs:label.
    Treats all skos:Concept instances as individuals so matchers emit owl:sameAs.
    """
    def __init__(self, graph_path):
        self.g = Graph()
        self.g.parse(graph_path)
        self.entityConcepts = None

    def loadEntityConcepts(self):
        if self.entityConcepts is None:
            self.entityConcepts = []
            for uri in self.g.subjects(RDF.type, SKOS.Concept):
                labels = (
                    list(self.g.objects(uri, SKOS.prefLabel)) or
                    list(self.g.objects(uri, RDFS.label))
                )
                self.entityConcepts.append(SKOSEntityWrapper(uri, labels))
        return self.entityConcepts

    def getClasses(self):
        return []

    def getDataProperties(self):
        return []

    def getObjectProperties(self):
        return []

    def getIndividuals(self):
        return self.loadEntityConcepts()

    def getRDFSLabelsForEntity(self, entity):
        labels = entity.labels
        if labels:
            en = [str(l) for l in labels if getattr(l, 'language', None) == 'en']
            return en if en else [str(labels[0])]
        return [entity.name]
