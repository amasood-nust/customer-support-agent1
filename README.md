# ShopEase Customer Support AI Agent

A beginner-friendly, single-agent customer support application built with CrewAI,
Groq (`openai/gpt-oss-20b`), FAISS, Sentence Transformers, Pandas, and Streamlit.

## Features

- One CrewAI support agent with three tools.
- Company policy retrieval from the supplied FAISS index and chunks JSON.
- Order lookup from the supplied CSV with email/phone verification.
- Human escalation with Pending tickets.
- Conversation context retained during the active Streamlit session.
- Groq API key read from Streamlit Secrets.

## Repository layout

```text
.
├── app.py
├── agent/
├── tools/
├── utils/
├── data/
│   ├── faiss.index
│   ├── chunks.json
│   └── order_details.csv
├── requirements.txt
└── README.md
```

## 1. Upload data files

Place the three supplied files in `data/` using these exact names:

- `faiss.index`
- `chunks.json`
- `order_details.csv`

Do not rename them.

## 2. GitHub

Create a GitHub repository and upload the project files and the three data files.
Do not upload API keys or `.streamlit/secrets.toml`.

The FAISS index and CSV are test data. If your repository is public, anyone may
be able to download them. Use a private repository or remove real customer data.

## 3. Streamlit Community Cloud deployment

1. Open https://share.streamlit.io/
2. Connect your GitHub account.
3. Select the repository and branch.
4. Set the main file path to `app.py`.
5. Deploy the app.
6. Open App settings > Secrets.
7. Add:

```toml
GROQ_API_KEY = "your_actual_groq_api_key"
EMBEDDING_NORMALIZE = "false"
```

Set `EMBEDDING_NORMALIZE` to `true` only if the vectors used to build the existing
FAISS index were normalized with L2 normalization. The query preprocessing must
match the original document preprocessing.

## 4. Python version

Use Python 3.11 in Streamlit Community Cloud if the runtime selector is available.
The requirements file pins a compatible dependency set; dependency resolution can
still vary with the platform and wheel availability.

## 5. Important FAISS compatibility checks

At app startup, the knowledge tool checks:

- FAISS vector dimension is 384.
- FAISS vector count equals the number of JSON chunks.
- Chunk IDs are sequential from zero and map to FAISS positions.

The supplied JSON records contain `chunk_id`, `text`, and `source`. They do not
contain the additional metadata fields mentioned in the initial project brief.

If your FAISS index uses an ID mapping or non-sequential IDs, update the mapping
logic before deployment. Do not silently assume FAISS result positions equal
chunk IDs.

## 6. Order privacy

Order-specific data is disclosed only after the customer supplies the order ID
and at least one matching registered email or phone. Internal notes and registered
contact fields are not returned by the tool.

This is a demonstration, not production-grade identity verification. Do not use
real customer data without adding stronger authentication, authorization,
audit logging, and privacy controls.

## 7. Escalation persistence limitation

Pending tickets are kept in process memory and scoped to the active Streamlit
session. They survive reruns while the server process remains alive, but they are
lost on server restart/redeployment and are not shared with a separate support
team. Add a persistent database (for example, Supabase or PostgreSQL) before
using this as a real support-ticket system.

## 8. Embedding model

The application loads `sentence-transformers/all-MiniLM-L6-v2` and uses the
existing FAISS index. It does not rebuild document embeddings. The embedding
model must match the model and preprocessing used when the index was created.

## 9. Security

- Never commit Groq API keys.
- Keep `.streamlit/secrets.toml` out of Git.
- Do not put real customer personal data in a public repository.
- Rotate any key that is accidentally committed.
