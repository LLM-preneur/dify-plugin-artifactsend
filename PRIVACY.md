# Privacy

This page says what the ArtifactSend plugin for Dify sends, what comes back and where it goes. Last updated December 26, 2026.

## In short

The plugin handles personal data. It sends what you ask it to share to ArtifactSend, and it brings back data about the people who read it. It talks to one service, `https://artifactsend.com`. The plugin has no database, keeps no files, writes no logs of its own and uses no analytics.

## What the plugin sends to ArtifactSend

It sends these only when a tool runs, and only what that tool needs.

- **Your API key**, with each request, so ArtifactSend knows it is you. Dify stores the key. The plugin never writes it to a log, an error or a result.
- **What you share.** The Markdown, HTML or file, its file name, the title you give it and the folder you name. Whatever is inside is sent as it is, and it may include personal data.
- **A web address**, when you share one. ArtifactSend opens it and keeps a copy of what it finds.
- **Names and email addresses of the people you share with**, when you make a link for one person or limit who can open a link.
- **Settings of a link**, such as who can open it, its end date and downloads.
- **Words you search for** in your links' titles, and the links you ask about.
- **The word "dify"** in a header, so ArtifactSend knows which app the request comes from.

To read a file you share, the plugin downloads it from your Dify server at the address Dify gives it. The API key is not sent there.

## What comes back from ArtifactSend

- **Your links.** Title, address, settings, who each link was made for, and how often it was opened.
- **Reader data**, when you run Link Report.
  - The name and email a reader gave, or the name on the link made for them, and if the email was proven.
  - When they opened it, how many times, how long they read and how far they got.
  - The kind of device.
  - Clicks, copied text, downloads, and the name of the AI app they read it with, if any.
  - ArtifactSend also sends a rough place taken from the reader's browser time zone. The plugin drops it, and your app never gets it.
- **Your account's email, name and space**, when Dify checks the key. The plugin only looks at whether the check passed.

These results go to your Dify app. Your app may show them, keep them in its run history, or send them to the model you picked. That is up to how you build the app and to Dify's and the model provider's own policies.

## How it is used

Only to do what the tool was asked to do. The plugin does not use any of it for anything else, does not sell it and sends it to nobody but ArtifactSend and your Dify app.

## What is kept, and for how long

The plugin keeps data in memory while a tool runs, and nothing after that.

ArtifactSend keeps what you share and its reading data until you delete the link or close your account. Questions, comments and agreement records are kept until you ask for them to be deleted or close your account. ArtifactSend runs safety checks on what is shared, some of them with AI models, and uses other companies to run its service, such as Google Cloud for hosting. The [ArtifactSend privacy policy](https://artifactsend.com/privacy) lists all of this, with how long each kind of data is kept.

## You and your readers

When someone opens your link, you decide what is asked at the door, and you are responsible for the reading data of your readers. ArtifactSend handles it for you. Tell your readers what they need to know under the law where they live, and please do not share health, financial or children's data unless you are allowed to.

## Your choices

- Delete a link in ArtifactSend to delete its content and its visit records.
- Remove the API key at [artifactsend.com/app/api](https://artifactsend.com/app/api). It stops working at once.
- Remove the plugin from Dify at any time.

## Contact

Write to hello@artifactsend.com to see, correct or delete personal data, or with any question.

## Other policies

- [ArtifactSend privacy policy](https://artifactsend.com/privacy)
- [Dify privacy policy](https://dify.ai/legal/privacy-policy)
