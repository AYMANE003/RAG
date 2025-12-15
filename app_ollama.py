"""
RAG Application with Ollama Local Models
Retrieval-Augmented Generation using local Ollama API
"""

import os
import sys
import json
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import logging
import requests
import numpy as np

# Data & ML
import faiss
import streamlit as st
from streamlit import session_state as ss

# ============================================================================
# CONFIGURATION & LOGGING
# ============================================================================

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuration RAG avec Ollama
CONFIG = {
    "chunk_size": 600,           # Caractères par chunk
    "chunk_overlap": 150,        # Chevauchement entre chunks
    "ollama_base_url": "http://localhost:11434",  # URL Ollama
    "embedding_model": "nomic-embed-text",        # Modèle embedding Ollama
    "llm_model": "mistral",                        # Modèle LLM Ollama
    "max_retrieved_chunks": 3,   # Top-k pour retrieval
    "temperature": 0.7,          # Température génération
}

# Chemins
WORK_DIR = Path(__file__).parent
DATA_DIR = WORK_DIR / "data"
INDICES_DIR = DATA_DIR / "indices"
DOCUMENTS_DIR = DATA_DIR / "documents"

# Créer les répertoires s'ils n'existent pas
DOCUMENTS_DIR.mkdir(parents=True, exist_ok=True)
INDICES_DIR.mkdir(parents=True, exist_ok=True)

# Document par défaut
DEFAULT_DOC = WORK_DIR / "La Philosophie Japonaise dans l'Industrie _ Concepts, Piliers et Héritage.md"


# ============================================================================
# SECTION 2: TEXT CHUNKING (Découpage intelligent du texte)
# ============================================================================

def markdown_to_chunks(content: str, chunk_size: int = 600, overlap: int = 150) -> List[str]:
    """
    Découpe un document markdown en chunks intelligents.
    Préserve la structure hiérarchique du document.
    
    Args:
        content: Contenu du document
        chunk_size: Taille max d'un chunk en caractères
        overlap: Chevauchement entre chunks
        
    Returns:
        Liste de chunks texte
    """
    lines = content.split('\n')
    chunks = []
    current_chunk = ""
    
    for line in lines:
        # Si la ligne est un titre (commence par #), c'est un point de coupure
        if line.strip().startswith('#'):
            if current_chunk.strip():
                chunks.append(current_chunk.strip())
            current_chunk = line
        else:
            # Vérifier la taille du chunk
            if len(current_chunk) + len(line) > chunk_size:
                if current_chunk.strip():
                    chunks.append(current_chunk.strip())
                # Chevauchement: garder les dernières lignes
                current_chunk = current_chunk[-overlap:] + "\n" + line if overlap > 0 else line
            else:
                current_chunk += "\n" + line if current_chunk else line
    
    # Ajouter le dernier chunk
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    logger.info(f"✂️ Document découpé en {len(chunks)} chunks")
    return chunks


# ============================================================================
# SECTION 3: EMBEDDING STORE (Gestion des embeddings et recherche)
# ============================================================================

class EmbeddingStore:
    """
    Gère les embeddings des chunks via Ollama et l'indexation FAISS.
    """
    
    def __init__(self, ollama_base_url: str, embedding_model: str):
        """
        Initialise le store d'embeddings.
        
        Args:
            ollama_base_url: URL du serveur Ollama
            embedding_model: Nom du modèle d'embedding
        """
        self.ollama_base_url = ollama_base_url
        self.embedding_model = embedding_model
        self.index = None
        self.chunks = []
        self.embeddings = []
        
        logger.info(f"📥 Vérification connexion Ollama: {self.ollama_base_url}")
        self._verify_ollama_connection()
    
    def _verify_ollama_connection(self):
        """Vérifie que Ollama répond."""
        try:
            response = requests.get(f"{self.ollama_base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                logger.info("✅ Connexion Ollama établie")
                return True
        except Exception as e:
            logger.error(f"❌ Erreur connexion Ollama: {e}")
            raise ConnectionError(f"Ollama non disponible sur {self.ollama_base_url}")
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """
        Obtient l'embedding d'un texte via Ollama.
        
        Args:
            text: Texte à encoder
            
        Returns:
            Vecteur embedding (numpy array)
        """
        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/embed",
                json={
                    "model": self.embedding_model,
                    "input": text
                },
                timeout=30
            )
            response.raise_for_status()
            embedding = response.json()["embeddings"][0]
            return np.array(embedding, dtype=np.float32)
        except Exception as e:
            logger.error(f"❌ Erreur embedding: {e}")
            raise
    
    def create_index(self, chunks: List[str]) -> None:
        """
        Crée un index FAISS avec les embeddings des chunks.
        
        Args:
            chunks: Liste des chunks texte
        """
        logger.info(f"🔨 Création index FAISS pour {len(chunks)} chunks...")
        
        self.chunks = chunks
        embeddings = []
        
        # Générer les embeddings
        for i, chunk in enumerate(chunks):
            try:
                emb = self._get_embedding(chunk)
                embeddings.append(emb)
                if (i + 1) % 5 == 0:
                    logger.info(f"  {i+1}/{len(chunks)} embeddings générés")
            except Exception as e:
                logger.error(f"Erreur chunk {i}: {e}")
                continue
        
        # Créer l'index FAISS
        if embeddings:
            embeddings = np.array(embeddings)
            dimension = embeddings.shape[1]
            
            # Index avec métrique L2
            self.index = faiss.IndexFlatL2(dimension)
            self.index.add(embeddings)
            self.embeddings = embeddings
            
            logger.info(f"✅ Index créé avec {len(embeddings)} vecteurs ({dimension}D)")
        else:
            raise ValueError("Aucun embedding généré")
    
    def search(self, query: str, top_k: int = 3) -> List[Tuple[str, float]]:
        """
        Recherche les chunks les plus similaires à la requête.
        
        Args:
            query: Requête texte
            top_k: Nombre de résultats
            
        Returns:
            Liste de (chunk, score_similarité)
        """
        if self.index is None:
            return []
        
        # Embedding de la requête
        query_embedding = self._get_embedding(query)
        query_embedding = np.array([query_embedding], dtype=np.float32)
        
        # Recherche
        distances, indices = self.index.search(query_embedding, top_k)
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx >= 0:  # Résultat valide
                results.append((self.chunks[idx], float(distances[0][i])))
        
        return results


# ============================================================================
# SECTION 4: RAG GENERATOR (Génération via Ollama)
# ============================================================================

class RAGGenerator:
    """
    Génère des réponses via le modèle LLM Ollama.
    """
    
    def __init__(self, ollama_base_url: str, model: str, temperature: float = 0.7):
        """
        Initialise le générateur.
        
        Args:
            ollama_base_url: URL du serveur Ollama
            model: Nom du modèle LLM
            temperature: Température de génération (0-1)
        """
        self.ollama_base_url = ollama_base_url
        self.model = model
        self.temperature = temperature
        logger.info(f"🤖 Générateur RAG initialisé avec {model}")
    
    def generate(self, question: str, context_chunks: List[str]) -> str:
        """
        Génère une réponse basée sur la question et le contexte.
        
        Args:
            question: Question de l'utilisateur
            context_chunks: Chunks de contexte récupérés
            
        Returns:
            Réponse générée
        """
        # Construire le prompt
        context_text = "\n\n".join([f"[Document]\n{chunk}" for chunk in context_chunks])
        
        prompt = f"""Tu es un assistant intelligent spécialisé dans la Philosophie Japonaise dans l'Industrie.

Contexte du document:
{context_text}

Question: {question}

Réponse concise et précise basée sur le contexte:"""
        
        try:
            response = requests.post(
                f"{self.ollama_base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": self.temperature
                },
                timeout=120
            )
            response.raise_for_status()
            return response.json()["response"]
        except Exception as e:
            logger.error(f"❌ Erreur génération: {e}")
            return f"Erreur lors de la génération: {e}"


# ============================================================================
# SECTION 5: RAG PIPELINE (Orchestration)
# ============================================================================

class RAGPipeline:
    """
    Pipeline complet RAG: chunking → embedding → retrieval → generation
    """
    
    def __init__(self, config: Dict):
        """
        Initialise le pipeline RAG.
        
        Args:
            config: Dictionnaire de configuration
        """
        self.config = config
        self.embedding_store = EmbeddingStore(
            config["ollama_base_url"],
            config["embedding_model"]
        )
        self.generator = RAGGenerator(
            config["ollama_base_url"],
            config["llm_model"],
            config["temperature"]
        )
        logger.info("✅ Pipeline RAG initialisé")
    
    def index_document(self, content: str) -> None:
        """
        Indexe un document complet.
        
        Args:
            content: Contenu du document
        """
        # Chunking
        chunks = markdown_to_chunks(
            content,
            self.config["chunk_size"],
            self.config["chunk_overlap"]
        )
        
        # Création de l'index
        self.embedding_store.create_index(chunks)
        logger.info("📚 Document indexé avec succès")
    
    def answer_question(self, question: str) -> Dict:
        """
        Répond à une question en utilisant le RAG.
        
        Args:
            question: Question de l'utilisateur
            
        Returns:
            Dict avec 'answer', 'sources', 'confidence'
        """
        # Retrieval
        retrieved = self.embedding_store.search(
            question,
            self.config["max_retrieved_chunks"]
        )
        
        if not retrieved:
            return {
                "answer": "Aucun contexte trouvé pour répondre à cette question.",
                "sources": [],
                "confidence": 0.0
            }
        
        chunks = [item[0] for item in retrieved]
        
        # Generation
        answer = self.generator.generate(question, chunks)
        
        return {
            "answer": answer,
            "sources": chunks,
            "confidence": 1.0 - (retrieved[0][1] / 100)  # Score de confiance
        }


# ============================================================================
# SECTION 6: STREAMLIT UI (Interface utilisateur)
# ============================================================================

def init_streamlit_session():
    """
    Initialise la session Streamlit avec le pipeline RAG.
    """
    if "rag_pipeline" not in ss:
        with st.spinner("🔨 Initialisation du pipeline RAG..."):
            ss.rag_pipeline = RAGPipeline(CONFIG)
            logger.info("✅ Pipeline RAG initialisé et prêt")
    
    if "chat_history" not in ss:
        ss.chat_history = []
    
    if "current_doc" not in ss:
        ss.current_doc = None
    
    if "current_doc_name" not in ss:
        ss.current_doc_name = None


def load_default_document():
    """
    Charge le document par défaut si présent.
    """
    if DEFAULT_DOC.exists():
        logger.info(f"📄 Chargement document par défaut: {DEFAULT_DOC.name}")
        with open(DEFAULT_DOC, "r", encoding="utf-8") as f:
            content = f.read()
        
        if "rag_pipeline" in ss:
            ss.rag_pipeline.index_document(content)
            ss.current_doc = content
            ss.current_doc_name = DEFAULT_DOC.name
            return True
    
    return False


def streamlit_ui():
    """
    Interface utilisateur principale.
    """
    st.set_page_config(
        page_title="RAG Chatbot - Philosophie Japonaise",
        page_icon="🤖",
        layout="wide"
    )
    
    # Initialiser session
    init_streamlit_session()
    
    # En-tête
    st.title("🤖 RAG Chatbot - Philosophie Japonaise")
    st.markdown("Posez des questions sur la Philosophie Japonaise dans l'Industrie")
    
    # Charger document par défaut
    if ss.current_doc is None:
        if load_default_document():
            st.success(f"✅ Document chargé: {ss.current_doc_name}")
        else:
            st.warning("⚠️ Aucun document par défaut. Veuillez en charger un.")
    
    # Layout principal
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Zone de chat
        st.subheader("💬 Chat")
        
        # Afficher l'historique
        for msg in ss.chat_history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])
                if msg["role"] == "assistant" and "sources" in msg:
                    with st.expander("📖 Sources"):
                        for i, source in enumerate(msg["sources"], 1):
                            st.text_area(f"Source {i}", source, height=100, disabled=True)
        
        # Input utilisateur
        question = st.chat_input("Posez votre question...")
        
        if question:
            # Ajouter à l'historique
            ss.chat_history.append({"role": "user", "content": question})
            
            with st.chat_message("user"):
                st.write(question)
            
            # Générer la réponse
            with st.chat_message("assistant"):
                with st.spinner("🔍 Recherche et génération en cours..."):
                    result = ss.rag_pipeline.answer_question(question)
                    answer = result["answer"]
                    sources = result["sources"]
                    
                    st.write(answer)
                    
                    # Afficher les sources
                    with st.expander("📖 Sources"):
                        for i, source in enumerate(sources, 1):
                            st.text_area(f"Source {i}", source, height=100, disabled=True)
                    
                    # Ajouter à l'historique
                    ss.chat_history.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources
                    })
    
    with col2:
        st.subheader("📋 Info")
        
        if ss.current_doc_name:
            st.info(f"📄 Document chargé:\n{ss.current_doc_name}")
        
        if st.button("🔄 Réinitialiser"):
            ss.chat_history = []
            ss.current_doc = None
            ss.current_doc_name = None
            st.rerun()


if __name__ == "__main__":
    streamlit_ui()
