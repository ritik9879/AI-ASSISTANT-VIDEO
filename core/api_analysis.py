import math
import re
from collections import Counter

from core.sarvam_chat import chat_completion


def _split_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        chunks.append(text[start:end])
        if end == len(text):
            break
        start = max(end - overlap, start + 1)

    return chunks


def _chat(system_prompt: str, user_prompt: str, max_tokens: int = 2048) -> str:
    return chat_completion(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        max_tokens=max_tokens,
    )


def analyze_transcript(transcript: str) -> dict[str, str]:
    transcript_chunks = _split_text(transcript, chunk_size=3000, overlap=200)
    partial_summaries = [
        _chat(
            "Summarize this portion of a meeting transcript concisely.",
            chunk,
            max_tokens=1024,
        )
        for chunk in transcript_chunks
    ]
    summary = _chat(
        "You are an expert meeting summarizer. Combine these partial summaries "
        "into one final professional meeting summary in bullet points.",
        "\n\n".join(partial_summaries),
    )
    title = _chat(
        "Based on the meeting transcript, generate a short professional meeting "
        "title (max 8 words). Only return the title, nothing else.",
        transcript[:2000],
        max_tokens=128,
    )
    action_items = _chat(
        "You are an expert meeting analyst. From the meeting transcript, extract "
        "all action items. For each provide the task description, owner, and "
        "deadline (write 'Not specified' if absent). Format as a numbered list. "
        "If none are found, say 'No action items found.'",
        transcript,
    )
    key_decisions = _chat(
        "You are an expert meeting analyst. From the meeting transcript, extract "
        "all key decisions made. Format as a numbered list. "
        "If none are found, say 'No key decisions found.'",
        transcript,
    )
    open_questions = _chat(
        "From the meeting transcript, extract all unresolved questions or topics "
        "needing follow-up. Format as a numbered list. "
        "If none are found, say 'No open questions found.'",
        transcript,
    )

    return {
        "title": title,
        "summary": summary,
        "action_items": action_items,
        "key_decisions": key_decisions,
        "open_questions": open_questions,
    }


def _tokenize(text: str) -> list[str]:
    return re.findall(r"\b\w+\b", text.lower())


def _relevant_chunks(transcript: str, question: str, limit: int = 4) -> list[str]:
    chunks = _split_text(transcript, chunk_size=500, overlap=50)
    query_terms = _tokenize(question)
    if not chunks or not query_terms:
        return []

    tokenized_chunks = [_tokenize(chunk) for chunk in chunks]
    document_frequency = Counter(
        token for tokens in tokenized_chunks for token in set(tokens)
    )
    average_length = sum(map(len, tokenized_chunks)) / len(tokenized_chunks)
    scored_chunks = []

    for index, tokens in enumerate(tokenized_chunks):
        frequencies = Counter(tokens)
        score = 0.0
        for term in query_terms:
            frequency = frequencies[term]
            if not frequency:
                continue
            inverse_frequency = math.log(
                1
                + (len(chunks) - document_frequency[term] + 0.5)
                / (document_frequency[term] + 0.5)
            )
            length_normalizer = 1.5 * (
                0.25 + 0.75 * len(tokens) / max(average_length, 1)
            )
            score += (
                inverse_frequency * frequency * 2.5 / (frequency + length_normalizer)
            )
        if score:
            scored_chunks.append((score, index))

    scored_chunks.sort(key=lambda result: (-result[0], result[1]))
    return [chunks[index] for _, index in scored_chunks[:limit]]


def answer_question(transcript: str, question: str) -> str:
    context = "\n\n".join(_relevant_chunks(transcript, question))
    if not context:
        context = "No matching transcript context was found."
    return _chat(
        "You are an expert meeting assistant. Answer the user's question based "
        "ONLY on the meeting transcript context below. If the answer is not "
        "present, say: 'I could not find this information in the meeting "
        "transcript.' Be concise and precise.\n\n"
        f"Meeting transcript context:\n{context}",
        question,
    )
