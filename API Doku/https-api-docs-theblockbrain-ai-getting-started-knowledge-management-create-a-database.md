[Document Databases](https://api.docs.theblockbrain.ai/concepts/knowledge-base) store and serve the source materials that knowledge workflows rely on: files, email contents, and structured documents. In this stack, documents are linked to conversations (data rooms) and Insights via short-lived references, enabling retrieval, processing, and indexing while preserving provenance and access controls.

**Each database can have:**

- **Folders**: Can be used for organization by project, topic, or knowledge domain. Fine-granular access can be provided to specific users.

- **Documents**: Main entities of different types like PDFs, Word/Office docs, emails, spreadsheets, structured JSON/XML, images that will be indexed, chunked and vectorized for RAG.

  - Documents can be uploaded manually, by API or imported through the provided web crawler.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database\#create-a-new-knowledgebase-database)    Create a new Knowledgebase / Database

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database\#post-knowledge_base)    Create Knowledgebase

post

/knowledge\_base

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Body

application/json

application/json

namestringRequired

descriptionany ofRequired

stringOptional

or

nullOptional

is\_publicbooleanOptionalDefault:`false`

embeddingModelstring · enumOptionalDefault:`azure-ada-002`Possible values:`azure-ada-002``azure-emb-3-large``openai-ada-002``openai-emb-3-small``openai-emb-3-large``sagemaker-bge``vertex-ai-embedding-english-text-4``vertex-ai-embedding-multilingual-text-2``gemini-embedding-001`

chunkSizeany ofOptionalDefault:`1200`

integer · max: 30000Optional

or

nullOptional

chunkOverlapany ofOptionalDefault:`200`

integer · max: 12000Optional

or

nullOptional

markedLanguagesstring\[\] · max: 3OptionalDefault:`[]`

enableExtractTableany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

enableExtractImageany ofOptionalDefault:`true`

booleanOptional

or

nullOptional

enableConvertImageany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

useContextualChunkingany ofOptionalDefault:`false`

booleanOptional

or

nullOptional

enableMultiplePdfPagesPerChunkbooleanOptionalDefault:`false`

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

/knowledge\_base

HTTP

HTTPcURLJavaScriptPython

Copy

```
POST /knowledge_base HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Content-Type: application/json
Accept: */*
Content-Length: 299

{
  "name": "text",
  "description": "text",
  "is_public": false,
  "embeddingModel": "azure-ada-002",
  "chunkSize": 1200,
  "chunkOverlap": 200,
  "markedLanguages": [\
    "text"\
  ],
  "enableExtractTable": false,
  "enableExtractImage": true,
  "enableConvertImage": false,
  "useContextualChunking": false,
  "enableMultiplePdfPagesPerChunk": false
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

The response contains a `body` property that contains the `_id` of the created Knowledgebase. This id will can be used for altering the DB, creating folders and uploading documents.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database\#next-step)    Next Step

Now that you have created a Knowledgebase, you can [Create Folders](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders) and [Upload Documents to DBs](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/upload-documents-to-dbs).

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database\#supported-file-types)    Supported File-Types

Every standard file-type is already being supported by our indexing and vectorization pipelines. Still, we are constantly adding more compatibility.

[PreviousKnowledge Management](https://api.docs.theblockbrain.ai/getting-started/knowledge-management) [NextCreate Folders](https://api.docs.theblockbrain.ai/getting-started/knowledge-management/create-a-database/create-folders)

Last updated 2 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject