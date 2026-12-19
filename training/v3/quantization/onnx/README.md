# ONNX export (Transformers.js path)

STATUS: recipe only. Produces the onnx/ artifacts the app's Transformers.js engine loads.

```bash
pip install "optimum[exporters]" onnx onnxruntime

optimum-cli export onnx -m models/nano/checkpoint \
  --task text-generation --framework pt models/nano/onnx/
# app loads onnx/model_q4f16.onnx (and falls back to model.onnx fp32 for dev fixtures)
```

Required repo files for the app: onnx/model_q4f16.onnx, config.json, tokenizer.json
(with chat_template — verified failure mode when missing), generation_config.json.
