import os
import tempfile
from pathlib import Path
from uuid import uuid4
from langchain_chroma import Chroma 
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

COLLECTION_NAME = "meeting_transcript"
ONNXMiniLM_L6_V2.DOWNLOAD_PATH = (
    Path(
        os.getenv(
            "CHROMA_CACHE_DIR",
            os.path.join(tempfile.gettempdir(), "ai-video-assistant", "chroma"),
        )
    )
    / "onnx_models"
    / "all-MiniLM-L6-v2"
)

def build_vector_store(transcript : str)->Chroma:
    print("Building vector Store")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size = 500,
        chunk_overlap = 50
    )
    chunks = splitter.split_text(transcript)

    docs = [
        Document(page_content=chunk, metadata = {'chunk_index' : i})
        for i,chunk in enumerate(chunks)
    ]

    vector_store = Chroma.from_documents(
        documents= docs,
        collection_name=f"{COLLECTION_NAME}_{uuid4().hex}",
    )

    return vector_store



def load_vector_store() ->Chroma:
    vector_store = Chroma(
        collection_name=COLLECTION_NAME,
        persist_directory="vector_db"
    )

    return vector_store

def get_retriever(vector_store : Chroma, k :int = 4):
    return vector_store.as_retriever(
        search_type = 'similarity',
        search_kwargs = {"k":k}
    )

