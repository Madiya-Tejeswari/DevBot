"""
RAG (Retrieval Augmented Generation) Service
Uses ChromaDB as vector database and sentence-transformers for embeddings
"""
import os
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict, Optional
import json


class RAGService:
    """RAG Service for document storage and retrieval using Vector DB and Transformers"""
    
    def __init__(self, collection_name: str = "dev_chatbot_docs", embedding_model: str = "all-MiniLM-L6-v2"):
        """
        Initialize RAG Service
        
        Args:
            collection_name: Name of the ChromaDB collection
            embedding_model: Sentence transformer model name
                Options: "all-MiniLM-L6-v2" (fast, 384 dims), 
                        "all-mpnet-base-v2" (better quality, 768 dims)
        """
        # Initialize sentence transformer for embeddings
        print(f"Loading transformer model: {embedding_model}...")
        self.embedding_model = SentenceTransformer(embedding_model)
        self.embedding_dim = self.embedding_model.get_sentence_embedding_dimension()
        print(f"Transformer model loaded. Embedding dimension: {self.embedding_dim}")
        
        # Initialize ChromaDB
        chroma_db_path = os.path.join(os.getcwd(), "chroma_db")
        os.makedirs(chroma_db_path, exist_ok=True)
        
        self.client = chromadb.PersistentClient(
            path=chroma_db_path,
            settings=Settings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        try:
            self.collection = self.client.get_collection(name=collection_name)
            print(f"Loaded existing collection: {collection_name}")
        except:
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"description": "Dev Chatbot RAG Collection"}
            )
            print(f"Created new collection: {collection_name}")
    
    def _split_text(self, text: str, chunk_size: int = 500, chunk_overlap: int = 50) -> List[str]:
        """
        Split text into chunks for better retrieval
        
        Args:
            text: Input text to split
            chunk_size: Maximum characters per chunk
            chunk_overlap: Overlap between chunks
            
        Returns:
            List of text chunks
        """
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            chunk = text[start:end]
            
            # Try to break at sentence boundary
            if end < len(text):
                last_period = chunk.rfind('.')
                last_newline = chunk.rfind('\n')
                break_point = max(last_period, last_newline)
                
                if break_point > chunk_size * 0.5:  # Only use break if it's not too early
                    chunk = chunk[:break_point + 1]
                    end = start + break_point + 1
            
            chunks.append(chunk.strip())
            start = end - chunk_overlap
        
        return chunks
    
    def add_documents(self, documents: List[Dict[str, str]], chunk_size: int = 500) -> Dict[str, any]:
        """
        Add documents to the vector database
        
        Args:
            documents: List of dicts with 'id', 'text', and optional 'metadata'
                Example: [{"id": "doc1", "text": "content...", "metadata": {"source": "manual"}}]
            chunk_size: Size of text chunks for splitting
            
        Returns:
            Dict with status and count of added chunks
        """
        if not documents:
            return {"status": "error", "message": "No documents provided"}
        
        all_ids = []
        all_texts = []
        all_metadatas = []
        all_embeddings = []
        
        total_chunks = 0
        
        for doc in documents:
            doc_id = doc.get("id", f"doc_{total_chunks}")
            text = doc.get("text", "")
            metadata = doc.get("metadata", {})
            
            if not text:
                continue
            
            # Split text into chunks
            chunks = self._split_text(text, chunk_size=chunk_size)
            
            for idx, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_chunk_{idx}"
                chunk_metadata = {**metadata, "chunk_index": idx, "parent_doc_id": doc_id}
                
                all_ids.append(chunk_id)
                all_texts.append(chunk)
                all_metadatas.append(chunk_metadata)
                total_chunks += 1
        
        # Generate embeddings using transformer
        print(f"Generating embeddings for {total_chunks} chunks...")
        embeddings = self.embedding_model.encode(
            all_texts,
            show_progress_bar=True,
            convert_to_numpy=True
        ).tolist()
        
        # Add to ChromaDB
        self.collection.add(
            ids=all_ids,
            documents=all_texts,
            metadatas=all_metadatas,
            embeddings=embeddings
        )
        
        print(f"Successfully added {total_chunks} chunks to vector database")
        
        return {
            "status": "success",
            "total_chunks": total_chunks,
            "total_documents": len(documents)
        }
    
    def search(self, query: str, top_k: int = 3, filter_metadata: Optional[Dict] = None) -> List[Dict]:
        """
        Search for relevant documents using semantic similarity
        
        Args:
            query: Search query text
            top_k: Number of results to return
            filter_metadata: Optional metadata filters (e.g., {"source": "manual"})
            
        Returns:
            List of relevant document chunks with scores
        """
        if not query or not query.strip():
            return []
        
        # Generate query embedding using transformer
        query_embedding = self.embedding_model.encode(
            query,
            convert_to_numpy=True
        ).tolist()
        
        # Search in ChromaDB
        where = filter_metadata if filter_metadata else None
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where
        )
        
        # Format results
        retrieved_docs = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i in range(len(results['ids'][0])):
                retrieved_docs.append({
                    "id": results['ids'][0][i],
                    "text": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                    "distance": results['distances'][0][i] if results.get('distances') else None,
                    "score": 1 - results['distances'][0][i] if results.get('distances') else None
                })
        
        return retrieved_docs
    
    def get_context(self, query: str, top_k: int = 3, filter_metadata: Optional[Dict] = None) -> str:
        """
        Get formatted context string from retrieved documents
        
        Args:
            query: Search query
            top_k: Number of documents to retrieve
            filter_metadata: Optional metadata filters
            
        Returns:
            Formatted context string for RAG
        """
        results = self.search(query, top_k=top_k, filter_metadata=filter_metadata)
        
        if not results:
            return ""
        
        context_parts = []
        for idx, doc in enumerate(results, 1):
            context_parts.append(f"[Document {idx}]\n{doc['text']}\n")
        
        return "\n".join(context_parts)
    
    def delete_documents(self, ids: List[str] = None, where: Dict = None) -> Dict:
        """
        Delete documents from the vector database
        
        Args:
            ids: List of document IDs to delete (optional)
            where: Metadata filter for deletion (optional)
            
        Returns:
            Status dict
        """
        if ids:
            self.collection.delete(ids=ids)
        elif where:
            self.collection.delete(where=where)
        else:
            return {"status": "error", "message": "Either ids or where filter required"}
        
        return {"status": "success", "message": "Documents deleted"}
    
    def get_stats(self) -> Dict:
        """Get statistics about the vector database"""
        count = self.collection.count()
        return {
            "total_chunks": count,
            "embedding_dimension": self.embedding_dim,
            "model_name": str(self.embedding_model)
        }
    
    def clear_collection(self) -> Dict:
        """Clear all documents from the collection"""
        try:
            # Delete collection and recreate
            collection_name = self.collection.name
            self.client.delete_collection(name=collection_name)
            self.collection = self.client.create_collection(
                name=collection_name,
                metadata={"description": "Dev Chatbot RAG Collection"}
            )
            return {"status": "success", "message": "Collection cleared"}
        except Exception as e:
            return {"status": "error", "message": str(e)}


# Global RAG service instance
_rag_service = None

def get_rag_service() -> RAGService:
    """Get or create global RAG service instance"""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service

