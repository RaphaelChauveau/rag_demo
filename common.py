import chromadb

from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.embeddings.openai import OpenAIEmbedding


def get_embed_model():
    return OpenAIEmbedding(model="text-embedding-3-small")


def get_chroma_vector_store() -> ChromaVectorStore:
    chroma_client = chromadb.PersistentClient(path="./chroma_db")
    collection = chroma_client.get_or_create_collection(
        name="partoo_help_center",
        metadata={"hnsw:space": "cosine"},  # explicitly use cosine similarity
    )
    return ChromaVectorStore(chroma_collection=collection)
