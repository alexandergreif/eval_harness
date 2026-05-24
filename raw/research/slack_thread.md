@Antonius Gress @Thomas Kolar @Florian Schöpp

I just had a longer call with Florian from Eberspächer and we reviewed the Compute Block Burn we have at the moment.

I created a new Bot on "Int" Plattform and used just an LLM (Gemini 2.5 Flash) and created some fantasy story. At the beginning 4 pages then 10 pages and in between I checked CB burn.

3 prompts with Gemini 2.5 Flash used 5.813 Compute Blocks then after 1 prompt with Claude Sonnet 4.6 the analytics ended up with 14.328 CBs and then I selected the outlook agent and asked it to summarize the story and send it to by Email and that consumed 262.549 CBs so just for this small piece of work I burned 276.877 CBs.

Eberspächer pays around 30€ per 1M CBs which means that this small interactions would cost them 8.30€ :flushed:.

cc: @Simon Weiß
[18:47 Uhr]here is the video I made: Recording-20260522_182415.webm
Chris Nißle  [18:48 Uhr]
image.png Matthias Huss  [18:48 Uhr]
Unfortunately I just recoreded the firtst 15 Miuntes
Chris Nißle  [18:48 Uhr]
Don't need videos, we talked about it.
Needs attention.[18:49 Uhr]but summarizing an E-Mail ist actually a bigger topic. If we get the full HTML from an e-mail the token burn is somewhere else. Depends on the tool as well
Matthias Huss  [18:49 Uhr]
But 14k CB burn w/o Agent involvement @Chris Nißle is already pretty high.. I think
Chris Nißle  [18:50 Uhr]
What you can do to help:

We are missing an agent that is optimizing prompts with similar results as today
[18:50 Uhr]So


Agent -> Query -> tool -> Result
2. change prompt
3. Agent -> Query -> tool -> Result

Compare

stop when result still good, token burn reduced
Matthias Huss  [18:54 Uhr]
But @Chris Nißle a simple creation of a fantasy story with a fews pages with a Gemini 2.5 Flash LLM burns 5.813 CBs  - that's too high from my point of view... (bearbeitet) 
Chris Nißle  [18:55 Uhr]
this is 100% prompt and tool calls and descriptions - feel free to pitch in. I mean it
Matthias Huss  [18:55 Uhr]
And one prompt with Sonnet 4.6 burned 14.328 - 5813 = 8.515 CBs w/o any agent involvement... :open_mouth: (bearbeitet) 
Matthias Huss  [19:05 Uhr]
Anyway - I will send him the screenshot you also send me, and most likely we need to deactivate a couple of models at their tenant. But I think this will not be the end of the story I assume. He will make a comparison to his 20€ Claude pro subscription... that will be fun :slightly_smiling_face:.. (bearbeitet) 
Chris Nißle  [19:22 Uhr]
I gave you a sample how to move forward - will you do something about it?
[19:24 Uhr]https://blockbrain-workspace.slack.com/archives/C09KT4QUA56/p1779468645550269?thread_ts=1779467163.559479&cid=C09KT4QUA56

This is really what we need to do :slightly_smiling_face:
So


Agent -> Query -> tool -> Result
2. change prompt
3. Agent -> Query -> tool -> Result
Aus einem Thread in client-eberspaercher | 22. Mai | Antwort anzeigen[19:25 Uhr]We need to figure out how to optimize single tool descriptions, so they carry as little as possible but as much as necessary
[19:25 Uhr]You can even compare and optimize how anthropic does it: https://agenticloops-ai.github.io/claude-code-insights/
agenticloops-ai.github.ioPublic Claude Code version archiveEvery published @anthropic-ai/claude-code release, captured on the wire and diffable side by side — system prompt, tool catalog, skills, deferred tools, and the hidden system-reminder blocks.https://agenticloops-ai.github.io/claude-code-insights/[19:25 Uhr]and it really is somethign we need to do, and everyone helping is welcomed.
Tool by toolChris Nißle  [23:50 Uhr]
fyi, den screenshot von vorhin bitte nicht weiterleiten - da steht ja was von "wir vs anthropic" drauf
Antonius Gress  [05:03 Uhr]
@Matthias Huss du kannst ihm erstmal die "Sorge" nehmen indem du ihm sagst wir sind hier wie immer kulant und dass wir an Optimierungen arbeiten die nächsten Monate.
[05:04 Uhr]Mit Grüßen von mir.