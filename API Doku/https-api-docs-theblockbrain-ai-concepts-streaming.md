SSE provides a lightweight one-way stream over HTTP where the server pushes incremental tokens/events to the client for responsive UIs and long-running completions

#### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#key-concepts)    Key concepts

- **Transport**: HTTP with `Content-Type: text/event-stream`, connection kept open.

- **Events**: Lines prefixed by `event:` and `data:`; each event ends with a blank line.

- **Heartbeat**: Periodic comments (`: ping`) keep the connection alive.

- **Termination**: A final event (e.g., `event: done`) or stream close.

#### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#typical-flow)    Typical flow

1. Client sends a completion request indicating streaming mode.

2. Server responds with `text/event-stream` and starts sending tokens/events.

3. Client renders tokens incrementally and listens for terminal event.

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#full-stream-of-sse-example)    Full stream of SSE Example

SSE Example

## [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#how-our-sse-works)    How our SSE works

Overview of our streaming SSE

Our streaming communication flow consists of four main components:

- Client

- Streaming Service

- Completion Service

- AI Provider

The sequence can be broken down into several key phases:

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#initial-connection-setup)    Initial Connection Setup

- The Client initiates a connection to the Streaming Service using URL endpoint `/message-stream/{convo_id}/{session_id}`

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#get-message-stream-convo_id-session_id)    Subscribe Message Stream

get

/message-stream/{convo\_id}/{session\_id}

Path parameters

convo\_idstringRequired

session\_idstringRequired

Responses

200

Successful Response

application/json

Responseany

422

Validation Error

application/json

get

/message-stream/{convo\_id}/{session\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /message-stream/{convo_id}/{session_id} HTTP/1.1
Host:
Accept: */*
```

200

Successful Response

```
No content
```

- Upon connection established, the Streaming Service responds with a `connected` event

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#request-initiation)    Request Initiation

- The Client sends a request to the Completion Service using URL endpoint `/cortex/completion/user-input`

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#post-cortex-completions-user-input)    Add User Messages

post

/cortex/completions/user-input

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

contentany ofOptional

stringOptional

or

nullOptional

messageTypeany ofOptional

string · enumOptionalPossible values:`user-idea``user-question`

or

nullOptional

messageIdany ofOptional

stringOptional

or

nullOptional

selectedStrategyany ofOptional

stringOptional

or

nullOptional

selectedActionany ofOptional

stringOptional

or

nullOptional

agentTaskIdany ofOptional

stringOptional

or

nullOptional

targetTextany ofOptional

stringOptional

or

nullOptional

messageIdsany ofOptionalDefault:`[]`

string\[\]Optional

or

nullOptional

targetFullContentany ofOptional

stringOptional

or

nullOptional

modelany ofOptional

string · enumOptionalPossible values:`gpt-3.5-turbo``gpt-4``gpt-4-1106-preview``gpt-4-vision``gpt-4o``gpt-4o-mini``gpt-45``gpt-5``gpt-5.2``gpt-5.2-low-thinking``gpt-5.2-high-thinking``gpt-5.2-none-thinking-with-search``gpt-5.2-low-thinking-with-search``gpt-5.2-thinking-with-search``gpt-5-mini``gpt-5-nano``gpt-5-chat``openai-o1``openai-o1-mini``openai-o3-mini``openai-o3``openai-o4-mini``openai-o3-pro``openai-gpt-4o-realtime-audio``openai-gpt-realtime``azure-gpt-35-turbo``azure-gpt-4``azure-gpt-4-turbo``azure-gpt-4-turbo-vision``azure-gpt-4o``azure-gpt-4o-mini``azure-gpt-41``azure-gpt-41-mini``azure-gpt-41-nano``azure-gpt-5``azure-gpt-5-mini``azure-gpt-5-nano``azure-gpt-5-chat``azure-gpt-5-codex``azure-gpt-51-codex``azure-gpt-51-codex-max``azure-gpt-51``azure-gpt-51-low-thinking``azure-gpt-51-none-thinking``azure-gpt-51-high-thinking``azure-gpt-52``azure-model-router``azure-openai-o1``azure-openai-o1-mini``azure-openai-o3-mini``azure-openai-o3``azure-openai-o4-mini``azure-openai-o3-pro``azure-gpt-4o-realtime-audio``azure-gpt-realtime``azure-ai-deepseek-r1-us``anthropic-claude-v3-opus``anthropic-claude-v3-sonnet``anthropic-claude-v3-haiku``anthropic-claude-v3.5-sonnet``anthropic-claude-v3.5-sonnet-v2``anthropic-claude-v3.7-sonnet``anthropic-claude-v3.7-sonnet-thinking-mode``anthropic-claude-opus-4``anthropic-claude-sonnet-4``anthropic-claude-opus-4.1``anthropic-claude-opus-4.5``anthropic-claude-sonnet-4.5``anthropic-claude-haiku-4.5``google-gemini``google-gemini-1.0-vision``google-gemini-1.5-pro``google-gemini-1.5-flash``google-gemini-2.0-flash``google-gemini-2.0-flash-thinking-mode``google-gemini-2.0-flash-lite``google-gemini-2.5-pro``google-gemini-2.5-flash``google-gemini-2.5-flash-lite``google-gemini-3-pro``google-gemini-3-flash-preview``google-vertex-gemma-2``google-vertex-mistral-large``google-vertex-mistral-nemo``google-vertex-codestral``google-anthropic-claude-v3-opus``google-anthropic-claude-v3-sonnet``google-anthropic-claude-v3-haiku``google-anthropic-claude-v3.5-sonnet``google-anthropic-claude-v3.5-sonnet-v2``google-anthropic-claude-v3.5-haiku``google-anthropic-claude-v3.7-sonnet``google-anthropic-claude-v3.7-sonnet-thinking-mode``google-anthropic-claude-opus-4``google-anthropic-claude-sonnet-4``google-anthropic-claude-opus-4.1``google-anthropic-claude-opus-4.5``google-anthropic-claude-sonnet-4.5``google-anthropic-claude-haiku-4.5``google-llama-405b-maas``google-llama-70b-maas``google-llama-8b-maas``google-llama-32-90b-vision-maas``google-llama-4-scout-17b-16e-maas``google-llama-4-maverick-17b-128e-maas``google-vertex-ai21-jamba-large``google-vertex-ai21-jamba-mini``deepseek-chat-v3``deepseek-reasoner``nebius-deepseek-chat-v3``nebius-deepseek-r1``xai-grok-3``xai-grok-3-mini``xai-grok-3-mini-thinking-mode``xai-grok-2-vision``xai-grok-4``mistral-medium``mistral-small``mistral-large``magistral-medium``ionos-teuken-7b``ionos-llama-3.1-8b``ionos-mistral-nemo-12b``ionos-mistral-small-24b``ionos-llama-3.3-70b``ionos-llama-3.1-405b``ionos-gpt-oss-120b``azure-gpt-image-1``azure-gpt-image-15``google-vertex-25-flash-image``google-vertex-imagen-4-generate``nebius-flux-schnell``google-vertex-3-pro-image`

or

string · enumOptionalPossible values:`openai-dall-e-3``azure-dall-e-3``google-vertex-imagen``azure-gpt-image-1``azure-gpt-image-15``google-vertex-25-flash-image``google-vertex-imagen-4-generate``nebius-flux-schnell``google-vertex-3-pro-image`

or

string · enumOptionalPossible values:`azure-sora``vertex-ai-veo-2``vertex-ai-veo-3``vertex-ai-veo-3-fast`

or

string · enumOptionalPossible values:`mistral-ocr-eu`

or

nullOptional

actionTypestring · enumOptionalDefault:`user`Possible values:`agent``user``replies-agent``replies-user``mobile-record``direct-agent`

convoIdstringRequired

sessionIdstringRequired

filesstring\[\]OptionalDefault:`[]`

enableStreamingany ofOptionalDefault:`true`

booleanOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseany

422

Validation Error

application/json

post

/cortex/completions/user-input

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/completions/user-input HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 323

{
  "content": "text",
  "messageType": "user-idea",
  "messageId": "text",
  "selectedStrategy": "text",
  "selectedAction": "text",
  "agentTaskId": "text",
  "targetText": "text",
  "messageIds": [\
    "text"\
  ],
  "targetFullContent": "text",
  "model": "gpt-3.5-turbo",
  "actionType": "user",
  "convoId": "text",
  "sessionId": "text",
  "files": [\
    "text"\
  ],
  "enableStreaming": true
}
```

200

Successful Response

```
No content
```

- The Completion Service forwards this request to the AI Provider with streaming enabled, the actual endpoint varies by each AI Provider (OpenAI, Azure, Anthropic, Google, ...)

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#streaming-process)    Streaming Process

- Streaming begins with a `message_start` event propagating from the Completion Service to the Streaming Service via the streaming bus, then the Streaming Service forwards it to the Client, indicating that the service has started working to generate a response.

- The AI Provider streams generated tokens incrementally to the Completion Service.

- Each token is forwarded along with the `new_token` events through the chain: AI Provider → Completion Service → Streaming Service → Client.

- This token streaming process repeats multiple times until text generation is complete.

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#completion-and-persistence)    Completion and Persistence

- The Completion Service signals `message_end` when text generation is complete.

- The response message is persisted internally by the Completion Service.

- A `message_ready` event is sent to indicate the full response message is now available for further processing (copy, delete, generate text-to-speech, ...).

- The Completion Service returns a `200 OK` response to the original client request.

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#connection-termination)    Connection Termination

- The sequence ends with the Streaming Service closing the connection to the Client.

## [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming\#list-of-sse-events)    List of SSE Events

Beside the main SSE Events, there are others that provide extra information about the completion request, the details are as below:

Event: connected [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming#event-connected)

Event: `connected` \- The stream is connected

Typescript Interface

Copy

```
interface SSEData {
  message: string;
}
```

Example Data:

Copy

```
{
  "message": "Connection established"
}
```

Event: user\_message [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming#event-user_message)

Event: `user_message` \- The input message is successfully saved and can be used for further process (copy, delete, generate text-to-speech, ...)

Typescript Interface

Copy

```
interface UserMessage {
  _id: string;
  createdAt: string;
  modifiedAt: string;
  botId: string;
  userId: string;
  content: string;
  role: string;
  model: string;
  messageType: string;
  status: string;
}
```

Example Data:

Copy

```
{
  "_id": "678097bc45b174911deeeb44",
  "createdAt": "2025-01-10T03:45:00.534383",
  "modifiedAt": "2025-01-10T03:45:00.534384",
  "botId": "6628fddb8c9b707741f7b551",
  "userId": "255317220014445068",
  "content": "hello",
  "role": "user",
  "model": "azure-gpt-4o",
  "messageType": "user-question",
  "status": "activate"
}
```

Event: message\_start [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming#event-message_start)

Event: `message_start` \- The reply message is about to be sent

Typescript Interface

Copy

```
interface MessageStartEvent {
  role: string; // The role of the reply message, e.g. assistant
  gid: string; // The id of the reply message
}
```

Example Data:

Copy

```
{
  "role": "assistant",
  "gid": "678097bc45b174911deeeb45"
}
```

Event: new\_token [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming#event-new_token)

Event: `new_token` \- A new token is sent

Typescript Interface

Copy

```
interface NewTokenEvent {
  role: string;
  token: string; // The new token to append
  gid: string; // The gid of the reply message
}
```

Example Data:

Copy

```
{
  "role": "assistant",
  "token": "Hello",
  "gid": "678097bc45b174911deeeb45"
}
```

Event: message\_end [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming#event-message_end)

Event: `message_end` \- The reply message is complete

Typescript Interface

Copy

```
interface MessageEndEvent {
  role: string;
  gid: string;
}
```

Example Data:

Copy

```
{
  "role": "assistant",
  "gid": "678097bc45b174911deeeb45"
}
```

Event: message\_ready [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/streaming#event-message_ready)

Event: `message_ready` \- The reply message is successfully saved and can be used for further process (copy, delete, generate text-to-speech, ...)

Typescript Interface

Copy

```
interface MessageReadyEvent {
  messageIds: string[]; // List of new messages that are successfully saved
}
```

Example Data:

Copy

```
{
  "messageIds": ["678097bc45b174911deeeb45"]
}
```

[PreviousData Rooms](https://api.docs.theblockbrain.ai/concepts/data-room) [NextDocument Databases](https://api.docs.theblockbrain.ai/concepts/knowledge-base)

Last updated 3 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject