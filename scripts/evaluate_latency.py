import time
import numpy as np
import logging
from app.rag.pipeline import rag_pipeline_service

logging.basicConfig(level=logging.WARNING)

queries = [
    "What is the capital of France?",
    "Tell me about the history of artificial intelligence.",
    "How does a quantum computer work?",
    "Explain the theory of relativity.",
    "What are the benefits of using FastAPI?",
    "What is retrieval-augmented generation?",
    "Who wrote Hamlet?",
    "What is the speed of light?",
    "How do you bake a chocolate cake?",
    "What is the largest planet in the solar system?"
] * 5  # Total 50 queries

def run_latency_benchmark():
    print("Starting latency benchmark (50 queries)...")
    latencies = []
    
    # Warm up
    try:
        rag_pipeline_service.answer_question("warmup query")
    except Exception:
        pass
        
    for idx, query in enumerate(queries):
        start = time.time()
        try:
            rag_pipeline_service.answer_question(query)
            elapsed = time.time() - start
            latencies.append(elapsed)
            if (idx + 1) % 10 == 0:
                print(f"Processed {idx + 1} queries...")
        except Exception as e:
            print(f"Error on query {idx}: {e}")
            
    if not latencies:
        print("No successful queries.")
        return
        
    latencies = np.array(latencies) * 1000  # convert to ms
    p50 = np.percentile(latencies, 50)
    p70 = np.percentile(latencies, 70)
    p100 = np.max(latencies)
    
    print("\n=== Latency Analytics ===")
    print(f"Total Successful Queries: {len(latencies)}")
    print(f"Average Latency: {np.mean(latencies):.2f} ms")
    print(f"P50 Latency: {p50:.2f} ms")
    print(f"P70 Latency: {p70:.2f} ms")
    print(f"P100 (Max) Latency: {p100:.2f} ms")

if __name__ == "__main__":
    run_latency_benchmark()
