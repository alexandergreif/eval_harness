## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#ask-a-simple-question-non-streamed-result)    Ask a simple question (non-streamed result)

Remember, you need your `session-id` (can also be a random UUID) and `convo-id` from [the previous step](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot#mandatory-connect-to-server-sent-events).

Check out the endpoint below to send a query to your bot.

There are many ways you can interact with your bot and data room. But as a starting point, you just need to send:

- a string of `content`

- with the `actionType`: `user`

- and `messageType`: `user-question`

- `sessionId`: `session-id` (either generated from [the previous step](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot#mandatory-connect-to-server-sent-events) or a random UUID)

- `convoId`: the id of the created data room / conversation from [the previous step](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot#create-a-new-dataroom-conversation)

A working (non-streamed) example:

Copy

```
{
    "content": "hello",
    "actionType": "user",
    "messageType": "user-question",
    "sessionId": "c1b3c8e3-beb1-4c34-aa24-454adbf72709",
    "convoId": "6628f**********741f7b552"
    "enableStreaming": false
}
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#send-the-json-to-this-api-endpoint)    **Send the json to this API Endpoint**

Copy

```
https://blocky.theblockbrain.ai/cortex/completions/user-input
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#post-cortex-completions-user-input)    Add User Messages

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

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#working-with-the-result)    **Working with the result**

This prompt from above will return the following response once fully generated.

Copy

```
{
    "code":200,
    "key":null,
    "body":
        {
            "gid":"68af24f4891e7791bd7c7f25",
            "continue_generating":false,
            "followUp":[],
            "convoName":"Answering Hello",
            "content":"Hello!"
        }
}
```

* * *

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#ask-a-question-streamed-result)    Ask a question (streamed result)

This same request should results in these responses in Server-Sent Events.

Copy

```
{
    "content": "hello",
    "actionType": "user",
    "messageType": "user-question",
    "sessionId": "c1b3c8e3-beb1-4c34-aa24-454adbf72709",
    "convoId": "6628fddb8c9b707741f7b552"
    "enableStreaming": true // this was changed from false to true
}
```

Which will result in a streamed response. Read more about our Server-Sent Events [here](https://api.docs.theblockbrain.ai/concepts/streaming).

SSE Responses

This response will need to be parsed to be usable as a complete response.

* * *

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#managing-chat-history)    Managing chat history

To get the chat history in pages, we can call the message list endpoint which will return all messages in that convo/data room.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#post-cortex-message-list)    Get Message List

post

/cortex/message/list

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

convoIdstringRequired

keywordany ofOptionalDefault:`""`

stringOptional

or

nullOptional

pageinteger · min: 1Required

sizeintegerRequired

Responses

200

Successful Response

application/json

Responseobject · CortexMessageListResponse

Show properties

422

Validation Error

application/json

post

/cortex/message/list

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/message/list HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 49

{
  "convoId": "text",
  "keyword": "",
  "page": 1,
  "size": 1
}
```

200

Successful Response

Copy

```
{
  "totalCount": 1,
  "currentPage": 1,
  "data": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T11:58:40.459Z",\
      "modifiedAt": "2026-01-19T11:58:40.459Z",\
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
          "createdAt": "2026-01-19T11:58:40.459Z",\
          "modifiedAt": "2026-01-19T11:58:40.459Z",\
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
          "archivedAt": "2026-01-19T11:58:40.459Z",\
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
        "createdAt": "2026-01-19T11:58:40.459Z",\
        "modifiedAt": "2026-01-19T11:58:40.459Z",\
        "category_id": "text",\
        "name": "text",\
        "type": "custom",\
        "description": "text",\
        "category": {\
          "_id": "text",\
          "createdAt": "2026-01-19T11:58:40.459Z",\
          "modifiedAt": "2026-01-19T11:58:40.459Z",\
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
        "createdAt": "2026-01-19T11:58:40.459Z",\
        "modifiedAt": "2026-01-19T11:58:40.459Z",\
        "category_id": "text",\
        "name": "text",\
        "type": "custom",\
        "description": "text",\
        "category": {\
          "_id": "text",\
          "createdAt": "2026-01-19T11:58:40.459Z",\
          "modifiedAt": "2026-01-19T11:58:40.459Z",\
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
      "feedbackAt": "2026-01-19T11:58:40.459Z",\
      "feedbackContent": "text",\
      "messageQueryId": "text",\
      "mediaUrls": []\
    }\
  ]
}
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#clearing-the-chat-history)    Clearing the chat history

You can clear all chat history in a dataroom to start afresh:

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot\#delete-cortex-conversation-convo_id-messages)    Delete Convo Messages

delete

/cortex/conversation/{convo\_id}/messages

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

/cortex/conversation/{convo\_id}/messages

HTTP

HTTPcURLJavaScriptPython

Copy

```
DELETE /cortex/conversation/{convo_id}/messages HTTP/1.1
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

[PreviousCreate a Dataroom](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot) [NextUpload and Work with Files](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files)

Last updated 7 days ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject