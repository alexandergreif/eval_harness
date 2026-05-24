[Data Rooms](https://api.docs.theblockbrain.ai/concepts/data-room) are individual chat threads that you can create at the left side of the Knowledge Bot. This is where you start a conversation with the Knowledge Bot. It is a secure, organized workspace where users can centralize and manage project-specific knowledge.

**Each room includes:**

- **Chat thread**: Start conversations, ask questions, or use the Prompt Library and Workflows to speed up your prompt needs.

- **Data**: Upload or connect files, links, databases, and other types of data inside that room. So answers from AI stay focused on that topic.

- **Settings**: Control what knowledge is connected, what AI models (LLMs) are used, and how the room behaves.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot\#create-a-new-dataroom-conversation)    Create a new Dataroom / Conversation

The bot id from from the [Create a Knowledge Bot (by UI)](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot) is: `68af28**********499e97bf`

Use the following url to send the request:

`https://blocky.theblockbrain.ai/cortex/active-bot/68af28**********499e97bf/convo`

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot\#post-cortex-active-bot-bot_id-convo)    Add Convo To Bot

post

/cortex/active-bot/{bot\_id}/convo

Creates a new active bot if it doesn't exist and adds a new dataroom / conversation to that active bot.

This endpoint accepts both `bot_id` of a pre-defined bot and an active bot. In the case of a pre-defined bot,
an active bot linked to this pre-defined bot will be fetched or created, and then used to link with the new data room.

The new data room is attached to the active bot, regardless.

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

bot\_idstringRequired

Body

application/json

application/json

dataroomIdany ofOptional

stringOptional

or

nullOptional

convoNameany ofOptional

stringOptional

or

nullOptional

defaultLanguageany ofOptionalDefault:`English`

stringOptional

or

nullOptional

sessionIdany ofOptional

stringOptional

or

nullOptional

isDefaultConvoNameany ofOptionalDefault:`true`

booleanOptional

or

nullOptional

isCompanyGptBotany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

lengthPresetany ofOptional

string · enumOptionalPossible values:`automatic``very-short``short``normal``long``extra-long`

or

nullOptional

enableGenerateImageany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

enableGenerateVideoany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

enableWebSearchany ofOptional

booleanOptional

or

nullOptional

webSearchTypeany ofOptional

string · enumOptionalPossible values:`normal_web_search``pro_web_search``pro_r_web_search`

or

nullOptional

webSearchConfigany ofOptional

object · WebSearchConfigOptional

Show properties

or

nullOptional

modelany ofOptional

string · enumOptionalPossible values:`gpt-3.5-turbo``gpt-4``gpt-4-1106-preview``gpt-4-vision``gpt-4o``gpt-4o-mini``gpt-45``gpt-5``gpt-5.2``gpt-5.2-low-thinking``gpt-5.2-high-thinking``gpt-5.2-none-thinking-with-search``gpt-5.2-low-thinking-with-search``gpt-5.2-thinking-with-search``gpt-5-mini``gpt-5-nano``gpt-5-chat``openai-o1``openai-o1-mini``openai-o3-mini``openai-o3``openai-o4-mini``openai-o3-pro``openai-gpt-4o-realtime-audio``openai-gpt-realtime``azure-gpt-35-turbo``azure-gpt-4``azure-gpt-4-turbo``azure-gpt-4-turbo-vision``azure-gpt-4o``azure-gpt-4o-mini``azure-gpt-41``azure-gpt-41-mini``azure-gpt-41-nano``azure-gpt-5``azure-gpt-5-mini``azure-gpt-5-nano``azure-gpt-5-chat``azure-gpt-5-codex``azure-gpt-51-codex``azure-gpt-51-codex-max``azure-gpt-51``azure-gpt-51-low-thinking``azure-gpt-51-none-thinking``azure-gpt-51-high-thinking``azure-gpt-52``azure-model-router``azure-openai-o1``azure-openai-o1-mini``azure-openai-o3-mini``azure-openai-o3``azure-openai-o4-mini``azure-openai-o3-pro``azure-gpt-4o-realtime-audio``azure-gpt-realtime``azure-ai-deepseek-r1-us``anthropic-claude-v3-opus``anthropic-claude-v3-sonnet``anthropic-claude-v3-haiku``anthropic-claude-v3.5-sonnet``anthropic-claude-v3.5-sonnet-v2``anthropic-claude-v3.7-sonnet``anthropic-claude-v3.7-sonnet-thinking-mode``anthropic-claude-opus-4``anthropic-claude-sonnet-4``anthropic-claude-opus-4.1``anthropic-claude-opus-4.5``anthropic-claude-sonnet-4.5``anthropic-claude-haiku-4.5``google-gemini``google-gemini-1.0-vision``google-gemini-1.5-pro``google-gemini-1.5-flash``google-gemini-2.0-flash``google-gemini-2.0-flash-thinking-mode``google-gemini-2.0-flash-lite``google-gemini-2.5-pro``google-gemini-2.5-flash``google-gemini-2.5-flash-lite``google-gemini-3-pro``google-gemini-3-flash-preview``google-vertex-gemma-2``google-vertex-mistral-large``google-vertex-mistral-nemo``google-vertex-codestral``google-anthropic-claude-v3-opus``google-anthropic-claude-v3-sonnet``google-anthropic-claude-v3-haiku``google-anthropic-claude-v3.5-sonnet``google-anthropic-claude-v3.5-sonnet-v2``google-anthropic-claude-v3.5-haiku``google-anthropic-claude-v3.7-sonnet``google-anthropic-claude-v3.7-sonnet-thinking-mode``google-anthropic-claude-opus-4``google-anthropic-claude-sonnet-4``google-anthropic-claude-opus-4.1``google-anthropic-claude-opus-4.5``google-anthropic-claude-sonnet-4.5``google-anthropic-claude-haiku-4.5``google-llama-405b-maas``google-llama-70b-maas``google-llama-8b-maas``google-llama-32-90b-vision-maas``google-llama-4-scout-17b-16e-maas``google-llama-4-maverick-17b-128e-maas``google-vertex-ai21-jamba-large``google-vertex-ai21-jamba-mini``deepseek-chat-v3``deepseek-reasoner``nebius-deepseek-chat-v3``nebius-deepseek-r1``xai-grok-3``xai-grok-3-mini``xai-grok-3-mini-thinking-mode``xai-grok-2-vision``xai-grok-4``mistral-medium``mistral-small``mistral-large``magistral-medium``ionos-teuken-7b``ionos-llama-3.1-8b``ionos-mistral-nemo-12b``ionos-mistral-small-24b``ionos-llama-3.3-70b``ionos-llama-3.1-405b``ionos-gpt-oss-120b``azure-gpt-image-1``azure-gpt-image-15``google-vertex-25-flash-image``google-vertex-imagen-4-generate``nebius-flux-schnell``google-vertex-3-pro-image`

or

string · enumOptionalPossible values:`openai-dall-e-3``azure-dall-e-3``google-vertex-imagen``azure-gpt-image-1``azure-gpt-image-15``google-vertex-25-flash-image``google-vertex-imagen-4-generate``nebius-flux-schnell``google-vertex-3-pro-image`

or

nullOptional

imageModelany ofOptional

string · enumOptionalPossible values:`openai-dall-e-3``azure-dall-e-3``google-vertex-imagen``azure-gpt-image-1``azure-gpt-image-15``google-vertex-25-flash-image``google-vertex-imagen-4-generate``nebius-flux-schnell``google-vertex-3-pro-image`

or

nullOptional

agentany ofOptional

stringOptional

or

nullOptional

customAgentIdany ofOptional

stringOptional

or

nullOptional

isTemporaryany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

isDefaultGreetingany ofOptionalDefault:`true`

booleanOptional

or

nullOptional

isDefaultDataroomany ofOptionalDefault:`true`

booleanOptional

or

nullOptional

networkany ofOptional

stringOptional

or

nullOptional

networkCapabilitiesany ofOptional

string\[\]Optional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · DataRoomCreateResponseDTO

Show properties

422

Validation Error

application/json

post

/cortex/active-bot/{bot\_id}/convo

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/active-bot/{bot_id}/convo HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 584

{
  "dataroomId": "text",
  "convoName": "text",
  "defaultLanguage": "English",
  "sessionId": "text",
  "isDefaultConvoName": true,
  "isCompanyGptBot": false,
  "lengthPreset": "automatic",
  "enableGenerateImage": false,
  "enableGenerateVideo": false,
  "enableWebSearch": true,
  "webSearchType": "normal_web_search",
  "webSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search",
    "isLinkupDeepSearch": false
  },
  "model": "gpt-3.5-turbo",
  "imageModel": "openai-dall-e-3",
  "agent": "text",
  "customAgentId": "text",
  "isTemporary": false,
  "isDefaultGreeting": true,
  "isDefaultDataroom": true,
  "network": "text",
  "networkCapabilities": [\
    "text"\
  ]
}
```

200

Successful Response

Copy

```
{
  "dataRoomId": "text",
  "activeBotId": "text"
}
```

The response contains the `dataRoomId` of the data room, and the `activeBotId` of the knowledge bot to which the data room is attached. This `activeBotId` is required to access and manage data rooms.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot\#next-steps)    Next Steps

Now that you have a working Dataroom, time to [Interact with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot).

[PreviousCreate Knowledge Bot (by API)](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot/create-knowledge-bot) [NextInteract with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot)

Last updated 3 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject