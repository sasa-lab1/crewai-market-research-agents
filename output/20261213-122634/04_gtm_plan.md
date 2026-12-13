Below is a practical, evidence‑grounded go‑to‑market (GTM) plan for a low‑cost AI meeting assistant for U.S. SMBs that records, transcribes, summarizes meetings and pushes action items to common task tools. I cite the evidence IDs (from your supplied research) wherever the strategic choice depends on those research points. Where public benchmarks are missing (CAC, marketplace conversion), I flag assumptions and recommend experiments per the Evidence Gap (E17).

Contents
- 2–3 Ideal Customer Profiles (ICPs)
- Value proposition
- Core messaging + messaging matrix by ICP
- Prioritised channels with rationale
- 90‑day phased launch plan (Goals, Activities, KPIs per phase)
- Risks & mitigations
- Quick recommended pricing architecture (based on competitor norms)

Key research anchors used repeatedly
- Competitor feature & pricing norms: Otter, Fireflies, Fathom, Grain, Supernormal (E5, E7–E15)
- Marketplace importance (Zoom & meeting market discovery): E16
- SMB counts / TAM and segment opportunity: E1, E4
- Pricing norms for SMBs: E8, E9, E10, E14, E5
- Legal / privacy / compliance gating factors: E18, E19, E20
- Missing channel/CAC benchmarks (need experiments): E17

1) Ideal Customer Profiles (ICPs)
- ICP A — Revenue / Customer‑Facing Teams (Sales + Customer Success)
  - Description: Small businesses (5–200 employees) with outward‑facing revenue teams running frequent discovery, demo and customer success calls. Typical buyers: Sales Manager, Head of RevOps, CS Lead.
  - Why priority: High meeting cadence → high value per meeting; competitors actively target these groups (Grain, Fireflies, Fathom) indicating product‑market fit in this segment [E5][E6][E13].
  - Key needs: accurate transcripts, action items pushed into CRM/task tool, call highlights for coaching and follow-ups, low friction CRM integrations [E12][E13][E5].

- ICP B — Professional Services & Remote / Distributed Small Teams (Agencies, Consulting, Legal/Accounting firms with SMB scale)
  - Description: Small consultancies and agencies that run billable or info‑dense calls and need accurate records, time tracking, and client deliverable follow‑ups.
  - Why priority: meetings directly translate to billable work / client deliverables; productivity gains are monetizable for the buyer [E4] (meeting volume growth makes this a timely pain to solve).
  - Key needs: concise summaries for client reports, action items exported to task tools (Asana/Trello), privacy options for client confidentiality [E12][E5].

- (Optional) ICP C — Ops / Small Business Admins / Office Managers (0–25 seat companies adopting org productivity tools)
  - Description: Admin buyers who evaluate workspace tools, prioritize cost, security, and easy admin controls for small teams.
  - Why include: Many SMBs buy via an ops/admin buyer; Otter’s workspace admin features show admins are a procurement path [E7].
  - Key needs: workspace admin controls, simple user provisioning, low per‑seat price and predictable billing [E7][E8].

2) Value proposition (single-line + 2 supporting bullets)
- Single-line value prop:
  "Record, summarize and action your meetings — automatically — so revenue and service teams spend less time catching up and more time moving work forward."

- Supporting bullets (targeted):
  - For Sales/CS: "Auto‑capture call highlights and push action items to your CRM or task tool so follow-ups never slip and deals move faster" (addresses Sales/CS pain of missed follow-ups and manual summary work) [E6][E12].
  - For Professional Services: "Turn every client meeting into a concise, billable-ready summary and action list to streamline deliverables and client updates" (aligns to billable work value) [E4][E12].
  - For Admins: "Low-cost per-seat plans plus workspace admin controls and privacy options to safely adopt across your small team" (addresses procurement and security expectations) [E7][E8][E20].

3) Core messaging and messaging matrix (by ICP)
Notes: keep lead messages short, then benefit bullets and CTA.

- ICP A — Sales & Customer Success
  - Headline: "Never miss a follow-up: capture call notes & auto push action items to your CRM."
  - Benefits bullets:
    - Auto transcript + summary for every sales call (instant post-call recap) [E12].
    - Action items synced to Salesforce/HubSpot/Asana to close the loop faster (reduced manual work) [E13].
    - Team memory and clip highlights for coaching and sharing (better coaching, handoffs) [E5].
  - CTA: "Install for free on Zoom → capture your next call."

- ICP B — Professional Services & Agencies
  - Headline: "Turn client meetings into consistent deliverables — fast."
  - Benefits bullets:
    - One‑click client summaries and action lists you can email or add to your project board [E12].
    - Exportable notes for billing and client reporting (less time writing post-meeting emails) [E4].
    - Privacy options to keep client info confidential (opt‑out training / retention controls) [E5].
  - CTA: "Start a free workspace and try with one client engagement."

- ICP C — Ops / Admin Buyer (small orgs)
  - Headline: "A low‑cost meeting assistant with workspace controls for small teams."
  - Benefits bullets:
    - Per‑seat billing with admin controls and usage analytics for easy procurement [E7][E8].
    - Clear privacy & compliance commitments (data retention and consent flows) [E19][E20].
    - Simple onboarding and marketplace install (Zoom app) to reduce IT friction [E16].
  - CTA: "Create a free team workspace and invite 5 users."

Reference back to evidence:
- Messaging choices that emphasize CRM/task sync, summaries and action-items are grounded in the category parity checklist and competitor strengths/usage (E12, E13, E5).
- Privacy-forward points reference competitor practices and buyer expectations (Grain privacy claim; SOC2/BAA expectations) [E5][E20].
- Admin and workspace messaging reflect Otter workspace admin evidence [E7].

4) Prioritised channels with rationale (how you will acquire ICPs)
Channels are prioritised by expected discovery/fit and evidence:

Top priority (1–3)
1. App marketplaces: Zoom Marketplace, Microsoft Teams app store
   - Rationale: Meeting tools are discovered through marketplace installs; competitors rely on these channels (documented as high-probability discovery path) [E16]. Marketplace install lowers friction — users can add app to meetings directly.
   - Early tactic: Publish a Zoom Marketplace app (start with Zoom because it’s the most common meeting platform for SMBs), include clear screenshots, 1-click install and short onboarding flow.

2. Product‑Led Growth (PLG) via direct freemium signup + on‑app activation flows
   - Rationale: Competitors use freemium + per-seat pricing; category norms show freemium is effective to seed adoption (Otter, Fireflies, Grain, Fathom, Supernormal) [E8][E9][E5][E14][E10].
   - Early tactic: Friction‑free web sign-up with either OAuth to meeting provider (Zoom/Google), immediate recording/transcription demo (sample meeting transcript), and in‑app CTAs to connect CRM/task tools.

3. Integrations & partnerships (Slack, Asana, Salesforce, HubSpot)
   - Rationale: Syncing action items to task/CRM is core value; integrations act as product hooks for buyers [E12][E13]. Integrations also increase retention via data in external systems.
   - Early tactic: Prioritize 1–2 integrations for launch (Asana + HubSpot or Slack + Salesforce depending on engineering capacity). Provide pre-built templates (e.g., "Create Asana task from action item").

Secondary priority (4–6)
4. Content & SEO (targeted landing pages + blog)
   - Rationale: Buyers search for meeting productivity, meeting summaries, meeting action items; strong content supports PLG funnel and reduces CAC over time (category uses content/SEO) [E5].
   - Tactic: Launch key landing pages addressing each ICP (Sales, Agencies, Admins) and SEO articles (e.g., "How to stop losing follow-ups from discovery calls").

5. Targeted paid (LinkedIn Ads / Google Search)
   - Rationale: Useful for reaching Sales Managers/CS leads; but CAC unknown (E17) — run small experiments to measure CAC before scaling.
   - Tactic: Narrow LinkedIn campaigns targeted to job titles (Sales Manager, CS Lead), A/B creative emphasizing CRM sync and time saved.

6. Referral / Partner Resellers & MSPs
   - Rationale: Admin buyers often get tools from MSPs/resellers; partners help reach SMBs at scale (inference based on SMB procurement patterns and competitor partner routes) [E7][E11] (inference).
   - Tactic: Offer partner referral credits and a white‑label/agency plan.

Channel sequencing rationale (evidence-backed)
- Start with marketplace + PLG + 1–2 integrations because marketplaces are a documented discovery path and PLG is the prevailing monetization pattern in the category (E16, E8/E9/E5). Test paid and partnership channels after measuring CAC (E17).

5) Quick recommended pricing architecture (benchmarked to competitors)
- Freemium (free forever) — limited transcripts per month or limited meeting length and core summary features (mirrors competitors' free models) [E9][E14][E5].
- Starter per‑seat tier: $8–$12 / user / month (annual) — includes unlimited transcripts up to a reasonable cap, summaries, action-item extraction, Slack/Asana sync (aligns to low end of category norms) [E8][E9].
- Business per‑seat tier: $15–$25 / user / month (annual) — adds CRM sync (Salesforce/HubSpot), workspace admin, retention controls, advanced analytics (aligns to mid‑market pricing seen) [E5][E14].
- Optional credits/usage addon for heavy but irregular usage (experiment as per Supernormal model) [E10].
- Enterprise / Org plans: custom pricing for >25 seats and SOC2/BAA options (if targeting regulated SMBs) [E20].
Evidence: pricing bands reflect competitor norms across Otter ($8–$20), Fireflies, Grain, Fathom etc. [E8][E9][E5][E14][E10].

6) 90‑day phased launch plan (3 phases: Setup 0–30d, Launch 31–60d, Validate & Optimize 61–90d)
Assumptions to call out up front
- We lack reliable public CAC and marketplace conversion benchmarks (E17). Therefore the plan emphasizes rapid, instrumented experiments to measure CAC, activation, and conversion and to validate value for ICPs.
- Initial KPI targets use conservative, test‑oriented goals (not scale assumptions); conversion percentages are assumptions to be validated.

Phase 0 — Pre‑launch / Setup (Day 0–30)
Goal
- Product parity + initial differentiators ready for beta users; marketplace onboarding completed; first integrations implemented; legal/privacy foundations in place.

Primary activities
- Product:
  - Complete core features: recording/transcription, summary generation, action item extraction, export to at least 2 task/CRM endpoints (pick Asana + HubSpot or Slack + Salesforce based on dev resources) [E12][E13].
  - Implement workspace admin basics (user invites, team billing) — evidence shows admins as buyer path [E7].
  - Implement simple privacy controls and clear consent UX per state recording consent rules (add meeting consent flow) and data retention options (E18, E19).
  - Add a short "privacy" doc on product page (privacy‑forward differentiation) referencing "we don't train models with your data" option for customers who need it (Grain uses this messaging) [E5].

- Security & compliance:
  - Publish a security page with SOC2 road‑map and BAA option note if planning to support regulated customers later [E20].
  - Ensure secure data handling and encryption at rest/in transit (baseline requirements).

- Marketplace & integrations:
  - Build & submit Zoom Marketplace app and basic Teams app listing (start with Zoom) — marketplace discovery is critical [E16].
  - Finish first two integrations (task + CRM) and test end‑to‑end flows.

- Marketing & website:
  - Build ICP‑specific landing pages (Sales, Agencies, Admins), sign-up funnel, and analytics instrumentation (events for installs, activation, connect CRM, create action item, weekly active).
  - Prepare initial content: 3 blog posts / landing pages targeting ICP pain keywords (e.g., "post sales call summary", "how to never lose follow‑ups").

- Beta outreach:
  - Recruit 25–50 beta customers from target ICPs using personal networks, targeted outreach and early access signup on site.

KPIs (end of Day 30)
- Product: Core features implemented and tested (yes/no).
- Marketplace: Zoom app submitted and approved (target submission ≤ day 21).
- Beta users: 25–50 active beta workspaces signed up and completed at least 1 meeting test.
- Activation metric instrumented (track: installs → first recording → first summary → connect integration).
- Legal/security: Privacy/consent flow live and security page published.

Phase 1 — Launch & Early Growth (Day 31–60)
Goal
- Acquire first 1,000 free users and validate activation funnel + two paid customers; measure CAC by channel with small paid spend; test messaging per ICP.

Primary activities
- Go live:
  - Activate Zoom Marketplace listing and publish Teams app (if approved).
  - Open freemium signups on web.

- Acquisition experiments (small, instrumented spend):
  - Marketplace discoverability optimization: complete listing assets, badges, 1–2 marketplace promos if available [E16].
  - Paid test: run a small LinkedIn audience test to Sales Managers & CS Leads ($5–10k/month equivalent prorated small test) and a small Google Search test for "meeting notes app" keywords. Measure install CAC and conversion.
  - Content/SEO: publish the 3 blog posts; start internal link building and community outreach (Sales/CS Slack/Reddit).
  - Email outreach: send targeted invites to beta participants to upgrade; encourage referrals.

- Product & retention:
  - Instrument retention: measure Weekly Active Users (WAU), session length, average meetings recorded per user.
  - Release 1 UX improvement from beta feedback (e.g., simpler CRM connect flow, onboarding checklist).

- Sales/partnerships:
  - Outreach to 10 small‑agency partners/MSPs to test channel resell/referral.

KPIs (end of Day 60)
- Acquisition:
  - Free signups: 1,000 cumulative (assumption-based; adjust if marketplace traction is lower/higher).
  - Activation: 40% first‑meeting activation rate (metric = % who record & receive first summary within 7 days of signup). Note: activation goal is an initial hypothesis to validate.
- Conversion:
  - Paid conversion rate: 1–3% of active users (pilot target to validate willingness to pay; label as hypothesis to test given E17 lack of public benchmarks).
  - Number of paid customers: ≥2 paying customers (validate billing flow and payment friction).
- CAC experiments:
  - Measure CAC per channel for marketplace, LinkedIn, SEO; aim to measure within ±30% reliability.
- Retention:
  - WAU / MAU ratio: >20% (initial benchmark to indicate core utility).
- Product:
  - CRM + task sync flows used by at least 50 unique users.

Phase 2 — Validate & Optimize (Day 61–90)
Goal
- Optimize channels vs CAC, lift paid conversion, and prepare scale playbook. Prepare SOC2 readiness plan if targeting regulated segments.

Primary activities
- Channel optimization:
  - Double down on top 2 channels by lowest CAC (likely marketplace + one paid channel or SEO).
  - Expand paid creatives based on A/B results; test landing page copy for ICP messaging variants.

- Pricing & packaging:
  - Run A/B pricing test on Starter tier (e.g., $8 vs $12) to measure price elasticity and conversion lift.
  - Test credit‑based addon (small experiment) for irregular heavy users (Supernormal‑style) [E10].

- Product improvements & integrations:
  - Release one additional integration (e.g., Salesforce or Asana depending on early traction).
  - Implement workspace billing & team upgrade flows to reduce friction from freemium → paid.

- Security & compliance:
  - If a notable portion of trials are from regulated sectors (health/legal), begin SOC2 Type I planning and BAA process (documented offering) — competitors signal SOC2/BAA as buyers expect it [E20].
  - Refine consent flows and privacy documentation based on legal counsel re: state recording laws (E18, E19).

- Partnerships & case studies:
  - Convert 2 successful beta customers into case studies (provide discounted first 6 months in exchange). Publish testimonials targeted to ICPs (Sales-case study, Agency-case study) [E5].

KPIs (end of Day 90)
- Acquisition:
  - Free signups: 3,000 cumulative (assumption; meant to be validated against actual marketplace conversion — adjust per measured CAC).
  - Activation rate: maintain or improve activation to 45% (improvement target).
- Revenue / Conversion:
  - Paid customers: ≥10 paying customers (target to have initial revenue signal).
  - Average Revenue Per Paying Customer (ARPC): track monthly revenue per paid account.
  - Paid conversion (from active users): 2–4% (hypothesis to validate).
- CAC & unit economics:
  - Measured CAC per channel with statistically useful sample (target p < 0.1 significance for best channel).
  - LTV:CAC rough projection (note: LTV requires churn & ARPC that will start to form by Day 90).
- Retention:
  - 30‑day retention for activated users: aim >35% (early indicator of product-market fit).
- Product:
  - Integrations: have 3+ integrations live and used.
  - Case studies: 2 published with clear ICP outcomes.

Notes re numbers: signup/conversion numeric goals are hypothesis-driven and must be treated as experiments to validate real CAC and LTV. The plan emphasizes measuring CAC by channel and conversion rates given the documented evidence gap for CAC in this category (E17).

7) KPIs to monitor (ongoing)
- Acquisition funnel: Installs / Signups / Activated users (first summary) / Weekly Active Users / Paid conversions
- Activation rate = % of signups who record and get a first summary within 7 days
- Paid conversion % among activated users
- CAC per channel (marketplace, SEO, LinkedIn, referral)
- ARPU / ARPC, MRR
- Churn (monthly for paid customers)
- WAU/MAU, Retention at 7/30/90 days
- SOC2/BAA readiness milestones (if pursuing regulated buyers)
- Legal/compliance incidents and consent error rate (meetings blocked for consent reasons)

8) Risks & Mitigations (evidence cited)
- Risk: Legal / state consent rules reduce usable TAM or create negative legal exposure when recording meetings.
  - Evidence: state call‑recording laws vary (E18) and California privacy (E19).
  - Mitigations:
    - Implement explicit consent flows in‑app and enforce meeting‑level consent policies (prompt users to get consent) [E18].
    - Provide clear privacy and data retention settings and a DSR (data subject request) flow per CPRA/CCPA [E19].
    - Clearly document use cases where recording is not recommended and default to local/opt‑in recordings.

- Risk: Security/compliance expectations block regulated SMBs (health, legal).
  - Evidence: competitors advertise SOC 2 / BAA options and buyers expect them (E20).
  - Mitigations:
    - Publish security posture and roadmap (SOC2 Type I/II planned), prepare SOC2 audit and BAA workflow if targeting regulated segments [E20].
    - Offer privacy‑first settings (e.g., do-not-train option) as a differentiator while SOC2 is in progress (Grain’s approach) [E5].

- Risk: Strong incumbent competition & freemium user inertia (conversion difficult).
  - Evidence: established category players with freemium models compressing price expectations (E11, E9, E8).
  - Mitigations:
    - Focus on narrow ICPs where value is obvious (Sales/CS + Agencies) and emphasize CRM/task sync and outcome metrics (faster follow-ups, billable time saved) — competitors already target these segments so position must be tight [E5][E6].
    - Use marketplace and integrations as on‑ramp; convert by surfacing ROI (e.g., follow‑up completion rate improvement) in product and case studies.

- Risk: Unknown CAC & channel performance (E17).
  - Evidence: lack of public CAC benchmarks for meeting-assistant products (E17).
  - Mitigations:
    - Run tightly instrumented, small experiments across marketplace, SEO, LinkedIn and referral channels; measure CAC and scale channels with favorable unit economics.
    - Use community/organic channels to offset paid CAC while testing.

9) Evidence‑linked rationale for major GTM choices
- Marketplace + PLG emphasis because Zoom/meeting marketplaces are proven discovery paths for meeting tools (E16) and competitors use freemium/PLG patterns (E8, E9, E14, E5).
- Prioritize Sales/CS and Agencies because meeting volume growth and competitor testimonials show these segments have the clearest value and willingness to adopt meeting assistants (E4, E5, E6).
- Pricing bands ($8–$25) follow category norms across Otter, Fireflies, Grain, Fathom and Supernormal models (E8, E9, E5, E14, E10).
- Privacy + workspace admin are differentiators + procurement enablers for SMBs; backed by competitor practices and admin buyer evidence (Grain privacy claims; Otter workspace admin) [E5][E7].
- Security signaling (SOC2/BAA) is necessary if you want regulated SMBs; evidence shows competitors advertise these, raising buyer expectations [E20].
- Because channel CAC & conversion benchmarks are absent publicly, the plan explicitly prioritizes rapid measurement experiments and conservative early targets (E17).

10) Suggested next steps (immediate and evidence‑closing)
- Immediate (first 7 days): finalize MVP parity features and Zoom Marketplace app submission; prepare landing pages and privacy/security pages (consent flows). These are high‑impact, low time-to-value actions (marketplace & PLG) [E16][E7].
- Run 3 channel experiments simultaneously (marketplace, SEO content, and small LinkedIn spend) and instrument CAC by channel; use results to choose the scaling channel (mitigates E17 gap).
- Close evidence gaps: fetch Avoma pricing/security pages and any other competitor public pages missing in the evidence set (you offered me this earlier). That will sharpen competitor pricing comparisons (E11).
- If adoption from regulated sectors appears promising, immediately start SOC2 Type I prep so you can credibly market SOC2/BAA within 6–9 months (E20).

Appendix — Short checklist for Day 0 product readiness (must‑have)
- Consent flow for meeting recording (legal protection) [E18]
- Clear privacy policy + data retention controls + DSR mechanism per CPRA/CCPA [E19]
- Zoom Marketplace app + short install/onboard experience [E16]
- Integrations: at least 2 task/CRM endpoints live [E12][E13]
- Metrics instrumentation for install → activation → first summary → connect integration → paid conversion (to measure CAC & funnel) [E17]

If you want I can:
- Build an acquisition funnel model with assumptions flagged and suggested initial CAC targets and LTV scenarios (recommended next step given E17) — that would produce specific CAC thresholds for scaling.
- Or fetch and consolidate missing competitor pricing/security pages (Avoma, others) to finalize the pricing and differentiation table.

Which of those next steps should I run for you first?