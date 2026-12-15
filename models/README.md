# models/

Model weights are **not** stored in this repository.

This project expects models to be managed locally by
[Ollama](https://ollama.com) (outside the repo). Pull the two required
models once:

```bash
ollama pull granite3.3:2b          # grounded answer generation
ollama pull qwen3-embedding:0.6b   # chunk embeddings / retrieval
```

This directory is kept as a placeholder so local experiments that place
model-related files here stay ignored by Git (see `.gitignore`).
