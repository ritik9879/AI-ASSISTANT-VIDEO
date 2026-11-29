from langchain_core.runnables import RunnableLambda

from core.sarvam_chat import chat_completion


def get_llm(temperature: float = 0.3) -> RunnableLambda:
    def invoke(prompt_value) -> str:
        messages = [
            {
                "role": {"system": "system", "human": "user", "ai": "assistant"}.get(
                    message.type, "user"
                ),
                "content": message.content,
            }
            for message in prompt_value.to_messages()
        ]
        return chat_completion(messages, temperature=temperature)

    return RunnableLambda(invoke)
