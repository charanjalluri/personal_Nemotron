from flask import Flask, render_template, request, jsonify
from openai import OpenAI

import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.environ.get("NVIDIA_API_KEY", "")
)

# Note: nvidia/nemotron-3-super-120b-a12b is the legacy model
MODEL = "nvidia/nemotron-3-super-120b-a12b"


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():

    data = request.json
    question = data.get("message", "")

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": "You are a helpful AI assistant."
            },
            {
                "role": "user",
                "content": question
            }
        ],
        temperature=1,
        top_p=0.95,
        max_tokens=2048
    )

    answer = response.choices[0].message.content

    return jsonify({
        "answer": answer
    })


if __name__ == "__main__":
    app.run(debug=True)