# Nexus AI 🧠

**Nexus AI** is an advanced, context-aware conversational agent designed to act as your intelligent workspace assistant. By integrating state-of-the-art Retrieval-Augmented Generation (RAG) with a dynamic intent-routing architecture, Nexus AI seamlessly transitions between analyzing uploaded documents, answering general knowledge queries, performing web searches, and even generating images.

## 🚀 Key Capabilities

- 🧠 **Multi-Agent Planner:** Dynamically routes requests between RAG, Web Search, Image Generation, and General Knowledge.
- 📚 **Advanced RAG Pipeline:** Semantic search and reasoning over uploaded PDFs, DOCX, and TXT files using ChromaDB, Hybrid retrieval, and Source attribution.
- 📄 **Document Intelligence:** Purpose-built workflows for Resume Review, Internship Reports, Research Papers, PDFs, DOCX, and TXT files.
- 🌐 **Real-Time Web Search:** Autonomous web querying for current events and live data using Tavily.
- 🎨 **In-Chat Image Generation:** Seamless creation of visual assets directly within the conversational interface.
- 💾 **Contextual Memory:** Maintains conversational context within active sessions and supports extensible memory architecture.
- ⚡ **Streaming Responses:** Ultra low-latency streaming text generation.
- ⚖️ **Multi-document Comparison & Summarization:** Effortlessly cross-reference and summarize multiple uploaded documents within a secure workspace.

## 🏗️ Architecture Flow

```mermaid
graph TD
    A[User] --> B[Frontend React]
    B --> C[FastAPI Backend]
    C --> D[Multi-Agent Planner]
    
    D --> E[RAG Pipeline]
    D --> F[Web Search]
    D --> G[Image Tool]
    D --> H[General LLM]
    
    E --> I[(ChromaDB)]
    E --> J[BGE-M3 Embeddings & Reranker]
    
    D --> K[(MongoDB)]
```

## ⚙️ Architecture Components

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Frontend** | React, Vite, TypeScript | Responsive chat UI, file dropzones, real-time tool traces |
| **Orchestrator** | FastAPI (Python) | High-performance async API server |
| **Planner** | LangGraph / Agents | Central brain for NLP classification and agentic workflow execution |
| **Vector Engine** | ChromaDB | High-performance embedding storage and semantic retrieval |
| **Embeddings** | BGE-M3 | State-of-the-art dense semantic text embeddings |
| **Cross Encoder** | BAAI/bge-reranker | High-accuracy hybrid retrieval reranking |
| **Data Layer** | MongoDB | Persistence for sessions, conversation history, and user metadata |
| **Inference** | Groq (LLaMA 3.1) | Ultra low-latency Large Language Model API |

## 💻 Tech Stack

- **Frontend:** React, TypeScript, Tailwind CSS, Vite, Framer Motion
- **Backend Core:** Python 3.10+, FastAPI, PyMongo, Pydantic
- **AI & NLP:** LangChain, LangGraph, Sentence Transformers, HuggingFace
- **RAG & Search:** ChromaDB, BAAI/bge-reranker, Tavily
- **Document Processing:** PyMuPDF, python-docx, ReportLab
- **Infrastructure:** Docker, Docker Compose


## 📂 Project Structure

```text
backend/
│
├── app/
│   ├── ai/             # Intent Classifier, Prompts, and Agentic Tools
│   ├── api/            # FastAPI Routes & Endpoints
│   ├── core/           # Security and Configurations
│   ├── domain/         # Pydantic Models and Schemas
│   ├── rag/            # Vectorstore, Embeddings, Reranker, and Retrieval
│   ├── repositories/   # DB Access (Memory, Workspaces)
│   └── services/       # Multi-Agent Planner and Orchestration
├── requirements.txt
└── Dockerfile
```

## 🛠️ Installation & Setup

### Prerequisites
*   Node.js (v18+)
*   Python (3.10+)
*   Docker & Docker Compose (Optional, but recommended for MongoDB/ChromaDB)

### 1. Environment Variables
Create a `.env` file in the `backend/` directory:
```env
# Backend Configuration
MONGODB_URI=mongodb://localhost:27017
GROQ_API_KEY=your_groq_api_key_here
TAVILY_API_KEY=your_tavily_api_key_here
FRONTEND_URL=http://localhost:5173

# Security
SECRET_KEY=your_super_secret_jwt_key
```

### 2. Running the Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 3. Running the Frontend
Open a new terminal window:
```bash
cd frontend
npm install
npm run dev
```
The application will be available at `http://localhost:5173`.

### 4. Running via Docker (Alternative)
You can spin up the entire stack, including MongoDB, using Docker Compose:
```bash
docker-compose up -d --build
```

## 🌐 API Endpoints (Core)
*   `POST /api/v1/sessions/{id}/chat/stream` - Core websocket-like streaming endpoint for the AI Orchestrator.
*   `POST /api/v1/workspaces/{id}/documents` - Upload and index documents into the vector database.
*   `GET /api/v1/sessions` - Retrieve historical chat sessions.

## 🔮 Future Improvements
*   **Multi-Modal Chat:** Support for analyzing uploaded images directly.
*   **Local LLM Support:** Integration with Ollama for fully air-gapped, privacy-first inference.
*   **Advanced Data Analytics:** Add dynamic Python execution for plotting and data science tasks.


