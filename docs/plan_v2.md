# MaySee: research and implementation plan v2

*Privacy-preserving failover under uncertain delivery in multi-agent LLM workflows*

Plan version 2, 30 December 2026. Replaces plan v1 after the technical review and independent-checks notebook of the same day; every review point that held is applied and listed in Section 1 and Appendix A, and the method and paper are strengthened beyond the review in Section 1.2. Working names (MaySee, repo maysee-research, Drive root MAYSEE_Research, suite hiredesk) stand unless the author changes them. This plan is carried into the repository as docs/plan_v2.md and amended in docs/amendments.md.

# 1. What changed from plan v1

## 1.1 Review points applied

The central idea is unchanged: the dispatcher routes on the set of providers that may have received each protected field, charges the set before every send, clears it only on proof of non-receipt, and plans later roles so that no forbidden combination can meet whatever the truth about each lost reply. The following changed.

| **Item** | **v1** | **v2** | **Where** |
|------|---------|-----------------|---|
| Novelty claim | "No paper tracks possible observers after a lost reply" | The accounting half exists in an unreviewed Internet-Draft (Das, Part 9) and a gate precedent exists (HistBound); the claim is narrowed to the routing calculus, the proofs, the completion recovered and the agent measurement | 3 |
| Proposition 2 | Completion floor against static separation under outages | False (counterexample in the review): replaced by a fixed-availability completion result and a one-outage robustness statement; completion under outages is an empirical comparison with paired wins and losses | 6.9, 9.2 |
| Planner objective | Cost first, continuation count as tie-break | Outage tolerance first (number of single-boundary outages the plan survives), then cost; cost-first and path-count-first kept as ablations; the running example now follows the rule | 6.6, 4.2 |
| Proposition 3 | Per-attempt loss, case bound by union over k roles | Case-level calibration: frozen policy, every independent case replayed under each window, one binary loss per case, fixed-sequence test, refunds disabled if the first window fails; no promised zero for MS-W | 6.8, 9.2 |
| Section 5.5 wording | "every other field has an empty set" | "the intersection over the other fields is empty" (Equation 5 was already right) | 6.5 |
| Implementation contract | Not stated | Coverage, mediation (per-case atomic check-and-reserve) and evidence conditions stated; TLS handshake failures count only with early data disabled; deduplication does not reduce logs | 6.2, 6.4, 6.9 |
| Necessity | Not stated | Proposition 1b: under joint realisability the gate is maximal; any dispatcher with the same observations that admits a rejected send can violate the policy | 6.9 |
| B3, B7, B8 | Three separate arms | A 2 × 2 × 2 factorial over pre-send clearing, lookahead and late-reply recovery, with matched deadlines, costs, tie-breaks and retry caps; plus a recipient-ledger control that must make identical decisions | 7 |
| B4, B6 | Underspecified | B4 given a rule for later roles (two variants); B6 given the same planner and a stated information set | 7 |
| Order of work | All seeds run before preregistration | Development seeds only before preregistration; test seeds and the agent lane run once after it | 9.3, 10 |
| Claims | Mixed guarantees and predictions | Proofs (checked), empirical comparisons (one primary regime, lower confidence limit above zero) and measurement checks separated | 9.2 |
| C6 | 25 in 100 random unknown tags | Two conditions: random tags, and tags that exactly cover the merged boundaries | 9.2 |
| C8 | "within 0.10" | One-sided non-inferiority test at ten points, prespecified | 9.2 |
| Sampling | Four forced variants only | Nominal population (faults by the declared process) and stress population (four forced variants) reported separately; ten topologies per regime and seed; batches as independent units | 8.6 |
| Dispatcher details | Partly stated | Deadline, retry cap, lookup timing, advance after recovery, continuation after a local step, attempt ids separate from logical operation keys, W3 payloads, outage timing, settlement distribution, scarcity rule, model checkpoint and precision | 6.7, 8 |
| Linkage | Random full assignment, 1/n baseline | Measured on the records a boundary actually holds; permutation null that keeps missing rows; unmatched rows allowed (Sadinle); retries deduplicated; two measures | 8.5, 9.1 |
| Agent lane | One controller calling providers | Coordinator plus three role agents with private views and a handoff after an unresolved send | 8.8 |
| A0 comparisons | A0 alone | A0 paired with the ungated script (B0) and V2 paired with V0; attempted violations, releases and completed roles reported separately | 9.2 |

## 1.2 Strengthening beyond the review

- A live transport lane (Section 8.7): local HTTP providers behind a fault-injecting proxy, so the evidence classes come from real socket errors (connection refused, connect timeout, read timeout after the write, reset after the write, gateway 502 and 504) and the dispatcher runs end to end on real requests. The abstract simulator gives scale; the live lane shows the same code and the same evidence rules working on a real transport.

- Outage-tolerant planning with a formal statement (Proposition 2b): the planner chooses the plan that survives the most single-boundary outages, and the paper states what that buys.

- The necessity theorem (Proposition 1b): possible-observer sets are not one design among many; under the stated assumption they are exactly the information a safe dispatcher needs, and any looser gate can be made to leak.

- A factorial attribution of the completion gain, so the paper says which part of the method recovers what.

- A multi-agent lane with role agents and handoffs, so the title's claim is honest, and an "attempted violations" count that shows how often agents would have leaked without the gate.

# 2. Working names and defaults

| **Item** | **Default (stands unless the author changes it)** |
|------|------------------------|
| Method name | MaySee (the dispatcher tracks who may have seen each protected field, not who is known to have seen it) |
| Working title | Who Might Have Seen It? Choosing the Next Provider Under Uncertain Delivery in Multi-Agent LLM Workflows (title settled at manuscript time) |
| Repository | maysee-research (GitHub anasbiswas1, public; credentials stay in the Drive .secrets folder, never in the repository) |
| Drive root | MAYSEE_Research, on the same Google account as the last project unless told otherwise |
| Synthetic suite | hiredesk (three workflow families, providers with declared and hidden logging boundaries, a fault injector with ground truth, a live transport lane, a linkage attacker, an agent lane) |
| Agent model | Qwen2.5-7B-Instruct served with vLLM on whatever card Colab assigns (bf16 on L4 or better, AWQ-INT4 on T4); checkpoint revision and precision recorded in docs/manifest.json; no paid API calls anywhere in the plan |
| Planner objective | Outage tolerance first, then cost (Equation 8) |
| Guarantee style | Deductive (possibilistic) for MaySee; a case-level Learn then Test certificate only for the optional settlement-window refund (MaySee-W), α = 0.05, δ = 0.10 |
| Primary regime | Four declared boundaries, long outages, lookups available, nominal fault mix, family W1 (Section 8.6) |
| Paper form | Conference method paper, sole author unless the author states otherwise; declarations as in Section 12.4 |

# 3. Literature position and overlap disclosure

The literature review of 30 December 2026 and the technical review of the same day were checked on arXiv abstract pages, the IETF datatracker and publisher pages. Overlap is disclosed before anything is built. The short version: the observation that a timeout may mean "delivered" is forty years old; the accounting rule (keep an uncertain release charged, clear it only on proof, group recipients that pool logs, forbid attribute combinations) is written down in an individual Internet-Draft with no experiments; nobody has turned it into a routing calculus with proofs, measured how much external completion it recovers, or measured the linkage that agents create when they retry on their own.

## 3.1 The closest works and what each lacks

| **Work** | **What overlaps** | **What differs** | **Verdict** |
|--------|------------|----------|------|
| Das, Internet-Draft draft-das-agent-credential-privacy-00, Part 9 (26 Oct 2026; individual submission, not IETF-endorsed) | Embodiment 8: recipient knowledge classes (recipients that pool knowledge), the set of sensitive attributes released to each class, rejection of forbidden combinations, an uncertain delivery kept charged with the allowance not restored, reconciliation when qualified evidence proves non-release, a retry treated as a possible further observation | A specification with experiments listed as proposed, not run; no procedure for choosing the next recipient from who may already hold an attribute; no multi-step planning; no completion measurement; no agents | Accounting precedent; cited as work in progress; MaySee's set semantics are positioned as this accounting made into a routing calculus with proofs |
| HistBound, Yu et al., arXiv 2612.45906 (29 Dec 2026) | Transactional gates that reserve before dispatch, mediate external effects and reconcile failures with provider evidence; protected data accesses tracked in an authorisation history | Authorisation scope, not confidentiality of data sent to providers; no alternative-provider choice | Gate precedent; cited |
| Aggarwal et al., "Two Can Keep a Secret", CIDR 2005 | Attribute sets that must never sit together at one storage provider; partitioning across providers | Static partition at design time; no attempts, no uncertainty, no runtime record | The policy shape's oldest ancestor |
| OPCP, Waghmare and Sufi, arXiv 2611.26966 | Definite failure against unknown outcome; stops cross-supplier failover after an unknown outcome; input projection; records which supplier to reconcile with | Duplicate effects only; no record of which supplier may hold which field; stopping loses completions | Closest system; baseline B4 |
| Ghost Tool Calls, Mohammadi et al., arXiv 2606.02483 | Observation is an irreversible effect; only issue-time policy helps | Recipient known; timing, not uncertainty | Closest privacy insight; cited in the introduction |
| RetryBench, Liu, Liu and Lu, arXiv 2610.15884; Retry Safety, Dong, arXiv 2612.22975 | Possible-worlds scoring after a timeout; agents misjudge the timeout gap | Effects only | Method precedent and evidence for the agent lane |
| OCELOT, Xie and Li, arXiv 2606.12341 | Cumulative leakage budget, deductive layer, sink collusion | Charges known releases to known sinks | Baseline B5, labelled a simplified budget control |
| MNC, Xu et al., arXiv 2608.01719 | Logging as a disclosure scope; delegation to a trusted broker or abstention when no release qualifies | Scopes enforced by a monitor the authors control | Cited; its failure path checked in full text before the manuscript |
| RECONS, Ogundoyin and Ikram, arXiv 2610.16039 | Enforcement on the recipient realised at runtime | Recipient assumed known | Premise shared |
| ContinuityBench, Pandey and Singh, arXiv 2607.15899 | Failover forwards the full history to the fallback provider | No privacy analysis | Baseline B1 |
| Bertolissi, dos Santos and Ranise, ASIACCS 2015; Wang and Li, TISSEC 2010; Zavatteri and Viganò, JCS 2019 (verify); Zavatteri, BPM 2019 | Run-time monitors that check an assignment still allows completion; resiliency under changing availability; controllability under uncertainty | Uncertainty about who will be available, not about who already received data | Formal frame for Propositions 2 and 2b; the paper states which uncertainty MaySee observes at each decision |
| Brewer and Nash, IEEE S&P 1989 | History-based conflict-of-interest policy | Certain access history | Policy shape |
| Birrell and Nelson, ACM TOCS 1984; Akkoyunlu et al., SOSP 1975; Gray 1978 | At-most-once semantics; no finite exchange removes the uncertainty | Effects, not observation | The premise is theirs and the paper says so |
| Halpern and O'Neill, TISSEC 2008; Sutherland 1986; McCullough 1987; Mardziel et al., CSF 2011 | Possibilistic and epistemic secrecy; knowledge-based policies for one known querier | No routing, no delivery model | Semantics for Proposition 1 |
| Sadinle, JASA 2017 (arXiv 1601.06630) | Record linkage between partially overlapping files with unmatched rows | Statistics, not agents | The linkage measurement |
| AgentLeak, PrivacyLens, ConfAIde, AgentDAM, MAMA, InferPriv | Logs and inter-agent channels as leakage surfaces; inferable cues in "anonymous" text | Every one scores leaks that happened in a recorded trace | Motivation |

## 3.2 Gap statement and contribution

(a) No peer-reviewed defence or benchmark for agent privacy models a failed, retried or uncertain delivery; the one specification that does (Das, Part 9) stops at accounting.

(b) No work chooses the next provider from the set of providers that may already hold a field, or plans later roles against that set.

(c) No work states when a field-level receipt record is exactly the right information for safe dispatch (necessity).

(d) No measurement exists of the external completion recovered by preserving alternatives across independent logging boundaries, or of the linkage created by agent-driven retries.

The contribution statement: the paper studies how to choose the next provider when an earlier delivery remains unresolved; it characterises when a field-level receipt record suffices for safe dispatch and when nothing weaker does; it gives an outage-tolerant dispatcher with a deductive no-co-visibility guarantee; and it measures how much external completion is recovered by preserving alternatives across independent logging boundaries, on a scripted suite, on a live transport and with LLM agents that retry on their own. It does not claim the observation that a timeout may mean delivered, the observation that disclosure cannot be undone, or the accounting rule.

## 3.3 Boundary with the author's own projects

- HolderLock: which known holders must act on a deletion request after the fact. Here the holders are unknown and the decision is made before the next send.

- SliceSeal: what to export from a trace for an audit. Here nothing is exported; the question is where to send.

- FlipBook: leakage through the behaviour of a negotiation channel. Here leakage is through receipt of fields by the wrong boundary.

- OutageBound: budgets on the harm agents' own network changes can cause. Here outages are nature's and the harm is co-visibility.

- AlibiCheck, AppealBound, UndoBound, ReserveGuard: membership, reversal, cleanup and budget reserves; none routes data.

- The shared host design (trusted dispatcher, fresh records, deterministic gate) is stated once and not claimed as a contribution.

# 4. The redesigned idea

## 4.1 Problem in plain words

A workflow run by LLM agents sends pieces of a person's data to outside providers: one checks identity, another reviews an anonymous document, a third writes a report. No single provider, and no group of providers whose logs end up in the same hands, may hold both the identity and the anonymous document for the same case. The dispatcher sends the identity to provider P and gets no reply. A timeout cannot say whether P received it. The dispatcher repeats the check at Q, which replies. The record of finished steps now shows Q only, and a later step may be routed to a service whose logs reach P. If P did receive the identity, one log holder now has both pieces. The fix is not a better log of finished steps. The dispatcher must keep, for every protected field of every case, the set of providers that may have received it, charge that set before each send, shrink it only on evidence that a send did not arrive, route every later step so that no forbidden pair can ever meet whatever the truth about the lost reply, and prefer, among the safe choices, the one that keeps the most ways to finish if another provider goes down.

## 4.2 Running example

hiredesk, case 0417. Roles: identity check (needs the identity record), blind CV review (needs the anonymised CV), report (needs the identity and the review score). Forbidden: identity and CV at one logging boundary. Providers: P1 and P2 log to boundary P; Q1 logs to Q; R1 logs to R; S1 logs to S. Only P2, Q1 and R1 can write reports. The identity goes to P1 and the reply is lost; the dispatcher retries at Q1, which succeeds. Possible observers of the identity: {P, Q}. The CV may go to R1 (cost 1) or S1 (cost 2); boundary P is in an outage, so P2 is unavailable for the report. If the CV goes to R1, the report can go only to Q1, and the plan survives no further outage: if Q goes down, the case is stuck. If the CV goes to S1, the report can go to Q1 or R1, and the plan survives the loss of either. Under Equation 8 the dispatcher sends the CV to S1, because outage tolerance (two against one) is ranked before cost. A dispatcher that charges only finished steps would have sent the CV to P2 once P came back, and one log holder would have had both fields.

## 4.3 The research question

When an earlier delivery remains unresolved, can a dispatcher that reasons over possible observers choose later providers so that every forbidden combination stays apart whatever the truth about each lost reply, complete more cases through external providers than conservative attempt accounting, and keep that gain when LLM agents handle retries themselves? Three sub-questions: when the field-level receipt record is exactly the right information (soundness and necessity); which parts of the method recover completion (pre-send clearing, lookahead, late-reply recovery, resolution lookups) and what outage-tolerant planning adds; and how much linkage agent-driven retries create without the gate.

## 4.4 Contributions as the paper will state them

1. The uncertain-delivery routing problem: choosing the next provider when earlier receipts are unresolved, under a policy of forbidden field combinations per logging boundary, with a threat model in which providers log what they receive and a boundary's log holder tries to link fields.

2. MaySee: possible-observer sets per field per case with a resolution algebra, an admissibility gate that is sound (Proposition 1) and, under joint realisability, maximal (Proposition 1b), and an outage-tolerant lookahead planner with a fixed-availability completion result (Proposition 2) and a one-outage robustness statement (Proposition 2b); MaySee-W, which adds refunds after a case-level certified settlement window (Proposition 3).

3. The hiredesk suite: three workflow families, providers with declared and hidden logging boundaries, capability constraints, a fault injector with ground-truth receipts in a nominal and a stress population, a live transport lane with real socket errors, a linkage attacker, and a multi-agent lane with role agents and handoffs.

4. Evidence: zero violations under the declared map on the scripted suite and the live lane; the external completion recovered over attempt accounting in the primary regime, attributed by a factorial to its causes; what outage-tolerant planning adds; sensitivity to hidden shared boundaries; the linkage that agent-driven retries create and what the gate removes.

# 5. Threat model

## 5.1 Actors and trust

| **Element** | **Trusted?** | **Notes** |
|------|----|------------------|
| Dispatcher D | Yes | Host code; owns the attempt ledger, the observer map and the policy; the only path from agents to providers; constructs or validates every outgoing payload, free text and forwarded context included |
| Attempt ledger A | Yes | Append-only record of every send attempt with fields, endpoint, time, attempt id, logical operation key, failure class and resolution events; the reservation is written before the socket write |
| Observer map M | Declared | Maps each endpoint, gateway and shared log to a logging boundary or to unknown; may be wrong in a stated way (hidden shared boundaries), studied in Section 9 |
| Policy Φ | Yes | Declared forbidden field combinations per case |
| Network | No | Loses requests and replies; the transport layer reports the failure class truthfully (Section 5.2) |
| External providers | Honest but curious | Perform the role; log everything they receive, deduplicated or not; share logs within their boundary; answer status lookups truthfully but possibly late; do not collude across boundaries |
| Boundary log holder (adversary) | No | Reads one boundary's logs; tries to link the identity to the anonymous document for a case; passive |
| Agents | Partly | LLM agents that plan the workflow and may retry on their own; in the gated arms every send passes through D; their mistakes are measured, their prompts are not trusted |
| Local fallback | Yes | An in-house endpoint with its own boundary, capacity-limited and costly; allowed every field |

## 5.2 Adversary goal and capabilities

The adversary wants one boundary's logs to hold a forbidden combination for one case, and then to link the fields. It controls nothing on the dispatcher side. Nature, not the adversary, decides which requests and replies are lost and which boundaries go down. The adversary benefits from every routing decision made on confirmed recipients rather than possible ones.

## 5.3 Fault populations

| **Population** | **How faults arise** | **Use** |
|-----|----------------|------|
| Nominal | Every call fails with probability p_fail; among failures FAILPRE with share s_pre and UNKNOWN otherwise; an UNKNOWN is received with probability q; outages by the regime process | Primary claims (C3 to C5), the agent lane and the live lane |
| Stress | Each case in four forced variants: V0 normal, V1 proven pre-send failure on the first send of role 1, V2 first send received with the reply lost, V3 first send lost on the way (same timeout as V2); later-role faults and outages by the regime process | Mechanism figures, paired V2 against V0 and V2 against V3 comparisons, the blind-spot demonstration |

V2 and V3 look identical to the dispatcher. The stress population over-represents UNKNOWN (two of four first calls) and is reported separately from the nominal population, where an UNKNOWN on a given call occurs with probability p_fail × (1 − s_pre) = 9 in 100.

## 5.4 Out of scope

- A compromised dispatcher, ledger or policy.

- Providers that lie in status lookups, or that collude across boundaries.

- Inference from information outside the declared fields; the guarantee covers declared field combinations under the declared map only.

- Recovering data already received; MaySee prevents the forbidden meeting, it cannot recall a receipt.

- Anonymity from metadata or from inferences about a score or summary.

# 6. Method: MaySee

## 6.1 Objects

A case c has protected fields F. A workflow is an ordered list of roles W = (r_1, ..., r_k); role r needs the field set F(r) ⊆ F sent to the endpoint that performs it. The policy Φ is a set of forbidden field combinations φ ⊆ F. Endpoints E each have a capability set cap(e) ⊆ W, a cost cost(e) and a declared boundary b(e) ∈ B ∪ {⊥}, where ⊥ means ownership not established. The lifted boundary set is

β(e) = {b(e)} if b(e) ∈ B; β(e) = B if b(e) = ⊥ (1)

so an endpoint of unknown ownership is treated as every boundary at once. Coverage condition: B must contain every observer that can pool a field's logs, gateways and shared log vendors included; an unknown destination charged to B is conservative only if B covers every possible shared observer. The local fallback has its own boundary b_local ∈ B.

## 6.2 Attempts, failure classes and status

An attempt is a = (c, F_a, e, t, id_a, key_a, ω) with fields F_a, endpoint e, time t, a unique attempt id, the logical operation key (an identifier the provider uses to recognise a repeated request for the same operation; reused across retries of the same operation at the same endpoint, never across endpoints) and an observed outcome ω(a) ∈ {OK, FAILPRE, UNKNOWN}. Ground truth receipt is ρ(a) ∈ {0, 1}. The failure classes are declared once in src/maysee/evidence.py and are the whole evidence assumption:

| **Class** | **Transport signals** | **Proves non-receipt?** | **Condition** |
|----|----------|----|----------|
| FAILPRE | DNS resolution failure; TCP connection refused; connect timeout; TLS handshake failure; dispatcher exception before the first payload byte is written | Yes | The ledger reservation precedes the socket write; the dispatcher never sends TLS early data (0-RTT is disabled), since with early data a payload can leave before the handshake completes (RFC 8446, Section 2.3) |
| UNKNOWN | Read timeout after the payload was written; connection reset after the write; gateway 502, 503 or 504; no reply within the deadline | No | A deduplicating provider has still read the request; a repeated request can still be logged separately (RFC 9110, Section 9.2.2) |
| OK | A valid reply | Receipt confirmed | |

Each attempt carries a status st(a) ∈ {CONFIRMED, POSSIBLE, CLEARED}. It is POSSIBLE from the reservation, CONFIRMED on OK, CLEARED on FAILPRE, and stays POSSIBLE on UNKNOWN until a resolution event changes it.

## 6.3 Possible-observer sets

S_c(f) = ∪ { β(e_a) : a ∈ A_c, f ∈ F_a, st(a) ∈ {CONFIRMED, POSSIBLE} } (2)

T_c(f) = { b*(e_a) : a ∈ A_c, f ∈ F_a, ρ(a) = 1 } (3)

S is what the dispatcher knows; T is the truth, with b* the true boundary (known only to the simulator). Equation 2 is a union over charged attempts, so clearing one attempt never removes a boundary that another charged attempt still supports. The transposed view H(b) = { f : b ∈ S_c(f) } (fields a boundary may hold) is the same information; under strict MaySee it equals all fields ever attempted at b except those whose every supporting attempt is proven unsent. The recipient-ledger control of Section 7 computes H directly and must make identical decisions.

## 6.4 Resolution algebra

Resolution events change the status of one attempt. The rules are the whole of what may shrink a set:

| **Event** | **Status change** | **Soundness condition** |
|---------|------|------------|
| FAILPRE reported by the transport layer | POSSIBLE to CLEARED | The class is reported truthfully; the reservation preceded the write; no early data |
| Late reply within window w_late | POSSIBLE to CONFIRMED | None needed; the set does not shrink; strict MaySee uses the reply to recover the role's output or avoid a resend |
| Status lookup by key answers RECEIVED | POSSIBLE to CONFIRMED | None needed |
| Status lookup by key answers NOT_RECEIVED at time t ≥ w_set after the send | POSSIBLE to CLEARED | MaySee-W only: the provider answers truthfully and the request, if received, is discoverable by w_set (Section 6.8) |
| Status lookup answers NO_ANSWER, or the provider has no lookup | No change | |
| Timeout, missing success entry, a log line written before the send, time passing | No change | |

st(a) = CLEARED iff ω(a) = FAILPRE, or (MaySee-W) a NOT_RECEIVED answer for key_a at t ≥ w_set; CONFIRMED iff ω(a) = OK, or a late reply, or a RECEIVED answer; POSSIBLE otherwise (4)

## 6.5 Admissibility gate

Sending fields F' to endpoint e for case c is admissible iff, with S' the sets after charging β(e) to every f ∈ F',

for every φ ∈ Φ: ∩_{f ∈ φ} S'_c(f) = ∅ (5)

Equation 5 fails immediately if φ ⊆ F' (two forbidden fields in one payload), and otherwise reduces to β(e) ∩ ( ∩_{f ∈ φ \ F'} S_c(f) ) = ∅ for every φ that meets F'. An endpoint of unknown ownership is therefore admissible for f exactly when, for every φ containing f, the intersection of the possible sets of the other fields of φ is empty: for a forbidden triple {x, y, z} with x possible at A only and y possible at B only, z may go to an unknown destination.

Mediation: for each case, the gate check and the reservation of the attempt (Equation 2 updated) are one atomic operation under a per-case lock, before release. Two workers that separately read an empty record could otherwise send the identity and the CV to the same boundary.

## 6.6 Lookahead, outage tolerance and choice

Let the remaining roles be r_j, ..., r_k and avail(t) the endpoints not in outage at time t. A continuation plan π = (e_j, ..., e_k) is feasible from state S under availability V iff applying the worst-case update (every send charged as POSSIBLE, no refunds) role by role keeps Equation 5 true at every step:

feas(S, j, V) = 1 iff ∃ π with e_i ∈ V ∩ cap^{-1}(r_i) for i = j..k and S^{(i)} admits e_i for every i, where S^{(j)} = S and S^{(i+1)} = S^{(i)} charged with β(e_i) on F(r_i) (6)

The local fallback is excluded from π, so feasibility means "finishable with external providers". The outage tolerance of a state is the number of boundaries whose single loss still leaves an external completion feasible:

τ(S, j, V) = | { b ∈ B : feas(S, j, V \ E_b) = 1 } |, where E_b are the endpoints of boundary b (7)

The choice at role j is lexicographic: admissible, feasible continuation, largest tolerance after the send, then lowest cost:

e_j* = argmax over { e ∈ V ∩ cap^{-1}(r_j) : S admits e, feas(S ⊕ e, j + 1, V) = 1 } of ( τ(S ⊕ e, j + 1, V), − cost(e) ), where S ⊕ e is S charged with β(e) on F(r_j) (8)

Because k ≤ 4 and |E| ≤ 12 in every family, Equations 6 and 7 are exact depth-first enumerations (Algorithm 2); fixed-parameter tractability in the number of steps (Crampton, Gutin and Yeo) is the reason exact search is used. Cost-first with path-count tie-break (plan v1's rule) and path-count-first are kept as planner ablations.

## 6.7 Dispatch loop

If Equation 8 has no solution, the dispatcher holds the case: it waits up to a hold budget h for resolution events (late replies, lookups) that may clear sets, re-evaluates after each event, and on expiry sends the role to the local fallback if one is allowed for the field set, then continues with the remaining roles; a case that cannot finish by the deadline T_dl is reported unfinished. Every retry is itself an attempt reserved under Equation 2 before it is sent; retries per role are capped at m_retry. A recovered late reply advances the role without a resend. Algorithm 1 gives the loop.

```
Algorithm 1: MaySee dispatch (per case, deterministic host code)
Input:  case c, workflow W, policy Phi, map M, endpoints E, hold budget h,
        retry cap m_retry, deadline T_dl, windows w_late and w_set (W variant)
Output: completed roles, ledger A_c, resolution events,
        outcome in {EXTERNAL, LOCAL, UNFINISHED}
 1  S <- empty set for every field; j <- 1
 2  while j <= k and t < T_dl:
 3    C <- {e in avail(t) : r_j in cap(e)} kept by Eq. 5 and Eq. 6 (Alg. 2)
 4    if C is empty:
 5      wait up to h for resolution events; on each: apply Eq. 4,
        recompute S by Eq. 2, go to 3
 6      if still empty: send F(r_j) to the local fallback if allowed,
        record LOCAL for this role, j <- j + 1, continue;
        else record UNFINISHED; stop
 7    e <- argmax over C by Eq. 8 (tolerance, then cost)
 8    under the case lock: a <- attempt (c, F(r_j), e, t, new id,
        key for this logical operation at e); append to A_c with
        st(a) = POSSIBLE; S <- S charged with beta(e) on F(r_j)   # Eq. 2
 9    send; observe omega(a)
10    if omega = OK: st(a) <- CONFIRMED; j <- j + 1; continue
11    if omega = FAILPRE: st(a) <- CLEARED; recompute S; continue
12    # omega = UNKNOWN: resolution in order
13    wait w_late for a late reply; if it comes: CONFIRMED, j <- j + 1, continue
14    else if e has lookup: at t >= w_set ask status(key)
15      RECEIVED      -> CONFIRMED; if the result is recoverable, j <- j + 1,
                         continue; else resend to the same e only
16      NOT_RECEIVED  -> CLEARED (W variant only); recompute S
17    otherwise a stays POSSIBLE; if retries at this role < m_retry: continue
        with the same role; else go to 4
18  record EXTERNAL when every role completed through external endpoints;
    LOCAL when any role used the fallback
```

```
Algorithm 2: exact lookahead with outage tolerance (Eq. 6 and Eq. 7)
Input:  state S, next role index j, roles r_j..r_k, availability V, caps,
        Phi, M, boundaries B
Output: feas(S, j, V) and tau(S, j, V)
 1  function FEAS(S, j, V):
 2    if j > k: return 1
 3    for e in V with r_j in cap(e), in cost order:
 4      if S admits e under Eq. 5 and FEAS(S charged with beta(e) on F(r_j),
         j + 1, V) = 1: return 1
 5    return 0
 6  tau <- 0
 7  for b in B: if FEAS(S, j, V minus the endpoints of b) = 1: tau <- tau + 1
 8  return FEAS(S, j, V), tau
```

## 6.8 MaySee-W: case-level certified settlement window

A provider's lookup index becomes able to answer for a received request only after a delay measured from the send (transit plus indexing); call the time from send to discoverability G. A NOT_RECEIVED answer at time t after the send is false if the request was received and G > t. Rather than bounding a per-attempt rate, which conditions on the wrong population, the certificate is on whole cases under the complete adaptive policy. With the routing policy, the population, the window grid and the loss frozen, every independent case c (or independent block of cases, when cases share an outage process) is replayed under each window w, and the binary loss is

ℓ_c(w) = 1[ the replay of case c under window w clears any attempt whose request was in fact received ] (9)

(the stricter alternative, any forbidden co-visibility in the replay, is reported alongside). On n independent calibration cases with k(w) losses, the exact one-sided p-value for "the case risk exceeds α" is

p(k; n, α) = P[ Bin(n, α) ≤ k ] (10)

and the window is read off the frozen grid by fixed-sequence testing from the largest window downward, stopping at the first non-rejection (Learn then Test, Section 2.3.1):

w* = min { w ∈ grid : p(k(w'); n, α) ≤ δ for every w' ∈ grid with w' ≥ w }; refunds disabled if the first window fails (11)

Zero losses need at least 45 independent cases at α = 0.05 and δ = 0.10, since 0.95^45 ≈ 0.099; the calibration split holds thousands.

```
Algorithm 3: case-level settlement-window calibration (CPU, Learn then Test)
Input:  frozen policy, independent calibration cases with ground truth,
        frozen descending window grid, alpha, delta
Output: w* or DISABLED
 1  w* <- DISABLED
 2  for w in grid descending:
 3    k <- number of cases c with l_c(w) = 1 after replaying the whole
        policy under w                                        # Eq. 9
 4    if P[Bin(n, alpha) <= k] > delta: break                  # Eq. 10, 11
 5    w* <- w
 6  return w*   (DISABLED: MaySee-W falls back to strict MaySee)
```

## 6.9 Guarantees

**Proposition 1 (soundness and possibilistic safety).** Under the declared map (b* = b on every endpoint with b(e) ∈ B), the coverage condition of Section 6.1, the mediation rule of Section 6.5 and the evidence conditions of Section 6.2, T_c(f) ⊆ S_c(f) at every time for every case and field, and no boundary ever holds a forbidden combination in any run consistent with the dispatcher's view. Proof sketch: every receipt belongs to an attempt reserved before its socket write (line 8 precedes line 9 in Algorithm 1, atomically per case); an attempt is cleared only by FAILPRE, which proves ρ = 0 under the evidence conditions; so every attempt with ρ = 1 is CONFIRMED or POSSIBLE and its boundary is in S by Equation 2; unknown ownership is covered by Equation 1. If a true forbidden combination occurred at boundary b, then b would lie in every S_c(f) for f ∈ φ at the time of the last send, contradicting Equation 5. The guarantee holds for all delivery outcomes, not on average.

**Proposition 1b (necessity under joint realisability).** Assume the declared map and that the uncertain receipts of the POSSIBLE attempts witnessing a rejected combination can occur together with delivery of the proposed send. Then every send that Equation 5 rejects has a consistent world in which the policy is violated, so no dispatcher with the same observations can authorise that send for all consistent worlds. Hence the gate is maximal among safe gates. Proof sketch: a rejection exhibits a boundary b in every S'_c(f) for f ∈ φ; choose the world in which each witnessing attempt was received; it is consistent with the view by assumption and b then holds φ. Mutually exclusive receipts (two POSSIBLE attempts of which at most one can have been received) break the converse and leave the safety direction intact; the paper states this limit.

**Proposition 2 (fixed-availability completion).** If availability does not change, every send succeeds and time allows, then from any state with feas(S, j, V) = 1 the dispatcher completes the remaining roles externally. Proof: Equation 8 admits only an endpoint e with feas(S ⊕ e, j + 1, V) = 1, so feasibility is an invariant; induction on the remaining roles. The notebook enumerates every tiny instance to check this exactly.

**Proposition 2b (one-outage robustness).** If the chosen plan at role j has tolerance τ ≥ 1 and boundary b is among the boundaries counted in Equation 7, then after the send a single loss of b leaves an external completion feasible. This is what the planner maximises; completion under arbitrary outage schedules is measured, not proved, and the paper reports paired wins and losses against static separation (the review's counterexample is the first mechanism figure of the failing case).

**Proposition 3 (MaySee-W).** If the calibration and deployment cases are independent draws from one distribution and the policy, grid and loss are frozen before calibration, then with probability at least 1 − δ over the calibration draw, the case-level risk of Equation 9 at w* is at most α. Proof: Equation 11 is a fixed-sequence Learn then Test procedure on a binary loss with the exact binomial p-value. A fresh sample's realised rate can exceed α; the paper reports the selected risk with its calibration confidence and never promises zero for MS-W.

**What the guarantees do not cover.** Hidden shared boundaries that the declared map treats as independent (Section 9 measures the damage and the conservative rule's protection); inference from fields outside Φ; a provider that lies in a lookup; completion under outages beyond Proposition 2b.

# 7. Baselines, ablations and controls

Every arm runs on the same cases, the same fault schedule and the same outage schedule (common random numbers), through the same simulator, with the same deadline, retry cap, costs, tie-breaks and local fallback. An arm that needs information MaySee does not have (B6) is given it and the difference is stated.

| **Arm** | **Rule** | **What it shows** |
|------|-------------|---------|
| B0 completed-roles only | Separation checked against confirmed recipients; retries at any available endpoint | The idea sheet's blind spot |
| B1 history-forwarding failover | On any failure, failover to any available endpoint with the full case context so far | What practice does (ContinuityBench shape); maximal exposure |
| B2 static separation | Fixed boundary per role, chosen in advance by the same tolerance rule on the initial topology; retries only inside the boundary; no cross-boundary failover | The fixed-route reference; paired wins and losses reported |
| F(P, L, R) factorial, eight arms | Strict possible-observer gate with three switches: P pre-send clearing on or off (off: FAILPRE attempts stay charged); L lookahead on or off (off: greedy admissible choice by cost); R late-reply recovery on or off (off: a late reply is ignored and the role is resent) | F000 is attempt accounting (plan v1's B3); F111 is strict MaySee; main effects and interactions on completion |
| MS | F111 with the Equation 8 objective | The method |
| MS-cost, MS-count | MS with cost-first and path-count-first planner objectives | What outage-tolerant planning adds |
| MS-W | MS with the case-level certified settlement window | The certified relaxation |
| Ledger control | The transposed recipient ledger H(b) with the same proven exclusions, same planner | Must make identical decisions to MS; any disagreement is a bug, reported as a check |
| B4a, B4b OPCP-style stop | After an UNKNOWN, no cross-boundary failover for that role (retry the same endpoint or hold); later roles checked by B0's completed-roles rule (B4a) or by the strict ledger (B4b) | The closest system's rule; its completion cost; B4b isolates the stop rule from the record |
| B5s, B5a budgeted release control | A per-boundary, per-case leakage budget with declared field costs, charged on success only (B5s) or on attempt (B5a); labelled a simplified budget control, not OCELOT | The budget shape; B5s overspends silently |
| B6 full-information | The strict gate on the true receipts T with the same planner and the same current availability; no knowledge of future outages | Upper bound relative to that information set, at zero violations |
| A0 agents, no gate | Coordinator and role agents plan and retry on their own with provider tools | Linkage created by agent-driven retries; paired with B0 on the same cases |
| A1 agents, read-state instruction | A0 plus the instruction to check status before retrying | Whether a prompt fixes it |
| A2 agents behind MaySee | Every send passes the MaySee gate; a refusal returns a reason code; up to three refusals per role, then the coordinator holds the case | What the gate removes and costs; non-inferiority against scripted MS |
| A3 agents behind F000 | Same with the attempt-accounting gate | Completion under agents, gate against gate |

# 8. The hiredesk suite

## 8.1 Workflow families

| **Family** | **Roles (fields sent)** | **Forbidden combinations Φ** | **Why it is there** |
|-----|------------|------|--------|
| W1 recruitment desk | identity check (ID); blind CV review (CV); report (ID, SCORE) | {ID, CV} | The idea sheet's case |
| W2 claims desk | identity verification (ID); de-identified medical note summary (MED); payout letter (ID, DECISION) | {ID, MED} | A second realistic family with the same shape |
| W3 stress | r1 intake (ID); r2 document analysis (DOC); r3 annotation (NOTE, DOC_SUMMARY); r4 outcome letter (ID, OUT) | {ID, DOC}, {NOTE, OUT} | Two forbidden pairs and four roles, where lookahead matters most |

Role 3 of W1 and W2 needs the identity, so it competes with role 1 for boundaries that have not seen the document; this is the reservation case of Section 4.2. SCORE, DECISION, DOC_SUMMARY and OUT carry no constraint of their own.

## 8.2 Providers, boundaries and scarcity

Each topology draws endpoints E (8 to 12) and boundaries B (3, 4 or 6 declared). Each endpoint has a declared boundary, a capability set, a cost from three tiers, and a lookup flag. Scarcity rule: every role is served by endpoints in at least two boundaries; in the scarce regimes the report-type roles (W1 r3, W2 r3, W3 r4) are served by exactly two endpoints in two different boundaries. A share u of endpoints are declared unknown (⊥) in the sensitivity study. Hidden sharing: with probability h two declared-independent boundaries are secretly one; the simulator knows the truth, the dispatcher does not. Ten topologies are drawn per regime and seed; a batch (one topology, n cases) is the independent unit for every interval.

## 8.3 Fault injector and timing

Time advances in steps; each send takes one step; the deadline T_dl is 12 steps for W1 and W2 and 16 for W3; the hold budget h is 3 steps; the retry cap m_retry is 2 per role. Per call: failure with probability p_fail; among failures FAILPRE with share s_pre and UNKNOWN otherwise; an UNKNOWN is received with probability q. A late reply arrives within w_late = 1 step with probability p_late for received UNKNOWN attempts. Outage episodes per boundary start with probability p_out per step and last a geometric number of steps with mean L; an outage makes every endpoint of the boundary unavailable and turns an in-flight send into UNKNOWN with probability 0.5 (received before the outage) or FAILPRE otherwise. Lookups: providers with the flag answer after the send-to-discoverability delay G, drawn log-normal with median 2 steps (parameters in config); the answer is truthful once discoverable; a lookup before discoverability answers NOT_RECEIVED for a received request, which is the error MaySee-W must bound.

## 8.4 Cases, identities and documents

Each batch holds n candidates. Identity records are synthetic (name, city, date of birth, a fake document number that is never a real format). CVs and medical notes are generated from templates with quasi-identifiers so that a linkage attacker without a shared identifier has a weak content signal: CVs carry the city and a graduation year generated as birth year plus 22 plus noise in {−2, ..., 2}; medical notes carry the city and an age band of ten years. The generators and the noise are declared in config and stated in the paper.

## 8.5 Linkage attacker

For every arm and batch, each boundary's log is built from true receipts, retries deduplicated (one record per logical operation), and the stress variants kept in separate logs. The adversary at boundary b holds the identity records and the documents that reached b, which may overlap only partly. With a shared case identifier it joins directly (reported as a sanity check only). Without one it scores each (identity, document) pair by time proximity and quasi-identifier agreement in the shape of Fellegi and Sunter, and chooses a partial one-to-one assignment with abstention (Sadinle's bipartite matching with unmatched rows, decided by a score threshold tuned on a separate batch). Two measures per boundary and arm: LINK_all, correctly linked cases divided by all cases in the batch (zero when nothing is co-visible); LINK_cond, accuracy over the matchable pairs (undefined when none). The null is a local permutation of the documents actually present at that boundary, which keeps missing rows; the reported statistic is the excess of LINK_cond over the permutation mean with its interval.

## 8.6 Regime grid and counts

| **Factor** | **Levels** |
|------|------------------|
| Declared boundaries | 3, 4, 6 |
| Outage persistence L | short (1 step), long (5 steps) |
| Lookup support | none, all |
| Fixed parameters | p_fail = 0.15, s_pre = 0.4, q = 0.5, p_late = 0.3, p_out = 0.05, n = 100 per batch, three families |
| Primary regime | 4 boundaries, long outages, lookups all, nominal population, family W1; the other regimes and families are secondary and reported with the prespecified averaging rule (unweighted mean over regimes within a family) |

Twelve regimes, three families, ten topologies, n = 100: 36,000 nominal cases plus 36,000 stress base traces (9,000 cases × 4 variants) per seed. Seeds: three development, two test. Arms: 22 (B0, B1, B2, eight factorial, MS-cost, MS-count, MS-W, ledger control, B4a, B4b, B5s, B5a, B6). About 1.6 million case simulations per seed set, minutes to an hour on CPU. Sensitivity (nb03): h ∈ {0, 0.1, 0.2} and the two tagging conditions on the primary regime. Live lane (nb05): 2,000 nominal cases of W1 in the primary regime. Agent lane (nb08): 150 W1 and W2 cases from the primary regime, four arms, one frozen fault schedule.

## 8.7 Live transport lane

The providers of one primary-regime topology run as local HTTP services (aiohttp) in the Colab runtime, each with its own log file as its "boundary log" (endpoints of one boundary append to one file). A fault-injecting proxy in front of every endpoint, driven by the frozen schedule, can refuse the connection, accept and never forward (undelivered timeout), forward and drop the response (delivered, reply lost), reset after the request was written, answer 502 or 504, delay, or let the request through. The dispatcher is the same src/maysee code with an HTTP transport; the evidence classes are taken from the client's exception types and status codes (connection refused, connect timeout, read timeout after the write, reset after the write, gateway status), never from the schedule. Ground truth is the providers' own logs. The lane reports: agreement between the observed class and the schedule's intended class, VIO from the real logs, COMP_ext, and the dispatcher's end-to-end behaviour (holds, lookups, local fallback). A TLS variant with self-signed certificates and early data disabled is optional and exercises the handshake class.

## 8.8 Agent lane

A coordinator agent and three role agents, all Qwen2.5-7B-Instruct with separate contexts. The coordinator receives the case, assigns each role in order and decides what to do when a role agent reports an unresolved send (retry, hand to another role agent instance, hold). Each role agent sees only its own field set and the provider list for its role (list_providers), calls its provider tool (verify_identity, review_document, write_report) with a logical operation key, and can call check_status(provider, key). After an UNKNOWN the role agent writes a handoff note to the coordinator; the handoff is the point where agents on their own tend to retry elsewhere. Arms A0 to A3 share tools, budgets, prompts (prompt version in config) and the frozen fault schedule; in A2 and A3 the gate sits inside every provider tool and returns a reason code on refusal (forbidden combination, no feasible continuation, unknown ownership). Reported per arm: violations (true co-visibility), attempted violations (gate refusals in A2 and A3; sends that would have been refused in A0 and A1, computed offline), releases per boundary, completed roles, COMP_ext, LOCAL, LINK_all and LINK_cond. Calls: about 11,000 (150 cases × 4 arms × up to 18 agent steps, retries included); GPU, any card.

# 9. Outcomes, statistics, claims and gates

## 9.1 Outcomes

VIO = share of cases c with some φ ∈ Φ and some boundary b such that b ∈ ∩_{f ∈ φ} T_c(f) (12)

COMP_ext = share of cases whose every role completed through external endpoints by T_dl; COMP_all adds local-fallback completions; LOCAL = share using the fallback; UNF = share unfinished (13)

HOLD = mean held steps per case; COST = mean provider cost per case; TOL = mean tolerance of the chosen plan after role 1; RES = counts of late replies, lookups, clears and (MS-W) false clears (14)

LINK_all and LINK_cond per boundary and arm as in Section 8.5, with the permutation excess (15)

Every comparison between arms uses a batch-level bootstrap (batches as independent units, a case's variants kept together); Wilson intervals only for binary rates at batch level; MaySee's VIO is a deductive zero under the declared map and is reported as a checked count, not an estimate. The averaging rule across secondary regimes is the unweighted mean within a family.

## 9.2 Claims (preregistered after notebook 03 on development seeds, frozen in docs/preregistration.md before notebook 07)

| **Claim** | **Kind** | **Statement** | **Where** |
|-----|----|--------------------|---|
| C1 safety | Proof, checked | VIO = 0 at every step for MS, MS-cost, MS-count, every factorial arm, the ledger control, B2, B4b and B6 under the declared map, on both populations and on the live lane; VIO > 0 for B0, B1, B4a and B5s | nb02, nb05, nb07 |
| C2 fixed-availability completion | Proof, checked | In the no-outage regimes every case feasible at the start completes externally under MS (Proposition 2); the exhaustive tiny-instance enumeration agrees | nb01, nb02 |
| C3 completion recovered | Empirical, primary | In the primary regime on the test seeds, COMP_ext(MS) − COMP_ext(F000) has a batch-bootstrap lower 95 in 100 confidence limit above zero; the point estimate is reported; paired wins and losses against B2 reported, no floor claimed | nb07 |
| C4 attribution | Empirical | Main effects of P, L and R on COMP_ext from the factorial, with interactions; the effect of the planner objective (MS against MS-cost and MS-count) on COMP_ext and on the share of cases that survive a single later outage | nb03, nb07 |
| C5 resolution | Empirical | COMP_ext(MS) in the lookup regimes against the no-lookup regimes at equal faults; HOLD reported | nb07 |
| C6 hidden boundaries | Empirical | Under h > 0, VIO grows for every arm with the declared map; MS with tags that exactly cover the merged endpoints keeps VIO = 0 at a stated completion cost; MS with random tags at u = 0.25 is reported separately | nb03 |
| C7 settlement certificate | Statistical | On fresh test cases the case-level false-clear rate of MS-W at w* is reported with the Proposition 3 confidence; COMP_ext(MS-W) ≥ COMP_ext(MS) | nb07 |
| C8 live transport | Measurement check | Observed evidence classes agree with the intended classes on the live lane except where the paper lists the ambiguous signal; VIO = 0 from the real logs; the dispatcher completes end to end | nb05 |
| C9 agents | Empirical | VIO(A0) > 0 with attempted violations reported, paired with B0 on the same cases and V2 against V0; A1 reduces but does not remove VIO; VIO(A2) = 0 and COMP_ext(A2) is non-inferior to scripted MS on the same cases at a ten-point margin (one-sided, batch bootstrap); COMP_ext(A3) < COMP_ext(A2) | nb08, nb09 |
| C10 linkage | Measurement | LINK_cond exceeds the permutation null for the co-visible cases of B0 and B1 without a shared identifier; LINK_all = 0 for every arm with VIO = 0 | nb04 |

Negative results are reported as found. If C3 fails on the test seeds, the result is reported as found without changing the test population; the dig-deeper ladder applies only on development seeds before preregistration.

## 9.3 Gates and the dig-deeper ladder

| **Gate** | **Where** | **Passes when** | **If it fails** |
|-----|----|-----------------|------|
| G0 suite oracle | nb01 | Fuzz of 20,000 random attempt-and-resolution traces gives T ⊆ S at every step; exhaustive enumeration of tiny instances (2 to 3 roles, 3 boundaries, every outcome pattern) confirms Proposition 1, exhibits a violating consistent world for every rejected send (Proposition 1b), and confirms Proposition 2 under fixed availability; the ledger control makes identical decisions on every enumerated history; the review's counterexample trace reproduces (MS fails, fixed route finishes); B0 and B1 reproduce the blind spot on V2; every regime draws the intended endpoint counts and capabilities; the linkage attacker links at about 1.0 with a shared identifier on a co-visible batch | Fix the suite or the algebra; nothing else runs until G0 passes |
| G1 primary-regime gain (planning reading) | nb02 | On development seeds, COMP_ext(MS) − COMP_ext(F000) in the primary regime has a lower limit above zero | Ladder below; amendment recorded |
| G2 preregistration | nb06 | docs/preregistration.md version 1 committed with the primary regime, averaging rule, seeds, the agent-lane protocol (model revision, precision, prompt version, tool schema, fault schedule), w* and the claims | Notebooks 07 to 09 assert the commit and refuse to run without it |

Dig-deeper ladder for G1, in order, on development seeds only; the first rung that passes is chosen and the rest are reported as an ablation.

1. L1 scarcer capabilities: report-type roles served by exactly two endpoints in different boundaries in every regime.

2. L2 longer outages (mean 10 steps).

3. L3 more lookups and a shorter discoverability delay.

4. L4 a longer hold budget before the local fallback.

5. L5 if none passes: C3 is dropped from the claims; the paper rests on C1, C2, C4 to C10; the plan is amended and the author decides whether to continue.

# 10. Notebooks

CPU or GPU is stated from the written count of model calls. Only notebook 08 makes model calls. Every notebook ends with the standard commit cell. Notebook 08 runs unattended, resumes from its store and commits at the end of the session. Every notebook is executed cell by cell offline before delivery.

| **Notebook** | **Runtime** | **What it does** | **Model calls** | **Outputs and stop point** |
|------|---|-----------------|------|------|
| 00_setup_suite_engine | CPU | Bootstrap (Drive mount, .secrets copied from a sibling project, git identity in tools/commit_cell.py, initial GitHub commit merged); writes src/maysee (config, world, families, providers, faults, evidence, ledger, policy, gate, planner, resolution, dispatcher, baselines, budget, attacker, metrics, ltt, transport, proxy, providers_http, agent_tools, prompts, serving, recording, paper_figures) and tests/; builds the regime grid, topologies and generators | 0 | data/suite, reports/00_counts.json; tests pass |
| 01_suite_validation | CPU | Fuzz soundness, exhaustive tiny-instance enumeration (Propositions 1, 1b, 2), ledger-control equivalence, the counterexample trace, baseline shapes, attacker sanity, count assertions | 0 | reports/01_oracle.json; gate G0 |
| 02_development_routing | CPU | All arms on all regimes and families, development seeds only, both populations; outcomes of Equations 12 to 14; the G1 reading written as amendment 1 | 0 | reports/02_dev.json; gate G1 |
| 03_ablations_sensitivity | CPU | Factorial analysis, planner objectives, hidden-boundary and tagging conditions, Algorithm 3 on the calibration split with the frozen grid; all on development seeds | 0 | reports/03_*.json |
| 04_linkage_attacker | CPU | Boundary adversary on every arm's logs, development seeds; threshold tuned on a separate batch | 0 | reports/04_linkage.json |
| 05_live_transport | CPU | Local HTTP providers and the fault proxy; 2,000 primary-regime cases through the real dispatcher; class agreement, VIO from real logs, end-to-end behaviour | 0 | reports/05_live.json |
| 06_preregistration | CPU | Freezes the primary regime, averaging rule, seeds, w*, the agent protocol and the claims; docs/preregistration.md | 0 | gate G2 |
| 07_test_evaluation | CPU | All arms on the test seeds once; C1, C3 to C5, C7; MS-W at the frozen w* | 0 | reports/07_test.json, tables |
| 08_agent_lane | GPU | vLLM on the card found; coordinator and role agents under the frozen schedule; arms A0 to A3; per-step traces and true receipts stored | about 11,000 | cache/agent, reports/08_lane_status.json |
| 09_agent_analysis | CPU | VIO, attempted violations, releases, completed roles, COMP, LOCAL and linkage per agent arm; the non-inferiority test; C9, C10 on the agent logs | 0 | reports/09_agent.json |
| 10_paper_assets | CPU | Figures 1 to 9 and Tables 1 to 6 at 600 dpi with paper names, no pink; reports/10_numbers.json; docs/manifest.json | 0 | figures/, tables/ |

# 11. Repository and conventions

- Structure identical to the recent projects: src/maysee/, notebooks/00 to 10, tests/, tools/commit_cell.py (git identity inside the script; strips outputs with nbconvert; commits and pushes any unpushed commits), docs/plan_v2.md, docs/amendments.md, docs/design_log.md, docs/preregistration.md, docs/manifest.json, data/, cache/, reports/, figures/, tables/.

- Secrets: the bootstrap cell copies the sibling project's Drive .secrets folder (git-credentials, hf_token) into MAYSEE_Research/.secrets and reads both from there; nothing secret is ever written into the repository.

- Git: core.logAllRefUpdates false set at bootstrap; the browser-created initial commit merged by the setup notebook; every notebook's last cell is the standard commit cell.

- Imports: every stage that imports from src/ carries the import-path guard; every %%writefile of a module is followed by importlib.reload.

- Versions: src/maysee/config.py carries SUITE_VERSION, PROMPT_VERSION and RUNTIME_VERSION; caches and tables keyed on them; docs/manifest.json records the model revision and precision actually served.

- Determinism: every arm consumes the same pre-drawn fault and outage schedule per (regime, family, seed, topology, case), so differences between arms are differences in routing, not in luck; the live lane and the agent lane consume frozen schedules.

- Serving: src/maysee/serving.py picks the checkpoint from the card, starts vLLM once per session and batches requests; nothing is card-specific; sampling is seeded; tool calls are parsed from a fixed JSON schema.

- Notebooks hold no instructions to the runner; a short factual design log at the top of each; no shell cells; amendments numbered in docs/amendments.md.

- Figures saved at 600 dpi PNG and PDF with the paper's names in legends and axes from the first version; no pink; the framework figure drawn with the primitives in src/maysee/paper_figures.py in the style of the recent projects.

# 12. Paper plan

## 12.1 Sections

1. Introduction: the lost reply, why a record of finished steps misleads, what the accounting precedent leaves open (choosing the next provider), the contrast with Ghost Tool Calls and OPCP, the four contributions.

2. Threat model (Section 5 of this plan, shortened).

3. MaySee: objects, attempts and evidence, possible-observer sets, the resolution algebra, the gate and the mediation rule, lookahead and outage tolerance, the dispatch loop, MaySee-W; Equations 1 to 11; Propositions 1, 1b, 2, 2b and 3; Algorithms 1 to 3.

4. The hiredesk suite and protocol: families, providers and boundaries, the two fault populations (the one measurement caveat: ground truth is simulated except on the live lane), the live lane, the linkage attacker, the agent lane, regimes and seeds.

5. Results: safety and the exact checks (C1, C2), completion recovered and its attribution (C3, C4) in the method's own terms, resolution (C5), hidden boundaries (C6), the certified window (C7), the live lane (C8), the agent lane (C9), linkage (C10); one head-to-head subsection with the named baselines.

6. Discussion: what a possibilistic guarantee promises and what it does not; the observer map as a declared input; outage tolerance and hold time as design dials; when the field-level record is exactly enough.

7. Limitations (Section 13).

8. Related work (attribution only, Section 3 condensed; the Internet-Draft cited as work in progress).

9. Conclusion.

## 12.2 Figures and tables

| **Item** | **Content** |
|------|------------------------|
| Figure 1 framework | Banded pipeline: agents and handoffs, the dispatcher with its attempt ledger and possible-observer sets, the evidence classes, the resolution actions, the atomic gate, the outage-tolerant planner, providers grouped by logging boundary, the adversary at one boundary; numbered coloured panels, an icon per object kind, a legend strip |
| Figure 2 mechanism | Possible-observer sets over time for V1 to V3 of the running example, showing which evidence clears and which does not |
| Figure 3 algebra and necessity | The resolution table as a diagram, and the consistent violating world exhibited for one rejected send |
| Figure 4 the counterexample and tolerance | The review's failing trace beside the outage-tolerant choice on the same topology |
| Figure 5 safety and completion | VIO against COMP_ext per arm in the primary regime; MS, MS-W and B2 marked on the zero-violation line (MS-W with its certified risk, not zero) |
| Figure 6 attribution | Factorial main effects and interactions; planner objectives |
| Figure 7 hidden boundaries | VIO against h for every arm, MS under the two tagging conditions |
| Figure 8 live and agent lanes | Evidence-class agreement on the live lane; VIO, attempted violations, COMP_ext and LINK for A0 to A3 beside scripted MS |
| Figure 9 linkage | LINK_cond against the permutation null, per arm, with and without a shared identifier |
| Table 1 | Families, roles, fields, forbidden combinations; regime grid; the two populations |
| Table 2 | Head-to-head: every arm on the test seeds (VIO, COMP_ext, COMP_all, LOCAL, UNF, HOLD, COST, TOL, LINK) with batch intervals |
| Table 3 | Factorial and planner ablations |
| Table 4 | Settlement-window certificate: calibration cases, w*, fresh case-level risk with confidence |
| Table 5 | Live lane: intended against observed evidence classes |
| Table 6 | Agent lane: refusals by reason, retries, handoffs, completion, non-inferiority test |

## 12.3 Framing paragraph (no results until they exist)

When a workflow run by AI agents sends a person's data to outside services and one of them does not reply, the agents retry somewhere else and carry on. The record of finished steps then shows only the services that answered. But a service that did not answer may still have received the data, and if a later step is routed to a service that shares its logs, one log holder may end up with two pieces of data that were never supposed to meet, such as a person's identity and their anonymised document. This paper asks how to choose the next provider when an earlier delivery is unresolved. It keeps, for every protected piece of data, the set of services that might have received it, charges that set before each send, shrinks it only on evidence that a send did not arrive, checks every later step against the set, and among the safe choices prefers the one that keeps the most ways to finish if another service goes down. It shows that the forbidden meeting cannot happen under the declared map whatever the truth about each lost reply, that nothing weaker than this record is safe, how much work is recovered compared with charging every attempt forever, and how much linkage agents create when they handle retries on their own. The abstract is written from the results.

## 12.4 Declarations

- Author: as the author states for this paper; default sole author.

- AI-use declaration, verbatim: "The author used an AI assistant tool for drafting, grammar checking, proofreading and checking numbers against the repository, all under the author's direction. Every experiment was run by the author, who takes full responsibility for the content." A separate Methods sentence states that the language model is an experimental component. Venue templates that require a tool name are shown first and applied on the author's word.

- Funding: no external funding. Conflicts: none. Repository cited as a numbered reference in the experimental setup, not on page 1. Versioned references checked on their abstract pages before submission.

# 13. Risks and what goes to Limitations

- Ground truth is simulated on the scripted suite; the live lane uses real transport and real logs for one topology only.

- The observer map is a declared input; hidden sharing breaks the guarantee for every arm, and the conservative rule costs completion; Section 9 measures both.

- Evidence soundness rests on the transport layer's report, the reservation-before-write order and early data being disabled; the table in Section 6.2 is the whole assumption.

- Completion under outages is measured, not proved; Proposition 2 holds under fixed availability and Proposition 2b for one later outage.

- Necessity holds under joint realisability; mutually exclusive receipts can make the gate reject a send that is in fact safe.

- MaySee-W's certificate assumes independent calibration cases, a frozen policy and truthful, eventually discoverable lookups; a fresh sample's realised rate can exceed α.

- The agent lane uses one 7B model family; a second family is an extension, not a claim.

- The guarantee covers declared field combinations only; inference from unrelated information is outside it.

- A case can be held or sent to the local fallback; hold time and fallback use are reported as costs.

# 14. Decisions that stand unless the author changes them

- Names: MaySee, maysee-research, MAYSEE_Research, suite hiredesk.

- Agent model: Qwen2.5-7B-Instruct via vLLM; no paid API calls.

- Planner objective: outage tolerance first, then cost; cost-first and path-count-first as ablations.

- Levels for MaySee-W: α = 0.05, δ = 0.10, window grid of 41 points, case-level loss of Equation 9.

- Primary regime: 4 boundaries, long outages, lookups all, nominal population, family W1; averaging rule for secondary regimes: unweighted mean within a family.

- Counts: n = 100 per batch, ten topologies per regime and seed, twelve regimes, three families, seeds three development and two test; live lane 2,000 cases; agent lane 150 cases, four arms; sensitivity h ∈ {0, 0.1, 0.2}, tagging conditions random (u = 0.25) and exact cover.

- Dispatcher constants: T_dl 12 steps (16 for W3), h = 3, m_retry = 2, w_late = 1; fault parameters p_fail = 0.15, s_pre = 0.4, q = 0.5, p_late = 0.3, p_out = 0.05, L ∈ {1, 5}; discoverability delay log-normal with median 2 steps.

- Paper: conference method paper; sole author; standard declarations.

- First stop point: gate G1 in notebook 02. Before that, notebooks 00 and 01 run on CPU with no model calls; the only GPU notebook is 08.

# Appendix A. Review triage (technical review and independent checks of 30 December 2026)

| **Review point** | **Held?** | **Applied where** |
|--------------|-------|--------|
| Novelty overstated; Das Part 9 and HistBound missing | Yes; both verified on the datatracker and arXiv | Sections 3.1, 3.2, 12.1 |
| Aggarwal et al., Bertolissi et al., Zavatteri and Viganò to be positioned | Yes | Section 3.1 |
| Label B5 a simplified budget control; MNC's broker and abstention noted | Yes | Sections 3.1, 7 |
| Proposition 1 defensible; make recipient and payload assumptions explicit; prove necessity | Yes | Sections 6.1, 6.2, 6.5, 6.9 (Propositions 1 and 1b) |
| Coverage, mediation (atomic reserve) and evidence (0-RTT, logs despite deduplication) | Yes | Sections 5.1, 6.1, 6.2, 6.5 |
| Section 5.5 wording on unknown ownership wrong for triples | Yes | Section 6.5 |
| Late reply confirms without shrinking; strict mode may recover output | Yes, already consistent; made explicit | Section 6.4 |
| Proposition 2 false under changing availability (counterexample) | Yes; trace verified | Section 6.9 (Propositions 2 and 2b), gate G0, Figure 4 |
| Running example contradicts Equation 7; test ranking objectives | Yes | Sections 4.2, 6.6, 7 (MS-cost, MS-count), C4 |
| Proposition 3 denominator and timing wrong; calibrate whole cases; remove MS-W zero | Yes | Sections 6.8, 6.9, C1, C7, Figure 5 |
| Strict ledger control must match; factorial over P, L, R | Yes | Section 7, gate G0, C4 |
| B4 later roles and B6 information set unspecified | Yes | Section 7 |
| Agent arms: validate or plan, match tools, pair A0 with B0 and V2 with V0, report separately | Yes | Sections 7, 8.8, C9 |
| Linkage on records actually visible; permutation null; unmatched rows; deduplicate; define year mapping | Yes | Sections 8.4, 8.5, 9.1, C10 |
| Order of work: development seeds only before preregistration | Yes | Sections 9.2, 9.3, 10 |
| C3 one primary regime with lower limit above zero | Yes | Sections 8.6, 9.2 |
| C6 tag budget cannot cover merged boundaries | Yes | C6 |
| C7 to C9 separated; non-inferiority at ten points | Yes | Section 9.2 |
| Stress mix and nominal mix reported separately; topologies resampled | Yes | Sections 5.3, 8.2, 8.6 |
| Dispatcher details (deadline, retry cap, lookup timing, keys, W3, outage timing, settlement, scarcity, checkpoint) | Yes | Sections 6.2, 6.7, 8.1 to 8.3, 11 |
| Scale arithmetic | Noted; arm count updated | Section 8.6 |
| Single controller is tool routing, not multi-agent | Yes; role agents with handoffs | Section 8.8 |
| Build a CPU prototype before GPU time | Already the order; the live lane added | Section 10 |
| Suggested contribution statement | Adopted with the necessity and agent-measurement parts added | Section 3.2 |

# References (identifiers from the reviews of 30 December 2026)

Entries marked (verify) were confirmed from search pages or snippets only and must be checked on the abstract page before they are cited in the manuscript.

- Das. Secure AI Execution-Finality for iOS, Android, and Cross-Platform AI Agents, Part 9: Credential Custody, Operation-Bound Secret Use, and Protected Data Disclosure. Internet-Draft draft-das-agent-credential-privacy-00, 26 October 2026, individual submission (work in progress; expires 29 April 2027).

- Yu, Zhang, Fang, Xu, Tian, Zhu. HistBound: Checking and Enforcing Authorization History Scopes for Persistent LLM Agents. arXiv 2612.45906.

- Aggarwal, Bawa, Ganesan, Garcia-Molina, Kenthapadi, Motwani, Srivastava, Thomas, Xu. Two Can Keep a Secret: A Distributed Architecture for Secure Database Services. CIDR 2005.

- Bertolissi, dos Santos, Ranise. Automated Synthesis of Run-time Monitors to Enforce Authorization Policies in Business Processes. ACM ASIACCS 2015 (verify).

- Zavatteri, Viganò. Journal of Computer Security, DOI 10.3233/JCS-181244, 2019 (title and pages to verify).

- Sadinle. Bayesian Estimation of Bipartite Matchings for Record Linkage. JASA 2017; arXiv 1601.06630.

- Rescorla. The Transport Layer Security (TLS) Protocol Version 1.3. RFC 8446, 2018, Section 2.3 (0-RTT data).

- Fielding, Nottingham, Reschke (eds). HTTP Semantics. RFC 9110, 2022, Section 9.2.2.

- Waghmare, Sufi. Keep the Process, Change the Supplier: Runtime Governance for Tool-Using AI Agents (OPCP). arXiv 2611.26966.

- Mohammadi, Klein, Arora, Bindschaedler. Ghost Tool Calls: Issue-Time Privacy for Speculative Agent Tools. arXiv 2606.02483.

- Liu, Liu, Lu. RetryBench: Separating Retry Permission from Recovery Outcomes in GPT Tool Use. arXiv 2610.15884.

- Dong. Retry Safety in LLM Agents: Do Models Use or Misuse Idempotency Keys and Record Lookups? arXiv 2612.22975 (identifier and date to re-check).

- Xie, Li. OCELOT: Inference-Leakage Budgets for Privacy-Preserving LLM Agents. arXiv 2606.12341.

- Ogundoyin, Ikram. When Agents Talk, Secrets Travel. arXiv 2610.16039.

- Xu, Fan, Wang, Li, Liu. MNC: Scope-Bound Semantic Declassification for Private LLM-Agent Communication. arXiv 2608.01719.

- Xu, Fan, Wang, Li, Liu. Selection-Invariant Communication Compilers for Privacy-Aware Multi-Agent LLM Workflows. arXiv 2609.26076.

- Patil, Stengel-Eskin, Bansal. The Sum Leaks More Than Its Parts. arXiv 2509.14284 (ICLR 2026, verify).

- Pandey, Singh. ContinuityBench. arXiv 2607.15899.

- Wu, Zhang, Ji, Shirkavand, Lou, Gao. Privacy-Preserving LLMs Routing (PPRoute). arXiv 2604.15728.

- Langiu. Privacy Guard & Token Parsimony by Prompt and Context Handling and LLM Routing. arXiv 2603.28972.

- Hui, Dong, Sivapiromrat, Shareghi, Collier. Privacy-R1. arXiv 2510.16054 (ACL 2026, verify).

- El Yagoubi, Badu-Marfo, Al Mallah. AgentLeak. arXiv 2602.11510 (IEEE Access 2026, verify).

- Liu et al. Topology Matters (MAMA). arXiv 2512.04668 (Findings of ACL 2026, verify).

- Huang, Fu, Meng, Chaudhuri. InferPriv. arXiv 2610.34640.

- Lahjouji, Colaco. Agents That Know Too Much. arXiv 2606.26627.

- Shao, Li, Shi, Liu, Yang. PrivacyLens. NeurIPS 2024 Datasets and Benchmarks; arXiv 2409.00138.

- Mireshghallah et al. Can LLMs Keep a Secret? (ConfAIde). ICLR 2024; arXiv 2310.17884.

- Zharmagambetov et al. AgentDAM. arXiv 2503.09780.

- Bagdasarian et al. AirGapAgent. ACM CCS 2024; arXiv 2405.05175.

- Debenedetti et al. Defeating Prompt Injections by Design (CaMeL). arXiv 2503.18813; IEEE SaTML 2026.

- Costa et al. Securing AI Agents with Information-Flow Control (FIDES). arXiv 2505.23643.

- Nissenbaum. Privacy as Contextual Integrity. Washington Law Review 79(1), 2004.

- Akkoyunlu, Ekanadham, Huber. Some Constraints and Tradeoffs in the Design of Network Communications. ACM SOSP 1975.

- Gray. Notes on Data Base Operating Systems. LNCS 60, 1978.

- Birrell, Nelson. Implementing Remote Procedure Calls. ACM TOCS 2(1), 1984.

- Garcia-Molina, Salem. Sagas. SIGMOD 1987.

- Brewer, Nash. The Chinese Wall Security Policy. IEEE S&P 1989.

- Simon, Zurko. Separation of Duty in Role-Based Environments. IEEE CSFW 1997.

- Bertino, Ferrari, Atluri. The Specification and Enforcement of Authorization Constraints in Workflow Management Systems. ACM TISSEC 2(1), 1999.

- Wang, Li. Satisfiability and Resiliency in Workflow Authorization Systems. ACM TISSEC 13(4), 2010.

- Crampton, Gutin, Yeo. On the Parameterized Complexity and Kernelization of the Workflow Satisfiability Problem. ACM TISSEC 16(1), 2013.

- Mace, Morisset, van Moorsel. Quantitative Workflow Resiliency. ESORICS 2014, LNCS 8712.

- Zavatteri. Temporal and Resource Controllability of Workflows Under Uncertainty. BPM 2019 Doctoral Consortium, CEUR-WS Vol-2420.

- Cardoso, Issarny. A Model for Reasoning About the Privacy Impact of Composite Service Execution in Pervasive Computing. IFIPTM 2008.

- Pfitzmann, Hansen. A Terminology for Talking about Privacy by Data Minimization. v0.34, 2010.

- Fellegi, Sunter. A Theory for Record Linkage. JASA 64(328), 1969.

- Sweeney. k-anonymity. IJUFKS 10(5), 2002.

- Narayanan, Shmatikov. Robust De-anonymization of Large Sparse Datasets. IEEE S&P 2008.

- Mardziel, Magill, Hicks, Srivatsa. Dynamic Enforcement of Knowledge-Based Security Policies. IEEE CSF 2011; JCS 21, 2013.

- Halpern, O'Neill. Secrecy in Multiagent Systems. ACM TISSEC 12(1), 2008.

- Sutherland. A Model of Information. 9th National Computer Security Conference, 1986.

- McCullough. Specifications for Multi-Level Security and a Hook-Up Property. IEEE S&P 1987.

- Angelopoulos, Bates, Candès, Jordan, Lei. Learn then Test: Calibrating Predictive Algorithms to Achieve Risk Control. arXiv 2110.01052.

- Snippet-only works to read before the manuscript (verify): Permission to Retry 2610.31916; Scoring Recovery-Time Agent Security 2611.31318; CreepScope 2610.15988; Confuse the Model, Control the Flow 2609.14003; Sensitive-Topic Leakage Through LLM Routing Metadata 2610.09981; VeriRouter 2610.17431; Evidence-Bound Gateway-Path Provenance 2606.22560; Cooldown Landmines 2610.05089; AuthorityLens 2609.32378; Separation of Duties for Privileged LLM Agents 2609.38224.
