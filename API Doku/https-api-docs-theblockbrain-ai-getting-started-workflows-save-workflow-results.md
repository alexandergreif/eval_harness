## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/save-workflow-results\#save-the-results-of-a-workflow)    Save the results of a workflow

You can save the workflow result (the output of the final step) directly to many target location via the following endpoint by changing the `type` parameter. The details for input parameters can be found in the table below:

Parameter

Type

Description

`runTaskId`

string

The run task id that you want to save the results of

`type`

enum

allowed values are `convo`, `note`, `knowledge_base`, `insight_graph`

`convoId`

string \| null

The target dataroom to save, required if `type` is `convo`

`knowledgeBases`

string\[\] \| null

The target databases slug to contribute, required if `type` is `knowledge_base`

`typeInsightGraphType`

enum

allowed values are `STATUS_QUO`, `VISION`, `LEGACY`, required if `type` is `insight_graph`

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/workflows/save-workflow-results\#post-cortex-executor-save-run-task-output)    Save Run Task Output To Note

post

/cortex/executor/save-run-task-output

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

runTaskIdstringOptionalDefault:`""`

convoIdany ofOptional

stringOptional

or

nullOptional

knowledgeBasesany ofOptional

object · SaveWorkflowResultToKnowledgRequest\[\]Optional

Show properties

or

nullOptional

typestring · enumOptionalDefault:`convo`Possible values:`convo``note``knowledge_base``insight_graph`

typeInsightGraphTypeany ofOptional

string · enumOptionalPossible values:`STATUS_QUO``VISION``LEGACY`

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · CommonResponseDTO

Show properties

422

Validation Error

application/json

post

/cortex/executor/save-run-task-output

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/executor/save-run-task-output HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 148

{
  "runTaskId": "",
  "convoId": "text",
  "knowledgeBases": [\
    {\
      "knowledgeBase": "text",\
      "folderPath": "root"\
    }\
  ],
  "type": "convo",
  "typeInsightGraphType": "STATUS_QUO"
}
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

[PreviousGet a Workflow Results](https://api.docs.theblockbrain.ai/getting-started/workflows/get-a-workflow-results) [NextCortex](https://api.docs.theblockbrain.ai/concepts/cortex)

Last updated 2 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject