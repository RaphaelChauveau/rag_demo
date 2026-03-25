import json

import os
from dotenv import load_dotenv
import chromadb

from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core import VectorStoreIndex, Document, Settings
from llama_index.core.embeddings import resolve_embed_model
from llama_index.core.node_parser import SentenceSplitter
from llama_index.core.schema import BaseNode

from common import get_chroma_vector_store, get_embed_model


# Load environment variables from .env file
load_dotenv()


def load_metadata() -> dict[str, dict]:
    with open("./documents/metadata.json") as f:
        metadata_index = json.load(f)
    return metadata_index


def load_documents(metadata: dict[str, dict]) -> list[Document]:
    documents = []
    for file_name, file_metadata in metadata.items():
        with open(f"./documents/{file_name}", "r", encoding="utf-8") as f:
            content = f.read()
            documents.append(
                Document(
                    text=content,
                    metadata={
                        "doc_id": f"{file_metadata["language"]}_{file_metadata["article_id"]}",
                        **file_metadata,
                    },
                )
            )
    return documents


def chunk_documents(documents: list[Document]) -> list[BaseNode]:
    splitter = SentenceSplitter(
        chunk_size=512,  # tokens — roughly 400 words
        chunk_overlap=50,  # tokens of overlap between consecutive chunks
    )
    return splitter.get_nodes_from_documents(documents)


def embed_nodes(nodes: list[BaseNode]):

    embed_model = get_embed_model()
    vector_store = get_chroma_vector_store()
    storage_context = StorageContext.from_defaults(vector_store=vector_store)
    VectorStoreIndex(
        nodes,
        storage_context=storage_context,
        show_progress=True,
        embed_model=embed_model,
    )


def main():
    metadata = load_metadata()
    print("Metadata loaded for documents:", len(metadata))
    documents = load_documents(metadata)
    print("Documents loaded:", len(documents))
    nodes = chunk_documents(documents)
    print("Nodes created:", len(nodes))
    embed_nodes(nodes)


if __name__ == "__main__":
    main()
