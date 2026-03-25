from dotenv import load_dotenv
from llama_index.core import VectorStoreIndex

from common import get_chroma_vector_store, get_embed_model

# Load environment variables from .env file
load_dotenv()

embed_model = get_embed_model()
index = VectorStoreIndex.from_vector_store(vector_store=get_chroma_vector_store())
retriever = index.as_retriever(similarity_top_k=5)
nodes = retriever.retrieve("Link an Intagram account to a Facebook page")

# print(nodes)
# print(vars(nodes[0]))
for node in nodes:
    print(node)
    print()

print(nodes[0].text)
