Using documents to [Interact with Bot](https://api.docs.theblockbrain.ai/getting-started/getting-started/interact-with-bot) consists of two steps, uploading a document and making sure it's processed before using it.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/upload-documents-to-dbs\#upload-a-file)    Upload a file

Uploading a file, again, requires information about the Knowledgebase and path a file should be uploaded to. Both information can be obtained from the steps before.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/upload-documents-to-dbs\#post-files-v2)    Upload File

post

/files/v2

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/x-www-form-urlencoded

application/x-www-form-urlencoded

filesstring · binary\[\]Required

knowledge\_basestringRequired

parent\_pathany ofOptionalDefault:`root`

stringOptional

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

/files/v2

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /files/v2 HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/x-www-form-urlencoded
Accept: */*
Content-Length: 65

"files=['binary']&knowledge_base='text'&parent_path='root'"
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

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/upload-documents-to-dbs\#next-steps)    Next Steps

Now that you we have a DB with Documents, let's also look at how to [Save & Contribute Insights](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights).

[PreviousCreate Folders](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders) [NextSave & Contribute Insights](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/save-and-contribute-insights)

Last updated 2 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject