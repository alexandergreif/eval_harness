## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/api-keys\#access-required)    Access Required

You'll need an account with Admin privileges to generate API keys on the Knowledge Bots UI.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/api-keys\#getting-your-api-key)    Getting your API Key

- Login to **Knowledge Bots UI** at `https://<your-org>.kb.theblockbrain.ai` with your credentials (replace `<your-org>` with the actual domain of your organization)

- From Knowledge Bots UI, go to **Admin -> API Keys**

- Click on **Generate API Key** (top right)

API Keys Tab

- Enter your API Key name, description (optional), and expires date. If you don't want you API Key to expires, disable the **Expires** toggle.

API Keys Config

- Click **Save**

- You can see your existing API Keys when revisiting the API Keys tab.

- Simply click on your newly created API Key to copy it to clipboard.

Copy API Key

An API Keys works on your behalf. In other words, all resources created via this API will be owned by you and might not be immediately accessible to others in your organization.

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/api-keys\#using-api-keys)    Using API Keys

Add your API Key to your request `Authorization` header as `Bearer` token.

Copy

```
headers: {​
      "Authorization": "Bearer <api_key>"​
    },
```

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/api-keys\#verify-your-api-keys)    Verify your API Keys

Check the `/user/me` API endpoint to see if your API Key is working.

If the key is active, the API endpoint should return status 200 and the content "ok".

Use the following base url.

Copy

```
https://blocky.theblockbrain.ai/user/me
```

### [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/api-keys\#get-user-me)    Getuserinfo

get

/user/me

Authorizations

HTTPBearer

HTTPBearer

AuthorizationstringRequired

Bearer authentication header of the form Bearer <token>.

Responses

200

Successful Response

application/json

Responseobject · ResponseGetuserinfoUserMeGet

Show properties

get

/user/me

HTTP

HTTPcURLJavaScriptPython

Copy

```
GET /user/me HTTP/1.1
Host:
Authorization: Bearer YOUR_SECRET_TOKEN
Accept: */*
```

200

Successful Response

Copy

```
{
  "ANY_ADDITIONAL_PROPERTY": "anything"
}
```

* * *

## [Direct link to heading](https://api.docs.theblockbrain.ai/getting-started/getting-started/api-keys\#next-steps)    Next Steps

With your new validated API Key, let's start using it by [creating a new Knowledge Bot!](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot/create-knowledge-bot)

* * *

[PreviousQuick Setup](https://api.docs.theblockbrain.ai/getting-started/getting-started) [NextCreate a Knowledge Bot (by UI)](https://api.docs.theblockbrain.ai/getting-started/getting-started/create-knowledge-bot)

Last updated 4 months ago

Was this helpful?

This site uses cookies to deliver its service and to analyze traffic. By browsing this site, you accept the [privacy policy](https://theblockbrain.ai/privacy-policy/).

AcceptReject