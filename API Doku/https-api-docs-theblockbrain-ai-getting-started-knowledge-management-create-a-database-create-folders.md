BlockBrain organizes documents within databases using hierarchical **Folders** that enforce access rights across tenants, users, and groups. The system aligns with bot/conversation sharing patterns and maintains strict tenant isolation.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders\#create-a-new-folder)    Create a new folder

Using the `_id` from our last step [Create a Database](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database), we now start creating subfolders to organize documents. The `root` folder is the baseline Knowledgebase `parentPath` here.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders\#post-folder)    Create Folder

post

/folder

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

namestringRequired

descriptionany ofOptional

stringOptional

or

nullOptional

knowledgeBasestringRequired

parentPathstringRequired

Responses

200

Successful Response

application/json

Responseobject · DocumentFolder

Show properties

422

Validation Error

application/json

post

/folder

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /folder HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 79

{
  "name": "text",
  "description": "text",
  "knowledgeBase": "text",
  "parentPath": "text"
}
```

200

Successful Response

Copy

```
{
  "_id": "text",
  "createdAt": "2026-01-18T16:31:50.657Z",
  "modifiedAt": "2026-01-18T16:31:50.657Z",
  "name": "text",
  "path": "root",
  "knowledgeBase": "text",
  "user_id": "text",
  "accessMode": "restricted",
  "isShareAll": false,
  "description": "text",
  "archivedAt": "2026-01-18T16:31:50.657Z",
  "sourceType": "FOLDER_UPLOAD"
}
```

When creating folders, we again get access to an `_id` property that can be used for further operations like moving or deleting folders. The `path` should be used as parentPath when creating more subfolders.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders\#delete-a-folder)    Delete a Folder

The delete method can either use one or several ids to remove folders inside of a Knowledgebase. Here we need to use our `_id` from the folder creation to delete a given folder again.

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders\#delete-folder-knowledge_base-remove)    Remove Folder

delete

/folder/{knowledge\_base}/remove

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Path parameters

knowledge\_basestringRequired

Body

application/json

application/json

sourceItemsobject · SourceDocumentFolderItem\[\]Required

Show properties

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

/folder/{knowledge\_base}/remove

HTTP

HTTPcURLJavaScriptPython

Copy

```
DELETE /folder/{knowledge_base}/remove HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 45

{
  "sourceItems": [\
    {\
      "id": "text",\
      "type": "file"\
    }\
  ]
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

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders\#next-steps)    Next Steps

Now that we have our folder structure set up, time to [Upload Documents to DBs](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/upload-documents-to-dbs).

[PreviousCreate a Database](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database) [NextUpload Documents to DBs](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/upload-documents-to-dbs)

Last updated 2 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject