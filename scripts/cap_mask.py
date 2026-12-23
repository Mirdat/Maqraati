"""Finds words that were probably misheard in the explanations: every word is hidden once and a language model says which words fit there; when the heard word does not fit and a similar sounding one does, the place is printed.
cap_mask.py <surah or surah:a-b,...>"""
import json, os, re, sys, time
import numpy as np, torch, pronouncing, jellyfish
from transformers import AutoTokenizer, AutoModelForMaskedLM
N = "FacebookAI/roberta-large"; torch.set_num_threads(os.cpu_count()); tk = AutoTokenizer.from_pretrained(N); m = AutoModelForMaskedLM.from_pretrained(N).eval()
m = torch.ao.quantization.quantize_dynamic(m, {torch.nn.Linear}, dtype=torch.qint8)
CAP = os.environ.get("CAP") or "data/cap/mukhtasar_en/"; core = lambda w: re.sub(r"[^a-z']", "", w.lower().replace("’", "'")).strip("'")
VOC = {}                                       # the words the model can name in one piece
for t, i in tk.get_vocab().items():
    if t.startswith("Ġ") and re.fullmatch(r"[A-Za-z']+", t[1:]): VOC.setdefault(core(t[1:]), []).append(i)
ID = {i: w for w, L in VOC.items() for i in L}
_p = {}
def ph(w):
    if w not in _p:
        q = pronouncing.phones_for_word(w); _p[w] = [re.sub(r"\d", "", x) for x in q[0].split()] if q else list(jellyfish.metaphone(w))
    return _p[w]
V = set("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split()); NEAR = [set("B P".split()), set("D T TH DH".split()), set("G K".split()), set("Z S SH ZH CH JH".split()), set("F V TH".split()), set("M N NG".split()), set("L R ER W".split())]
def cost(a, b):
    if a == b: return 0
    if a in V and b in V: return .45
    return .5 if any(a in s and b in s for s in NEAR) else 1
def alike(a, b):
    x, y = ph(a), ph(b); n, k = len(x), len(y)
    if not n or not k: return 0
    D = np.zeros((n + 1, k + 1)); D[:, 0] = np.arange(n + 1) * .8; D[0] = np.arange(k + 1) * .8
    for i in range(n):
        for j in range(k): D[i + 1, j + 1] = min(D[i, j] + cost(x[i], y[j]), D[i, j + 1] + (.6 if x[i] in V or x[i] == "R" else .9), D[i + 1, j] + (.6 if y[j] in V or y[j] == "R" else .9))
    return 1 - D[n, k] / max(n, k)
stem = lambda w: re.sub(r"(ing|ed|es|s|ly|d|'s)$", "", w)
MASK, BOS, EOS, PAD = tk.mask_token_id, tk.bos_token_id, tk.eos_token_id, tk.pad_token_id
@torch.inference_mode()
def run(batch):
    L = max(len(x) for x, _ in batch); I = torch.full((len(batch), L), PAD); A = torch.zeros((len(batch), L), dtype=torch.long)
    for r, (x, _) in enumerate(batch): I[r, :len(x)] = torch.tensor(x); A[r, :len(x)] = 1
    h = m.roberta(input_ids=I, attention_mask=A).last_hidden_state; h = h[torch.arange(len(batch)), torch.tensor([p for _, p in batch])]; return torch.softmax(m.lm_head(h), -1)
n = 0; t0 = time.time(); hits = 0
for spec in sys.argv[1].split(","):
    s = spec.split(":")[0]; C = json.load(open(f"{CAP}{s}.json")); lo, hi = map(int, spec.split(":")[1].split("-")) if ":" in spec else (1, 999)
    for a in sorted(map(int, C["a"])):
        W = [C["w"][k] for k in C["a"][str(a)][1]]
        if not lo <= a <= hi or not W: continue
        T = [tk.encode((" " if i else "") + w, add_special_tokens=False) for i, w in enumerate(W)]; todo = []
        for i, w in enumerate(W):
            c = core(w)
            if len(c) < 3 or not re.search(r"[A-Za-z]", w): continue
            pre, post = re.match(r"[^A-Za-z]*", w)[0], re.search(r"[^A-Za-z]*$", w)[0]; L, R = i, i + 1; k = 0
            while k < 90 and (L > 0 or R < len(W)):
                if L > 0 and (i - L <= R - i or R >= len(W)): L -= 1; k += len(T[L])
                elif R < len(W): k += len(T[R]); R += 1
                else: break
            x = [BOS] + [q for v in T[L:i] for q in v] + (tk.encode(" " + pre, add_special_tokens=False) if pre else []); p = len(x)
            x += [MASK] + (tk.encode(post, add_special_tokens=False) if post else []) + [q for v in T[i + 1:R] for q in v] + [EOS]; todo.append((i, c, x, p))
        for b in range(0, len(todo), 24):
            B = todo[b:b + 24]; P = run([(x, p) for _, _, x, p in B]); n += len(B)
            top = P.topk(60, -1)
            for r, (i, c, x, p) in enumerate(B):
                own = float(sum(P[r, j] for j in VOC.get(c, []))); known = c in VOC; best = None
                for v, j in zip(top.values[r].tolist(), top.indices[r].tolist()):
                    w2 = ID.get(j)
                    if not w2 or w2 == c or len(w2) < 2 or v < .004: continue
                    if own * 12 > v: break
                    q = alike(c, w2)
                    if q >= (.5 if v > .3 else .6) and not (stem(w2) == stem(c) and own * 60 > v): best = (w2, v, q); break
                if best: hits += 1; print(f"MASK {s}:{a} {i} | {' '.join(W[max(0, i - 5):i])} [{W[i]} => {best[0]} {best[1]:.2f}/{own:.5f}{'' if known else '?'} {best[2]:.2f}] {' '.join(W[i + 1:i + 4])}")
        sys.stdout.flush()
print(n, "words,", hits, "places,", round(time.time() - t0), "s")
