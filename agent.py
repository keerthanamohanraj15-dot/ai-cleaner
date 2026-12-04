import ollama

MODEL_NAME = "llama3.2:latest"


def analyze_email(subject, sender, body):

    prompt = f"""
    You are an AI Email Cleaner.

    Analyze the following email.

    Subject: {subject}
    Sender: {sender}
    Email Content: {body}

    Classify this email into ONLY one category:

    - Important
    - Personal
    - Work
    - Promotions
    - Notifications
    - Spam-like
    - Unnecessary

    Also provide:
    1. Category
    2. Short summary
    3. Reason for classification

    Do not make deletion decisions.
    """

    response = ollama.chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ]
    )

    return response["message"]["content"]