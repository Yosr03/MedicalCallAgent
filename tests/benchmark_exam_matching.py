
import statistics
import time

from src.exam_matching.decision import decide_match

PHRASES = [
    "Je veux une IRM du genou droit",
    "Je souhaite une radiographie du genou gauche",
    "Je voudrais un scanner thoracique",
    "Je veux une échographie de la thyroïde",
    "Je souhaite une mammographie bilatérale",
    "Je ne veux pas une IRM du genou droit",
]

ITERATIONS = 100

# Mesure du premier appel
start = time.perf_counter()
decide_match(PHRASES[0])
cold_ms = (time.perf_counter() - start) * 1000

# Préchauffage
for phrase in PHRASES:
    decide_match(phrase)

# Mesure des appels suivants
times = []

for _ in range(ITERATIONS):
    for phrase in PHRASES:
        start = time.perf_counter()
        decide_match(phrase)
        elapsed = (time.perf_counter() - start) * 1000
        times.append(elapsed)

times.sort()

def percentile(values, p):
    index = (len(values) - 1) * p / 100
    lower = int(index)
    upper = min(lower + 1, len(values) - 1)
    fraction = index - lower

    return (
        values[lower] * (1 - fraction)
        + values[upper] * fraction
    )

print("\n===== BENCHMARK EXAM MATCHING =====")
print(f"Nombre d'appels mesurés : {len(times)}")
print(f"Premier appel : {cold_ms:.3f} ms")
print(f"Moyenne : {statistics.mean(times):.3f} ms")
print(f"P50 : {percentile(times, 50):.3f} ms")
print(f"P95 : {percentile(times, 95):.3f} ms")
print(f"Maximum : {max(times):.3f} ms")
