# Contribution Guidelines

Merci de contribuer à ce projet! Voici comment faire:

## 🐛 Signaler un bug

1. Vérifiez que le bug n'existe pas déjà dans les Issues
2. Créez une nouvelle Issue avec:
   - Titre clair et descriptif
   - Description détaillée du bug
   - Étapes pour reproduire
   - Résultat attendu vs obtenu
   - Logs/screenshots si pertinent

## 💡 Suggérer une amélioration

1. Créez une Issue avec le label `enhancement`
2. Décrivez clairement la fonctionnalité
3. Expliquez pourquoi c'est utile

## 🔧 Développer une feature

1. **Fork le projet**
   ```bash
   git clone https://github.com/votreusername/RAG.git
   cd RAG
   ```

2. **Créez une branche**
   ```bash
   git checkout -b feature/ma-feature
   ```

3. **Développez**
   - Maintenez la qualité du code
   - Ajoutez des commentaires
   - Testez votre code

4. **Committez**
   ```bash
   git commit -m "Ajout: description courte"
   ```

5. **Pushez**
   ```bash
   git push origin feature/ma-feature
   ```

6. **Ouvrez une Pull Request**
   - Décrivez vos changements
   - Linker l'Issue associée si applicable

## 📝 Code Style

- **Python 3.11+**
- **PEP 8** pour la formatage
- **Docstrings** sur toutes les fonctions
- **Comments** explicatifs pour la logique complexe
- **Type hints** recommandés

## ✅ Checklist avant PR

- [ ] Code testé localement
- [ ] Pas d'erreurs d'import
- [ ] Docstrings ajoutées
- [ ] Comments pour logique complexe
- [ ] README mis à jour si nécessaire
- [ ] Pas de tokens/secrets en dur

## 📚 Structure du code

```python
def function_name(arg: type) -> return_type:
    """
    Description courte.
    
    Args:
        arg: description
        
    Returns:
        description
    """
    # Implementation
    pass
```

## 🧪 Testing

Avant de proposer une PR:
```bash
# Vérifier les imports
python -c "import app_ollama"

# Lancer l'app
streamlit run app_ollama.py
```

Merci! ❤️
