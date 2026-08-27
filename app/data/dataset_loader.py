import os
import json
import logging
import pandas as pd
from typing import List, Dict, Any
from datasets import load_dataset
from app.config import config
from app.data.preprocessing import process_raw_record
from app.models.schemas import DocumentChunk

logger = logging.getLogger(__name__)

class MSMARCODatasetLoader:
    def __init__(self, dataset_name: str = None, sample_size: int = None):
        self.dataset_name = dataset_name or "ai4bharat/MSMARCO-XI"
        self.sample_size = sample_size or 5000

    def create_sample_file(self, limit: int = None, output_path: str = None) -> str:
        limit = limit or self.sample_size
        output_path = output_path or str(config.PROCESSED_DATA_PATH)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        logger.info(f"Downloading and streaming from {self.dataset_name} (limit={limit})...")
        
        # Load the dataset in streaming mode to avoid downloading the entire corpus
        ds = load_dataset(self.dataset_name, split="train", streaming=True)
        
        extracted_chunks: List[Dict[str, Any]] = []
        
        # The dataset schema usually contains "query_id", "query", "passages" (list of dicts with is_selected, passage_text)
        # We will parse the passages using the preprocessing logic.
        count = 0
        for record in ds:
            if count >= limit:
                break
                
            # Process the raw record into DocumentChunks using our chunking strategy
            chunks = process_raw_record(record, chunk_size=config.CHUNK_SIZE)
            
            for chunk in chunks:
                extracted_chunks.append(chunk.model_dump())
                
            count += 1
            if count % 1000 == 0:
                logger.info(f"Processed {count} records...")

        df = pd.DataFrame(extracted_chunks)
        df.to_parquet(output_path, index=False)
        logger.info(f"Successfully saved {len(df)} processed chunks to {output_path}")
        return output_path

    def load_processed_sample(self, path: str = None) -> List[DocumentChunk]:
        path = path or str(config.PROCESSED_DATA_PATH)
        if not os.path.exists(path):
            self.create_sample_file(output_path=path)
        df = pd.read_parquet(path)
        chunks = []
        for _, row in df.iterrows():
            d = row.to_dict()
            if isinstance(d.get("metadata"), str):
                try:
                    d["metadata"] = json.loads(d["metadata"])
                except Exception:
                    d["metadata"] = {}
            chunks.append(DocumentChunk(**d))
        return chunks
