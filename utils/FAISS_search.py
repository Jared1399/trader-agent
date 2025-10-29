import sqlite3
import numpy as np
import faiss
from utils.ollama_embed_text import generate_text_embedding
from config.settings import FAISS_USE_GPU

MAX_WORDS_PER_CHUNK = 200  # ajustable según tu caso


def chunk_text(text: str, max_words: int = MAX_WORDS_PER_CHUNK):
    words = text.split()
    for i in range(0, len(words), max_words):
        yield " ".join(words[i:i + max_words])


def embed_text(text: str) -> np.ndarray:
    chunks = list(chunk_text(text))
    embeddings = []

    for chunk in chunks:
        emb = generate_text_embedding(chunk)
        if not emb or not isinstance(emb, (list, np.ndarray)):
            continue
        emb_arr = np.array(emb, dtype=np.float32)
        embeddings.append(emb_arr)

    if not embeddings:
        raise ValueError("No se pudo generar embedding para el texto.")

    # Promediar embeddings para obtener uno único
    final_emb = np.mean(embeddings, axis=0)
    if final_emb.ndim == 1:
        final_emb = final_emb.reshape(1, -1)
    return final_emb


def load_historical_embeddings(currency_list):
    conn = sqlite3.connect("data/forex_events.db")
    cursor = conn.cursor()
    placeholders = ",".join("?" for _ in currency_list)
    query = f"""
        SELECT event_id, currency, event_title, description, embedding 
        FROM forex_events 
        WHERE currency IN ({placeholders})
    """
    cursor.execute(query, currency_list)
    rows = cursor.fetchall()
    conn.close()

    ids, metadatas, vectors = [], [], []
    for event_id, currency, title, desc, emb_blob in rows:
        if emb_blob:
            vec = np.frombuffer(emb_blob, dtype=np.float32)
            if vec.size > 0:
                ids.append(event_id)
                metadatas.append({
                    "currency": currency,
                    "title": title,
                    "description": desc or ""
                })
                vectors.append(vec)

    if not vectors:
        return [], [], np.empty((0, 0), dtype=np.float32)

    vectors = np.vstack(vectors).astype('float32')
    return ids, metadatas, vectors


def build_faiss_index_gpu(vectors: np.ndarray):
    if vectors.size == 0:
        raise ValueError("No hay vectores para construir el índice FAISS.")
    if vectors.ndim == 1:
        vectors = vectors.reshape(1, -1)

    dim = vectors.shape[1]
    cpu_index = faiss.IndexFlatIP(dim)
    cpu_index.add(vectors)# type: ignore[attr-defined]

    if FAISS_USE_GPU:
        try:
            if hasattr(faiss, 'StandardGpuResources') and hasattr(faiss, 'index_cpu_to_gpu'):
                res = faiss.StandardGpuResources()
                gpu_index = faiss.index_cpu_to_gpu(res, 0, cpu_index)
                return gpu_index
        except Exception:
            pass

    return cpu_index


def semantic_search_faiss(query_text: str, currency_list: list[str], top_n: int = 5):
    query_emb = embed_text(query_text)
    ids, metadatas, vectors = load_historical_embeddings(currency_list)
    if len(vectors) == 0:
        return []

    if query_emb.shape[1] != vectors.shape[1]:
        raise ValueError(
            f"Dimensión del embedding de consulta ({query_emb.shape[1]}) ≠ dimensión de base ({vectors.shape[1]})."
        )

    index = build_faiss_index_gpu(vectors)
    D, I = index.search(query_emb, int(top_n))# type: ignore[attr-defined]

    results = []
    for score, idx in zip(D[0], I[0]):
        results.append({
            "score": float(score),
            "id": ids[idx],
            "metadata": metadatas[idx]
        })
    return results


if __name__ == "__main__":
    currency_list = ["EUR", "USD"]
    query = "EUR | Unemployment Rate | Low Impact Expected | Actual: 6.2% , Forecast: 6.3%, Previous: 6.2%..."
    try:
        top_results = semantic_search_faiss(query, currency_list, top_n=3)
        if not top_results:
            print("No se encontraron resultados.")
        else:
            for r in top_results:
                print(r['metadata']['description'])
                print(f"Score: {r['score']:.3f} | {r['metadata']['title']}")
    except Exception as e:
        print(f"Error: {e}")
