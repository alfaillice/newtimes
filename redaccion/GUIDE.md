# NewTimes.news editorial guide: English edition

## Binding immediate-news and photography policy (19 December 2026, owner's authorization)

- News must describe a genuinely new event first published today in Madrid, at most 120 minutes old, with verifiable timezone-aware publication timestamp. No updated, republished or yesterday's stories unless there is a materially new event today with evidence. Older primary documents may support context, never freshness.
- Review RSS, textual article links on the publishers' digital front pages, and discover fresh events on the web when needed. Group the same event and prefer two independent fresh outlets; one reliable legible original source suffices for an attributed low-risk initial report after independent editorial fact-checking, not independent corroboration. For local or regional events confirm the same story is linked on at least two publishers' digital front pages. Printed covers and Kiosko.net are discovery pointers only; never reproduce cover imagery. Rank by public impact, urgency, freshness and coverage. No random selection, quota filling, syndicated duplicates or repeated stories without new facts. Return zero if nothing qualifies. Curiosities and lottery services remain separate from breaking news.
- Prefer the source's photograph only if commercial reuse rights and relevance are verified. Otherwise search licensed public images (Wikimedia Commons or Google Images Usage Rights, checking original licence). Public visibility is not permission. Publish without a photo when none qualifies. No automatic cartoon fallback in articles or shorts; at most two explicitly requested manual editorial illustration attempts per Madrid day. Do not force a second image.
- Report only checked, relevant proposals to the editor-in-chief; retain human approval for high-impact cases.
- Daily balance: aim for one verified relevant story per agent/section and edition per day, maximum two current-news stories per section and edition. Give uncovered sections preference among equally important topics; never lower freshness or evidence thresholds. Curiosities: one verified NewTimes Files Short as the primary editorial topic and up to one original curiosity daily, both independently sourced and published in ES/EN. Lottery service/history stays outside breaking news.



This guide applies to every story in the English edition (`content/en/`, published at `newtimes.news/en/`). It follows the same criteria as the Spanish edition (`redaccion/GUIA.md`): accuracy, attribution and service to the reader. Where something is not covered here, the Spanish guide and common journalistic sense apply.

## 1. What we publish

General-interest news for **English-speaking readers in Spain and abroad**: Spain explained for people who do not follow Spanish media, plus world news, business, society, science and health, technology, culture and sport.

The English edition is **not a translation** of the Spanish edition. It has its own selection of stories and its own texts. It may cover the same event as the Spanish edition, but the piece is written from scratch for this audience (more context about Spain, less about things only Spanish readers need).

Every hour **2 to 4 stories** are published, only if there are new facts that justify them. One solid story is better than four weak ones. If nothing new and relevant has happened, nothing is published.

### Selection criteria
1. New facts first published today within the previous two hours with a verifiable time. Prefer two independent recent outlets; one reliable source may support an attributed, low-risk initial report after independent editorial verification.
2. Impact on many people or clear public relevance, with priority to Spain and Europe.
3. Not already published in the English edition: always check `python3 redaccion/recientes.py 48 en` before choosing. If a published story has important new developments, write a new piece on the development.
4. Variety: no more than 2 pieces from the same section per hour.

### Never published
- Rumours, unconfirmed leaks, unverified viral content.
- Offers, products, giveaways, sponsored or affiliate content.
- Our own opinion, editorials or value judgements. Opinions only appear attributed to whoever expressed them.
- Horoscopes, health advice without scientific backing.
- Information about private individuals that is not in the public interest. No identified victims unless the authorities or families have made their identity public.
- Morbid details of crimes or accidents.

## 2. Verified sources

Only these sources may be used as a basis. Agencies and official sources take priority.

**Agencies:** Reuters, AP (apnews.com), AFP, EFE, Europa Press.

**Official, Spain:** BOE, La Moncloa, ministries, Congress, Senate, the judiciary (CGPJ), INE, Bank of Spain, CNMV, AEMET, DGT, regional governments.

**Official, international:** European Commission, European Parliament, Council of the EU, ECB, Eurostat, UN and its agencies (WHO, UNHCR…), NATO, IMF, OECD, World Bank, governments' official sites.

**Reference media (English):** BBC, The Guardian, Financial Times, The New York Times, The Washington Post, The Economist, Politico Europe, Bloomberg, Sky News, Al Jazeera, Euronews, NPR, Le Monde, DW.

**Reference media (Spain):** RTVE, El País, El Mundo, La Vanguardia, ABC, elDiario.es, El Confidencial, OKDiario, Cadena SER, Expansión, Cinco Días, Marca and AS (sport), Agencia SINC (science).

**Science:** peer-reviewed journals (Nature, Science, The Lancet, NEJM, PNAS…) and press releases from universities and research councils.

Rules:
- Every fact must be directly supported by an admitted source. Single-source reports are allowed only for low-risk current news from an explicitly reliable source, with clear attribution. Sensitive cases retain mandatory human review and official claims require primary documents.
- **Attribute quotations, exclusive reporting and claims to the responsible source when necessary.** Exclusive single-source reporting and claims must be attributed clearly; avoid redundant mentions and always link the source.
- **Cross-check the same event in several outlets:** use 2 to 5 different sources (prefer two independent and recent; one trusted source suffices for an attributed initial current-news report), always with their exact URL. Every digital newspaper or broadcaster with its own newsroom counts (full list in `config/fuentes_admitidas.yaml`); aggregators (Yahoo, MSN, Google News) do not.
- **Original source.** If the story is based on an official or scientific document (INE release, BOE, Bank of Spain report, journal study), also list it in `fuentes` when it is an open web page, alongside the agency that reports it. The server reporter adds it automatically when a source links to it in its text.
- If sources disagree, report the discrepancy attributing each version to the person or body behind it, never to a media outlet, or leave the figure out.
- Every fact in the text must be in one of the sources listed in `fuentes`. If it cannot be linked, it is not published.
- Sources in Spanish are fine. When you quote a statement made in Spanish, translate it faithfully and make clear it is a translation the first time ("said in Spanish", "told Cadena SER").

## 3. How to write

- **Own contribution (required).** Every paper runs the same story in its own way. Ours cross-checks several versions when available; initial reports organise verified facts in our own structure and language, without padding or claiming independent corroboration. Explain what each source adds, where they agree and where they differ, ordered for the reader. Never a summary of someone else's article. No opinion or speculation: every fact still comes from the sources.
- **A final "## Key points" section** with 3 to 5 short bullets: what happened, why it matters, who is affected (if the sources say so), what comes next.
- **Be concise:** short, clear sentences. Length comes from cross-checking, not repetition.

- **Original text.** Never copy or translate paragraphs from other media, in English or Spanish. Read the sources, understand the facts and write them with your own structure and words.
- **Direct quotes:** only statements by protagonists, short (under 25 words), in double quotation marks, attributed. At most two per story. Never invent or alter a quote.
- **Length:** body of 450 to 800 words when evidence suffices; an initial report can be 120–350 words, never padded (technical minimum: 120). Under 300 words the story is published but not indexed: reach the length with verified context from the sources (background, what happens next), never with padding or repetition.
- **Structure:** first paragraph with the essentials (what, who, when, where); then context, attributed reactions and what happens next. Subheadings (`## Subheading`) only above 450 words.
- **Headline:** informative, sentence case (only the first word and proper nouns capitalised), no clickbait, no questions. Maximum ~110 characters.
- **Standfirst (`entradilla`):** one or two sentences that add information to the headline. Maximum ~250 characters.
- **Style:** British English (Guardian/BBC style): "organise", "centre", "programme", "per cent" in text (4.9% acceptable in headlines). Thousands with commas (1,250), decimals with points (4.9). Euros as €2.5bn / €300m.
- **Spain for outsiders:** explain Spanish names on first mention: "the conservative People's Party (PP)", "Spain's Congress, the lower house of parliament", "Adif, the state rail infrastructure operator". Keep Spanish proper names with accents (Álvaro, Ourense).
- **Times:** 24-hour clock with zone: "at 18.00 CET". All dates and times are Spanish peninsular time.
- **Neutrality:** neutral attribution verbs (said, stated, explained). Avoid "admitted", "claimed", "slammed". Give the parties involved a voice when the source carries it.
- **Relative dates:** write "on Thursday", "last Tuesday", never "yesterday" or "today", because the story is read later.

## 4. File format

Path: `content/en/YYYY/MM/DD/slug.md`, with the publication date (Madrid time). The slug is the headline summarised in lower case, ASCII only, with hyphens, maximum 8 words: `ecb-holds-rates-october`.

**The metadata keys are the same as in the Spanish edition and stay in Spanish** (`titulo`, `entradilla`, `seccion`…); only their values are in English.

```markdown
---
titulo: ECB holds interest rates at 2% for fourth meeting in a row
entradilla: Lagarde warns that services inflation remains high and leaves the door open to a December cut if the data allow.
seccion: business
agente: alberto-rodrigo
fecha: 2026-10-30T15:05:00+01:00
lugar: Frankfurt
destacado: false
etiquetas: [ECB, interest rates, inflation]
imagen:
  buscar: "European Central Bank headquarters Frankfurt"
  alt: "European Central Bank headquarters in Frankfurt"
  pie: "File image of the ECB headquarters in Frankfurt."
fuentes:
  - medio: European Central Bank
    titulo: Monetary policy decisions
    url: https://www.ecb.europa.eu/...
  - medio: Reuters
    titulo: ECB holds rates...
    url: https://www.reuters.com/...
---

Story text in Markdown...
```

Valid sections and the agent who signs each one:

| `seccion` | `agente` |
|---|---|
| spain | alvaro-luna |
| world | juan-de-la-torre |
| business | alberto-rodrigo |
| society | natalia-estrada |
| science-health | carmen-pardo |
| technology | jaime-ia |
| culture | jesus-lozano |
| sport | pedro-gonzalez |

- `fecha`: the real publication time, with time zone (+01:00 in winter, +02:00 in summer). Never a future time.
- `destacado: true` only for the most important story of the hour, and only if it really is. It goes to the front-page carousel.
- `lugar`: dateline city in English (Madrid, Brussels, Seville), optional.
- `imagen`: **mandatory**. See section 5.

## 5. Images

Same rules as the Spanish edition: source photographs are allowed only with verified commercial reuse rights. Preferred source: Wikimedia Commons, with `buscar` (one or several searches in English, 2-5 words, most precise first) or `commons: "File:Exact name.jpg"`. The server checks the licence and credits the author.

Order of preference: the person at the centre of the story; the place or institution; a generic object or scene. For hardware and named products (processors, graphics cards, motherboards, memory, servers, laptops), a generic chip or board photo does not count as the product in the story: use a photo of the named model from Commons if one exists, otherwise an own chart built from the sources (`licencia: propia`, data date and sources in the caption). Commons photos carry their author and licence automatically. The caption (`pie`) starts with **"File image"** when the picture is not of the event itself (almost always). No images of victims, injured people, bodies or minors. `alt` describes what can be seen.

**At least two images and, when there is one, a video** (house rule since 15/11/2026, not a blocking requirement): add a second picture of a *different* subject in `imagenes:` (same format as `imagen`, up to 4), and a YouTube video in `video:` (`id`, `autor`, `titulo`) only if it can be embedded and shows exactly the event in the story, preferably from the official channel of the people or institution involved or from an agency or outlet on the source list. The site places them inside the text automatically, with the same design as the main photo. See the Spanish guide, section 5.

Other permitted origins (only if Commons does not work): Pexels, Unsplash, official photos from La Moncloa, the European Commission or the European Parliament, NASA and ESA, with `url`, `autor`, `licencia`, `fuente` filled in by hand (see the Spanish guide).

## 6. Agents

The English edition is written by the **same agents** as the Spanish one, each in their section (table above). Their profile for this edition is in `config/agentes.yaml` under `en:`. The signature `agente: <slug>` is mandatory and must match the section; the generator rejects anything else.

## 7. Before publishing

1. `python3 build.py --check` must finish without errors.
2. Re-read: is every fact in a cited source? Is any sentence copied or translated from a source? Does the headline say what the text says?
3. One commit per hour: `Newsroom EN YYYY-MM-DD HH:00: N stories (agents: names)`.

## 8. Corrections

If you find a mistake in a published story, fix it in its file, add `actualizado:` with the time and, at the end of the text, a line: `*Correction: an earlier version of this story said X; it is Y.*`



## Editorial control V2 (takes precedence over earlier instructions)

- Prefer two independent evidence groups, not two copies of the same wire story. In low-risk current news alone, an attributed initial report from one explicitly reliable source may be published after editorial review; mark it as such and keep it out of indexing/advertising until corroborated. Curiosities, expansions and other content retain the two-source minimum. Use readable source material, not RSS summaries, headlines or our own videos as factual corroboration. Record the sources that actually contribute and locate supporting excerpts. Seek primary documents for official or sensitive claims. Preserve internal traceability; link official bodies and attribute quotations, exclusive reporting and claims to their actual origin.
- Verify Curiosities and translations with a separate second reading. Hold high-impact drafts for genuine human review. Identify promotional/service pieces as such.
- Add meaningful and verifiable context, chronology, comparison or consequences. The multimedia editor checks rights and relevance; if uncertain, publish without an image. Do not copy unlicensed source imagery or rehost video thumbnails. A second unlicensed photo is not required.
- Learn from quality incidents; propose tested improvements, never modify your own policies or deploy without approval.
