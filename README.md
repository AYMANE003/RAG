# RAG Chatbot - Application Complète

Application **Retrieval-Augmented Generation (RAG)** en Python pour discuter avec des documents via chat intelligent.

## 🎯 Résumé

Cette application permet de :

✅ **Charger un document** (Markdown ou texte)  
✅ **Indexer automatiquement** via embeddings sémantiques  
✅ **Poser des questions** en langage naturel  
✅ **Récupérer les passages pertinents** (retrieval)  
✅ **Générer des réponses contextualisées** via modèle T5  
✅ **Voir les sources** utilisées pour chaque réponse

---

## 📋 Stack Technique

| Composant | Choix | Raison |
|-----------|-------|--------|
| **Embedding** | `distiluse-base-multilingual-v2` | Léger, multilingue, français optimisé |
| **Vector Store** | FAISS | Rapide, léger, aucune BD externe |
| **LLM** | `flan-t5-base` | Poids/qualité optimal, instructions |
| **UI** | Streamlit | Prototypage rapide, itératif |
| **Orchestration** | Python pur | Contrôle total, transparence |

Voir **`architecture_choices.md`** pour justification détaillée.

---

## 🚀 Installation

### Prérequis
- Python 3.8+
- pip

### Étapes

1. **Cloner/créer le répertoire**
   ```bash
   cd path/to/RAG
   ```

2. **Créer un environnement virtuel** (optionnel mais recommandé)
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   # ou
   venv\Scripts\activate  # Windows
   ```

3. **Installer les dépendances**
   ```bash
   pip install -r requirements.txt
   ```

   *Note:* Le premier démarrage téléchargera les modèles (~2-3 GB), cela peut prendre 5-10 minutes selon la connexion.

---

## 📄 Structure du Projet

```
RAG/
├── app.py                          # Application principale Streamlit
├── architecture_choices.md         # Documentation architecture
├── requirements.txt                # Dépendances Python
├── config.json                     # Configuration RAG
├── .env                            # Variables environnement
├── README.md                       # Ce fichier
└── data/
    ├── documents/
    │   └── default.md              # Document par défaut (Philosophie Japonaise)
    └── indices/
        ├── document.index          # Index FAISS (créé au runtime)
        └── metadata.json           # Métadonnées chunks (créé au runtime)
```

---

## 🎬 Démarrage

### Option 1: Interface Streamlit (recommandée)

```bash
streamlit run app.py
```

Cela ouvre une interface web interactive sur `http://localhost:8501`

### Option 2: Script Python direct (avancé)

```python
from app import RAGPipeline, CONFIG

# Initialiser
pipeline = RAGPipeline(CONFIG)

# Charger un document
with open("data/documents/default.md", "r", encoding="utf-8") as f:
    content = f.read()

pipeline.index_document(content, save_path="data/indices")

# Poser une question
result = pipeline.answer_question("C'est quoi le Kaizen ?")
print(result["response"])
```

---

## 💬 Utilisation - Interface Streamlit

### 1. Charger un Document

**Barre latérale → Document Management**

- **Option A:** Cliquer sur "📥 Charger document par défaut" (charge `data/documents/default.md`)
- **Option B:** Télécharger un nouveau fichier `.md` ou `.txt`

### 2. Poser une Question

**Zone principale → Champ "Posez votre question..."**

Exemples:
- "C'est quoi le Monozukuri ?"
- "Explique le concept de Kaizen"
- "Qui était Taiichi Ohno et quel était son apport ?"
- "Quel est l'impact du RAG sur le développement logiciel ?"

### 3. Voir les Résultats

**Réponse générée + Sources**

- La réponse s'affiche sous le chatbot
- Cliquer sur "📚 Sources" pour voir les passages utilisés
- Chaque source affiche:
  - Score de similarité (0-1)
  - Section/Sous-section du document original
  - Aperçu du texte utilisé

### 4. Configuration Avancée

**Barre latérale → ⚙️ Configuration RAG**

- **Nombre de chunks:** 1-5 (plus = plus de contexte)
- **Température:** 0.0 (déterministe) à 1.5 (créatif)

---

## 📊 Pipeline Technique

```
User Question
      ↓
[Embedding]  (tokenizer + modèle sentence-transformers)
      ↓
[FAISS Search]  (retrouver top-3 chunks similaires)
      ↓
[Prompt Building]  (assembler context + question + instruction)
      ↓
[T5 Generation]  (générer réponse avec modèle Flan-T5)
      ↓
Display to User (+ sources)
```

### Temps par étape (CPU standard)

| Étape | Temps |
|-------|-------|
| Embedding question | ~100 ms |
| FAISS recherche | ~2 ms |
| Prompt building | ~1 ms |
| T5 inférence | 2-4 sec |
| **Total** | **~2.2-4.1 sec** |

*Plus rapide avec GPU (T5 inférence ~0.5-1 sec)*

---

## 🔧 Customization

### Changer le modèle d'embedding

```python
# Dans config.json ou app.py
CONFIG["embedding_model"] = "sentence-transformers/all-MiniLM-L12-v2"
```

Modèles alternatives:
- `all-MiniLM-L6-v2` (plus léger)
- `multilingual-e5-base` (plus puissant)
- `paraphrase-multilingual-mpnet-base-v2` (spécialisé paraphrases)

### Changer le modèle de génération

```python
CONFIG["lm_model"] = "google/flan-t5-large"  # ou "large" ou "xl"
```

Options:
- `flan-t5-small` (60M params, rapide)
- `flan-t5-base` (248M params, défaut)
- `flan-t5-large` (780M params, meilleure qualité)

### Ajuster la stratégie de chunking

```python
# Dans markdown_to_chunks()
chunk_size = 800      # Chunks plus gros = moins de retrieval
chunk_overlap = 200   # Plus d'overlap = moins de discontinuité
```

---

## 📝 Fichiers Clés Expliqués

### `app.py`

Contient 5 sections principales:

1. **Configuration & Logging** (lignes 1-60)
2. **Text Chunking** (lignes ~70-150)
   - `markdown_to_chunks()`: Découpe intelligente du document
3. **Embedding & Vector Store** (lignes ~160-300)
   - `EmbeddingStore`: Gère FAISS + métadonnées
4. **Generation** (lignes ~310-400)
   - `RAGGenerator`: Wrapper autour de Flan-T5
5. **Orchestration RAG** (lignes ~410-480)
   - `RAGPipeline`: Combine retrieval + génération
6. **Interface Streamlit** (lignes ~490+)
   - `streamlit_ui()`: Application web interactive

### `architecture_choices.md`

Document de référence détaillant:
- Justification du chunking (taille, overlap)
- Justification du modèle d'embedding
- Comparaison FAISS vs alternatives
- Choix du LLM (T5 vs alternatives)
- Temps par étape du pipeline

### `config.json` & `.env`

Configuration externalisée:
- `config.json`: Hyperparamètres + doc architecture
- `.env`: Variables d'environnement optionnelles

---

## 🐛 Troubleshooting

### Erreur: "ModuleNotFoundError: No module named 'transformers'"

```bash
pip install -r requirements.txt
```

### Erreur: "CUDA out of memory"

Application utilise CPU par défaut. Si vous avez un GPU mais manquez de mémoire:

```python
# Dans app.py
CONFIG["device"] = "cpu"  # Forcer CPU
```

### Lenteur au premier démarrage

Le premier démarrage télécharge et met en cache les modèles (~2-3 GB):
- DistilUSE embedder: ~270 MB
- Flan-T5 modèle: ~900 MB
- Tokenizers + dépendances: ~500 MB

Cela se fait une seule fois, ensuite très rapide.

### Réponses de faible qualité

- ✅ Vérifier que le document est bien chargé (voir barre latérale)
- ✅ Augmenter `max_retrieved_chunks` (de 3 à 5)
- ✅ Poser une question plus spécifique
- ✅ Vérifier la "Température" (plus bas = plus conservateur)

### Index FAISS corrompu

```bash
# Supprimer et régénérer
rm data/indices/*
# Relancer l'app et recharger le document
```

---

## 📚 Lectures Complémentaires

- **Architecture:** `architecture_choices.md`
- **Notebook pédagogique:** `NLP_LLM_Pedag.ipynb` (explications concepts RAG)
- **Document source:** `La Philosophie Japonaise...md` (contenu indexé)

---

## 📄 Licence & Crédits

- **Modèles**: Hugging Face (sentence-transformers, google/flan-t5)
- **Vector Search**: Facebook AI (FAISS)
- **Framework**: Streamlit

---

## 🚀 Évolutions Possibles (Roadmap)

- [ ] Support PDF/DOCX (plus que MD/TXT)
- [ ] Streaming des réponses T5 (UX plus fluide)
- [ ] Multi-documents + recherche cross-doc
- [ ] Historique persistant (base de données)
- [ ] Retrain on-the-fly avec feedback utilisateur
- [ ] API FastAPI pour intégration tierce
- [ ] Support de modèles locaux via Ollama
- [ ] Metrics: qualité retrieval, temps réponse, coût

---

## 💬 Support & Feedback

Pour questions ou issues:
1. Consulter `architecture_choices.md`
2. Vérifier les logs (affichés en temps réel dans Streamlit)
3. Essayer les exemples du README

---

**Bonne exploration! 🚀**

