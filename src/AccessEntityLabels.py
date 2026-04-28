"""
CLASS TO GET ENTITY LABELS FOR ONTOLOGY.
"""
from owlready2 import *
from rdflib import Graph, URIRef
from rdflib.namespace import RDF, OWL, RDFS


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