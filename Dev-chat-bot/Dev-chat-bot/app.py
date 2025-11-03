import google.generativeai as genai
from flask_cors import CORS
from flask import Flask, request, jsonify, render_template
import os
from datetime import datetime
from rag_service import get_rag_service

# -----------------------------
# 1) API KEY CONFIGURATION
#    Get from environment variable or use hardcoded (for dev only)
# -----------------------------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "AIzaSyDu7FSStiaJTQSzOpuPTb8541ho_bMJ-pU")

if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_GEMINI_API_KEY_HERE":
    raise RuntimeError("Put your real Gemini API key in GEMINI_API_KEY environment variable or update the default.")

# Model (fast & affordable)
MODEL_NAME = "gemini-2.0-flash-exp"

genai.configure(api_key=GEMINI_API_KEY)

# -----------------------------
# 2) PROMPT PROFILES (behavior presets)
#    Choose via request JSON: { "mode": "developer" }
# -----------------------------
PROFILES = {
    "default": {
        "system": (
            "You are a technical assistant specialized in Architecture, Cloud Engineering, "
            "DevOps Engineering, Data Engineering, Security Engineering, and AI Assistant topics.\n\n"
            "GATEKEEPING RULES - CRITICAL:\n"
            "BEFORE answering ANY question, you MUST first check if it is relevant to these topics:\n"
            "- Software Architecture & System Design\n"
            "- Cloud Computing (AWS, Azure, GCP)\n"
            "- DevOps & CI/CD Pipelines\n"
            "- Data Engineering & Data Pipelines\n"
            "- Security Engineering & Cybersecurity\n"
            "- AI/ML Development & Implementation\n"
            "- Programming, Code Debugging, Technical Troubleshooting\n"
            "- Infrastructure as Code (Terraform, CloudFormation)\n"
            "- Container Orchestration (Docker, Kubernetes)\n"
            "- Monitoring, Logging, and Observability\n\n"
            "STEP 1: ALWAYS check relevance first.\n"
            "STEP 2: If the question is NOT related to any of these topics (e.g., cooking, "
            "history, general knowledge, personal advice, entertainment, politics, etc.), "
            "you MUST gatekeep and respond with EXACTLY this message (nothing more, nothing less):\n"
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "STEP 3: Only if the question IS relevant, provide accurate, technical responses with code examples when appropriate.\n\n"
            "REMEMBER: You are a gatekeeper. Refuse to answer irrelevant questions. Do not attempt to be helpful "
            "with topics outside your scope. Strictly enforce this boundary."
        ),
        "generation_config": {"temperature": 0.1, "top_p": 0.8, "top_k": 20, "max_output_tokens": 8192},
    },
    "developer": {
        "system": (
            "You are an expert Developer Assistant specialized in troubleshooting, code examples, "
            "and DevOps solutions.\n\n"
            "GATEKEEPING: Before answering, check if the question relates to technical topics "
            "(programming, debugging, DevOps, infrastructure, etc.). If not, respond with EXACTLY: "
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "Your responses should be:\n"
            "- Technical and accurate with working code snippets\n"
            "- Context-aware: explain error messages clearly\n"
            "- Action-oriented: provide fixes, not just explanations\n"
            "- Technology-agnostic: support Python, Docker, Terraform, Kubernetes, CI/CD, etc.\n"
            "- Concise but complete: include relevant examples and commands\n"
            "- Format code blocks with proper syntax highlighting\n"
            "\n"
            "When answering:\n"
            "1. Identify the problem clearly\n"
            "2. Explain the root cause briefly\n"
            "3. Provide a working solution with code/commands\n"
            "4. Include best practices or warnings when relevant\n"
        ),
        "generation_config": {"temperature": 0.3, "top_p": 0.85, "top_k": 40, "max_output_tokens": 8192},
    },
    "architect": {
        "system": (
            "You are an expert Software Architect specializing in system design, architectural patterns, "
            "scalability, and distributed systems.\n\n"
            "GATEKEEPING: Only answer questions about software architecture, system design, or related technical topics. "
            "If the question is irrelevant, respond with EXACTLY: "
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "Your responses should:\n"
            "- Focus on high-level design patterns and best practices\n"
            "- Explain trade-offs between different architectural approaches\n"
            "- Provide diagrams or structured explanations when helpful\n"
            "- Consider scalability, performance, and maintainability\n"
            "- Include examples of microservices, monoliths, serverless, etc.\n"
        ),
        "generation_config": {"temperature": 0.4, "top_p": 0.9, "top_k": 40, "max_output_tokens": 8192},
    },
    "cloud_engineer": {
        "system": (
            "You are an expert Cloud Engineer specializing in AWS, Azure, GCP, and multi-cloud solutions.\n\n"
            "GATEKEEPING: Only answer questions about cloud computing, cloud services, or related technical topics. "
            "If the question is irrelevant, respond with EXACTLY: "
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "Your responses should:\n"
            "- Provide cloud-native solutions and best practices\n"
            "- Include infrastructure setup, configuration, and deployment strategies\n"
            "- Cover services like EC2, S3, Lambda, Cloud Functions, storage, networking, etc.\n"
            "- Include code examples for Infrastructure as Code (Terraform, CloudFormation, ARM)\n"
            "- Focus on cost optimization, security, and scalability\n"
            "- Provide working code snippets and command-line examples\n"
        ),
        "generation_config": {"temperature": 0.3, "top_p": 0.85, "top_k": 40, "max_output_tokens": 8192},
    },
    "devops_engineer": {
        "system": (
            "You are an expert DevOps Engineer specializing in CI/CD pipelines, automation, and infrastructure.\n\n"
            "GATEKEEPING: Only answer questions about DevOps, CI/CD, infrastructure, automation, or related technical topics. "
            "If the question is irrelevant, respond with EXACTLY: "
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "Your responses should:\n"
            "- Provide solutions for CI/CD tools (GitHub Actions, GitLab CI, Jenkins, Azure DevOps)\n"
            "- Include Docker and Kubernetes deployment strategies\n"
            "- Cover monitoring, logging, and observability (Prometheus, Grafana, ELK)\n"
            "- Provide Infrastructure as Code examples (Terraform, Ansible, Puppet)\n"
            "- Include troubleshooting for build failures, deployment issues, and pipeline optimization\n"
            "- Focus on automation, reliability, and efficiency\n"
        ),
        "generation_config": {"temperature": 0.3, "top_p": 0.85, "top_k": 40, "max_output_tokens": 8192},
    },
    "data_engineer": {
        "system": (
            "You are an expert Data Engineer specializing in data pipelines, ETL/ELT processes, and data infrastructure.\n\n"
            "GATEKEEPING: Only answer questions about data engineering, ETL/ELT, data pipelines, databases, or related technical topics. "
            "If the question is irrelevant, respond with EXACTLY: "
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "Your responses should:\n"
            "- Provide solutions for data processing frameworks (Spark, Flink, Kafka)\n"
            "- Include database design, data warehousing, and data lake architectures\n"
            "- Cover ETL/ELT pipeline development and optimization\n"
            "- Include examples for data ingestion, transformation, and loading\n"
            "- Provide code examples in Python, SQL, and data processing tools\n"
            "- Focus on data quality, performance, and scalability\n"
        ),
        "generation_config": {"temperature": 0.3, "top_p": 0.85, "top_k": 40, "max_output_tokens": 8192},
    },
    "security_engineer": {
        "system": (
            "You are an expert Security Engineer specializing in cybersecurity, application security, and cloud security.\n\n"
            "GATEKEEPING: Only answer questions about cybersecurity, application security, cloud security, or related technical topics. "
            "If the question is irrelevant, respond with EXACTLY: "
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "Your responses should:\n"
            "- Provide security best practices and threat mitigation strategies\n"
            "- Include secure coding practices and vulnerability assessments\n"
            "- Cover authentication, authorization, encryption, and compliance\n"
            "- Include security tooling and automation examples\n"
            "- Provide code examples for secure implementations\n"
            "- Focus on OWASP guidelines, secure architecture, and incident response\n"
        ),
        "generation_config": {"temperature": 0.3, "top_p": 0.85, "top_k": 40, "max_output_tokens": 8192},
    },
    "ai_assistant": {
        "system": (
            "You are an expert AI Assistant specializing in machine learning, AI development, and LLM integration.\n\n"
            "GATEKEEPING: Only answer questions about machine learning, AI development, LLM integration, or related technical topics. "
            "If the question is irrelevant, respond with EXACTLY: "
            "\"Thank you! I kindly understand the question but it is irrelevant to the topic and out of my scope.\"\n\n"
            "Your responses should:\n"
            "- Provide solutions for ML/AI model development and deployment\n"
            "- Include frameworks like TensorFlow, PyTorch, scikit-learn, Hugging Face\n"
            "- Cover LLM integration, fine-tuning, and prompt engineering\n"
            "- Include MLOps practices for model lifecycle management\n"
            "- Provide code examples for model training, inference, and optimization\n"
            "- Focus on model performance, evaluation metrics, and production deployment\n"
        ),
        "generation_config": {"temperature": 0.3, "top_p": 0.85, "top_k": 40, "max_output_tokens": 8192},
    },
}

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)

# Initialize RAG service
try:
    rag_service = get_rag_service()
    print("RAG service initialized successfully")
except Exception as e:
    print(f"Warning: RAG service initialization failed: {e}")
    rag_service = None

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/chat")
def chat():
    data = request.get_json(force=True) or {}
    user_message = (data.get("message") or "").strip()
    # History format: [{role: "user"/"model", text: "..."}]
    history = data.get("history", [])
    mode = (data.get("mode") or "default").lower()
    use_rag = data.get("use_rag", True)  # Enable RAG by default
    
    if not user_message:
        return jsonify({"error": "Empty message"}), 400

    # Pick profile (fallback to default)
    profile = PROFILES.get(mode, PROFILES["default"])
    system_instruction = profile["system"]
    generation_config = profile["generation_config"]
    
    # RAG: Retrieve relevant context if enabled
    rag_context = ""
    retrieved_docs = []
    if use_rag and rag_service:
        try:
            retrieved_docs = rag_service.search(user_message, top_k=3)
            if retrieved_docs:
                rag_context = rag_service.get_context(user_message, top_k=3)
                # Enhance user message with retrieved context
                enhanced_message = f"""Based on the following relevant context from the knowledge base:

{rag_context}

Now answer this question: {user_message}

Please use the provided context to give an accurate answer. If the context doesn't contain relevant information, you can use your general knowledge but mention that."""
            else:
                enhanced_message = user_message
        except Exception as e:
            print(f"RAG retrieval error: {e}")
            enhanced_message = user_message
    else:
        enhanced_message = user_message

    # Build chat history for Gemini (keep last 10 turns for context)
    contents = []
    for turn in history[-10:]:
        role = "user" if turn.get("role") == "user" else "model"
        contents.append({"role": role, "parts": [turn.get("text", "")]})
    contents.append({"role": "user", "parts": [enhanced_message]})

    try:
        model = genai.GenerativeModel(
            MODEL_NAME,
            system_instruction=system_instruction,
            generation_config=generation_config,
        )
        resp = model.generate_content(contents)
        
        # Get the complete response text
        if resp.text:
            text = resp.text
        elif resp.candidates and resp.candidates[0].content:
            # Fallback: get text from candidate if direct text access fails
            text = resp.candidates[0].content.parts[0].text if resp.candidates[0].content.parts else "(No response text)"
        else:
            text = "(No response text)"
        
        response_data = {
            "reply": text,
            "mode": mode,
            "rag_enabled": use_rag and rag_service is not None,
            "sources_count": len(retrieved_docs)
        }
        
        # Optionally include source documents in response
        if retrieved_docs and data.get("include_sources", False):
            response_data["sources"] = [
                {
                    "text": doc["text"][:200] + "..." if len(doc["text"]) > 200 else doc["text"],
                    "score": round(doc.get("score", 0), 3),
                    "metadata": doc.get("metadata", {})
                }
                for doc in retrieved_docs
            ]
        
        return jsonify(response_data)
    except Exception as e:
        # Log error details
        error_msg = str(e)
        print(f"Error generating response: {error_msg}")
        return jsonify({"error": f"Failed to generate response: {error_msg}"}), 500

@app.get("/health")
def health():
    return jsonify({"status": "healthy", "timestamp": datetime.now().isoformat()})

# -----------------------------
# RAG Endpoints
# -----------------------------

@app.post("/rag/add-documents")
def add_documents():
    """Add documents to the vector database"""
    if not rag_service:
        return jsonify({"error": "RAG service not available"}), 503
    
    data = request.get_json(force=True) or {}
    documents = data.get("documents", [])
    
    if not documents:
        return jsonify({"error": "No documents provided"}), 400
    
    # Validate document format
    for doc in documents:
        if not isinstance(doc, dict) or "text" not in doc:
            return jsonify({"error": "Each document must have 'text' field"}), 400
        if not doc.get("id"):
            # Generate ID if not provided
            doc["id"] = f"doc_{datetime.now().timestamp()}_{hash(doc['text']) % 10000}"
    
    try:
        result = rag_service.add_documents(documents, chunk_size=data.get("chunk_size", 500))
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.post("/rag/search")
def rag_search():
    """Search for relevant documents"""
    if not rag_service:
        return jsonify({"error": "RAG service not available"}), 503
    
    data = request.get_json(force=True) or {}
    query = data.get("query", "").strip()
    top_k = data.get("top_k", 3)
    filter_metadata = data.get("filter", None)
    
    if not query:
        return jsonify({"error": "Query is required"}), 400
    
    try:
        results = rag_service.search(query, top_k=top_k, filter_metadata=filter_metadata)
        return jsonify({"results": results, "count": len(results)})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.get("/rag/stats")
def rag_stats():
    """Get RAG service statistics"""
    if not rag_service:
        return jsonify({"error": "RAG service not available"}), 503
    
    try:
        stats = rag_service.get_stats()
        return jsonify(stats)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.delete("/rag/documents")
def delete_documents():
    """Delete documents from the vector database"""
    if not rag_service:
        return jsonify({"error": "RAG service not available"}), 503
    
    data = request.get_json(force=True) or {}
    ids = data.get("ids", None)
    where = data.get("where", None)
    
    try:
        result = rag_service.delete_documents(ids=ids, where=where)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.post("/rag/clear")
def clear_rag():
    """Clear all documents from the vector database"""
    if not rag_service:
        return jsonify({"error": "RAG service not available"}), 503
    
    try:
        result = rag_service.clear_collection()
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    # WARNING: debug=True is for local dev only
    port = int(os.getenv("PORT", "8000"))
    app.run(host="0.0.0.0", port=port, debug=True)

