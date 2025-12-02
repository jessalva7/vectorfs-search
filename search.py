import sys
from elasticsearch import Elasticsearch
from sentence_transformers import SentenceTransformer

# Configuration
ES_HOST = "http://localhost:9200"
INDEX_NAME = "file_embeddings"
MODEL_NAME = "google/embeddinggemma-300m"

def main():
    if len(sys.argv) < 2:
        print("Usage: python search.py <query>")
        sys.exit(1)

    query_text = " ".join(sys.argv[1:])
    
    es = Elasticsearch(ES_HOST)
    model = SentenceTransformer(MODEL_NAME, trust_remote_code=True)
    
    query_vector = model.encode(query_text).tolist()
    
    # Content Search
    content_script_query = {
        "script_score": {
            "query": {"match_all": {}},
            "script": {
                "source": "if (doc['content_embedding'].size() == 0) { return 0; } return cosineSimilarity(params.query_vector, 'content_embedding') + 1.0",
                "params": {"query_vector": query_vector}
            }
        }
    }
    
    print(f"\n--- Content Search Results for: '{query_text}' ---")
    response = es.search(
        index=INDEX_NAME,
        body={
            "size": 5,
            "query": content_script_query,
            "_source": ["file_path", "content"]
        }
    )
    
    for hit in response['hits']['hits']:
        score = hit['_score']
        path = hit['_source']['file_path']
        content_val = hit['_source'].get('content', '')
        content_snippet = content_val[:200].replace('\n', ' ') if content_val else ""
        print(f"[{score:.4f}] {path}")
        print(f"    {content_snippet}...")
        print("-" * 80)

    # Path Search
    path_script_query = {
        "script_score": {
            "query": {"match_all": {}},
            "script": {
                "source": "if (doc['path_embedding'].size() == 0) { return 0; } return cosineSimilarity(params.query_vector, 'path_embedding') + 1.0",
                "params": {"query_vector": query_vector}
            }
        }
    }
    
    print(f"\n--- Path Search Results for: '{query_text}' ---")
    response = es.search(
        index=INDEX_NAME,
        body={
            "size": 5,
            "query": path_script_query,
            "_source": ["file_path", "content"]
        }
    )
    
    for hit in response['hits']['hits']:
        score = hit['_score']
        path = hit['_source']['file_path']
        content_val = hit['_source'].get('content', '')
        content_snippet = content_val[:200].replace('\n', ' ') if content_val else ""
        print(f"[{score:.4f}] {path}")
        print(f"    {content_snippet}...")
        print("-" * 80)

if __name__ == "__main__":
    main()
