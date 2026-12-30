# Press Releases

How to write a press release and where to send it. A release is a dated, public record that something happened, written so a reporter could lift paragraphs from it. It rarely earns coverage by itself. Pitch the story to journalists (see [journalist-pitching.md](journalist-pitching.md)) and treat the release as the reference copy they can check facts against.

## Contents
- When a release is worth it
- Structure
- Writing rules
- Distribution options
- Picking an option
- What wire distribution actually gets you
- Timing
- Checklist

---

## Working in Magister

Use the project's tools when available. On the hosted agent each name starts with `magister_`. On the external connector pass `project_id` for the selected brand inside `arguments` alongside the unprefixed tool’s fields. Use the read action for lookups. Use the write action only for requested saves. Check `list_press_releases` for current access and price only if needed. Outside distribution can be paused while private drafting and saved-answer checks still work.

1. Identify who benefits, what changed, a dated public source for each material claim and the first action a reader can take. Never invent a quote, endorsement, measurement or date. Keep unsupported details out of the copy.
2. Save only on request. Send `save_press_release` a `draft` with `issuer` and `headline`, plus known fields. A single factual sentence can start a private draft. Keep the third-person headline within 120 characters, ideally 80. Separate `summary` and plain-text `body`. Put one clean HTTPS link in `destination`. Leave contact details to the app.
3. For review, use 300–700 words or the returned package limit. Include `news`, `audience`, `action`, `city`, `country`, `industry`, `timing` and `evidence` entries with `claim`, `url` and actual `verified_on` dates. Draft four distinct questions that buyers could ask without naming the issuer and one factual question that does name it. Preserve them in that order in `questions`.
4. Give each save a new `idempotency_key`. Reuse it only to retry an identical request. For an edit, read `get_press_release` first, send the complete revised draft with `release_id` and `revision` and stop if someone else changed it. On an ambiguous result, read back before trying anything else. Point the user to `editor_url`, including for approvals. Only the app can collect consent or payment.
5. For a public EIN article, `get_press_release` accepts `article_url` in place of `release_id`, even for work published elsewhere. Report dates, coverage and distinct saved answers, original links and possible copies. Separate questions that omit the issuer. Report how many answers had usable sources. The service excludes `unverified_answers` when older links may include search results the answer did not cite. Keep those and missing sources unknown. Never add up link counts as answers.
6. For an order use the saved `measurement`. Label `simulated` records. Compare the same buyer questions and engine with matching provider and model labels when available. Show paired denominators and missing reads. Only answers with sources score citations. Keep branded accuracy separate.
7. Compare the two 28-day GA4 windows in the property’s time zone. The tagged row can overlap page traffic. Never add them or call key events signups. Day 35 closes the separate UTC signup cohort. Use only reported first actions within 24 hours and first payments within seven days. Missing counts stay unknown. Avoid causal and return-on-investment claims without evidence.
8. Suggest a measurable next action. Fix missing tags first. For visits with weak activation, test the destination or first task. Explain the baseline, metric and decision date. Ask before adding a task. With no active plan, offer the brief. Every new release needs a fresh approval.

## When a Release Is Worth It

Write one when:
- Something concrete happened: a launch, a major version, a funding round, an acquisition, a partnership with a named company, a senior hire, or original data
- You want a dated public record that partners, investors, and AI assistants can cite ("when did X launch?", "who led the round?")
- A journalist asks for one, or you're running an embargo and need the canonical text

Skip it when:
- The news is a minor feature or a blog-post-sized update. Put it in the changelog.
- The plan is "send it over the wire and wait for TechCrunch to call." Paid distribution mostly produces syndicated copies on press release sections of news sites. Reporters at tier-1 outlets rarely pick up startup stories from the wire.
- It's material news for a public company. That needs legal and IR review and a disclosure-grade wire. This reference doesn't cover it.

---

## Structure

```
FOR IMMEDIATE RELEASE

[Headline: Company + what happened, under 15 words]
[Optional subheadline: the one fact that makes it matter]

[CITY, State, Month Day, Year] - [Lead: who did what, when, and why it matters, in one or two sentences.]

[Paragraph 2: the detail. What it does, who it's for, the specific numbers.]

[Paragraph 3: proof. A customer result, data, or the problem it fixes.]

"[Quote from a named founder or exec that gives an opinion or a reason, not a feeling]," said [Name], [Title] at [Company].

[Paragraph 4: availability. Price, date, where to get it, link.]

About [Company]
[Two to three sentences. Same text every time.]

Media contact
[Name]
[Email]
[Phone]

###
```

400 to 600 words is the usual range. Most paid wires price by length, so longer costs more.

---

## Writing Rules

- **The headline names the company and the event.** "Acme launches offline mode for its field-service app" beats "Acme redefines field service."
- **The lead stands alone.** If an editor cuts everything after paragraph one, the story should still be there.
- **Specific numbers, with a source.** "Cut onboarding from 9 days to 2 across 40 customers" not "dramatically faster."
- **One or two quotes that say something.** A reason, an opinion, or a prediction. "We're thrilled to announce" is filler a reporter will skip.
- **Third person, past or present tense.** No "we" outside quotes.
- **Same banned words as pitches.** No "revolutionary," "game-changing," "disruptive," "synergy," "best-in-class."
- **A real media contact.** A named person with an email that gets answered the same day.
- **Few links, plain anchor text.** One to three links to your own site, anchored on the brand name or the URL. Google's spam policies name "links with optimized anchor text in articles, guest posts, or press releases distributed on other sites" as link spam. Assume wire links pass no ranking credit; the link-building skill's risk policy covers the rules.

---

## Distribution Options

Prices checked 2026-10-20. PR Newswire and Business Wire don't publish rate cards, so their numbers are third-party estimates. Get a quote before budgeting.

| Option | Cost | What you get | Tradeoffs |
|--------|------|--------------|-----------|
| **Own newsroom page** (`/press` or `/newsroom`) | Free | The canonical copy on your domain, indexed with the rest of your site | Only people who already look for you will find it |
| **[PRLog](https://www.prlog.org)** | Free; optional paid package removes ads | A hosted, search-indexed release page | Low editorial bar, little journalist readership |
| **[EIN Presswire](https://www.einpresswire.com/pricing)** | Check current direct pricing. For Magister use only the approved in-app quote. | Paid distribution and a provider report | Package limits and editorial acceptance apply. Verify placement from the report. |
| **[PR Newswire](https://www.prnewswire.com)** | No public prices. Estimates: about $800+ for a 400-word US national release, plus a $195 annual membership | The largest newsroom and journalist reach; used for public company disclosure | Cost grows fast with length, images, and add-ons; pricing requires a sales call |
| **[Business Wire](https://www.businesswire.com)** | No public prices. Estimates: about $475 local to $760-$940 national for 400 words | Similar reach to PR Newswire; also disclosure-grade | Same as PR Newswire |

Other mid-priced wires (PRWeb, GlobeNewswire, Accesswire) work like EIN Presswire or the big two. Compare on their current pricing pages.

---

## Picking an Option

Consider an owned newsroom page first. Choose any additional distribution by the goal.

| Goal | Fits |
|------|------|
| A dated public record, nothing more | Own newsroom page, optionally PRLog |
| Search presence and syndicated copies for a launch, small budget | EIN Presswire, or another low-cost wire |
| Earnings, M&A, or other material news at a public company | PR Newswire or Business Wire, with legal review |
| An agent helping with launch preparation | Save a private draft and give the owner the review link. A person handles approval and distribution. |
| Actual articles written by reporters | None of the above alone. Pitch (see [journalist-pitching.md](journalist-pitching.md)) |

---

## What Wire Distribution Actually Gets You

Set expectations before anyone pays:

- **Copies, not coverage.** Most placements are your text, unchanged, in a press release or partner section of a news site. Some are labeled as paid content.
- **Little direct traffic.** Few people read the press release sections of news sites. The distribution report's "potential audience" number is the sites' total readership, not readers of your release.
- **No ranking credit from the links.** Placements are usually nofollow, and Google treats keyword-anchored wire links as spam anyway.
- **Real but modest value.** Branded search results, a citable source for AI assistants, and a link you can send to partners.
- **Don't claim "as featured in."** A syndicated copy on a site isn't coverage by that outlet. Using its logo as if it were misleads readers and annoys the outlet.

---

## Timing

- The usual advice is Tuesday to Thursday, morning US Eastern. Avoid Friday afternoon unless you want it buried.
- Schedule off the hour (8:07, not 8:00). Many releases go out on the hour.
- If a journalist has an exclusive or an embargo, the release goes out when their story runs or when the embargo lifts, not before.
- Update the newsroom page the same minute the release goes live, so anyone who searches finds the canonical copy.

---

## Checklist

- [ ] Is there a concrete event, with a date?
- [ ] Does the headline name the company and the event?
- [ ] Does the lead paragraph work alone?
- [ ] Is every number specific and sourced?
- [ ] Does the quote give a reason or an opinion?
- [ ] Is it under 600 words?
- [ ] Are links few, to your own site, with plain anchor text?
- [ ] Is there a named media contact who will answer today?
- [ ] Is it posted on your own newsroom page?
- [ ] Are journalists getting a pitch, not just the release?
