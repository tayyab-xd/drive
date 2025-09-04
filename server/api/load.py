import os
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import uuid

def load_text_to_rag():
    """
    Load text from test.txt file and store it in ChromaDB vector database
    """
    
    # Check if test.txt exists
    if not os.path.exists("test.txt"):
        print("Error: test.txt file not found in the current directory")
        return
    
    # Read the text file
    try:
        with open("test.txt", "r", encoding="utf-8") as file:
            content = file.read()
    except Exception as e:
        print(f"Error reading test.txt: {e}")
        return
    
    if not content.strip():
        print("Warning: test.txt is empty")
        return
    
    # Create rag_db directory if it doesn't exist
    db_path = "./rag_db"
    os.makedirs(db_path, exist_ok=True)
    
    # Initialize ChromaDB client
    client = chromadb.PersistentClient(path=db_path)
    
    # Initialize embedding model
    print("Loading embedding model...")
    embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
    
    # Get or create collection
    collection_name = "documents"
    try:
        collection = client.get_collection(collection_name)
        print(f"Using existing collection: {collection_name}")
    except:
        collection = client.create_collection(collection_name)
        print(f"Created new collection: {collection_name}")
    
    # Split text into chunks (simple sentence-based splitting)
    sentences = content.split('.')
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
            
        # If adding this sentence would make chunk too long, save current chunk
        if len(current_chunk) + len(sentence) > 500 and current_chunk:
            chunks.append(current_chunk.strip())
            current_chunk = sentence + "."
        else:
            current_chunk += sentence + "."
    
    # Don't forget the last chunk
    if current_chunk.strip():
        chunks.append(current_chunk.strip())
    
    if not chunks:
        print("No chunks created from the text")
        return
    
    print(f"Created {len(chunks)} text chunks")
    
    # Generate embeddings and store in ChromaDB
    print("Generating embeddings and storing in database...")
    
    documents = []
    embeddings = []
    ids = []
    metadatas = []
    
    for i, chunk in enumerate(chunks):
        # Generate embedding
        embedding = embedding_model.encode(chunk).tolist()
        
        documents.append(chunk)
        embeddings.append(embedding)
        ids.append(str(uuid.uuid4()))
        metadatas.append({"chunk_id": i, "source": "test.txt"})
    
    # Add to collection
    collection.add(
        documents=documents,
        embeddings=embeddings,
        ids=ids,
        metadatas=metadatas
    )
    
    print(f"Successfully loaded {len(chunks)} chunks into RAG database at {db_path}")
    print("Database is ready for querying!")

if __name__ == "__main__":
    load_text_to_rag()