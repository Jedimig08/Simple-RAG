# Each element in the VECTOR_DB will be a tuple (chunk, embedding)
# The embedding is a list of floats, for example: [0.1, 0.04, -0.34, 0.21, ...]
from dataset import dataset
from main import EMBEDDING_MODEL


VECTOR_DB = []

def add_chunk_to_database(chunk):
  embedding = ollama.embed(model=EMBEDDING_MODEL, input=chunk)['embeddings'][0]
  VECTOR_DB.append((chunk, embedding))

def database():
    for i, chunk in enumerate(dataset):
        add_chunk_to_database(chunk)
    print(f'Added chunk {i+1}/{len(dataset)} to the database')
    return VECTOR_DB