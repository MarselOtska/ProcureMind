set -eu
mkdir -p model
for f in config.json tokenizer.json tokenizer_config.json special_tokens_map.json model.safetensors; do
curl -fLsS --retry 2 "https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/$(cat revision)/$f" -o model/$f
done
