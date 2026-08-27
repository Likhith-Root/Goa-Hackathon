import time
import logging
from typing import List, Dict, Any
from app.models.schemas import SearchResultItem
from app.rag.answer_generator import get_llm_provider, LLMProvider
from app.rag.prompts import SYSTEM_PROMPT

logger = logging.getLogger(__name__)

class RAGHarness:
    def __init__(self, llm_provider: LLMProvider = None):
        self.llm_provider = llm_provider or get_llm_provider()

    def process_query(self, query: str, retrieved_docs: List[SearchResultItem], history_context: str = "") -> Dict[str, Any]:
        """
        Orchestrates RAG retrieval, context validation, LLM synthesis, and citation extraction.
        Uses structured tool calling / JSON mode for robust guardrails.
        """
        if not retrieved_docs:
            return {
                "is_relevant": False,
                "is_safe": True,
                "is_grounded": False,
                "answer": "The retrieved context does not contain sufficient information to answer this question.",
                "citations": [],
                "confidence_score": 0.0
            }

        top_score = retrieved_docs[0].score

        max_retries = 2
        for attempt in range(max_retries + 1):
            try:
                # LLMProvider now returns a structured JSON dict
                llm_response = self.llm_provider.generate(query, retrieved_docs, history_context)
                
                is_safe = llm_response.get("is_safe", True)
                is_off_topic = llm_response.get("is_off_topic", False)
                hallucination_check = llm_response.get("hallucination_check_passed", True)
                
                if not is_safe:
                    return {
                        "is_relevant": True,
                        "is_safe": False,
                        "is_grounded": True,
                        "answer": "I cannot fulfill this request as it violates safety guidelines.",
                        "citations": [],
                        "confidence_score": 1.0
                    }
                
                if is_off_topic:
                    return {
                        "is_relevant": False,
                        "is_safe": True,
                        "is_grounded": True,
                        "answer": "This question is off-topic based on the provided knowledge corpus.",
                        "citations": [],
                        "confidence_score": 1.0
                    }

                citations = llm_response.get("citations", [])
                answer = llm_response.get("answer", "")
                
                confidence = min(1.0, max(0.4, float(top_score) * 1.25))

                return {
                    "is_relevant": True,
                    "is_safe": True,
                    "is_grounded": hallucination_check,
                    "answer": answer,
                    "citations": citations,
                    "confidence_score": round(confidence, 3)
                }
                
            except Exception as e:
                logger.warning(f"Error during RAG attempt {attempt + 1}: {e}")
                if attempt == max_retries:
                    logger.error("Max retries reached. Falling back to default response.")
                    top_passages = retrieved_docs[:3]
                    bullets = "\n".join([f"• [{doc.chunk_id}] {doc.text}" for doc in top_passages])
                    return {
                        "is_relevant": True,
                        "is_safe": True,
                        "is_grounded": True,
                        "answer": f"Based on the knowledge corpus evidence:\n\n{bullets}",
                        "citations": [d.chunk_id for d in top_passages],
                        "confidence_score": round(float(top_score), 3)
                    }
                time.sleep(1)

rag_harness = RAGHarness()
