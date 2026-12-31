"""The exported listener, small enough for a phone: matrix weights as int8 (dynamic quantisation), then shrink.py for the convolutions.
  python3 quant2.py in.onnx out.onnx"""
import os, subprocess, sys
from onnxruntime.quantization import QuantType, quantize_dynamic
quantize_dynamic(sys.argv[1], sys.argv[2] + ".tmp", op_types_to_quantize=["MatMul"], weight_type=QuantType.QInt8, per_channel=os.environ.get("PC") == "1", extra_options={"MatMulConstBOnly": True})
print("matrices", os.path.getsize(sys.argv[1]) / 1e6, "->", os.path.getsize(sys.argv[2] + ".tmp") / 1e6, "MB", flush=True)
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "shrink.py"), sys.argv[2] + ".tmp", sys.argv[2]], check=True); os.remove(sys.argv[2] + ".tmp"); print("all", os.path.getsize(sys.argv[2]) / 1e6, "MB")
