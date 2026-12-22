"""Make the browser model smaller to download: convolution weights stored as int8 (per output channel) with a DequantizeLinear in
front, which ONNX Runtime folds back to float when it loads the model - same speed, a third less to download.
  python3 shrink.py in.onnx out.onnx"""
import sys, numpy as np, onnx
from onnx import helper, numpy_helper, TensorProto
m = onnx.load(sys.argv[1]); g = m.graph; init = {i.name: i for i in g.initializer}
print("opset", [(o.domain, o.version) for o in m.opset_import], "inputs", [(i.name, [d.dim_param or d.dim_value for d in i.type.tensor_type.shape.dim]) for i in g.input], "outputs", [o.name for o in g.output])
import collections; print(collections.Counter(n.op_type for n in g.node).most_common(40))
new, saved = [], 0
for n in list(g.node):
    if n.op_type in ("Conv", "ConvTranspose") and n.input[1] in init:
        name = n.input[1]; w = numpy_helper.to_array(init[name])
        if w.dtype != np.float32 or w.size < 4000: continue
        ax = 0 if n.op_type == "Conv" else 1; other = tuple(i for i in range(w.ndim) if i != ax)
        sc = np.maximum(np.abs(w).max(axis=other), 1e-8).astype(np.float32) / 127
        q = np.clip(np.round(w / sc.reshape([-1 if i == ax else 1 for i in range(w.ndim)])), -127, 127).astype(np.int8)
        g.initializer.extend([numpy_helper.from_array(q, name + "_i8"), numpy_helper.from_array(sc, name + "_sc"), numpy_helper.from_array(np.zeros(len(sc), np.int8), name + "_zp")])
        new.append(helper.make_node("DequantizeLinear", [name + "_i8", name + "_sc", name + "_zp"], [name + "_f"], name=name + "_dq", axis=ax)); n.input[1] = name + "_f"; saved += w.size * 3
        if not any(name in k.input for k in g.node): g.initializer.remove(init[name])
rest = list(g.node); del g.node[:]; g.node.extend(new + rest)
big = sorted(((i.ByteSize(), i.name, i.data_type) for i in g.initializer), reverse=True)[:8]; print("largest left", big)
onnx.save(m, sys.argv[2]); print("saved about", saved / 1e6, "MB")
