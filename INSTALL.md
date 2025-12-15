# Installation Détaillée

Guide complet d'installation du RAG Chatbot avec Ollama.

## 🎯 Prérequis

- **OS**: Windows 10+, macOS 10.13+, Linux
- **Python**: 3.11 ou supérieur
- **RAM**: Minimum 8 GB (12 GB recommandé pour Mistral)
- **Disque**: ~5 GB disponible (pour modèles)
- **Internet**: Pour télécharger les modèles

## 1️⃣ Installer Ollama

### Windows

1. Télécharger: https://ollama.ai/download/windows
2. Exécuter l'installeur `.exe`
3. Accepter les paramètres par défaut
4. Redémarrer l'ordinateur

**Vérifier**:
```powershell
ollama --version
# Output: ollama version X.X.X
```

### macOS

```bash
# Via Homebrew (recommandé)
brew install ollama

# Ou direct: https://ollama.ai/download/mac
```

### Linux

```bash
curl https://ollama.ai/install.sh | sh
```

## 2️⃣ Télécharger les modèles

```bash
# Terminal 1: Démarrer le serveur Ollama
ollama serve

# Terminal 2: Télécharger les modèles
ollama pull nomic-embed-text    # 274 MB (embeddings)
ollama pull mistral             # 4.4 GB (LLM)

# Vérifier
ollama list
# Output:
# NAME                    SIZE
# nomic-embed-text        274MB
# mistral                 4.4GB
```

## 3️⃣ Cloner le repository

```bash
git clone https://github.com/votreusername/RAG.git
cd RAG
```

## 4️⃣ Configurer Python

### Créer un environnement virtuel

**Windows (PowerShell)**:
```powershell
python -m venv venv
.\venv\Scripts\activate
```

**macOS/Linux (Bash)**:
```bash
python3 -m venv venv
source venv/bin/activate
```

### Installer les dépendances

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

**Contenu requirements.txt**:
```
streamlit>=1.28.1
faiss-cpu>=1.13.0
numpy>=1.24.3
requests>=2.32.5
```

## 5️⃣ Configurer l'application

### Vérifier config.json

```json
{
  "chunk_size": 600,
  "chunk_overlap": 150,
  "ollama_base_url": "http://localhost:11434",
  "embedding_model": "nomic-embed-text",
  "llm_model": "mistral",
  "max_retrieved_chunks": 3,
  "temperature": 0.7
}
```

### Optionnel: Configurer .env

```bash
# .env
OLLAMA_BASE_URL=http://localhost:11434
EMBEDDING_MODEL=nomic-embed-text
LLM_MODEL=mistral
```

## 6️⃣ Lancer l'application

### Terminal 1: Ollama Server

```bash
ollama serve
# Output:
# 2025-01-15 10:30:15 (listen on localhost:11434)
```

### Terminal 2: Streamlit App

```bash
# Activer venv d'abord!
streamlit run app_ollama.py

# Output:
# You can now view your Streamlit app in your browser.
# Local URL: http://localhost:8501
```

### Terminal 3 (optionnel): Monitoring

```bash
# Vérifier que Ollama répond
curl http://localhost:11434/api/tags
# Output: {"models":[...]}
```

## ✅ Vérification post-installation

### Test 1: Ollama

```bash
ollama list
# Doit voir: nomic-embed-text et mistral
```

### Test 2: Python imports

```bash
python -c "import streamlit, faiss, numpy, requests; print('✅ All imports OK')"
```

### Test 3: Ollama API

```bash
curl -X POST http://localhost:11434/api/generate \
  -d '{"model":"mistral","prompt":"Hello","stream":false}'
# Doit retourner une réponse JSON
```

### Test 4: Application

```bash
# Vérifier que l'app démarre
streamlit run app_ollama.py

# Dans navigateur: http://localhost:8501
# Doit voir l'interface de chat
```

## 🐛 Dépannage

### Problème: "ollama: command not found"

**Solution**: 
```bash
# Ajouter Ollama au PATH
export PATH="/usr/local/bin:$PATH"

# Ou installer sur Linux:
curl https://ollama.ai/install.sh | sh
```

### Problème: "Errno 111] Connection refused"

**Cause**: Ollama n'est pas lancé  
**Solution**: 
```bash
# Terminal séparé
ollama serve

# Vérifier le port
netstat -tlnp | grep 11434
```

### Problème: "CUDA out of memory"

**Cause**: GPU surchargé  
**Solution**: 
- Fermer les autres applis
- Utiliser CPU au lieu de GPU: `OLLAMA_CPU_ONLY=1 ollama serve`
- Utiliser un modèle plus petit: `ollama pull neural-chat`

### Problème: Slow on Windows

**Cause**: WSL2/Hyper-V impact  
**Solution**: 
```powershell
# Vérifier WSL2
wsl --list --verbose

# Ou utiliser VirtualBox au lieu
```

## 📁 Structure après installation

```
RAG/
├── venv/                    # Environnement Python
├── data/
│   ├── documents/           # Stockage docs
│   └── indices/            # Indices FAISS (créés auto)
├── app_ollama.py           # App principale
├── requirements.txt        # Dépendances
├── config.json            # Configuration
├── .env                   # Variables d'env
├── README.md              # Vue d'ensemble
├── ARCHITECTURE.md        # Explications techniques
├── QUICKSTART.md          # Démarrage rapide
├── INSTALL.md             # Ce fichier
└── LICENSE                # MIT License
```

## 🚀 Prochaines étapes

1. Lire **QUICKSTART.md** pour première utilisation
2. Consulter **ARCHITECTURE.md** pour les détails
3. Modifier le prompt dans `app_ollama.py` ligne ~250
4. Ajouter vos documents dans `data/documents/`

## 📞 Support

- **Issue GitHub**: https://github.com/votreusername/RAG/issues
- **Ollama Support**: https://github.com/ollama/ollama/issues
- **Streamlit Docs**: https://docs.streamlit.io/

---

**Installation réussie?** Commencez par `streamlit run app_ollama.py`! 🎉
