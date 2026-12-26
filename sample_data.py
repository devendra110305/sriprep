"""Built-in study packs, auto-discovered PDFs, and pre-extracted fallback Markdown."""

from __future__ import annotations

from pathlib import Path

PDFS_DIR = Path(__file__).resolve().parent / "pdfs"

PDF_FALLBACK_MARKDOWN: dict[str, str] = {
    "rag_and_vector_search.pdf": """# RAG & Vector Search — Study Notes

## 1. Retrieval-Augmented Generation (RAG)
RAG combines a non-parametric **external knowledge base** (indexed as dense vectors) with a parametric **LLM** so answers stay grounded in up-to-date, domain-specific facts.
- **Ingestion Pipeline:** Load documents → split into overlapping **chunks** (300–500 tokens, 50-token overlap) → compute **embeddings** → store vectors + metadata in a **vector database** (FAISS, Pinecone, Chroma).
- **Retrieval Step:** Embed the user query with the *same* embedding model used during ingestion, then run **similarity search** (cosine similarity or inner product) to fetch the **top-k** most relevant chunks.
- **Grounded Generation:** Inject retrieved chunks into the prompt with instructions to cite sources and abstain when context is missing — reducing **hallucinations**.

## 2. Chunking Strategies & Hybrid Retrieval
- **Fixed-Size vs. Semantic Chunking:** Fixed-size windows can cut sentences or tables mid-thought; recursive or semantic chunking preserves conceptual boundaries.
- **Hybrid Retrieval:** Combining dense vector search (semantic meaning) with **BM25** lexical search (exact IDs, acronyms, error codes) lifts recall.
- **Reranking:** A **cross-encoder reranker** jointly scores each `(query, chunk)` pair to reorder candidates before sending the best subset to the LLM, combating the **lost-in-the-middle** problem.

## 3. Fine-Tuning vs. RAG
- Choose **RAG** when knowledge updates frequently, answers require **citations/attribution**, or documents enforce per-user **access control**.
- Choose **Fine-Tuning** (or **LoRA**) to teach style, formatting, tone, or domain reasoning patterns — not to memorize mutable facts.

## 4. Evaluating RAG Systems (The RAG Triad)
- **Context Precision & Recall:** Did retrieval fetch relevant chunks without excessive noise?
- **Faithfulness (Groundedness):** Is every claim supported by the retrieved context?
- **Answer Relevance:** Does the final answer directly address the user's question?

## 5. Latency & Production Best Practices
- Use **ANN indexes** (**HNSW** or **IVF**) to scale similarity search to millions of vectors with millisecond latency.
- Cache frequent query embeddings and apply metadata pre-filtering before vector search.
""",
    "dbms_and_sql_internals.pdf": """# DBMS & SQL Internals — Study Notes

## 1. ACID Properties & Transactions
A database transaction bundles SQL statements into one atomic unit of work guaranteed by **ACID**:
- **Atomicity:** All-or-nothing execution powered by **undo logs** that roll back partial changes on failure.
- **Consistency:** Every committed transaction moves the database from one valid state to another while enforcing `PRIMARY KEY`, `FOREIGN KEY`, `UNIQUE`, and `CHECK` constraints.
- **Isolation:** Concurrent transactions execute without unintended interference via locks or **MVCC** (Multi-Version Concurrency Control).
- **Durability:** Committed writes survive crashes via **Write-Ahead Logging (WAL)** / **redo logs** flushed to disk before commit returns.

## 2. SQL Isolation Levels & Read Anomalies
- **Read Uncommitted:** Allows **dirty reads**, non-repeatable reads, and phantom reads.
- **Read Committed:** Prevents dirty reads; allows non-repeatable and phantom reads (PostgreSQL default).
- **Repeatable Read:** Prevents dirty and non-repeatable reads; InnoDB uses gap locks to stop phantom reads.
- **Serializable:** Highest safety; prevents all three anomalies at lower concurrency.

## 3. Indexing & B+ Tree Internals
- **B+ Trees** store routing keys in internal nodes and all data pointers in sequentially linked **leaf nodes**, delivering `O(log n)` lookups and fast **range scans**.
- **Clustered Index:** Defines physical storage order of table rows (one per table, usually `PRIMARY KEY`).
- **Covering Index:** Contains all columns needed by a query for an **index-only scan**.
- **Leftmost Prefix Rule:** Composite index `(a, b, c)` speeds up `(a)`, `(a, b)`, and `(a, b, c)`, not `(b)` alone.

## 4. Normalization & Query Planning
- **1NF:** Atomic values, no repeating groups.
- **2NF:** 1NF + no partial dependency on part of a composite key.
- **3NF:** 2NF + no transitive dependency between non-key attributes.
- Run **`EXPLAIN ANALYZE`** to spot sequential scans, bad row estimates, spilled sorts, and join order issues (nested loop, hash join, merge join).
""",
}

SAMPLE_PACKS: dict[str, str] = {
    "RAG & Vector Search": PDF_FALLBACK_MARKDOWN["rag_and_vector_search.pdf"],
    "DBMS & SQL Internals": PDF_FALLBACK_MARKDOWN["dbms_and_sql_internals.pdf"],
    "Operating Systems & Networking": """# Operating Systems & Networking — Study Pack

## 1. Processes, Threads & Scheduling
- **Process:** Isolated execution unit with its own **virtual address space**, file descriptors, and PCB.
- **Thread:** Lightweight execution unit inside a process; shares heap, code, and open files while keeping its own **stack** and **registers**.
- **Context Switch:** Thread switches are cheaper than process switches because they avoid flushing the **TLB** and page tables.

## 2. Deadlocks & Concurrency
All four **Coffman conditions** must hold simultaneously:
1. **Mutual Exclusion**
2. **Hold and Wait**
3. **No Preemption**
4. **Circular Wait**
Mitigation: Break one condition (e.g., global **lock ordering** to break circular wait).

## 3. Virtual Memory & Paging
- Splits memory into fixed-size **pages** mapped to physical **frames** via a **page table**, accelerated by the **TLB**.
- Excessive **page faults** cause **thrashing**.

## 4. TCP vs. UDP & HTTP Request Lifecycle
- **TCP:** Connection-oriented (**3-way handshake**: `SYN`, `SYN-ACK`, `ACK`), reliable, ordered, with flow and congestion control.
- **UDP:** Connectionless, low latency, no delivery guarantee (DNS, VoIP, live streaming).
- **URL lifecycle:** DNS → TCP → TLS → HTTP request/response → browser render.
""",
}


def get_sample_pack_names() -> list[str]:
    """Return ordered titles of built-in sample packs."""
    return list(SAMPLE_PACKS.keys())


def get_sample_pack(name: str) -> str:
    """Return Markdown notes for a built-in sample pack."""
    if name not in SAMPLE_PACKS:
        raise KeyError(f"Unknown sample pack '{name}'. Available: {', '.join(SAMPLE_PACKS)}.")
    return SAMPLE_PACKS[name]


def discover_bundled_pdfs(pdfs_dir: Path | str | None = None) -> list[Path]:
    """Auto-discover sorted .pdf files inside pdfs/."""
    target = Path(pdfs_dir) if pdfs_dir is not None else PDFS_DIR
    if not target.exists() or not target.is_dir():
        return []
    return sorted(
        (p for p in target.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"),
        key=lambda p: p.name.lower(),
    )


def get_fallback_markdown_for_pdf(filename: str) -> str | None:
    """Return pre-extracted Markdown for a bundled sample PDF filename, if available."""
    return PDF_FALLBACK_MARKDOWN.get(Path(filename).name)
