## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot/create-knowledge-bot\#custom-knowledge-bots)    Custom Knowledge Bots

A custom Knowledge Bots is only accessible by the creator. It is useful for testing your own configuration before deploying it to workshop and rolling out for all users in your organization.

Read the deep-dive of [Knowledge Bots](https://api.docs.theblockbrain.ai/concepts/knowledge-bots) in the  section to gain a deeper understanding.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot/create-knowledge-bot\#creating-a-custom-knowledge-bot-via-api)    Creating a Custom Knowledge Bot via API

Use this example request to create a new custom bot:

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot/create-knowledge-bot\#post-cortex-bot)    Create Cortex Bot

post

/cortex/bot

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

namestringRequired

iconUrlany ofOptional

stringOptional

or

nullOptional

systemMessagestringRequired

defaultGreetingsstringRequired

isDefaultBotany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

isEnableInitialQuestionsany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

descriptionany ofOptionalDefault:`""`

stringOptional

or

nullOptional

tagsany ofOptionalDefault:`[]`

string\[\]Optional

or

nullOptional

isPublicany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

followUpany ofOptional

string\[\]Optional

or

nullOptional

botTemplatestring · enumOptionalDefault:`retriever`Possible values:`retriever``nexus`

defaultLanguageany ofOptionalDefault:`English`

stringOptional

or

nullOptional

elvLabApiKeyany ofOptional

stringOptional

or

nullOptional

voiceIdany ofOptional

stringOptional

or

nullOptional

ttsOptionany ofOptional

stringOptional

or

nullOptional

enableVisualRetrievalbooleanOptionalDefault:`false`

enableVoiceInputany ofOptionalDefault:`true`

booleanOptional

or

nullOptional

enableInlineCitationany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

isReferencesEnabledany ofOptionalDefault:`true`

booleanOptional

or

nullOptional

searchMethodTypeany ofOptionalDefault:`1`

integer · enumOptionalPossible values:`1``2``3`

or

nullOptional

modelstring · enumRequiredPossible values:`gpt-3.5-turbo``gpt-4``gpt-4-1106-preview``gpt-4-vision``gpt-4o``gpt-4o-mini``gpt-45``gpt-5``gpt-5-mini``gpt-5-nano``gpt-5-chat``openai-o1``openai-o1-mini``openai-o3-mini``openai-o3``openai-o4-mini``openai-o3-pro``openai-gpt-4o-realtime-audio``azure-gpt-35-turbo``azure-gpt-4``azure-gpt-4-turbo``azure-gpt-4-turbo-vision``azure-gpt-4o``azure-gpt-4o-mini``azure-gpt-41``azure-gpt-41-mini``azure-gpt-41-nano``azure-gpt-5``azure-gpt-5-mini``azure-gpt-5-nano``azure-gpt-5-chat``azure-model-router``azure-openai-o1``azure-openai-o1-mini``azure-openai-o3-mini``azure-openai-o3``azure-openai-o4-mini``azure-openai-o3-pro``azure-gpt-4o-realtime-audio``azure-ai-deepseek-r1-us``anthropic-claude-v3-opus``anthropic-claude-v3-sonnet``anthropic-claude-v3-haiku``anthropic-claude-v3.5-sonnet``anthropic-claude-v3.5-sonnet-v2``anthropic-claude-v3.7-sonnet``anthropic-claude-v3.7-sonnet-thinking-mode``anthropic-claude-opus-4``anthropic-claude-sonnet-4``anthropic-claude-opus-4.1``google-gemini``google-gemini-1.0-vision``google-gemini-1.5-pro``google-gemini-1.5-flash``google-gemini-2.0-flash``google-gemini-2.0-flash-thinking-mode``google-gemini-2.0-flash-lite``google-gemini-2.5-pro``google-gemini-2.5-flash``google-gemini-2.5-flash-lite``google-vertex-gemma-2``google-vertex-mistral-large``google-vertex-mistral-nemo``google-vertex-codestral``google-anthropic-claude-v3-opus``google-anthropic-claude-v3-sonnet``google-anthropic-claude-v3-haiku``google-anthropic-claude-v3.5-sonnet``google-anthropic-claude-v3.5-sonnet-v2``google-anthropic-claude-v3.5-haiku``google-anthropic-claude-v3.7-sonnet``google-anthropic-claude-v3.7-sonnet-thinking-mode``google-anthropic-claude-opus-4``google-anthropic-claude-sonnet-4``google-anthropic-claude-opus-4.1``google-llama-405b-maas``google-llama-70b-maas``google-llama-8b-maas``google-llama-32-90b-vision-maas``google-llama-4-scout-17b-16e-maas``google-llama-4-maverick-17b-128e-maas``google-vertex-ai21-jamba-large``google-vertex-ai21-jamba-mini``deepseek-chat-v3``deepseek-reasoner``nebius-deepseek-chat-v3``nebius-deepseek-r1``xai-grok-3``xai-grok-3-mini``xai-grok-3-mini-thinking-mode``xai-grok-2-vision``xai-grok-4``mistral-medium``mistral-small``mistral-large``magistral-medium`

modelsFavoritesany ofOptional

string · enum\[\]Optional

Show properties

or

nullOptional

agentsFavoritesany ofOptional

string\[\]Optional

or

nullOptional

topkany ofOptionalDefault:`5`

integer · min: 1Optional

or

nullOptional

advanceOptionsobject · ConvoAdvanceOptionsOptionalDefault:`{"temperature":0.7,"topP":1,"presencePenalty":0,"frequencyPenalty":0}`

Show properties

enableDefaultIntentAgentbooleanOptionalDefault:`false`

enableDefaultWebSearchbooleanOptionalDefault:`false`

defaultWebSearchConfigany ofOptional

object · DefaultWebSearchConfigOptional

Show properties

or

nullOptional

knowledgeBaseany ofOptional

string\[\]Optional

or

nullOptional

strategiesany ofOptionalDefault:`[]`

object · CortexStrategyCreateRequest\[\]Optional

Show properties

or

nullOptional

enableAutoResponsebooleanOptionalDefault:`false`

followUpPromptstringRequired

summaryPromptany ofOptionalDefault:`""`

stringOptional

or

nullOptional

workflowsany ofOptionalDefault:`[]`

object · WorkflowCreateRequestDTO\[\]Optional

Show properties

or

nullOptional

agentTasksany ofOptionalDefault:`[]`

object · AgentTaskBot\[\]Optional

Show properties

or

nullOptional

advancedSettingany ofOptional

object · AdvancedSettingCreateDTOOptional

Show properties

or

nullOptional

contributedDatabaseany ofOptionalDefault:`[]`

string\[\]Optional

or

nullOptional

isTemplateany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

chatModeany ofOptional

The default chat mode for all new conversations

Default:`normal`

string · enumOptionalPossible values:`normal``system_agent``code_interpreter``schunk_sap_agent``harting_agent`

or

nullOptional

mobileAccessModeany ofOptionalDefault:`off`

string · enumOptionalPossible values:`off``on_v1``on_v2`

or

nullOptional

dataRetentionConfigany ofOptional

object · DataRetentionConfigOptional

Show properties

or

nullOptional

shareConfigany ofOptional

object · ShareConfigOptional

Show properties

or

nullOptional

agentany ofOptional

stringOptional

or

nullOptional

agentConfigany ofOptional

object · AgentConfigOptional

Show properties

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · CortexBot

Show properties

422

Validation Error

application/json

post

/cortex/bot

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/bot HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 2310

{
  "name": "text",
  "iconUrl": "text",
  "systemMessage": "text",
  "defaultGreetings": "text",
  "isDefaultBot": false,
  "isEnableInitialQuestions": false,
  "description": "",
  "tags": [\
    "text"\
  ],
  "isPublic": false,
  "followUp": [\
    "text"\
  ],
  "botTemplate": "retriever",
  "defaultLanguage": "English",
  "elvLabApiKey": "text",
  "voiceId": "text",
  "ttsOption": "text",
  "enableVisualRetrieval": false,
  "enableVoiceInput": true,
  "enableInlineCitation": false,
  "isReferencesEnabled": true,
  "searchMethodType": 1,
  "model": "gpt-3.5-turbo",
  "modelsFavorites": [\
    "gpt-3.5-turbo"\
  ],
  "agentsFavorites": [\
    "text"\
  ],
  "topk": 5,
  "advanceOptions": {
    "temperature": 0.7,
    "topP": 1,
    "presencePenalty": 0,
    "frequencyPenalty": 0
  },
  "enableDefaultIntentAgent": false,
  "enableDefaultWebSearch": false,
  "defaultWebSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search"
  },
  "knowledgeBase": [\
    "text"\
  ],
  "strategies": [\
    {\
      "name": "text",\
      "description": "",\
      "icon": "",\
      "actions": [\
        {\
          "name": "text",\
          "description": "",\
          "prompt": "text",\
          "icon": "",\
          "isDefault": true,\
          "slug": "text"\
        }\
      ],\
      "scopes": [\
        "scope-user"\
      ],\
      "isDefault": true,\
      "slug": "text"\
    }\
  ],
  "enableAutoResponse": false,
  "followUpPrompt": "text",
  "summaryPrompt": "",
  "workflows": [\
    {\
      "botId": "text",\
      "name": "text",\
      "description": "text",\
      "isDefault": false,\
      "runModeDefault": "run_all_step",\
      "workflowSteps": [\
        {\
          "workflowId": "text",\
          "stepType": "prompt",\
          "name": "text",\
          "runModeDefault": "run_all_step",\
          "prompt": "text",\
          "model": "gpt-3.5-turbo",\
          "advanceOptions": {\
            "temperature": 0.7,\
            "topP": 1,\
            "presencePenalty": 0,\
            "frequencyPenalty": 0\
          },\
          "isWebSearchEnabled": false,\
          "webSearchType": "normal_web_search",\
          "webSearchConfig": {\
            "webSearchProvider": "linkup_normal_web_search",\
            "isLinkupDeepSearch": false\
          }\
        }\
      ],\
      "ANY_ADDITIONAL_PROPERTY": "anything"\
    }\
  ],
  "agentTasks": [\
    {\
      "agentTaskId": "text",\
      "isActive": true,\
      "isSelected": true\
    }\
  ],
  "advancedSetting": {
    "botId": "text",
    "isBotTemplate": false,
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
  "contributedDatabase": [\
    "text"\
  ],
  "isTemplate": false,
  "chatMode": "normal",
  "mobileAccessMode": "off",
  "dataRetentionConfig": {
    "isTemporary": true,
    "retentionPeriodDay": 1,
    "enableDataRetention": true
  },
  "shareConfig": {
    "accessMode": "private",
    "userAccess": [\
      {\
        "userId": "text",\
        "accessLevel": "owner"\
      }\
    ],
    "groupAccess": [\
      {\
        "groupId": "text",\
        "accessLevel": "owner"\
      }\
    ]
  },
  "agent": "text",
  "agentConfig": {
    "capabilities": {
      "ANY_ADDITIONAL_PROPERTY": {
        "enabled": true
      }
    }
  }
}
```

200

Successful Response

Copy

```
{
  "_id": "text",
  "createdAt": "2026-01-19T06:34:48.863Z",
  "modifiedAt": "2026-01-19T06:34:48.863Z",
  "userId": "text",
  "parentCortexBot": "text",
  "name": "text",
  "iconUrl": "text",
  "systemMessage": "text",
  "defaultGreetings": "",
  "isDefaultBot": false,
  "isEnableInitialQuestions": false,
  "description": "",
  "tags": [\
    "text"\
  ],
  "isPublic": false,
  "followUp": [\
    "text"\
  ],
  "botTemplate": "nexus",
  "elvLabApiKey": "text",
  "voiceId": "text",
  "ttsOption": "text",
  "enableVisualRetrieval": false,
  "enableVoiceInput": true,
  "enableInlineCitation": false,
  "isReferencesEnabled": true,
  "searchMethodType": 1,
  "model": "azure-gpt-4o",
  "modelsFavorites": [\
    "gpt-3.5-turbo"\
  ],
  "agentsFavorites": [\
    "text"\
  ],
  "topk": 6,
  "advanceOptions": {
    "temperature": 0.7,
    "topP": 1,
    "presencePenalty": 0,
    "frequencyPenalty": 0
  },
  "knowledgeBase": "text",
  "contributedDatabase": [\
    "text"\
  ],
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
          "description": "",\
          "icon": "",\
          "prompt": "text",\
          "isDefault": true\
        }\
      ],\
      "scopes": [\
        "scope-user"\
      ],\
      "isDefault": true\
    }\
  ],
  "enableAutoResponse": false,
  "followUpPrompt": "",
  "summaryPrompt": "",
  "isArchived": false,
  "archivedBy": "text",
  "archivedAt": "2026-01-19T06:34:48.863Z",
  "isOwnerArchived": false,
  "chatMode": "normal",
  "isTemplate": false,
  "enableDefaultIntentAgent": false,
  "enableDefaultWebSearch": false,
  "defaultWebSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search"
  },
  "mobileAccessMode": "off",
  "dataRetentionConfig": {
    "isTemporary": true,
    "retentionPeriodDay": 1,
    "enableDataRetention": true
  },
  "agent": "text",
  "agentsConfig": {
    "ANY_ADDITIONAL_PROPERTY": {
      "capabilities": {
        "ANY_ADDITIONAL_PROPERTY": {
          "enabled": true
        }
      }
    }
  }
}
```

Once your new bot created, you can use the `_id` field, to request infos about your new bot.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot/create-knowledge-bot\#get-cortex-active-bot-bot_id)    Get Active Bot Details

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
  "createdAt": "2026-01-19T06:34:48.863Z",
  "modifiedAt": "2026-01-19T06:34:48.863Z",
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
        "createdAt": "2026-01-19T06:34:48.863Z",\
        "modifiedAt": "2026-01-19T06:34:48.863Z",\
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
          "createdAt": "2026-01-19T06:34:48.863Z",\
          "modifiedAt": "2026-01-19T06:34:48.863Z",\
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
      "createdAt": "2026-01-19T06:34:48.863Z",\
      "modifiedAt": "2026-01-19T06:34:48.863Z",\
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
          "createdAt": "2026-01-19T06:34:48.863Z",\
          "modifiedAt": "2026-01-19T06:34:48.863Z"\
        }\
      ]\
    }\
  ],
  "draft_note": {
    "targetMessageId": "text",
    "convoId": "text",
    "summary": "text",
    "title": "New Note",
    "createdAt": "2026-01-19T06:34:48.863Z",
    "modifiedAt": "2026-01-19T06:34:48.863Z"
  },
  "botTemplate": "retriever",
  "archivedAt": "2026-01-19T06:34:48.863Z",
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

Remember to copy the `_id` field, as we will need it to [Create a Dataroom](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot).

[PreviousCreate a Knowledge Bot (by UI)](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot) [NextCreate a Dataroom](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot)

Last updated 3 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject