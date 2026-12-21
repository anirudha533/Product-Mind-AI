# ProductMind AI system guide

ProductMind AI lets a support team load company documents, test two small language models and answer customer questions locally. NovaTech is the fictional company used to demonstrate it. NovaBook Air and Pro are sample products. A customer uses chat. A team member uses the dashboard to maintain and evaluate the system.

![Customer questions pass through conversation memory to either a direct tool or a document search and checked model reply.](architecture.png)

[Installation and dashboard controls](../README.md) · [Docker operations](../DOCKER.md) · [Release results](../training/evaluation/step8/README.md) · [Verification](../training/evaluation/step9/README.md)

## Follow one conversation

| Customer message | What happens | Expected result |
|---|---|---|
| Search for Alder Go | The search tool finds the catalogue record. The browser keeps the selected product. | The reply identifies AX11-1. |
| Quote four of these before tax. | Memory resolves “these” to Alder Go. The app reads the USD 24 unit price and multiplies by four. | USD 96 before tax |
| Is it waterproof to IP67? | The available records do not establish that rating. | The chatbot says it cannot verify the claim. |

A new chat clears this context. The browser sends a small set of values with each message, such as an accessory name, a pair of products, an order number or the delivery timing. This lets the next request work without sending a full transcript. A topic change can lose details, so customers may need to repeat a product name. The dashboard’s optional browser history is separate.

## Where answers come from

[chat.py](../chat.py) serves the two pages and queues requests on a single worker. [conversation.py](../conversation.py), [long_context.py](../long_context.py) and [policy_context.py](../policy_context.py) interpret follow-ups. The following paths describe customer chat. The [playground](../playground.py) can instead send one shared reference or tool result to both models for comparison.

### Direct tools

[agent_tools.py](../agent_tools.py) uses rules to recognize requests. The six tools operate on local demo data.

| Tool | Example | Data or effect |
|---|---|---|
| Product search | Search for NovaBook Air | Reads products.json |
| Compare products | Compare NovaBook Air and Pro | Reads specifications and accessory records |
| Inventory | Is NovaWatch Fit in stock? | Reads data/inventory.json |
| Warranty | Is a dropped NovaBook Air covered? | Checks the documented policy, cause and timing |
| Track order | Where is NT-2102? | Looks up the demo orders database |
| Create ticket | Open a ticket for a broken keyboard | Writes a local SQLite row. Repeating the same open issue returns its existing ID. |

Only ticket creation changes support records. It does not contact an external help desk. A tool can answer directly without loading a language model.

### Search and generation

1. **Find evidence.** [Product retrieval](../product_retrieval.py) matches complete accessory names and codes. [Document lookup](../ask_novatech.py) also handles named guide sections, specifications and structured records. A direct match can take precedence over an upload.
2. **Search by meaning.** For other topics, Ollama's all-minilm turns text into lists of numbers called embeddings. ChromaDB stores passages and embeddings locally. The app compares the question with stored vectors using cosine similarity. The semantic path takes the top result at a score of 0.30 or higher. This cutoff does not measure the probability of a correct answer.
3. **Choose a model.** [Routing](../routing.py) generally starts simpler lookups with SmolLM2 and complex requests with Qwen. Memory pressure, load or training can change the choice. When generation fails, chat may retry another model, use Ollama or return a reference. A fluent wrong answer may never trigger a retry.
4. **Check the draft.** [Answer checks](../grounded.py) calculate supported totals from catalogue prices, request missing quantities and use documented facts for recognized questions. Some replies quote a complete procedure. The source label identifies what the model received. It cannot guarantee that every claim is accurate.

This pattern of retrieving relevant material before generating an answer is called retrieval-augmented generation, or RAG.

## Maintaining the system

| Goal | Dashboard action | Effect |
|---|---|---|
| Add a manual or FAQ | Upload a trusted Markdown, TXT, CSV, JSON or text PDF up to 2 MiB | Stores it under knowledge/uploads and updates local search. Test with a question and check the cited passage. |
| Change prices or stock | Edit the corresponding structured catalogue or inventory file in the project | Keep product names and SKUs consistent, rerun tests and rebuild Docker. A PDF alone does not update the inventory tool. |
| Teach a response pattern | Upload approved English JSONL, prepare the dataset, select settings and launch training | MLX trains a small set of changes called a LoRA adapter. Training leaves the active version in place. |
| Try a new version | Use Active models, then compare the same customer examples in the playground | Activation affects subsequent requests across the local app and Mac worker. Record the previous selection first. |
| Restore the release | Activate Expanded v3 for Qwen and Clean v2 for SmolLM2 | Verify the live selection under Active models. Benchmark cards remain historical snapshots. |

The [sample JSONL](../training/sample-en.jsonl) shows the training format. [Preparation](../training/prepare.py) creates an example per assistant turn. The original split contains 1,200 training, 150 validation and 150 test conversations. The expanded continuation used 240 new replies and 48 earlier examples. Only Qwen's expanded adapter was selected. [The manifest](../final_release.json) records exact Hugging Face revisions and checksums. The [raw model comparison](../training/evaluation/unseen-v3/README.md) and the full chatbot benchmark answer different questions because the latter includes tools and corrections.

## Deployment and data boundaries

```mermaid
flowchart LR
    B[Browser] --> N[Native app 8765]
    B --> D[Docker app 8780]
    D -->|Authenticated local bridge| W[Mac worker 8771]
    N --> M[Mac MLX and adapters]
    W --> M
    N --> S[Local ChromaDB and Ollama]
    W --> S
    D --> T[Docker ticket volume]
    N --> L[Native ticket database]
```

Choose either server. Docker Desktop packages the web app and demo data. The Mac runs model inference, embeddings, indexing and training. Use the launcher to establish the temporary bridge token. GitHub hosts code and reports. Hugging Face supplies model files during setup. Normal chat uses local services.

The demo has no customer authentication or tenant isolation. Keep it on loopback. Use synthetic orders and approved documents. Do not commit uploads, training data from customers, ticket databases, tokens or browser history. A real company would need access controls, authenticated order ownership checks, live business integrations and fresh evaluation before rollout.

## Local API and checks

The native address is http://127.0.0.1:8765 and Docker uses port 8780. Send JSON with the matching local Origin. For example, after starting the native server, run

```bash
curl -fsS http://127.0.0.1:8765/chat \
  -H 'Origin: http://127.0.0.1:8765' \
  -H 'Content-Type: application/json' \
  -d '{"question":"Search for Alder Go","memory":{}}'
```

Copy the returned memory object into the next request. The [dashboard source](../dashboard.html) contains the exact payloads for the other operations.

| Route | Purpose |
|---|---|
| GET /health | Server or worker readiness. Run a real question to verify inference. |
| GET /release and /adapters | Compare published versions with active selections. |
| POST /chat and /run | Customer turn with memory and playground run with configurable options, respectively |
| POST /upload and /dataset | Index a knowledge file or prepare training examples |
| POST /train and /activate | Start a job or switch a model version |
| GET /training-status and /datasets | Inspect progress and available training sets |

### Troubleshooting

- **Missing or incorrect answer:** Read the reference in the playground. If it is wrong, check the SKU, section heading and whether the file contains extractable text. If it is right, compare both adapters on that reference.
- **No model available:** Check the active versions, training status and free memory. Verify Ollama is running and run the setup script if files are missing.
- **Docker cannot reach the worker:** Restart with the documented launcher and check port 8771. Keep the Mac worker running.
- **Unexpected benchmark difference:** Compare the same inputs and version hashes. The selection result was 46/48 per model on a small, partly reused sample. Replaying corrected outputs measures reproducibility, not accuracy on new customers.

For release checks run `python -m unittest discover -v` after setup, then `python training/verify_release.py` with the selected adapters. The [Docker check](../check_docker.py) exercises the browser, both models and the six tools. Recreate the diagram with `python docs/draw.py` on macOS with Pillow and Arial installed.
