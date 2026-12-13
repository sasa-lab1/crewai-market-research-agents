Below is a practical, evidence‑grounded go‑to‑market (GTM) plan for “an AI-powered meeting notes & action-item assistant” aimed at U.S. SMBs. Every major strategic choice cites the evidence set you provided (E1–E11). I assume you have a minimally viable product that does accurate transcription + summaries + action‑item extraction and can integrate with Google Calendar/task tools via OAuth (technical references: E4, E8). If you’d like, I can run the pricing-page fetch for Fathom/Avoma next (your earlier A/B offer).

Summary of the play
- Positioning focus: SMB-first, calendar-native meeting assistant that automatically turns meeting action items into calendar tasks and lightweight task entries — low-cost entry and per‑host/credit controls to constrain AI costs. This targets price-sensitive micro-SMBs and small teams that run frequent meetings and want to turn meeting outputs into tracked tasks (differentiation vs incumbents) [E4][E6][E7][E8].
- Pricing strategy: freemium → low‑cost paid tier(s), recorder/host seat model + optional per‑meeting credits to control AI compute costs (benchmarking against Otter/Fireflies/Avoma) [E5][E6][E7].
- Compliance must be built-in: conservative default consent flows and recording flags for multi‑state U.S. legal complexity [E10].
- Commercial discipline: aim for LTV:CAC ≈ 3:1 and CAC payback ~12 months when modeling pricing and acquisition spend [E9][E11].

1) Ideal Customer Profiles (ICPs)
(Each ICP tied to product features & market evidence.)

ICP 1 — “Micro Sales/Customer Success Teams” (Best initial target)
- Company size: 2–25 employees (micro-SMBs) with 1–3 recurring customer calls per day.
- Job titles: Founder/CEO, Head of Sales/CS, Account Execs.
- Pain: Losing follow-ups and context from customer calls; needing quick action‑item capture into tasks/CRM.
- Why ICP fits: Competitors call out sales/demo/customer use-cases (Fathom, Avoma) and calendar/CRM integrations drive value here [E4][E7]. Micro-SMBs are price-sensitive and will convert if per-host pricing is attractive [E6][E5].
- Primary value: automatic action‑items from meetings pushed to calendar/tasks and lightweight CRM notes.

ICP 2 — “Product & Ops Teams in Small Tech Firms”
- Company size: 5–50 employees.
- Job titles: Product Managers, Ops Leads, Engineering Managers.
- Pain: Meeting overload; need searchable summaries and cross‑meeting “ask” or search to find decisions (use-cases seen in Fathom) [E4].
- Why ICP fits: These teams want cross-call search, concise summaries and action tracking; product-market fit evidence for meeting-heavy workflows [E4]. Integration with calendar/tasks improves execution.

ICP 3 — “Service Providers / Agencies” (secondary)
- Company size: 3–50 employees (consultants, legal teams, marketing agencies)
- Job titles: Agency Owners, Engagement Managers.
- Pain: Need accurate records of client calls, clear action items assigned internally, and shareable summaries for clients.
- Why ICP fits: Agencies rely on meeting outputs and are willing to adopt simple automation to reduce admin time; care about exportable artifacts to share as evidence of delivery [E4][E7].

2) Value proposition (single-line + 2 supporting bullets)
Core value proposition
- “Automatically capture meeting decisions and turn them into tasks — so small teams spend less time writing notes and more time doing work.”
Supporting claims
- Fast, reliable transcripts + concise AI summaries that highlight decisions and action items (table-stakes feature per market incumbents) [E4][E5][E6][E7].
- Calendar-first automation: action items become calendar tasks or calendar events, reducing manual entry and improving follow‑through (built on Google Calendar APIs) [E8].

3) Messaging & Messaging Matrix
Guiding messaging principles
- Lead with tangible outcomes (minutes saved, fewer missed follow-ups).
- Highlight calendar/task automation and privacy/consent-first defaults.
- Use social proof/metrics in copy once pilot customers confirm ROI.

Messaging matrix (short versions for channels)

- ICP 1 — Micro Sales/CS Teams
  - Hero line: “Never miss a customer follow‑up — auto-extract action items and push them to your calendar.”
  - Supporting: “Reduce missed commitments, speed up follow‑ups, and spend less time on admin.”
  - CTA: “Try free — auto-create your next meeting’s tasks.”

- ICP 2 — Product & Ops Teams
  - Hero line: “Turn meeting decisions into tracked tasks across your product lifecycle.”
  - Supporting: “Search past meetings, find decisions, and keep owners accountable.”
  - CTA: “Start a free team trial.”

- ICP 3 — Service Providers / Agencies
  - Hero line: “Deliver client-ready summaries and assigned follow‑ups automatically.”
  - Supporting: “Share concise summaries and exported action lists with clients in one click.”
  - CTA: “Sign up & import your calendar.”

Evidence basis: JTBD (capture→summary→action) is consistent across competitors (Fathom/Otter/Fireflies/Avoma) so message must first prove those basics, then differentiate on calendar automation & price [E4][E5][E6][E7]. Consent/privacy messaging maps to legal complexity [E10].

4) Pricing recommendation & experiments
Benchmark inputs
- Competitor pricing ranges: Otter freemium → Pro/Business $8–$30/user/mo; Fireflies Pro ≈ $10/user/mo; Business ≈ $19/user/mo; Avoma uses recorder seats vs viewers (modular) [E5][E6][E7].

Recommended initial pricing model (designed for SMBs & to control AI costs)
- Freemium (free)
  - Limited meeting minutes per month (e.g., 2–5 hours total), limited summary features, action-item extraction with manual calendar export.
  - Purpose: drive adoption and viral sharing [E5][E6].
- Starter Paid — $6–8 per host/recorder/mo (billed annually)
  - More minutes (e.g., 10–20 hours), auto calendar task creation, basic integrations (Google Calendar, Slack).
  - Rationale: undercuts standard incumbent per-seat pricing and targets price-sensitive micro-SMBs (inference + competitor benchmarks) [E5][E6].
- Growth — $12–15 per host/recorder/mo
  - Higher limits, cross-meeting search, simple CRM sync, priority support.
- Business — $25–30 per host/recorder/mo (or custom)
  - Advanced analytics, team management, compliance exports, SSO, enterprise integrations.
- Optional: Per-meeting AI credit packs for heavy users (to protect margins) — emulate Fireflies’ credits approach [E6].

Price experiment plan (first 90–120 days)
- Run two A/B pricing pilots: Starter at $5 vs $8 and Growth at $12 vs $18 to measure conversion elasticity and ARPU (collect 200+ WTP responses if possible) [E11].
- Use freemium funnel & usage monitoring, measure conversion rates vs benchmarks from Otter/Fireflies category behavior [E5][E6].
- Track unit economics vs LTV:CAC target (aim 3:1; payback ~12 months) to choose long-term price points [E9][E11].

Evidence mapping: freemium-to-paid has precedent (Otter/Fireflies) [E5][E6]; recorder-host and viewer model inspired by Avoma [E7]; AI credit model to manage compute costs aligned with Fireflies approach [E6]; LTV/CAC targets from SaaS benchmarks [E9][E11].

5) Prioritized acquisition channels & rationale
Ranked channels (most to least priority for initial SMB traction)

1. Organic product-led growth: self-serve website + freemium funnel (primary)
   - Why: Incumbents use freemium self-serve funnels effectively for SMB conversion; low CAC and scales for SMBs [E5][E6].
   - Tactics: high-quality landing pages (benefit-led), simple onboarding with calendar OAuth and one-click meeting capture, in-app referrals.

2. Conferencing & Calendar Marketplaces (Zoom, Google Workspace Marketplace)
   - Why: Users install meeting assistants inside conferencing/calendar flows; marketplace presence increases trust and discovery. Fathom/Otter integrate with conferencing tools; Calendar API is core to action automation [E4][E8].
   - Tactics: list in Zoom & Google Workspace marketplaces, optimize listing for keywords (meeting notes, summaries, action items).

3. Content & SEO + Use-case landing pages
   - Why: SMB buyers search for “meeting notes”, “meeting summaries”, “how to track meeting action items.” Content demonstrates category knowledge and captures intent-driven traffic [E4][E5].
   - Tactics: short case studies, “how-to” posts for sales and product teams, templates (meeting agenda → action items).

4. Partnerships & integrations with task tools / lightweight CRMs (Zapier, Trello, Asana)
   - Why: Action-item automation value is realized via task/ calendar systems [E8]. Partnering with popular SMB tools accelerates value capture.
   - Tactics: build Zapier integration first, then native connectors for the top 2–3 task tools used by ICPs.

5. Paid acquisition (search and social) — measured & limited
   - Why: Useful to seed initial user volume but must be measured to keep CAC low; compare to LTV targets [E9][E11].
   - Tactics: targeted Google search ads for “meeting notes app”, Facebook/LinkedIn ads targeted to small business owners & salespeople, performance cap during early experiments.

6. Direct outreach & referral pilots with early customers
   - Why: Acquire first paying customers and get case studies; helps validate pricing and messaging.
   - Tactics: invite 20–50 early adopter SMBs through outreach, offer discounted first year in exchange for feedback/case studies.

Channel evidence alignment: freemium & marketplaces seen in competitors (Otter, Fireflies, Fathom use conferencing integrations) [E4][E5][E6]; calendar APIs critical to deliver differentiation [E8]. Keep paid spend disciplined to meet LTV:CAC targets [E9][E11].

6) 90‑day phased launch plan (detailed)
Assumptions: Product MVP feature set is ready for pilot: meeting capture, transcription, summary, action‑item extraction, Google Calendar integration + consent UX implemented (minimal legal review completed). Team: founder(s), 1 backend dev, 1 ML engineer/ops, 1 frontend engineer, 1 growth/marketing lead, part-time legal/ops, support rep.

Budget guidance (90 days): $40k–$80k total (engineering + infra + marketing). Rationale: Limited paid acquisition, marketplace fees, and initial integrations + legal/consent support. Tight control to meet LTV:CAC discipline [E9][E11]. (If you want, I can produce a line-item budget.)

Phase 0 — Week −2 to 0: Pre‑launch prep (preparatory, optional)
Goals
- Legal check on recording-consent UX and storage compliance across U.S. states [E10].
- Finalize API integrations (Google Calendar, Slack, Zapier).
Activities & deliverables
- Consent text and recording default toggles, consent logs design.
- OAuth flows & calendar task create/update tested.
- Launch landing page capture & analytics.
KPIs
- Legal sign-off on consent flows.
- End-to-end calendar automation demo working.

Phase 1 — Days 1–30: Private Pilot & Pricing Experiments
Goals
- Get 20–50 pilot users (target ICPs) with real meeting usage; validate basic metrics and initial pricing elasticity.
- Validate the calendar automation value and measure time‑saved ROI qualitatively.
Activities
- Recruit pilot customers via networks, LinkedIn outreach to ICPs, and paid ad micro-campaigns ($3–5k cap).
- Offer discounted first-year pricing in exchange for feedback and case study commitments.
- Launch two pricing A/B variants for Starter and Growth (collect WTP survey data from pilots).
- Build onboarding flows: 1-click calendar connect, guidance for multi-state consent, starter UX.
KPIs (end of 30 days)
- Pilot signups: 20–50 teams (or 50–200 individual hosts).
- Active meetings captured: 500+ meetings transcribed across pilots.
- Activation rate (connected calendar + first meeting captured): ≥40% (target early benchmark).
- Qualitative ROI: 8–12 pilot interviews / case studies.
- Pricing signals: click‑through + conversion on A/B pages to estimate price elasticity (collect 200+ WTP responses if possible) [E11].
Evidence linkage: freemium / trial & pricing pilots follow competitor playbooks and are needed due to evidence gap on SMB WTP [E5][E6][E11].

Phase 2 — Days 31–60: Public Launch & Marketplace Listings
Goals
- Public launch, open freemium sign-ups, marketplace app listings (Zoom/Google Workspace), first 200–1,000 signups.
Activities
- Publish press/launch announcement; targeted content (use-case pages); email sequences for pilots to convert.
- Submit & publish apps in Google Workspace Marketplace and Zoom Marketplace (optimize listing keywords: meeting notes, summaries, action items).
- Launch referral program (e.g., 1 month free for referrer & referee).
- Light paid acquisition campaigns focused on high-intent keywords; cap CAC spend to model LTV:CAC.
KPIs (end of 60 days)
- New signups: 200–1,000 (scale depends on paid spend).
- Free→Paid conversion rate (first pass): target 2–5% (benchmark for freemium SaaS; will optimize) [E5][E6].
- Paid customers: 20–50 paying hosts (target to validate monetization).
- CAC (early estimate): track cost per paid customer and compare to expected LTV to ensure path to 3:1 [E9][E11].
- Marketplace installs: at least 50 installs combined.
- Onboarding NPS / CSAT from first 50 users > 7/10.

Phase 3 — Days 61–90: Optimize Growth & Partnerships
Goals
- Improve conversion funnels, reduce CAC, onboard integrations & partners; collect case studies for marketing.
Activities
- Analyze funnel metrics: activation, time to first action item, retention by cohort, churn by plan.
- Improve UX to reduce friction (consent, calendar mapping, task assignment).
- Build Zapier connector and 1–2 native connectors (Asana/Trello/Slack) prioritized by pilot feedback.
- Start small channel partner outreach to a few CRM/agency partners for co-marketing.
KPIs (end of 90 days)
- MRR: target $2k–$10k depending on conversion and price points (realistic early-stage range).
- Free→Paid conversion improved by 20% over Phase 2 baseline.
- Activation (calendar connect + action item auto-created) >50% for activated users.
- CAC payback: track months; target improvement toward 12 months.
- Retention: Month‑1 retention >50% for paid customers (goal to iterate toward SaaS benchmarks).
Evidence mapping: iterative optimization and integrator partnerships follow the product-market playbook of incumbents and exploit calendar/task differentiation [E4][E5][E6][E8].

7) KPIs & targets (first 12 months topline)
- Activation rate: % of signups that connect calendar and capture first meeting — target 40–60% during pilot → 60–70% by months 6–12 [product-led assumption].
- Free→Paid conversion: 2–10% depending on tiering & pricing experiments (start target 2–5% initial) [E5][E6].
- CAC: track cost to acquire a paying host; initial target ≤ 1/3 of LTV estimate to aim for LTV:CAC ≈ 3:1 [E9][E11].
- LTV:CAC: aim 3:1 long-term; early-stage may be lower.
- Churn (paid monthly): <5–8% monthly for early SMB cohort (bench target).
- MRR growth: 10–20% month-over-month early-stage target (ambitious; adjust per real conversion).
- Customer feedback: >20 documented case studies / quotes in 12 months; at least 3 use-cases with quantified time saved.

8) Risks & mitigations (top items)
- Risk: Legal/regulatory risk (recording consent across U.S. states) [E10].
  - Mitigation: conservative default UX requiring active consent; store consent metadata per meeting; implement country/state detection and warn users; take legal review in each step.

- Risk: AI compute/storage costs squeeze margins (especially if free tiers abuse usage) [E6].
  - Mitigation: per-meeting credit model, tiered usage caps, compression/triage pipeline (lower-cost transcription for less important meetings), and usage alerts for hosts.

- Risk: Incumbent entrenchment and switching costs (Otter/Fireflies/Avoma) [E5][E6][E7].
  - Mitigation: differentiate on calendar-task automation and price for micro-SMBs; focus on integrations and distribution via marketplace listings to capture new installs rather than steal enterprise accounts.

- Risk: Insufficient WTP / ARPU among micro-SMBs (evidence gap) [E11].
  - Mitigation: run WTP surveys and A/B pricing pilots; use pilot discounts to convert early customers and capture feedback; iterate pricing quickly (first 90–120 days).

- Risk: Poor retention due to poor accuracy or UX friction.
  - Mitigation: invest in core transcription/summarization quality before scaling; fix onboarding flow (calendar connect & consent) and measure first-meeting success.

9) Operational & hiring checklist (first 6 months)
- Engineers: 1 product/backend, 1 ML/ops (improve summarization), 1 frontend for onboarding & marketplace apps.
- Growth: 1 growth/marketing lead (content, SEO, paid), part-time performance marketer.
- Support: 0.5–1 FTE for onboarding & pilot support.
- Legal/Compliance: external counsel retainer to advise on recording consent & data privacy [E10].
- Partnerships: developer resource to build marketplace connectors (Zoom/Google) and Zapier.

10) Evidence note & next steps
- Key evidence that drove choices: market growth & US TAM (E1, E3), category JTBD & incumbents (E4–E7), pricing playbooks (E5–E7), calendar API feasibility (E8), legal risk (E10), and SaaS unit economics targets (E9,E11).
- Top validation tasks to do now (priority order)
  1. Run 200+ WTP survey and two pricing A/B pilots in pilot cohort (to close evidence gap #1) [E11].
  2. Legal review for consent & storage approach for U.S. multi-state recordings (close evidence gap #4) [E10].
  3. (Optional) I can fetch current public pricing pages for Fathom and Avoma to refine competitive price benchmarks if you want (you previously offered A) — I recommend doing that before finalizing prices for Growth/Business tiers [E4][E7].

If you want, I’ll:
- Option A: fetch current pricing pages for Fathom and Avoma and return updated competitive pricing table (URLs + summary). (Closes evidence gap #2.)
- Option B: draft the pricing experiment plan (surveys, landing-page variants, sample copy, and expected statistical power) mapped to LTV:CAC targets and the 90‑day plan.

Which option should I run next?