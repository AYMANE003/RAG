# Architecture Technique - RAG avec Ollama

## 🏗️ Vue d'ensemble

Cette application implémente un système **Retrieval-Augmented Generation (RAG)** complet utilisant Ollama pour les modèles locaux.

```
Document → Chunking → Embedding → FAISS Index → Recherche → LLM → Réponse
```

## 1️⃣ Chunking Intelligent (Section 2 du code)

### Fonction: `markdown_to_chunks()`

**Objectif**: Diviser le document en chunks contextuels

**Logique**:
1. Lire le document ligne par ligne
2. **Respect de la structure**: Les titres markdown (`#`, `##`) sont des points de coupure
3. **Taille contrôlée**: Chaque chunk ~600 caractères max
4. **Chevauchement**: 150 caractères de recouvrement entre chunks

**Pourquoi**:
- Préserve la sémantique (paragraphes complets)
- Evite les coupures au milieu de phrases
- Permet au retrieval de trouver le contexte complet

**Exemple**:
```
Document original (2000 chars)
    ↓
Chunk 1: "### Kaizen\n\nLe Kaizen signifie..." (600c)
Chunk 2: "...changer pour mieux. L'Occident..." (600c)
Chunk 3: "...de rupture à coût nul..." (600c)
    ↓
Total: 43 chunks
```

## 2️⃣ Embedding Sémantique (Section 3 - Classe `EmbeddingStore`)

### Modèle: `nomic-embed-text`

**Spécifications**:
- Taille: 274 MB
- Dimension: 768D
- Format: Vecteur numérique (liste de 768 floats)

**Processus**:

1. **Appel API Ollama**:
```python
POST http://localhost:11434/api/embed
{
  "model": "nomic-embed-text",
  "input": "Le Kaizen signifie changer pour mieux"
}
```

Response:
```python
{
  "embeddings": [[0.123, -0.456, 0.789, ...]] # 768 valeurs
}
```

2. **Construction de l'index FAISS**:
   - Type: `IndexFlatL2` (distance euclidienne L2)
   - Ajout de tous les 43 chunks → 43 vecteurs (43 × 768)
   - Permet recherche ultra-rapide en O(1)

**Avantage**: Deux textes sémantiquement similaires auront des vecteurs proches dans l'espace 768D

## 3️⃣ Retrieval - Recherche Vectorielle (Méthode `search()`)

### Algorithme

```
Question utilisateur
    ↓
[Embedding via nomic-embed-text]
    ↓
Vecteur requête (1 × 768)
    ↓
[FAISS Index Search]
    ↓
Top-3 chunks les plus proches
    ↓
Retour avec scores de distance
```

**Exemple**:
```
Q: "Qu'est-ce que le Kaizen?"
    ↓ Embedding
[0.45, -0.23, ..., 0.78] (768D)
    ↓ FAISS search
Distance au chunk 1: 0.12 ← Plus proche
Distance au chunk 5: 0.34
Distance au chunk 12: 0.56
```

### Score de confiance

Plus la distance est petite (< 0.5), plus la confiance est haute.

## 4️⃣ Generation LLM (Section 4 - Classe `RAGGenerator`)

### Modèle: `mistral`

**Spécifications**:
- Taille: 4.4 GB
- Architecture: 7B paramètres
- Force: Excellent en français, rapide

**Processus**:

1. **Prompt Engineering**:
```
Tu es un assistant spécialisé en Philosophie Japonaise.

Contexte:
[Chunk 1]
[Chunk 2]
[Chunk 3]

Question: Qu'est-ce que le Kaizen?

Réponse concise:
```

2. **Appel API Ollama**:
```python
POST http://localhost:11434/api/generate
{
  "model": "mistral",
  "prompt": "...[voir ci-dessus]...",
  "stream": false,
  "temperature": 0.7
}
```

3. **Réponse Mistral**:
```
Le Kaizen signifie "changer pour mieux"...
```

### Température

- `0.0`: Réponses déterministes, répétitives
- `0.7`: Équilibre créativité/cohérence (notre choix)
- `1.0+`: Réponses créatives, moins précises

## 5️⃣ Pipeline Complet (Section 5 - Classe `RAGPipeline`)

### Orchestration

```python
class RAGPipeline:
    def __init__(self):
        self.embedding_store = EmbeddingStore()  # FAISS + Ollama
        self.generator = RAGGenerator()            # Mistral
    
    def index_document(document):
        chunks = markdown_to_chunks(document)
        embedding_store.create_index(chunks)
    
    def answer_question(question):
        chunks = embedding_store.search(question, top_k=3)
        answer = generator.generate(question, chunks)
        return answer
```

### Flux d'une question

1. **Indexation** (1 fois):
   - Document chargé
   - Chunking: 43 chunks
   - Embeddings: 43 × 768 vecteurs
   - FAISS index créé

2. **Requête utilisateur** (chaque question):
   - Question: "Qui a inventé le Kaizen?"
   - Embedding question: 1 × 768 vecteur
   - FAISS search: Trouve 3 chunks proches
   - Mistral génère réponse: ~3-5s

## 6️⃣ Interface Streamlit (Section 6)

### Composants

1. **Chat History**: Mémorisation conversation
2. **Input box**: Saisie utilisateur
3. **Message display**: Affichage assistant
4. **Source expander**: Chunks utilisés
5. **Reset button**: Nouvelle conversation

### State Management

```python
ss.rag_pipeline      # Pipeline RAG (persiste)
ss.chat_history      # Historique (persiste)
ss.current_doc       # Document actuel
ss.current_doc_name  # Nom document
```

## 🔄 Flux complet d'une interaction

```
1. Utilisateur tape: "Expliquez Jidoka"
   ↓
2. Chat input récupère le texte
   ↓
3. RAGPipeline.answer_question("Expliquez Jidoka")
   ├─ Embedding requête (nomic-embed-text)
   ├─ FAISS search → Top 3 chunks
   │  • Chunk 2: "Jidoka est l'autonomation..."
   │  • Chunk 15: "L'impact du Jidoka..."
   │  • Chunk 28: "Jidoka empêche les défauts..."
   └─ Mistral génère réponse basée sur contexte
   ↓
4. Streamlit affiche:
   - Réponse Mistral
   - Sources (3 chunks)
   - Temps écoulé
   ↓
5. Chat history mis à jour
```

## ⚡ Performance

### Timings (approx)

| Étape | Temps |
|-------|-------|
| Chunking document | 10ms |
| Création embeddings (43 chunks) | 5-10s |
| Embedding requête | 100ms |
| FAISS search | <1ms |
| Mistral generation | 3-5s |
| **Total par réponse** | **~3.5-5.5s** |

### Mémoire

```
Ollama server:
  - nomic-embed-text: ~500 MB
  - mistral: ~8.8 GB
  - Total: ~9.3 GB RAM

Application Python:
  - FAISS index: ~100 MB
  - Streamlit: ~200 MB
  - Total: ~300 MB

Grand total: ~9.6 GB
```

## 🔐 Sécurité

- ✅ Aucune donnée envoyée à l'extérieur (local seulement)
- ✅ Ollama écoute sur localhost par défaut
- ✅ Pas de keys API stockées
- ✅ Document resté en mémoire uniquement

## 🎓 Améliorations possibles

1. **Persistance**: Sauvegarder les indices FAISS
2. **Multi-docs**: Supporter plusieurs documents
3. **Streaming**: Générer la réponse en streaming
4. **Feedback**: Évaluation user des réponses
5. **Reranking**: Utiliser un reranker pour top chunks
6. **Caching**: Mémoriser embeddings récents

## 📚 Références

- FAISS: https://github.com/facebookresearch/faiss
- Ollama: https://ollama.ai
- Nomic embeddings: https://www.nomic.ai/
- Mistral: https://mistral.ai/

---

**Note**: Cette architecture est optimisée pour l'apprentissage et la compréhension plutôt que pour la production hyperscale.
