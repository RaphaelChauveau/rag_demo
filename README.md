# RAG Demo

A Retrieval-Augmented Generation (RAG) demo using LlamaIndex for document indexing and querying.

## API Key Setup

### 1. Environment Variables

Copy the environment template and add your API keys:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```env
# Required for most LLM functionality
OPENAI_API_KEY=sk-your-openai-api-key-here

# Optional: Other providers
ANTHROPIC_API_KEY=your-anthropic-key
GOOGLE_API_KEY=your-google-key
COHERE_API_KEY=your-cohere-key
```

### 2. Using API Keys in Code

Import and use the `config` module when you need API keys:

```python
from config import config

# Access API keys
openai_key = config.OPENAI_API_KEY
anthropic_key = config.ANTHROPIC_API_KEY

# Check available providers
providers = config.get_available_providers()
print(f"Available: {providers}")
```

## Supported API Providers

- **OpenAI**: GPT-3.5/4, embeddings
- **Anthropic**: Claude models  
- **Google**: Gemini models
- **Cohere**: Embeddings and reranking
- **Hugging Face**: Open source models

## Security

- `.env` files are automatically ignored by git
- Never commit API keys to version control
- Use `.env.example` as a template for team members