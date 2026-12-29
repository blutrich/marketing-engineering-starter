<h1 align="center">Marketing Engineering Starter</h1>

<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/hero-still.webp">
    <img src="assets/hero.webp" width="100%" alt="Marketing Engineer. A 3D engineer in a hard hat packs product, audience, voice, rules, channels and design cards into a box labeled Your brand. A page comes out checked for facts, voice and completeness.">
  </picture>
</p>

<h3 align="center">An empty box for your brand, with a marketing lead inside</h3>

<p align="center">
  Give it your website. It learns your product, audience and voice,<br>
  then turns plain requests into copy that three separate reviewers have checked.<br>
  <strong>You make the final call.</strong>
</p>

<p align="center">
  <a href="START_HERE.md"><strong>Start here</strong></a> &nbsp;&nbsp;
  <a href="data/examples/fieldnote/README.md">See a finished example</a> &nbsp;&nbsp;
  <a href="skills/feature-launch-workshop/START_HERE.md">Hebrew workshop</a>
</p>

## Start in Claude Code

```text
/plugin marketplace add blutrich/marketing-engineering-starter
/plugin install marketing-starter@marketing-starter
/reload-plugins
```

Open an empty project folder and say what you want:

> Set this up for my company. Our site is example.com. The first thing I need is a LinkedIn post about our new feature.

You need Python 3.10 or newer. There is nothing else to install.

Want to change the starter itself? [Make your own copy](https://github.com/blutrich/marketing-engineering-starter/generate) and set it to private before you add any company details.

<details>
<summary>Use a cloned copy instead</summary>

Keep the starter and your own project in separate folders. Claude Code protects the files of a plugin it has loaded, so using one folder for both means a permission prompt for every brand file.

```sh
git clone https://github.com/blutrich/marketing-engineering-starter.git
mkdir my-marketing
cd my-marketing
claude --plugin-dir ../marketing-engineering-starter
```

With another assistant, open the cloned folder itself and ask it to read `AGENTS.md`. The workflows still apply, but the automatic checks in `hooks/` run only in Claude Code.

</details>

## Ask in your own words

There are no commands to learn. The lead works out what you mean.

| You say | What happens |
|---|---|
| "Here's our site, learn our voice" | **Onboarding** fills your brand box and makes a first piece |
| "Learn our look from our website" | **Onboarding** saves your colors, fonts and shapes in an open [DESIGN.md](https://github.com/google-labs-code/design.md) |
| "Announce this to customers by email" | **Create** writes a brief and a draft, then runs three reviews |
| "Is this post safe to publish?" | **Review** checks your copy without rewriting it |
| "What worked last week?" | **Learn** reads the results and recommends one move |
| "Teach it to handle our monthly webinars" | **Extend** builds a new skill, and a separate auditor checks that it fits |
| "Where were we?" | **Resume** picks up at the next step |

## How a piece gets made

<img src="assets/flow.svg" width="100%" alt="You ask, the lead plans, a brief is written, the writer drafts, and three reviewers check facts, voice and completeness. A miss goes back to the writer. A pass comes to you to decide.">

<details>
<summary>See every step and decision</summary>

```mermaid
flowchart TD
    ask(["You ask in your own words"]) --> lead["Marketing lead<br/>works out what you mean"]
    lead --> ready{"Brand box filled?"}
    ready -- "No" --> onboard["Onboarding<br/>learns your brand from your site"]
    onboard --> brief["Brief and sources"]
    ready -- "Yes" --> brief
    brief --> writer["Writer drafts"]
    writer --> facts["Facts review"]
    writer --> voice["Voice review"]
    writer --> complete["Completeness review"]
    facts --> pass{"All three pass?"}
    voice --> pass
    complete --> pass
    pass -- "A miss: revise" --> writer
    pass -- "Third miss: stop and ask" --> you
    pass -- "Yes" --> you{"You decide"}
    you -- "Change it" --> writer
    you -- "Approve" --> publish(["You publish it yourself"])
```

</details>

A small Python engine keeps the process honest:

- **No brand, no draft.** Writing waits until your brand box and brief are filled in.
- **Reviews match the exact version.** Change the draft, sources or brand rules and all three reviews must run again.
- **No endless loops.** After three failed versions, it stops until you say what to change.
- **Approved is not published.** It never posts for you. It records the link after you do.

The engine can't tell whether a claim is true or whether the copy is good. The reviewers judge that, and they can be wrong. Read the final version yourself.

## What's in the box

| Folder | Contents |
|---|---|
| `brand/` | **Empty.** Product, audience, voice, rules, channels and design |
| `memory/` | **Empty.** Lessons you choose to keep |
| `agents/` | The lead, a writer, three reviewers and a skill auditor |
| `skills/` | The workflows, plus [the intent map](skills/marketing-lead/routing.json) |
| `scripts/`, `hooks/` | The engine and the automatic checks |
| `data/` | Templates, a fictional example and your private campaigns |

## What's not included

This is a starting point. It covers LinkedIn, email and landing pages, one piece at a time. It does not run ads, SEO programs, video, multi-channel launches or automatic publishing.

Want to see where your marketing setup goes next? [Score it in four minutes](scorecard.md), or [talk to Ofer](https://www.linkedin.com/in/ofer-blutrich).

## Make it yours

- **Add your own workflow:** say "teach it to…". Your skill is saved in your project, so updates never overwrite it.
- **Add a channel to a copy of the starter:** write one guide in `skills/create-content/channels/` and link it from [Create content](skills/create-content/SKILL.md).
- **Check that a change fits:** ask "Does this change fit?" The auditor uses the [fit rules](skills/create-skill/fit.md).
- **Check your changes:** `python3 -m unittest discover -s tests`

If your repository is public, everything in `brand/` is public too. Campaigns in `data/local/` stay out of Git.

## License

[MIT](LICENSE). An independent educational project by Ofer Blutrich, not an official Base44 product. The workshop has its own [notice](skills/feature-launch-workshop/NOTICE.md).
