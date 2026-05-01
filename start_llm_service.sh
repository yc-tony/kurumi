pm2 delete vllm-faster-server

# 快速模型 — 純文字，mlx_lm.server，port 5002
#pm2 start ./.venv/bin/python --name mlx-fast-server -- -m mlx_lm.server --model mlx-community/gemma-3-text-4b-it-4bit --port 5002
pm2 start ./.venv/bin/vllm-mlx --name vllm-faster-server --interpreter none -- \
  serve mlx-community/Meta-Llama-3.1-8B-Instruct-4bit \
  --port 5002 \
  --max-tokens 4096 \
#  --enable-prefix-cache \
#  --gpu-memory-utilization 0.8 \
#  --kv-cache-quantization --kv-cache-quantization-bits 4