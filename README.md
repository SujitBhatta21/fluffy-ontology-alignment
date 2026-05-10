# Fluffy Alignment System

**IN3067/INM713 - Web Semantics and Knowledge Graphs, Coursework Part 2**

|                   |              |
| ----------------- | ------------ |
| **System Name**   | Fluffy       |
| **Author**     | Sujit Bhatta |
| **Student ID** | 230016132    |

---

## Table of Contents

1. [System Overview](#system-overview)
2. [Repository Structure](#repository-structure)
3. [Setup & How to Run](#setup--how-to-run)
4. [OA1 - Implemented Techniques](#oa1---implemented-techniques)
5. [OA2 - Alignment of CW1 Ontologies](#oa2---alignment-of-cw1-ontologies)
6. [OA3 - Cross-Ontology SPARQL Query](#oa3---cross-ontology-sparql-query)
7. [OA4 - OAEI Evaluation Results](#oa4---oaei-evaluation-results)
8. [AI Usage Summary](#ai-usage-summary)
9. [Reuse Summary and Further Improvements](#reuse-summary-and-further-improvements)

---

## System Overview

Fluffy is an ontology alignment system that combines **lexical** and **embedding-based** matching to produce alignments in Turtle (`.ttl`) format. It supports all five OAEI alignment predicates (`owl:equivalentClass`, `rdfs:subClassOf`, `owl:equivalentProperty`, `rdfs:subPropertyOf`, `owl:sameAs`) and includes scalable variants of each matcher to handle large ontologies within a configurable time limit.

---

## Repository Structure

```
├── src/
│   ├── matchers/
│   │   ├── lexicalMatcher.py       # Lexical matcher (basic + scaled)
│   │   ├── embeddingMatcher.py     # Embedding matcher (basic + scaled)
|   |   └── combinedMatcher.py
│   ├── AccessEntityLabels.py       # Ontology accessor utility
│   ├── CompareWithReference.py     # Precision/Recall/F-score evaluator
│   ├── FluffyTimeOperation.py      # Timeout wrapper for long-running tasks
│   ├── isub.py                     # Substring similarity implementation
│   ├── ProjectFluffySingle.ipynb   # Main single-pair alignment notebook
│   └── ProjectFluffyBatch.ipynb    # Batch evaluation notebook (OA4)
├── alignments/
│   ├── oa2/                        # OA2 alignment output
│   ├── oa3/                        # OA3 SPARQL query results (CSV)
│   └── oa4/
│       ├── lexical/                # Lexical-only alignments per track
│       ├── embedding/              # Embedding-only alignments per track
│       ├── combined/               # Combined alignments per track
│       ├── evaluation_results_lexical.csv
│       ├── evaluation_results_embedding.csv
│       └── evaluation_results_combined.csv
├── sparql/
│   └── oa3_query.sparql            # SPARQL query for OA3 (copy from oa3_local_query_runner.py)
├── OAEI-INM713-IN3067/             # Reference alignments (not included in repo file is too large)
├── data/                           # CW1 ontology and web.pokemon ontology
└── requirements.txt
```

---

## Setup & How to Run

### Prerequisites

Make sure to use python=3.11 or python=3.10 if using conda for creating virtual env.
```bash
conda create --name <your_env_name> python=3.11 ipykernel
```
Then
```bash
pip install -r requirements.txt
```

### Dataset

The OAEI dataset (~300 MB) is not tracked in this repository due to GitHub file-size limits. Download it from the Moodle page and place it at the project root as `OAEI-INM713-IN3067/`, preserving the original folder structure.

### Running a single alignment pair

Open `src/ProjectFluffySingle.ipynb` and set the `urionto` paths for `onto1` and `onto2` in the loading cell, then run all cells. The notebook will:

1. Load both ontologies via `OntologyAccessor`
2. Run `lexicalMatcherScaled` with the configured threshold
3. Run `embeddingMatcherScaled` (subject to a 2-hour timeout)
4. Merge mappings and deduplicate
5. Save the alignment as a `.ttl` file

### Running batch evaluation (OA4)

Open `src/ProjectFluffyBatch.ipynb` and set `DATASET_ROOT` and `OUTPUT_ROOT` at the top, then run all cells. Results are saved to `alignments/oa4/` and summary CSVs are written automatically for all three matchers (lexical, embedding and combined).

---

## OA1 - Implemented Techniques

The system implements three matching approaches that map to the four OA1 sub-criteria:

| Sub-criterion             | Implementation                             |
| ------------------------- | ------------------------------------------ |
| One basic technique (10%) | Lexical matching via ISUB                  |
| Combine techniques (10%)  | Union of lexical + SBERT embedding outputs |
| Scalability (10%)         | `Scaled` variants of both matchers         |
| Advanced technique (30%)  | Sentence-BERT embeddings                   |

### 1. Basic Technique - Lexical Matching (`lexicalMatcher.py`)

The lexical matcher uses the **ISUB substring similarity** metric to compare RDFS labels between ontology entities. For each entity pair, all label combinations are scored; a mapping is emitted as `equivalentClass`/`equivalentProperty` when the score meets the threshold, or as `subClassOf`/`subPropertyOf` at a relaxed sub-threshold (default: `threshold - 0.1`). Prior to scaling anatomy alignment for mouse and human took more than 30m after scaling ~5mins.

### 2. Advanced Technique - Sentence-BERT Embedding Matching (`embeddingMatcher.py`)

The embedding matcher encodes RDFS labels using **Sentence-BERT** (`all-MiniLM-L6-v2`) and computes cosine similarity between the resulting dense vectors. Unlike lexical matching, this captures semantic similarity - two labels can be dissimilar character-by-character yet score highly if they are paraphrases or synonyms (e.g. _"hasAttendee"_ vs _"participatedBy"_). Pairs above the threshold are emitted as equivalent mappings; pairs in a relaxed band below are emitted as sub-class/sub-property mappings.

`all-MiniLM-L6-v2` was chosen for its balance of speed and accuracy: it is a distilled BERT model fine-tuned on over 1 billion sentence pairs for semantic textual similarity, making it well-suited to label comparison without requiring any domain-specific retraining (like bio-ml).

> **Citation:** Reimers & Gurevych, <i>Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks</i>; EMNLP, 2019. https://arxiv.org/abs/1908.10084

### 3. Combining Techniques

Both matchers run independently on the same ontology pair. Their outputs are **merged with set union and deduplicated** (same subject–predicate–object triple from both is kept once) to form the final combined alignment. This means a mapping is included if either matcher finds it, improving recall over either technique alone.

### 4. Scalability

Each matcher has a `Scaled` variant to avoid O(n×m) comparison on large ontologies:

> Note: Token based hashing was introduced by AI to me during lab 5 turotial as a scaling approach. Made simple impl not fully fleshed out. Used that as template for my impl.

- **`lexicalMatcherScaled`**: Builds an inverted token index over onto2 labels; for each onto1 entity only candidates sharing at least one token are scored with ISUB. Controlled by `max_per_token` to skip high-frequency stop-token entries (initially set to sys.maxsize later changed to 50 because sys.maxsize was not an improvement but same as unscaled version).
- **`embeddingMatcherScaled`**: Uses `sentence_transformers.util.semantic_search` (FAISS-backed approximate nearest-neighbour search) to retrieve only the top-k most similar onto2 entities per onto1 entity, replacing the full similarity matrix.

A configurable **2-hour timeout** (`FluffyTimeOperation.py`) is applied to each matcher call; if exceeded, an empty list is returned and the timeout is recorded in the results CSV.

---

## OA2 - Alignment of CW1 Ontologies

**Ontologies aligned:**

- Source (`Onto1`): `/data/cw1.pokemon.rdf`
- Target (`Onto2`): `/data/web.pokemon.owl` [Externally Sourced: ]

**Output file:** `alignments/oa2/fluffy-oa2-pokemon.ttl`

### Discussion / Evaluation

**What each ontology models.**
`cw1.pokemon.rdf` is the custom ontology created in CW Part 1. It models the Pokémon domain at the schema level, defining classes such as `Pokemon`, `Ability`, `Generation`, `PokémonForm`, `PokémonType`, and `PokémonPhysicalProfile`, along with object properties such as `evolvesFrom`, `hasAbility`, `hasPrimaryType`, `hasSecondaryType`, and `hasForm`. A small set of named individuals represents specific Pokémon (e.g. `Mewto`) and elemental types (e.g. `Electric`, `Fire`, `Normal`). `web.pokemon.owl` is an external ontology from the PokémonKG project, a structured knowledge graph of the Pokémon franchise. It defines a richer class hierarchy (`Pokémon`, `Generation`, `Ability`, `PokéType_*`, `Pokédex`, etc.) with corresponding properties (`hasType`, `evolvesFrom`, `evolvesTo`, `mayHaveAbility`, etc.).

**Expected overlaps.**
Both ontologies share the same closed domain, so overlap was expected for core concepts: `Ability`, `Generation`, elemental type individuals, evolution properties, and the central `Pokémon` class.

**Produced mappings (23 triples, 14 CW1 entities).**
The system produced 23 triples. The clearly correct mappings are:

**Cause of errors**: Many CW1 class names contain the substring "Pokémon" (e.g. `PokémonType`, `PokémonForm`, `PokémonPhysicalProfile`). Both the ISUB lexical matcher and the Sentence-BERT embedding matcher score these labels as highly similar to `poke:Pokémon`, which is the most prominent class in web.pokemon.owl. The matcher cannot distinguish between "a class that is about Pokémon" and "a class that _is_ Pokémon". Manual review of the 23 triples suggests roughly 13–14 are semantically correct (~57% estimated precision).

---

## OA3 - Cross-Ontology SPARQL Query

The query was executed over a single merged graph containing:

1. `data/cw1.pokemon.rdf` — CW1 source ontology
2. `data/web.pokemon.owl` — external target ontology
3. `alignments/oa2/fluffy-oa2-pokemon.ttl` — computed alignment

OWL-RL reasoning (`owlrl.DeductiveClosure`) was applied after loading all three files so that `owl:equivalentClass` and `owl:sameAs` links from the alignment are expanded into new type assertions, making cross-ontology traversal possible.

**Query** (`sparql/oa3_query.sparql`):

```sparql
PREFIX sb:   <http://www.city.ac.uk/inm713-in3067/2026/sujit_bhatta/>
PREFIX poke: <https://pokemonkg.org/ontology#>

SELECT DISTINCT ?pokemon ?pokeClass WHERE {
    ?pokemon rdf:type sb:AlternateForm .
    ?pokemon rdf:type ?pokeClass .
    FILTER(STRSTARTS(STR(?pokeClass), "https://pokemonkg.org/"))
}
ORDER BY ?pokemon
```

**What it asks:** Find every individual in the merged graph that is typed as `sb:AlternateForm` (CW1 vocabulary, pattern 1) and also typed as any web.pokemon class (pattern 2). The second typing is only reachable after reasoning expands `sb:AlternateForm ⊆ sb:Pokèmon ≡ poke:Pokémon`.

**Query results are in**: `alignments/oa3/query_results.csv`

**_Expected Result_**:
Alolan_Meowth, Galarian_Mewoth, MegaCharizardX and MegaCharizardY (all `AlternateForm` individual in the CW1 ontology) are classified under two web.pokemon classes after reasoning. `poke:Pokémon` is the expected result via the equivalentClass chain. `poke:Pokédex` appears because the alignment also produced `sb:Pokemon rdfs:subClassOf poke:Pokédex`.

---

## OA4 - OAEI Evaluation Results

All alignments were computed using the **combined** (lexical + embedding) system unless stated otherwise. Separate results for lexical-only and embedding-only are in `evaluation_results_lexical.csv` and `evaluation_results_embedding.csv` respectively.

### Summary - Combined System

> **NOTE**: All below data is obtained from `evaluation_results_combined.csv` file which is the final evaluation

#### Anatomy (1 task)

| Pair        | Precision | Recall | F-score | Time (s) | Mappings |
| ----------- | --------- | ------ | ------- | -------- | -------- |
| human-mouse | 0.166     | 0.851  | 0.278   | 4.53     | 7,762    |

#### Circular Economy (2 tasks)

| Pair         | Precision | Recall | F-score | Time (s) | Mappings |
| ------------ | --------- | ------ | ------- | -------- | -------- |
| CEON-BiOnto  | 0.191     | 0.897  | 0.315   | 1.12     | 136      |
| CEON-MATONTO | 0.056     | 0.938  | 0.106   | 1.46     | 266      |

#### Conference (21 tasks)

| Pair              | Precision | Recall | F-score | Time (s) | Mappings |
| ----------------- | --------- | ------ | ------- | -------- | -------- |
| cmt-confOf        | 0.400     | 0.250  | 0.308   | 0.30     | 10       |
| cmt-conference    | 0.167     | 0.200  | 0.182   | 0.21     | 18       |
| cmt-edas          | 0.286     | 0.615  | 0.390   | 0.27     | 28       |
| cmt-ekaw          | 0.263     | 0.455  | 0.333   | 0.31     | 19       |
| cmt-iasted        | 0.267     | 1.000  | 0.421   | 0.23     | 15       |
| cmt-sigkdd        | 0.389     | 0.583  | 0.467   | 0.31     | 18       |
| confOf-edas       | 0.357     | 0.526  | 0.426   | 0.24     | 28       |
| confOf-ekaw       | 0.481     | 0.650  | 0.553   | 0.15     | 27       |
| confOf-iasted     | 0.385     | 0.556  | 0.455   | 0.26     | 13       |
| confOf-sigkdd     | 0.667     | 0.571  | 0.615   | 0.18     | 6        |
| conference-confOf | 0.500     | 0.533  | 0.516   | 0.29     | 16       |
| conference-edas   | 0.320     | 0.471  | 0.381   | 0.22     | 25       |
| conference-ekaw   | 0.177     | 0.440  | 0.253   | 0.24     | 62       |
| conference-iasted | 0.098     | 0.286  | 0.146   | 0.23     | 41       |
| conference-sigkdd | 0.258     | 0.533  | 0.348   | 0.23     | 31       |
| edas-ekaw         | 0.222     | 0.348  | 0.271   | 0.23     | 36       |
| edas-iasted       | 0.214     | 0.316  | 0.255   | 0.29     | 28       |
| edas-sigkdd       | 0.389     | 0.467  | 0.424   | 0.22     | 18       |
| ekaw-iasted       | 0.130     | 0.700  | 0.219   | 0.28     | 54       |
| ekaw-sigkdd       | 0.292     | 0.636  | 0.400   | 0.17     | 24       |
| iasted-sigkdd     | 0.239     | 0.733  | 0.361   | 0.20     | 46       |

#### Digital Humanities (8 tasks)

| Pair                  | Precision | Recall | F-score | Time (s) | Mappings |
| --------------------- | --------- | ------ | ------- | -------- | -------- |
| defc-pactols          | 0.292     | 0.700  | 0.412   | 3.70     | 24       |
| dha-unesco            | 0.346     | 0.900  | 0.500   | 1.61     | 26       |
| idai-pactols          | 0.000     | 0.000  | 0.000   | 0.82     | 0        |
| idai-parthenos        | 0.240     | 0.346  | 0.284   | 1.45     | 75       |
| ironagedanube-pactols | 0.286     | 0.800  | 0.421   | 0.73     | 14       |
| oeai-parthenos        | 0.114     | 0.745  | 0.198   | 0.97     | 307      |
| pactols-parthenos     | 0.000     | 0.000  | 0.000   | 0.43     | 0        |
| tadirah-unesco        | 0.298     | 0.933  | 0.452   | 0.42     | 47       |

#### Bio-ML (5 tasks)

| Pair                        | Precision | Recall | F-score | Time (s) | Mappings |
| --------------------------- | --------- | ------ | ------- | -------- | -------- |
| ncit-doid                   | 0.066     | 0.881  | 0.123   | 97.53    | 62,336   |
| omim-ordo                   | 0.065     | 0.660  | 0.118   | 181.30   | 37,857   |
| snomed.body-fma.body        | 0.023     | 0.682  | 0.045   | 409.08   | 212,405  |
| snomed.neoplas-ncit.neoplas | 0.031     | 0.782  | 0.060   | 278.99   | 96,207   |
| snomed.pharm-ncit.pharm     | 0.134     | 0.756  | 0.227   | 1,039.65 | 32,794   |

#### Knowledge Graph (5 tasks)

| Pair                           | Precision | Recall | F-score | Time (s) | Mappings |
| ------------------------------ | --------- | ------ | ------- | -------- | -------- |
| marvelcinematicuniverse-marvel | 0.080     | 0.001  | 0.002   | 8.49     | 25       |
| memoryalpha-memorybeta         | 0.081     | 0.001  | 0.001   | 3.10     | 62       |
| memoryalpha-stexpanded         | 0.110     | 0.005  | 0.010   | 5.31     | 82       |
| starwars-swg                   | 0.179     | 0.005  | 0.009   | 8.69     | 28       |
| starwars-swtor                 | 0.342     | 0.010  | 0.019   | 1.49     | 41       |

### Discussion

**Conference (avg. F ~ 0.37).**
Conference is the strongest track for Fluffy. All ontologies are in English, are from the same narrow domain (academic conference organisation), and use clear, readable RDFS labels. ISUB captures exact and near-exact label (i.e. low threshold) matches well, and Sentence-BERT adds coverage for paraphrases. Precision is moderate (0.10–0.67) because the combined matcher union strategy used which keeps any match from either matcher, which inflates the mapping count and reduces precision. Recall is generally stronger (0.20–1.00), reflecting that the shared vocabulary is mostly surfaced.

**Digital Humanities (mixed results).**
Initially all Digital Humanities pairs returned F = 0.0 because the source ontologies use SKOS concept schemes with `skos:prefLabel` annotations rather than `rdfs:label`. The original `OntologyAccessor` only reads `rdfs:label`, so all entities appeared label-less and no pairs were scored. The fix was to add a parallel `SKOSAccessor` in `AccessEntityLabels.py` that detects SKOS graphs and reads `skos:prefLabel` instead. After the fix, most pairs produce reasonable results (F = 0.20–0.50). Two pairs still return zero mappings: inspecting the ontologies reveals their entity labels are in French and other non-English languages, while the current matchers are not language-aware, so no threshold-crossing pairs are found. {Limitation of the model}

**Anatomy (F = 0.278, Recall = 0.851).**
Anatomy is a medium-size task (mouse vs human anatomy). The high recall shows the matcher successfully finds most true correspondences between the two largely English, RDFS-annotated anatomy ontologies. Precision is low (0.17) for the same reason as Conference: the union matcher generates 7,762 mappings, many of which are false positives caused by anatomical terms that share substrings or embedding without being semantically equivalent.

**Bio-ML (high recall, very low precision).**
Bio-ML is the most challenging track. All five tasks involve large biomedical ontologies (32K–212K mappings generated) where entity labels are frequently generic or heavily abbreviated (e.g. SNOMED codes, disease names). The combined matcher achieves high recall (0.66–0.88) because most reference correspondences share at least one label fragment or embedding neighbourhood with their counterpart. However, precision collapses to 0.02–0.13 because the same biomedical vocabulary appears across thousands of unrelated concepts, causing the matcher to give an enormous number of false positives. Computation times range from 97 s (`ncit-doid`) to 1,040 s (`snomed.pharm-ncit.pharm`, ~17 min) — all completed well within the 2-hour limit, demonstrating the scalability of the FAISS-backed embedding matcher(using semantic_search) and the token-indexed lexical matcher.

**Knowledge Graph (near-zero recall).**
All five KG tasks produce near-zero recall despite moderate precision. The KG ontologies contain mostly entity URIs with no attached `rdfs:label` or `skos:prefLabel`. Fluffy is entirely label-driven: without labels there are no candidates to compare, so the system produces only a handful of mappings (25–82) out of millions of entity pairs. Hence, the computation time for this folder was significantly lower than bio-ml despite being having largest ontologies.

**Overall.**
Fluffy performs best on small, English, RDFS-annotated ontologies. It degrades predictably on multilingual or SKOS-based ontologies (Digital Humanities before the fix), very large ontologies where label overlap is too broad (Bio-ML precision), and ontologies with no labels at all (Knowledge Graph). All tasks completed within the 2-hour limit; the heaviest was `snomed.pharm-ncit.pharm` at ~17 minutes.

---

## AI Usage Summary

The following AI tools were used during this project:

**Google Gemini** was used for following:

- Getting suggestion on what to use for the timeout wrapper(`FluffyTimeOperation.py`) logic either ThreadPoolExecutor or ProcessPoolExecutor. Finalised using ThreadPool because it was adequate for this project scale and didn't require `if __name__=="__main__"` like ProcessPool which is not possible in a .ipynb file.
- Helping draft and structure this README (mainly for project hierarchy boilerplate and learning readme syntax)

All algorithmic design decisions: the choice of ISUB for lexical matching, Sentence-BERT model selection, the union-based combination strategy, the token-index scalability approach, and the SPARQL query design - were made independently. All code was written, tested, and understood by the author; AI suggestions were reviewed and adapted rather than used verbatim.

---

## Reuse Summary and Further Improvements

REUSED

1. ISUB Lexical Similarity and compareWithReference code was obtained from Lab tutorial 5.
2. Boilerplate saving ttl files, loading ontologies, parsing SPARKSQL queries were obtained from lab tutorials.

FUTURE IMPROVEMENTS

1. Add custom models for different folder classes. For example have a biology specific model for bio-ml or multi language model for digital-humanities.
2. Add an advanced combining technique.
