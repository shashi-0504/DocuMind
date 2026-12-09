
import requests

API_URL = "http://127.0.0.1:8000/ask"

DOCUMENT_ID = "f241100d-7847-40bf-b813-831faf86609a"

TEST_CASES = [
    {
        "question": "What is the main objective of this study?",
        "expected": ["Daily Global Solar Radiation", "satellite imagery"]
    },
    {
        "question": "Which ML approaches were used in this study?",
        "expected": ["ANN", "SVM"]
    },
    {
        "question": "What does ANN stand for?",
        "expected": ["Artificial Neural Network"]
    },
    {
        "question": "What does SVM stand for?",
        "expected": ["Support Vector Machine"]
    },
    {
        "question": "Which model performed better?",
        "expected": ["ANN"]
    },
    {
        "question": "What was the RMSE of ANN?",
        "expected": ["212.21"]
    },
    {
        "question": "What was the RMSE of SVM?",
        "expected": ["441.95"]
    },
    {
        "question": "What are the six factors affecting global solar radiation?",
        "expected": [
            "Cloud Cover",
            "Atmospheric Conditions",
            "Geographical Location",
            "Seasonal Variations",
            "Time of Day",
            "Altitude"
        ]
    },
    {
        "question": "What are the disadvantages of ML-based solar radiation prediction systems?",
        "expected": [
            "Data Dependency",
            "High Computational Cost",
            "Complexity of Models",
            "Need for Expertise"
        ]
    },
    {
        "question": "Which programming language and ML frameworks are listed?",
        "expected": ["Python", "Scikit-learn", "TensorFlow", "Keras"]
    }
]


def print_retrieved_chunks(chunks):

    for index, chunk in enumerate(chunks, start=1):

        print(f"\nChunk {index}")
        print("Page:", chunk.get("page"))
        print("Distance:", chunk.get("distance"))
        print("Content:", chunk.get("text"))


def run_evaluation():

    passed = 0

    for index, test in enumerate(TEST_CASES, start=1):

        print(f"\n{'=' * 55}")
        print(f"TEST {index}: {test['question']}")
        print("=" * 55)

        payload = {
            "document_id": DOCUMENT_ID,
            "question": test["question"]
        }

        try:

            response = requests.post(
                API_URL,
                params=payload,
                timeout=180
            )

            if response.status_code != 200:
                print("HTTP Status:", response.status_code)
                print("FastAPI Error Details:", response.text)
                continue

            result = response.json()

            answer = result.get("answer", "")

            # Inspect actual retrieved chunks for failed tests
            if index in [1, 5, 9]:

                print("\n--- NORMAL RETRIEVAL ---")
                print_retrieved_chunks(
                    result.get("normal_retrieved_chunks", [])
                )

                print("\n--- CONTEXTUAL RETRIEVAL ---")
                print_retrieved_chunks(
                    result.get("contextual_retrieved_chunks", [])
                )

                print("\n--- FINAL SELECTED CHUNKS ---")
                print_retrieved_chunks(
                    result.get("final_retrieved_chunks", [])
                )

                print("\nContextual Query:")
                print(result.get("contextual_query"))

            print("\nAnswer:")
            print(answer)

            missing = [
                keyword
                for keyword in test["expected"]
                if keyword.lower() not in answer.lower()
            ]

            if not missing:

                print("\nRESULT: PASS")
                passed += 1

            else:

                print("\nRESULT: REVIEW")
                print("Missing keywords:", missing)

        except requests.RequestException as error:

            print("\nRESULT: ERROR")
            print(error)

    print("\n========== EVALUATION SUMMARY ==========")
    print("Total tests:", len(TEST_CASES))
    print("Passed keyword checks:", passed)
    print("Needs review:", len(TEST_CASES) - passed)


if __name__ == "__main__":
    run_evaluation()
