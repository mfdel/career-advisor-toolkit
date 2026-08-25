# Outreach Messaging Playbook & Networking Framework

A systematic collection of high-converting outreach formulas, connection strategies, and communication templates for technical leaders and senior engineers.

---

## 1. Core Outreach Philosophy & Tone Guardrails

1. **Lead with Them:** The first sentence must always reference a specific achievement, post, open-source project, or architectural decision made by the recipient.
2. **Zero Superficial Fluff:** Avoid generic openers (*"Hope this message finds you well"*, *"I was thrilled to come across..."*). Use natural, concise, engineering-literate prose.
3. **One Specific Ask:** Limit the message to a single low-friction request (e.g. a 15-minute conversation regarding their ML serving stack). Never ask for a job in the first cold touch.
4. **Reserve the Differentiator for the P.S.:** Unusually high-impact metrics (e.g. 100k+ QPS architecture, open-source authoring) land with more power in a postscript.

---

## 2. Outreach Message Templates

### Template A: Cold LinkedIn InMail to Founder / CTO (≤ 150 words)

> **Subject:** Real-time inference architecture at [Company Name]
>
> Hi [First Name],
>
> Your recent engineering post on scaling [specific system / feature, e.g. low-latency feature extraction] caught my attention — particularly how you handled P99 tail latency under burst traffic.
>
> I'm a Staff ML Engineer & Team Lead in fintech, currently managing an 8-person team building distributed inference systems (120k QPS, 32ms P99). I've been closely following [Company Name]'s growth in autonomous underwriting.
>
> Would a brief 15-minute conversation on distributed ML architectures make sense over the next couple of weeks?
>
> Best regards,  
> **Alex Morgan**  
>
> *P.S. We recently open-sourced an evaluation harness for Ray inference clusters that might interest your infrastructure team: [github-link]*

---

### Template B: Warm Introduction Request via Mutual Connection

> Hi [Mutual Name],
>
> I noticed you are connected with [Target Contact, e.g. Elena Rostova, VP Engineering at Sentry AI]. I'm currently researching real-time fraud defense architectures at scale and would value a brief conversation with Elena given her work on high-throughput decision systems.
>
> Would you be open to making an intro? Happy to provide a 2-sentence forwardable blurb if convenient:
>
> *"Alex Morgan is a Staff ML Engineer and team lead specializing in low-latency decision systems (120k QPS, <50ms P99) and MLOps platforms in fintech. He'd love to connect on distributed inference architectures."*

---

### Template C: Peer-to-Peer Technical Reach-Out (Staff / Principal Engineer)

> Hi [First Name],
>
> Saw your presentation at [Conference / Meetup] on Triton inference optimization. Your approach to dynamic batching under strict SLA constraints was really clean.
>
> I'm currently leading an ML systems team solving similar latency hurdles for transaction scoring. Would love to trade notes on Ray vs. Triton serving tradeoffs over a virtual coffee sometime if you're open to it.
>
> Cheers,  
> **Alex Morgan**

---

### Template D: Post-Conference / Event Follow-Up

> Hi [First Name],
>
> Great meeting you yesterday at the [Event Name] panel. Our conversation about handling feature drift in real-time scoring was one of the highlights of the day.
>
> I'd love to continue the discussion once the post-event rush settles down. Are you free for a 15-minute follow-up call next Tuesday afternoon?
>
> Best,  
> **Alex Morgan**

---

## 3. Relationship Funnel & Follow-Up Cadence

```
[Touch 1: Day 0]   High-specificity InMail / DM (Specific technical observation + low-friction ask)
       │
[Touch 2: Day 7]   Value-add follow-up (Share relevant paper, benchmark, or tool; max 2 sentences)
       │
[Touch 3: Day 21]  Final touch (New company milestone / architectural update)
```

### Standing Relationship Log Schema (`networking_log.md`)
```markdown
| Date | Contact | Company | Role | Channel | Status | Follow-Up Due | Notes |
|---|---|---|---|---|---|---|---|
| 2026-08-25 | Sarah Jenkins | Sentry AI | CTO | LinkedIn InMail | Sent | 2026-09-01 | Referenced recent Ray architecture post |
| 2026-08-20 | David Chen | Beacon Tech | Head of ML | Warm Intro | Call Held | 2026-09-10 | Great discussion on feature stores; follow up after Q3 release |
```

