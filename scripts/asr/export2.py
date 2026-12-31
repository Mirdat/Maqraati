"""The listener of asr/: obadx/muaalem-fastconformer-base-v1 (Quran Muaalem License 1.1) as one ONNX file: features -> log-probabilities of its 44 sounds.
  python3 export2.py <folder with config.json and model.safetensors> out.onnx        (needs nemo_toolkit[asr] 2.4, torch 2.6)"""
import json, inspect, sys, numpy as np, torch, onnxruntime as ort
from safetensors.torch import load_file
from nemo.collections.asr.modules import ConformerEncoder
from nemo.core.classes.common import typecheck
typecheck.set_typecheck_enabled(False); D, OUT = sys.argv[1:3]
C = json.load(open(f"{D}/config.json")); ok = inspect.signature(ConformerEncoder.__init__).parameters
kw = {k: v for k, v in C.items() if k in ok}; kw["att_context_size"] = C["att_context_size"][:2]
enc = ConformerEncoder(**kw); S = load_file(f"{D}/model.safetensors"); r = enc.load_state_dict({k[8:]: v.float() for k, v in S.items() if k.startswith("encoder.")}, strict=False); assert not r.missing_keys and not r.unexpected_keys, r
h = S["level_to_lm_head.phonemes.weight"].float(); head = torch.nn.Linear(h.shape[1], h.shape[0]); head.load_state_dict({"weight": h, "bias": S["level_to_lm_head.phonemes.bias"].float()})
class W(torch.nn.Module):
    def __init__(s): super().__init__(); s.enc = enc; s.head = head
    def forward(s, features, lengths): x, _ = s.enc(audio_signal=features, length=lengths); return torch.log_softmax(s.head(x.transpose(1, 2)), -1)
m = W().eval(); enc.update_max_seq_length(seq_length=1300, device=torch.device("cpu"))
torch.onnx.export(m, (torch.randn(1, 80, 801), torch.tensor([801])), OUT, input_names=["features", "lengths"], output_names=["log_probs"], dynamic_axes={"features": {2: "T"}, "log_probs": {1: "F"}}, opset_version=17, dynamo=False)
s = ort.InferenceSession(OUT)
for T in (801, 1234, 333, 4800, 97):
    x = torch.randn(1, 80, T) * 2 - 6
    with torch.no_grad(): a = m(x, torch.tensor([T])).numpy()
    print(T, a.shape, "max diff in prob", np.abs(np.exp(a) - np.exp(s.run(None, {"features": x.numpy(), "lengths": np.array([T], np.int64)})[0])).max())
