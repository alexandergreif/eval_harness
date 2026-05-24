**Data Rooms** are individual chat threads that you can create at the left side of the Knowledge Bot. This is where you start a conversation with the Knowledge Bot. It is a secure, organized workspace where users can centralize and manage project-specific knowledge.

**Each room includes:**

- **Chat thread**: Start conversations, ask questions, or use the Prompt Library and Workflows to speed up your prompt needs.

- **Data**: Upload or connect files, links, databases, and other types of data inside that room. So answers from AI stay focused on that topic.

- **Settings**: Control what knowledge is connected, what AI models (LLMs) are used, and how the room behaves.

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#managing-data-room)    Managing Data Room

A Data Room / Conversation must be created and managed within an **Active Knowledge Bot** (See [Bot Relationship](https://api.docs.theblockbrain.ai/concepts/knowledge-bots#pre-defined-knowledge-bots-in-workshop-and-active-knowledge-bots-in-dashboards)).

#### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#creating-a-data-room)    Creating a Data Room

We support creating a data room directly from the `_id` of a `pre-defined` (workshop) knowledge bot or from the `_id` of an `active` (dashboard) knowledge bot.

In case an `active` knowledge bot replicating the `workshop` knowledge bot is not yet created, a new one will be created and attached to the `API Key` owner. If there's already one, this `active` knowledge bot will then be used to create the new data room. All created data rooms will be attached to an `active` knowledge bot regardless.

To create a new data room, use the following endpoint:

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#post-cortex-active-bot-bot_id-convo)    Add Convo To Bot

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

The response contains the `dataRoomId (convo_id)` of the data room, and `activeBotId` of the `active` knowledge bot, which is required to access and manage data rooms. To retrieve details of a Data Room, use the following endpoint.

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#get-cortex-conversation-convo_id)    Get Convo Detail

get

/cortex/conversation/{convo\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

convo\_idstringRequired

Query parameters

messageany ofOptional

stringOptional

or

nullOptional

session\_idany ofOptional

stringOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · CortexConversationDetailDTO

Show properties

422

Validation Error

application/json

get

/cortex/conversation/{convo\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /cortex/conversation/{convo_id} HTTP/1.1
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
  "createdAt": "2026-01-19T11:59:30.181Z",
  "modifiedAt": "2026-01-19T11:59:30.181Z",
  "messages": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:59:30.181Z",\
      "modifiedAt": "2026-01-19T11:59:30.181Z",\
      "botId": "text",\
      "userId": "text",\
      "content": "text",\
      "rawContent": "text",\
      "role": "text",\
      "model": "gpt-3.5-turbo",\
      "messageType": "assistant-greeting",\
      "status": "activate",\
      "langfuseUrl": "",\
      "currentContent": "text",\
      "uploadedFiles": [\
        {\
          "_id": "text",\
          "createdAt": "2026-01-19T11:59:30.181Z",\
          "modifiedAt": "2026-01-19T11:59:30.181Z",\
          "name": "text",\
          "tokens": 1,\
          "enabled": true,\
          "errorMessage": "text",\
          "status": "IN_PROGRESS",\
          "calculatedStatus": "SUCCESS",\
          "fileType": "TEXT",\
          "url": "text",\
          "originUrl": "text",\
          "thumbUrl": "text",\
          "isDeleted": false,\
          "archivedAt": "2026-01-19T11:59:30.181Z",\
          "dataRetentionConfig": {\
            "isTemporary": true,\
            "retentionPeriodDay": 1,\
            "enableDataRetention": true\
          },\
          "isSaved": false,\
          "convoId": "text",\
          "dataroomId": "text",\
          "isSmartOcr": false\
        }\
      ],\
      "selectedWorkflowId": "",\
      "workflow": {\
        "runTaskId": "",\
        "workflowId": "",\
        "workflowName": "",\
        "stepId": "",\
        "stepName": ""\
      },\
      "selectedStrategy": "",\
      "selectedAction": "",\
      "selectedAgentTask": {\
        "_id": "text",\
        "createdAt": "2026-01-19T11:59:30.181Z",\
        "modifiedAt": "2026-01-19T11:59:30.181Z",\
        "category_id": "text",\
        "name": "text",\
        "type": "custom",\
        "description": "text",\
        "category": {\
          "_id": "text",\
          "createdAt": "2026-01-19T11:59:30.181Z",\
          "modifiedAt": "2026-01-19T11:59:30.181Z",\
          "icon": "text",\
          "name": "text",\
          "owner": "text",\
          "count": 1,\
          "isPublic": false,\
          "isTemplate": false\
        },\
        "isFavorite": false,\
        "isSelected": false,\
        "isActive": false,\
        "categoryName": "text"\
      },\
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
      ],\
      "targetAgentTask": {\
        "_id": "text",\
        "createdAt": "2026-01-19T11:59:30.181Z",\
        "modifiedAt": "2026-01-19T11:59:30.181Z",\
        "category_id": "text",\
        "name": "text",\
        "type": "custom",\
        "description": "text",\
        "category": {\
          "_id": "text",\
          "createdAt": "2026-01-19T11:59:30.181Z",\
          "modifiedAt": "2026-01-19T11:59:30.181Z",\
          "icon": "text",\
          "name": "text",\
          "owner": "text",\
          "count": 1,\
          "isPublic": false,\
          "isTemplate": false\
        },\
        "isFavorite": false,\
        "isSelected": false,\
        "isActive": false,\
        "categoryName": "text"\
      },\
      "targetSelectedStrategy": "",\
      "targetSelectedAction": "",\
      "promptMessageId": "",\
      "isSaved": false,\
      "noteId": "text",\
      "insightsGraphType": "STATUS_QUO",\
      "doc_ref": [\
        {\
          "doc_id": "text",\
          "doc_name": "text",\
          "text_id": [\
            {\
              "content": "text",\
              "text_id": "text",\
              "score": 0,\
              "isRelatedChunk": false,\
              "doc_type": "vector-db"\
            }\
          ],\
          "isDownloadable": false,\
          "originalUrl": "text",\
          "thumbUrl": "text",\
          "score": 0,\
          "doc_type": "vector-db",\
          "prompt": "text",\
          "url": "text",\
          "status": "SUCCESS",\
          "kb_filetype": "text",\
          "docExist": true,\
          "havePermission": true,\
          "breadcrumb": "text",\
          "isExtractedZipFileSharepoint": false,\
          "externalLink": "text",\
          "imageResizeKey": "text",\
          "imageThumbKey": "text"\
        }\
      ],\
      "webSearchQuery": "text",\
      "webRef": [\
        {\
          "query": "text",\
          "answer": [\
            {\
              "id": "text",\
              "url": "text",\
              "title": "text",\
              "content": "text"\
            }\
          ]\
        }\
      ],\
      "webProRef": [\
        {\
          "question": "text",\
          "search_queries": [\
            {\
              "query": "text",\
              "answer": [\
                {\
                  "id": "text",\
                  "url": "text",\
                  "title": "text",\
                  "content": "text"\
                }\
              ]\
            }\
          ]\
        }\
      ],\
      "isWebProR": false,\
      "webSearchConfig": {\
        "webSearchProvider": "linkup_normal_web_search",\
        "isLinkupDeepSearch": false\
      },\
      "isBorrowWebCitation": false,\
      "targetText": "text",\
      "targetMessageId": "text",\
      "messageReplies": [\
        "text"\
      ],\
      "isUnliked": true,\
      "feedbackAt": "2026-01-19T11:59:30.181Z",\
      "feedbackContent": "text",\
      "messageQueryId": "text",\
      "mediaUrls": []\
    }\
  ],
  "messagesTotal": 1,
  "name": "text",
  "isGeneratedName": false,
  "followUp": [\
    "text"\
  ],
  "model": "gpt-3.5-turbo",
  "imageModel": "azure-gpt-image-1",
  "agent": "text",
  "customAgentId": "text",
  "customAgentName": "text",
  "customAgentCapabilities": {
    "ANY_ADDITIONAL_PROPERTY": {
      "enabled": true
    }
  },
  "customAgentPrompt": "text",
  "customAgentPromptId": "text",
  "customAgentModel": "text",
  "agentsConfig": {
    "ANY_ADDITIONAL_PROPERTY": {
      "capabilities": {
        "ANY_ADDITIONAL_PROPERTY": {
          "enabled": true
        }
      }
    }
  },
  "toolsConfig": [\
    "text"\
  ],
  "network": "text",
  "networkCapabilities": [\
    "text"\
  ],
  "selectedNotes": [\
    "text"\
  ],
  "knowledgeBase": "text",
  "knowledgeBasesDetail": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:59:30.181Z",\
      "modifiedAt": "2026-01-19T11:59:30.181Z",\
      "name": "text",\
      "slug": "text",\
      "description": "text",\
      "documentsCount": 0,\
      "owner": "",\
      "is_public": false,\
      "embeddingModel": "azure-ada-002",\
      "markedLanguages": [\
        "text"\
      ],\
      "connected_type": "MANUAL",\
      "connected_status": "connected",\
      "isKBaseOwner": false,\
      "ownerDetail": {\
        "email": "text",\
        "userId": "text",\
        "firstName": "text",\
        "lastName": "text",\
        "fullName": "text",\
        "iconUrl": "text"\
      },\
      "accessLevel": "mixed"\
    }\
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
  "enableWebSearch": false,
  "webSearchType": "normal_web_search",
  "webSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search",
    "isLinkupDeepSearch": false
  },
  "attachmentCount": 0,
  "language_response": "auto",
  "pinnedNotes": [\
    "text"\
  ],
  "workflows": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:59:30.181Z",\
      "modifiedAt": "2026-01-19T11:59:30.181Z",\
      "name": "text",\
      "description": "text",\
      "active": false,\
      "isDefault": false,\
      "runModeDefault": "run_all_step",\
      "mode": "step_by_step",\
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
          "createdAt": "2026-01-19T11:59:30.181Z",\
          "modifiedAt": "2026-01-19T11:59:30.181Z",\
          "stepContext": {\
            "workflowId": "",\
            "workflowStepId": "",\
            "contexts": [\
              {\
                "convoId": "text",\
                "convoName": "text",\
                "previousStepIds": [\
                  "text"\
                ],\
                "type": "convo"\
              }\
            ]\
          },\
          "stepOutput": {\
            "_id": "text",\
            "createdAt": "2026-01-19T11:59:30.181Z",\
            "modifiedAt": "2026-01-19T11:59:30.181Z",\
            "workflowId": "",\
            "workflowStepId": "",\
            "convoId": "text",\
            "convoName": "",\
            "type": "convo"\
          }\
        }\
      ],\
      "workflowJob": {\
        "_id": "text",\
        "createdAt": "2026-01-19T11:59:30.181Z",\
        "modifiedAt": "2026-01-19T11:59:30.181Z",\
        "cronTrigger": {\
          "year": 1,\
          "month": 1,\
          "day": 1,\
          "week": 1,\
          "day_of_week": 1,\
          "hour": 1,\
          "minute": 1,\
          "second": 1,\
          "start_date": "2026-01-19T11:59:30.181Z",\
          "end_date": "2026-01-19T11:59:30.181Z",\
          "utc_offset": 2\
        },\
        "status": "ready",\
        "maxOccurrences": 1,\
        "isSendNotificationEmail": false,\
        "botId": "",\
        "convoId": "",\
        "workflowId": ""\
      }\
    }\
  ],
  "continueGenerating": false,
  "knowledgeBaseDestinationInsight": [\
    "text"\
  ],
  "knowledgeBaseDestinationInsightDetail": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:59:30.181Z",\
      "modifiedAt": "2026-01-19T11:59:30.181Z",\
      "name": "text",\
      "slug": "text",\
      "description": "text",\
      "documentsCount": 0,\
      "owner": "",\
      "is_public": false,\
      "embeddingModel": "azure-ada-002",\
      "markedLanguages": [\
        "text"\
      ],\
      "connected_type": "MANUAL",\
      "connected_status": "connected",\
      "isKBaseOwner": false,\
      "ownerDetail": {\
        "email": "text",\
        "userId": "text",\
        "firstName": "text",\
        "lastName": "text",\
        "fullName": "text",\
        "iconUrl": "text"\
      },\
      "accessLevel": "mixed"\
    }\
  ],
  "currentRunTaskId": "text",
  "enableReranker": false,
  "enableAgentRetrieval": false,
  "lengthPreset": "automatic",
  "enableGenerateImage": true,
  "chatMode": "normal",
  "archivedAt": "2026-01-19T11:59:30.181Z",
  "dataRetentionConfig": {
    "isTemporary": true,
    "retentionPeriodDay": 1,
    "enableDataRetention": true,
    "isKeepUploadAttachments": true
  },
  "keysNotification": [\
    "text"\
  ],
  "enableGenerateVideo": true
}
```

#### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#updating-a-data-room)    Updating a Data Room

There are few aspects of a data room can be configured with a value, or leave as `null` to skip, see below table:

Parameter

Type

Description

`name`

`string | null`

The name of the data room

`knowledgeBase`

`string[] | null`

List of databases to connect to the data room

`knowledgeBaseDestinationInsight`

`string[] | null`

List of target databases to contribute knowledges to. See Contributing Knowledge

`enableWebSearch`

`boolean | null`

Enable the bot to perform web search with [Tavily](https://tavily.com/) engine to provide knowledge from the internet to the bot context (this option overrides other types of knowledge sources e.g. databases, file injection, insights, ...)

`enableReranker`

`boolean | null`

Enable reranking function using `ms-marco-TinyBERT-L-2-v2` to rerank the fetched documents, provide more concise and relevant knowledges to the AI Model while reducing the context window used. This option will, however, increase processing time to get a response

`enableAgentRetrieval`

`boolean | null`

Enable the intent agent to filter the most relevant databases / folder before performing the search method to retrieve knowledge

\`enableAutoResponse\` is deprecated and will be removed in the future releases

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#patch-cortex-conversation-convo_id)    Update Convo Detail

patch

/cortex/conversation/{convo\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

convo\_idstringRequired

Body

application/json

application/json

nameany ofOptional

stringOptional

or

nullOptional

knowledgeBaseany ofOptional

string\[\] · max: 30Optional

or

nullOptional

enableAutoResponseany ofOptional

booleanOptional

or

nullOptional

knowledgeBaseDestinationInsightany ofOptional

string\[\]Optional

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

enableRerankerany ofOptional

booleanOptional

or

nullOptional

enableAgentRetrievalany ofOptional

booleanOptional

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

agentConfigany ofOptional

object · AgentConfigOptional

Show properties

or

nullOptional

toolsConfigany ofOptional

string\[\]Optional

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

enableGenerateImageany ofOptional

booleanOptional

or

nullOptional

enableGenerateVideoany ofOptional

booleanOptional

or

nullOptional

lengthPresetany ofOptional

string · enumOptionalPossible values:`automatic``very-short``short``normal``long``extra-long`

or

nullOptional

chatModeany ofOptional

string · enumOptionalPossible values:`normal``system_agent``code_interpreter``schunk_sap_agent``harting_agent`

or

nullOptional

dataroomIdany ofOptional

stringOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · CortexConvoUpdateResponse

Show properties

422

Validation Error

application/json

patch

/cortex/conversation/{convo\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
PATCH /cortex/conversation/{convo_id} HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 673

{
  "name": "text",
  "knowledgeBase": [\
    "text"\
  ],
  "enableAutoResponse": true,
  "knowledgeBaseDestinationInsight": [\
    "text"\
  ],
  "enableWebSearch": true,
  "webSearchType": "normal_web_search",
  "webSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search",
    "isLinkupDeepSearch": false
  },
  "enableReranker": true,
  "enableAgentRetrieval": true,
  "model": "gpt-3.5-turbo",
  "imageModel": "openai-dall-e-3",
  "agent": "text",
  "customAgentId": "text",
  "agentConfig": {
    "capabilities": {
      "ANY_ADDITIONAL_PROPERTY": {
        "enabled": true
      }
    }
  },
  "toolsConfig": [\
    "text"\
  ],
  "network": "text",
  "networkCapabilities": [\
    "text"\
  ],
  "enableGenerateImage": true,
  "enableGenerateVideo": true,
  "lengthPreset": "automatic",
  "chatMode": "normal",
  "dataroomId": "text"
}
```

200

Successful Response

Copy

```
{
  "name": "text",
  "knowledgeBase": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:59:30.181Z",\
      "modifiedAt": "2026-01-19T11:59:30.181Z",\
      "name": "text",\
      "slug": "text",\
      "description": "text",\
      "documentsCount": 0,\
      "owner": "",\
      "is_public": false,\
      "embeddingModel": "azure-ada-002",\
      "markedLanguages": [\
        "text"\
      ],\
      "connected_type": "MANUAL",\
      "connected_status": "connected",\
      "isKBaseOwner": false,\
      "ownerDetail": {\
        "email": "text",\
        "userId": "text",\
        "firstName": "text",\
        "lastName": "text",\
        "fullName": "text",\
        "iconUrl": "text"\
      },\
      "accessLevel": "mixed"\
    }\
  ],
  "knowledgeBasesDetail": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:59:30.181Z",\
      "modifiedAt": "2026-01-19T11:59:30.181Z",\
      "name": "text",\
      "slug": "text",\
      "description": "text",\
      "documentsCount": 0,\
      "owner": "",\
      "is_public": false,\
      "embeddingModel": "azure-ada-002",\
      "markedLanguages": [\
        "text"\
      ],\
      "connected_type": "MANUAL",\
      "connected_status": "connected",\
      "isKBaseOwner": false,\
      "ownerDetail": {\
        "email": "text",\
        "userId": "text",\
        "firstName": "text",\
        "lastName": "text",\
        "fullName": "text",\
        "iconUrl": "text"\
      },\
      "accessLevel": "mixed"\
    }\
  ],
  "enableAutoResponse": true,
  "knowledgeBaseDestinationInsight": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:59:30.181Z",\
      "modifiedAt": "2026-01-19T11:59:30.181Z",\
      "name": "text",\
      "slug": "text",\
      "description": "text",\
      "documentsCount": 0,\
      "owner": "",\
      "is_public": false,\
      "embeddingModel": "azure-ada-002",\
      "markedLanguages": [\
        "text"\
      ],\
      "connected_type": "MANUAL",\
      "connected_status": "connected",\
      "isKBaseOwner": false,\
      "ownerDetail": {\
        "email": "text",\
        "userId": "text",\
        "firstName": "text",\
        "lastName": "text",\
        "fullName": "text",\
        "iconUrl": "text"\
      },\
      "accessLevel": "mixed"\
    }\
  ],
  "enableWebSearch": true,
  "webSearchType": "normal_web_search",
  "webSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search",
    "isLinkupDeepSearch": false
  },
  "enableReranker": false,
  "enableAgentRetrieval": false,
  "enableGenerateImage": true,
  "enableGenerateVideo": true
}
```

#### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#deleteing-a-data-room)    Deleteing a Data Room

Deleting a dataroom removes all the chat history and injected files in that data room.

Deleting a data room is \*\*NOT REVERSIBLE\*\*. Proceed with caution.

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/data-room\#delete-cortex-conversation-convo_id)    Delete Convo

delete

/cortex/conversation/{convo\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

convo\_idstringRequired

Responses

200

Successful Response

application/json

Responseobject · CommonResponseDTO

Show properties

422

Validation Error

application/json

delete

/cortex/conversation/{convo\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
DELETE /cortex/conversation/{convo_id} HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
```

200

Successful Response

Copy

```
{
  "code": 1,
  "key": "text",
  "body": "text"
}
```

[PreviousPrompt Library](https://api.docs.theblockbrain.ai/concepts/knowledge-bots/prompts) [NextStreaming](https://api.docs.theblockbrain.ai/concepts/streaming)

Last updated 3 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject