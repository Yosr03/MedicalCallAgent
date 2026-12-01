import inspect
from src.exam_matching import matcher

print("\n=== DETECTION DES REGIONS ===")
print(inspect.getsource(matcher.detect_region))

print("\n=== DETECTION DES MODALITES ===")
print(inspect.getsource(matcher.detect_modality))

print("\n=== RECONNAISSANCE DES EXAMENS ===")
print(inspect.getsource(matcher.recognize_exam))

print("\n=== CORRESPONDANCE EXPLICITE ===")
print(inspect.getsource(matcher.find_explicit_exam_in_phrase))

print("\n=== NORMALISATION ===")
print(inspect.getsource(matcher.normalize))
