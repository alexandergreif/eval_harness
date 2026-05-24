**Document Databases** store and serve the source materials that knowledge workflows rely on: files, email contents, and structured documents. In this stack, documents are linked to conversations (data rooms) and Insights via short-lived references, enabling retrieval, processing, and indexing while preserving provenance and access controls.

#### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/knowledge-base\#when-to-use-a-document-database)    When to use a Document Database

- **You need durable storage** for artifacts used by Knowledge Bots and Insights.´

- **You require provenance** linking documents to the conversations and notes that cited them.

- **You plan to index content** for search/RAG, analytics, or compliance review.

- **You integrate enterprise sources** (e.g., SharePoint, email) and need a unified handling model.

### [Direct link to heading](https://api.docs.theblockbrain.ai/concepts/knowledge-base\#typical-lifecycle)    Typical lifecycle

1. A conversation or connector ingests a file/email into the document store.

2. The system generates a short-lived `ref` for safe access.

3. Tools process the document (text extraction, splitting, metadata enrichment, embeddings).

4. Insights cite the document via provenance links and store `ref` values for follow-up processing.

5. Indexers ingest normalized content and metadata into search/RAG systems.

[PreviousStreaming](https://api.docs.theblockbrain.ai/concepts/streaming) [NextInsight](https://api.docs.theblockbrain.ai/concepts/insight)

Last updated 3 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject