"""Generate clean, standards-compliant sample study PDFs in pdfs/ with zero extra deps."""

from __future__ import annotations

from pathlib import Path
import textwrap


def _pdf_escape(text: str) -> str:
    safe = (
        text.replace("—", "-")
        .replace("–", "-")
        .replace("→", "->")
        .replace("≤", "<=")
        .replace("•", "-")
        .replace("“", '"')
        .replace("”", '"')
        .replace("’", "'")
    )
    safe = safe.encode("latin-1", errors="replace").decode("latin-1")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _build_pdf_bytes(title: str, sections: list[tuple[str, list[str]]]) -> bytes:
    """Create a valid, multi-page PDF 1.4 document with Helvetica & Helvetica-Bold."""
    page_w, page_h = 612, 792  # US Letter
    margin_x = 54
    top_y = 738
    bottom_y = 58
    max_chars = 82

    pages_ops: list[list[str]] = [[]]
    y = top_y

    def new_page() -> None:
        nonlocal y
        pages_ops.append([])
        y = top_y

    def draw_line(text: str, font: str = "F1", size: int = 10.5, leading: float = 14.5) -> None:
        nonlocal y
        if y - leading < bottom_y:
            new_page()
        escaped = _pdf_escape(text)
        pages_ops[-1].append(f"BT /{font} {size} Tf {margin_x} {y:.1f} Td ({escaped}) Tj ET")
        y -= leading

    # Document title banner
    draw_line(title, font="F2", size=18, leading=26)
    draw_line("SriPrep Built-in Study Pack | Sarvam AI Year-End Hackathon", font="F1", size=9.5, leading=20)
    pages_ops[-1].append(f"0.6 w {margin_x} {y + 6:.1f} m {page_w - margin_x} {y + 6:.1f} l S")
    y -= 10

    for heading, paragraphs in sections:
        if y < bottom_y + 60:
            new_page()
        y -= 6
        draw_line(heading, font="F2", size=13, leading=20)
        for para in paragraphs:
            wrapped = textwrap.wrap(para, width=max_chars) or [""]
            for line in wrapped:
                draw_line(line, font="F1", size=10.5, leading=14.5)
            y -= 4

    # Assemble PDF objects
    objects: list[bytes] = []

    def add_obj(body: bytes) -> int:
        objects.append(body)
        return len(objects)

    catalog_id = add_obj(b"")  # placeholder 1
    pages_id = add_obj(b"")    # placeholder 2
    font_regular_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>")
    font_bold_id = add_obj(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>")

    page_ids: list[int] = []
    for ops in pages_ops:
        stream_data = "\n".join(ops).encode("latin-1", errors="replace")
        content_id = add_obj(
            f"<< /Length {len(stream_data)} >>\nstream\n".encode("ascii")
            + stream_data
            + b"\nendstream"
        )
        page_id = add_obj(
            (
                f"<< /Type /Page /Parent {pages_id} 0 R "
                f"/MediaBox [0 0 {page_w} {page_h}] "
                f"/Resources << /Font << /F1 {font_regular_id} 0 R /F2 {font_bold_id} 0 R >> >> "
                f"/Contents {content_id} 0 R >>"
            ).encode("ascii")
        )
        page_ids.append(page_id)

    kids = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects[catalog_id - 1] = f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode("ascii")
    objects[pages_id - 1] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets: list[int] = [0]
    for idx, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out.extend(f"{idx} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root {catalog_id} 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)


def generate_all(output_dir: str | Path = "pdfs") -> list[Path]:
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    docs = [
        (
            "rag_and_vector_search.pdf",
            "RAG & Vector Search — Study Notes",
            [
                (
                    "1. Retrieval-Augmented Generation (RAG)",
                    [
                        "RAG combines a non-parametric external knowledge base (indexed as dense vectors) with a parametric Large Language Model (LLM) so answers stay grounded in up-to-date, domain-specific facts.",
                        "- Ingestion Pipeline: Load documents, split them into overlapping chunks (typically 300-500 tokens with 50-token overlap), compute embeddings, and store vectors plus metadata inside a vector database such as FAISS, Pinecone, or Chroma.",
                        "- Retrieval Step: Embed the user query with the SAME embedding model used during ingestion, then run similarity search (cosine similarity or inner product) to fetch the top-k most relevant chunks.",
                        "- Grounded Generation: Inject retrieved chunks into the prompt with instructions to cite sources and abstain when context is missing, significantly reducing hallucinations.",
                    ],
                ),
                (
                    "2. Chunking Strategies & Hybrid Retrieval",
                    [
                        "- Fixed-Size vs. Semantic Chunking: Fixed-size windows can cut sentences or tables mid-thought; recursive or semantic chunking preserves conceptual boundaries and improves retrieval precision.",
                        "- Hybrid Retrieval: Combining dense vector search (semantic meaning) with BM25 lexical search (exact IDs, acronyms, error codes) lifts recall across both conceptual and keyword-heavy queries.",
                        "- Reranking: A cross-encoder reranker jointly scores each (query, chunk) pair to reorder candidates before sending the best subset to the LLM, mitigating the lost-in-the-middle problem.",
                    ],
                ),
                (
                    "3. Fine-Tuning vs. RAG",
                    [
                        "- Choose RAG when knowledge updates frequently, answers require source citations and attribution, or documents have per-user access control lists.",
                        "- Choose Fine-Tuning (or LoRA) to adapt output style, formatting, tone, or specialized reasoning patterns — not to memorize mutable facts.",
                    ],
                ),
                (
                    "4. Evaluating RAG Systems (The RAG Triad)",
                    [
                        "- Context Precision & Recall: Did retrieval fetch truly relevant chunks without excessive noise?",
                        "- Faithfulness (Groundedness): Is every claim in the generated answer supported by the retrieved context?",
                        "- Answer Relevance: Does the final answer directly address the user's question?",
                    ],
                ),
                (
                    "5. Latency & Production Best Practices",
                    [
                        "- Use Approximate Nearest Neighbor (ANN) indexes such as HNSW or IVF to scale similarity search to millions of vectors with millisecond latency.",
                        "- Cache frequent query embeddings and apply metadata pre-filtering before vector search to tighten accuracy and cost.",
                        "- Track prompt token budgets, abstention rate, and citation coverage continuously after deployment.",
                    ],
                ),
            ],
        ),
        (
            "dbms_and_sql_internals.pdf",
            "DBMS & SQL Internals — Study Notes",
            [
                (
                    "1. ACID Properties & Transactions",
                    [
                        "A database transaction bundles one or more SQL statements into a single atomic unit of work guaranteed by ACID properties.",
                        "- Atomicity: All-or-nothing execution powered by undo logs that roll back partial changes when a transaction fails.",
                        "- Consistency: Every committed transaction moves the database from one valid state to another while enforcing PRIMARY KEY, FOREIGN KEY, UNIQUE, and CHECK constraints.",
                        "- Isolation: Concurrent transactions do not interfere unexpectedly, implemented via locking protocols or Multi-Version Concurrency Control (MVCC).",
                        "- Durability: Committed writes survive power loss or crashes using Write-Ahead Logging (WAL) and redo logs flushed to stable storage before commit returns.",
                    ],
                ),
                (
                    "2. SQL Isolation Levels & Read Anomalies",
                    [
                        "- Read Uncommitted: Allows dirty reads, non-repeatable reads, and phantom reads.",
                        "- Read Committed: Prevents dirty reads; still allows non-repeatable reads and phantom reads (PostgreSQL default).",
                        "- Repeatable Read: Prevents dirty and non-repeatable reads; InnoDB also applies gap locks to stop phantom reads.",
                        "- Serializable: Strictest level; prevents all three anomalies at the cost of reduced concurrency or serialization retries.",
                    ],
                ),
                (
                    "3. Indexing & B+ Tree Internals",
                    [
                        "- B+ Trees store routing keys in internal nodes and all data pointers in sequentially linked leaf nodes, delivering O(log n) point lookups and fast range scans.",
                        "- Clustered Index: Determines the physical storage order of table rows (only one per table, usually the PRIMARY KEY).",
                        "- Covering Index: Contains every column referenced by a query so the database executes an index-only scan without extra heap fetches.",
                        "- Leftmost Prefix Rule: A composite index on (a, b, c) accelerates predicates on (a), (a, b), and (a, b, c), but cannot accelerate (b) alone.",
                    ],
                ),
                (
                    "4. Normalization & Query Planning",
                    [
                        "- 1NF: Atomic column values with no repeating groups.",
                        "- 2NF: 1NF plus no partial dependency on a subset of a composite primary key.",
                        "- 3NF: 2NF plus no transitive dependency between non-key attributes, eliminating update, insert, and delete anomalies.",
                        "- Query Tuning: Run EXPLAIN ANALYZE to identify unexpected sequential scans, misestimated row counts, spilled sorts, and suboptimal join algorithms (nested loop vs. hash join vs. merge join).",
                    ],
                ),
            ],
        ),
    ]

    written: list[Path] = []
    for filename, title, sections in docs:
        pdf_path = out_dir / filename
        pdf_path.write_bytes(_build_pdf_bytes(title, sections))
        written.append(pdf_path)
    return written


if __name__ == "__main__":
    for path in generate_all():
        print(f"Generated {path} ({path.stat().st_size:,} bytes)")
