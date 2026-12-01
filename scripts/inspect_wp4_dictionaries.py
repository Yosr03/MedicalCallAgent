from src.exam_matching import matcher

print("\n=== MODALITES ===")
for name, keywords in matcher.MODALITIES.items():
    print(name, ":", keywords)

print("\n=== REGIONS ===")
for name, keywords in matcher.REGIONS.items():
    print(name, ":", keywords)

print("\n=== REGIONS IMPLICITES ===")
for name, region in matcher.IMPLICIT_REGIONS.items():
    print(name, ":", region)

print("\n=== LATERALITES ===")
for name, keywords in matcher.LATERALITIES.items():
    print(name, ":", keywords)
