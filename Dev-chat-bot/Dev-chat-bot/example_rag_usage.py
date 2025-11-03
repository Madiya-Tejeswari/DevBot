"""
Example script demonstrating RAG usage with the Dev Chatbot

This script shows how to:
1. Add documents to the knowledge base
2. Search the knowledge base
3. Chat with RAG enabled
"""

import requests
import json

BASE_URL = "http://localhost:8000"

def add_documents():
    """Add sample documents to the knowledge base"""
    print("📚 Adding documents to knowledge base...")
    
    documents = [
        {
            "id": "docker_intro",
            "text": """
            Docker is a platform that uses OS-level virtualization to deliver software in packages called containers.
            Containers are isolated from one another and bundle their own software, libraries, and configuration files.
            Docker containers can be easily deployed, scaled, and managed. Common Docker commands include:
            - docker build: Build an image from a Dockerfile
            - docker run: Run a container from an image
            - docker ps: List running containers
            - docker stop: Stop a running container
            """,
            "metadata": {"source": "manual", "topic": "docker", "type": "tutorial"}
        },
        {
            "id": "kubernetes_basics",
            "text": """
            Kubernetes (K8s) is an open-source container orchestration system for automating deployment,
            scaling, and management of containerized applications. Key concepts include:
            - Pods: Smallest deployable units in Kubernetes
            - Services: Abstract way to expose an application running on pods
            - Deployments: Manage replica sets and provide declarative updates
            - Namespaces: Virtual clusters within a physical cluster
            Common kubectl commands: kubectl get pods, kubectl apply, kubectl describe
            """,
            "metadata": {"source": "manual", "topic": "kubernetes", "type": "tutorial"}
        },
        {
            "id": "terraform_aws",
            "text": """
            Terraform is an Infrastructure as Code (IaC) tool that lets you define and provision data center
            infrastructure using a declarative configuration language. For AWS, you need to:
            1. Configure the AWS provider
            2. Define resources (EC2, S3, etc.)
            3. Run terraform init, plan, and apply
            Example resource: aws_instance for EC2, aws_s3_bucket for S3 storage.
            """,
            "metadata": {"source": "manual", "topic": "terraform", "type": "tutorial"}
        },
        {
            "id": "ci_cd_github_actions",
            "text": """
            GitHub Actions is a CI/CD platform that allows you to automate workflows. Workflows are defined
            in YAML files in .github/workflows directory. Key concepts:
            - Jobs: Set of steps that run on the same runner
            - Steps: Individual tasks that run commands
            - Actions: Reusable units of code
            Common workflow triggers: push, pull_request, schedule
            You can use actions from the marketplace or create custom ones.
            """,
            "metadata": {"source": "manual", "topic": "ci_cd", "type": "tutorial"}
        }
    ]
    
    response = requests.post(
        f"{BASE_URL}/rag/add-documents",
        json={"documents": documents, "chunk_size": 500}
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✅ Successfully added {result['total_chunks']} chunks from {result['total_documents']} documents")
        return True
    else:
        print(f"❌ Error: {response.text}")
        return False

def search_knowledge_base(query: str, top_k: int = 3):
    """Search the knowledge base for relevant documents"""
    print(f"\n🔍 Searching for: '{query}'...")
    
    response = requests.post(
        f"{BASE_URL}/rag/search",
        json={"query": query, "top_k": top_k}
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"Found {result['count']} relevant documents:\n")
        for idx, doc in enumerate(result['results'], 1):
            print(f"{idx}. Score: {doc.get('score', 0):.3f}")
            print(f"   Topic: {doc.get('metadata', {}).get('topic', 'N/A')}")
            print(f"   Text: {doc['text'][:150]}...\n")
        return result['results']
    else:
        print(f"❌ Error: {response.text}")
        return []

def chat_with_rag(message: str, mode: str = "developer", include_sources: bool = False):
    """Send a chat message with RAG enabled"""
    print(f"\n💬 Chatting with RAG enabled: '{message}'...")
    
    response = requests.post(
        f"{BASE_URL}/chat",
        json={
            "message": message,
            "mode": mode,
            "use_rag": True,
            "include_sources": include_sources,
            "history": []
        }
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"\n🤖 Response ({result['mode']} mode, RAG: {result['rag_enabled']}, Sources: {result['sources_count']}):")
        print(f"\n{result['reply']}\n")
        
        if include_sources and result.get('sources'):
            print("📄 Sources:")
            for idx, source in enumerate(result['sources'], 1):
                print(f"  {idx}. Score: {source['score']:.3f}")
                print(f"     {source['text']}\n")
        
        return result
    else:
        print(f"❌ Error: {response.text}")
        return None

def get_rag_stats():
    """Get RAG service statistics"""
    print("\n📊 RAG Service Statistics:")
    response = requests.get(f"{BASE_URL}/rag/stats")
    
    if response.status_code == 200:
        stats = response.json()
        print(json.dumps(stats, indent=2))
        return stats
    else:
        print(f"❌ Error: {response.text}")
        return None

def main():
    """Main example flow"""
    print("=" * 60)
    print("RAG Usage Example for Dev Chatbot")
    print("=" * 60)
    
    # Check if server is running
    try:
        health = requests.get(f"{BASE_URL}/health")
        if health.status_code != 200:
            print("❌ Server is not responding. Please start the server first with: python app.py")
            return
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Please start the server first with: python app.py")
        return
    
    # Step 1: Add documents
    if not add_documents():
        print("Failed to add documents. Exiting.")
        return
    
    # Step 2: Get statistics
    get_rag_stats()
    
    # Step 3: Search examples
    search_knowledge_base("How to use Docker containers?")
    search_knowledge_base("What is Kubernetes?", top_k=2)
    
    # Step 4: Chat with RAG
    chat_with_rag(
        "How do I deploy a Docker container?",
        mode="developer",
        include_sources=True
    )
    
    chat_with_rag(
        "Explain Kubernetes pods",
        mode="developer"
    )
    
    print("\n" + "=" * 60)
    print("Example completed!")
    print("=" * 60)

if __name__ == "__main__":
    main()

