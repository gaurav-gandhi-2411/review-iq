# S39 research sprint: which features would brands use and pay for

Done in S40 (2026-12-26); it was queued on 2026-12-19 and had not been started. Read-only, no spend.
VERIFIED = read on the named page (by a page-reading agent, quotes verbatim) or measured here. SNIPPET = seen only in a search
summary. BELIEVED = inference.

## Bottom line

1. **No merchant complaint we could count asks for review analysis.** Of 118 App Store reviews of review, support and
   returns apps (108 of them 1-2 stars), 0 ask for insight and 0 ask for defect or quality signals. They complain about price, broken setup and slow support.
2. **Defect early warning already has several small apps and no visible traction**: 0 and 2 reviews for the two still listed, and two
   more are no longer available.
3. **Two of the three candidate features hit a hard limit.** ChatGPT's product feed takes only a review count and a star average, not
   review content. An AI claim audit collides with OpenAI's and Google's terms.
4. The best-supported need is narrow and comes from earlier Reddit work (`n5-research-gaps.md`): sellers who are tired of reading reviews
   by hand, cannot separate product problems from delivery noise, and may find out late (our reading; no quote shows it). That is a handful of people, not a market.

## 1. Unmet needs

### Method and limits

- Shopify's terms forbid reaching its services by "robot, spider, scraper, or other automated means", while the App Store's robots.txt
  allows user-directed AI fetches. So no script collected reviews. A page-reading tool opened 13 fixed pages once each (first page only).
  About 20 single page checks were made with curl before the terms were read; those stopped once they were.
- G2 pages were not opened (its robots rules restrict AI crawlers) and Reddit was not opened (robots.txt disallows everything).
- Sample: up to 10 newest-or-default reviews per page, n = 118. Yotpo's page returned 404. One rater. **Bias:** people review an app for
  what it does, so a missing "insight" feature is less likely to be mentioned. Zero is weak evidence of no demand, not proof.

### Counts by theme (VERIFIED)

| App (stars read) | n | Price | Support | Setup, bugs | Import, lock-in | Request emails | AI answers wrong | Moderation | AI-shopping visibility | Other | **Insight or defects** |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Judge.me (1-2) | 20 | 3 | 1 | 6 | 3 | 3 | 0 | 2 | 0 | 2 | **0** |
| Loox (1-2) | 20 | 13 | 2 | 2 | 0 | 1 | 0 | 0 | 0 | 2 | **0** |
| Okendo (1) | 10 | 4 | 3 | 1 | 1 | 1 | 0 | 0 | 0 | 0 | **0** |
| Klaviyo Reviews (1) | 8 | 1 | 1 | 4 | 0 | 1 | 0 | 0 | 0 | 1 | **0** |
| Gorgias (1-2) | 20 | 6 | 5 | 4 | 1 | 0 | 2 | 0 | 0 | 2 | **0** |
| Tidio (1) | 10 | 2 | 2 | 3 | 1 | 0 | 1 | 0 | 0 | 1 | **0** |
| Loop Returns (1) | 10 | 2 | 5 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | **0** |
| Return Prime (1) | 10 | 1 | 3 | 3 | 0 | 1 | 0 | 0 | 0 | 2 | **0** |
| Shopify Knowledge Base (all) | 10 | 0 | 0 | 1 | 1 | 0 | 3 | 0 | 2 | 3 | **0** |
| **Total** | **118** | **32** | **22** | **27** | **7** | **7** | **6** | **2** | **2** | **13** | **0** |

"Other" includes one site-speed complaint. A Loox reviewer who "expected more visibility and control" meant review requests, not analysis.

### Short quotes (all from the `/reviews` page of the named app on apps.shopify.com)

- Price: "Charged $399.99 on a $49.99 plan — and support couldn't explain why." ([Loox](https://apps.shopify.com/loox/reviews?ratings%5B%5D=1), 2026-08-18)
- Lock-in: "import verified reviews collected on other platforms into Judge.me, they will be marked as "unverified."" ([Judge.me](https://apps.shopify.com/judgeme/reviews?ratings%5B%5D=1), 2026-11-27)
- AI answers: "Tidio provided incorrect information, and we didn't discover the mistake until the customer called" ([Tidio](https://apps.shopify.com/tidio-chat/reviews?ratings%5B%5D=1), 2026-10-31)
- AI answers: "There's no control over AI hallucination, and the tool sometimes invents answers." ([Knowledge Base](https://apps.shopify.com/shopify-knowledge-base/reviews), 2026-07-30)
- India: "even after disabling their email service, we are being charges continuously." ([Loox](https://apps.shopify.com/loox/reviews?ratings%5B%5D=2), 2026-01-05)

### Other sources

- **AI shopping visibility.** The two Shopify Community threads read were started by tool vendors. No merchant in them reports a lost sale;
  one author writes "It is not evidence that anyone is losing money"
  ([thread](https://community.shopify.com/t/i-audited-109-shopify-catalogs-94-dont-state-their-return-policy-on-the-product-page-and-thats-the-gap-ai-assistants-fill-by-guessing/661328)). VERIFIED.
- **AI-visibility tools on G2** (SNIPPET only): complaints about Profound concern price, a steep learning curve and doubtful accuracy.
  Peec AI has too few reviews to read.
- **Indian D2C** (SNIPPET, vendor blogs): the loud returns problem is cash-on-delivery refusals (Base: 25-40 percent in smaller cities,
  Rs 80-150 per return shipment). That is a delivery and payment problem. No founder was found tying returns to product defects.
- **Earlier repo evidence** (`n5-research-gaps.md`, 1,512 Reddit posts, October): "tiered of reading reviews manually" (India, Amazon/Flipkart
  seller); "90% of them are about 'late delivery'... Actual product feedback kaise filter karu?" (India, snack brand); "I am looking for a
  solution for tracking all of my new reviews" (1,700+ SKUs); "the reviews have been up for days".

## 2. Competitive map

Prices VERIFIED on the vendor's own listing or page on 2026-12-26 (USD converted from the INR shown) unless marked.

| Product | Reviews | AI visibility | Defect or quality detection | Price per month | Indian D2C |
|---|---|---|---|---|---|
| Judge.me | Collects, displays | not found | not found | page blocked (403) | Most common on Indian D2C stores (`shopify-icp-evidence.md`) |
| Yotpo | Collects; "AI Insights" on Premium only | Discover: custom quote (listing shows $277, SNIPPET) | topic filters, Premium | $89, $169, then quote | some |
| Okendo | Collects; AI summaries and keywords | not found | "Advanced Reporting" at about $300 | free to about $300 | not found |
| Gorgias | no | no | not found; tracks resolution, CSAT, revenue | about $10 to $902 | not found |
| Return Prime | no | no | "Category Level Insights" at about $80 | free to about $150 | yes, "Based in India" |
| ReturnIQ | no | no | product return analytics, weekly email | free to about $149 | not found; **0 reviews** since June 2026 |
| ReturnGuardian | no | no | audits product pages for return risk | free to about $49 | not found; **2 reviews** since May 2026 |
| Product Pulse | yes, with returns (SNIPPET) | no | the closest match to our idea | **no longer on the App Store** | - |
| ReasonWhy | no | no | return reasons (SNIPPET) | **no longer on the App Store** | - |
| Profound, Peec AI | no | yes | no | Peec from $95 (SNIPPET) | not found |
| Pasting reviews into ChatGPT or Claude | yes | - | if asked | near zero | yes; recommended to an Indian seller on Reddit |

"Not found" means not on the pages read. Reading (BELIEVED): defect detection is easy to launch and hard to sell on its own.

## 3. Feasibility of the candidates

### (a) Review-verified product facts for AI shopping assistants: possible, but only through the product description

- OpenAI's product feed accepts `review_count` and `star_rating`. "Raw review entries and question-and-answer lists are not part of this
  discovery contract" ([spec](https://developers.openai.com/commerce/specs/file-upload/products.md)). VERIFIED.
- Shopify lists title, description, images, type, vendor, tags, barcode and variants as what AI channels consider; reviews are not on the
  list ([help](https://help.shopify.com/en/manual/shopify-catalog/optimizing-products)). A merchant can map title or description to a metafield
  ([mapping](https://help.shopify.com/en/manual/shopify-catalog/mapping)). VERIFIED.
- Shopify's Knowledge Base holds store facts, not product facts, up to 1,000, and is moving into the admin (the app ends 2027-01-15). No way for an
  app to write facts was found. Google limits pros-and-cons markup to editorial review pages, not merchant pages. VERIFIED.
- So the only route is suggesting description text the merchant approves. Whether an assistant then changes its answer is unknown.
- **Free test:** on a development store, add one unusual review-backed fact to 5 of 10 product descriptions and ask by hand before and after.
  A development store may not qualify for Catalog (BELIEVED).
- Gemini's shopping feed was not checked.

### (b) AI claim audit: blocked by terms

- OpenAI forbids users to "Automatically or programmatically extract data or Output" ([terms](https://openai.com/policies/row-terms-of-use/)). VERIFIED.
- Gemini's terms bar analysing or caching search-grounded results, and grounding on Gemini 3 and newer is not in the free tier. VERIFIED.
- **Free test:** only by hand, about 20 questions typed by a person. That is a consulting service, not a product.

### (c) Gap-filling review requests: possible inside Judge.me, with little room for us

- Judge.me already offers custom questions, on its paid Awesome plan, assigned to all products or by product tag, with export
  ([help](https://judge.me/help/en/articles/8420790-customizing-questions-with-custom-forms)). VERIFIED.
- Its API can send a manual review request and accepts answers when creating a review. Reading answers back through the API was not found.
  Reviews created by API "cannot be marked as verified", so we could not run our own request flow without losing the badge. VERIFIED.
- **Free test:** when the test store exists, add one custom question and check whether `GET /reviews` returns the answer.

### (d) Daily core: problem list and defect early warning

- Reviews alone are feasible today: CSV upload, the classifier and a spike detector all exist. Returns and tickets need Shopify and
  help-desk connectors that do not exist, plus app registration.
- **Real test data exists (new, VERIFIED).** Amazon Fine Food Reviews (CC0, already used here) has 393,892 unique reviews with dates and
  product ids, 1999 to 2012. A plain star-rating rule finds about 60 products (60 or 64, depending on how the window is anchored) with a 30-day burst of 1-2 star reviews at 5 or more times their own
  normal rate. Two match recipe changes customers describe (Canidae dog food, August 2008; a protein cereal, August 2012). One follows an arsenic
  news story about baby formula (February 2012), and one mentions the Diamond pet food recall (April 2012, reviews not read in full).
- **What it does not show:** that we would be early. Dog-jerky illness complaints rose from 2 of 20 reviews to 17 of 32 only in the quarter
  the FDA warned (November 2011). A second count with a wider filter agrees: 3 of 25 before the 18 November warning, 19 of 35 after.

## 4. Ranked opportunities

| Rank | Opportunity | Demand evidence | Uses our measured edge | Overlap | Kill if |
|---|---|---|---|---|---|
| 1 | Daily problem list, with a repeat-problem alert per product, from reviews | Weak: a handful of first-person quotes; 0 of 118 app reviews | Directly: finds complaints, including inside 4-5 star reviews | Small apps without traction; ChatGPT paste | Fewer than 2 of 5 brands will share an export |
| 2 | Gap-filling review requests | None found | Indirectly: finds what reviews do not answer | Judge.me custom questions | Answers cannot be read by API |
| 3 | Review-verified product facts | None from merchants; vendors only | Partly: needs fact extraction, which is not measured | Shopify Catalog, Yotpo Discover | The 10-product test shows no change |
| 4 | Defect warning across reviews, returns and tickets | None found | Partly | Return Prime, ReturnIQ | Rank 1 fails |
| 5 | AI claim audit | None found | No | Profound, Peec, Yotpo Discover | Already killed by terms |

Who pays: ranks 1 to 4, a brand with more than 1,000 reviews a month, because our free plan covers the first 1,000. Effort and design for rank 1: `docs/plans/s40-product-proposal.md`.
