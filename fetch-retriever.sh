set -eu
mkdir -p retriever
rev=e8f8c211226b894fcb81acc59f3b34ba3efd5f42
for name in config.json tokenizer.json tokenizer_config.json special_tokens_map.json model.safetensors; do
 curl -fsSL --retry 2 "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/$rev/$name" -o "retriever/$name.part"
 mv "retriever/$name.part" "retriever/$name"
done
