"""
Precision and Recall code sourced from Lab 5.
"""
from rdflib import Graph


def compareWithReference(reference_mappings_file, system_mappings_file, evalPrint=True):
    ref_mappings = Graph()
    ref_mappings.parse(reference_mappings_file, format="ttl")
    
    system_mappings = Graph()
    system_mappings.parse(system_mappings_file, format="ttl")
    
    
    #We calculate precision and recall via true positives, false positives and false negatives
    #https://en.wikipedia.org/wiki/Precision_and_recall        
    tp=0
    fp=0
    fn=0
    
    #for t in system_mappings:
    for s, p, o in system_mappings:
        #if t in ref_mappings:
        if (s, p, o) in ref_mappings or (o, p, s) in ref_mappings:  #IN case mapping/triple has been reversed
            tp+=1
        else:
            fp+=1

    
    #for t in ref_mappings:
    for s, p, o in ref_mappings:
        #if not t in system_mappings:
        if (s, p, o) not in system_mappings and (o, p, s) not in system_mappings:
            fn+=1
            
            
    precision = tp/(tp+fp) if (tp+fp) > 0 else 0
    recall = tp/(tp+fn) if (tp+fn) > 0 else 0
    f_score = (2*precision*recall)/(precision+recall) if (precision+recall) > 0 else 0

    if evalPrint:
        print("Comparing '" + system_mappings_file + "' with '" + reference_mappings_file)
        print("\tPrecision: " + str(precision))
        print("\tRecall: " + str(recall))
        print("\tF-Score: " + str(f_score))

    return precision, recall, f_score
