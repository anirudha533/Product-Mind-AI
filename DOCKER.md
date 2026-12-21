# ProductMind AI on Apple Silicon

Run `python setup_demo.py` after installing the requirements. Start Docker Desktop and Ollama with all-minilm installed. In this project folder on the configured Mac run:

```sh
./docker-mac.sh
```

Keep that terminal running. Open [chat](http://127.0.0.1:8780/) or [the dashboard](http://127.0.0.1:8780/dashboard). Ctrl+C in the launcher terminal shuts down the stack. To stop from another terminal, run `"$HOME/.docker/bin/docker" compose down` in this folder and stop the launcher. Use the launcher for startup, since Compose alone does not start the Mac worker or supply its temporary token.

## What runs where

- Docker Desktop runs a Linux ARM64 Python web app, chat context, model selection, tools, and the dashboard. Only the local Mac can access the published port. The image includes demo products, orders, stock, knowledge files and benchmark results. Rebuild with the launcher after changing these files.
- Demo tickets persist independently in the productmind_tickets Docker volume. Stopping the stack preserves them. The native app on port 8765 uses separate ticket storage.
- A worker bound to 127.0.0.1 on port 8771 runs MLX, LoRA training and ChromaDB retrieval using the existing Mac virtual environment. Docker Desktop reaches it through host.docker.internal with a fresh token. Keep the local image and Docker environment private. This setup is for local use only.
- The local image `productmind-app:step9` contains the release manifest and dashboard scores. The image excludes model weights, adapters, the training dataset and the virtual environment. On another Mac you also need Python dependencies from requirements.txt in .venv, both model directories under ~/.cache/novatech-mlx, the selected Hugging Face adapters installed by setup_demo.py, and the prepared dataset for training. Ollama provides embeddings and fallback generation. Use matching project files on both sides.
- Health checks verify app-to-worker connectivity. For real inference, open the dashboard and compare both models on the recycling question.

## Repeat the smoke test

With Google Chrome and Playwright installed in the project environment, run in another terminal:

```sh
export PATH="$HOME/.docker/bin:$PATH"
.venv/bin/python check_docker.py
```

The test exercises both tuned models in Chrome, follow-up memory and five tools via chat. It tests ticket creation and duplicate handling separately inside the container with temporary storage. It never starts training.
