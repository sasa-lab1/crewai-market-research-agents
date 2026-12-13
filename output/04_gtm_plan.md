# GTM Plan — AI Meeting Notes & Action‑Item Assistant for US SMBs

Target product: an AI assistant that records/imports meetings, produces accurate transcripts, short & long summaries, extracts action items (with assignees & due dates), diarizes speakers, and sends tasks into Slack/Asana/Notion — with strong privacy/consent flows and SOC2 roadmap.

All strategic choices below cite the Research Agent evidence that guided them (evidence IDs).

---

## 1) Ideal Customer Profiles (ICPs) — 2–3 prioritized

1. ICP A — SMB Sales & Customer Success Teams (SMBs with 5–50 employees)
   - Who: Heads of Sales, Account Executives, Customer Success managers in small B2B product or services companies.
   - Pain: missed follow‑ups, duplicated work, long time to write call notes, lower win rates from missed commitments. (Evidence: recommended buyer personas and pain validation — E3)
   - Why target: Frequent, structured meetings (demos, handoffs, renewal calls) where action items directly influence revenue; high ROI from time saved + improved follow‑through. (Inference grounded in E3 + feature checklist E5)

2. ICP B — Operations / Office Managers & Small Team Leads (SMBs with 5–50 employees; marketing/creative agencies, consultancies)
   - Who: Ops managers, founders of small agencies, project leads who coordinate across teams.
   - Pain: lost context across meetings, no central searchable record, manual note consolidation, low task completion traceability. (E3)
   - Why target: These users control tool adoption and workflows (Slack, Asana, Google Calendar) and can deploy org‑wide improvements quickly; integrations are high value. (E9, E12)

3. ICP C (Optional / Phase 2) — Regulated SMB Vertical Champions (health clinics, legal practices; 5–50 employees)
   - Who: Practice managers or small‑firm partners.
   - Pain: same meeting friction + compliance concerns about how recordings and transcripts are stored. (E10)
   - Why prioritized later: value high but requires SOC2/HIPAA readiness and specific consent/legal controls before full pursuit. (E10)

Evidence mapping: persona recommendation and interview need = E3; core feature expectations = E5; channel/partner suitability for SMBs = E9, E12; compliance caveats = E10.

Recommended next steps (immediate research actions):
- Run 10–15 structured interviews across ICP A & B to validate willingness‑to‑pay and preferred integrations (per E3).  
- For ICP C, validate vertical requirements and HIPAA appetite before committing (E10).

---

## 2) Value Proposition (single‑line + 2 supporting bullets)

Core value proposition
- "Turn every meeting into clear decisions and tracked work — automatic transcripts, concise summaries, and action items that assign and follow up so your team spends less time writing notes and more time executing."

Supporting value claims
- Save time: automated summaries + transcripts reduce manual note burden and reclaim hours/week per user (message hypothesis to test) (E5, E7).  
- Increase accountability: extracted action items assign to people & sync to Slack/Asana/Notion so tasks are visible and completed (E5, E9).

Evidence: pain & message testing suggestions = E3, E7; feature checklist and integrations = E5, E9.

---

## 3) Core Messaging and Messaging Matrix by ICP

Key message pillars (to A/B test):  
- Productivity claim: "Save X hours/week on meeting follow‑up" (test X via interviews & pilots) — recommended by E7.  
- Accountability claim: "Never lose another action item — auto‑assign, sync & remind." (E5, E9)  
- Trust/compliance claim: "Privacy focused — encrypted storage, consent flows, SOC2 roadmap" (E10).  
- Ease of use claim: "One‑click setup with Calendar + Zoom; tasks appear where your team works." (E9)

Messaging matrix (ICP → top 3 messages, proof points, CTA)

- ICP A — Sales & Customer Success
  - Top messages: (1) "Never miss a customer commitment", (2) "Short summaries for quick prep before next call", (3) "Automated task sync to Slack/CRM".
  - Proof points to use: demo of action item creation → CRM/Slack, sample time‑saved calc, customer quote from pilot. (E5, E7)
  - CTA: Try a demo on this meeting; 14‑day freemium with X free minutes (pricing experiment per E6).

- ICP B — Ops / Small Team Leads
  - Top messages: (1) "Central searchable meeting history", (2) "Reduce admin time across teams", (3) "Integrates with Asana/Notion/Slack for follow‑through".
  - Proof points: integration screenshots, short case study of a 10‑person agency, walkthrough of onboarding. (E9, E3)
  - CTA: Sign up + connect Calendar/Slack to archive last 30 days of meetings for free (freemium test per E6).

- ICP C — Regulated SMBs (Phase 2)
  - Top messages: (1) "Secure transcripts with consent & retention controls", (2) "HIPAA‑aware workflows and SOC2 roadmap", (3) "Private by default; customer control of recording retention".
  - Proof points: SOC2 roadmap, legal counsel guidance, data retention UI. (E10)
  - CTA: Request a compliance datasheet + pilot via invite (controlled onboarding pending compliance readiness).

Evidence mapping: message tests recommended = E7; features & integrations = E5/E9; compliance messaging = E10; freemium & pricing experiments = E6.

---

## 4) Prioritised Channels (with rationale & evidence)

1. Marketplace integrations (Priority 1)
   - Targets: Zoom App Marketplace, Microsoft AppSource, Slack Directory.
   - Why: Marketplaces provide in‑product discovery and lower friction to install for SMBs; evidence recommends marketplace & partner channels for distribution (E12). Also prioritise calendar + conferencing integrations early (E9).
   - Tactical: certify as a Zoom app + Slack app in Phase 2 of product build; create optimized marketplace listings with screenshots & trial CTA.

2. Product‑Led Direct Website + SEO + Content (Priority 1)
   - Why: SMB buyers research and search for productivity solutions; content and landing pages enable organic acquisition and conversion experiments (E7). Landing experiments are recommended to test messaging (E7).
   - Tactical: two landing pages to A/B test “save X hours/week” vs “ensure accountability” (E7), technical SEO for meeting productivity queries.

3. Integrations & Partners (Priority 2)
   - Targets: Slack, Asana, Notion, Zapier; MSP/VAR reseller partnerships for SMB channels.
   - Why: Integrations deliver tangible value to ICPs and allow partner co‑marketing/reseller distribution to SMBs (E9, E12).
   - Tactical: build deep Slack/Asana/Notion connectors; approach 3 MSPs for pilot reselling arrangements (E12).

4. Paid Search & Narrow Social Ads (Priority 2–3)
   - Targets: Google Search (keywords around meeting notes, meeting summaries), LinkedIn ads targeted by SMB company size and titles (heads of sales, ops).
   - Why: Paid channels accelerate trial acquisition while organic ramps; but channel economics/CAC unknown — audit suggested before scale (E8, E11).
   - Tactical: small budget experiments to measure CAC and conversion, feed results into CAC/LTV modeling.

5. Product‑Led Viral and Referral (Priority 3)
   - Why: Freemium + shareable meeting summaries (or invite flows) can drive organic referrals; E6 suggests freemium is a common model and recommended to test (E6).
   - Tactical: implement "share meeting summary" link and referral credit.

6. Community & Content Partnerships (Priority 3)
   - Targets: SMB communities (Indie Hackers, local chambers, Agency forums), podcasts for founders/ops.
   - Why: low‑cost channels for early adopters and beta testers; supports qualitative research (E3/E7).

Channel evidence: marketplaces & partner channel recommended (E12, E9); landing page/messages to test (E7); pricing/freemium models (E6); CAC uncertainty & need for channel audit (E8, E11).

---

## 5) 90‑Day Phased Launch Plan (Goals, Activities, KPIs per phase)

High‑level sequencing:
- Phase 0 (pre‑Day 0): immediate research actions (week −1 to 0) — capture competitor pricing, set up interview schedule (from Research Agent immediate steps: E4, E6, E3).
- Phase 1 (Days 0–30): Discover & Validate — research, messaging experiments, and simple landing page funnels.
- Phase 2 (Days 31–60): Build MVP integrations & compliance basics — internal beta with ICPs; marketplace prep.
- Phase 3 (Days 61–90): Launch Beta & Acquire — open beta, paid experiments, partner outreach.

Phase 1 — Discover & Validate (Days 0–30)
- Goal: Validate demand and messaging for ICP A & B; collect competitor & pricing intelligence.
- Activities:
  - Run 10–15 structured customer interviews across ICP A & B to validate pain, WTP, and X hours/week claims (E3).
  - Build two landing pages (A/B messaging: “save X hours/week” vs “ensure accountability”) and run lightweight paid search / LinkedIn tests ($2–3k budget) to measure CTR → signup (E7, E8).
  - Competitive audit: capture features & pricing for 8–10 direct competitors (Otter, Fireflies, Fathom, Grain, Avoma, Sembly, MeetGeek, Airgram, Hugo) per checklist (E4, E5, E6).
  - Technical scoping: confirm API docs and marketplace certification requirements (Zoom, Slack, Microsoft) to estimate engineering effort (E9, E12).
  - Compliance quick‑scan: consult counsel to define required consent flows and SOC2/HIPAA path for ICP C (E10).
- KPIs (Phase 1):
  - Interviews completed: 10–15 (target) (E3).
  - Landing page conversion rate (visitor → trial interest): benchmark target 3–6% for ad tests (initial experiment; channel audit recommended E8).
  - Cost per lead (CPL) from paid tests: measure (no target until CAC audit complete — E8/E11).
  - Competitor pricing & feature matrix completed for top 10 competitors (E4, E5, E6).
  - Technical requirements doc (integrations + marketplace certs) completed (E9, E12).

Phase 2 — Build MVP & Private Beta (Days 31–60)
- Goal: Deliver a usable MVP with high‑value integrations and onboard 20–50 pilot users from ICP A & B.
- Activities:
  - Engineering: implement reliable transcription + short summaries + action‑item extraction + Calendar + Zoom (or web capture) + Slack integration (priority stack per E5, E9).
  - UX: onboarding flow with explicit consent recording & retention options (E10).
  - Product: instrument metrics (activation events: meeting processed, summary viewed, action items created, integration connected).
  - Sales/Growth: invite interviewees and early signups to private beta; recruit 8–12 pilot companies (mix of ICP A & B).
  - Marketplace prep: create Zoom/Slack app configs & marketplace listing content (E12).
  - Pricing: design freemium tier & one paid tier for testing (free minutes + per‐seat model) per E6 guidance.
- KPIs (Phase 2):
  - Pilot companies onboarded: 20 target (mix ICP A/B).
  - Meetings processed per pilot: average ≥10 meetings/company in beta period.
  - Activation rate (trial signup → first meeting processed): target ≥40%.
  - Action items created per meeting (baseline): measure; target initial >0.5 action items/meeting for meaningfulness.
  - Qualitative NPS / CSAT from pilots: target ≥7/10 (learning signal).
  - Engineering: Zoom/Calendar/Slack integration completed and usable (yes/no).

Phase 3 — Public Beta Launch & Early Growth (Days 61–90)
- Goal: Scale trials, validate CAC channels, collect first revenue conversions and usage signals.
- Activities:
  - Launch public beta via website + marketplaces (Zoom/Slack listing live if accepted) and announce to pilot users & networks.
  - Run paid acquisition experiments (Google Search + LinkedIn) with measured daily budgets; optimize highest ROI keyword/audience (E7, E8).
  - Run partner outreach: pilot MSP/VAR and 3 potential resellers for co‑marketing pilots (E12).
  - Implement referral incentive and share flows in product (E6).
  - Start SOC2 audit preparation checklist and data retention controls for vertical readiness (E10).
- KPIs (Phase 3):
  - Total signups (trial starts): 500 target (adjust depending on paid spend).
  - Activation (trial → first meeting processed within 7 days): ≥35–50%.
  - Trials → paid conversions (trialers who upgrade to paid within 30 days of trial start): initial target 3–5% (benchmark to be refined; E6 suggests freemium experiments).
  - CAC by channel (paid search, LinkedIn, marketplace installs): capture actual CPL and CAC — no fixed target (E8, E11).
  - Engagement: average meetings processed per active user per week ≥2.
  - Revenue: first paid MRR goal (e.g., $2–5k MRR) — target should be defined by early pricing and pipeline (E6).
  - Churn & Retention: measure 30‑day retention for activated users.

Notes on metrics choice: unit economics benchmarks are an evidence gap (E11). Expect to iterate CAC/LTV once we have initial channel results.

---

## 6) KPIs (Core metrics to monitor ongoing)

Primary activation & engagement
- Trials started (weekly, cumulative)
- Activation rate: trial → first meeting processed within 7 days
- Meetings processed per active user per week
- Action items created per meeting
- Tasks completed rate (when tasks are synced to task tools) — key success metric for accountability

Acquisition & monetization
- CAC by channel (paid search / LinkedIn / marketplace / referrals) (E8)
- Trial → Paid conversion rate (freemium to paid)
- Average Revenue Per Account (ARPA)
- MRR / ARR growth

Retention & satisfaction
- 30‑day retention for activated users
- Net Promoter Score / CSAT from pilot customers
- Churn rate monthly

Compliance & trust
- SOC2 readiness progress (milestones)
- Number of explicit consent incidents (should be zero)

Research & competitive intelligence (operational)
- Competitor pricing/feature audit completeness (top 10)
- Interview count & key persona insights captured (target 10–30)

Evidence mapping: product activation metrics & features = E5; pricing models to test = E6; CAC caution and need to audit channels = E8/E11; compliance metrics = E10.

---

## 7) Risks and Mitigations

1. Risk: Crowded market & platform bundling (Zoom / Teams) will compress differentiation.
   - Evidence: many direct competitors and large conferencing platforms are indirect competitors (E4, E12).
   - Mitigations:
     - Focus on integrations & workflows (Slack/Asana/Notion + CRM) that drive operational value beyond raw transcription (E9).  
     - Differentiate through UX for action items and measurable task completion rates (E5).  
     - Move quickly to marketplace listings to capture in‑app distribution (E12).

2. Risk: Regulatory and privacy liability (state recording consent, HIPAA) slows adoption for certain SMB verticals.
   - Evidence: E10 lists state consent laws and HIPAA/SOC2 implications.
   - Mitigations:
     - Implement explicit consent flows and recording controls from Day 1; provide retention controls and export/delete capabilities (E10).  
     - Publish SOC2 roadmap and prioritize controls required by prospective regulated customers before actively selling to them (E10).  
     - For Phase 1–2 focus on non‑regulated ICPs until compliance is certified.

3. Risk: Unknown pricing sensitivity and willingness‑to‑pay among SMBs; poor monetization fit.
   - Evidence: E6 + E3 note pricing models and need to validate WTP.
   - Mitigations:
     - Run pricing experiments: freemium with free minutes + per‑seat paid tier + usage pricing in parallel. Capture conversion elasticities (E6).  
     - Use pilot contracts with small paid pilots to validate willingness to pay before broad scale.

4. Risk: High CAC or poor channel performance.
   - Evidence: E8 and E11 indicate channel economics are unvalidated.
   - Mitigations:
     - Start with low‑cost channels (marketplaces, organic/SEO, partner co‑marketing) while testing paid channels with small budgets and measuring CAC per channel early (E12, E7).  
     - Build viral/referral hooks in product to lower CAC over time (E6).

5. Risk: Incomplete competitor intel leads to mispositioning.
   - Evidence: Research Agent flagged competitor audit gaps (E4, E5).
   - Mitigations:
     - Immediate competitor product & pricing sweep (E4, E5, E6) as Phase 1 deliverable. Use findings to refine product differentiation and pricing.

---

## 8) Short list of immediate next actions (first 14 days)
(These mirror Research Agent closing notes with priorities and evidence)

1. Run 10–15 buyer interviews (ICP A & B) to validate pain, time‑saved claim, and pricing sensitivity (E3). — Week 1–2.
2. Build two landing pages (A/B messages per E7) and run small paid tests to capture CPL and messaging conversion (E7, E8). — Week 1–2.
3. Competitor audit: capture features, pricing pages, and G2/Capterra sentiment for top 10 competitors using the E5 checklist (E4, E5, E6). — Week 1–2.
4. Technical discovery: review Zoom/Slack/Calendar marketplace docs and API to scope integrations and certification work (E9, E12). — Week 1–2.
5. Legal/compliance quick scan: counsel to draft consent language and retention policy requirements; start SOC2 preparatory checklist (E10). — Week 1–2.

Evidence referenced for immediate actions: E3 (interviews), E7 (messaging experiments), E4/E5/E6 (competitor & pricing audit), E9/E12 (integrations/marketplaces), E10 (compliance).

---

## Appendix — Key evidence mapping (summary)
- Feature checklist & MVP guidance: E5  
- Competitor shortlist & need for audit: E4, E5, E6  
- Persona & interview recommendations: E3  
- Channel & marketplace recommendations: E9, E12, E8  
- Pricing models / freemium & tests: E6  
- Messaging test recommendation (save X hours/week vs accountability): E7  
- Regulatory & compliance requirements: E10  
- Unit economics & CAC/LTV gap: E11

---

If you want, next I can:
- Draft the competitor feature & pricing audit template (spreadsheet with E5 checklist fields).  
- Produce the interview guide (10–15 questions) mapped to ICPs to validate WTP and the “X hours/week” claim.  
- Mock landing page copy for the two A/B messages ready for rapid experiments.

Which of those should I build first?