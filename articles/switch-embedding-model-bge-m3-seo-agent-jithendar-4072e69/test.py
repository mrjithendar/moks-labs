import sys
import dataclasses
from dataclasses import dataclass

print("python", sys.version.split()[0])
failed = 0


def check(ok, text, seen=""):
    global failed
    if ok:
        print("ok", text)
    else:
        failed += 1
        print("NOT OK", text, "| seen:", seen)


# model_key is not shown in the article; this stub is the only addition (lower-cases the name, drops a :tag)
def model_key(name):
    return name.split(":")[0].lower()


# --- article code, copied as it stands ---
@dataclass(frozen=True)
class Calibration:
    ask_min_score: float
    cluster_join_cosine: float
    cluster_entity_cosine: float
    dedupe_semantic_cosine: float
    paragraph_cosine: float

BGE_SMALL = Calibration(ask_min_score=0.66, cluster_join_cosine=0.80, cluster_entity_cosine=0.66, dedupe_semantic_cosine=0.95, paragraph_cosine=0.93)
BGE_M3 = Calibration(ask_min_score=0.52, cluster_join_cosine=0.70, cluster_entity_cosine=0.52, dedupe_semantic_cosine=0.93, paragraph_cosine=0.92)

CALIBRATIONS = {
    "bge-small-en-v1.5": BGE_SMALL,
    "bge-m3": BGE_M3,
}

def calibration_for(name):
    return CALIBRATIONS.get(model_key(name), BGE_SMALL)


def _stale(v, dim):
    """A stored vector of another size than the current model's: another model made it."""
    return bool(dim) and bool(v) and len(v) != dim
# --- end of article code ---

# Calibration table versus the article's prose and tables
sm = calibration_for("bge-small-en-v1.5")
m3 = calibration_for("bge-m3")
check((sm.ask_min_score, sm.cluster_join_cosine, sm.cluster_entity_cosine, sm.dedupe_semantic_cosine, sm.paragraph_cosine) == (0.66, 0.80, 0.66, 0.95, 0.93), "bge-small row is 0.66 / 0.80 / 0.66 / 0.95 / 0.93", sm)
check((m3.ask_min_score, m3.cluster_join_cosine, m3.cluster_entity_cosine, m3.dedupe_semantic_cosine, m3.paragraph_cosine) == (0.52, 0.70, 0.52, 0.93, 0.92), "bge-m3 row is 0.52 / 0.70 / 0.52 / 0.93 / 0.92", m3)
check(calibration_for("some-unlisted-model") is BGE_SMALL, "a model that isn't listed keeps bge-small's numbers")
try:
    m3.ask_min_score = 0.1
    check(False, "Calibration is frozen", "assignment worked")
except dataclasses.FrozenInstanceError:
    check(True, "Calibration is frozen")

# Mapped values round to the 'In the table' column
for mapped, table in [(0.523, 0.52), (0.699, 0.70), (0.916, 0.92), (0.933, 0.93)]:
    check(round(mapped, 2) == table, f"mapped {mapped} appears as {table} in the table", round(mapped, 2))
check(m3.cluster_entity_cosine == round(0.523, 2) and m3.cluster_join_cosine == round(0.699, 2) and m3.paragraph_cosine == round(0.916, 2) and m3.dedupe_semantic_cosine == round(0.933, 2), "code's bge-m3 cutoffs equal the rounded mapped values")
check(m3.ask_min_score == 0.52, "interim Ask floor 0.52 equals the code's bge-m3 ask_min_score")
check(0.59 < sm.ask_min_score, "bge-small's measured floor 0.59 is below the 0.66 production pins")

# _stale
check(_stale([0.0] * 384, 1024) is True, "a 384-d stored vector is stale for a 1024-d model")
check(_stale([0.0] * 1024, 1024) is False, "a 1024-d vector is not stale for bge-m3")
check(_stale([], 1024) is False and _stale(None, 1024) is False, "an empty or missing vector is not stale")
check(_stale([0.0] * 384, 0) is False, "nothing is stale when the model has no dimension")

# Arithmetic stated in the article
check(189 * 188 // 2 == 17766, "189 items give all 17,766 pairs", 189 * 188 // 2)
sec = 40 / 0.7
check(50 <= sec <= 70, "40 chunks at 0.7 chunks/s take about a minute", round(sec, 1))
min_reindex = 2117 / 0.7 / 60
check(49 <= min_reindex <= 51, "2,117 chunks at 0.7 chunks/s take about 50 minutes", round(min_reindex, 1))
check(3 * 300 / 60 == 15, "three 300 s timeouts hold a reindex for 15 minutes")
check(round(400 / 1.0 / 60) == 7, "400 items at one a second take about seven minutes", 400 / 60)

# Benchmark table consistency
keyword = 0.885
hybrid = {"MiniLM": 0.921, "bge-small": 0.921, "bge-small-noinst": 0.924, "bge-base": 0.920, "bge-base-noinst": 0.920, "e5": 0.919, "e5-noprefix": 0.922, "bge-m3": 0.923}
gains = {k: round(v - keyword, 3) for k, v in hybrid.items()}
check(min(gains.values()) == 0.034 and max(gains.values()) == 0.039, "every setup adds 0.034 to 0.039 nDCG@10 over keyword in hybrid search", gains)
vec = {"MiniLM": 0.890, "bge-small": 0.896, "bge-small-noinst": 0.883, "bge-base": 0.915, "bge-base-noinst": 0.887, "e5": 0.902, "e5-noprefix": 0.911, "bge-m3": 0.927}
check(max(vec, key=vec.get) == "bge-m3", "bge-m3 is best in vector-only search at 0.927", vec)
ratio = 2734.1 / 911.9
check(2.9 <= ratio <= 3.1, "bge-m3 peaks at about three times bge-small's memory", round(ratio, 2))
check(round(53.7 / 6.0, 1) > 8 and 32.99 / 3.64 > 9, "bge-m3 is far slower per query and per chunk than bge-small")

print("failed:", failed)
sys.exit(1 if failed else 0)
