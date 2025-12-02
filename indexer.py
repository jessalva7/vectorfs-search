import os
import sys
from elasticsearch import Elasticsearch, helpers
from sentence_transformers import SentenceTransformer
import torch

# Configuration
ES_HOST = "http://localhost:9200"
INDEX_NAME = "file_embeddings"
# Using a Gemma-based embedding model or a model that represents "embedding gemma"
# Note: 'Jaume/gemma-2b-embeddings' is a community fine-tune. 
# If you have access to official Google Gemma weights and want to use them, 
# you might need to authenticate with Hugging Face.
MODEL_NAME = "google/embeddinggemma-300m" 
# Fallback or alternative if the above is too heavy or requires auth:
# MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def get_files(directory):
    file_paths = []
    for root, _, files in os.walk(directory):
        for file in files:
            file_paths.append(os.path.join(root, file))
    return file_paths

def read_file(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        print(f"Error reading {file_path}: {e}")
        return None

def generate_embeddings(model, text):
    # SentenceTransformer handles tokenization and pooling
    return model.encode(text)

def create_index(es_client):
    if not es_client.indices.exists(index=INDEX_NAME):
        mapping = {
            "mappings": {
                "properties": {
                    "file_path": {"type": "keyword"},
                    "content": {"type": "text"},
                    "content_embedding": {
                        "type": "dense_vector",
                        "dims": 768
                    },
                    "path_embedding": {
                        "type": "dense_vector",
                        "dims": 768
                    }
                }
            }
        }
        es_client.indices.create(index=INDEX_NAME, body=mapping)
        print(f"Created index {INDEX_NAME}")
    else:
        print(f"Index {INDEX_NAME} already exists")

def main():
    if len(sys.argv) < 2:
        print("Usage: python indexer.py <directory_to_index>")
        sys.exit(1)

    target_dir = sys.argv[1]
    
    # Connect to Elasticsearch
    es = Elasticsearch(ES_HOST)
    if not es.ping():
        print("Could not connect to Elasticsearch. Is it running?")
        sys.exit(1)
    
    print(f"Loading model {MODEL_NAME}...")
    try:
        # Trust remote code might be needed for some new models, but be careful.
        # For sentence-transformers, usually it's fine.
        model = SentenceTransformer(MODEL_NAME, trust_remote_code=True)
    except Exception as e:
        print(f"Failed to load model {MODEL_NAME}: {e}")
        print("Please ensure you have the necessary permissions or try a different model.")
        sys.exit(1)

    # Check embedding dimension
    sample_embedding = model.encode("test")
    embedding_dim = len(sample_embedding)
    print(f"Model embedding dimension: {embedding_dim}")

    # Update index mapping if needed (re-creating for simplicity in this script if dims mismatch would be better, but let's just create if not exists)
    if not es.indices.exists(index=INDEX_NAME):
        mapping = {
            "mappings": {
                "properties": {
                    "file_path": {"type": "keyword"},
                    "content": {"type": "text"},
                    "content_embedding": {
                        "type": "dense_vector",
                        "dims": embedding_dim
                    },
                    "path_embedding": {
                        "type": "dense_vector",
                        "dims": embedding_dim
                    }
                }
            }
        }
        es.indices.create(index=INDEX_NAME, body=mapping)
        print(f"Created index {INDEX_NAME} with dims {embedding_dim}")

    files = get_files(target_dir)
    print(f"Found {len(files)} files to index.")

    actions = []
    for i, file_path in enumerate(files):
        try:
            file_size = os.path.getsize(file_path)
            print(f"Processing: {file_path} (Size: {file_size} bytes)", flush=True)
        except OSError:
            continue

        if file_size < 1024 * 1024:
            content = read_file(file_path)
            if not content or not content.strip():
                continue
        else:
            content = "" # Skip reading content for large files

        # Truncate content if too long for the model? 
        # SentenceTransformers usually truncates automatically, but good to be aware.
        
        path_embedding = generate_embeddings(model, file_path)
        
        doc_source = {
            "file_path": file_path,
            "content": content, 
            "path_embedding": path_embedding.tolist()
        }

        # Only generate content embedding if file is smaller than 1MB
        if file_size < 1024 * 1024:
            embedding = generate_embeddings(model, content)
            doc_source["content_embedding"] = embedding.tolist()
        
        doc = {
            "_index": INDEX_NAME,
            "_source": doc_source
        }
        actions.append(doc)

        if len(actions) >= 100:
            helpers.bulk(es, actions)
            actions = []
            print(f"Indexed {i+1} files...")

    if actions:
        helpers.bulk(es, actions)
        print(f"Indexed remaining {len(actions)} files.")

    print("Indexing complete.")

if __name__ == "__main__":
    main()
