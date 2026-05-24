## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#see-workflow-results)    See workflow results

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#get-all-previous-runs)    Get all previous runs

To get the list of all previous workflow runs, use the `get workflow runs` endpoint:

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#get-cortex-executor-get-detail-run-tasks)    Get Detail Run Tasks

get

/cortex/executor/get-detail-run-tasks

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Query parameters

bot\_idany ofOptional

stringOptional

or

nullOptional

statusany ofOptional

stringOptional

or

nullOptional

workflow\_idany ofOptional

stringOptional

or

nullOptional

pageintegerOptionalDefault:`1`

sizeintegerOptionalDefault:`20`

sort\_byany ofOptionalDefault:`createdAt`

stringOptional

or

nullOptional

sort\_orderany ofOptionalDefault:`desc`

stringOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · RunTaskDetailedListResponse

Show properties

422

Validation Error

application/json

get

/cortex/executor/get-detail-run-tasks

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /cortex/executor/get-detail-run-tasks HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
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
      "createdAt": "2026-01-19T07:53:48.013Z",\
      "modifiedAt": "2026-01-19T07:53:48.013Z",\
      "botId": "",\
      "botName": "",\
      "isDeletedBot": false,\
      "convoId": "",\
      "convoName": "",\
      "isDeletedConvo": false,\
      "userId": "",\
      "workflowId": "",\
      "currentWorkflowStepId": "text",\
      "status": "running",\
      "finishAt": "",\
      "noteId": "text",\
      "targetConvoId": "text",\
      "knowledgeBases": [\
        "text"\
      ],\
      "runMode": "run_all_step",\
      "jobId": "text",\
      "autoAdvance": true,\
      "workflow": {\
        "_id": "text",\
        "createdAt": "2026-01-19T07:53:48.013Z",\
        "modifiedAt": "2026-01-19T07:53:48.013Z",\
        "botId": "text",\
        "name": "text",\
        "description": "text"\
      }\
    }\
  ]
}
```

Example response:

Copy

```
{
  "code": 200,
  "key": null,
  "body": {
    "totalCount": 2,
    "currentPage": 1,
    "data": [\
      {\
        "_id": "6791f15445000764f4e5c7ff",\
        "createdAt": "2025-01-23T07:35:48.855802",\
        "modifiedAt": "2025-01-23T07:40:11.509807",\
        "botId": "65f94c6a943fe0514752412d",\
        "botName": "Cortex mobile",\
        "convoId": "6757fb9ef7ecf43679ef2e72",\
        "convoName": "New Data Room",\
        "workflowId": "670620c9276af9d8a7eab0e1",\
        "status": "success",\
        "finishAt": "2025-01-23T07:40:11.441650"\
      },\
      {\
        "_id": "6790a37635f1063e4a2284d9",\
        "createdAt": "2025-01-22T07:51:18.886326",\
        "modifiedAt": "2025-01-23T07:35:40.185545",\
        "botId": "65f94c6a943fe0514752412d",\
        "botName": "Cortex mobile",\
        "convoId": "6757fb9ef7ecf43679ef2e72",\
        "convoName": "New Data Room",\
        "workflowId": "668e3c20aab00720ed055c3e",\
        "status": "stop",\
        "finishAt": null\
      }\
    ]
  }
}
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#see-details-of-a-workflow-run)    See details of a workflow run

To get the details of a specific workflow run, use the following endpoint:

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#get-cortex-executor-get-workflow-by-run-task-id-run_task_id)    Get Workflow By Run Task Id

get

/cortex/executor/get-workflow-by-run-task-id/{run\_task\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

run\_task\_idstringRequired

Responses

200

Successful Response

application/json

Responseobject · WorkflowDetailedDTO

Show properties

422

Validation Error

application/json

get

/cortex/executor/get-workflow-by-run-task-id/{run\_task\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /cortex/executor/get-workflow-by-run-task-id/{run_task_id} HTTP/1.1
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
  "createdAt": "2026-01-19T07:53:48.013Z",
  "modifiedAt": "2026-01-19T07:53:48.013Z",
  "botId": "text",
  "name": "text",
  "description": "text",
  "isDefault": false,
  "runModeDefault": "run_all_step",
  "isDefaultContext": false,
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
      "createdAt": "2026-01-19T07:53:48.013Z",\
      "modifiedAt": "2026-01-19T07:53:48.013Z"\
    }\
  ]
}
```

The response will provide the details of the workflow run, including the status, start time, and end time, and the list of steps that were executed.

Example response:

Copy

```
{
  "code": 200,
  "key": null,
  "body": {
    "_id": "668e3c20aab00720ed055c3e",
    "createdAt": "2024-07-10T07:45:36.023662",
    "modifiedAt": "2025-01-14T13:34:05.213017",
    "botId": "65c38e71d42e8f8525efdba6",
    "name": "Patentsx",
    "description": "This is a descriptionx",
    "isDefault": false,
    "runModeDefault": "run_all_step",
    "workflowSteps": [\
      {\
        "_id": "668e3c20aab00720ed055c3f",\
        "workflowId": "668e3c20aab00720ed055c3e",\
        "stepType": "prompt",\
        "name": "ExtractionExtractionExtraction",\
        "model": "anthropic-claude-v3.5-sonnet",\
        "createdAt": "2025-01-14T13:34:05.258280",\
        "modifiedAt": "2025-01-14T13:34:05.258280"\
      },\
      {\
        "_id": "66e403afc306cc9303dab10f",\
        "workflowId": "668e3c20aab00720ed055c3e",\
        "stepType": "prompt",\
        "name": "Step 2",\
        "model": "gpt-4-1106-preview",\
        "createdAt": "2025-01-14T13:34:05.277285",\
        "modifiedAt": "2025-01-14T13:34:05.277285"\
      },\
      {\
        "_id": "66e403c0c306cc9303dab11b",\
        "workflowId": "668e3c20aab00720ed055c3e",\
        "stepType": "prompt",\
        "name": "Step 3",\
        "model": "gpt-4-1106-preview",\
        "createdAt": "2025-01-14T13:34:05.296197",\
        "modifiedAt": "2025-01-14T13:34:05.296197"\
      },\
      {\
        "_id": "66e403e99ad63ccc3e19b1ca",\
        "workflowId": "668e3c20aab00720ed055c3e",\
        "stepType": "prompt",\
        "name": "Step 4",\
        "model": "gpt-4-1106-preview",\
        "createdAt": "2025-01-14T13:34:05.314108",\
        "modifiedAt": "2025-01-14T13:34:05.314109"\
      },\
      {\
        "_id": "66e403fe9ad63ccc3e19b1db",\
        "workflowId": "668e3c20aab00720ed055c3e",\
        "stepType": "prompt",\
        "name": "Step 5",\
        "model": "gpt-4-1106-preview",\
        "createdAt": "2025-01-14T13:34:05.332110",\
        "modifiedAt": "2025-01-14T13:34:05.332111"\
      }\
    ]
  }
}
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#see-results-of-a-workflow-step)    See results of a workflow step

The output of each step can be accessed using the get step result endpoint:

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#get-cortex-executor-get-workflow-step-output-run_task_id-step_id)    Get Workflow Step Output

get

/cortex/executor/get-workflow-step-output/{run\_task\_id}/{step\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

run\_task\_idstringRequired

step\_idstringRequired

Responses

200

Successful Response

application/json

Responseobject · StepOutputDetailDTO

Show properties

422

Validation Error

application/json

get

/cortex/executor/get-workflow-step-output/{run\_task\_id}/{step\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /cortex/executor/get-workflow-step-output/{run_task_id}/{step_id} HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
```

200

Successful Response

Copy

```
{
  "stepOutput": {
    "_id": "text",
    "createdAt": "2026-01-19T07:53:48.013Z",
    "modifiedAt": "2026-01-19T07:53:48.013Z",
    "botId": "",
    "convoId": "",
    "convoName": "text",
    "runTaskId": "",
    "content": "text",
    "prompt": "text",
    "langfuseUrl": "",
    "messageId": "",
    "selectedWorkflowId": "",
    "selectedWorkflowStepId": "",
    "status": "success",
    "noteId": "text",
    "model": "gpt-3.5-turbo",
    "referMessageId": "",
    "referContent": "",
    "knowledgeBases": [\
      "text"\
    ],
    "stepContext": {
      "workflowId": "",
      "workflowStepId": "",
      "contexts": [\
        {\
          "convoId": "text",\
          "convoName": "text",\
          "previousStepIds": [\
            "text"\
          ],\
          "type": "convo"\
        }\
      ]
    },
    "error": "text",
    "webSearchQuery": "text",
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
    ],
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
    ],
    "isWebProR": false,
    "webSearchConfig": {
      "webSearchProvider": "linkup_normal_web_search",
      "isLinkupDeepSearch": false
    },
    "responseMessage": {
      "_id": "text",
      "createdAt": "2026-01-19T07:53:48.013Z",
      "modifiedAt": "2026-01-19T07:53:48.013Z",
      "botId": "text",
      "userId": "text",
      "convoId": "text",
      "content": "text",
      "role": "text",
      "model": "gpt-3.5-turbo",
      "messageType": "assistant-greeting",
      "status": "activate",
      "langfuseUrl": "",
      "currentContent": "text",
      "uploadedFiles": [\
        {\
          "_id": "text",\
          "createdAt": "2026-01-19T07:53:48.013Z",\
          "modifiedAt": "2026-01-19T07:53:48.013Z",\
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
      ],
      "isSaved": false,
      "noteId": "text",
      "insightsGraphType": "STATUS_QUO",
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
      "webSearchQuery": "text",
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
      ],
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
      ],
      "isWebProR": false,
      "webSearchConfig": {
        "webSearchProvider": "linkup_normal_web_search",
        "isLinkupDeepSearch": false
      },
      "standaloneQuestion": "text",
      "relatedChunkIds": [\
        "text"\
      ],
      "targetText": "text",
      "targetMessageId": "text",
      "targetFullContent": "text",
      "messageReplies": [\
        "text"\
      ],
      "isUnliked": true,
      "feedbackAt": "2026-01-19T07:53:48.013Z",
      "feedbackContent": "text",
      "selectedWorkflowId": "",
      "workflow": {
        "runTaskId": "",
        "workflowId": "",
        "workflowName": "",
        "stepId": "",
        "stepName": ""
      },
      "selectedAgentTask": {
        "_id": "text",
        "createdAt": "2026-01-19T07:53:48.013Z",
        "modifiedAt": "2026-01-19T07:53:48.013Z",
        "category_id": "text",
        "name": "text",
        "type": "custom",
        "description": "text",
        "category": {
          "_id": "text",
          "createdAt": "2026-01-19T07:53:48.013Z",
          "modifiedAt": "2026-01-19T07:53:48.013Z",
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
      },
      "selectedStrategy": "",
      "selectedAction": "",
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
      "targetSelectedStrategy": "",
      "targetSelectedAction": "",
      "targetAgentTask": {
        "_id": "text",
        "createdAt": "2026-01-19T07:53:48.013Z",
        "modifiedAt": "2026-01-19T07:53:48.013Z",
        "category_id": "text",
        "name": "text",
        "type": "custom",
        "description": "text",
        "category": {
          "_id": "text",
          "createdAt": "2026-01-19T07:53:48.013Z",
          "modifiedAt": "2026-01-19T07:53:48.013Z",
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
      },
      "promptMessageId": "",
      "messageQueryId": "text",
      "mediaUrls": [\
        {\
          "contentType": "text",\
          "url": "text"\
        }\
      ]
    },
    "docRef": [\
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
        "isExtractedZipFileSharepoint": false\
      }\
    ],
    "uploadedFiles": [\
      {\
        "_id": "text",\
        "createdAt": "2026-01-19T07:53:48.013Z",\
        "modifiedAt": "2026-01-19T07:53:48.013Z",\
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
    ],
    "isCompanyGpt": false
  },
  "runTask": {
    "workflowId": "",
    "runMode": "text",
    "currentWorkflowStepId": "text",
    "status": "running",
    "finishAt": "text",
    "noteId": "text",
    "targetConvoId": "text",
    "knowledgeBases": [\
      "text"\
    ],
    "workflow": {
      "_id": "text",
      "createdAt": "2026-01-19T07:53:48.013Z",
      "modifiedAt": "2026-01-19T07:53:48.013Z",
      "botId": "text",
      "name": "text",
      "description": "text",
      "isDefault": false,
      "runModeDefault": "run_all_step",
      "isDefaultContext": false,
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
          "createdAt": "2026-01-19T07:53:48.013Z",\
          "modifiedAt": "2026-01-19T07:53:48.013Z"\
        }\
      ]
    },
    "jobId": "text",
    "error": "text",
    "autoAdvance": true
  }
}
```

Example of a step response:

Copy

```
{
  "code": 200,
  "key": null,
  "body": {
    "stepOutput": {
      "_id": "6791f25245000764f4e5c805",
      "createdAt": "2025-01-23T07:40:02.209660",
      "modifiedAt": "2025-01-23T07:40:02.223695",
      "botId": "65f94c6a943fe0514752412d",
      "runTaskId": "6791f15445000764f4e5c7ff",
      "content": "### Client Company's Size and Reach\n\n#### Headquarters\n- **Headquarters Location**: Munich, Germany\n\n#### Countries Serviced\n- **Countries Serviced**: \n  - Germany\n  - United States\n  - China\n  - United Kingdom\n  - France\n  - Italy\n  - Japan\n  - Canada\n  - Australia\n  - Brazil\n\n### Size Based on Number of Employees\n\n#### Employee Count\n- **Number of Employees**: 1,200\n\n#### Categorization\n- **Category**: Corporation (over 1000 employees)\n\n---\n\n**Note**: If further detailed data is required or specific figures are needed, please provide additional context or clarification.\n\n**Timestamp**: Thursday, January 23, 2025 at 08:40 AM CET",
      "selectedWorkflowId": "670620c9276af9d8a7eab0e1",
      "selectedWorkflowStepId": "670620ca276af9d8a7eab0e3",
      "status": "success",
      "model": "azure-gpt-4o",
      "stepContext": {
        "workflowId": "670620c9276af9d8a7eab0e1",
        "workflowStepId": "670620ca276af9d8a7eab0e3",
        "contexts": [\
          {\
            "convoId": "6757fb9ef7ecf43679ef2e72",\
            "convoName": "New Data Room",\
            "type": "convo"\
          }\
        ]
      },
      "error": null,
      "webSearchQuery": null,
      "webRef": []
    }
  }
}
```

The output content can be extracted from the `content` field.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results\#next-step)    Next Step

In order to persist our workflow results, let's [Save Workflow Results](https://api.docs.theblockbrain.ai/getting-started/workflows/save-workflow-results).

[PreviousRun a Workflow](https://api.docs.theblockbrain.ai/getting-started/workflows/run-a-workflow) [NextSave Workflow Results](https://api.docs.theblockbrain.ai/getting-started/workflows/save-workflow-results)

Last updated 2 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject