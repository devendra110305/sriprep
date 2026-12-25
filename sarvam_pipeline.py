import os
from dotenv import load_dotenv
from sarvamai import SarvamAI

load_dotenv()
client = SarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"])

def generate_practice_question(topic: str, language: str = "Telugu") -> str:
    response = client.chat.completions(
        model="sarvam-105b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a multilingual technical study mentor. Ask one crisp viva/interview "
                    "question on the given topic in the requested language, keeping English "
                    "technical terms in English, and list 3 key points the answer must cover."
                ),
            },
            {"role": "user", "content": f"Topic: {topic}\nLanguage: {language}"},
        ],
        temperature=0.4,
        reasoning_effort="low",
        max_tokens=3000,
    )
    return response.choices[0].message.content or ""

if __name__ == "__main__":
    print(generate_practice_question("RAG (Retrieval-Augmented Generation)", "Telugu"))