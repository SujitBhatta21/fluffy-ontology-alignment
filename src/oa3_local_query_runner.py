"""
OA3 - Cross-ontology SPARQL query runner.

Loads both CW1 ontologies and the computed alignment into a single rdflib
graph, applies OWL-RL reasoning, then queries and saves results.

Run from the project root:
    python src/oa3_query_runner.py


Boilerplate Sourced From: Lab 8 (@author: ejimenez-ruiz)
Refactored based on system requirement (@author: SujitBhatta21)
"""

import os
from rdflib import Graph
from rdflib.util import guess_format
import owlrl


def queryLocalGraph():

    g = Graph()
    g.parse("./data/cw1.pokemon.rdf", format=guess_format("./data/cw1.pokemon.rdf"))

    print("Loaded '%s' triples from cw1.pokemon.rdf." % str(len(g)))

    # Quick check - list CW1 Pokemon individuals before reasoning
    print("\nCW1 Pokemon individuals:")
    qres = g.query("""
        PREFIX sb: <http://www.city.ac.uk/inm713-in3067/2026/sujit_bhatta/>
        SELECT ?pokemon WHERE {
            ?pokemon rdf:type sb:Pokèmon .
        }
        LIMIT 5
    """)
    for row in qres:
        print("  %s" % str(row.pokemon))

    # Load web.pokemon.owl and the alignment, then reason
    performReasoning(g, "./data/web.pokemon.owl")
    performReasoning(g, "./alignments/oa2/fluffy-oa2-pokemon.ttl")

    performSPARQLQuery(g, "./alignments/oa3/query_results.csv")


def performReasoning(g, ontology_file):

    print("\nLoading: %s" % ontology_file)
    g.parse(ontology_file, format=guess_format(ontology_file))
    print("Triples including new file: '%s'." % str(len(g)))

    print("Performing OWL 2 RL reasoning...")
    owlrl.DeductiveClosure(
        owlrl.OWLRL_Semantics,
        axiomatic_triples=False,
        datatype_axioms=False
    ).expand(g)
    print("Triples after reasoning: '%s'." % str(len(g)))


def performSPARQLQuery(g, file_query_out):

    # Cross-ontology query: after reasoning, owl:equivalentClass from the alignment
    # expands type assertions so CW1 individuals also appear under web.pokemon classes.
    # Pattern 1 uses sb: (CW1) vocabulary; Pattern 2 uses poke: (web.pokemon) vocabulary.
    print("\nQuerying for CW1 individuals classified under web.pokemon classes (via alignment).")


    print("\nQuerying CW1 Pokemon classified as AlternateForm, and their equivalent class after reasoning.")

    """
    EXPECTED INDIVIDUALS:
        Alolan_Mewoth, Galarian_Meowth, MegaCharizardX, MegaCharizardY 
    """

    qres = g.query("""
        PREFIX sb:   <http://www.city.ac.uk/inm713-in3067/2026/sujit_bhatta/>
        PREFIX poke: <https://pokemonkg.org/ontology#>

        SELECT DISTINCT ?pokemon ?pokeClass WHERE {
            ?pokemon rdf:type sb:AlternateForm .
            ?pokemon rdf:type ?pokeClass .
            FILTER(STRSTARTS(STR(?pokeClass), "https://pokemonkg.org/"))
        }
        ORDER BY ?pokemon
    """)

    rows = list(qres)
    print("%s result(s) found." % str(len(rows)))
    print("Saving results to '%s'." % file_query_out)

    os.makedirs(os.path.dirname(file_query_out), exist_ok=True)
    with open(file_query_out, "w+") as f_out:
        f_out.write('"pokemon","pokeClass"\n')
        for row in rows:
            line_str = '"%s","%s"\n' % (row.pokemon, row.pokeClass)
            print(line_str.strip())
            f_out.write(line_str)


queryLocalGraph()
