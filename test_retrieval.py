
from app.rag.retrieval.semantic_search import SemanticRetriever


def main():

    retriever = SemanticRetriever()

    questions = [
        "What activities are planned for December?",
        "What are the registration deadlines for the Tech Fest?",
        "What are the responsibilities of volunteers?",
        "Where will the cultural night take place?",
        "When is the Python workshop scheduled?",
        "What safety instructions should volunteers follow?"
    ]

    print("\n===== IMPROVED SOCIETY RAG RETRIEVAL =====")

    for question in questions:

        print("\n" + "=" * 70)

        print("QUESTION:", question)

        results = retriever.search(
            query=question,
            limit=3,
            candidate_limit=10
        )

        if not results:

            print("No relevant documents found.")

            continue

        for index, result in enumerate(results, start=1):

            print(f"\nRANK: {index}")

            print(
                "SOURCE:",
                result.payload.get("source_filename", "Unknown")
            )

            print(
                "CHUNK:",
                result.payload.get("chunk_index", "Unknown")
            )

            print(
                "RERANK SCORE:",
                round(result.score, 4)
            )

            print(
                "CONTENT:",
                result.payload.get("text", "")
            )

            print("-" * 70)


if __name__ == "__main__":
    main()
