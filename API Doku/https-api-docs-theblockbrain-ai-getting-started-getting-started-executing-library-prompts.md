The [Prompt Library](https://api.docs.theblockbrain.ai/concepts/knowledge-bots/prompts) (also referred to as the **Agent Library**) is the curated collection of reusable prompts, agent system messages, tool configurations, and patterns that power your Knowledge Bots. It standardizes how agents reason, retrieve, and act.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#working-with-template-prompts)    Working with Template Prompts

In most cases, working with prompt templates right from the Blockbrain UI is recommended. This allows quick and easy iteration and testing of prompts before using them in production environments.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#use-prompt-templates)    Use Prompt Templates

Executing prompt templates is done through the [Interact with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot)(`/user-input`) endpoint. When calling this endpoint, we need to consider two parameters.

The `agentTask` is the unique identifier for a specific agent task template. This needs to be used to reference and execute predefined workflows.

For the `actionType`, there are two relevant modes:

- `agent`: Executes the agent task from an existing message in a data-room without the option to provide additional details or instructions.

- `direct-agent`: Executes the agent task directly with additional text context.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#post-cortex-completions-v2-user-input)    Add User Messages

post

/cortex/completions/v2/user-input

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

string · enumOptionalPossible values:`gpt-3.5-turbo``gpt-4``gpt-4-1106-preview``gpt-4-vision``gpt-4o``gpt-4o-mini``gpt-45``gpt-5``gpt-5-mini``gpt-5-nano``gpt-5-chat``openai-o1``openai-o1-mini``openai-o3-mini``openai-o3``openai-o4-mini``openai-o3-pro``openai-gpt-4o-realtime-audio``azure-gpt-35-turbo``azure-gpt-4``azure-gpt-4-turbo``azure-gpt-4-turbo-vision``azure-gpt-4o``azure-gpt-4o-mini``azure-gpt-41``azure-gpt-41-mini``azure-gpt-41-nano``azure-gpt-5``azure-gpt-5-mini``azure-gpt-5-nano``azure-gpt-5-chat``azure-model-router``azure-openai-o1``azure-openai-o1-mini``azure-openai-o3-mini``azure-openai-o3``azure-openai-o4-mini``azure-openai-o3-pro``azure-gpt-4o-realtime-audio``azure-ai-deepseek-r1-us``anthropic-claude-v3-opus``anthropic-claude-v3-sonnet``anthropic-claude-v3-haiku``anthropic-claude-v3.5-sonnet``anthropic-claude-v3.5-sonnet-v2``anthropic-claude-v3.7-sonnet``anthropic-claude-v3.7-sonnet-thinking-mode``anthropic-claude-opus-4``anthropic-claude-sonnet-4``anthropic-claude-opus-4.1``google-gemini``google-gemini-1.0-vision``google-gemini-1.5-pro``google-gemini-1.5-flash``google-gemini-2.0-flash``google-gemini-2.0-flash-thinking-mode``google-gemini-2.0-flash-lite``google-gemini-2.5-pro``google-gemini-2.5-flash``google-gemini-2.5-flash-lite``google-vertex-gemma-2``google-vertex-mistral-large``google-vertex-mistral-nemo``google-vertex-codestral``google-anthropic-claude-v3-opus``google-anthropic-claude-v3-sonnet``google-anthropic-claude-v3-haiku``google-anthropic-claude-v3.5-sonnet``google-anthropic-claude-v3.5-sonnet-v2``google-anthropic-claude-v3.5-haiku``google-anthropic-claude-v3.7-sonnet``google-anthropic-claude-v3.7-sonnet-thinking-mode``google-anthropic-claude-opus-4``google-anthropic-claude-sonnet-4``google-anthropic-claude-opus-4.1``google-llama-405b-maas``google-llama-70b-maas``google-llama-8b-maas``google-llama-32-90b-vision-maas``google-llama-4-scout-17b-16e-maas``google-llama-4-maverick-17b-128e-maas``google-vertex-ai21-jamba-large``google-vertex-ai21-jamba-mini``deepseek-chat-v3``deepseek-reasoner``nebius-deepseek-chat-v3``nebius-deepseek-r1``xai-grok-3``xai-grok-3-mini``xai-grok-3-mini-thinking-mode``xai-grok-2-vision``xai-grok-4``mistral-medium``mistral-small``mistral-large``magistral-medium`

or

string · enumOptionalPossible values:`openai-dall-e-3``azure-dall-e-3``google-vertex-imagen``azure-gpt-image-1`

or

string · enumOptionalPossible values:`azure-sora``vertex-ai-veo-2``vertex-ai-veo-3``vertex-ai-veo-3-fast`

or

nullOptional

actionTypestring · enumOptionalDefault:`user`Possible values:`agent``user``replies-agent``replies-user``mobile-record``direct-agent`

convoIdstringRequired

sessionIdstringRequired

filesstring\[\]OptionalDefault:`[]`

Responses

200

Successful Response

```
No content
```

422

Validation Error

application/json

post

/cortex/completions/v2/user-input

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/completions/v2/user-input HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 300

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
  ]
}
```

200

Successful Response

```
No content
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#retrieving-agenttaskid)    Retrieving agentTaskId

To access the complete list of agent tasks for your bot call use `GET /cortex/active-bot/bot_id`. The response will contain an array of Agent Tasks associated with the bot, including their id, name, and prompt details.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#get-cortex-active-bot-bot_id)    Get Active Bot Details

get

/cortex/active-bot/{bot\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

bot\_idstringRequired

Responses

200

Successful Response

application/json

Responseany of

object · SelectedActiveBotDetailOptional

Show properties

or

object · CustomActiveBotDetailOptional

Show properties

422

Validation Error

application/json

get

/cortex/active-bot/{bot\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /cortex/active-bot/{bot_id} HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
```

200

Successful Response

Copy

```
{
  "_id": "text",
  "createdAt": "2026-01-19T06:34:53.656Z",
  "modifiedAt": "2026-01-19T06:34:53.656Z",
  "name": "text",
  "iconSignedUrl": "text",
  "iconUrl": "text",
  "voiceId": "text",
  "parentCortexBot": "text",
  "strategies": [\
    {\
      "name": "text",\
      "slug": "",\
      "description": "",\
      "icon": "",\
      "actions": [\
        {\
          "name": "text",\
          "slug": "",\
          "prompt": "",\
          "description": "",\
          "icon": "",\
          "isDefault": true\
        }\
      ],\
      "scopes": [\
        "scope-user"\
      ],\
      "isDefault": true\
    }\
  ],
  "enableVoiceInput": true,
  "model": "gpt-3.5-turbo",
  "agent": "text",
  "agentsConfig": {
    "ANY_ADDITIONAL_PROPERTY": {
      "capabilities": {
        "ANY_ADDITIONAL_PROPERTY": {
          "enabled": true
        }
      }
    }
  },
  "modelsFavorites": [\
    "gpt-3.5-turbo"\
  ],
  "agentsFavorites": [\
    "text"\
  ],
  "searchMethodType": 1,
  "agentTaskCategories": [\
    {\
      "category": {\
        "_id": "text",\
        "createdAt": "2026-01-19T06:34:53.656Z",\
        "modifiedAt": "2026-01-19T06:34:53.656Z",\
        "icon": "text",\
        "name": "text",\
        "owner": "text",\
        "count": 1,\
        "isPublic": false,\
        "isTemplate": false\
      },\
      "agentTasks": [\
        {\
          "_id": "text",\
          "createdAt": "2026-01-19T06:34:53.656Z",\
          "modifiedAt": "2026-01-19T06:34:53.656Z",\
          "name": "text",\
          "description": "text",\
          "type": "custom",\
          "isFavorite": false,\
          "isSelected": false,\
          "isActive": false\
        }\
      ]\
    }\
  ],
  "workflows": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T06:34:53.656Z",\
      "modifiedAt": "2026-01-19T06:34:53.656Z",\
      "botId": "text",\
      "name": "text",\
      "description": "text",\
      "isDefault": false,\
      "runModeDefault": "run_all_step",\
      "isDefaultContext": false,\
      "workflowSteps": [\
        {\
          "workflowId": "text",\
          "stepType": "prompt",\
          "name": "text",\
          "runModeDefault": "run_all_step",\
          "apiUrl": "https://example.com",\
          "attachPreviousStepOutput": false,\
          "auth": {\
            "type": "basic",\
            "username": "text",\
            "password": "text"\
          },\
          "headers": [\
            {\
              "key": "text",\
              "value": "text",\
              "isActive": true\
            }\
          ],\
          "payload": {\
            "ANY_ADDITIONAL_PROPERTY": "anything"\
          },\
          "queryParams": [\
            {\
              "key": "text",\
              "value": "text",\
              "isActive": true\
            }\
          ],\
          "method": "GET",\
          "timeout": 10,\
          "retries": 3,\
          "_id": "text",\
          "createdAt": "2026-01-19T06:34:53.656Z",\
          "modifiedAt": "2026-01-19T06:34:53.656Z"\
        }\
      ]\
    }\
  ],
  "draft_note": {
    "targetMessageId": "text",
    "convoId": "text",
    "summary": "text",
    "title": "New Note",
    "createdAt": "2026-01-19T06:34:53.656Z",
    "modifiedAt": "2026-01-19T06:34:53.656Z"
  },
  "botTemplate": "retriever",
  "archivedAt": "2026-01-19T06:34:53.656Z",
  "knowledgeBase": "text",
  "contributedDatabase": [\
    "text"\
  ],
  "advancedSetting": {
    "botId": "text",
    "advancedFeatures": [\
      {\
        "key": "text",\
        "isActive": false\
      }\
    ],
    "actionButtons": [\
      {\
        "key": "text",\
        "isRight": false,\
        "index": 1,\
        "isActive": false\
      }\
    ]
  },
  "isPublic": false,
  "isEditor": false,
  "chatMode": "normal",
  "enableReranker": true,
  "enableAgentRetrieval": false,
  "isTemplate": false,
  "enableDefaultIntentAgent": false,
  "enableDefaultWebSearch": false,
  "defaultWebSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search"
  },
  "dataRetentionConfig": {
    "isTemporary": true,
    "retentionPeriodDay": 1,
    "enableDataRetention": true
  },
  "status": "active",
  "keysNotification": [\
    "text"\
  ],
  "mobileAccessMode": "off",
  "parentAccessMode": "private",
  "isCompanyGptBot": false
}
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#create-and-manage-prompt-templates-api)    Create and Manage Prompt Templates (API)

If preferred, the management of prompt templates can also be done through the API.

#### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#undefined)

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#post-cortex-agent-task)    Create Agent Task

post

/cortex/agent-task

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

category\_idstringRequired

namestringRequired

promptstringRequired

typestring · enumOptionalDefault:`custom`Possible values:`custom``template``tenant`

descriptionany ofOptional

stringOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · AgentTaskDetailedDTO

Show properties

422

Validation Error

application/json

post

/cortex/agent-task

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/agent-task HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 89

{
  "category_id": "text",
  "name": "text",
  "prompt": "text",
  "type": "custom",
  "description": "text"
}
```

200

Successful Response

Copy

```
{
  "_id": "text",
  "createdAt": "2026-01-19T06:34:53.656Z",
  "modifiedAt": "2026-01-19T06:34:53.656Z",
  "category_id": "text",
  "name": "text",
  "type": "custom",
  "description": "text",
  "category": {
    "_id": "text",
    "createdAt": "2026-01-19T06:34:53.656Z",
    "modifiedAt": "2026-01-19T06:34:53.656Z",
    "icon": "text",
    "name": "text",
    "owner": "text",
    "count": 1,
    "isPublic": false,
    "isTemplate": false
  },
  "isFavorite": false,
  "isSelected": false,
  "isActive": false,
  "categoryName": "text"
}
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts\#get-cortex-agent-task-agent_task_id)    Get Detailed Agent Task

get

/cortex/agent-task/{agent\_task\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

agent\_task\_idstringRequired

Responses

200

Successful Response

application/json

Responseobject · AgentTaskPromptDetailedDTO

Show properties

422

Validation Error

application/json

get

/cortex/agent-task/{agent\_task\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /cortex/agent-task/{agent_task_id} HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
```

200

Successful Response

Copy

```
{
  "_id": "text",
  "createdAt": "2026-01-19T06:34:53.656Z",
  "modifiedAt": "2026-01-19T06:34:53.656Z",
  "category_id": "text",
  "name": "text",
  "type": "custom",
  "description": "text",
  "category": {
    "_id": "text",
    "createdAt": "2026-01-19T06:34:53.656Z",
    "modifiedAt": "2026-01-19T06:34:53.656Z",
    "icon": "text",
    "name": "text",
    "owner": "text",
    "count": 1,
    "isPublic": false,
    "isTemplate": false
  },
  "isFavorite": false,
  "isSelected": false,
  "isActive": false,
  "categoryName": "text",
  "prompt": "text"
}
```

[PreviousUpload and Work with Files](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files) [NextKnowledge Management](https://api.docs.theblockbrain.ai/getting-started/knowledge-management)

Last updated 3 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject