import os
from teams.apps import App
from teams.ai import ChatPrompt
from teams.openai import OpenAIChatModel

model = OpenAIChatModel(
    api_key=os.environ["AZURE_OPENAI_API_KEY"],
    endpoint=os.environ["AZURE_OPENAI_ENDPOINT"],
    api_version=os.environ.get("AZURE_OPENAI_API_VERSION", "2024-06-01"),
    model=os.environ.get("AZURE_OPENAI_MODEL_DEPLOYMENT_NAME", "gpt-4o"),
)

app = App()

@app.on("message")
async def on_message(context):
    prompt = ChatPrompt(
        instructions="{{AGENT_INSTRUCTIONS}}",
        model=model,
        messages=context.state.get("messages", []),
    )
    response = await prompt.send(context.activity.text)
    await context.send({"type": "message", "text": response})
    context.state["messages"] = prompt.messages

app.start()
