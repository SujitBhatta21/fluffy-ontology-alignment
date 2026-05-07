# Effect: Higher recall, lower precision
def combinedUnionMatcher(mapping1, mapping2):
    return set(mapping1) | set(mapping2)


# Effect: Higher precision, lower recall
def combinedIntersectionMatcher(mapping1, mapping2):
    return set(mapping1) & set(mapping2)
