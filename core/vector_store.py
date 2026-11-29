import math
import re
from collections import Counter
from langchain_core.documents import Document
from langchain_core.runnables import RunnableLambda


class InMemoryVectorStore:
    def __init__(self, documents: list[Document]) -> None:
        self.documents = documents

    def similarity_search(self, query: str, k: int = 4) -> list[Document]:
        query_terms = _tokenize(query)
        if not query_terms:
            return self.documents[:k]

        document_terms = [_tokenize(document.page_content) for document in self.documents]
        document_frequency = Counter(
            term for terms in document_terms for term in set(terms)
        )
        average_length = sum(map(len, document_terms)) / max(len(document_terms), 1)
        total_documents = len(self.documents)
        scored_documents = []

        for index, terms in enumerate(document_terms):
            term_counts = Counter(terms)
            score = 0.0
            for term in query_terms:
                frequency = term_counts[term]
                if not frequency:
                    continue
                inverse_frequency = math.log(
                    1
                    + (total_documents - document_frequency[term] + 0.5)
                    / (document_frequency[term] + 0.5)
                )
                length_normalizer = 1.5 * (
                    1 - 0.75 + 0.75 * len(terms) / max(average_length, 1)
                )
                score += inverse_frequency * frequency * 2.5 / (frequency + length_normalizer)
            scored_documents.append((score, index))

        scored_documents.sort(key=lambda result: (-result[0], result[1]))
        return [self.documents[index] for _, index in scored_documents[:k]]

    def as_retriever(self, k: int = 4) -> RunnableLambda:
        return RunnableLambda(lambda query: self.similarity_search(query, k=k))


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\b\w+\b", text.lower())


def build_vector_store(transcript: str) -> InMemoryVectorStore:
    print("Building transcript search index")
    chunk_size = 500
    chunk_overlap = 50
    chunks = []
    start = 0

    while start < len(transcript):
        end = min(start + chunk_size, len(transcript))
        if end < len(transcript):
            boundary = transcript.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        chunks.append(transcript[start:end])
        if end == len(transcript):
            break
        start = max(end - chunk_overlap, start + 1)

    documents = [
        Document(page_content=chunk, metadata={"chunk_index": index})
        for index, chunk in enumerate(chunks)
    ]
    return InMemoryVectorStore(documents)


def get_retriever(vector_store: InMemoryVectorStore, k: int = 4) -> RunnableLambda:
    return vector_store.as_retriever(k=k)

