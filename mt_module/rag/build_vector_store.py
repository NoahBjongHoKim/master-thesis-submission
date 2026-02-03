import os
from pathlib import Path
import typer
from loguru import logger
from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from mt_module.config import PROJ_ROOT

app = typer.Typer()

@app.command()
def build_vector_store(
    pdf_dir: Path = typer.Option(..., help="Directory containing PDF files."),
    vector_store_path: Path = typer.Option(..., help="Path to save the FAISS vector store."),
    chunk_size: int = typer.Option(1000, help="Size of text chunks."),
    chunk_overlap: int = typer.Option(200, help="Overlap between text chunks."),
    embedding_model_name: str = typer.Option("all-MiniLM-L6-v2", help="The Hugging Face model to use for embeddings.")
):
    """
    Builds a FAISS vector store from PDF documents.
    """
    logger.info(f"Loading PDFs from: {pdf_dir}")
    
    # Load PDF documents
    loader = PyPDFDirectoryLoader(str(pdf_dir))
    documents = loader.load()
    
    if not documents:
        logger.error("No PDF documents found. Aborting.")
        return
        
    logger.info(f"Loaded {len(documents)} documents.")
    
    # Split documents into chunks
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    texts = text_splitter.split_documents(documents)
    
    logger.info(f"Split documents into {len(texts)} chunks.")
    
    # Create embeddings using Hugging Face
    logger.info(f"Loading embedding model: {embedding_model_name}")
    embeddings = HuggingFaceEmbeddings(model_name=embedding_model_name)
    
    # Build and save the FAISS vector store
    logger.info("Building FAISS vector store...")
    vector_store = FAISS.from_documents(texts, embeddings)
    vector_store.save_local(str(vector_store_path))
    
    logger.info(f"Vector store saved to: {vector_store_path}")

if __name__ == "__main__":
    app()
