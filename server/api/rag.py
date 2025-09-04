import os
import chromadb
import google.generativeai as genai
from sentence_transformers import SentenceTransformer


def setup_gemini():
    print('gemini k andar')
    api_key = 'AIzaSyCwzosF16BpYUgVV1C3SActCpri3lnnx4o'
    genai.configure(api_key=api_key)
    return genai.GenerativeModel('gemini-2.5-flash')

def query_rag_database(query, top_k=3):
    print('query k andar')
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))  # folder of rag.py
    db_path = os.path.join(BASE_DIR, "rag_db")
    if not os.path.exists(db_path):
        print("RAG database path does not exist.")
    print("Connecting to ChromaDB...")
    client = chromadb.PersistentClient(path=db_path)
    try:
        collection = client.get_collection("documents")
        print(client.list_collections())
    except Exception:
        return []
    
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    query_embedding = embedding_model.encode(query).tolist()
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )
    
    if results['documents'] and results['documents'][0]:
        return results['documents'][0]
    return []

def generate_answer_with_gemini(query, context_chunks, model):
    print('ans k andar')
    if not context_chunks:
        context = "No relevant information found in the database."
    else:
        context = "\n\n".join(context_chunks)
    
    prompt = f"""Based on the following context, answer the question.

# Context:
# {context}

# Question: {query}

Answer:"""
    try:
        response = model.generate_content(prompt)
        print(f"Gemini response: {response.text}")
        return response.text
    except Exception as e:
        return f"Error generating response with Gemini: {e}"

def main(query: str) -> str:
    print(f"Query received: {query}")
    model = setup_gemini()
    print("Gemini model set up.")
    chunks = query_rag_database(query)
    print(f"Retrieved {len(chunks)} chunks from RAG database.")
    answer = generate_answer_with_gemini(query, chunks, model)
    return answer
