import { App } from '@microsoft/teams.apps';
import { ChatPrompt } from '@microsoft/teams.ai';
import { OpenAIChatModel } from '@microsoft/teams.openai';

const model = new OpenAIChatModel({
  apiKey: process.env.AZURE_OPENAI_API_KEY!,
  endpoint: process.env.AZURE_OPENAI_ENDPOINT!,
  apiVersion: process.env.AZURE_OPENAI_API_VERSION || '2024-06-01',
  model: process.env.AZURE_OPENAI_MODEL_DEPLOYMENT_NAME || 'gpt-4o',
});

const app = new App();

app.on('message', async ({ send, activity, state }) => {
  const prompt = new ChatPrompt({
    instructions: `{{AGENT_INSTRUCTIONS}}`,
    model,
    messages: state.messages || [],
  });

  // Register tools/functions here:
  // prompt.function('tool_name', 'description', schema, handler);

  const response = await prompt.send(activity.text);
  await send({ type: 'message', text: response });
  state.messages = prompt.messages;
});

await app.start();
console.log('Agent is running');
