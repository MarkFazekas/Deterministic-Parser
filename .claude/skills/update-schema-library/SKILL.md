---
name: update-schema-library
description: Take a folder of documents and make the parser read them, without questions about single documents.
disable-model-invocation: true
---

# Update the schema library

Input: a folder of documents, usually private. A layout is **finished** when its generator template and its parser schema exist and the parser reads every original of it completely. An original that still fails is listed with the reason. Everything here can be done by hand; the commands need no AI. `npm run -s dev-loop -- help` lists them.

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

2. **Group.** `npm run -s dev-loop -- inventory <folder>` sorts the documents into layouts; repeat it until nothing is left. Take the layouts that contain unfinished files. A layout with several wordings has several languages or states of the design; it stays one layout, because a schema is not tied to the wording of labels. About one group in six mixes designs, also inside one wording. So look at several documents of each group: the newest, the oldest and one of each producer, paper size and issuer in its file. To split a group, write each design as a layout of its own into `batch.md`, `<id>-a`, `<id>-b` and so on, with the list of its files; to join two groups, write one layout with both lists. The builder gets that list. Done when each unfinished file belongs to one layout or is set aside.

3. **Choose.** Foreign layouts before Hungarian ones, frequent ones first, single documents at the end. Of several designs of one issuer, the newest first. A layout that "looks like" a template is only compared with it. Done when `batch.md` lists the layouts of this batch in order.

4. **Switch on the push check.** Run `git config core.hooksPath .githooks` before the first build. It applies to every worktree of this clone, and a push then fails when the [privacy check](#privacy-review) does. Done when `git config core.hooksPath` prints `.githooks`.

5. **Build.** Give each layout to one sub-agent with the path of its file in `layouts/` and the path of `builder.md`. At most 2 or 3 build at the same time, each in its own worktree, one pull request for each layout. Another sub-agent reviews each pull request with fresh eyes, also by the [privacy review](#privacy-review), and the builder corrects it. The loop ends with reviewed pull requests; merge only if the user who runs it asks for that. Every new template changes the same lines of the registration, so merge one after the other and update the next branch in between. Done when each layout has a reviewed pull request with green CI, or a reason why not.

6. **Report.** Write to the owner, in the owner's language, on one page: finished, already covered, not finished or set aside with the reason, time and questions for each layout, and the [questions](#questions).

## Decide without asking

Take the first that answers:

1. **The rules**: [product requirements](../../../docs/human/product.md), [ADRs](../../../docs/adr/), [guide for template authors](../../../libs/generator/templates/README.md).
2. **The nearest finished template.** Do what it did.
3. **The most faithful option.** Name it in one line of the pull request.

## Privacy review

`npm run -s dev-loop -- privacy` compares the new commits, their messages and the name of the branch with every original, and fails when an original is missing, new or changed since the inventory. Take the inventory of every folder that holds originals, not only that of the batch. It cannot see everything, so the reviewer:

- judges each line that it prints under "Newly allowed in", for the common list and for that of each template: a generic label, a fixed text of the design or an issuing company may stay, everything else goes;
- opens each file under "Look at each picture", because text in a picture is not checked, nor a plain logo in another size;
- runs it with `--layout <id>`, which also compares amounts and dates with the originals of that layout, and judges the common amounts that it lists. The branch remembers the layout, and a push with a new template fails until it has one. Without a layout most amounts under 1,000 and all dates pass; with one, single digits without a currency, zero and dates without a year still do;
- reads the samples and tests for what else the check leaves out: numbers with fewer than five digits that are not written as amounts, names of ordinary words in small letters, a common English word alone in small letters, a first and a last name in fields far from each other when both are ordinary words, descriptions of up to three words, and the owner's name, which is public already.

## Set aside

Set a document aside, with the reason in `batch.md`, when it is a scan, damaged, or of a type that the product does not cover. Ask about a new type once, not about its documents. PayPal transaction pages count as an invoice layout. A document that is set aside never stops the others.

## Questions

A question is worth asking only when the answer is a missing **rule** that settles more than one document. Note it in `batch.md` with a recommended answer, and go on with that answer. Join questions that miss the same rule. Ask all of them once, at the end of the batch, at most five. An answer goes into the product requirements, so that it is never asked again.
