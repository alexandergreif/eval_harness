**By uploading files as knowledges to a data room, you provide those knowledges to the bot so that it understands your context and help with your work.**

Working with files within block brain through the API requires three distinct steps:

1. Uploading the file to a given dataroom

2. Polling for processing completion (`status: "IN_PROGRESS"` ⇒ `status: "SUCCESS"`)

3. Sending chat messages and [Interact with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot)

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#upload-attachments-files-directly-to-a-data-room)    Upload attachments (files) directly to a Data Room

#### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#to-upload-an-attachment)    To upload an attachment

The maximum supported size for a text attachment is **10MB**, and **25MB** for an audio attachment.

The supported attachment types are:

- Accepted Text format: `.pdf`, `.txt`, `.docx`, `.doc`, `.json`, `.csv`, `.eml`, `.msg`, `.pptx`, `.ppt`, `.md`, `.xlsx`, `.xls`, `.rtf`.

- Accepted Image Format: `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`.

- Accepted Audio Format: `mp3`, `wav`, `ogg`, `flac`, `m4a`, `mpga`, `oga`, `webm`.

Uploaded images will only be sent to the AI Model if that model supports multimodal input

To directly upload a file into a data room and provide its content to the AI Model context, use the following endpoint:

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#post-cortex-conversation-convo_id-attachment)    Direct Upload Attachment

post

/cortex/conversation/{convo\_id}/attachment

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

convo\_idstringRequired

Body

multipart/form-data

multipart/form-data

attachmentstring · binaryRequired

session\_idstringRequired

is\_smart\_ocrany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

Responses

200

Successful Response

application/json

Responseobject · AttachedFilesDTO

Show properties

422

Validation Error

application/json

post

/cortex/conversation/{convo\_id}/attachment

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /cortex/conversation/{convo_id}/attachment HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: multipart/form-data
Accept: */*
Content-Length: 64

{
  "attachment": "binary",
  "session_id": "text",
  "is_smart_ocr": false
}
```

200

Successful Response

Copy

```
{
  "_id": "text",
  "createdAt": "2026-01-19T12:02:32.034Z",
  "modifiedAt": "2026-01-19T12:02:32.034Z",
  "name": "text",
  "tokens": 1,
  "enabled": true,
  "errorMessage": "text",
  "status": "IN_PROGRESS",
  "calculatedStatus": "SUCCESS",
  "fileType": "TEXT",
  "url": "text",
  "originUrl": "text",
  "thumbUrl": "text",
  "isDeleted": false,
  "archivedAt": "2026-01-19T12:02:32.034Z",
  "dataRetentionConfig": {
    "isTemporary": true,
    "retentionPeriodDay": 1,
    "enableDataRetention": true
  },
  "isSaved": false,
  "convoId": "text",
  "dataroomId": "text",
  "isSmartOcr": false
}
```

#### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#get-the-list-of-uploaded-attachments-in-a-data-room)    Get the list of uploaded attachments in a Data Room

To see which attachments have been uploaded into the data room and their status, use the following endpoint:

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#get-cortex-conversation-convo_id-attachment)    Get Convo Attachments

get

/cortex/conversation/{convo\_id}/attachment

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

Responseobject · AttachedFilesDTO\[\]

Show properties

422

Validation Error

application/json

get

/cortex/conversation/{convo\_id}/attachment

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /cortex/conversation/{convo_id}/attachment HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
```

200

Successful Response

Copy

```
[\
  {\
    "_id": "text",\
    "createdAt": "2026-01-19T12:02:32.034Z",\
    "modifiedAt": "2026-01-19T12:02:32.034Z",\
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
    "archivedAt": "2026-01-19T12:02:32.034Z",\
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
]
```

#### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#enable-disable-an-uploaded-attachment)    Enable / Disable an uploaded attachment

To temporarily disable (exclude its content from the input of the AI Model) or re-enable an attachment, use the following endpoint:

`status`

Type

Description

`true`

`boolean`

Enable the attachment

`false`

`boolean`

Disable the attachment

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#patch-cortex-conversation-convo_id-attachment-attachment_id)    Set Attachment Status

patch

/cortex/conversation/{convo\_id}/attachment/{attachment\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

convo\_idstringRequired

attachment\_idstringRequired

Query parameters

statusbooleanRequired

Responses

200

Successful Response

application/json

Responseany

422

Validation Error

application/json

patch

/cortex/conversation/{convo\_id}/attachment/{attachment\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
PATCH /cortex/conversation/{convo_id}/attachment/{attachment_id}?status=true HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
```

200

Successful Response

```
No content
```

#### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#deleting-an-uploaded-attachment)    Deleting an uploaded attachment

Deleting an attachment completely removes it from the data room and is not recoverable.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/upload-and-work-with-files\#delete-cortex-conversation-convo_id-attachment-attachment_id)    Delete Attachment

delete

/cortex/conversation/{convo\_id}/attachment/{attachment\_id}

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

convo\_idstringRequired

attachment\_idstringRequired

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

/cortex/conversation/{convo\_id}/attachment/{attachment\_id}

HTTP

HTTPcURLJavaScriptPython

Copy

```
DELETE /cortex/conversation/{convo_id}/attachment/{attachment_id} HTTP/1.1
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

[PreviousInteract with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot) [NextExecuting Library Prompts](https://api.docs.theblockbrain.ai/getting-started/getting-started/executing-library-prompts)

Last updated 3 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject