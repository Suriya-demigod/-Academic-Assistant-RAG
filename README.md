<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-3.1-000000?style=for-the-badge&logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/Ollama-Local_LLM-FF6F00?style=for-the-badge&logo=ollama&logoColor=white" />
  <img src="https://img.shields.io/badge/ChromaDB-Vector_Store-4A154B?style=for-the-badge" />
</p>

# 📚 Academic Assistant — RAG

> A fully offline, local RAG-powered study platform that lets students upload their study materials, ask questions, and receive accurate answers sourced directly from their own documents.

---

## ✨ Features

- **100% Offline** — No external APIs; everything runs locally via Ollama and ChromaDB
- **Multi-Format Support** — Upload PDF, DOCX, PPTX, TXT, and image files (JPG/PNG)
- **Smart Chunking** — Documents are split into overlapping chunks for precise retrieval
- **Vector Search** — ChromaDB stores embeddings and retrieves the most relevant context
- **LLM-Powered Answers** — Generates structured, exam-ready answers using Gemma 3 via Ollama
- **Source Attribution** — Every answer references the exact documents it was derived from
- **Image Extraction** — Automatically extracts and displays diagrams from uploaded documents
- **Subject Isolation** — Each subject maintains its own vector collection for organized retrieval
- **Hallucination Guard** — Strictly prompted to answer only from uploaded context

---

## 🏗️ Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────┐     ┌──────────┐
│  Upload Docs │────▶│ Extract Text │────▶│  Chunk   │────▶│ ChromaDB │
│  (PDF/DOCX/  │     │  & Images    │     │ (overlap)│     │ (embed)  │
│   PPTX/TXT)  │     └──────────────┘     └──────────┘     └────┬─────┘
└─────────────┘                                                  │
                                                                 │
┌─────────────┐     ┌──────────────┐     ┌──────────┐           │
│  Ask Question│────▶│ Embed Query  │────▶│ Retrieve │◀──────────┘
└─────────────┘     └──────────────┘     │ Top-K    │
                                         └────┬─────┘
                                              │
                                         ┌────▼─────┐     ┌──────────┐
                                         │  Ollama  │────▶│ Structured│
                                         │ (Gemma 3)│     │  Answer   │
                                         └──────────┘     └──────────┘
```

### RAG Pipeline Steps

| Step | Description |
|:----:|-------------|
| 1 | Upload and parse documents (PDF, DOCX, PPTX, TXT, images) |
| 2 | Extract text content and embedded images |
| 3 | Chunk text into overlapping segments (configurable size & overlap) |
| 4 | Generate embeddings using ChromaDB's built-in model (all-MiniLM-L6-v2) |
| 5 | Store embeddings in ChromaDB (persistent, local) |
| 6 | Convert student question to embedding |
| 7 | Retrieve top-K most relevant chunks |
| 8 | Send context + question to Gemma 3 via Ollama |
| 9 | Return structured answer with source references |

---

## 📋 Prerequisites

- **Python 3.10+**
- **Ollama** — [Install Ollama](https://ollama.com/download)
- **Gemma 3 model** pulled in Ollama

### Verify Ollama Setup

```bash
# Check installed models
ollama list

# If Gemma 3 is not listed, pull it:
ollama pull gemma3:12b
```

---

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Suriya-demigod/-Academic-Assistant-RAG.git
cd -Academic-Assistant-RAG
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Start Ollama (if not already running)

```bash
ollama serve
```

### 4. Launch the Application

```bash
python app.py
```

### 5. Open in Browser

Navigate to **http://127.0.0.1:5000**

---

## 📖 Usage

1. **Enter a Subject** — Type your course name (e.g., "Data Structures", "VLSI Design")
2. **Upload Materials** — Drag-and-drop or browse for files (PDF, DOCX, PPTX, TXT, or images)
3. **Wait for Processing** — The system extracts text, chunks it, and stores embeddings
4. **Ask Questions** — Type a question in the search box
5. **Get Answers** — Receive structured, exam-ready answers with source references

---

## 📁 Project Structure

```
Academic-Assistant-RAG/
├── app.py                  # Flask application and API routes
├── config.py               # Centralized configuration
├── models.py               # RAG pipeline (ChromaDB + Ollama integration)
├── utils.py                # Document parsing, text extraction, and chunking
├── requirements.txt        # Python dependencies
├── .gitignore              # Git ignore rules
├── README.md               # Documentation
├── static/
│   ├── css/style.css       # UI styling (glassmorphism dark theme)
│   ├── js/script.js        # Client-side interactivity
│   └── extracted/          # Auto-generated: extracted images from documents
├── templates/
│   ├── index.html          # Main page
│   └── results.html        # Results page
├── uploads/                # Auto-generated: uploaded files
└── chroma_db/              # Auto-generated: persistent vector database
```

---

## ⚙️ Configuration

All configurable parameters are centralized in [`config.py`](config.py):

| Parameter | Default | Description |
|-----------|---------|-------------|
| `OLLAMA_MODEL` | `gemma3:12b` | Ollama model used for answer generation |
| `CHUNK_SIZE` | `1000` | Characters per text chunk |
| `CHUNK_OVERLAP` | `100` | Overlap between consecutive chunks |
| `TOP_K` | `8` | Number of chunks retrieved per query |
| `MAX_CONTENT_LENGTH` | `50 MB` | Maximum upload file size |
| `ALLOWED_EXTENSIONS` | `pdf, docx, pptx, txt, jpg, jpeg, png` | Supported file types |

---

## 🛠️ Troubleshooting

| Problem | Solution |
|---------|----------|
| `ConnectionRefusedError` | Ensure Ollama is running — `ollama serve` |
| Model not found | Pull the model — `ollama pull gemma3:12b` |
| Import errors | Reinstall dependencies — `pip install -r requirements.txt` |
| OCR not working | Install [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (optional) |
| Large file timeout | Increase `MAX_CONTENT_LENGTH` in `config.py` |

---

## 📜 Tech Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3.10+ |
| **Web Framework** | Flask |
| **LLM Runtime** | Ollama |
| **LLM Model** | Gemma 3 |
| **Vector Database** | ChromaDB (persistent, local) |
| **Embeddings** | all-MiniLM-L6-v2 (ChromaDB built-in) |
| **Document Parsing** | PyPDF2, python-docx, python-pptx, Pillow |
| **OCR** | pytesseract (optional) |
| **Frontend** | Vanilla HTML/CSS/JS with glassmorphism design |

---

## 🔒 Key Behaviors

- **Grounded answers only** — The LLM is strictly prompted to answer from uploaded context only
- **"Not found" fallback** — If the answer isn't in the materials, the system responds: *"Answer not found in the uploaded study materials."*
- **No external dependencies** — Everything runs locally; no API keys needed
- **Subject isolation** — Each subject maintains its own ChromaDB collection

---

## 👤 Author

**Suriya**

- GitHub: [@Suriya-demigod](https://github.com/Suriya-demigod)
