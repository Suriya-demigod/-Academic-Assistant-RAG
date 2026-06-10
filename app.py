"""
app.py – Flask application for the Engineering Study Assistant.

Routes:
    GET  /        → main page (index.html)
    POST /upload  → upload and process documents
    POST /ask     → ask a question and get a RAG-based answer
"""

import os
import logging
from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    flash,
)
from werkzeug.utils import secure_filename

import config
from utils import allowed_file, process_file
from models import add_documents, retrieve_context, generate_answer

# ──────────────────────────────────────────────
# Logging
# ──────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Flask app
# ──────────────────────────────────────────────
app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY
app.config["UPLOAD_FOLDER"] = config.UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = config.MAX_CONTENT_LENGTH


# ──────────────────────────────────────────────
# Routes
# ──────────────────────────────────────────────

@app.route("/")
def index():
    """Render the main page."""
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    """Handle document upload and processing."""
    subject = request.form.get("subject", "").strip()
    if not subject:
        return jsonify({"success": False, "error": "Please enter a subject name."}), 400

    files = request.files.getlist("files")
    if not files or all(f.filename == "" for f in files):
        return jsonify({"success": False, "error": "No files selected."}), 400

    results = []
    total_chunks = 0

    for file in files:
        if file.filename == "":
            continue

        if not allowed_file(file.filename):
            results.append({
                "filename": file.filename,
                "status": "skipped",
                "reason": "Unsupported file type",
            })
            continue

        # Save to upload folder
        filename = secure_filename(file.filename)
        # Avoid overwriting – prefix with a short uuid fragment
        unique_name = f"{os.urandom(4).hex()}_{filename}"
        filepath = os.path.join(config.UPLOAD_FOLDER, unique_name)
        file.save(filepath)

        try:
            # Extract text + images, chunk text
            chunks, image_paths = process_file(filepath)

            if not chunks:
                results.append({
                    "filename": file.filename,
                    "status": "warning",
                    "reason": "No text content could be extracted",
                    "chunks": 0,
                })
                continue

            # Store in ChromaDB
            stored = add_documents(
                subject=subject,
                chunks=chunks,
                source_filename=file.filename,
                image_paths=image_paths,
            )
            total_chunks += stored
            results.append({
                "filename": file.filename,
                "status": "success",
                "chunks": stored,
                "images": len(image_paths),
            })

        except Exception as exc:
            logger.error("Error processing %s: %s", file.filename, exc)
            results.append({
                "filename": file.filename,
                "status": "error",
                "reason": str(exc),
            })

    return jsonify({
        "success": True,
        "subject": subject,
        "total_chunks": total_chunks,
        "files": results,
    })


@app.route("/ask", methods=["POST"])
def ask():
    """Handle a student question via the RAG pipeline."""
    data = request.get_json(silent=True) or {}
    subject = data.get("subject", "").strip()
    question = data.get("question", "").strip()

    if not subject:
        return jsonify({"success": False, "error": "Please enter a subject name."}), 400
    if not question:
        return jsonify({"success": False, "error": "Please enter a question."}), 400

    try:
        # Retrieve relevant context
        context = retrieve_context(subject, question)
        chunks = context.get("chunks", [])
        sources = context.get("sources", [])
        images = context.get("images", [])

        # Generate answer
        answer = generate_answer(question, chunks)

        return jsonify({
            "success": True,
            "answer": answer,
            "sources": sources,
            "images": images,
            "chunks_used": len(chunks),
        })

    except Exception as exc:
        logger.error("Error answering question: %s", exc)
        return jsonify({
            "success": False,
            "error": f"Error: {exc}. Please make sure Ollama is running.",
        }), 500


# ──────────────────────────────────────────────
# Entry point
# ──────────────────────────────────────────────
if __name__ == "__main__":
    logger.info("Starting Engineering Study Assistant on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=config.DEBUG)
