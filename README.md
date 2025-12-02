# VectorFS

VectorFS is a simple file system search tool that uses vector embeddings to find relevant files based on their content and path. It uses Elasticsearch as a vector database and sentence-transformers to generate embeddings.

## Requirements

- Python 3.6+
- Docker
- `pip`

## Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-username/vectorfs.git
    cd vectorfs
    ```

2.  **Install Python dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## How to Use

### 1. Start Elasticsearch

The project uses Elasticsearch as a vector database. You can start an Elasticsearch container using the provided `docker-compose.yml` file:

```bash
docker-compose up -d
```

This will start an Elasticsearch container in the background and expose it on port 9200.

### 2. Index your files

To search for files, you first need to index them. The `indexer.py` script traverses a directory, generates embeddings for the files, and stores them in Elasticsearch.

```bash
python indexer.py /path/to/your/directory
```

Replace `/path/to/your/directory` with the path to the directory you want to index.

### 3. Search for files

Once your files are indexed, you can search for them using the `search.py` script:

```bash
python search.py "your search query"
```

Replace `"your search query"` with your search query. The script will output the most relevant files based on both content and file path similarity.

## Example

Let's say you have a directory named `my_notes` with the following files:

```
my_notes/
├── cooking_recipes.txt
└── holiday_plans.txt
```

**`cooking_recipes.txt`:**
```
- Spaghetti Carbonara
- Chicken Tikka Masala
```

**`holiday_plans.txt`:**
```
- Trip to Italy in the summer.
- Visit the Colosseum.
```

1.  **Start Elasticsearch:**
    ```bash
    docker-compose up -d
    ```

2.  **Index the `my_notes` directory:**
    ```bash
    python indexer.py my_notes
    ```

3.  **Search for "food in Italy":**
    ```bash
    python search.py "food in Italy"
    ```

The output will show results from both content and path searches, helping you find the `cooking_recipes.txt` and `holiday_plans.txt` files.
