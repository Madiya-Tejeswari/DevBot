# Developer Assistant Chatbot

An AI-powered chatbot designed specifically for developers, providing technical explanations, code snippets, and fixes for common development issues.

## Features

- 🚀 **Developer Mode**: Optimized for technical questions with working code examples
- 📚 **Multiple Modes**: Default, Teacher, Support, and Developer modes
- 💬 **Chat History**: Maintains context across conversations
- 🎨 **Modern UI**: Beautiful, responsive web interface
- 🔧 **Developer-Centric**: Specialized in Docker, Kubernetes, Terraform, CI/CD, and more
- 🔍 **RAG (Retrieval Augmented Generation)**: Enhanced responses using knowledge base retrieval
- 📊 **Vector Database**: ChromaDB for efficient semantic search
- 🤖 **Transformer Embeddings**: Sentence-transformers for document embeddings

## Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
   
   Note: The first run will download the transformer model (~80MB for `all-MiniLM-L6-v2`).

2. **Set your Gemini API key:**
   ```bash
   export GEMINI_API_KEY="your-api-key-here"
   ```
   
   Or update the `GEMINI_API_KEY` variable in `app.py` (for development only).

3. **Run the application:**
   ```bash
   python app.py
   ```

4. **Open in browser:**
   Navigate to `http://localhost:8000`

## RAG (Retrieval Augmented Generation)

The chatbot now includes RAG capabilities using:
- **Vector Database**: ChromaDB for persistent document storage
- **Transformer Model**: Sentence-transformers (`all-MiniLM-L6-v2`) for generating embeddings
- **Semantic Search**: Retrieve relevant context based on user queries

### How RAG Works

1. Documents are added to the vector database via `/rag/add-documents`
2. Documents are chunked and embedded using the transformer model
3. When a user asks a question, the system:
   - Generates an embedding for the query
   - Searches for similar documents in the vector database
   - Retrieves the top-k most relevant chunks
   - Augments the prompt with retrieved context
   - Generates a response using both context and the LLM

### Adding Documents

Example using Python:
```python
import requests

# Add documents to knowledge base
response = requests.post("http://localhost:8000/rag/add-documents", json={
    "documents": [
        {
            "id": "docker_basics",
            "text": "Docker is a platform for containerization...",
            "metadata": {"source": "docs", "topic": "docker"}
        },
        {
            "id": "kubernetes_intro",
            "text": "Kubernetes is an orchestration system...",
            "metadata": {"source": "docs", "topic": "kubernetes"}
        }
    ]
})
```

### Chat with RAG

RAG is enabled by default. The chat endpoint will automatically:
- Retrieve relevant context from the knowledge base
- Use that context to provide more accurate answers

To disable RAG for a specific request:
```json
{
    "message": "Your question",
    "use_rag": false
}
```

## Usage Examples

- "Why is my Docker container restarting repeatedly?"
- "Write Terraform code for an Azure Storage Account"
- "How to fix GitHub Actions failing with 'permission denied'?"
- "Explain KeyError in Python dictionary"
- "How to see pod logs in AKS?"

## Modes

- **Developer**: Technical, code-focused responses (default)
- **Default**: General-purpose assistant
- **Teacher**: Beginner-friendly explanations
- **Support**: IT helpdesk style with practical steps

## API Endpoints

### Chat Endpoints

- `GET /`: Web interface
- `POST /chat`: Send chat message
  ```json
  {
    "message": "Your question",
    "history": [{"role": "user", "text": "..."}],
    "mode": "developer",
    "use_rag": true,
    "include_sources": false
  }
  ```
- `GET /health`: Health check

### RAG Endpoints

- `POST /rag/add-documents`: Add documents to the knowledge base
  ```json
  {
    "documents": [
      {
        "id": "doc1",
        "text": "Document content here...",
        "metadata": {"source": "manual", "topic": "docker"}
      }
    ],
    "chunk_size": 500
  }
  ```

- `POST /rag/search`: Search the knowledge base
  ```json
  {
    "query": "How to deploy Docker containers?",
    "top_k": 3,
    "filter": {"source": "manual"}
  }
  ```

- `GET /rag/stats`: Get RAG service statistics

- `DELETE /rag/documents`: Delete documents
  ```json
  {
    "ids": ["doc1", "doc2"]
  }
  ```

- `POST /rag/clear`: Clear all documents from the knowledge base

## License

MIT

