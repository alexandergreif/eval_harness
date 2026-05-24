[Insight](https://api.docs.theblockbrain.ai/concepts/insight) are durable knowledge artifacts captured from conversations and related sources. Each insight (also referred to as a note) contains summarized understanding, provenance, and links to underlying messages and document references.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights\#create-an-insight-from-a-message)    Create an Insight from a Message

Often, outputs of [Interact with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot) are highly valuable as input for further conversations. Saving these pieces of knowledge as insights in your system makes them easily reusable.

Here we need to provide a specific messageId of the response of the LLM that we want so store. This messageId is being sent in the [Interact with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot) step.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights\#post-cortex-notes-generate)    Generate Chat Note

post

/cortex/notes/generate

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Query parameters

convo\_idstringRequired

latest\_message\_idstringRequired

insightsGraphTypeany ofOptional

string · enumOptionalPossible values: `STATUS_QUO``VISION``LEGACY`

or

nullOptional

is\_pinany ofOptional

booleanOptional

or

nullOptional

parent\_pathstringOptionalDefault: `root`

is\_include\_chat\_historyany ofOptionalDefault: `true`

booleanOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · Insight

Show properties

422

Validation Error

application/json

post

/cortex/notes/generate

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/notes/generate?convo_id=text&latest_message_id=text HTTP/1.1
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
  "createdAt": "2026-01-19T06:35:57.769Z",
  "modifiedAt": "2026-01-19T06:35:57.769Z",
  "summary": "text",
  "userId": "text",
  "fromUserId": "text",
  "latestMessageCreated": "2026-01-19T06:35:57.769Z",
  "isEdited": false,
  "messages": [\
    {\
      "_id": "text",\
      "createdAt": "2026-01-19T06:35:57.769Z",\
      "modifiedAt": "2026-01-19T06:35:57.769Z",\
      "botId": "text",\
      "userId": "text",\
      "convoId": "text",\
      "content": "text",\
      "role": "text",\
      "model": "gpt-3.5-turbo",\
      "messageType": "assistant-greeting",\
      "status": "activate",\
      "langfuseUrl": "",\
      "currentContent": "text",\
      "uploadedFiles": [\
        {\
          "_id": "text",\
          "createdAt": "2026-01-19T06:35:57.769Z",\
          "modifiedAt": "2026-01-19T06:35:57.769Z",\
          "name": "text",\
          "key": "text",\
          "tokens": 0,\
          "enabled": true,\
          "errorMessage": "text",\
          "status": "SUCCESS",\
          "calculatedStatus": "SUCCESS",\
          "convoId": "",\
          "fileType": "TEXT",\
          "fileSize": 0,\
          "imageDescription": "",\
          "imageWidth": 1,\
          "imageHeight": 1,\
          "userId": "text",\
          "imageResizeKey": "text",\
          "imageThumbKey": "text",\
          "zipAttachmentId": "text"\
        }\
      ],\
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
          "originalUrl": "text",\
          "score": 0,\
          "doc_type": "vector-db",\
          "isTemplate": false,\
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
              "content": "text",\
              "title": "text"\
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
                  "content": "text",\
                  "title": "text"\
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
      "standaloneQuestion": "text",\
      "relatedChunkIds": [\
        "text"\
      ],\
      "targetText": "text",\
      "targetMessageId": "text",\
      "targetFullContent": "text",\
      "messageReplies": [\
        "text"\
      ],\
      "isUnliked": true,\
      "feedbackAt": "2026-01-19T06:35:57.769Z",\
      "feedbackContent": "text",\
      "selectedWorkflowId": "",\
      "workflow": {\
        "runTaskId": "",\
        "workflowId": "",\
        "workflowName": "",\
        "stepId": "",\
        "stepName": ""\
      },\
      "selectedAgentTask": {\
        "_id": "text",\
        "createdAt": "2026-01-19T06:35:57.769Z",\
        "modifiedAt": "2026-01-19T06:35:57.769Z",\
        "category_id": "text",\
        "name": "text",\
        "type": "custom",\
        "description": "text",\
        "category": {\
          "_id": "text",\
          "createdAt": "2026-01-19T06:35:57.769Z",\
          "modifiedAt": "2026-01-19T06:35:57.769Z",\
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
      "selectedStrategy": "",\
      "selectedAction": "",\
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
      "targetSelectedStrategy": "",\
      "targetSelectedAction": "",\
      "targetAgentTask": {\
        "_id": "text",\
        "createdAt": "2026-01-19T06:35:57.769Z",\
        "modifiedAt": "2026-01-19T06:35:57.769Z",\
        "category_id": "text",\
        "name": "text",\
        "type": "custom",\
        "description": "text",\
        "category": {\
          "_id": "text",\
          "createdAt": "2026-01-19T06:35:57.769Z",\
          "modifiedAt": "2026-01-19T06:35:57.769Z",\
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
      "promptMessageId": "",\
      "messageQueryId": "text",\
      "mediaUrls": [\
        {\
          "contentType": "text",\
          "url": "text"\
        }\
      ]\
    }\
  ],
  "title": "New Note",
  "tokenCount": 0,
  "insightsGraphType": "STATUS_QUO",
  "model": "gpt-3.5-turbo",
  "isContributed": false,
  "vectorData": [\
    1\
  ],
  "messageId": "",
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
      "originalUrl": "text",\
      "score": 0,\
      "doc_type": "vector-db",\
      "isTemplate": false,\
      "imageResizeKey": "text",\
      "imageThumbKey": "text"\
    }\
  ],
  "web_ref": [\
    {\
      "query": "text",\
      "answer": [\
        {\
          "id": "text",\
          "url": "text",\
          "content": "text",\
          "title": "text"\
        }\
      ]\
    }\
  ],
  "web_pro_ref": [\
    {\
      "question": "text",\
      "search_queries": [\
        {\
          "query": "text",\
          "answer": [\
            {\
              "id": "text",\
              "url": "text",\
              "content": "text",\
              "title": "text"\
            }\
          ]\
        }\
      ]\
    }\
  ],
  "webSearchQuery": "text",
  "is_web_pro_r": false,
  "webSearchConfig": {
    "webSearchProvider": "linkup_normal_web_search",
    "isLinkupDeepSearch": false
  },
  "updateType": "manual",
  "path": "text",
  "lastGeneratedContentAt": "2026-01-19T06:35:57.769Z",
  "isIncludeChatHistory": true,
  "mediaUrls": [\
    {\
      "contentType": "text",\
      "url": "text"\
    }\
  ]
}
```

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights\#create-a-new-insight)    Create a new Insight

Creating fully new Insights from knowledge retrieved programmatically is another use case that can be handled by API. In this case, a new insight is added based on a title and summary in a given path, where `root`, again, is the base folder.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights\#post-cortex-notes-add-note)    Add Chat Note Manual

post

/cortex/notes/add-note

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

titleany ofOptional

stringOptional

or

nullOptional

summaryany ofOptional

stringOptional

or

nullOptional

parent\_pathany ofOptionalDefault: `root`

stringOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · NoteShortDTO

Show properties

422

Validation Error

application/json

post

/cortex/notes/add-note

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/notes/add-note HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 54

{
  "title": "text",
  "summary": "text",
  "parent_path": "root"
}
```

200

Successful Response

Copy

```
{
  "_id": "text",
  "createdAt": "2026-01-19T06:35:57.769Z",
  "modifiedAt": "2026-01-19T06:35:57.769Z",
  "title": "text",
  "isEdited": false
}
```

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights\#contribute-insights-to-a-knowledgebase)    Contribute Insights to a Knowledgebase

Going one step further, insights can also be contributed and therefore stored in Knowledgebases. The large difference here is that, upon using as part of a [Create a Dataroom](https://api.docs.theblockbrain.ai/getting-started/getting-started/add-convo-to-bot), **Insights are pulled into the context in full, while Knowledgebases are used for RAG and only relevant chunks of data are being added to the context.**

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights\#post-cortex-notes-save-insights-to-knowledge-base)    Save Insights To Knowledge Base

post

/cortex/notes/save-insights-to-knowledge-base

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

knowledge\_folders\_destinationobject · SaveInsightToKnowledgeBaseRequest\[\]Required

Show properties

time\_zoneany ofOptionalDefault: `2`

numberOptional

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

/cortex/notes/save-insights-to-knowledge-base

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/notes/save-insights-to-knowledge-base HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 138

{
  "knowledge_folders_destination": [\
    {\
      "noteIds": [\
        "text"\
      ],\
      "folderNoteIds": [\
        "text"\
      ],\
      "knowledgeBase": "text",\
      "folderPath": "root"\
    }\
  ],
  "time_zone": 2
}
```

200

Successful Response

```
No content
```

[PreviousUpload Documents to DBs](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/upload-documents-to-dbs) [NextWorkflows](https://api.docs.theblockbrain.ai/getting-started/workflows)

Last updated 2 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject