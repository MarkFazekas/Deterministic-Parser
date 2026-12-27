---
name: update-schema-library
description: Take a folder of documents and make the parser read them, without questions about single documents.
disable-model-invocation: true
---

# Update the schema library

Input: a folder of documents, usually private. A layout is **finished** when its generator template and its parser schema exist and the parser reads the originals completely. Everything here can be done by hand; the commands need no AI. `npm run -s dev-loop -- help` lists them.

You coordinate; builders follow [builder.md](builder.md). Keep `batch.md` in the batch folder, `private/dev-loop/<name of the folder>/` of the main clone, up to date after every step: the state of each layout, its pull request, the decisions and the questions. A new session continues from it. Nothing worth keeping goes to `/tmp`, and nothing about an original goes to git, a pull request or an issue; the name of an issuing company may.

## Steps

1. **Parse.** Run the parser's CLI over the folder and sort the files by status. _The parser has no schemas yet (#54 to #57), so for now every file counts as `unknown layout`, and a layout is done with its template half._

   | Status                                | What it means for the loop                                                                                     |
   | ------------------------------------- | -------------------------------------------------------------------------------------------------------------- |
   | `complete`                            | Done                                                                                                           |
   | `incomplete`                          | The schema of the best match, and perhaps its template, needs a fix or a new version. The leftovers show where |
   | `unknown layout`                      | A new template and a new schema                                                                                |
   | `ambiguous`                           | Two schemas overlap; make the wrong one stricter                                                               |
   | `no readable text`, `unreadable file` | Set aside                                                                                                      |

   Done when every file has a status in `batch.md`.

2. **Group.** `npm run -s dev-loop -- inventory <folder>` sorts the documents into layouts; repeat it until nothing is left. Take the layouts that contain unfinished files. Look at one page of each: a group can mix two designs, and a design can be split into two groups. Done when each unfinished file belongs to one layout or is set aside.

3. **Choose.** Largest layout first, foreign before Hungarian. Of several designs of one issuer, the newest first; an older one becomes its own version when it has enough files. A layout that "looks like" a template is only compared with it. Done when `batch.md` lists the layouts of this batch in order.

4. **Build.** Give each layout to one sub-agent with the path of its file in `layouts/`, the path of `builder.md` and nothing else to decide. At most 2 or 3 build at the same time, each in its own worktree, one pull request for each layout. Registration touches the same lines in every pull request, so merge one after the other. Another sub-agent reviews each pull request with fresh eyes. Done when each layout has a merged pull request or a reason why not.

5. **Report.** Write to the owner, in the owner's language, on one page: finished, already covered, set aside with the reason, time and questions for each layout, and the [questions](#questions).

## Decide without asking

Take the first that answers:

1. **The rules**: [product requirements](../../../docs/human/product.md), [ADRs](../../../docs/adr/), [guide for template authors](../../../libs/generator/templates/README.md).
2. **The nearest finished template.** Do what it did.
3. **The most faithful option.** Name it in one line of the pull request.

## Set aside

Set a document aside, with the reason in `batch.md`, when it is a scan, damaged, or not a document type that the product covers. It never stops the others.

## Questions

A question is worth asking only when the answer is a missing **rule** that settles more than one document. Note it in `batch.md` with a recommended answer, and go on with that answer. Join questions that miss the same rule. Ask all of them once, at the end of the batch, at most five. An answer goes into the product requirements, so that it is never asked again.
