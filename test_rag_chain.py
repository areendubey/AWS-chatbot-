
from app.rag.generation import RAGChain

def main():
    print("Initializing Society RAG + Gemini...")

    rag = RAGChain()

    question = "What is the registration deadline for the intergalactic space research competition?"

    print(f"\nQuestion: {question}")
    print("\nGenerating answer...\n")

    result = rag.answer(
        question=question,
        limit=3,
        candidate_limit=10,
    )

    print("=" * 60)
    print("SOCIETY CHATBOT RESPONSE")
    print("=" * 60)

    print("\nAnswer:")
    print(result["answer"])

    print("\nSources:")

    for source in result["sources"]:
        print(
            f"- {source['filename']} "
            f"(Page: {source['page_number']}, "
            f"Chunk: {source['chunk_index']})"
        )

    print("\nStatus:", result["status"])
    print("=" * 60)


if __name__ == "__main__":
    main()
