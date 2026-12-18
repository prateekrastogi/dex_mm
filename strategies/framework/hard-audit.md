# Hard strategies compared in pairs

The [catalogue](../catalogue.md#strategies) has 20 Hard strategies. The tables below cover all 190 pairs within Hard and 800 against Easy and Medium. The [Easy audit](easy-audit.md#structural-comparisons) covers 190 more and the [Medium audit](medium-audit.md#pairs) covers 590.

The [pair tables](#pairs) separate two questions. Could one dealer reproduce the other's policy by fixing parameters, taking a limit or simplifying the calculation? On which funded opportunity would a dealer choose one over its closest alternatives? Of the 990 pairs, 18 have a listed preference in both directions, 41 in one direction and 931 in neither. The 77 comparisons consist of 60 choices by Hard strategies and 17 earlier choices tested again with the implemented Hard controls. A pair with two preferences uses two different experiments.

## What distinguishes the decisions

Fix what each desk can observe before committing, which positions it can fund and which actions can affect the next trade. Two histories giving a desk identical inputs force the same conditional distribution of its next order at every parameter setting. Equality survives passage to a limit. Likewise a forbidden action retains zero probability. For example, even perfect foresight of a shipment's cost cannot give a dealer without transfer authority the ability to deliver a share. Adding a book, remembering another transaction or seeing an observation one decision sooner changes those rights.

Check the reverse direction as well. H05 can move stock between two ready locations before a sale. H03 can split a disposal over two simultaneously live queues after a paid intake. Zero transit time in H05 gives neither a second bundle nor permission to keep selling after the first positive sale. Setting the disposal size in H03 to one never lets it deliver an existing share without a trade. Their shared spot prices do not make one a simpler way to earn the other's concession.

The test also applies when two strategies both use an estimate. H02 learns from entering an order. H09 can update on a date when the dealer has no permission to enter. H08 can conceal which of two sizes it will send even conditional on the entire public record. Estimating a parameter more precisely in any one of these procedures cannot create the missing observation or the right to make a fresh private draw. The tests found no pair requiring a merger.

## Where the preference holds

Each row uses the same capital and physical opportunities for all participants in that row. Amounts are in tick-lots unless otherwise specified. A larger score or a smaller loss is preferred. The linked sections derive the full inequalities in regime numbers and the conditions for positive paid edge. An enlarged rival can receive free orders, extra observations, more size or a free final mark. Beating its optimum then suffices for the more restricted policy. Changing the information or mandate beyond that enlargement can reverse the comparison.

The **Common** table answers a different question. It includes the risk of holding endowed assets when a customer service is absent. A zero trading rate on Common cannot establish a strict advantage. Optional markets are local to the named policy. In particular, *Costly delay* in H03 concerns a disposal across queues, while *Costly delay* in H10 prices a hedge after an opportunity to offset internally.

| Rule | Common service within this comparison | Evidence and scope |
|---|---|---|
| [H01](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#11-neighbours-and-when-to-choose-it) | Closing appointment of a 720 s window, 500 each. Maximize gain less 16 times the probability of a dated drawdown above nine, divided by 500. | At identical closing wealth and marks the earlier high can halve both quotes. Maker and mixed beat M01, M09 and E16 by at least $111/1024$ **before** division, even granting the rival free service. Reading the earlier execution sequence from the tape invalidates the bound. |
| [H02](../hard/H02-buying-information-with-a-small-firm-quote.md#11-neighbours-and-when-to-choose-it) | One Selective demand visit, 100 each. Maximize gain after the quadratic news charge. | For late passive reach $p$ from 1/2 to 7/8, mixed beats a dealer pooling nonfills (M02), limited to one lot (M16), or using a common positive size (H09). At $p=3/4$ the respective scores are 2.23886 against 1.83237, .11670 and 2.22846. A private choice of role with different size caps can defeat the last restriction. |
| [H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it) | Durable bids, 900 each over 240 s. Minimize the chance of missing the deadline conditional on the same paid two-lot intake. | Within $1/64$ of the two survival probabilities $1/2,3/4$, mixed succeeds with probability at least $47/64$. Even after optimal review, a fixed location (M03) or at most one new child per release (M05 or M06) reaches at most $41/64$. The passive intake occurs with probability $49/64$. |
| [H04](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#11-neighbours-and-when-to-choose-it) | One 240 s spot visit, 450 each. Minimize the expected exponential loss on operating gain relative to retaining the same two shares. | Vary activity within $1/80$ of each preset. Mixed beats a dealer with prices alone (E13), prints alone (E15) or the better of those sources without a leader (M07). The smallest excess loss for prints alone exceeds .00087244. Revealing marked equity or a clean anchor can break the comparison. |
| [H05](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#11-neighbours-and-when-to-choose-it) | One share, 400 each, 240 s visits with local restoration. Minimize the growth factor of exponential loss across visits. | Within .003 of each of six probability inputs all three modes beat the best nonshipping mixed menu available to M05, M06 or H03. The [smallest gap](metrics.md#how-far-can-the-market-inputs-move) exceeds .00066472. A second share already funded elsewhere changes the opportunity. |
| [H06](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#11-neighbours-and-when-to-choose-it) | One Exposed hedge hour, 65,536 per book. Minimize expected exponential loss on both accounts. | For immediate short availability from $125/128$ to one and any second-lot eligibility, mixed beats a P1-only opening (M08), a hedge that must follow a client fill (H10) and a first order independent of the basis (M10). At $63/64$ the losses are .820509, .854467 for either of the first two rivals, and .835358 for the third. A fully informed enlarged rival can reach .726841. |
| [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#11-neighbours-and-when-to-choose-it) | One hour on both client books, 262,144 each. Maximize expected marked gain after charging the covariance risk of the whole portfolio at both shocks. | Against a hedge needing a B fill (M10), spot only (M11) and a short-only P1 opening (H06), mixed wins above correlation $7811632640/14589600597$ on Overlapping risks and for $0\le\rho<1$ on the other two markets. [Two-way P1 authority](metrics.md#when-does-a-second-paying-customer-justify-joint-pricing) for two lots from flat would beat one-lot H07. |
| [H08](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#11-neighbours-and-when-to-choose-it) | A fresh Competing exposures account, 4,096 each over one hour. Maximize the worse of two expected scores after charging variance on the net position. | Activity from 5/8 to 7/8. At 3/4 the guarantees of maker and mixed are 7.567937 and 7.632461 before capital division. The one-sided optimum (H02) is 3.666953, public prices (M02) give 7.498792 and public sizes (H09) give 7.487122. The common adverse law must precede revelation of the order. |
| [H09](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#11-neighbours-and-when-to-choose-it) | First funded opening on Shallow retreat, 4,096 each. Maximize paid gain less the news variance charge on the actual allocation. | From 5/8 to 7/8 activity, mixed gains $3945465x/67108864$ over the best decision from the reduced history. Entry reports (M16), private tests unavailable before opening (H02) and a private lottery (H08) cannot recover the first disposal outcome. Retaining the earlier ladder, its refresh or a forecast encoding either one can invalidate the test. |
| [H10](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#11-neighbours-and-when-to-choose-it) | One hour on the supplier and client books, 65,536 per wallet. Maximize paid income less both exposure charges. | Activity from 5/8 to 7/8 and positive recovery through one, with each preset response. One successful purchase date (H06) includes the menus requiring a new client fill (M10) or no spot hedge (M18). Mixed improves on the best such date by .049698, .195148 and .011810 at the centres. In the last two cases [less risk compensates for less cash](metrics.md#what-is-a-second-hedge-date-worth). |
| [H11](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#11-neighbours-and-when-to-choose-it) | Residual sale, 4,096 per dealer. Compare positive hourly Sharpe rates in units per square root second. | With $0<u<1$, $1/2\le s\le3/4$ and $w$ at 0, 1/8 or 1/4, maker beats the one-lot alternatives E03 and M18 and the prescribed two-level menu of H08. At $u=1/2$, the [respective rates](metrics.md#what-the-second-dealer-can-change) are .0081330701, .0076144534 and .0074799177. Allowing H08 to replace levels 1 and 2 with 2 and 4 would admit the winning order pair. |
| [H12](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#11-neighbours-and-when-to-choose-it) | One Opposite depth hour, 40,960 each including two endowed shares. Maximize expected operating cash less the variance charge on the shares held through news. | In the stated pressure, refill and activity ranges, mixed takes one against one and joins for the full clip against three. M03, M04 and E10 cannot raise the probability of a full join with opposite size alone. The [advantage survives partial adjustment](#how-much-must-a-queue-decision-respond-to-depth) even with one share and optimal exits for everyone. |
| [H13](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#11-neighbours-and-when-to-choose-it) | One two-hour Thin sample visit, 73,728 each. Maximize expected cash less the residual news charge, divided by capital. | Over the stated box, mixed beats any opening independent of the earlier volume (M08, M17, H10) by at least $491517/4194304$ before division. Even at one lot the gap is at least $7497/524288$. A [noisy subtotal](#how-reliable-must-the-volume-report-be) can recover part of the gain. |
| [H14](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#11-neighbours-and-when-to-choose-it) | One Scarce refill visit, 65,536 each including two fee units. Maximize expected gain less the stock news variance charge. | Mixed beats M12, M13 and H05 by at least $69915/2097152$ on the stated rectangle. The [two decisions](#when-do-both-fee-wallet-decisions-pay) are how to buy a replacement at the observed price and how much stock to request after settlement. |
| [H15](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#11-neighbours-and-when-to-choose-it) | One Expensive residue visit, two accounts of 65,536 each. Maximize gain less the conditional news variance charge. | Mixed beats advance assignment of the remaining sales by M11, H03 or H07 for either initial allowance. Even [occasional permission to revise](#when-is-a-chance-to-reassign-a-sale-worth-paying-for) leaves a strict gap. |
| [H16](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#11-neighbours-and-when-to-choose-it) | One Responsive pair hour, 262,144 each. Maximize paid gain less the common news variance charge on the final mismatch. | For B costs two or five and $0\le\rho\le3/4$, mixed beats either one scheduled reduction (E13, H06) or [simultaneous opening choices](#when-can-both-reversals-respond-to-the-price) with both reductions flexible (H07). |
| [H17](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#11-neighbours-and-when-to-choose-it) | One Rising margin hour, 163,840 including 4,096 accessible. Maximize paid gain less the terminal innovation variance charge. | Mixed beats a common opening for both contract counts (M09, M11, H01) by at least $1685397/16777216$ on the stated box. The [count's value](#when-does-the-contract-count-change-the-first-order) can vanish even if creation still increases margin. |
| [H18](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#11-neighbours-and-when-to-choose-it) | One Durable limits hour, 163,840 per book. Maximize gain less the variance charge on aggregate exposure to news. | The mixed pair beats a single opening location (M05, M06) by at least $2080385/2097152$. It beats a two-lot target (H03) by $422163/2097152$ or more. Even an [average limit of three](#how-many-lots-must-the-dealer-be-allowed-to-offer) leaves a margin of at least $24129/2097152$. |
| [H19](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#11-neighbours-and-when-to-choose-it) | One Changing access hour with 163,840. Minimize expected exponential loss on the funded gain. | The initial two-share bid changes which sellers cross and which post. Even granting E03, M02 and H02 [perfect hindsight](#can-information-replace-a-second-opening-lot) and free trading, their one-lot first order leaves a loss gap above .02101892 throughout the stated region. |
| [H20](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#11-neighbours-and-when-to-choose-it) | One Balanced transfers hour, 327,680 each. Minimize expected exponential loss on gain after sales and restoration. | A sale can make the parent release a second child. H20 beats E19, E14 and E18 under the one-purchase restriction even with all commissions and tickets waived for the rival. Allowing [three shares in total](#how-valuable-is-the-fourth-share) and free tickets still leaves a gap above .00239116 with ordinary execution fees. |

Two examples make the information tests reproducible from the policies. The codes and histories use the individual entries’ notation.

* On [Strong public signal](#h04-against-easy-medium-and-later-hard-entries), hold the current centre at 100 and the first print positive. With earlier centre 100, H04 mixed chooses code 1, a midpoint bid. With 101 it chooses code 3, taking the ask. The old tick changes the value inside the rounding cell. It leaves the likelihood of the print unchanged. On Thin immediate depth, with earlier centre 101 and two positive prints, maker repeats its bid after a miss and stops adding after a fill.
* On [Shallow retreat](#h09-against-easy-medium-and-later-hard-entries), encode a validated cue and label as $2b+y$. With current cue zero and second record zero, switching the first record from zero to one moves the forecast from $25/104$ to $121/296$. The mixed ticket changes from taking two to posting two. With second record two the same switch moves it from $175/512$ to $337/512$. The immediate quantity now falls from two to one. A forecast error bound for the public label alone cannot be read as a bound on trading losses.

## Earlier choices checked against the Hard policies

All 17 earlier preferences survive under the following restrictions. They use the earlier strategy's own horizon, capital and loss. A bound on a more capable rival remains useful when the unmodified Hard strategy would simply stay out of an unsupported market. No earlier trading policy changes in this audit.

| Earlier choices | Rights retained in the comparison | What would change the result |
|---|---|---|
| [E05](../easy/E05-inventory-release-at-two-distinct-thresholds.md#11-neighbours-and-when-to-choose-it), [E16](../easy/E16-sizing-exposure-from-realized-mark-variance.md#11-neighbours-and-when-to-choose-it), [M01](../medium/M01-inventory-opportunity-cost-at-a-reflecting-cap.md#11-neighbours-and-when-to-choose-it), [M09](../medium/M09-marginal-exposure-at-a-maintenance-mark-boundary.md#11-neighbours-and-when-to-choose-it) over H01 | The [four account replays](metrics.md#testing-the-earlier-preferences-against-h01) distinguish last fill direction, variation while flat, inventory-dependent prices and announced maintenance. Dated equity and service status alone cannot recover these decisions. | E05 needs zero ticket charges on the indistinguishable prefixes. E16 requires size fixed before the excursion. M01 allows arbitrary withdrawals on a fixed price calendar. M09 requires sizing independent of maintenance at unchanged initial margin. |
| [M02](../medium/M02-pricing-the-mix-of-forced-and-informed-hits.md#11-neighbours-and-when-to-choose-it) over H02 | [Forced pressure](metrics.md#earlier-pressure-comparison) is known to M02 before the sole opening. The probe dealer's pricing inputs jointly leave the sign fair and give no extra information on type, size or move given that sign. | Even with a fair sign, [identifying the customer type](metrics.md#what-if-the-dealer-can-identify-a-forced-customer) independently on one in five normal visits can beat M02 in its example. A test response after commitment is too late. |
| [M03](../medium/M03-retention-of-earned-price-time-priority.md#11-neighbours-and-when-to-choose-it), [M05](../medium/M05-executable-replacement-at-a-funded-second-book.md#11-neighbours-and-when-to-choose-it), [M06](../medium/M06-location-of-a-single-customer-liquidity-commitment.md#11-neighbours-and-when-to-choose-it) over H03 | In the [queue comparisons](metrics.md#earlier-queue-and-venue-comparisons) there is no two-sided origination right for M03's rival, mandatory completion after the M05 purchase and at most one signed lot against M06. | Issuing both fresh sides removes the single-direction restriction. Replacing a strict completion priority with a finite bonus can make the riskier M05 sale preferable. |
| [E13](../easy/E13-providing-liquidity-against-reversion-of-the-marked-asset.md#11-neighbours-and-when-to-choose-it), [E15](../easy/E15-trading-a-local-concession-against-the-published-contract-mark.md#11-neighbours-and-when-to-choose-it), [M07](../medium/M07-predictive-transmission-from-a-related-book.md#11-neighbours-and-when-to-choose-it) over H04 | The [local histories](metrics.md#testing-the-earlier-preferences-against-h04) must hide the opening anchor, the native mark or enough of the leader move respectively. Restrict all information jointly, including the identity of an instrument and the dealer's own balances. | An intermittent exact disclosure with the same average accuracy as a noisy signal can beat E13 maker. Marked equity reveals E15's sign. Even the latest B1 price alone violates M07's bound on the information available to a rival. |
| [M05](../medium/M05-executable-replacement-at-a-funded-second-book.md#11-neighbours-and-when-to-choose-it) over H05 | The [two appointments](metrics.md#when-does-the-maker-need-the-other-location-to-buy-a-share) start with stock at both sites and no final restoration. Applying the H05 objective there makes a sale profitable even if the first purchase failed. The earlier loss charges for a missing share. | Adding mandatory local replacement can make a transfer helpful. Shortening the transfer alone cannot improve on M05 under the original obligations. |
| [M08](../medium/M08-funding-entitlement-at-the-settlement-cutoff.md#11-neighbours-and-when-to-choose-it) over H06 | With 10,000 split before the fixing sign, [reserving 8,192 for spot](metrics.md#can-the-spot-leg-overturn-m08-on-its-own-funding-calendar) leaves at most 1,808 for P1, short of the 3,276.8 needed for two contracts. Even a conditional spot trade leaves an excess loss above .00600639. | An incoming spot customer, another eligible contract or funding one leg out of the other changes the menu. |
| [M10](../medium/M10-whole-lot-factor-hedge-after-an-inventory-fill.md#11-neighbours-and-when-to-choose-it), [M11](../medium/M11-allocating-shared-cash-to-two-simultaneously-funded-bids.md#11-neighbours-and-when-to-choose-it) over H07 | The [two customer replays](metrics.md#do-paid-customer-orders-displace-a-hedge-or-a-pooled-bid) preserve the ban on paying for a standalone losing hedge. On M11's market there is no paying P1 customer. B spot alone loses across the probability cube. | At sufficient customer attendance an offset can beat M10's paid hedge. Granting the H07 rival A spot access in M11's comparison enlarges its menu and restores the original threshold for that stronger rival. |
| [E06](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#11-neighbours-and-when-to-choose-it) over H09 | The [level split](metrics.md#does-the-learning-rule-preserve-earlier-preferences) is hidden from the size choice. Four displayed lots leave one or two after the larger level is lost. A common affirmative size still loses with free withdrawal and role changes. | A proxy for the split, an ability to vary that size with a private role change or several prices per side can remove the bound. |
| [M10](../medium/M10-whole-lot-factor-hedge-after-an-inventory-fill.md#11-neighbours-and-when-to-choose-it) over H10 | The [factor service](metrics.md#when-should-the-dealer-keep-the-earlier-mandate) offers one B opportunity outside H10's trading rights. Even with free removal of A risk, the single P1 customer pays at most one tick above the mark. | A B trading right or independent additional A customers change the bound. Each initial share must still be marked on every path. |

### When should the first dealer give up a firm one-sided quote?

The H11 comparisons hold the opportunities of [Residual sale](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#11-neighbours-and-when-to-choose-it) fixed. At each of six combinations of survival endpoint and competing premium, independent allocation by price and time reproduced the two cash moments for all 441 pairs of tickets and precommitted exits. Removing silence and the proposed pair leaves 439 strict comparisons. Each has at least one positive coefficient on the open capacity interval. There are 1,676 positive coefficients and 80 zeros. In the three reverse comparisons below, change the customer contract for **both** dealers and keep only the stated restriction on H11. These tests supplement the three named neighbours of each policy.

**When an order changes the customer's direction.** In [E03's one-second comparison](../easy/E03-competing-quotes-when-the-inside-midpoint-selects-order-side.md#11-neighbours-and-when-to-choose-it) minimize expected missing cash below 3.75 on capital 500. Give the single-ticket dealer the branch, either side, one or two lots, any price, either role and free submission. With interior price $p$, dealer sign $d$ positive for a buy, new midpoint $m'$ and private value $V$, its gain is
$$
\mathbf1_{d(m'-V)>0}[d(V-p)-.03].
$$
No midpoint ties any of the three values. Only one lot can fill before revelation on the primary branch. A join leaves four lots ahead and every immediate trade loses. Enumerating the interior ticks gives the following losses before division by capital. E03 pays for its actual orders.

| Outside prices | E03 | Best single price | Free ticket | Paid ticket |
|---|---:|---|---:|---:|
| 94 and 103 | 2.08 | Ask 102 | 2.03 | 2.08 |
| 94 and 107 | .19 | Ask 106 | .945 | .97 |
| 97 and 103 | 2.635 | Bid 98 | 2.585 | 2.635 |
| 97 and 107 | 1.685 | Bid 98 | 1.6475 | 1.685 |
| Uniform average | 1.6475 | Choose after observing prices | 1.801875 | 1.8425 |

On the sweep branch, half the sweeps hit the side opposite a single post. The new rival lot and one outside lot trade there. Three lots remain at the original outside price. The customer therefore sees the same midpoint as on the second row above. The conditional loss is at least .945 even with a free message. Offering two at 106 attains this bound on that half. On the other half both offers fill and even $2(106-102.25-.03)=7.44$ clears the hurdle. Thus the best free result is .4725 against E03's .095. At sweep probability $\eta$ the advantage for E03 is $[(1-\eta)247/1600+\eta151/400]/500>0$ throughout $[0,1]$. Charging .05 per order raises the single-price sweep loss to .485. The direct payment calculation matched the shared calculator on 876 outcomes including E03, every tick on both sides, joins, immediate orders and omissions.

**When the first order can expire and be replaced.** On [Costly retry](metrics.md#what-is-the-value-of-knowing-whether-other-dealers-will-refill) keep the 240-second visit and 20 per dealer. Permit H11 one opening at either date, with supplier type revealed before entry. The firm ticket expires at its own cutoff. At $D=2$ the best single attempt waits and joins only a clear queue. At $D=5$ it crosses immediately. An early join without a retry earns at most $g/4-3c/4$ in expected capped gain, below the respective values $9/128$ and $19/8$. With an attempt already spent, deterring a refill cannot help a later bid. The [replenishment calculation](metrics.md#what-is-the-value-of-knowing-whether-other-dealers-will-refill) therefore gives mixed M18 a lower expected shortfall by
$$
ab[7/256-(7/128)(11/2-H)]=7ab(H-5)/128
$$
for $0<a,b<1$ and $5<H\le11/2$. At $a=7/8$, $b=1/2$, $H=21/4$, the losses are $25863/8192$ for M18 and $3239/1024$ for one opening, before capital division. The calculator settled all 192 outcomes for M18 and each of 29 alternatives. Four enter early. After deferral, five choices in each of the two queue states give the other 25. All ended flat.

**When the mark law must precede the draw.** In [H08's Competing exposures](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#11-neighbours-and-when-to-choose-it) give H11 any private lottery over single-sided actions in the common menu. A revealed nomination carries no further information about the adverse law. The one-sided upper bound on guaranteed score before division by 4,096 is 3.034961, 3.666953 and 4.298945 at activity 5/8, 3/4 and 7/8 respectively. The two-sided mixed plan guarantees 6.318718, 7.632461 and 8.946205. The interval proof uses the same one-sided restriction as H08's comparison with H02. On H11's own market the opposing dealer observes the actual display before choosing a price, so hiding the intended probabilities cannot preserve this advantage.

### How much must a queue decision respond to depth?

Fix [H12's opening book](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#11-neighbours-and-when-to-choose-it) with a single outside share ahead. Compare the same prices, fees and second levels at opposite depths one and three. M03 sees the same rank, M04 has no empty tick behind the best, and the haircut in E10 sees the same backing. At zero deviation each can take at most one share per side and that share is available in both books. Changing depth alone left the opening role invariant in 2,052 adaptations of M03 and M04 and 1,296 of E10. On H12's own order, however, the change can decide which queue empties before a second share trades.

Use the box in §11 and its conditional score gaps $A,B'$. Both are positive, even at a cap of one share. With the best exit for every ticket, 261 plans gave 29,860 settlements across the eight corners and the preset. Conditional on each depth, both signs produced the same scores. Each of the 56 full-size corner differences exceeded .01455864 and each of the 32 one-share differences exceeded .11389853. Separate affinity in pressure, refill and activity extends the strict inequalities throughout the box.

Now permit a rival to increase its chance of joining for the full clip by as much as $\delta\in[0,1]$ when depth rises. Let $q_1,q_3$ be those chances conditional on each depth and the same assigned side. Allow any other ticket at either depth and best mixed exits. The loss against H12 is at least
$$
uAq_1+(1-u)B'(1-q_3)
\ \ge\ (1-\delta)\min\{uA,(1-u)B'\},
$$
since $q_1+1-q_3\ge1-\delta$. This bound is attained. With probability $\delta$ follow H12. Otherwise either join fully at both depths or never do so, choosing the better endpoint and using the best remaining order wherever required. The formula also shows where the advantage disappears if the rival can adjust completely or only one depth occurs.

To verify the optimum, group deterministic plans by the difference of their deep and shallow full-join indicators, either $-1,0$ or $1$. Keep the highest score at each difference. Randomizing gives the triangle spanned by these three points. The maximum after imposing the bound occurs at a feasible vertex or a crossing of an edge with the bound. The three edges gave the formula in 360 checks over nine markets, both caps, four depth mixtures including the endpoint switch, and five response limits. At $u=\delta=1/2$ the ceilings for two and one shares were .6451765353 and .4667402951. H12 earned .7219535220 and .5389493403 respectively.

### When is another opening right worth more than the depth signal?

Restore the [earlier mandates](metrics.md#can-the-earlier-dealers-retain-their-advantage), each with 500 tick-lots from flat. Minimize expected exponential loss. In the two-second M03 service a rank review after the opening cannot put a second ticket at the front retroactively. The comparison with one early place reproduced the advantage of retaining both at the central inputs, with loss .998871368672 against .999435719117. The 18 checks include turnover probabilities .25, .50 and .75 with their respective cost and shock inputs.

On the [one-second book](environment.md#price-priority-against-an-occupied-best), set displacement and final news to zero. Write $h$ for the independent probability of seven outside lots per side on an ordinary visit and $\zeta$ for the cancellation probability. Put $T=e^{.2/256}$ and $b_k=e^{-.2(k-1/32)}$. The latter includes the execution fee. A strong side supports a one-tick improvement earning two ticks gross if selected. The ordinary customer cannot reach a fresh join. Improving a weak side loses to the three-tick mark change, and even a three-tick favourable move cannot pay for crossing plus fees. [E10](../easy/E10-improving-one-tick-against-a-same-side-backstop.md#11-neighbours-and-when-to-choose-it) can improve on both strong sides. Its ordinary losses given zero, one and two such sides are $1,T(1+b_2)/2,T^2 b_2$. Give a competing single ticket either side, any eligible price and free submission. With at least one strong side it can capture one of two equally likely directions. Hence the ordinary losses for E10 and the free ticket are
$$
R=(1-h)^2+h(1-h)T(1+b_2)+h^2T^2b_2,\qquad
F=(1-h)^2+h(2-h)(1+b_2)/2 .
$$
On cancellation grant the rival the fifth swept lot four ticks from par while E10 abstains. E10 wins when $(1-\zeta)(F-R)>\zeta(1-b_4)$. The coefficient of $h^2$ in $F-R$ is $(T-1/2)(1+b_2)-T^2b_2>0$ and its derivative at .4 exceeds .12908. Thus the smallest cutoff on $.4\le h\le.8$ occurs at .4 and exceeds .04456. E10 wins throughout this range for $0\le\zeta\le.04$. At $h=.5$ the cutoff is .068192784. At $\zeta=.01$ E10 gives .8394736852 against .8736880003. These one-visit results were checked on 210 physical outcomes and 30 probability pairs. E10's multi-visit comparison uses different order rights.

For [M04](../medium/M04-gap-placement-before-a-sweep.md#11-neighbours-and-when-to-choose-it), charge both dealers for submissions. Keep the rival's ordinary improvement right but limit it to joining the occupied level on cancellation. It can then earn three ticks gross on the fifth lot. M04 can stand a tick farther back for four. Replace $F$ by $P=(1-h)^2+h(2-h)T(1+b_2)/2$ for the paid ordinary alternative. M04 abstains on an ordinary book, so $1-\zeta+\zeta Tb_4<(1-\zeta)P+\zeta Tb_3$ precisely when
$$
\zeta>\frac{1-P}{1-P+T(b_3-b_4)} .
$$
The cutoffs at $h=1/4,1/2,3/4$ are .4144554633, .5482047546 and .6026605926. The calculator matched 72 losses, including all three equalities, within $2\cdot10^{-14}$. If the rival retains only H12's actual opening roles, the ordinary optimum is silence and every positive cancellation probability favours M04. Giving that rival the vacant price itself removes the strict advantage.

### How reliable must the volume report be?

In [H13's sample](environment.md#a-traded-premium-with-two-customer-opportunities), changing the volume already traded leaves the opening book and the provisional rate identical. On Early buyer maker a near quote trades with probability $7/16$ at **either** size. After one earlier lot, posting one scores $803/1024$ and posting two scores $311/256$. After eight, those scores become $17/32$ and $45/256$. The change in size comes from how the same paid trade enters funding. The immediate-versus-passive comparison in [Thin sample](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#11-neighbours-and-when-to-choose-it) survives even with only one lot. Across the 32 corners and centre, 627 plans and 10,584 payments reproduced both published lower bounds with informed continuation for every rival.

Keep the Thin sample inputs except the prior $u$ of the smaller volume. Give a rival only a binary label before it signs. Independently flip that label with probability $\delta\in[0,1/2]$. Disclose the true sample immediately afterwards. This restriction must include every observation that would reveal volume, including the raw amount at a known price. In the following table $A$ is the score lost by posting far on the small sample and $B$ the loss from crossing on the large sample. Use the full permitted clip at either price. All amounts precede capital division.

| Clip | $A$ | $B$ | Prior where the two constant choices tie | Error at which pooling is optimal for $u=1/2$ |
|---|---:|---:|---:|---:|
| One | $5565/32768$ | $819/2048$ | $624/889$ | $265/889$ |
| Two | $8589/8192$ | $106491/131072$ | $5071/11615$ | $5071/11615$ |

At either endpoint of the prior and at the crossing $B/(A+B)$ all other tickets score strictly less. At the crossing the smallest such deficits are $437/4064$ and $634277/2973440$ respectively. Each ticket's score is affine in the probability of the smaller sample, so checking these three points suffices on both segments. This applies also to the posterior given either label.

Set $a=uA$ and $b=(1-u)B$. The unavoidable loss to the fully informed rule is
$$
\min\{(1-\delta)a,\delta b\}+\min\{\delta a,(1-\delta)b\}
=\min\{a,b,\delta(a+b)\}.
$$
The first two minima price each label separately, already weighted by the chance of that label. Adding their choices gives four sums. The fourth, $(1-\delta)(a+b)$, is at least $\delta(a+b)$. Thus once $\delta\ge\min(a,b)/(a+b)$ a single order achieves the optimum. With equal priors this is the far post at one lot and the immediate order at two. At error $1/4$ the respective losses are .07121658 and .23261547. Enumerating the four or seven tickets for each label, using the paid cash and eligible balances, matched the formula in 11,700 comparisons across both clips, 18 prior settings and ten errors per setting including each cutoff.

**Why the second price sample matters.** Keep two far fills after eight prior lots. A successful early passive reduction cuts the funding debit from six on two contracts to $47/32$ on one. It saves one tick of adverse revision and $3/8$ of variance cost, costs five ticks at execution and still requires a last order. Its score improvement given success is therefore $6-47/32+1+3/8-5=29/32$. Charging the attempt gives $29w/32-1/8$, or $13/128$ at the preset. Holding the unit bill fixed at three would instead give $-9/32$. The sale has probability $343/8192$ over the whole visit.

As a separate test, give [E19](../easy/E19-releasing-acquired-inventory-against-outside-turnover.md#11-neighbours-and-when-to-choose-it) full knowledge of the subtotal and waive its turnover test for the compulsory last trade. Its rule still needs outside turnover **after** purchase for an early sale. There is none here. The best waiting rival chooses the same openings at every corner. The gap to combined entry and reduction is $(1-u)x h r(29w/32-1/8)$, at least $13455/2097152$ in the box. At one lot both rules wait and the gap vanishes. For two lots the lost sale can therefore matter even when the rival observes volume perfectly.

### Which earlier mandates favour a different dealer?

These tests extend the [original comparisons](metrics.md#checking-the-premium-dispatcher). Each restores one earlier service for both participants.

* On [M08's Split settlement](../medium/M08-funding-entitlement-at-the-settlement-cutoff.md#11-neighbours-and-when-to-choose-it) use 10,000 per account. Give an assigned direction probability $p$ of matching the funding receiver at either fixing magnitude. Grant the rival silence or either size with a take or either passive lifetime, followed by free terminal marking. Condition on fixing and assignment before minimizing $E e^{-Y/64}$. The best loss on the paying side is one by omission. With $L_+$ the best receiving loss, M08 wins exactly when $p<(1-L_{08})/(1-L_+)$. At the preset $L_{08}=.9560731211$, $L_+=.9300277437$, giving a cutoff of .627775653. On $1/2\le x\le9/10$, $1/4\le\rho\le7/10$ the smallest of the four corner cutoffs is .616576204 at $x=1/2,\rho=7/10$. This suffices throughout because M08 takes two on a high fixing and posts one on a low one, and the difference against every fixed contingent rival is separately affine in $x,\rho$. The five settings used 3,360 paid paths.
* On [M17's Frequent blocks](../medium/M17-principal-concession-for-a-financed-disposal-program.md#11-neighbours-and-when-to-choose-it), keep 80 each, operating credit, 240 seconds and the loss $E[(17/16)^{-2Y}]$. Grant the full schedule before admission and any size up to four. Allow the rival **one** interim order of up to two, with either date chosen adaptively. In M17's recursion retain one additional bit for the unused order. Passing preserves it. Submitting consumes it even on a miss. Still require actual final closure. The resulting loss is .3409606032 against M17's .2931257046. Let $D(a,b)$ be their difference, with $a$ the chance of the larger concession and $b$ the chance of markdowns $(3,2,0)$. After disclosure each state has a fixed optimal action, so $D$ is bilinear. Its four corner values on $63/64\le a\le1$, $0\le b\le.99$ all exceed .0000497197. At $a=63/64$ the zero $D(a,0)/(D(a,0)-D(a,1))$ in $b$ is .99050984. At $b=1$ the rival wins by .00092549. Giving both interim dates also reverses the preset, with loss .2918769197. The five menus including the original size restriction reproduced 2,560 payments.
* On [H10's two books](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#11-neighbours-and-when-to-choose-it) fund both wallets with 65,536 each and withhold only the right to buy spot. Seven opening choices and four internal orders after each of the two possible positive fill sizes give $7\cdot4^2=112$ programs. Given the fill, price level cannot change the attainable relative prices or independent future innovations. With the final passive close this covers the restricted optimum. The 28,392 histories across three markets at activity $5/8,3/4,7/8$ gave nine strict wins for H10 after both risk charges. Even the smallest gain exceeded .9386 before capital division, on Costly delay at $5/8$. At Slow refill the option to buy again after recovery of the supplier book is absent from a funding reduction on a single contract.

### When do both fee wallet decisions pay?

Use the [two stock bids](environment.md#two-customer-bids-with-a-fee-wallet) of Scarce refill mixed. A dealer who pays one D on the opening fill has one share and one D. If the dealer posts for a replacement at five, the next bid depends on whether that post filled. Let $L(y,d,n)$ be the best remaining score from [H14 §4](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#4-policy) over silence and every legal second bid of size $n$. This includes all restoration payments and exposure to the common stock revision. The opening and conversion invoices are already sunk at this decision.

| Settled D with one share | One share or silence | Two shares or silence |
|---|---:|---:|
| One | $-129/32$ | $-13221/2048$ |
| Two | $-1/64$ | $209/64$ |

Subtract the two row maxima to obtain $467/64$ for the extra D. At $b=3/4$, crossing beats posting by $(467/64-2)/4-1=83/256$ on the cheap book. On the dear book the difference is $-109/256$. There the dealer posts and buys **one** share on a miss or **two** on a fill, both paid in D. The missed post occurs with probability $15/256$ over the visit. Both alternatives have the same stock exposure at the time of the second bid.

Give a rival the better of two menus.

1. Permit any pair of conversion decisions except crossing when cheap and posting when dear. Allow full adaptation of the second bid.
2. Permit all conversion decisions. At each observed midpoint, fix a positive size before learning whether a conversion fills. After settlement the dealer may still abstain, change price or pay cash. For a post this gives
$$
-c+\max_{n=1,2}\{(1-b)L(y,d,n)+b[L(y,d+1,n)-\ell]\}.
$$
With H14 the two receipt outcomes can maximize separately. A certain conversion or a deliberate omission needs only one maximization.

The same funded H14 plan beats this combined menu at the four corners of the [published rectangle](metrics.md#the-value-of-choosing-when-to-buy-the-fee-unit), with the same lower bound $69915/2097152$. Each fixed plan uses the midpoint probability and the post probability at most once in a path. Interpolate its difference with H14 before taking the best rival. This also bounds mixtures. A two-or-zero second bid as in E20 is covered by menu 2. A router able to change **both** order role and later size can tie. Separate tests of the two controls, including the passive-only menu, priced 1,804 plans and 32,828 paid histories. On Balanced fees maker only the size restriction costs money here. It loses at least $3828125/2147483648$ over $7/32\le u\le9/32$, $23/32\le b\le25/32$. On Costly second fee both controls can be given up at the published maker and mixed settings.

**A sharp boundary in post reach.** Fix $u=3/4$ on Scarce refill. Optimize the last bid first at every available balance. The following three scores suffice for all $0\le b\le1$.

| First ticket | Conversion if the opening fills | Score |
|---|---|---:|
| Far post for two, cash | Wallet already full | $B=1301009/131072$ |
| Take one, D | Take cheap, post dear | $T=(39367+2205b)/4096$ |
| Take one, D | Post at either price | $P=(6748+4365b)/1024$ |

For example, only a filled opening followed by the expensive quote makes $T$ depend on $b$. Its slope is $(15/16)(1/4)(467/64-5)=2205/4096$. For $P$ add $(15/16)(3/4)(467/64-2)$. Compute the intercepts by charging for each missed post at $b=0$.

There are seven opening choices leaving D unchanged and six token choices, each with nine pairs of conversion roles conditional on a fill. This gives 61 lines. The first rival menu keeps 55. The second can add only the six omitted pairs, each with two candidate sizes after the dear quote. Taking on the cheap book always succeeds. The 12 added lines suffice even if the rival chooses its size separately at each price. For every candidate $a+db$, compare against each $a'+d'b$ by intersecting $b(d-d')\ge a'-a$ with the unit interval. The unrestricted envelope is $\max(B,T,P)$, changing at $131/224$ and $275/339$. The rival envelope is $\max(B,P)$, changing at $9717/12416$. Thus **both controls are necessary exactly for**
$$
131/224<b<275/339.
$$
The advantage peaks at $5415165/50855936$ at the rival's switch. At the lower endpoint the opening tie favours taking one. At the upper endpoint the conversion tie favours posting. All 73 lines were checked through the shared matcher at the five endpoints and switches, the four interval midpoints and the preset. The 730 evaluations settled 13,136 outcomes. Each unrestricted maximum agreed with the companion.

### Can fee receipts substitute for the earlier dealers' information?

Restore each earlier mandate on both sides. Keep all initial and exit decisions of the [reverse comparisons](metrics.md#the-value-of-choosing-when-to-buy-the-fee-unit). For [M12](metrics.md#how-much-is-the-last-qualifying-lot-worth) the middle choice is to take on high qualifying volume and skip on low. Both opening round trips leave cash gain $15/8$. For [M13](metrics.md#when-does-the-joint-forecast-pay) after the first miss, the high association report calls for two lots and the low report for one. Pay out all earned points. Either a saved volume history or an individual receipt could reveal the state, so constrain all observations available at this decision jointly.

Use 40 in each account. In the table $A$ is the increase in the expected exponential loss factor from always choosing high, and $B$ from always choosing low. These include the state probabilities and the probability of reaching the decision. Retained evidence may predict the state, with no further information about future paths conditional on that state.

| Mandate | Full information loss | $A$ | $B$ |
|---|---:|---:|---:|
| M12 Sparse later sweeps taker, $E e^{-Y/10}$ | .684076869430 | .011692391096 | .026758295095 |
| M13 Frequent second sweep maker, $E e^{-Y/200}$ | .995085522085 | .000123468889 | .000075527876 |

Suppose every event in the retained evidence is at most $h$ times as likely under high as under low, and at most $l$ times as likely under low as under high, with $h,l\ge1$. Include any independent randomization. Let $e_0$ denote the probability of a high action under low and $e_1$ the probability of a low action under high. The excess loss is $Ae_0+Be_1$. Apply the two bounds to the decision itself to obtain $1-e_1\le he_0$ and $1-e_0\le le_1$. The lowest attainable linear cost is
$$
\min\left(A,B,\frac{(l-1)A+(h-1)B}{hl-1}\right).
$$
At $h=l=1$ omit the third term. The two constant actions attain the endpoints. The lines intersect at $((l-1)/(hl-1),(h-1)/(hl-1))$. A binary report naming the action with these error probabilities attains the intersection and satisfies both bounds on each event. No smaller cost can occur since the feasible lower boundary consists of the two line segments.

For $h=l=R$, the third cost is $(A+B)/(1+R)$. A constant choice still minimizes loss until $R$ exceeds $\max(A,B)/\min(A,B)$, about 2.289 and 1.635 respectively. At $R=2$ the minimum gaps are .011692391096 and .000066332255. The check covered 1,728 settled M12 and 3,888 M13 outcomes over their three markets each, 294 pairs of bounds and 81,426 feasible binary experiments. Perfectly informative fee records escape any finite bound.

**A share in another location.** On [H05](metrics.md#checking-the-delivery-decision-independently), allocate 400 each and restore the original sale and repurchase. A cash purchase of a fee unit cannot move the owned share to the other site. With shipping disabled enumerate the four possible decisions at each of the two sale dates for both starting sites. Requests renew symmetrically, so keeping the earlier site label cannot improve the optimum. With delivery, let $K$ be the two-state matrix for ready and pending stock, weighting each path by $(127/128)^{8Y}$ on operating gain after removing the endowment's change in mark. For a nonshipping factor $z$ check $z>K_{11},K_{22}$ and $(z-K_{11})(z-K_{22})>K_{12}K_{21}$. The larger root of the characteristic polynomial is then below $z$. All 108 rows and 4,648 histories agreed. The same pair of sale codes won with and without delivery on each schedule. On Dear late stock the respective factors were .7948588454 and .8713831337.

**Permission to sell first.** As a further comparison, restore [E20's urgent sale](metrics.md#preserving-two-lots-for-an-urgent-sale), 60 each and the one-visit loss $E[(23-Y)^+]$. Let a competitor observe the announcement and trade in either role with at most one short lot on the physical opening sale. Permit later reversals, positions up to three either way, and terminal marking. Let $r$ be the chance of five lots early and let the two equally likely arrival probabilities be $u,1-u$. For $7/8\le r\le1$ and $1/16\le u\le1/4$ the competitor's opening bid is two at low probability and one at high. Its opening offer is one in either class.

To check, use the [conditional loss table](metrics.md#what-is-a-partial-warning-worth) with terminal marking. In units of $1/1024$ write $M(p)=22592-6801p$ on a missed post and $J_1(p)=20320-6097p$, $J_2=17984$ on a fill of one or two. Compare each feasible post's $(1-r)M+rJ_i$ with the immediate and silent actions at the four corners. All fixed differences are separately affine. The four equally likely side and class combinations give a total fill term $J_2+J_1(u)+2J_1(1-u)$ and a total miss term $2[M(u)+M(1-u)]$. Weight these terms by $r$ and $1-r$, divide by 4096 and subtract E20 maker's loss. The difference is
$$
[(4930-7633u)r-3362]/4096.
$$
At $r=63/64$ E20 wins for $u<95422/480879$ and loses above. At $u=1/16$ the two losses are 16.17681837 and 16.42617393. Removing the initial short restriction reduces the latter to 15.95635176. The signed test settled 1,056 outcomes and checked equality and both signs around three crossings. The single opening restriction matters even when the trader receives the complete announcement.

### When is a chance to reassign a sale worth paying for?

On [H15's two books](environment.md#two-spot-books-with-a-shared-sale-limit), both a two-lot A bid and a one-lot B bid can fill. Suppose the desk starts with two sale permissions and sells one A before news. The two remaining shares belong to different assets. The same last unit of authority can serve A on one turnover report and B on the other. The two sales are mutually exclusive. Requiring the dealer to split authority in advance removes the choice even when both spot wallets have ample funds.

First reproduce [the original comparison](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#cost-of-assigning-the-remaining-units-before-the-next-report). The two scores at the Expensive residue preset are $44735739761/4294967296$ for H15 mixed and $21505041463/2147483648$ for an optimal binding division. A check of 204 plans and 10,880 payments also confirmed both Late B turnover maker boundaries. The maker loses as $p$ rises above $91307/244329$ at $u=1/4$, or as $u$ falls below $11527021/46591680$ locally at $p=1/4$. These are score comparisons against mixed with advance assignment. The [different crossing](metrics.md#when-does-the-second-permission-change-the-mode) near .079797728 on Expensive residue concerns unrestricted Sharpe.

**Partial reassignment.** Give the competing desk an independent probability $\alpha$ of obtaining permission to revise its allocation after the first reductions and the initial split. It learns whether it can revise in time for the second sale. Keep every order, charge, eligible turnover and total allowance as on Expensive residue. For a proposed first sale $y$ with $j$ unused units and a division $i,j-i$, let $F$ be its continuation score with this division and $U$ the score with all $j$ available to the qualifying book. Use the same $y$ for both scores. Maximize $F+\alpha(U-F)$ conditional on purchases before averaging over them. Both opening orders may then be reoptimized.

With purchases $(2,1)$ and one permission, selling one A early costs $157/8$. Waiting with the unit assigned to B costs $175/8-47\alpha/16$. On a release and a qualifying A report, the desk saves six less an extra ticket of $1/8$, an event of probability $\alpha/2$. The choices tie at $36/47$. With two permissions and the same purchases, selling one of each costs $29/2$. Selling one A with the other unit assigned to B costs $125/8-3\alpha$. These choices tie at $3/8$. At this latter crossing the best opening still posts for two of **each** stock. The change in continuation therefore need not change the best bid.

At each purchase pair intersect every line's inequalities against the other feasible reductions and allocations. Between successive intersections on the upper envelope, the best continuation for each pair is fixed. Each of the 49 simultaneous bid pairs now has an affine score on that interval. Repeat the comparison for these lines, keeping the endpoints. Subtracting the best score from its value at one gives the following exact loss to H15.

| Initial permission | Loss from incomplete flexibility | Switch in $\alpha$ |
|---|---|---:|
| One | $\min(245581875/1073741824,(1-\alpha)1049304375/1073741824)$ | $36/47$ |
| Two | $\min(30834895/67108864,(1-\alpha)99225/65536)$ | $2022043/2903040$ |

Weight the rows by $1-p,p$. A half chance of revising the split is worth zero at the optimum. Both the zero and half cases trail H15 by .401785791619 at $p=3/4$. At $\alpha=3/4$ the gap falls to .341063988162. The gap is positive for every $\alpha<1$ including at either endpoint of $p$. Replaying both outcomes for each opening over three and four conditional intervals respectively gave 686 plans and 18,928 paid histories. The two wallets and final sales reconciled separately.

**What if each book makes its own first sale?** A rule such as [E19](../easy/E19-releasing-acquired-inventory-against-outside-turnover.md#11-neighbours-and-when-to-choose-it) might simply wait on both books. Since only one qualifies later, this can leave the entire authority available to the right asset without any advance division. Test a different restriction. Give the dealer H15's full policy at $b=1$. At $b=2$ allow each first sale to depend on the chosen bid pair and that book's own purchase and turnover, withholding only the other fill. Restore full discretion after the report. For either positive bid there is just one possible positive holding. Each such book may sell one or wait. All four combinations satisfy the shared cap.

Both dealers then take two A and post far for one B. The best local rules sell one A on a hit and always wait on B. They disagree with H15 only when B trades alone. Selling B early then costs four plus the message. Waiting costs the same average discount and message plus $9/8$ for news. The event has conditional probability $(1/8)(7/8)(3/4)(225/256)=4725/65536$. Thus the loss given two permissions is $42525/524288$, or $127575/2097152$ unconditionally at $p=3/4$. Across the [expanded box](metrics.md#choosing-which-asset-can-use-the-last-sale) with separate reach inputs per name the 256 corners give at least $1234555875/34359738368$ against local decisions and $9263163104682311/36028797018963968$ against prior division. Interpolate the difference with each fixed rival separately before equating the customer probabilities. The central test reconciled 8,368 paid outcomes.

### Which resources can replace a sale permission?

**Opening principal on [M11](metrics.md#can-either-name-alone-match-the-pooled-bids).** Restore Split allocation with 800 of marked capital, including 400 cash. Require the original endowments to be restored through sales and respect the cash floor. Minimize $E e^{-Y/16}$. Split 300 of opening escrow into $X$ for A and $300-X$ for B before seeing B's ask. Allow the desk to change $X$ by up to $\delta$ in either direction after observing the ask. For two desired pairs of orders let $[l_i,r_i]$ be the allowable A allocations on image $i$. A single initial allocation suffices precisely when the two intervals enlarged by $\delta$ intersect. Hence
$$
\delta_* = \tfrac12\max(0,l_1-r_2,l_2-r_1).
$$
The passive holds are 93.125 per A and 94.125 or 96.125 per B. Buying one A and two B on cheap B requires $X$ after revision in $[93.125,111.75]$. Buying two A and one B on wide B requires $[186.25,203.875]$. The minimum revision is 37.25 from 149, or 38.25 from equal halves. At the preset M11 maker has loss .45785165 against .46466701 or .47072956 for the fixed pairs. Neither image has room for four lots. With passive entry the first eligible lot pays even after messages and the second adds profit on a fill. A rival with less than the required revision therefore loses.

Grant a separate immediate order and post in each name for up to two lots combined per name. At the same preset the ordering **reverses**. Post one A at 93, take one A at 94 and post one B at 94 or 96. Reserve 187.375 for A and leave 112.625 for B. Sell at the final marks. Even with zero revision this gives loss .40832035.

For an interval where M11 still wins against both roles, let $p_A,p_B$ be the chances of two seller lots and $d$ the cheap B probability. Take $27/32\le p_A\le211/250$, $511/512\le p_B\le1$, $1/4\le d\le3/4$. Throughout, $7p_B<13p_A<11p_B$ preserves M11's two choices. For each image and name enumerate the six pairs of immediate and posted quantities with total at most two. More expensive limits for the same execution can only cost cash. After the cash tests there are 27 and 25 feasible joint choices on the two images. Reweight 832 paid outcomes by the three probabilities and keep 320 M11 outcomes as a check. Across 17,736 conditional comparisons the excess loss for every rival below its revision threshold exceeded .00089625785 at all eight corners of this box. For fixed choices the loss is separately affine, so this bound holds throughout. At the threshold copying M11 is feasible.

**Delivery on [H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it).** Restore Durable bids with 900 each. Condition on the paid two-lot intake, which occurs with probability $49/64$. The two queues can deliver the same asset. Even allowing a new venue choice at each review and retaining older live orders, one new child per review completes with probability $37/64$ versus $51/64$ with full access. The best fixed site gives $147/256$. Changing each site's immediate success chance by at most $1/64$ changes at least one of the four potential results with probability at most $4/64$ under the same uniform draws. Apply this bound to each fixed policy before optimizing. The advantage remains at least $47/64-41/64=3/32$. The 36 controls and settings settled 7,596 histories. If either H15 book could deliver the same asset, the one-child restriction would require separate justification.

**A derivative customer on [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#11-neighbours-and-when-to-choose-it).** Return to Overlapping risks for one hour with 262,144 each. Enlarge the spot dealer to any of 15 initial portfolios with zero through two A and zero through four B, both customer dates, two B lots per trade, no escrow and free terminal marking. A spot is indicative only. For $0\le\rho<1$ an untraded A position contributes zero expected displacement and nonnegative own and cross charges against nonnegative B. Removing it while keeping the B orders weakly improves the score. Optimizing B alone gives $59211/16384$, independently of $\rho$. The H07 plan selected at zero correlation scores $515679/131072$ at both zero and the limiting endpoint one. Its fill weights are unchanged and its expected charge affine, so the advantage is at least $41991/131072$ throughout. The [comparison with H06](metrics.md#do-paid-customer-orders-displace-a-hedge-or-a-pooled-bid) permits a short perpetual and has a different threshold. The physical check used 30,464 outcomes in nine cases across three schedules. The endpoint one was used only in the algebra.

**A second lot on [E19](metrics.md#releasing-inventory-against-cumulative-turnover).** Restore Large opening flow with 40 each. Condition on two acquired lots and eight balanced outside lots. Allow the rival at most one early sale in that name but grant both roles and a final offer of two even through flat. Use $E[(17-Y)^+]$. With displacement $d=2,3$ let $Z=2(d+3/8)-1/16$ be the common opening gain. Oriented news is zero or $-J$ equally. All gains remain below 17. The early customer reaches zero, one or two dealer lots with probabilities $1/4,1/4,1/2$. E19 sells both if possible and carries $3/4$ lot on average. After subtracting $Z$, expected gain is $21/32-3J/8$. The rival's corresponding gains are $11/16-J$ for waiting, $29/32-5J/8$ for posting one and $-1/8-J/2$ for taking one. Each includes the last passive sale of two whenever permitted by the enlarged comparison. The rival's excess shortfall is therefore $\min((J-1)/4,25/32+J/8)$, positive above one and exactly one at $J=5$. At the same shock with two outside lots the parties tie, while at four the rival wins by $9/32$. This conditional comparison used 1,056 paid paths.

### When can both reversals respond to the price?

On [the two spot books](environment.md#two-spot-books-with-a-stationary-price-difference), H16 buys A and only then offers B. A customer dealer such as [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#4-policy) chooses two opening orders before either customer answers. It could receive B business alone. A reduction costly at today's mark can still improve expected wealth if waiting is worse. The [two scheduled reductions](metrics.md#what-is-the-second-flexible-reversal-worth) illustrate the cost of fixing both amounts early. They cannot bound the value of two discretionary customer trades.

Keep the simultaneous opening choice on both dates. Grant any of the 49 order pairs and a retry if neither trades. Allow both reductions to use the first new price, even letting the second use the first receipt. Among the two possible sequences choose the better at each price and holding. All strategies value the B sale against the mark after any A purchase and pay to restore the actual deficits. The [entry sum](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#when-both-customer-orders-must-be-chosen-together) uses the product of the two fill probabilities. Sequential information on the reductions changes their maximization order alone.

| B cost | Persistence | H16 | Joint entry, simultaneous reductions | Joint entry, first reduction receipt revealed | Gap to stronger rival |
|---|---:|---:|---:|---:|---:|
| 2 | 0 | 3.36335632 | 3.26509094 | 3.26672649 | .09662983 |
| 2 | 1/2 | 3.72208178 | 3.65484619 | 3.65811729 | .06396449 |
| 2 | 3/4 | 3.90144451 | 3.84972382 | 3.85381269 | .04763182 |
| 5 | 0 | 1.78016588 | 1.65159147 | 1.65281814 | .12734774 |
| 5 | 1/2 | 2.20270121 | 2.04993279 | 2.05320389 | .14949732 |
| 5 | 3/4 | 2.41812785 | 2.28023742 | 2.28432630 | .13380155 |

For two ticks the smallest margin is $3196517/67108864$ at $3/4$. For five, the H16 two-lot B offer changes from a near post to an immediate sale at $\rho=89/2026$. Its conditional advantage before charges is $D=2983/512+(1013/256)\rho$ for a certain two-lot sale at the touch. With fill probability $x$ the difference between IOC and near is $x[D-h(D+2)]$. At $h=3/4$ this vanishes at six. The preceding A receipt and negative price have joint mass $7/32$. At a distance $1/10000$ on either side of the switch, the hourly difference therefore has magnitude $49637/2621440000$. At the switch the optimal gap to joint entry is $1086182685139/8701603741696$, about .124826. It is the minimum. Freeze a maximizing H16 policy on each side as in §8 and lower-bound every fixed competitor's affine difference by interpolation between that interval's endpoint gaps. This permits the rival to change its negative-opening B order at its own threshold $607274659/1911563838$.

The independent optimizer summed both final signs at actual prices. In eight comparisons including $\rho=1/4$, two reversal conventions, two opening dates and three levels, it tested $8\cdot2\cdot2\cdot3\cdot49=4704$ opening pairs. Settlement of 3,456 rival histories and 1,296 H16 histories reproduced the objectives. The separate switch test included 7,614 histories in 47 plans. Offering both opening information orders **and** flexible exits would change the ranking. At two ticks and $\rho=1/2$ that dealer scores 3.89303229 even without the extra reversal receipt. Granting both discretionary reductions only at the positive level already gives 3.79702167.

### How binding must a scheduled reduction be?

[E13](../easy/E13-providing-liquidity-against-reversion-of-the-marked-asset.md#4-policy) can stop a single position. Allow either asset first, the other on a miss, and a second opening after two misses. Enumerate each single holding's reduction sizes after the report. The best single position scores 1.58636777 at two ticks and $\rho=1/2$. Comparing the H16 policy frozen at zero with each plan at both endpoints gives a uniform gap of at least $1887137570221/2199023255552$ over both costs. For [H06](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#4-policy) a contract reduction is optional and the spot sale is scheduled. The [stronger bound](metrics.md#what-is-the-second-flexible-reversal-worth) gives both entry information orders, two independent quantities and a choice of the bound book after intake. Its smallest guaranteed gap is .07099035.

That commitment must name **both** the book and the size before $w$. Otherwise the rival could announce two amounts and choose which one to honor on seeing the price. At two matched units it can announce $(0,2)$, keep A's zero when $w\le0$ and keep B's two otherwise. The following table checks the other positions. Each optimal pair agrees with at least one declaration. After intake, $b$ is sunk and the remaining level's mean is $w/4$ independent of $\rho$, so the construction applies everywhere in the comparison.

| Intake | Declare | Negative report | Zero | Positive |
|---|---|---|---|---|
| (0,1) | (0,0) | (0,0) | (0,1) | (0,1) |
| (0,2) | (0,0) | (0,1) | (0,2) | (0,2) |
| (1,0) | (0,0) | (0,0) | (1,0) | (1,0) |
| (1,1) | (0,1) | (0,0) | (0,0) | (1,1) |
| (1,2) | (0,2) | (0,0) | (0,1) | (1,2) |
| (2,0) | (0,0) | (1,0) | (2,0) | (2,0) |
| (2,1) | (2,0) | (0,0) | (1,0) | (2,1) |
| (2,2) | (0,2) | (0,0) | (0,0) | (2,2) |

Now release the binding commitment with independent probability $\alpha$. Let $L$ be the expected score if bound, with the additional receipt, and $U$ the score if released. Each common entry plan earns $L+\alpha(U-L)$. At five ticks and zero persistence the same opening maximizes both branches. At a negative level learn the allocation on a far two-lot B offer first. Take two A after a fill or post two A far after a miss. Wait at the other levels. In units of $2^{-44}$ this gives $L=30068133809991$ and H16 earns $31317009367040$. Released simultaneous reductions give $U=33897450524487$. With the extra receipt $U=33913972477767$. The exact release probabilities at which the rival ties H16 are therefore

$$
 \frac{1248875557049}{3829316714496}=.32613535\ldots,\qquad
 \frac{1248875557049}{3845838667776}=.32473425\ldots .
$$

Both are sharp uniform cutoffs. To see sufficiency, allow separate entry policies even before the release draw by telling the dealer its outcome in advance. Compare H16 frozen at zero with the two independently optimized branches. At the corresponding cutoff the margins at two ticks are .07297764 and .47341931 at the two persistence endpoints. At five ticks they are zero and .28902756 for simultaneous reductions or zero and .28864180 with the receipt. Each fixed pair of branch policies gives an affine difference in $\rho$ at fixed $\alpha$. At zero release all endpoint gaps are strict. Interpolate first in $\rho$, then in $\alpha$ to prove strict dominance below the cutoff. The common optimizer at five ticks and zero persistence proves necessity. At five ticks and $\rho=1/2$ the advance knowledge does have value. With half the commitments released and simultaneous reductions it raises the score from 1.97148006 to 1.99249791. Testing 104 plans against 21,480 settlement histories gave 576 declaration checks and 24 exact ties.

### Can a second spot price reveal a contract anchor?

Use [E13's two-visit test](../easy/E13-providing-liquidity-against-reversion-of-the-marked-asset.md#11-neighbours-and-when-to-choose-it) from flat with 20 of operating credit. At an opening mark of 100 the equally likely anchors are 95 and 105. Give the rival all 438 contract menus and the true anchor from the second visit. Include in its initial report both spot prices and every additional clue such as collateral terms. Conditional on width and anchor the report contains no information about future customers or switches. The criterion is expected $\exp(-.08\sum Y)$, lower preferred.

At half-width $b=1,4$ let $R_b,K_b$ be the best losses with the anchor hidden or known at the opening. Put $D_b=R_b-K_b$. The [posterior bound](metrics.md#testing-the-earlier-preferences-against-h04) gives best possible loss $R_b-\delta_bD_b$ at total variation $\delta_b$ between the two report laws. Reveal the exact anchor with this probability, otherwise give the same report for both. Since width has the same distribution at both anchors, total variation for the complete opening observation is $\delta=x\delta_1+(1-x)\delta_4$. An average limit allows more information on narrow books.

On the parameter box in E13, $D_1\ge .14005773$ and $D_4\le .13034819$. For a lower bound take the smallest informed continuation at the eight corners separately per holding. For the upper bound choose the menu minimizing worst corner loss at each holding and width, then maximize over the width weights. Repeat at the opening with the blind and informed menus. This encloses the optima because all exponential weights are positive and the [fixed-menu cost](metrics.md#what-can-a-dealer-learn-about-the-anchor) is affine in each parameter separately with continuation held fixed. Subtract upper known from lower blind for the narrow bound and lower known from upper blind for the wide bound. Thus up to $\delta=x$ allocate all disclosure to narrow openings. The best rival loss is $R-\delta D_1$, with $R=xR_1+(1-x)R_4$.

For E13 loss $S$ take the smallest $(R-S)/D_1$. At a proposed cutoff below .93 the opening masses for revealed narrow, hidden narrow and hidden wide are $\delta,x-\delta,1-x$. Give the visits distinct triples of parameters. Each fixed tree is affine separately in these six coordinates. At each of 64 ordered pairs of corners optimize the rival, bounding every fixed tree below, and evaluate E13 whose orders stay fixed. On setting the two triples equal again, pairs with the same numbers of upper endpoints for each coordinate have equal interpolation weight. Group into $3^3=27$ classes. For each class divide the **sum** of differences by the sum of narrow savings. The minimum in each mode occurs in a singleton with both visits at the same corner. Hence the bound is attained.

| Mode | Sharp uniform cutoff, rounded | Corner $(x,p,u)$ | Cutoff at $(.95,.48,.45)$ |
|---|---:|---|---:|
| Maker | .09556044808 | (.93,.46,.46) | .17992174859 |
| Taker | .61856752144 | (.93,.50,.46) | .66880302740 |
| Mixed | .62975794820 | (.93,.50,.46) | .67376751255 |

At $(.93,.50,.46)$, revealing on 63% of openings independent of width gives .71678386 against mixed E13 at .71353554. Revealing on a fraction $.63/.93$ of narrow openings gives .71349538 and wins with the same overall disclosure. The independent account matched 1,752 menu and 648 E13 settlements. All 324 transforms agreed within $6.67\cdot10^{-16}$ relatively. The order-49 exponential enclosures gave cutoff intervals narrower than $3.181\cdot10^{-51}$.

**When additional prices cannot replace contract income.** Keep [the earlier H06 and H07 markets](metrics.md#retaining-the-earlier-mandates). On Exposed hedge the A1 customer alone gives minimum loss .97638305 even allowing a free sale at the first report. Later fair shocks cannot improve that earlier convex loss and paid disposal costs more. Allowing zero through eight endowed A1 in the same wallet did not lower it. Six H06 experiments reproduced 1,312 paid histories. The same reachable mixed orders skip low basis, enter at high basis and cover early only with one of each and low interim basis. At the two availability endpoints and midpoint the advantages exceed .13877387. The score is affine in immediate availability since the plan uses that opening test at most once, with no exposure to the passive eligibility draw.

On H07's client schedule A1 is indicative. Grant any B1 trade through two lots, both roles and free liquidation. For the 15 possible initial portfolios with zero to two A and zero to four B, initial A adds zero expected gain and a nonnegative exposure charge at nonnegative correlation and B stock. Zero A therefore suffices. The best B-only value is independent of correlation. Check H07's policy frozen at zero correlation against it at zero and the limit one. The score difference is affine and the smaller endpoint gaps are $41991/131072$, $340075/32768$ and $39291/8192$ on Overlapping risks, Reliable immediate depth and Patient spot customers. A replay of 30,464 histories checked the full stock charges and the gains of the initial holdings. These bounds require the earlier restriction to one tradable spot.

### When does the contract count change the first order?

On [Rising margin](environment.md#initial-margin-after-a-change-in-open-interest) both starts permit two lots. Including one submission and two fees requires $2(8192)/5+3/8=3277.175$ in either case. Matching the eligible side and removing both copies of the count left identical first reports. The initial fraction, equity and current permission disclose nothing about the next deposit. [H17](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#why-the-finite-decision-rule-is-optimal) prices the loss of access to another customer after creating a contract.

Let $p$ be the probability of a repeated direction, $\omega$ the probability that an initial fill creates new interest, and $u$ the prior probability of ten contracts. Put $z=0$ at eight and $z=p\omega$ at ten. A rule observing no count uses $z=up\omega$. In mixed mode each opening scores $A+Bp-Dz$. Get $A$ from the score at $(p,\omega)=(0,0)$, add $B$ to reach $(1,0)$ and subtract $D$ to reach $(1,1)$ at ten. These planes are exact because the optimizing second decision already knows the side, interest and balance. Its incremental value for a permitted repeated expansion after one lot is $1963/256$. Only the one-lot openings lose that option on creation. Multiplying by the respective opening hit probabilities gives $D$.

| Opening | $A$ | $B$ | $D$ |
|---|---:|---:|---:|
| Wait | 2509/256 | −7/4 | 0 |
| Immediate one | 12841/1024 | −371/128 | 13741/2048 |
| Immediate two | 3723/256 | −20363/2048 | 0 |
| Near one | 51119/4096 | −1337/512 | 41223/8192 |
| Near two | 7495/512 | −64673/8192 | 0 |
| Far one | 3231023/262144 | −78953/32768 | 2019927/524288 |
| Far two | 474493/32768 | −3384017/524288 | 0 |

For $0<u<1$ the count is valuable exactly when no action maximizes at both $0$ and $p\omega$. Each common choice otherwise loses on a positive-weight state. With either degenerate prior there is only one state. To find the boundary, start with the upper envelope at $z=0$. Intersect the inequalities for each maximizing order against every other order on $0\le z\le p$. Where two orders tie at zero, use the larger interval on which either remains optimal.

| Repetition probability $p$ | Optimal opening at eight away from ties | The count has positive value exactly when |
|---|---|---|
| $0\le p\le3952/35955$ | Near two | Never |
| $3952/35955<p\le49936/95949$ | Far two | Never |
| $49936/95949<p\le20336/35955$ | Near one | $p\omega>-3121/7852+95949p/125632$ |
| $20336/35955<p<1933/2520$ | Near one | $p\omega>3866/29445-336p/1963$ |
| $1933/2520\le p\le2453456/2466513$ | Far one | $p\omega>(2061p-1098)/1963$ |
| $2453456/2466513<p\le1$ | Far one | $p\omega>1323614/2019927-336p/1963$ |

The four active boundaries come respectively from near one against far two, near one against far one, far one against far two and far one against waiting. At $p=1933/2520$ the two singles tie at zero. Far one remains optimal through $z=135217/549640$, so the threshold jumps. At $p=3/4$ the first change in the preferred opening occurs at $\omega=344/88335$, consistent with the [fixed-direction calculation](metrics.md#what-is-the-value-of-the-opening-count). On $5/8\le p\le7/8$ the first applicable threshold divided by $p$ decreases up to the jump. The next increases to $5643/13741$ at $7/8$, above the value at $5/8$. Thus $\omega>5643/13741$ is necessary and sufficient for a strict advantage at **every** repetition probability in that interval and every interior prior.

The six strips partition into eleven regions of maximizing high-count actions. Comparing the seven planes at their 17 distinct vertices suffices by affinity. Paid tests on the boundaries, inside each region, on both sides of switches and at degenerate priors covered 84 settings, 756 plans and 54,564 histories. On the narrower §11 box, $u=3/4,p=5/8$ attains the claimed minimum at either creation endpoint. Its value uses all order charges, in tick-lots before division by the common capital.

### How much does a second appointment matter?

Suppose the second customer window is available with independent probability $r_s$ announced at that appointment. Keep the margin report and firm terminal counterparty. An unavailable window permits no submission and costs no message. This stress differs from losing a report or missing a mandatory close, which suspends the service.

For initial price and size $(i,n)$, let $Q_Z$ be the [usual optimized score](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#4-policy). With no later customer it becomes
$$
 B(i,n)=H_i[n(g+i-f)+G(n)]-c\mathbf1_{n>0}.
$$
A miss leaves zero position. A fill pays the concession and the full terminal continuation. Hence the score before learning availability is $B+r_s(Q_Z-B)$. Solve the upper envelope separately for each count. Without the count, average the two lines before maximizing.

On Rising margin mixed at eight contracts the near single and far double have intercepts $2119/1024,32933/8192$ and slopes $34621/4096,11784653/2097152$. Subtract the two lines to get the switch at $r_s=194816/282919$. At ten the far double wins throughout, as it does with the count hidden under the half prior. At or below the switch the count adds no value. At equality the near single is also optimal at eight. At $r_s=3/4$ the advantage is $1459353/16777216$, increasing to $1850163/4194304$ at one. Retaining the original policy at $r_s=1/2$ instead sacrifices $2240973/8388608$ relative to reoptimization.

The same calculation on Volatile close maker gives a different sequence. At eight always offer one far. At ten, going from zero availability to one, offer one far through $110592/125899$, two far above that until $192237568/194602275$, then wait, including at the last tie. A reliable second opportunity can justify giving up the opening entirely. The calculator priced 180 combinations of opening choice, count, mode, market and second-window availability at its two endpoints. Each of 5,256 settlement histories reconciled with signed principal, fees and terminal variation. Checking each candidate against all alternatives at both ends of its winning interval certifies the intervening choices.

### How much about the count can the collateral display reveal?

Test **all** fields available for pricing jointly, including margin headroom, the eligible side and any earlier reports. Headroom to the lower notional cap is 16,384 at eight and zero at ten. Revealing it would disclose the count perfectly. Conversely, the common opening bound holds if all that is supplied is the current deposit on each permitted size. This restriction ends after submission. Both dealers may use the actual second report. A report used as a noisy signal for pricing never substitutes for authenticated permission to trade.

**Value of access to a noisy count.** Let $V(i,j)$ denote the paid objective using opening $i$ at eight and $j$ at ten with optimal continuations. With independent symmetric label error $\epsilon\in[0,1/2]$, using those two actions on the respective labels earns
$$
 (1-\epsilon)V(i,j)+\epsilon V(j,i).
$$
This can strictly beat every common action throughout [the H17 box](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#11-neighbours-and-when-to-choose-it) exactly when $\epsilon<312/4661$. For sufficiency use the far single on the low label and far double on the high. Each difference to a fixed common action is affine separately in $u,\omega,p,\epsilon$. At zero error the smallest corner gap is $1565109/16777216$ and at the threshold they are all nonnegative. Successive interpolation proves strictness below it.

For necessity set $(u,\omega,p)=(3/4,7/8,5/8)$. The far single scores $1418129/131072$ and $292343579/33554432$ in the two states, the far double $43815019/4194304$ in either. On a low label the posterior high probability is $3\epsilon/(1+2\epsilon)$. At the cutoff it equals $936/5285$, which multiplied by $\omega$ gives the indifference point $117/755$. All 49 label policies tie or trail the double here and at error one half. Each comparison is affine between these endpoints. The test settled 34,524 histories over 441 opening maps on eight corners and the center, then evaluated 3,087 noisy scores. At the center even error $1/8$ earns 9.94344629 against 9.63950205 with no signal.

**Remaining advantage of the exact report.** Require that conditional on the opening count and eligible side the feed disclose nothing else about the draws to come. Write $L_z(i)=\max_j Q_z(j)-Q_z(i)$, $G(t)=\min_i[(1-t)L_8(i)+tL_{10}(i)]$. For conditional report masses $a_s,b_s$ at eight and ten the exact gap is
$$
 D=\sum_s\min_i[(1-u)a_sL_8(i)+u b_sL_{10}(i)] .
$$
The pointwise minimum permits private randomization. For continuous observations use densities with respect to the sum of the two laws and integrate. Since the losses are nonnegative, replace both $a_s,b_s$ with the smaller one to lower-bound the gap. With overlap $R=\sum_s\min(a_s,b_s)$ this gives $D\ge R G(u)\ge R\cdot1685397/16777216$. Reveal the exact count except on an independent fraction $R$ of openings to attain the first inequality. The limiting §11 corner attains the second as well.

Using the smaller **prior-weighted** coefficient instead gives $D\ge 2eG(1/2)$, where $e=\sum_s\min((1-u)a_s,u b_s)$ is the smallest classification error. Pool unconditional mass $e$ from each state and reveal the rest for equality. With both measures known and $\beta=\min(u,1-u)<1/2$, a sharp joint lower bound is
$$
 D\ge xG(u)+yG(1/2),\qquad x=\frac{(1-\beta)R-e}{1-2\beta},\quad
 y=\frac{2(1-\beta)(e-\beta R)}{1-2\beta}.
$$
Indeed at each posterior $t$ the contributions per unit of mass to overlap and error are $\min(t/u,(1-t)/(1-u))$ and $\min(t,1-t)$. Split $t$ between its adjacent endpoints in the ordered set $\{0,u,1/2,1\}$ preserving its mean. This preserves both contributions. Concavity of $G$, a minimum of affine functions, makes the new regret no greater. Solve $R=x+y/[2(1-\beta)]$ and $e=\beta x+y/2$ for the resulting masses at $u,1/2$. Remaining masses at zero and one contribute zero. For each posterior with mass $m$ emit its own symbol with conditional probabilities $m(1-t)/(1-u),mt/u$. This attains the bound. At a half prior $e=R/2$ and the overlap result suffices.

At the center, three feeds with 75% best count accuracy give different gaps. Independent revelation half the time gives .22055662, symmetric 25% error gives .27261566 and emitting a low label with probabilities $(1,1/2)$ gives .32381353. The latter is the largest possible at that accuracy. Pool the symbols with $a_s\ge b_s$ separately from the rest. Pooling preserves overlap and cannot improve the rival. The first symbol has conditional probabilities $(r+1/2,r)$, $0\le r\le1/2$. The second always favors the far double, optimal at both the half and unit posterior. For each fixed first-symbol action the slope of regret in $r$ is its average loss at a half prior less the corresponding loss of the far double, hence nonnegative. Maximizing at $r=1/2$ proves the upper bound. An independent replay checked 8,268 histories and 3,757 binary feeds.

**Why the conditioning matters.** Suppose instead a counterparty commits in advance to opening or closing. At the center let a new preview flag a potential one-lot fill that would preclude the next expansion. It warns only at ten with creation, an event of probability $3/8$. The other three cases have identical conditional opening scores. In the [seven planes](#when-does-the-contract-count-change-the-first-order) substitute $z=p$ on a warning and zero otherwise. Even though the count is still uncertain, the truthful preview yields 10.19089359 against 10.08061528 for the count alone. Apply the same independent flip calculation to those two score vectors at prior $3/8$. Of 49 lines only three begin above the count-only value. Their crossings are $31349/4958186$, $88103/1306894$ and $86383/1041201$. The last, for far one versus far two, sets the threshold. At 5% error the preview alone earns 10.12357723, both sources together 10.14726911. The replay checked 772 histories with deterministic counterparty types. This hypothetical preview changes the information schedule. The actual 1560 report is unavailable at the opening.

### What information and orders can the margin dealer keep?

Apply each [earlier mandate](metrics.md#what-is-the-value-of-the-opening-count) with its own resources. H17 requires a different calendar. The tests below grant a dealer access to those other markets while retaining specific restrictions on its decisions. They compare funded opportunities under each original objective.

**M09 and forced sales.** At the [maintenance boundary](metrics.md#which-price-compensates-for-a-maintenance-change) both sizes pass the opening deposit and maintenance tests. After reserving the larger fee, $42-1/16-2(1/4)>40>25$. The distinction is whether the dealer also uses the announced maintenance rule to price a possible compulsory close. Write $L(y)=\exp(-y/128)$ and $r=1/128$. On tight and loose respectively M09 maker incurs
$$
 A=L(13/8),\qquad B=(1-r)L(27/8)+rL(-893/16).
$$
Grant the rival free submissions and free terminal marking. One lot has loss $S=L(15/8)$ and two on loose give $T=(1-r)L(15/4)+rL(-223/4)$. If the tier is ignored in pricing, the double incurs $T+xs[L(-151/4)-L(15/4)]>1.03512$ on the stated rectangle. The single wins. But one opening ticket and one subsequent reduction suffice to reproduce M09 exactly if the tier **can** be used in pricing. With the fee grants that policy gives .98053807 at the center, ahead of paid M09 at .98291783.

Allow the tier to inform sizing on an independent fraction $\alpha$ of visits. The best rival then has loss $S-\alpha(1-x)(S-T)$. Comparing with $xA+(1-x)B$, the strict threshold on $\alpha$ is
$$
 \frac{S-xA-(1-x)B}{(1-x)(S-T)}.
$$
It decreases in $x$ since $S<A$ and $S>T$. Across $.4\le x,s\le .6$ the limiting threshold is .41844369 at $x=.6$. Replaying all 972 settlements on the nine test points gave the same paid and free outcomes and all nine ties. The strict comparison with H17's current permission test alone requires that **no** other opening field be used to reconstruct the tier.

**M11 and two sellers.** In [Split allocation](metrics.md#can-either-name-alone-match-the-pooled-bids) an order sent at second 15 reaches the seller at 30. Even a successful immediate order reports at 45, the seller's cutoff. No receipt-dependent second ticket can arrive in time. The later appointment has resale buyers. With the original four endowed shares and 400 cash, M11 maker's loss at cheap-B probability $d$ is
$$
 (1-d)\,.500111904321+d\,.415591401693
$$
to the shown precision. A one-ticket rival with 800 cash and a free final mark buys two A at 94 on either image. Its loss .50842543 exceeds M11's throughout. Grant one post plus one immediate order in the chosen name instead. Posting one A at 93 and buying one at 94 earns 12.5 before variation. It gives loss .47575942. Intersecting with M11's line gives a strict M11 advantage for $d>.28812511$ to eight decimals. With two endowed shares of the chosen name and 600 cash the split gives .50112891 and M11 wins throughout.

Allowing two new shares across both books and 800 cash gives .47039128 on cheap B and .47575942 otherwise, moving the crossing to .30766587. A third share can overturn the choice at $d=1/2$. Keep the original endowment, buy two A immediately and post for one B, then use paid passive resales. The largest hold $2(94.25)+96.125=284.625$ fits the 300 authority. Loss .43635594 beats .45785165. This requires both concurrent orders and three new lots. A separate account reconstruction checked 832 rival settlements, 192 M11 histories and 704 reweighted values.

**H01 and the missing side.** On [the closing appointment](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#11-neighbours-and-when-to-choose-it), the earlier trade directions are enough to recover the peak. H17 retains both. Grant the rival the whole equity history, knowledge of the final quantity, free tickets and no fees. Keep one order before the anonymous final customer reveals its direction. Even if the dealer knows which quantity it could fill, one side meets that customer only half the time. The free prefix earns four. After selling first a second lot earns two. After buying first a second lot incurs the 16 penalty on the adverse half of innovations. Its increment $2-8$ is negative. Crossing costs at least four and cannot improve the maximum. Thus the one-ticket upper value is $4+x(1+\pi_s R)$. Against H01's paid two-sided score the margin is
$$
 (1-f)x(1+\pi_s R)-2f-4c \ \ge\ 615/1024.
$$
The smallest value uses $x=R=7/8,\pi_s=1/2,f=1/8,c=1/16$. A complete replay of 720 plan calls and 3,696 histories covered both modes, all 64 mode and corner combinations and six preset tests. At the three presets the free one-ticket rival earns $673/128$, $46103/8192$ and $11/2$. Allow two tickets and both earlier directions and the free rival earns $417/64$, $29719/4096$ and seven. At equal charges it can tie H01.

With a symmetric clue predicting the anonymous side with accuracy $a\ge1/2$ independently of quantity and news, replace the half chance by $a$. The free rival scores $4+2ax(1+\pi_s R)$. H01's uniform lead survives exactly below the smallest $(2-f)/2-(f+2c)/[x(1+\pi_s R)]$, which is $1903/2576$. The side test evaluated 320 rows including the equality and points $10^{-6}$ to either side. A claim based only on missing peak information would miss this boundary.

### How many lots must the dealer be allowed to offer?

On [Durable limits](environment.md#two-spot-books-serving-one-routed-seller) a customer can sell two shares. Restricting the dealer to two **fills** leaves every H18 choice available. Restricting it to two **submitted lots** removes the winning offers. Keep the [comparison box and paid scores](metrics.md#what-is-the-value-of-quoting-for-the-routed-parent). Write $x,p,u$ for attendance, probability of the larger cap on A and probability of toll two. Denote $(N_2,I)$ by $\alpha$ and $(F_2,N_2)$ by $\beta$. The dealer chooses the former when splitting is free and the latter when it costs two.

Allow lotteries and limit the **mean** sum of opening sizes across both books, counting IOC as well as passive orders. Keep both wallets funded against the full pair on every draw. At toll zero the best successive choices at limits zero through three are silence, $(N_1,-)$, $(N_1,N_1)$ and $\alpha$. At toll two use silence, $(N_1,-)$, $(I,N_1)$, $\alpha$ and $\beta$. Subtract successive paid scores to obtain the value per additional lot. Weight the available quantities by each toll's probability. Starting from zero, the next increment always has the largest still available slope.

| Mean lots after the change | Choice that changes | Gain per extra mean lot |
|---:|---|---:|
| $1$ | First near single at either toll | $644x/64-1/8$ |
| $2-u$ | Second near single when splitting is free | $315x/32-1/8$ |
| $2$ | Immediate plus near single at two | $4935x/512-1/8$ |
| $2+u$ | Use $\alpha$ at two | $637xp/1024$ |
| $3$ | Use $\alpha$ at zero | $x(637p-210)/1024$ |
| $3+u$ | Use $\beta$ at two | $d=x(5152-4739p)/16384$ |

These slopes are positive and decreasing. For a proposed limit between two rows, randomize between their policies. To prove optimality, extend the line through those two values and compare its height at every other policy's mean size with that policy's score. The difference for each fixed contingent choice is affine separately in $x,p,u$ because sizes depend on the toll alone and each slope is independent of $u$. All 1,296 contingent choices passed all six inequalities at the eight corners and center, 69,984 comparisons. A distribution over choices preserves each inequality. Beyond $3+u$ the unconstrained optimum is feasible. In particular the shortfall for a mean limit $b$ between three and $3+u$ is precisely $d(3+u-b)$.

When also varying contact, reach and survival on the [extended box](metrics.md#what-is-the-value-of-quoting-for-the-routed-parent), the difference of the last two candidates need no longer support the other policies. A constant slope $345213/67108864$ suffices. Subtract from the optimal score at each toll the score of each alternative and this slope times the difference in sizes. The 128 corners with separate survival probabilities have nonnegative residuals. Interpolation and averaging give a minimum gap of $345213/268435456$ at a mean limit of three. The rule using $\alpha$ at both charges attains equality at a corner. The equal-survival check used 4,608 conditional scores and 35,200 paid rows including the optimum.

### How much of a routing charge must the dealer observe?

For a dealer with all four lots, let $a_s,b_s$ be the probabilities of report $s$ given toll zero and two. Conditional on the toll, the report contains no further information about the seller or future news. Use
$$
 L=(1-u)(18914p-5152),\qquad H=u(5152-4739p).
$$
On the comparison box $L>H>0$. The [two candidate scores](metrics.md#what-is-the-value-of-quoting-for-the-routed-parent) apply at each posterior. Using $\beta$ on a zero toll loses $xL a_s/16384$ in unconditional score for this report. Using $\alpha$ on a high toll loses $xH b_s/16384$. Choose $\beta$ only for $H b_s>L a_s$. Sum the smaller losses over reports for the exact loss to the fully informed dealer.

With symmetric label error $\epsilon\le1/2$, the gain over the best three-lot dealer is $x\max(0,H-(L+H)\epsilon)/16384$. The high signal ceases to change the bid at $\epsilon=H/(L+H)$. The cutoff rises with $u$ and falls with $p$. It is $913/6075$ at the center and falls to $383/13409$ at $(p,u)=(7/8,1/4)$. Equal classification accuracy can mask different order quality. At the center, false-high and false-low rates of $(.2,0)$, $(.1,.1)$ and $(0,.2)$ all give 90% accuracy. Their respective gains over three lots are zero, .01427603 and .03413162.

For a numerical indication $K+E$ with independent error supported on $[-b,b]$, the largest possible loss over known error laws is
$$
 \frac{xH}{16384}\frac{1-r^{1-m}}{1-r^{-m}},\qquad m=1+\lfloor b\rfloor,\quad r=L/H.
$$
To prove the bound, round the observation down to bins of width two starting at $-b$. Discarding precision can only increase the minimum loss. If $p_i$ is the error mass in bin $i$, a high toll shifts the index up by one. Only the shared bins $1,\ldots,m-1$ contribute. Bound each $\min(Lp_i,Hp_{i-1})$ above by a weighted average with first weight $w_i=(r^i-1)/(r^m-1)$. Using $w_0=0,w_m=1$, every $p_i$ has the same coefficient $Lw_i+H(1-w_{i+1})$, the stated bound before multiplying by $x/16384$. Put masses proportional to $r^{-i}$ at $-b+2i$. Prices then agree exactly on shared bins and both costs tie there. Errors smaller than one in absolute value disclose the charge. At $b=1$ the worst law at the center loses .03625256 of the .04266453 available. If the error depends on the charge, a constant report of one can already conceal it completely.

A change in the **actual charge** acts differently. Permit a nonnegative real amount only for this test. A split wins when its gross improvement exceeds the charge [arXiv:2609.19013 pp. 6–8, 27]. With discount $3/2$, two near singles can gain $1/2$ by splitting. At four, two single capacities add the smaller surplus, two or three. Against a site accepting both shares, switching one to the better bid adds at most one. This exhausts the positive breakpoints. Ties go to the unsplit action. Under $\beta$ with A wide and discount four the seller moves from $(1,1)$ to $(2,0)$ at exactly one. On the whole box $\alpha$ wins below one and $\beta$ from one upward. Evaluating all 36 actions on the five cells gave minimum margins $1827/32768$ below and $24129/524288$ above or at one. Repeating the quadratic interpolation of the [common action proof](metrics.md#what-is-the-value-of-quoting-for-the-routed-parent) for all six low and high cell pairs left 1,224 coefficients at least $1827/131072$. Thus the categorical report result still holds for the event of paying at least one, under the original independence assumptions. The numerical error formula needs two true prices separated by two.

The charge tests covered 25,860 paid histories, 3,240 conditional scores and 1,920 report laws. The additional prices used 9,072 allocation tests and 13,360 priced outcomes. Only zero and two are eligible live charges, subject to their probabilities.

### Can a venue indication or a first receipt replace the two bids?

Suppose both dealers receive the same indication of which venue can accept the larger child. Keep other draws independent of its noise. Name the more likely venue first and let $\pi\in[1/2,1]$ be the conditional probability that it can take two. The $\alpha,\beta$ pair is still feasible. The [two scores](metrics.md#what-is-the-value-of-quoting-for-the-routed-parent) with $p=\pi$ give
$$
 T=x[(1-u)(20174+637\pi)/1024+u(327936+5453\pi)/16384]-1/4.
$$
Exchanging locations preserves these scores because the relevant routes have the same cash and closing count under any remaining tie. The best single site, even with both roles, gives $B=x(644+637\pi)/64-1/8$. Checking all 11 one-site choices at both tolls and the endpoints of $x,\pi,u$ gives $T-B\ge28951/262144$. The bound carries over by separate affinity and averaging over reports. H18 may improve further by optimizing the pair after each report.

Now restore the original $p$ and reveal the true cap orientation **only to the one-site rival** with independent probability $z$. Its score rises from $B(p)$ by $zx\,637(1-p)/64$. The corner differences against $T(p)$ stay strictly positive exactly for $z<5777939/5870592$. At $(x,p,u)=(3/4,5/8,1/4)$ complete disclosure to the rival reverses the ranking by $92653/2097152$. A common report and a private advantage have different implications for the [M06 comparison](../medium/M06-location-of-a-single-customer-liquidity-commitment.md#11-neighbours-and-when-to-choose-it).

An [M05](../medium/M05-executable-replacement-at-a-funded-second-book.md#11-neighbours-and-when-to-choose-it) order conditional on the first IOC report at 636 could reach the other book at 648. The seller has already routed at 642. For an upper bound, let the rival observe the first IOC result in time to choose any one of six orders on the other book, including another IOC under the original survival draw. For each of $2\cdot6^2=72$ maps per toll, sum the rows with a miss on the first site using the second action for misses, and the rows with a hit using its other action. The first fill law is independent of that second action. Include inactivity among the misses.

The best choice takes immediately at the less likely wide site, then posts one near on a fill and two near on a miss. It earns exactly the score of $\alpha$. After buying one, a second share on the other bid cannot be used. Pricing each map at the $x,\pi$ endpoints proves that none does better. This leaves $xu(5152-4739\pi)/16384$ for the simultaneous pair, at least $1239/262144$, increasing to a minimum of $24129/2097152$ on the original box. The checks used 10,546 paid histories, 1,512 conditional pair scores and 3,024 contingent choices. A rival free to post both opening bids after the same report can match H18.

### Which earlier controls still matter against a routed bid?

Retain each [earlier service and terminal risk measure](metrics.md#what-is-the-value-of-quoting-for-the-routed-parent). The following tests grant the competing dealer additional rights on those services.

* **M05.** With 500 committed, the remote offer at 105 can depend on the first bid at 96 filling. Among 74 deterministic plans the other 73 lose by more than .01282101228 in expected exponential loss on the stated rectangle. The closest at $(.94,.96)$ uses an immediate sale with floor 98 on a fill. All 296 paid branches and 292 corner differences were checked. The 41 plans unable to condition a remote action on a receipt still lose by more than .02117454323. At the center let the authority to condition arrive independently after the first bid with probability $g$. The best continuation after bidding 96 now gives $(1-g)\cdot.473282546261+g\cdot.436037346994$ to displayed precision. Buying immediately at 97 and selling remotely gives .466757881793. Comparing the lines for each common first action switches the preferred bid to 96 at $g\simeq.17518135$.
* **M06.** With 600 committed and one order per book the best response is silence. Permit both sides on one book. Only the two orderings of the indicated 98 bid and 102 offer attain the minimum among 1,201 choices per indication. A deterministic alternative on just one indication loses at least $r\exp(-7/16)(\exp(1/8)-1)/2$ at paired flow probability $r$. The closest pair gives up one tick on a matched trade on the first indication, with the other indication unchanged. The second indication replaces $-7/16$ by $-3/8$. The minimum exceeds .01289506537 on the original rectangle. There were 16,814 settlements and 19,184 corner comparisons. In both exponential tests a lottery can approach equality by putting almost all weight on the original decision.
* **H03.** At capital 900 condition on the [same passive intake of two lots](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it), reached with probability $49/64$. Keep cancellation, retained rank and paid local restoration. Count only new disposal tickets. With first IOC survival probabilities $x,y$ on A1 and A2 and last probabilities $u,v$, put $C=xy+[x(1-y)+(1-x)y]v$. With four tickets the best completion probability is $C+(1-x)(1-y)uv$. With at most three on every history it is $C+(1-x)(1-y)/16$. In both cases try both sites and retry A2 if one sale is needed. After two misses a single new A1 two-lot post needs a sweep of five. With two tickets use A2 first, repeat after a hit and post two on A1 after a miss, giving $yv+(1-y)/16$. At the center the three probabilities are $51/64,97/128,37/64$. The two-ticket result even allows both tickets on one book.

For the last comparison, vary $x,u$ independently between $31/64$ and $33/64$ and $y,v$ between $47/64$ and $49/64$. The queue recursion with each ticket limit gives the stated optimum at all 16 corners. Each displayed policy is fixed throughout. Every fixed rival uses each survival draw at most once, so each difference is separately affine. The minimum four-ticket advantages over three and two are at least $558465/16777216$ and $3422625/16777216$. For $u=x,v=y$ the first advantage is $(1-x)(1-y)(xy-1/16)$. Its partial derivatives have signs of $y(1-2x)+1/16>0$ and $x(1-2y)+1/16<0$. Thus its minimum is $625185/16777216$. Replaying the fixed controls gave 9,468 paid histories. Three tickets already suffice to tie on Busy second queue and Costly delay.

A **mean** budget of three new tickets after intake lets the full rule through. Its mean is $4-x-y$. To test a mean budget of two at the center, subtract $1/4$ per fresh ticket in the queue recursion, retaining every physical action. The resulting maximum of success probability less one quarter of mean tickets is $1/8$. Adding back $2/4$ bounds success by $5/8$. Repeat A2 only after its first success to get $(9/16,7/4)$ in probability and mean tickets. Trying both, then retrying A2 only after exactly one success, gives $(3/4,5/2)$. Mixing the latter with probability $1/3$ attains the bound. At the 16 independent corners the same price gives a gap to the full rule of at least $2685345/16777216$, extending by the fixed-policy argument. The additional replay covered 18 controls and 2,988 paid histories.

### Can information replace a second opening lot?

Use [Changing access](metrics.md#what-does-learning-the-sellers-chance-of-a-later-sale-buy), with $L,R$ the two appointment chances and $F=(2,2),N=(1,2)$ the far and near bids. Paid H19 starts with $F$ at $L$, $N$ at $R$ and takes two shares on a live ask. Each of its three neighbours can initially bid for just one share from flat. Grant them all prices, both continuation sizes and no ticket costs. An upper bound on attainable gain comes from choosing the best of the twelve complete plans **after** the event. This is a comparison with hindsight. The seller still sees the public chance and the chosen bid alone, in addition to its own private information.

Draw potential appointment success $U$, first priority $V$ and news sign $\xi$ once for the hour. For each bid recompute the seller’s cross and wait indicators $C,W$ by [the seller's rule](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#4-policy), both zero on absence. For discount $i$, initial size $n$ and later size $k$, use
$$
 q=nC+kWUV,\qquad Y=q(6+iC-4Z+4\xi-2f),\qquad \ell(y)=(127/128)^{8y}.
$$
Allow silence, or one share at any of three discounts, and $k=0,1,2$. Every ordinary choice has loss at least $\min_{i,n,k}\ell(Y)$ on that very draw. For partial information take conditional means within each information set before minimizing. The last two rows with foresight can skip even a profitable-looking purchase when the closing sign will be adverse.

| Information at the first order | Conditional loss at $L$ | Conditional loss at $R$ | Prior mean at the preset |
|---|---:|---:|---:|
| Appointment report, free tickets | .786072029062 | .799891783586 | .792981906324 |
| Also type, delay cost and guard | .759959376126 | .797163617110 | .778561496618 |
| Also appointment success and priority | .742874141365 | .797163617110 | .770018879238 |
| Also news | .728659631500 | .742241836347 | .735450733923 |
| All of the above, execution fees waived too | .719955009731 | .733579138152 | .726767073942 |
| Paid H19, public report only at opening | .642508260447 | .745953490334 | .694230875391 |

The high report alone reverses the last two comparisons with H19. For example, with all charges waived let $d_L,d_R$ be the rival’s excess losses at the two reports. At fixed conditional laws the prior advantage disappears at $u=d_L/(d_L-d_R)\simeq.86223335$.

Within each report interval all 168 endpoint comparisons of seller decisions agree across that interval. For a fixed realization of the draws, the cash of each plan and hence its minimum loss are constant there. After weighting, the gap to paid H19 is affine in each of the nine [box coordinates](metrics.md#what-does-learning-the-sellers-chance-of-a-later-sale-buy) with separate guard passes $r_1,r_2$. The minima on 512 corners are .029051029288 with $f=1/8$ and .021008657492 with $f=0$, to displayed precision. A second calculation split 2,502 calculator rows for the first case into 20,736 elementary outcomes, matching both the probability and gain of each row.

On the physical line $r_1=r_2=r$, let $B_j$ be the conditional hindsight loss at guard $j$ with both fees waived. Guard three expands the customer’s immediate choices only for the third discount. Any third-discount bid ineligible at guard two can be replaced by silence with the same continuation. All other choices remain available with identical effects, so $B_3\le B_2$. Its weighted loss is $B_1+r(B_2-B_1)+r^2(B_3-B_2)$. H19 uses at most the second discount, making its loss affine in $r$. The gap is therefore concave in $r$ and the minimum occurs at an endpoint. The sharp gap is .021018922854 to displayed precision, at
$$
 (x,p,b,s,r,L,R,u)=(7/8,9/16,1/16,15/16,7/8,3/8,7/8,1/2).
$$

**A mean opening limit changes the information needed.** Allow two shares subject to $E[n]\le1$, keeping the report, free submissions and ordinary execution fees. Reveal the type at the late ask. Two late shares already minimize conditional loss for either type throughout the box. For every one of $7^2$ contingent bids, compute the gap to paid H19 plus $(E[n]-1)/16$. All 25,088 corner tests give at least .021283630325, attained to that precision by $F$ at low access and silence at high access. Each bound extends by separate affinity, then by averaging over randomized bids. With the mean constraint the adjustment is nonpositive, proving the gap for a dealer whose opening information is the public report.

Now disclose attendance, type, cost and guard at opening, charging all fees and tickets. On the preset bid two at $i=\min(J,2+Z)$ if the seller attends, $(d=3\text{ or }H=L)$ and $(Z=0\text{ or }J\ge2)$. Otherwise abstain. Take two if offered. Every positive bid executes. Its mean submitted size is $2x(1-u+ub)(1-p+pr)=64935/65536$. The loss .686979083661 beats H19. To check the use of private information, hold the bid, cost and type fixed in the matcher. Recover the three guard losses from the quadratic above at $r=1/4,1/2,3/4$, then pick the bid appropriate to each guard. All 24 comparisons agreed with direct settlement across 33 runs and 354 histories. The one-lot bound with hindsight requires a limit on each opening.

### How accurate must the report about the seller be?

Keep both opening lots. Let the dealer with free tickets see signal $j$ with masses $a_j,b_j$ under $L,R$. The signal gives no more information conditional on the true level. The seller knows the level and the dealer learns it by the late decision. Denote the [optimized loss after fixing a bid](metrics.md#what-does-learning-the-sellers-chance-of-a-later-sale-buy) by $V$ with fees and $V^0$ with free tickets. Two late shares are optimal even if the type is revealed then. At both charges the other five bids lose to each of $F,N$ at each level. Put
$$
 A=(1-u)[V_L^0(N)-V_L^0(F)],\quad B=u[V_R^0(F)-V_R^0(N)],\quad
 G=(1-u)[V_L(F)-V_L^0(F)]+u[V_R(N)-V_R^0(N)].
$$
Relative to perfect information, bidding near costs $Aa_j$ in unconditional loss on signal $j$. Bidding far costs $Bb_j$. Choose near on equality. The free rival's minimum excess over paid H19 is $\sum_j\min(Aa_j,Bb_j)-G$. At the preset $A=.015267852419$, $B=.024819953861$ and $G=.010589950669$. Perfect disclosure makes the advantage of free tickets decisive. An uninformative report gives H19 an advantage of .004677901750.

* For a symmetric bit error $e\le1/2$ the sum is $\min(A,B,e(A+B))$. Because $\min(A,B)>G$, H19 wins for $e>G/(A+B)$. The threshold is .264168874568 at the preset and reaches .354496515924 at $x=7/8,p=7/16,b=3/16,s=15/16,r=7/8,L=11/32,R=7/8,u=3/8$.
* For arbitrary signals with total variation $\delta=1-\sum_j\min(a_j,b_j)$, the sum is at least $(1-\delta)\min(A,B)$. Reveal the level with probability $\delta$ and otherwise give a common symbol to attain the bound. H19 wins against every such signal for $\delta<1-G/\min(A,B)$. This cutoff is .306388981348 at the preset and reaches its minimum .076209399218 at the same corner as above except $s=13/16,u=1/2$.

After multiplying by positive denominators the uniform comparisons reduce to separately affine inequalities. Check all 512 corners and observe that the extreme corners use equal guard probabilities. Direct optimization over seven openings verified 18,468 binary report cases, including asymmetric errors. Repricing at 14 physical settings and both charges matched 1,176 conditional losses and 14,840 settlements.

### Why can the bid change at the same overall fill rate?

On [Patient sellers](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#4-policy) at $H=7/8$, stress the assumption of common priority. Let $s_z$ govern only the order of the two buyers on success. The outside buyer still guarantees the seller's proceeds. With a near single, either type waits with probability $31/32$ given attendance. Hold the overall priority $s=(7s_0+s_1)/8=31/32$ fixed after that bid. The ask is eligible with probability $e=3255/4096$, and any positive IOC wins with unconditional probability $es=100905/131072$. Yet the adverse fraction of those wins is $\rho=4s_1/31$.

Write $G_z(k)=R_z(0,k)$ from H19 §4, including the eventual sale ticket. Given eligibility the loss for a positive order is $T(k)=\ell(-c)[1-s+s((1-\rho)G_0(k)+\rho G_1(k))]$. It replaces one in the opening calculation with weight $e\ell(-c)$. Put $\Delta_z=G_z(2)-G_z(1)$. Here $\Delta_0<0<\Delta_1$ and both orders beat silence throughout $3/4\le s_1\le1$ by checking the endpoints. Two shares win exactly for $\rho<-\Delta_0/(\Delta_1-\Delta_0)\simeq.123009691562$, or $s_1<.953325109602$ to displayed precision.

| $s_0,s_1$ | Adverse share after the single | $T(1)$ | $T(2)$ | Best complete triple | Loss |
|---|---:|---:|---:|---|---:|
| $1,3/4$ | $3/31$ | .52092643 | .47373963 | $(1,1,2)$ | .57190116 |
| $31/32,31/32$ | $1/8$ | .56155413 | .56513387 | $(1,2,2)$ | .63776841 |
| $27/28,1$ | $4/31$ | .56735809 | .57819019 | $(1,2,2)$ | .64050543 |

After the double only type zero waits and priority becomes $s_0$. The **opening** changes first. For $t=s_1$ let $d(t)$ be the loss on $(1,1,2)$ less that on $(1,2,2)$. Both losses are affine, as are the other 19. They tie at $3/4-d(3/4)/(4[d(1)-d(3/4)])\simeq.939065035636$. The two winners minimize at their respective endpoints and at the tie, where every other plan loses by more than .00265062. This proves the two intervals. Checks reweighted eligible wins by $s_z/s$ and misses by $(1-s_z)/(1-s)$ and matched direct enumeration. Altering the seller’s chance of trading at all would also require recomputing the customer response.

### When do the other dealers beat H19?

Keep the [earlier reverse experiments](metrics.md#what-does-learning-the-sellers-chance-of-a-later-sale-buy), with their specific trading rights, capital and risk measures.

**E03, choosing the side of trade.** On [the sweep branch](../easy/E03-competing-quotes-when-the-inside-midpoint-selects-order-side.md#11-neighbours-and-when-to-choose-it) disclose the branch and permit a free choice of up to two interior lots on a single side, even at distinct prices. An immediate order loses on every mark. Removing it preserves the touch because four outside lots cover two immediate lots and at most one old lot taken after the refill. Only the best remaining price can execute against the single customer.

At hurdle 3.75 a pair of bids at 95 gives shortfalls $(0,1.07)$ conditional on a bid or ask sweep. In the second case the remaining book is 95/107. The highest private value misses and the lowest pays 3.22 after fee, giving $(3.75+.53)/4$. Bidding 96 or 97 attracts no extra trade. At 98 or higher the lowest two marks alone cost at least $(3.53+2\cdot1.53)/4$. With two offers at 106 the shortfalls are $(.945,0)$. After a bid sweep the book is 94/106. The lowest mark misses and the highest earns 3.72, giving $(3.75+.03)/4$. Prices 103 through 105 add no trade, and at 102 or lower the upper two marks cost at least $(4.03+2\cdot2.03)/4$. The two extreme pairs already achieve zero when their own side is swept.

The best unilateral shortfall is therefore .4725, versus .095 for E03. With sweep probability $\eta$ the excess including the primary branch is $[.154375(1-\eta)+.3775\eta]/500$, positive for **every** $\eta$. The same differences hold at hurdles 3.74 and 3.76. An independent settlement in cents matched 1,260 primary and 1,086 sweep outcomes. If only the rival receives a preview of the sweep side with symmetric error $e\le1/2$, minimizing the two shortfall vectors on each indication gives $\min(.4725,1.0075e)$. At $\eta=1$ the ranking reverses below $e=38/403$.

**M02, pricing forced orders.** On [the one-visit market](metrics.md#how-much-does-knowing-the-forced-side-before-pricing-buy) use $\gamma=.1,x=.001,y=.5,c=1/1024$, equity 500 and the section’s $a,b,h,F,B,R,D$. The unilateral dealer sees the pressure sign before pricing. Give it a binary alert with probabilities $\alpha$ for forced and $\beta$ for ordinary flow. Given type the alert supplies no other information. For forced posterior $z$ improving the indicated price has loss $zb+(1-z)(a+1)/2$. Joining either touch has $z+(1-z)(1+h)/2$. The better of these dominates silence, improving on the other side and immediate trades. The lines cross at $z=(a-h)/(2(1-b)+a-h)\simeq.543345319$.

Put $C=r(1-b)$ and $E=(1-r)(a-h)/2$. On $.75\le r\le.875$, $C>E$ so without an alert improve. Relative to this default, joining on selected observations saves
$$
 U=\max(0,\beta E-\alpha C)+\max(0,(1-\beta)E-(1-\alpha)C).
$$
Allow free tickets and the best displaced trade with loss $D_* =\min(e^{-7\gamma/4},1-y+ye^{-47\gamma/8})$. Paid M02 wins when $(1-x)(F+B-U)+xD_*>(1-x)R+xD$. Let the alert copy the true indicator with probability $t$ and otherwise report an independent Bernoulli draw of mean $r$. Then $\alpha=t+(1-t)r$, $\beta=(1-t)r$. Only the absence of an alert can cause a switch to joining. At $r=.8$ this switch begins at $t=.32081835$, and the rival beats M02 above $t=.45682412$ to displayed precision. The corresponding ties in loss at $r=.75,.875$ are .42262082 and .49821753. Checks compared the 13 normal and 15 displaced choices, 1,089 likelihood pairs per $r$ and the ties with offsets $10^{-6}$. Errors were below $10^{-14}$.

**H02, another bid after denial.** On [Selective demand](../hard/H02-buying-information-with-a-small-firm-quote.md#11-neighbours-and-when-to-choose-it) fund 100 and maximize $E[Y-9Q^2/32]$. Give the rival every H02 plan except those that post a near single after denial of a first order at $d=2$. This leaves 567 of the 595 plans. H19 itself has no second passive intake. Conditional on denial the near single adds $-1/8+(15p/16)(11/32)$, while the far double adds $-1/8+(15p/16)(9/64)(259/128)$. The last factor averages $43/32$ and $9/4$ in weights $1/4,3/4$ because the far order can receive one or two shares. Weighting the difference by the denial probability $1/4$ gives $7275p/524288$.

For each plan intersect its affine score in $p$ with every competing line. Both winners start at $d=2$, stop after a hit and switch from taking two to posting two at distance one after an admitted miss at $p=291069/321565$. On denial the full policy switches from silence to a near single at $64/165$ and the restricted one to a far double at $16384/34965$. Thus the full advantage is
$$
 \min\left\{\max(0,(165p-64)/2048),7275p/524288\right\}.
$$
On $[1/2,7/8]$ even the best of all 594 alternatives to the unique winner has the second deficit. The result uses 7,735 score comparisons across the three markets and 113,456 funded outcomes for 1,814 plans. The denial restriction costs nothing on Occasional contact and Deep concession, where the optimal first action is silence.

### Does hiding the transfer count require the same sale on every history?

Consider [H20’s comparison with a common sale](metrics.md#how-much-does-distinguishing-a-transfer-from-a-sale-buy). A dealer can randomize its first price. Even after the same $Q$ fills, paid cash can therefore differ. Requiring the same **distribution** of intermediate orders given $Q$ under both transfer reports might still allow different correlations between the earlier price and the sale. Exponential utility makes those correlations relevant. Here the stated bound survives this extra freedom.

For a fixed complete plan let $p_2$ be the probability it buys two at the opening and $s_0,s_1$ the two sale decisions following that fill, indexed by the transfer indicator $B$. Write $H_0(s)$ for the conditional loss after a filled opening $(2,2)$ with $B=0$, including all charges, sale action $s$ and a last bid $(2,1)$ on any positive sale, silence otherwise. These last bids minimize loss at all 128 corners. Add to the plan's expected loss the correction
$$
 (1-u)p_2[H_0(s_1)-H_0(s_0)].
$$
Use zero if $p_2=0$. The opening is chosen without information on $B$. In any lottery the weights of the constituent plans after $Q=2$ are proportional to their original weights times $p_2$ under either report. Thus equality of the sale distributions cancels the correction on average. For each fixed plan $p_2$ uses only the first pair of reach draws. $H_0$ uses only later ones. The corrected loss stays affine separately in the seven independent probabilities.

At each corner grant the optimal final bid after each actual sale or miss. For opening $(2,2)$ the correction replaces the no-transfer sale by $s_1$ in the score. Group by its distance if it is for two shares. Put every other plan into the last group, leaving the two sale actions unrestricted after a one-share opening. For each endpoint of $u$, average the corner minima in each group by the number of high reaches as in the [interpolation proof](metrics.md#how-much-does-distinguishing-a-transfer-from-a-sale-buy). There are $1+3\cdot4^2+3\cdot7^2=196$ combinations of opening and two sale choices after a fill, hence 25,088 comparisons.

| Group | Least corrected excess at $u=1/4$ among seven averages | At $u=3/4$ |
|---|---:|---:|
| Immediate double | .013105573533 | .004368524511 |
| Near double | .004102471351 | .005297159055 |
| Far double | .004806083323 | .014418249970 |
| Other | .034966899491 | .036684384176 |

The grouped lower bounds extend to every fixed plan, then to the lottery. The least is attained at $u=1/4,r=223/256$ by using the near double at either report. Information predictive of transfers **before the opening** would invalidate the weighting argument.

### How valuable is the fourth share?

Keep the [Balanced transfers region and interpolation weights](metrics.md#how-much-does-distinguishing-a-transfer-from-a-sale-buy). All competitors can see the count and ignore the sale guard. With a two-share position limit and a cumulative limit of three, a second purchase remains possible. Only the last double when $(Q,B,R)=(2,1,2)$ is excluded. For example, $(1,1,1)$ permits both shares of the new child.

| Rival’s restriction | Least excess loss at independent corners | Least grouped average for $u=1/4$ | For $u=3/4$ |
|---|---:|---:|---:|
| One purchase, all charges waived | .062672984814 | .062672984814 | .091484380187 |
| Three cumulative lots, free tickets | .000932503999 | .002391166345 | .036006246907 |
| Exclude only the far double on that history, normal charges | .003705820381 | .003718853858 | .011156561574 |

The middle bound at common reach is attained at $u=1/4,r=227/256$. Bid two at distance two, dispose of both at distance two after no transfers or at distance one after transfers, and bid for one at distance two whenever eligible. The other two common-reach minima occur at $u=1/4,r=223/256$. At that point refunding tickets in the last test permits a near double after immediate disposal and reverses the difference to $-.011474606412$. The checks reweighted 16,576 paid histories on 1,024 plans, including the original comparisons.

For the free-ticket rival capped at three, grant the missing fourth lot independently with probability $\alpha$ **after disposal**. Mix the optimized final losses with and without permission before optimizing the sale and opening. At the middle row's minimizing corner keep the stated opening and sales and bid two at the far price when allowed on the affected history. This fixed plan's loss is $D_0=.6762475127744315$ on denial and $G_0=.6602356592959086$ on permission, to displayed precision. With $L$ the paid H20 loss there, the switch is
$$
 \alpha_*=(D_0-L)/(D_0-G_0)\simeq.149337261206.
$$
At the exact ratio the seven grouped lower bounds at $u=1/4$ are .000243969, .000207315, .000169094, .000129280, .000087844, .000044760 and zero. At $u=3/4$ they all exceed .02883274. For common reach the sharp minimum gap from zero through $\alpha_*$ is $(1-\alpha/\alpha_*)(D_0-L)$. Indeed every fixed plan is affine in $\alpha$ with the two proved endpoint bounds, and the same plan attains both. Above the switch it beats H20 at that corner. At the preset the tie occurs at .608268694613 since the alternative switches to immediate disposal after transfers. Replays used 430 plans and 7,444 rows with the same earlier decisions on grant and denial.

A limit of three **in expectation** lets H20 itself through. Put $w=r^2$. The opening succeeds with probability $w$. Given the fill, it sells both with probability $w$ at $B=0$ and with certainty at $B=1$. An opening miss allows another bid only at $B=1$. Each later bid fills with probability $w$. Thus
$$
 \Pr(Q+K=4)=uw^2,\qquad E[Q+K]=2w+(1-u)w^3+uw(1+w).
$$
The mean increases in both coordinates and peaks at 2.747430567 to displayed precision. At the preset the mean is 2.460026022 and the fourth share is acquired with probability .298359737.

### How much repeat buying would erase the advantage?

Return to the [one-purchase comparison](metrics.md#how-much-does-distinguishing-a-transfer-from-a-sale-buy). Keep free tickets for the rival, execution fees of $1/8$, the actual gross report and a two-share limit at every instant. Charge an allowance only for actual later purchases following a successful first purchase. Set $x=E[K\mathbf1_{Q>0}]$. A bid after an opening miss is free of this restriction. A bid after selling out uses allowance on every share it receives.

With loss $L$ and paid H20 benchmark $V$, any rival matching or beating H20 satisfies, for $\lambda>0$,
$$
 x\ge x+(L-V)/\lambda\ge\min_{\rm plans}\{x'+(L'-V)/\lambda\}.
$$
To compute the minimum use **full terminal loss** plus the quantity charge $\lambda K\mathbf1_{Q>0}$. Dropping the earlier wealth factor from the exponential alone would change the relative price of another purchase. Optimize by successive minimization over the new child, sale and initial order.

The following two plans attain the minimum together at the prices below. Both open with a far double and on a miss submit a far single if $B=1$. After buying two, both try to sell both shares and only bid again after selling out. Plan A offers two at distance two, then bids for one at distance two. Plan B uses the same choices unless transfers occur, when it offers both at distance one, then bids for two at distance two. Consequently $x_A=r^6$ and $x_B=(1-u)r^6+2ur^5$. Use $\lambda=(L_A-L_B)/(x_B-x_A)$ and mix in B with probability $(L_A-V)/(L_A-L_B)$ to attain equality.

| $u,r$ | $L_A$ | $L_B$ | $\lambda$ | Probability of B | Least allowance for a tie |
|---|---:|---:|---:|---:|---:|
| $1/4,223/256$ | .7002512530 | .6841214920 | .1139476987 | .2425050959 | .4712349702 |
| $3/8,7/8$ | .6945703121 | .6703667995 | .1118547277 | .5191837252 | .5611380880 |
| $1/2,225/256$ | .6889417741 | .6566672462 | .1097830263 | .6466829486 | .6510664693 |

For a uniform bound fix the first row’s $\lambda$. At each of 128 independent corners minimize the displayed expression, then group by number of high reaches as before. At $u=1/4$ the seven averages are .4712349702, .4769761960, .4828708315, .4889238180, .4951402328, .5015252925 and .5080843562. At $u=3/4$ all exceed .79239141. Each fixed plan has a value at least this large after averaging. The least is attained by the first lottery on the physical box. Thus H20 wins throughout for an allowance below .4712349702. An independent search of 96,200 final, 19,760 intermediate and 1,820 opening values agreed with the lower boundary of attainable quantity and loss pairs. Direct checks of the adjacent policies covered 264 plans and 4,752 paid rows.

**What can foresight replace?** Reinstate $K=0$ after a positive $Q$. Draw the three price tolerances $J_1,J_2,J_3$, transfers and news once. Reveal everything to the free-ticket rival except $J_1$. After a purchase dispose of any $R\le Q$ at the best reachable distance $J_2$. After a miss buy up to $B$ at distance $J_3$. A smaller successful distance only lowers proceeds. For each allowed quantity compute
$$
 Y=Q(1+i-1/4)+R(J_2-1)+K(5+J_3-1/4)+(Q-R+K)(3\xi-D)
$$
with the actual $D=2+B-\mathbf1_{R=2}$. Let $W(i,Q)$ be the minimum of $\ell(Y)$ after that initial execution result. Before seeing the first tolerance minimize $r^i W(i,n)+(1-r^i)W(0,0)$ over opening orders and average, giving $U$. If even $J_1$ is disclosed, minimize the realized loss before averaging, giving $A$. These are hypothetical bounds on opportunities.

At the preset $U=.702811303494$, $A=.667388431604$, $V=.668070387192$. The second grant can reverse the result. If the last disclosure occurs independently with probability $t$, the switch is $(U-V)/(U-A)$, about .98074816 here. With separate reaches, each fixed contingent plan has separately affine loss. The corner tests give $U-V\ge.021081072508$ and a smallest switch .463240047528 to displayed precision, both attained when all seven probabilities are at their low endpoints. Binding each of 136 alternatives before splitting into draws matched 14,688 elementary outcomes to 1,276 calculator records. The paid plan matched 108 outcomes to 16 records.

### How much short selling would reverse the Easy comparisons?

Keep the [three signed markets](metrics.md#when-is-a-short-opening-worth-more-than-the-turnover-schedule) with each dealer’s actual fees and capital. In each let $\Delta$ be the enlarged rival's excess loss over the Easy policy before the additional right below. Let $\beta$ bound the expected newly authorized short lots **executed** per visit. A passive miss uses zero allowance but still costs the submission charge. Allocate by saving in expected loss per additional expected fill. Replacing any lower ratio by a higher available one saves loss at unchanged use. A lottery at the last report used attains fractional quantities.

* **E19.** Count only the second short lot at the opening. At either negative displacement the first permitted lot already posts. The extra passive lot fills on a four-lot order with probability $r$. A two-lot IOC costs more in loss and uses at least as much allowance. Conditional on a four-lot customer, substitute the opening gain $q(d+3/8)-1/16$ for $q=1,2$ in the earlier continuation, taking $2-q$ at volume two and posting two at four or eight. The shortfall savings at distances three and two are $11829/4096$ and $31/16$ respectively. Each displacement has mass $1/4$. The tie solves $(11829/4096)\min(\beta,r/4)+(31/16)\min((\beta-r/4)^+,r/4)=48693r/16384-35/16$. The second state first becomes necessary above $r=35/36$. At $r=31/32,63/64,1$ the thresholds are $362603/1514112,2065/7936,35/124$.
* **E14.** Count only opening short fills after two sell signs. The passive fill probability there is $h=(7/8)[1-(1+\rho)/16]$. Let $P,T$ be the passive and immediate conditional exponential losses with optimal reduction on alignment. At both endpoints of $[15/16,31/32]$ the affine losses and fill rates give $(1-P)/h>.2137$ and $1-T<.1841$, by bounding numerator and denominator separately. Use a passive short with probability $4\beta/h$ on this report. The saving reaches $\Delta$ at $\beta=\Delta h/(1-P)$ before exhausting the state. At $\rho=15/16,61/64,31/32$ the thresholds are .04019684, .04979371 and .05920636.
* **E18.** On Thin follow-up permit every passive short and count only opening IOC sales. At $1/16\le r\le1/8$ replacing a passive sale by a cross saves $A_i=(39/16)(1-r)+(15/4)rp_i-(31/8+r)p_i$ after buy sweeps of 16 and 17. This decreases in news probability $p_i$, and after 18 even the immediate short loses to silence. Use the first size with $p_0=7/64$. Its mass $1/8$ exceeds the tie allowance $(65/1024-179r/512)/A_0$. At $r=1/16,3/32,1/8$ this is $341/15402,503/29710,81/7154$.

The earlier dealer wins below the stated threshold. Slightly more allowance permits a strict reversal. The checks matched 3,840 turnover, 2,592 continuation and 384 recovery settlements.

### Can a second program replace an intake on the same mandate?

[M17](metrics.md#what-is-the-disposal-schedule-worth-before-a-block-trade) accepts one block and then reduces it. On Balanced transfers allow the rival a fresh program with probability $\theta$ after selling out from positive stock. Reveal the independent permission after disposal. With inventory remaining forbid another purchase. After no opening fill preserve the late opportunity. Use free submissions, both fees of $1/8$ and both roles. For each opening and pair of sales optimize the last bid separately after denial and permission. Interpolate the resulting losses, using the same decisions up to the grant.

The 196 lines have the following lower envelope at the preset. Open at $(2,2)$ and after success offer two at distance two if $B=0$. If $B=1$ offer two at the distance below. Use the cheaper line on either side of an intersection.

| Sale distance | Loss when $\theta=0$ | Slope | Where the line minimizes |
|---|---:|---:|---|
| Two | .765965409015 | −.100775487113 | Through .501356549059 |
| One | .774534456281 | −.117867210124 | From .501356549059 through .815032675524 |
| Immediate | .792503223920 | −.139913893868 | From .815032675524 to one |

Subtract the paid loss .668070387192 from the last intercept and divide by the magnitude of the slope. Permission on more than .889352967658 of eligible visits beats H20 here. Removing execution fees too lowers the tie to .738668812367. Endpoint comparisons against every line verify each piece. Replaying both endpoints over five markets and three charge treatments gave 65,880 paid histories.

On **Frequent blocks**, fund 80 and enlarge the competing menu to both entry directions, sizes one through four, known schedule, either role and retries after a miss. Keep only one successful interim reduction. In M17's recursion include the number of interim reductions still permitted, decrementing on a fill alone. Skip positive orders if none remain. The dealer can still close all residual stock. Conditional on discount four, the rival saves .100613230 or .059231233 in exponential loss for schedules $(0,1,3)$ or $(3,2,0)$. At seven it loses .072230785 or ties respectively. Denote these three positive differences by $x,y,z$ and the probabilities of seven and the second schedule by $a,b$. M17 wins for $a(1-b)z>(1-a)((1-b)x+by)$. At $b=1/2$ the threshold for $a$ is .68876136. At $a=63/64$ M17 gives .29312570 versus .32742801. Allowing two successful interim reductions alongside resizing yields .29187692 and reverses the result. All three rules were checked on 512 outcomes each.

[M18](metrics.md#what-is-the-value-of-knowing-whether-other-dealers-will-refill) can affect a supplier by displaying an order that never fills. On Balanced transfers give a single-share rival full hindsight and no charges. With the tolerance notation above, its best gain is the largest of zero, $1+J_1+3\xi-2-B$, $J_1+J_2$ and, only at $B=1$, $5+J_3+3\xi-2-B$. These choices hold, resell or defer the only purchase. Weighting the loss on all 108 draws at all 128 corners gives a minimum excess .09333946 over H20. Conversely, on **Costly retry** fund 20 and give a buyer access to either entry date and even the supplier response to its display. Allow foresight and waive its costs. On buy nominations it can earn at most $g=\max(0,D+2z-\mathbf1_{\rm late,\ U<L(3)})$ with the earlier experiment's discount $D$, closing sign $z$ and supplier draw $U$. A late customer with a rival ahead even after a full display requires paying the extra tick to guarantee purchase. No sale nomination can be served without a short. For hurdle $H$ let $C(H)=E[\min(g,H)]$ conditional on a buy. With permission to short on an independent fraction $w$ of sell nominations the loss is $H-(1+w)C(H)/2$ by symmetry. At $H=21/4$, paid M18 has shortfall 3.15710449 versus 3.36914825 without permission. The tie occurs at $w=27793/246527$. Replays covered 384 settlements.

## Implementation checks

The event review followed each entry from a fresh account through a missed order, a fill, the last possible trade and the next boundary. A market observation is an input to a decision. The surrounding journal must authenticate it, consume its release once, keep unconfirmed quantities reserved and check the clock again before transmission. An empty tuple is a possible valid decision. It cannot tell the caller that an input was valid. A late or contradictory report needs reconciliation even when the previous order would now be undesirable.

| Policy | Implementation detail that affects the result |
|---|---|
| [H01](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#5-algorithm) | Run a watchdog even if no equity statement arrives. Carry the ending position and wealth to the next window. Reset the high and service obligation there, never on an empty IOC. |
| [H02](../hard/H02-buying-information-with-a-small-firm-quote.md#5-algorithm) | Preserve a slot for every decision. A recorded refusal to try uses `None`. Denial, expiry after admission and an absent terminal report require different handling. Only the last calls for stopping the incomplete history. |
| [H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#5-algorithm) | Supply outside depth separately from the child's own quantity. Keep both reservations through a cancellation race. Count a repeated execution ID once and freeze on disagreement. When timestamps coincide, report A1 first without making its cash available to A2. |
| [H04](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#5-algorithm) | Use the earlier rounded local centre, covered prints or silences, and settled stock. No independent mark or latent innovation is observable. An ordinary market without the appointments returns the empty action at binding. |
| [H05](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#5-algorithm) | Debit the sending wallet at dispatch and lock stock through confirmation. A first positive sale precludes a second sale. Accumulate all distinct executions of that ticket and replace exactly their sum where the customer traded. |
| [H06](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#5-algorithm) | A match at second 96 enters the balance for funding at 102 even if the report arrives at 108. A second lot matching at 102 is booked after funding. Use the actual total for later cover. |
| [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#5-algorithm) | Verify the two books before either send. At restoration the directions field is `()` and the actual holdings determine the orders. A failed second send leaves the first order exposed. |
| [H08](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#5-algorithm) | Draw one private row before exposing either ticket. Order authority must be explicit. Closing quantity comes from the net of both actual allocations, including partial ones. |
| [H09](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#5-algorithm) | Continue scoring when flat, with each label assigned to its originating stream. Authorize reductions from actual balances. After a one-lot opening and a successful first close, a residual on the next image is inconsistent. |
| [H10](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#5-algorithm) | Revalue on every independent index move even without an execution. Preserve each supplier premium until its observed reset. An expiry is a report but gives no fresh client fill in the restricted hedge comparison. |
| [H11](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#5-algorithm) | Retain the side, capacity and exact opening ticket until the final report. A two-lot passive fill excludes a small seller even if the closing mark alone would allow one. A two-lot IOC can coexist with that seller because it traded earlier. |
| [H12](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#5-algorithm) | Keep the first customer request even if the opening IOC already emptied a touch. Carry the confirmed opening quantity through the early sale or purchase. The final balance alone cannot tell whether the early ticket could have left that many shares. |
| [H13](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#5-algorithm) | Keep the prior volume, actual reduction instruction and settled unit debit separate from the next empty sample. A verified local omission leaves the entire intake exposed. A submitted immediate sale removes one. A missing acknowledgment establishes neither outcome. |
| [H14](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#5-algorithm) | Check every released receipt against the actual order and physical probabilities. Even a correct stock and token total can imply a missed purchase that was certain to execute. Reserve D only for a fee election on a customer order. |
| [H15](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#5-algorithm) | Test both holdings and remaining authority before reading the sale tables. Check the actual initial allowance and both sellers' fills. The second turnover pair stays on the last statement, where the outside buyer takes all remaining stock without using program authority. |
| [H16](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#5-algorithm) | Before pricing B require a confirmed A purchase on the corresponding date. Reconcile the stocks, reconstruct prior requests and test each receipt against the physical support. An early A sale and B purchase are committed together. Independently restore each deficit or excess that remains. |
| [H17](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#5-algorithm) | Bind only possible opening counts and second directions. The first relative side is always +1. After the second decision subtract actual variation before looking up the closing balance. Require the correct dated schedule and an exact reduce-only order for each nonzero residual. |
| [H18](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#5-algorithm) | Validate one opening pair against the same seller and split charge. Reconcile both local accounts against the original submissions. Each immediate purchase removes a share before routing. Sell each positive balance where it was acquired. Leave an empty book alone. |
| [H19](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#5-algorithm) | Check the appointment against the physical distribution. After a confirmed early purchase skip the late order. A seller can post after planned silence or a bid that expired unfilled. Require a live appointment and confirmed debit before taking. Reconcile priority and sell exactly the stock purchased. |
| [H20](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#5-algorithm) | Exclude the parent’s trades in both roles. Count completed sales to the independent buyer and the pair of separate transfers once each. Freeze the total at the last fixing. Check the new quantity against residual stock, allow a negative signed debit and sell the confirmed holding at close. |

### Replaying prepared decisions

For H01 through H07 prepare on the authorized service and pass only `(state, env, mode)` to the resulting callable. A change of clip, estimate or other setting requires preparation again. The [shared binder](profile.py) keeps the offline settings read-only and prevents an extra keyword from replacing the size while reusing the old decision table. The separate evaluation of H01 flow and price shocks keeps the tickets fixed on the altered physical law. Changing the tariff or authorized clip recomputes the legal policy.

On the three active markets, three modes and both size limits for each policy, the 126 ordinary plans matched the individual drafts. Replaying 30,677 decision inputs gave the same actions, including 20,336 nonempty results. Supplying another market or mode withheld the order. All 630 attempted keyword overrides failed and the mappings rejected writes. The nine H01 flow calculations and nine full fee and movement grids also reproduced the draft results.

H02 also takes a snapshot of forecast inputs during preparation. With Selective demand maker, increasing the caller's stored news estimate from 3 to 4.5 used to let a second binding of the same plan switch the response to a denied probe from a one-lot post to withdrawal. Editing the input list no longer changes either the reported forecast or the decision. A deliberate change still takes effect on a fresh solve.

H08 and H09 previously permitted dispatch if the caller omitted the clearance field. They also allowed a conflicting size or forecast to accompany a prepared plan. Require explicit clearance and reject either conflict. For each policy, check three markets, three modes, two caps and seven sets of estimates. The original and revised orders agreed on all 2,326 legal H08 inputs and 101,808 legal H09 inputs. Of these, 1,822 and 88,704 produced orders. The same tests with clearance omitted, the opposite cap or a conflicting forecast produced no orders after repair. Separately, 2,016 inconsistent second reductions on one-lot H09 plans now give no order. These counts describe inputs to the reference functions, including repeated states. They do not measure market frequencies or guarantee an external dispatcher's authentication.

### Which of the two queues can have a live order?

[H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#5-algorithm) solves for both quantities and every admissible pair of first orders. Using the entire solution as a dispatch table allowed a report from an order that the dealer had considered and declined. On Busy second queue mixed, the elected pair posts two on A1 and none on A2. Consider the following report for a purchase of two, with holdings $(4,2)$ and no disposal yet. List each queue as (ahead, own, behind).

| Report | Earlier response | Reason to withhold |
|---|---|---|
| Review at 108 s, A1 $(2,0,0)$, A2 $(2,1,1)$ | Cancel on A2 | No A2 child could have been sent. |
| Last allocation at 156 s with the same queues | Sell one immediately on A1 | The same inconsistency leaves the actual free quantity unknown. |

**Build the live index.** Begin with the confirmed target and the fresh queues at the first release. For each indexed pair read the selected orders. Enumerate subsets actually sent, keeping any older child until a fill, cancellation or expiry removes it. Use [the two physical FIFO transitions](environment.md#sequence-of-appointments) for that subset and include every successor of positive mass. Stop after indexing the last allocation. A missed cancellation is a zero instruction at the review. The race still occurs.

Inductively, every legitimate report after an elected instruction or confirmed local omission has a predecessor in this list. Conversely each inserted report has a witness consisting of a prior history, a subset of sends and two possible queue outcomes. This gives necessary and sufficient membership for **some** such history. The journal still has to match the actual tickets. The physical transition and the forecast used in the solver have identical support because the two reach probabilities are strictly between zero and one, with all other queue probabilities fixed. Every subset is an admissible action in the original solve, so every indexed state has a computed continuation. The index references existing choices. Each state adds at most four subset checks, with at most one lookup during dispatch. At restoration a verified account can require a trade even outside the forecast. Apply the [separate funding and recovery conditions](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#10-limits-and-failure-modes).

**Verification.** Across three markets, three modes, both caps and all 27 combinations of the three estimates, independently take the union of possible outcomes for each book with and without its own order, then pair the two sets. All 486 indices agreed. The largest held 37 references to a solution with at most 113 states. With both signs, 21,944 admissible reports preserved all 8,590 nonempty decisions. Of 16,846 other reports at the elected size, the earlier policy would act on 2,588 at review and 1,324 at the last allocation. All now withhold. The 126 policies at truth and the six separate changes gave identical payments and events on 15,296 histories. The 25,806 funded restoration tests included all integer marks from 84 through 116.

The [queue constructor](profile.py) also converts validated integer counts to Python integers before any addition. A signed and an unsigned 64-bit count can otherwise sum to a floating-point depth, while a strict Python type test could discard a valid close. Replaying 92 Busy taker statements with 243 combinations of integer types each preserved all 22,356 decisions, including the [one-lot restoration](#when-is-the-last-queue-report-too-late).

### Can the two customers have produced these holdings together?

On [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#5-algorithm) the two books have separate collateral but the choice on one depends on the other trade. On Reliable immediate depth, suppose the first two marks move from 8192 to 8200. Each eight-tick rise requires a customer direction of $+1$ and positive news. At the ordinary estimates the one-lot maker's code pair is $(2,0)$. It can buy one P1 contract and cannot buy B1. A statement giving $(0,3)$ at the next two sell invitations formerly authorized sales at 8218 and 8215. Each inventory and mark pair passed the isolated book test. There was no common history of the chosen tickets.

**Joint test.** Start with both marks at par and holdings $(0,2)$. For each possible statement, take each new direction pair and read the two selected codes. Use the [physical allocation and news law](environment.md#customers-in-two-correlated-assets). Carry the marks on both books even if neither order fills. Insert the new pair of marks and holdings once, however many histories produce it. After two such steps use the last set to authorize a restoration only with the reports and account clearance in §5. An action conditional on an unattained inventory may enter the Bellman comparison but cannot validate that inventory.

Every inserted statement has a predecessor, the selected pair and a possible joint outcome. Conversely every actual transition is included, by induction from par. This works even when two sign histories give identical marks. Rebuild the sets using the physical inputs when testing a frozen policy on a changed market. The reported outcome can be consistent with more than one sequence of sends. Check the actual journal and retain the stop after a late decision in all cases.

For the three markets, both sizes, three modes and all 27 combinations of estimates, a separate calculation took each issued ticket and paired its possible local receipts with those of the other book. Across 486 policies, all 343,622 distinct reports counted within policy preserved their 458,881 instructions. The former per-book test allowed 25,360 further second appointments and 41,688 closing reports. Of these, 19,984 and 41,688 respectively would have issued orders. They now all withhold. This test concerns inconsistent reports. The [second-run deadline miss](#what-did-the-late-two-customer-decision-cost) was on a supported report.

**Forecast types.** A cached plan for markout one used to accept the Boolean true. At par on Reliable immediate depth with directions $(+1,-1)$ this changed no orders into a P1 purchase at 8174 and a B1 sale at 8207, simply because an earlier customer used a numerical forecast. Test the type before consulting the plan. Across the 486 policies above, both the selected actions and the reachable reports were unchanged, as were all 1,944 opening decisions. With the markout replaced by true, the revised code refused all 162 admissions and withheld on all 648 opening calls. The previous code issued 1,028 tickets on 581 of these calls after storing a valid plan.

### When does the second H07 customer cease to pay for the risk?

Take the one-lot maker on Overlapping risks with physical inputs except for the forecast news variance $u=\widehat v^2$ in $[72,73]$. At 72 s both marks are 8196 and holdings are $(0,2)$. A customer will buy A while another sells B. The [maker problem](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#4-policy) has nine possible pairs. Two compete for first place. Both offer A at 8202 with net floor 8201.875. Code pair $(1,2)$ also bids 8189 for B with cap 8189.125. Pair $(1,0)$ omits that purchase.

The A sale fills with probability $11/16$. For every B purchase the dealer earns seven ticks, loses two to response and spends three eighths on both executions and the closing message. The bid costs another eighth even on a miss. Buying one raises squared B inventory by five. When A sells too the short offsets $2\rho$ of that increase. The advantage of both orders is
$$
 D(u)=\frac{99}{256}\left[\frac{37}{8}-
 \frac{u}{64}\left(5-2\cdot\frac78\cdot\frac{11}{16}\right)\right]-\frac18
 =\frac{3407}{2048}-\frac{24057u}{1048576}.
$$
Buy B exactly when $u<1744384/24057$. At equality the smaller B code wins.

To check the other seven choices, for each code pair $(i,j)$ draw independent hits $I,J$ with probabilities selected from $(0,11/16,99/256)$. Assign gain
$$
 I(21/8+i)+J(21/8+j)-(\mathbf1_{i>0}+\mathbf1_{j>0})/8
$$
and deduct $u[I^2+(2+J)^2-7I(2+J)/4]/64$. At $u=72,73$ the smaller of the two competing values beats the best of the other seven by $4665/8192$ and $628111/1048576$ respectively. Each pairwise difference is affine, so the inequalities hold throughout.

This report occurs with probability $15/512$. The first directions must be $(+1,+1)$ and both news signs positive. The second directions are $(-1,+1)$. To check the first decision, apply the same four hit weights to each opening pair, then optimize after the next directions are known. Each continuation is nonincreasing in $u$ since every fixed policy pays a nonnegative variance charge. For the first directions above, silence at 73 scores $-20069137/4194304$ before the endowed stock adjustment. Every competing opening at 72 scores at most $-424545453/67108864$. Silence therefore wins throughout. The report probability follows as $(1/4)(15/32)(1/4)$.

**Why an earlier forecast matters to an implementation.** The published decimal of a binary32 input can be 8.515307. Widening its bits to binary64 and printing anew gives 8.515307426452637. These values can compare equal as machine inputs, yet their printed decimals put $D$ on different sides of zero. Reusing a table by machine equality could buy one share in error or remove a valid bid. The same decision is delicate at the exact decimal 8.515307060676956. Replacing the rational correlation $7/8$ by .875 in a copied market could introduce floating arithmetic and suppress that bid. Normalize both forecasts and physical covariance inputs before storing a plan. Require positive whole-tick physical movements on every replacement, including when a prior authorized market has equal numerical values.

On the actual market, sending both instead of just A raises expected cash by $3407/2048$ and raises the score by $D(36)=219583/262144$. With correct information the nearer B bid is even better here.

### Can the closing report recover both cash balances?

The [H07 support test](#can-the-two-customers-have-produced-these-holdings-together) can reject an impossible statement, but several legitimate histories can require identical closing orders. At 132 s the dated touches are determined by the two marks. Suppose a dealer remembers only that report, knows the chosen policy and starts from the prescribed balances at par. Can the dealer recover the two wallets after timely restoration?

Use $x,X$ for the first and final pairs of displacements, $u,w$ for the signed customer fills at the two dates and $b=(0,2)$ for starting holdings. The report gives $R=(X,b+u+w)$. For book $i$, let $L_i$ be the total customer concession including price improvements, less customer execution fees and the cost of all customer orders actually submitted on that book. Charge no message on silence. The [visit ledger](metrics.md#what-if-both-dispatches-stop-at-one-appointment) gives the spendable gain after restoration as
$$
Y_i=L_i+u_i x_i+(u_i+w_i)(X_i-x_i)
 -(f+\chi)|u_i+w_i|-c\,\mathbf1_{u_i+w_i\ne0}.
$$
Each signed fill bears subsequent moves. Deduct the fee on every unit restored and one message for a nonempty close. The two original B shares remain at B1 and contribute no spendable cash. They add $2X_B$ to marked gain measured from par. In the [four histories requiring two restorations](#when-does-the-last-h07-release-need-both-orders), the two cash gains are $33.375-8i$ and $-9.625+12j$ for the earlier or later fill dates $i,j$. The B wallet can gain or lose money at exactly the same delivered marks and quantities.

**Best possible reconstruction.** For each report $r$ group all compatible paths by the pair $y=(Y_A,Y_B)$. Let $p_{ry}$ be their joint mass. A guess can recover at most $\max_y p_{ry}$ on that report, attained by choosing any most likely pair. Mixing guesses only averages these success probabilities. Thus the minimum probability of an error in either balance is
$$
1-\sum_r\max_y p_{ry}.
$$
For the loss column replace the pair by the bit $\mathbf1_{Y_A+Y_B<0}$ and optimize the guess anew. The two final columns still target both balances and grant the indicated extra information separately. The total cash column grants the exact aggregate trading gain, including all charges. The table uses one-lot enrollment and ordinary estimates.

| Market and policy | More than one possible pair | Error with report alone | Error on loss bit | Error with first holdings too | Error with total cash too |
|---|---:|---:|---:|---:|---:|
| Overlapping risks maker | 0.925240 | 0.588214 | 0.160333 | 0.251388 | 0.077062 |
| Overlapping risks taker | 0.864318 | 0.394987 | 0.146850 | 0.235098 | 0.075283 |
| Overlapping risks mixed | 0.919753 | 0.537888 | 0.129195 | 0.249924 | 0.087815 |
| Reliable immediate depth maker | 0.947353 | 0.620539 | 0.052419 | 0.263114 | 0.051900 |
| Reliable immediate depth taker | 0.910989 | 0.543679 | 0.012661 | 0.263481 | 0.102678 |
| Reliable immediate depth mixed | 0.942899 | 0.567661 | 0.016873 | 0.268972 | 0.080655 |
| Patient spot customers maker | 0.947039 | 0.604887 | 0.129267 | 0.257537 | 0.033727 |
| Patient spot customers taker | 0.919509 | 0.538170 | 0.052471 | 0.281727 | 0.040390 |
| Patient spot customers mixed | 0.938786 | 0.606542 | 0.045987 | 0.310845 | 0.064184 |

**Which receipts resolve it?** Add the first marks and first holdings together. Each single displacement is one of $\pm(v+a),\pm(v-a)$. When $v,a>0$ and $v\ne a$ the four values are distinct. Thus $x$ and $X-x$ identify both direction pairs. The first holdings identify $u$, the final holdings determine $w$, and the plan gives both code pairs, including the orders sent but missed. This recovers the exact two balances under timely operation. It does not authenticate sends or permit deletion of the actual order journal.

For both sizes and all seven input sets, the separate calculation matched the [calculator](profile.py) on 351,776 histories in 126 plans after grouping by directions, actions, holdings, B displacement and total trading gain. There were 64,980 closing reports counted within plans. The two first marks and holdings resolved every case. Even with exact aggregate gain, the minimum error on the two balances ranged from .016358 to .120105 over these plans.

**A zero move can conceal a charge.** Keep Overlapping risks except set $v=a=2$ and reoptimize the two-lot maker. On two buy invitations post both bids at 8186. Only P1 fills. Suppose all signs equal the respective customer directions, so neither mark moves on either date. At the next date P1 cannot buy more. With two buy invitations send only the B1 bid. With a P1 sell invitation instead, also offer two contracts at 8198. Let every second order miss. The histories have positive masses $61875/67108864$ and $20625/1073741824$, including the directions, both news pairs and all fills. Both histories give holdings $(2,2)$ after each date and require the same P1 sale at 8192. The unsuccessful P1 offer alone changes its spendable gain from 11.25 to 11.125. Retaining both direction pairs or the actual code pairs in addition to the two intermediate marks and holdings restores the missing information.

### Which closing statements could follow the first dealer's trade?

The [H11 dispatcher](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#5-algorithm) originally relied on the journal's clearance flag for consistency across releases. The revised dispatcher also tests the confirmed position and index jointly against the submitted opening. With $h$ lots ahead at contact the only passive fill is $\min(n,(1+2B-h)^+)$. The first price level allows only $h=0$. At any deeper level $h$ ranges from zero through the announced competing capacity, since a better order can have either size up to that capacity. A failed contact gives zero. An early immediate ticket can fill only zero or its whole size. Retain the physical mark revisions compatible with the same $B$ in each case. This test allows **every** legal reply. Imposing a predicted response could withhold a required close after a different rival order.

For each of 126 plans over three markets, three modes, both size caps and seven forecasts including truth, check both nomination signs, both competing capacities, every signed position within the clip and all four mark revisions. Among the 8,064 reports, 4,020 can occur with some legal opposing order. Of these, 3,856 occur with the maximizing opponent. The wider set gives 2,004 required reductions and 2,016 flat statements. All were preserved. Of 4,044 impossible receipts passed with a deliberately false clearance, 1,020 had the right sign and 700 also fitted the ticket size. The revised check withheld all 4,044. At $u=0$ or $u=1$ the excluded capacity now fails at both releases. An empty result after a failed check still requires reconciliation.

A second calculation formed the conditional fill sets from priority and remaining customer size. It used all 486 joint forecast and size choices, 192 plans at zero or certain event probabilities and 18 plans at extreme moves or reach. It checked another 385 imposed tickets on those boundary markets. The dispatcher rejected all 238,378 invalid inputs including 1,088 openings and 9,792 closings for excluded capacities. For the optimized plans an independent settlement ledger reproduced 57,616 weighted paths. These are checks of finite cases, without a frequency interpretation.

To check the [competition calendar](environment.md#a-second-dealer-responds-to-the-first-firm-quote), send both opening orders through the matcher at seconds 24 and 48. Sort the two dealers and outside lots by price and time for the sweep at 54. Execute immediate reductions at 84 and cross a separate four-lot order against resting reductions at 90. For every allowable first ticket on the three presets, pair it with every rival reply, both directions and both capacity reports. Over 120,960 histories including repeated events under different menus, 17,280 had tied passive opening prices and 120 needed all four closing lots. Both accounts finished flat on every history. This test also checked expiry at the stated second and one second later.

### Which fills can precede a queue reduction?

An authorized opening can produce more than one fill count. A statement must also agree with the first request and the next book. For example, in Opposite depth mixed, filling two posted shares behind one and exhausting the other three shares would require six removals in five slots. In contrast, two removals from the dealer's side and then three opposite leave exactly **one** share filled. The probability of one share with the displacement $U=+1$, conditional on an active opening at depth three, is $17294403/1073741824$. Removing all positive displacements would suppress real business.

For each opening store the possible triples of first direction, displacement and positive fill count, using the physical probabilities. For each early order store all possible executed amounts. With the confirmed opening count $y$ retained, the purported residual $R$ is compatible exactly when the opening report is possible, $0<R\le y$ and the selected early order can execute $y-R$. Necessity follows from the balance. For sufficiency, concatenate a qualifying opening path with that early quantity. The early customer is conditionally independent of the opening history given the ticket. Either news sign is then possible. Check the actual mark, clock, direction, depth, order status and touch separately. Compatibility proves existence of a path. The account still has to authenticate the actual reports and suppress duplicates.

The independent [FIFO list calculation](metrics.md#checking-a-tagged-order-against-both-queues) used 4,608 ordered proposal strings, including dormant proposals. Across 486 plans with joint forecast changes, 1,458 at endpoint and interior probabilities and 18 other extremes, the calculator returned 125,116 payment rows. All 41,970 legal decisions agreed with the earlier policy, including 34,474 orders. No order passed on 625,110 unreachable probes or 545,610 mutations of fields, authority, dates or reservations.

A further 11,052 cases forced legal tickets whether or not the optimizer would choose them. All 91,088 valid calls retained their answers, including 81,848 orders. No order passed on 947,992 other calls. These included 3,240 unavailable depths, 109,344 impossible positive openings, 499,648 impossible positive residuals and 335,760 zero deviations. A zero deviation can be real and requires no trade. Among the invalid residuals, 62,272 followed a possible intake. The previous checks would have authorized orders on 501,916 of the impossible reports. These counts include repeated conditions. The forced actions test execution on one visit and carry no claim of profitability.

### Can a residual be closed after a missed reduction?

A final position inside the limit can be impossible. On Early buyer taker the first ticket is for one contract and the immediate reduction, if issued, removes one with certainty. A new short or long at settlement cannot be a normal residual. The earlier implementation would close either one or two lots on a statement with the right mark and book. Conversely, if the early instruction is confirmed never to have left, a filled opening **requires** a final close for one lot. Suppressing every unexpected final balance would lose that exit.

On a secured [H13 statement](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#5-algorithm), a positive balance in the nominated direction establishes an all-or-none fill. Reconstruct the original order from the earlier volume and the plan. Subtract the residual from its filled size to infer the early execution. Reject an impossible count for the **sent** order, a volume of zero prior probability, an unreachable fill or a unit debit inconsistent with those two trades. The order record distinguishes a verified local omission from a post that missed. Both can leave the same funding debit, but only one incurs the message. The account must independently verify actual submission and settlement.

An independent signed ledger used integer quotient and remainder for rounding. It matched 20,444 ordinary settlements and 19,488 with the second send suppressed across 2,430 plans. These include 486 settings with simultaneous forecast changes and 1,944 combinations of boundary and interior inputs. All 37,316 ordinary callbacks and 36,360 in the second experiment preserved the earlier decisions, with the chosen early order suppressed only after checking it. There were 4,444 additional closing calls, 1,660 after omitted posts and 2,784 after omitted immediate orders. Another 41,760 reports checked later absolute dates. All 1,123,604 invalid probes were silent. These included 223,784 impossible terminal combinations, even allowing a properly rounded bill on a fabricated execution.

A second check fixed a permissible long-side mark and crossed both positive residuals, all three earlier order codes and **every** integer unit debit from $-96$ to $96$ in 32nds. For the 583 combinations of prior volume, prices, selected tickets, clip, role and physical support, the independent execution test allowed 279 calls and rejected 674,835. In no case could two different debits pass for the same remaining fields.

### How should a dealer price the chance of losing the second release?

Consider only one visit with a guaranteed last appointment. Let $p$ be the independent probability the second instruction cannot be sent locally. As in the [missed reduction calculation](metrics.md#what-if-the-early-reduction-is-missed), no fee or trade arises from an omitted instruction. A submitted passive miss still costs its fee. At a live second release the optimal action is unchanged because the dealer then knows it can send. For each opening $k$, let $V_k$ be its normal score with that continuation and $W_k$ its score when the order is withheld and the full opening goes through settlement. Before choosing the opening maximize
$$
(1-p)V_k+pW_k.
$$
Price both outcomes at the actual quantities and funding rate. Comparing the lines at the ends of each winning segment suffices for every intermediate probability. The shared calculation settled 1,348 outcomes for the 90 conditional choices including silence. Thin sample and Wide concession keep their opening tickets throughout. Early buyer changes as follows. The number after each price is the quantity. Use the first tied choice in H13's original order, with silence first.

| Mode | Earlier lots | Optimal opening as $p$ rises from zero to one | Switch probabilities in order |
|---|---:|---|---|
| Maker | 1 | Near 2 → far 2 | $1111/1521$ |
| Maker | 8 | Near 1 → far 1 → silent | $67/156,\ 619/700$ |
| Taker | 1 | Take 1 → silent | $83/168$ |
| Taker | 8 | Take 1 → silent | $83/231$ |
| Mixed | 1 | Take 2 → near 2 → far 2 | $5/33,\ 4147/4967$ |
| Mixed | 8 | Near 2 → near 1 → far 1 → silent | $8/29,\ 619/975,\ 4051/4375$ |

For example, taking one in taker gives $(83-168p)/64$ after one earlier lot and $(83-231p)/64$ after eight. Taking two gives $(166-567p)/128$ and $(27-434p)/64$ respectively. The first tie at $p=0$ therefore breaks strictly in favour of one as soon as $p>0$. With the original equal probabilities of the two reports, the best score is the sum of the positive parts of the two one-lot lines divided by two. At $p=1/2$ even the better report warrants silence. The original fixed order still earns positive **cash** at that point. This distinction is the cost of exposure through news, which the one-visit score charges explicitly. A missing confirmation or a failed final appointment cannot be priced by this experiment.

### Can both balances agree with an impossible trade?

Yes. On [H14's five dates](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#5-algorithm) use Scarce refill mixed with survival set to one. The immediate first purchase must execute. A statement reporting a miss, no shares and two D balances perfectly but contradicts the submitted order. Similarly a midpoint of five has zero probability when $u=1$, and a missed conversion post has zero probability when $b=1$. The second immediate purchase cannot miss at unit survival either. Each of these four reports prompts a real order under the interior law. The earlier implementation checked size and balances without asking whether the history could occur.

The matcher and dispatcher now use the same physical customer fill probabilities. Only released observations are tested. An unsettled order cannot be treated as a miss. The order reader requires priority to be integer zero. A separate ledger reconstructed each seller from the four masses $1-x,x(1-h),xh(1-r),xhr$, charged every sent ticket and bought back only missing D. It found the following results.

| Experiment | Plans | Paid histories | Valid calls | Orders | Impossible histories rejected | Orders the old check would have sent on those histories |
|---|---:|---:|---:|---:|---:|---:|
| Optimized | 2,430 | 16,930 | 46,850 | 24,313 | 349,240 | 9,262 |
| Forced legal actions | 26,325 | 140,696 | 404,333 | 217,232 | 2,725,588 | 483,580 |

The first test included simultaneous forecast changes, both clips, all modes and boundary cases. It also rejected 93,700 wrong D counts and 187,400 wrong stock balances. All 93,700 later-date statements preserved order terms and relative expiry. All 364,695 altered instructions failed, including 218,817 priority mutations. The second test crossed zero, one half and one for survival, near contact, cheap midpoint and passive conversion reach. Each of these 81 settings used seven opening choices keeping both D and six spending D with three conversion roles apiece. Varying the second bid over 13 choices, cycling through the feasible subset at smaller balances, gives $81(7+6\cdot3)13$ plans. The counts include repeated observations under different plans. No authorized trade changed. Ledger agreement cannot authenticate an order identifier or prove which of two possible histories occurred.

### Which two-book statements can authorize a sale?

For [H15](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#5-algorithm), first reconcile each stock as purchases less the two executed sales. Reconcile the remaining allowance separately. A purchase does not debit this allowance. A second sale consumes just as much as an early sale, while the final disposal is exempt.

These identities alone admitted impossible reports. On Expensive residue mixed, a report of two permissions instead of one can change the A order from posting to taking. At $p=0$ a report of two is impossible. At $b=2$ with seller survival one, a report of zero A and one B wrongly omits the certain immediate A purchase. With $u=1$, purchases $(2,1)$ and an early sale of one A, reported turnover $(1,4)$ would redirect the remaining unit to B even though only A can qualify. In each case the same statement leads to a real order in the interior market. The dispatcher now checks the initial probability, both fill probabilities and the applicable turnover law. It uses the same whole-fill rule as H14, with a fresh seller for each book. At the last date the signed records must still identify the original turnover pair, since an arithmetically possible substitution could imply a different second sale.

An independent check used withdrawal, survival only at the ask, acceptance one tick lower and acceptance two ticks lower. It crossed zero, one half and one for each of survival, near reach, A eligibility and the chance of two permissions. The three schedules, three modes, two clips and two assignment rules gave 2,916 plans. For each appointment, vary the allowance, both purchases and the released turnover, completing the remaining fields from the proposed plan. Classify each invalid report by the first of the following failures.

| First failure | Reports tested | Earlier authorized pairs, including skips | Earlier pairs with an order | Now authorized |
|---|---:|---:|---:|---:|
| Allowance | 65,124 | 22,334 | 5,628 | 0 |
| One or both purchases | 90,820 | 5,240 | 528 | 0 |
| Later turnover | 9,448 | 9,448 | 2,384 | 0 |

The 29,980 valid reports retained their decisions, including 8,344 pairs with at least one order. The two cash ledgers reconciled 37,968 settlements. The order reader rejected 14,802 false, floating-zero and absent priority fields. A separate replay of 7,130 scheduled reports at the original dates and one hour later rejected 92,690 altered statements, 21,063 changed instructions and 36 attempts to sell the same last permission twice.

### How would the opening change if the second sale became unavailable?

Keep the terms of Expensive residue mixed and give the desk advance notice of an independent probability $d$ of losing the entire second program window. The desk learns the outcome only after its first sales. This test concerns a verified absence of authorization **before sending**. No order or message charge arises on the withheld date. The marks still move and both outside buyers remain committed. This differs from being unable to confirm an order already sent, which requires locking the affected balances.

In [H15's first sale problem](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#4-policy), replace the two expected second-sale terms by
$$
(1-d)[uT(j,s,A)+(1-u)T(j,s,B)]+dD(s).
$$
The exposure through news is unchanged given the chosen first sale. For each purchase pair intersect the resulting lines for all first sales. On each winning interval maximize the 49 opening lines. Both outcomes of the second window were separately settled for each opening on every such interval, with the same first allocation. This second experiment also priced 686 plans and 18,928 paid histories.

With one permission both bids remain far posts, two A and one B. After both fill, waiting costs $(303+111d)/16$ and selling one A costs $157/8$. The switch to selling occurs just above $11/111$. With two permissions and those same purchases, selling only one A costs $101/8+7d$ and selling one of each costs $29/2$. The latter wins above $15/56$. The opening itself changes earlier. Write $d_1=4404985/28137849$, $d_2=4667015/5730951$, $d_3=3311485/3629949$.

| Range with two permissions | Opening pair | First sale if both trade | Optimal score conditional on two permissions |
|---|---|---|---:|
| $0\le d\le d_1$ | Take two A, post far for one B | One A | $(5919693-2434656d)/524288$ |
| $d_1<d<d_2$ | Post far for two of each | One of each | $(726885809-114671025d)/67108864$ |
| $d_2\le d\le d_3$ | Take two A, post far for one B | One of each | $(677946-72807d)/65536$ |
| $d_3<d\le1$ | Post far for two A and one B | One of each | $(671036309-49144725d)/67108864$ |

At all three ties taking A comes first in the opening order. Taking A reappears because the desk can now sell both names early after both bids trade. In the first and third ranges the same opening pair leads to different holdings through news. A single price adjustment proportional to the chance of losing the window would miss the return to the immediate bid.

### Which executions can leave a pair open?

With H16 on [Costly deadline](environment.md#two-spot-books-with-a-stationary-price-difference), start at the negative level, acquire two A, sell two B and observe zero at the next report. The maker and mixed policies try to reverse one unit of each. A single full-size success would leave two unmatched shares through final news. The best sizes depend on whether the two customers tend to arrive together.

For a conditional stress keep both fill probabilities at $u=1/2$ and vary the probability $t$ of two successes between zero and $1/2$. The other three probabilities are $u-t,u-t,t$ for the single fills and double miss. At fixed requests $y,j$, paid mean is unchanged. Each leg has the same marginal probability of avoiding its last ticket. The remaining signed difference has second moment $u(y^2+j^2)-2tyj$. Relative to waiting, saved execution costs, saved final messages, new messages and residual common risk give
$$
 y+j+\frac{\mathbf1_{y=2}+\mathbf1_{j=2}}{16}
 -\frac{\mathbf1_{y>0}+\mathbf1_{j>0}}8
 -\frac{25}{16}\left[\frac{y^2+j^2}2-2tyj\right].
$$
One per side gives $3/16+25t/8$, two per side $-19/8+25t/2$. They cross at $41/150$ where both earn $25/24$ more than waiting. All seven alternatives are lower there and at the outer endpoints. Each difference is affine on each side, proving optimality of one through the tie and two above it. At independence the gains are $31/32$ and $3/4$. With perfectly common fills, insisting on one sacrifices $17/8$ in the conditional objective.

The calculator replay used 150 paid branches per mode across the nine requests. For positive requests on both books multiply the independent weights by $4t$ for matched results and $4(u-t)$ for the other results. For a silent leg keep the original weights. At zero, independence, the switch and $1/2$ each request retained the same paid mean and every conditional objective agreed. The original conditioning events have masses $307546875/8589934592$ for maker and $455625/8388608$ for mixed. These are conditional failure tests. Changing the joint law throughout the visit would also require pricing entry again.

**Dispatch.** Before the repair 14,382 of 21,573 malformed priorities passed. The matcher now insists on integer zero, including on a later repurchase. All mutations of the 2,397 tickets were rejected. Opening and early reversal receipts now use the same physical fill support as the matcher. Testing the support at zero, interior and unit availability and contact gave 162 agreements. Replaying both size limits and all forecast settings gave the same actions on 22,803 calls. The [earlier statement tests](metrics.md#checking-the-spread-dispatcher) reproduced 137,484 rejected reports, 59,283 malformed orders, 18,684 impossible reversal histories and 5,436 omitted restorations. These checks still require an authenticated record of which valid path actually occurred.

### Which margin reports are reachable?

A possible wallet, position and book can still arrive with an impossible opening count or customer direction. If the high start has probability zero, no later report can validly identify ten as the opening count. If the next customer is certain to repeat the first side, a report of the opposite second side is inconsistent even on a first miss. The placeholder at the first appointment is always $+1$. The later sign is a distinct observation. For the final lookup first subtract $8s(M-P)$ from the marked balance in eighths. The relevant margin timestamp remains 1560 seconds from the hour's start.

The original solver priced both counts and both directions even when their probability was zero. It also admitted those conditional choices to the live tables. To test the distinction, use each forecast, cap, market and mode under both endpoints and the interior values for $u,p$. Keep the selected opening fixed and exercise both directions on that instruction, then compare with the exact paid support. Across 1,134 plans there were 42,880 real reports and 49,244 impossible ones. The earlier dispatcher proposed 822 opening orders, 7,678 second orders and 24,156 closing orders on the latter. The [revised dispatcher](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#5-algorithm) uses the same supported counts and directions as the matcher at preparation. It withheld every one of those orders and preserved all 29,660 proposals on real reports. An inconsistent statement requires reconciliation. Withholding does not establish that a position is flat.

An additional comparison confirmed identical decisions on 115,416 timing inputs and 9,336 reachable reports on the original schedules. All 121,368 altered reports were withheld. The matcher rejected 37,932 altered orders and 4,448 missing mandatory closes. Authentication and deduplication still belong to the account adapter. A statement drawn from a different genuine history cannot be excluded solely because the current policy did not expect that account to receive it.

### Which routed reports are reachable?

At $u=0$ only toll zero can arrive. At $u=1$ the seller must face two. The old H18 dispatcher bound both choices even when one was impossible. The matcher and dispatch preparation now use the same list of charges with positive physical probability. The conditional scores at both tolls remain available for pricing. Before acting, check the charge and journal against both venue statements. Two feasible records from different hours could still look consistent to the stateless handler.

For each schedule, mode, size limit and $u=0,1/2,1$, use seven single-input forecasts including truth at the normal customer parameters. Also try all 16 endpoint assignments of activity, survival, cap orientation probability and contact at the true forecast. Enumerate both survival draws, both cap orientations and all retention values, maximizing the seller's net proceeds over every feasible integer allocation. Reconstruct opening debits on both books and the marks for both news signs. The 1,242 plans gave 8,576 supported reports and 4,288 with impossible charges. Before correction the latter generated 763 opening orders and 2,152 sale instructions. All are now withheld, with identical instructions on the supported reports, including 5,830 live orders. The [damaged report tests](metrics.md#checking-the-routed-orders) also passed on 34,328 altered views, 13,937 altered orders and 1,516 omitted sales.

For a [confirmed omission before sending to B](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#how-reliable-must-the-second-submission-be), independently price all 36 intended pairs, including every surviving A order alone. Use both endpoints of $x,u$ with $p=5/8,101/149,7/8$ and add the original center. At each setting price the missed and successful paths before optimizing the two menus. The 936 conditional scores from 6,962 paid histories confirmed the exact gain at 112 parameter settings, including equality and offsets of $10^{-6}$ around the switches. The stress assumes immediate knowledge of the confirmed omission for reconciliation. An unacknowledged order still requires its full reservation.

### Which seller appointments can authorize an order?

A possible announcement of $H=0$ can justify a firm opening bid. A probability-zero **announcement** cannot authorize even that bid. H19 previously supplied live keys for both levels regardless of the prior $u$. The matcher and dispatcher now retain only reports of positive prior mass. Both conditional tables remain available for pricing. Once the seller crosses there is no eligible continuation. For an attempted purchase of $k$ later lots, admit a miss only for $s<1$ and a fill only for $s>0$. A valid key alone cannot authenticate a notice or prove it belongs to the active hour. The [receiver](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#5-algorithm) must verify sequencing and actual submissions.

Test the three markets in all modes at both size caps and $u=0,1/2,1$. For each use the truth and each single forecast change. Also use all 16 endpoint settings of attendance, type, delay cost probability and priority, then the additional access pairs $(0,1),(1/5,2/3),(1/4,3/8)$ with the normal forecast. Enumerate customer choices, both signs of news and debits. The 1,404 plans produced 12,534 possible statements and 6,267 with impossible reports. All 5,140 valid orders were preserved. Previously 360 opening, 226 IOC and 1,984 sale instructions could follow impossible reports. The corrected dispatcher issued none on those statements.

For the [complete access table](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#when-does-a-change-in-access-change-the-optimal-order), split $[0,1]$ at the customer thresholds. Check zero separately. On each of 14 intervals use the midpoint and included right endpoint to form each affine loss. Intersect every pair of lines and split at the interior crossings on the lower envelope. Check each proposed optimum against all lines at both ends of its piece, using the right limit at an excluded left end. The 2,688 inequalities passed. Independent scores and the policy agreed in 267 trials covering 2,823 scores and 2,896 paid records. In mixed mode the differences at offsets of one millionth from the two interior switches have magnitudes $2.40062222\cdot10^{-8}$ and $2.71141400\cdot10^{-7}$ respectively. Both vanish exactly at the switch.

### Which orders can advance the participation counter?

Keep the parent’s sales and the purchases by its backup dealers out of the counter. Add the two intermediary prints once each and the actual sale $R$ to the independent buyer. Freeze at the final fixing. The [second child](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#the-volume-counter-and-a-dealers-inventory) and the available position limit are separate constraints. With $Q=2$ the following cases are possible under the appointment rules.

| Transfer pair | Sale $R$ | Gross | Due | Sector increase $D$ | Largest new bid |
|---|---:|---:|---:|---:|---:|
| No | 0 | 5 | 0 | 2 | 0 |
| No | 1 | 6 | 1 | 2 | 1 |
| No | 2 | 7 | 1 | 1 | 1 |
| Yes | 0 | 7 | 1 | 3 | 0 |
| Yes | 1 | 8 | 2 | 3 | 1 |
| Yes | 2 | 9 | 2 | 2 | 2 |

At seven, the same one-share offer can leave the dealer with either two shares or none. Its conditional expected closing mark differs by $2a$. For $Q<2$ use the same rows with $R\le Q$ and replace the last column by $\min(N,2-Q+R)$. In particular $(1,1,0)$ permits a second purchase without a sale. In all 12 states test each of the six positive tickets. Maker, taker and mixed admit 20, 10 and 30 of their respective 72 possibilities. The exhaustive order histories numbered 238, 22 and 542 per news sign. All 7,149 out-of-tree variations withheld the order. A report feasible on another history still needs the [gateway's journal check](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#5-algorithm).

**Reservation and release checks.** On Balanced transfers an opening maker bid at 8189 costs 8189.125 per share. Changing that reservation to 8204.125 led the general maker rule to retreat one tick from the ask at 8191. Pricing the resulting bid at 8190 would use a different reach probability. Even 8189.1875 rounded back to the original tick without matching its invoice. The participation service now checks the exact fee-adjusted limit before admitting the instruction. The general passive placement rule is unchanged.

At both deterministic transfer probabilities use the three markets, three modes, both caps, the truth and six single forecast errors. Repeat for ordinary charges, zero charges and maximum fees and tickets. Across 756 plans, 6,458 supported reports included 852 with negative debits and produced 3,229 orders. The handler withheld on 5,702 impossible transfer histories and 232,488 altered records. With the earlier price check 1,356 of the 15-tick changes passed through maker repricing. The new check rejected all 32,290 changes to orders, including both signs of a sixteenth of a tick. No supported order changed.

## What the numerical checks cover

The 20 Hard entries have 60 baseline tables, one per policy and mode. Each covers eight ordinary markets and three optional markets. This gives 660 cases and 16,500 displayed metric cells. Of 1,500 metric rows, 1,242 are exact and 258 numerical. No row is labelled leading order. A row has one accuracy label across all eleven markets, so an individual zero in an otherwise numerical row can still be exact.

* The loss exponent and drawdown exponent require a transform minimum and root. The two finite return distributions require numerical evaluation of the cash law, including tail probabilities, quantiles and the correct fraction of the atom at the shortfall boundary. These four rows account for 240 numerical labels.
* H01, H02 and H04–H07 also report a numerical threshold in the flow sensitivity row. An analytical elasticity does not make the root search exact. This accounts for the remaining 18 labels.
* The [forecast tests](format.md#reproducing-a-hard-robustness-table) vary one of the three estimates at a time by −50% or +50%, for each of nine active cases per strategy. Each of 1,080 changed forecasts has a further 25 entries, or 27,000 cells in all. An unchanged optimal ticket can give identical values under two forecasts.

### What a higher cash return can cost

For each of the 90 active baseline cases in H01–H10, keep the physical law and starting account fixed. Solve once with each of the six altered forecasts, then pay the resulting orders on the **original** law. Compare expected operating gain over the stated service with the correctly informed plan at the same cap. For H01 use the first 720 seconds from flat. H05 uses the continuing mean per visit. For the other eight use one visit, including all four paid decisions for H09. The amounts exclude changes in the value of pre-existing stock when the objective does. The [wealth profiles](metrics.md#from-executions-to-a-law-of-wealth) retain those changes.

Of 540 comparisons, 107 earned more cash in expectation, 153 less and 280 the same. **Every cash increase came at a cost to the stated objective.** This is a property of these controls at these inputs. It gives no ordering of the Sharpe rates. A tie in both numbers need not imply identical actions on every possible history.

| Policy | More cash | Less cash | Same cash | Revaluation at the physical inputs |
|---|---:|---:|---:|---|
| H01 | 18 | 20 | 16 | Subtract 16 times the probability of any strict dated breach in that window. |
| H02 | 3 | 9 | 42 | Subtract the conditional news charge on the combined probe and continuation fill. |
| H03 | 3 | 11 | 40 | Test completion for the actual accepted target first. Then check risk-adjusted proceeds. |
| H04 | 9 | 21 | 24 | Minimize expected exponential loss on cash relative to retaining the shares. |
| H05 | 6 | 11 | 37 | Minimize the positive growth factor across ready and pending states. |
| H06 | 11 | 13 | 30 | Minimize expected exponential loss on paid income including funding on eligible shorts. |
| H07 | 23 | 24 | 7 | Charge the conditional covariance risk of the **whole** position at both innovations. |
| H08 | 12 | 9 | 33 | Average ticket scores with the private weights under each law before taking the smaller endpoint. |
| H09 | 11 | 26 | 17 | At each funded history use its actual shortfall probability and charge for the squared fill. |
| H10 | 11 | 9 | 34 | Charge both uncovered positions after the respective opportunities to hedge. |

All 280 cash ties also tied on the stated criterion. The 260 other cases separate as follows.

* In 254 cases the altered policy lost on its scalar objective. For [H05](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#8-derivations) form the two rows by summing loss times probability by final receipt status. With entries $a,b,c,d$ the growth factor is $(a+d+\sqrt{(a-d)^2+4bc})/2$. To compare two such factors, the sign of twice the change is that of $x+\sqrt y-\sqrt z$, with $x$ the trace difference. For $x\ge0$ the change is nonnegative when $x^2+y\ge z$ or $4x^2y\ge(z-y-x^2)^2$. For $x<0$ it requires both $y-z-x^2\ge0$ and $(y-z-x^2)^2\ge4x^2z$. These follow by moving nonnegative sides together before squaring. The tests preserve ties using rational inputs.
* In the remaining six, [H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#3-formal-problem) delivered a lower completion probability conditional on accepting the same target. Three also lost cash. The other three earned more **even after** the residual news charge. For example on Durable bids mixed, halving the estimated slope increased expected cash by $10045/131072$ and the charged score by $49/32768$, but conditional completion fell from $51/64$ to $3021/4096$. To check a changed size, price the informed continuation for that size first. When its completion probability is matched, compare its value including entry probability and cost to the best initial value. Refusal gives zero operating gain and carries no completed assignment.

For a case where the sign changes, take [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#3-formal-problem) taker on Overlapping risks. With half the true volatility forecast, operating income increases from 4.325592 to 7.197266 per hour. The expected sum of the two covariance forms in whole lots increases from $1025109/262144$ to $53/4$. The actual news charge turns a score of 2.125947 into $-.255859375$. Abstaining while keeping both B shares still incurs $2(6^2)(2^2)/64=4.5$ in risk charges. Even the mistaken rule beats that passive score of $-4.5$ in this experiment.

For [H08](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#robustness-to-forecast-errors), the worst score over all changed forecasts comes from Rare second buyer taker. The plan sends only a primary two-lot IOC in every column. With $p=13/16$ and activity $3/4$, the less adverse endpoint is
$$
-\frac18+\frac34p\left[\frac74(4-1-2/8)-\frac18-\frac9{64}\frac{13}4\right]=\frac{40189}{16384}.
$$
Subtract $(3/4)(7/4)6p(1-p)$ for the other endpoint to obtain $20533/16384$. The original minimum of $325/256$ applied only to Competing exposures. The profile tables use the physical mixture and were unchanged by this correction.

#### When a higher cash return leaves the objective unchanged or improves it

Repeat the comparison at the physical inputs for H11–H20. Use the operating gain on one scheduled visit and each strategy's own objective. Include fees, charges on unsuccessful attempts, and replacement of any stock or fee asset required at the end. For H12 compare the gain relative to holding the initial shares. Their expected mark change is zero here.

| Policy | More cash | Less cash | Same cash | Revaluation at the physical inputs |
|---|---:|---:|---:|---|
| H11 | 12 | 18 | 24 | Settle against the rival's action and charge news risk on the allocated quantity. |
| H12 | 10 | 21 | 23 | Charge the shares still open after the first reduction. |
| H13 | 13 | 15 | 26 | Recompute the funding subtotal, actual debit and exposure after early reduction. |
| H14 | 12 | 25 | 17 | Pay for all missing fee tokens and charge exposure on the combined orders. |
| H15 | 9 | 20 | 25 | Settle remaining stock in each asset after using the shared sale allowance. |
| H16 | 13 | 13 | 28 | Charge squared mismatch after the two exit decisions. |
| H17 | 4 | 14 | 36 | Use realized remaining contracts after margin tests and reductions. |
| H18 | 5 | 15 | 34 | Apply the news charge to total shares across both sites. |
| H19 | 3 | 15 | 36 | Recompute the seller's role and value exponential loss after paying for each order. |
| H20 | 13 | 13 | 28 | Rebuild both releases and any intermediate disposal before valuing exponential loss. |

Of 540 single errors, 277 leave both quantities equal, 169 lower both cash and objective, and 90 raise cash while worsening the objective. Four improve cash without worsening the objective. The 1,800 additional cases in these ten strategies give 566 ties on both measures, 855 declines on both and 352 cash increases at a worse objective. The remaining 27 again split between the same two mechanisms.

* On [H13 Early buyer](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#4-policy) taker, halving forecast news raises the initial purchase at subtotal one from one lot to two. Expected gain rises from $83/64$ to $229/128$. The extra physical charge is $6^2(7/16)/32=63/128$, exactly the gain. The objective ties. The same two-lot purchase also wins under five joint errors. Two use half news with a mistaken slope and correct markout. Three use high news and low markout, one for each slope.
* On H20 Costly disposal, three single and 22 joint changes improve both measures. A [forecast-dependent sale restriction](#why-can-a-more-pessimistic-forecast-help-on-costly-disposal) changes the set of admissible orders. Repricing the forecast with the original permissions eliminates all 25 improvements.

### Which mode leads when an estimate is wrong?

All 60 active market choices in the Hard catalogue maximize Sharpe at the stated inputs. Each is a strict winner. Give all three modes the same estimation error, retaining the true market and cap. Of 360 comparisons the original winner remained alone in 248, shared first place in 37, and lost first place in 74. In one case no mode traded. Of the 74 switches, 33 went from maker to mixed, 32 from taker to mixed, three each from mixed to maker and mixed to taker, and one from taker to maker. On H14 Costly second fee with low markout and H15 Early A sale with high markout, taker lost to a tie between maker and mixed. These counts give no probability for future errors.

Read each pair as half the true input followed by one and a half times that input. The plus sign indicates a tie. For **Best minimum**, suppose a dealer must authorize one mode before knowing which estimate it will use. Require positive edge and variance in all seven tests, including the baseline. Among qualifying modes choose the one with the largest minimum Sharpe over those seven. A mode can still reprice under the supplied estimate. This diagnostic left 35 winners unchanged, added a tie in five markets, changed 18 to a different single winner and changed one to a tie excluding the original winner. No mode qualified on H06 Thin first bid. The seven tests give no bound on a joint error or an intermediate estimate that changes the optimal orders.

| Strategy and market | Baseline | Slope low / high | Volatility low / high | Markout low / high | Best minimum |
|---|---|---|---|---|---|
| H01 · Persistent offers | maker | maker / maker | maker / maker | maker / maker | maker |
| H01 · Thin passive follow-up | taker | mixed / taker | mixed / taker | mixed / taker | mixed |
| H01 · Sparse invitations | mixed | mixed / mixed | mixed / mixed | taker / mixed | mixed |
| H02 · Selective demand | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H02 · Occasional contact | maker | maker / maker | maker / maker + mixed | maker / maker | maker |
| H02 · Deep concession | taker | taker / taker | taker / taker | taker / taker | taker |
| H03 · Busy second queue | maker | mixed / mixed | maker / maker | maker / maker | maker |
| H03 · Durable bids | taker | taker / taker | taker / taker | taker / taker | taker |
| H03 · Costly delay | mixed | mixed / maker | mixed / maker | mixed / maker | mixed |
| H04 · Thin immediate depth | maker | mixed / maker | mixed / mixed | maker + mixed / mixed | mixed |
| H04 · Costly resting orders | taker | mixed / taker | mixed / mixed | mixed / mixed | mixed |
| H04 · Strong public signal | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H05 · Dear late stock | maker | mixed / maker | maker / maker | maker + mixed / mixed | mixed |
| H05 · Durable first bid | taker | taker / taker | taker / taker | taker / taker | taker |
| H05 · Fading premium | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H06 · Wide funding | maker | mixed / maker | mixed / maker | maker / maker | maker |
| H06 · Thin first bid | taker | taker / taker | mixed / none | taker / mixed | none |
| H06 · Exposed hedge | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H07 · Overlapping risks | maker | maker / maker | mixed / maker | maker / maker | maker |
| H07 · Reliable immediate depth | taker | taker / taker | mixed / mixed | mixed / mixed | mixed |
| H07 · Patient spot customers | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H08 · Competing exposures | mixed | maker + mixed / mixed | maker + mixed / mixed | mixed / mixed | maker + mixed |
| H08 · Rare second buyer | maker | maker + mixed / maker | maker / maker + mixed | maker + mixed / maker | maker |
| H08 · Deep discount | taker | taker / mixed | taker / taker | taker / taker | taker |
| H09 · Shallow retreat | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H09 · Noisy disposal | maker | maker + mixed / mixed | mixed / maker + mixed | mixed / maker + mixed | mixed |
| H09 · Costly second lot | taker | taker / taker | taker / taker | mixed / taker | mixed |
| H10 · Slow refill | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H10 · Narrow response | maker | maker / maker | mixed / mixed | maker / maker | mixed |
| H10 · Costly delay | taker | taker / taker | mixed / mixed | taker / taker | mixed |
| H11 · Residual sale | maker | maker + mixed / maker | maker / maker + mixed | maker / maker + mixed | maker |
| H11 · Expensive news | taker | taker / mixed | mixed / taker | mixed / taker | taker |
| H11 · Costly competition | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H12 · Fast refill | maker | mixed / mixed | maker / maker | maker / maker | maker |
| H12 · Firm exit | taker | taker / taker | mixed / taker | taker / mixed | mixed |
| H12 · Opposite depth | mixed | mixed / mixed | mixed / mixed | taker / mixed | taker |
| H13 · Thin sample | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H13 · Early buyer | taker | taker / taker | mixed / taker + mixed | mixed / taker + mixed | mixed |
| H13 · Wide concession | maker | maker / maker | maker + mixed / mixed | maker + mixed / mixed | mixed |
| H14 · Balanced fees | maker | mixed / maker | mixed / mixed | mixed / maker + mixed | mixed |
| H14 · Costly second fee | taker | taker / taker | taker / taker | maker + mixed / taker | maker + mixed |
| H14 · Scarce refill | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H15 · Late B turnover | maker | maker + mixed / maker | maker / maker + mixed | maker / maker + mixed | maker + mixed |
| H15 · Early A sale | taker | taker / taker | mixed / taker | maker / maker + mixed | maker |
| H15 · Expensive residue | mixed | taker / mixed | mixed / mixed | mixed / mixed | mixed |
| H16 · Costly deadline | maker | maker + mixed / maker | maker / maker | maker / maker | maker |
| H16 · Responsive pair | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H16 · Fleeting exits | taker | taker / taker | taker / taker | taker / taker | taker |
| H17 · Rising margin | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H17 · Reliable contact | taker | taker / taker | taker / taker | taker / taker | taker |
| H17 · Volatile close | maker | mixed / maker | maker + mixed / mixed | mixed / maker + mixed | mixed |
| H18 · Costly split | maker | maker + mixed / maker + mixed | maker + mixed / maker + mixed | maker + mixed / maker + mixed | maker + mixed |
| H18 · Durable limits | taker | taker / mixed | taker / taker | taker / taker | taker |
| H18 · Fleeting limits | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H19 · Brief opportunity | maker | mixed / maker + mixed | maker + mixed / mixed | maker + mixed / mixed | mixed |
| H19 · Patient sellers | taker | taker / taker | mixed / mixed | mixed / mixed | taker |
| H19 · Changing access | mixed | mixed / mixed | mixed / mixed | mixed / mixed | mixed |
| H20 · Deep passive reach | maker | maker + mixed / maker | mixed / mixed | mixed / maker | maker + mixed |
| H20 · Costly disposal | taker | taker / taker | taker / taker | mixed / taker | mixed |
| H20 · Balanced transfers | mixed | maker + mixed / mixed | mixed / mixed | maker + mixed / mixed | maker + mixed |

**The closest baseline result.** On [H18 Costly split](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#6-modes), maker leads mixed by .00000496173 per square-root second. Their rates are .0106686218 and .0106636601. With zero routing charge, maker bids for two lots on each book at level one. Mixed tries to buy one immediately on A and bids for two at level two on B. With a charge of two the two modes submit identical bids. Under each of the six errors the opening pairs agree at both charges, as do the entire cash distributions. For instance, high estimated volatility leaves only a single passive lot on the second book. This case sets both minimum rates at .0091649534.

**The largest improvement in the minimum.** On [H14 Costly second fee](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#6-modes), taker leads at .03475294 but falls to .01851030 under half the true markout estimate. The first purchase is still for two shares. The dealer switches from paying in D to paying cash, preserving both D for the next customer. The second order now seeks two more shares even after the first purchase fills. On the original law the mean falls from 9.89453125 to 8.88330078 tick-lots per hour and the variance rises from 22.51670837 to 63.97631049 in squared units. Maker and mixed have the same cash law at each of the seven inputs and the same minimum Sharpe of .02762180. This improves the worst rate by .00911150, the largest such increase among markets where the original winner qualifies in every test.

**An empty choice.** On [H06 Thin first bid](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#10-limits-and-failure-modes), a 50% high volatility forecast suppresses every two-lot opening. The one-lot enrollment is a separate decision taken before the visit. Recompute its policy at that forecast. Under the original market, expected hourly gains for maker, taker and mixed respectively are 3.813687, 5.666016 and 6.573353. Using the same 65,536 in each wallet gives Sharpe rates .00620212, .00926124 and .00978057 per square-root second. An unexpected partial fill of a two-lot order does not confer the one-lot policy.

**Checking the rankings.** For each mode rebuild the paid transition law from the executed orders. Carry the signed position between H01 windows and both location and receipt status between H05 visits. On H05 remove only the bounded change in the value of the opening share. In the other 18 cases use the independent recurring settlement gain after removing any analogous endpoint term. For example, the [two H12 shares](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#cash-growth-and-finite-returns) add twice the difference of successive displacements. Only the last and first displacements survive in the total. The bounded difference multiplies a fixed real exponential transform by factors between positive constants independent of horizon, so its logarithm divided by time has the same limit. The terminal payment remains part of finite ROI.

For a step of length $L$, take $A_k(i,j)=E_i[G^k\mathbf1_{\{J'=j\}}]$ for $k=0,\ldots,4$, in cash units. Use the [eigenpair equations](metrics.md#numerical-verification-and-interpretation) in derivatives, normalized to keep the eigenvector at the first reachable state equal to one. Write $r_0=1$, $h_0=\mathbf1$. Differentiating the eigenpair equation $k$ times puts the two unknowns on the left,
$$
r_k\mathbf1+(I-A_0)h_k=
\sum_{i=1}^k {k\choose i} A_i h_{k-i}-
\sum_{i=1}^{k-1}{k\choose i} r_i h_{k-i}.
$$
Set the first component of $h_k$ to zero. On the reachable grid the resulting linear systems had unique solutions in rational arithmetic. From $r'=(\log r)'r$ the rates satisfy $Lc_k=r_k-\sum_{i=1}^{k-1}{k-1\choose i-1}Lc_i r_{k-i}$. Compare $c_1^2/c_2$ exactly after testing both signs. In all 39 ties for first place the first four cumulant rates agree.

Across 1,260 mode cases the maximum relative difference from the nonzero printed edge, variance, Sharpe and two shape times was below $4.88\cdot10^{-8}$. The 20 zero-variance cases all had zero continuing edge and undefined Sharpe and shape times. Of the others, 1,238 had positive edge and two had negative edge, examined next. Finite-horizon risk can remain in a zero-rate case when the dealer retains stock.

### Which forecast errors turn a gain into a loss?

**H12 taker on Fast refill.** A dealer expecting a large adverse move can decide to buy *more often*. The early sale protects it against the unfavorable sign, but it expects a large gain from holding through the favorable sign. Use [the queue calculation](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#10-limits-and-failure-modes) with a markout forecast $A$ between two and three ticks. Keep the physical response at two. Let $x$ be the known probability that the opening is uninterrupted. Change it for both the policy and the market.

In units of score per visit, the two one-lot opportunities at depths one and three have respective values
$$
 S_1=\frac{x[71+32(A-3)]}{128}-\frac18,\qquad
 S_3=\frac{x[23+32(A-3)]}{128}-\frac18.
$$
To see the difference, an immediate purchase at depth one exhausts the opposite side. At depth three the first adverse request exhausts the dealer's side instead. Given that request, the mean refill offsets are $1/4$ and $-1/4$. Their difference times the adverse probability $3/4$ gives $3/8$ per uninterrupted visit. On the favorable sign the dealer waits and the forecast matters one for one. The opening ticket costs $1/8$ even on interruption. The two-lot alternative at depth three has negative score even at $x=1$. From the [endpoint scores](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#10-limits-and-failure-modes), its greatest uninterrupted continuation including purchase cash but before the opening charge is at most $33/512$. Reducing $x$ cannot make it profitable.

Take $A=3$. Describe a buy. A sale reverses all sides and gives the same gain law. In either one-lot trade, the dealer pays the opening charge and then earns $U-3/8$ on the adverse sign or $13/8+j$ on the other sign, after the second ticket and both execution fees. Here $U$ is the refill offset and $j$ the symmetric news sign. The true means including the opening bill are $5x/16-1/8$ and $-x/16-1/8$. Average them with the actual depth weights $1/2$ and count zero cash when the score rejects the trade. Silence wins a zero score. This gives
$$
 E[G]=
 \begin{cases}
 0 & x\le16/71,\\
 (5x-2)/32 & 16/71<x\le16/23,\\
 (x-1)/8 & 16/23<x\le1 .
 \end{cases}
$$
The dealer profits only for $2/5<x\le16/23$. Improving reliability just beyond $16/23$ makes the dealer bid at depth three as well. Mean gain falls from $17/368$ to a right limit of $-7/184$. A sensitivity holding the original orders fixed misses this loss.

At the preset $x=7/8$ the correct forecast trades only at depth one and earns $19/256$ per hour. The high forecast loses $1/64$. Its gains $(-3/2,-1/2,-1/8,1/2,5/2)$ have masses $(21,126,32,49,28)/256$. The expected price concession cancels the spread cost. Mark gains of $7/16$ less fees of $7/32$ cannot cover the $15/64$ message bill. The checks covered 71 combinations of $A,x$ and 3,432 settlements, including equality and both sides of the activity cutoffs.

For the [fixed-start return](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#cash-growth-and-finite-returns) use the preceding cash law for $N-1$ visits. On the last visit keep the joint gain and displacement $(G,X)$ and add $G+2X$. Raising the cash polynomial with coefficients above at powers $0,8,11,16,32$ counts gain in eighths above the single-visit minimum $-12$. For coefficient $k$ of the power, count a strict loss if $k<12(N-1)-8G-16X$. Including equality would add probability .002536 at one day and .001640 at thirty days. Ignoring the terminal shares instead raises the actual loss probabilities .527877 and .659128 to .544958 and .661161.

**H19 maker on Patient sellers.** Here the loss comes from *who accepts a larger order*. The [seller's decision](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#4-policy) gives the same crossing probabilities at both reports for the near bid. For one lot they are $1/32$ for either type. For two they are $1/32$ for the ordinary seller and one for the seller preceding a price drop. Among actual sales the latter fraction therefore rises from $1/8$ to $32/39$.

One can locate the transition between the three published markout estimates. Write $b=127/128$, $t=b^{-8A}$ for the forecast $13\le A\le39$. This interpolation prices hypothetical decisions analytically. The implementation tests the three specified forecasts. With the market's crossing probabilities $C_z$, type weights $\pi_z$, attendance $x=15/16$ and fee $1/8$, set
$$
 D_{in}=\frac12\sum_{j=\pm1} b^{8n(17+i-1/4+3j)-1},\qquad
 L_{in}(t)=b^{-1}\left[1+x\sum_{z=0}^1\pi_z C_z(D_{in}t^{nz}-1)\right].
$$
The outside factor pays for the first bid. The exponent in $D$ charges the closing ticket only on a fill. Compare all six bids to silence at loss one. Let $t_1$ solve $L_{12}=L_{11}$ and $t_2$ solve $L_{11}=1$. The near double wins below $t_1$, the near single from $t_1$ up to but excluding $t_2$, and silence thereafter. At equality the smaller quantity wins.

* On the range $2<t<12$, $L_{12}-L_{11}$ is a quadratic with positive leading coefficient and positive derivative at two. Exact substitution brackets $t_1$ between 3.0008056637 and 3.0008056638. The affine single gives $10.4190047440<t_2<10.4190047441$.
* At each report compare the other four losses with $L_{11}$ on $[2,t_2]$. For a quadratic difference $a+dt+et^2$ check both endpoints and $-d/(2e)$ when $e>0$ and this point is interior. The least difference exceeds .00270411. All four losses are nondecreasing beyond $t_2$. The three published forecasts gave the same 42 bid scores as the calculator over the two reports.
* In ticks the two forecast cutoffs are about 17.51332309 and 37.35143584. Thus the estimate of 13 selects two, 26 selects one and 39 suppresses the bid. Settling on the original law gives respective means $-38221/32768$, $1213/4096$ and zero per hour. With the double fixed, the [physical cash formula](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#10-limits-and-failure-modes) breaks even at actual response $161459/7680$ ticks. On the integer grid 21 pays and 22 loses. The forecast boundary changes the order. The physical boundary changes its realized economics.

### What happens when several estimates are wrong?

A dealer may have underestimated both the independent price variance and the cost of a fill. Use three possibilities for each estimate, multiplying the true reach slope, **standard deviation** and adverse markout by $1/2,1,3/2$ independently. Keep the actual cash flows, marks and customer probabilities governed by the original physical inputs. The Cartesian product has 27 points. The baseline and six single errors above leave twelve double errors and eight triple errors. A comparison below uses the same three estimates in all modes. Resolve the policy under its forecast, apply that policy to physical observations and compare exact squared Sharpe after checking the signs. Recompute the minimum over all 27 points before choosing a single mode in advance. These tests say nothing about a point between the grid values, or how likely any error is.

For each additional case, the [shared calculator](profile.py) tests the mean and eight finite exponential moments from the entry's declared starting state over the same horizon and tilts as its original test. Use 131,072 paths. For H number $h$ and zero-based market and mode indices $i,j$ in table order, the seed is $73100000+10000h+1000i+100j+2t$. Enumerate triples in lexicographic order of the multipliers above, discard those with fewer than two errors and number the remainder $t=0,\ldots,19$. After any discrepancy above three standard errors repeat the whole case once with seed increased by one and 524,288 paths. The nine tests on a given set of paths share sampling error. Verify the four rates separately against the rational calculation above and repeat the policy certificate at each new forecast.

#### How often do joint errors change the choice?

At the catalogue sizes, adding the twenty joint errors **changes the set of modes with the best minimum Sharpe in twelve of sixty markets**. This matters when committing to a single mode before learning which estimate is wrong. It does not assume that forecast errors are equally likely.

| Policy | Illustrative market | Baseline and six single errors | All 27 forecasts |
|---|---|---|---|
| H05 | Dear late stock | Mixed | Maker and mixed |
| H06 | Wide funding | Maker | Mixed |
| H06 | Exposed hedge | Mixed | None |
| H11 | Expensive news | Taker | Mixed |
| H11 | Costly competition | Mixed | Taker |
| H12 | Fast refill | Maker | Mixed |
| H12 | Opposite depth | Taker | Mixed |
| H15 | Early A sale | Maker | Maker and mixed |
| H17 | Volatile close | Mixed | Maker and mixed |
| H18 | Fleeting limits | Mixed | Taker |
| H19 | Brief opportunity | Mixed | Maker |
| H20 | Deep passive reach | Maker and mixed | Maker |

Over all sixty markets the 27-point choice is mixed alone in 31, taker alone in ten, maker alone in nine and a tie between maker and mixed in eight. Two have no eligible mode. On H06 Thin first bid the original seven forecasts already had this problem. On Exposed hedge the extra tests reveal it. Both results use the original two-lot enrollment. See the [smaller commitment](#can-a-smaller-enrollment-change-which-mode-wins) for a different admissible choice.

For a dealer able to choose again in each scenario, compare the three modes **within** a forecast. Among the 1,200 added comparisons the baseline winner retained sole first place in 672, shared it in 160 and lost it in 359. In the other nine no mode traded, five times on Thin first bid and four on Exposed hedge. All 179 ties for first agreed on the four continuing cumulant rates. Each comparison used exact signs followed by squared Sharpe for positive edge and variance. An equal rate need not imply identical orders or identical finite returns.

Across the 3,600 added mode cases, 3,413 have positive edge, 19 lose and 168 have both zero edge and zero continuing variance. Eighteen of the latter [retain exposure in H12](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#8-derivations). Including the original 1,260 cases gives 4,651 positive, 21 negative and 188 with both rates zero. Do not assign a zero Sharpe to the last group.

The additional simulations used 480,247,808 paths including sixteen fourfold repeats. All 32,400 accepted comparisons passed. In 1,197 the standard error was zero and agreement exact. The largest remaining discrepancy was 2.959654 standard errors on H20 Costly disposal maker with all three estimates high. The 28,346 additional certificate checks passed. Recomputing the first four strategies after changes to the calculator and policy code reproduced all 720 earlier cases, including H01's repeats. The counts include each case once.

**H01.** All 180 additional cases have positive edge and variance. Maker leads in all twenty comparisons on Persistent offers. On Thin passive follow-up, taker and mixed each win ten. On Sparse invitations mixed wins eighteen and taker two. The choices by highest minimum Sharpe remain maker, mixed, mixed respectively. On Thin the minimum for mixed falls from .01032245 to .01007977 per square-root second. It occurs with a high slope, correct volatility and low markout. The taker minimum falls from .00954396 to .00925241 when both volatility and markout are low, at all three slope estimates.

The two H01 repeats both involved Persistent offers maker, high volatility and high markout. With low and high reach slope respectively, the largest discrepancies were 3.735 and 3.939 standard errors on the first runs, then 1.414 and 2.609 on repeat. Across the 180 accepted runs all 1,620 comparisons were within 2.730 standard errors. The runs including repeats used 24,641,536 paths. The four rates matched the rounded rational results at machine precision. All 1,260 policy and derivative checks passed.

**H02.** On Selective demand mixed wins all twenty additional comparisons. On Occasional contact maker wins twelve outright and shares eight with mixed. On Deep concession taker wins all twenty. In sixteen of the 180 new cases taker sends no orders, eight in each of the first two markets. The other 164 have positive edge and variance. All 900 certificate checks and 1,620 simulation comparisons passed without a repeat, the latter within 2.587 standard errors.

On [Selective demand](../hard/H02-buying-information-with-a-small-firm-quote.md#4-policy), compare a one-lot taker probe followed by the optimal action for each report with the best policy declining the probe. Declining gives zero in the four forecasts below. Reprice under each forecast by multiplying the largest conditional score after each report by its probability and summing. Keep markout correct. The forecast advantage of the probe is .835109 tick-lots at truth, .407149 at half the slope alone and .320296 with 50% excess volatility alone. With both errors it is −.048371. Lowering the estimated slope raises the probability of a favorable customer filling the probe, so an eligible miss is weaker evidence in favor of a second order. Increasing the news charge at the same time makes even the best continuation too expensive to justify the test. The true market has not changed.

The posterior probability of the adverse type after such a miss rises from $64/953$ to $8/91$. At half slope and $3\le\widehat J\le4.5$, a probe leads to a second order for two lots only on that miss. Without the probe the dealer remains idle. These actions maximize each report score at both endpoints and therefore throughout, since each action difference is affine in $\widehat J^2$. Summing the report probabilities times the [conditional scores](../hard/H02-buying-information-with-a-small-firm-quote.md#4-policy) at this slope gives $(1618088-84915\widehat J^2)/2097152$ for probing. The dealer declines at and above $\sqrt{1618088/84915}$, about 4.36525 ticks, within this interval.

**H03.** On Busy second queue mixed wins sixteen of twenty new comparisons but maker has the higher minimum. Taker wins every comparison on Durable bids. On Costly delay mixed wins fourteen, maker five and the two tie once. The choices by highest minimum remain maker, taker and mixed. Of 180 additional cases, 167 have positive edge and variance. On Costly delay ten taker cases decline the client and three accept a loss-making order. All 1,260 certificate checks passed. The 1,620 simulation comparisons were within 2.839 standard errors on the first run.

#### When do two forecast errors buy an extra lot?

Consider the [Costly delay immediate order](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#4-policy). At either disposal release, try both sites if two lots remain and A1 alone for one. Each immediate order succeeds independently with probability $1/4$. Dropping an opportunity strictly reduces the chance of completion. For one lot the two sites have equal success probability, but A1 costs less to instruct and execute. A sale there also reduces the eventual A1 restoration rather than adding an A2 purchase. These choices are independent of the reach slope and both risk estimates.

Conditional on intake, enumerate four independent survival bits, one per site per release, ignoring unused ones. A pattern with $b$ successes has mass $3^{4-b}/256$. For a single lot the chance of two failed attempts is $9/16$. For two lots the residual probabilities at zero, one and two are $(49,126,81)/256$. In particular, completion requires two immediate successes at the first release, one there followed by one on the remaining ticket, or neither there followed by both. Their probabilities sum to $1/16+(6/16)/4+(9/16)/16=49/256$.

Use the [H03 cash identity](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#which-payments-recur). For $d_1,d_2$ completed lots at the two locations let $u=n-d_1$, $v=d_2$, $R=u-v$. The weighted filled quantity is $F=n+d_1+2d_2+u+2v$. Count one opening message, each disposal attempt weighted by site, then an additional $1_{u>0}+2\,1_{v>0}$ for restoration. Call the total $K$. Summing over the sixteen patterns gives these conditional means.

| Lots accepted | $E[u+v]$ | $E[F]$ | $E[K]$ | $E[R]$ | $E[R^2]$ |
|---:|---:|---:|---:|---:|---:|
| 1 | 9/16 | 2 | 53/16 | 9/16 | 9/16 |
| 2 | 61/32 | 89/16 | 499/64 | 9/8 | 225/128 |

The opening hits with probability $15/16$. A miss costs the single opening ticket. Thus the unconditional score for $n>0$ is
$$
Q_n=-\frac{1}{16\cdot8}
+\frac{15}{16}E\left[4n-u-v-\frac{F+K}{8}-\widehat A R-\frac{\widehat J^2 R^2}{16}\,\middle|\,\text{hit}\right].
$$
Inserting the means gives
$$
Q_1=\frac{10618-2160\widehat A-135\widehat J^2}{4096},\qquad
Q_2=\frac{135644-34560\widehat A-3375\widehat J^2}{32768}.
$$
Choose two only when $Q_2>0$ and $1152\widehat A+153\widehat J^2<3380$. Otherwise choose one if $Q_1>0$, and zero if it is nonpositive. At $\widehat A=2$ the switch from two to one occurs at $\widehat J=\sqrt{1076/153}$, about 2.652 ticks. The true pair $(A,J)=(4,3)$ and either half-error alone select one. At $(2,1.5)$ the dealer prefers two, scoring 1.798409 against 1.463440 tick-lots. With actual markout and without the risk charge the corresponding expected gains are $-649/8192$ and $989/2048$ tick-lots per 240 seconds. The second lot pushes mean cash below zero despite the positive forecast score. The true risk-adjusted scores are $-32971/32768$ and $763/4096$.

For both clips, the distribution of operating cash and residual size from the sixteen patterns, both news signs and the opening miss matched the shared calculator at all 27 forecasts. At each of three volatility estimates the dispatcher also selected the smaller size at both score ties and switched sides as predicted one billionth of a tick either side of the markout boundary.

**H04.** Mixed maximizes the minimum Sharpe on all three markets. It wins all twenty new comparisons on Costly resting orders and Strong public signal. On Thin immediate depth it shares eight wins with maker and wins twelve outright. On that market five taker and two maker forecasts admit no orders. All 173 other cases have positive edge and variance. The largest discrepancy among 1,620 simulation comparisons was below 2.661 standard errors without a repeat. All 1,260 certificate checks passed.

On [Thin immediate depth](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#reservation-decisions-by-backward-induction), set $\widehat J=6$, $\widehat A=3$ and leave the slope correct. Maker and taker stay idle throughout. Mixed waits through the first decision. Consider the next decision after an earlier high price and two positive prints, $(w,o,v,q)=(1,1,1,0)$. The history has mass $97/4096$. The four unnormalized sign and activity weights from the two print likelihoods are $144,25,16,9$ in the order positive busy, positive quiet, negative busy, negative quiet. Use those weights divided by 194 in the second decision's loss calculation. Lower is better and silence costs one.

| One-lot buy | Conditional loss factor | Why it changes |
|---|---:|---|
| Improve passively | 1.01256901 | A hit implies the adverse side. |
| Join passively | 1.00373341 | A better fill price comes with a lower chance of paying for the ticket. |
| Take and close actively | 1.00287346 | Immediate execution leaves the adverse side unknown but requires crossing twice. |
| Take and close passively | .98785350 | The same immediate opening can use the guaranteed midpoint close in mixed mode. |

The maker's improvement costs .97904550 at truth, .99131159 at high volatility alone and .99950861 at high markout alone. Both errors together eliminate the trade. At those high estimates the join cost is affine in the forecast reach $r$ because its hit probability is proportional to $r$. With zero reach only the ticket remains, giving $128/127$. Interpolate from there to the join value at $1/4$. The cost falls below one for $r$ above approximately .47541443. Halving the estimated slope takes reach to $1/2$ and brings back the join at this history. The risk of holding the original two shares remains even when all orders are withheld.

**H05.** On Dear late stock the best minimum Sharpe changes from mixed alone to a tie with maker. Among the twenty additional comparisons, maker leads six times, mixed six times and they tie eight times. Taker leads all twenty on Durable first bid and mixed all twenty on Fading premium. All 180 additional cases have positive edge and variance. The two sale decisions change across forecasts. The shipment rule remains the same in all 486 cases including both sizes and all 27 forecasts. Send on a mismatch only.

One first run on Dear late stock maker with both price estimates high missed at tilt $-.025$ by 3.0242 standard errors. The fourfold repeat with the next seed passed all nine comparisons within .468 standard errors. In total the runs used 24,117,248 paths. All 1,620 accepted comparisons were within 2.634 standard errors. The four rates rounded from the rational laws agreed with the calculator, and all 1,620 certificate checks passed.

#### When does another passive sale lower the worst Sharpe?

Use [H05’s two local decisions](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#two-local-sale-decisions) for one share on Dear late stock. At the seven individual inputs mixed never drops below .05258954 per square-root second to displayed precision. In the full grid its minimum is .05229291, reached precisely when both the slope and the markout are underestimated by half, at any of the three volatility estimates. It then submits the same offers and uses the same passive restoration as maker.

Here is the whole switch for markout forecast $\widehat A=2$ and one-tick retention $r$ increasing from $225/256$ to $15/16$ as the slope estimate falls. This interpolates the local optimization analytically between the two supported slope inputs. Write $z=127/128$. The late offer can be reached only on the positive sign. Conditional on reaching the improved offer (code 3) or the joined offer (code 4), the loss factor for code $d$ is
$$
 C_d=\tfrac12\sum_{\epsilon=\pm1}z^{8(8+d-2-3\epsilon\widehat J/2)-4}.
$$
The exponent charges two fees and two messages on a sale. A miss costs one message and has factor $1/z$. The improved offer fills with probability $7/16$, the join with $7r/16$. Joining wins strictly above
$$
 r_*=\frac{1/z-C_3}{1/z-C_4}.
$$
At equality improve. At $\widehat J=1,2,3$ the cutoffs are .92114611, .91878603 and .91465036. At the physical markout and slope the mixed dealer can instead take the late bid. The joint error makes joining that late queue more attractive than taking or improving.

**Checking the earlier decisions.** Use [the dispatch notation](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#the-cost-of-stock-in-transit). On each side of $r_*$ use the winning late price and join first. That gives a piecewise affine late factor and a first factor of degree at most two. Test the two late alternatives of waiting and taking, and the three first alternatives of waiting, taking and improving, by subtracting the chosen factor from each. For dispatch write $M=(E_1+O)/2-u$ and check
$$
 M>0,\qquad a_0-E_1>0,\qquad M(O-a_1)-P b_1>0 .
$$
The second inequality excludes shipment to the other book on a match for any positive continuation. At the mismatch indifference value $h=(O-a_1)/b_1$ the ready factor is then $(E_1+O)/2$. The last inequality gives both $h>0$ and the strict dispatch test there.

These eight differences have degree at most four. For each of the six intervals use $r=l+(h'-l)t$ with $l,h'$ its endpoints. Solve for coefficients on $\binom4j t^j(1-t)^{4-j}$ at $t=0,1/4,1/2,3/4,1$ and check the four midpoints between these nodes. All 240 coefficients exceed .00006754. Their weights sum to one, proving the signs throughout. The local optimizer agreed at both ends and midpoint for both modes on all six intervals, including the price ties.

**Cost of joining.** Keeping the physical market unchanged, the mean per four-minute visit rises from 4.321657 to 4.341057 tick-lots. The long-run variance per visit rises from 27.349617 to 28.714027 in squared units. Both figures include pending receipts across visits. Dividing mean by the square root of 240 times variance lowers Sharpe from .05334197 to .05229291. The two modes agreed on the joint law of paid gain, receipt status and closing displacement in 744 grouped rows across the two slope inputs and three news estimates.

**H06.** Keep the two-lot enrollment used in the catalogue. On Wide funding, mixed leads in fifteen of the twenty additional comparisons and maker in five. Mixed alone trades in all 27 tests. On Thin first bid mixed wins thirteen and taker two, with no orders in five. On Exposed hedge mixed wins sixteen with no orders in four. Neither of the last two markets has a mode earning positive edge throughout. There are 126 positive and 54 silent cases among the 180 additional two-lot tests.

Two maker simulations needed the prescribed repeat. On Wide funding with the slope and volatility halved, the largest standardized discrepancy fell from 3.36530 to 1.21279. On Thin first bid with volatility and markout halved it fell from 3.55919 to .48394. All 1,620 accepted comparisons were within 2.959 standard errors. The runs used 24,641,536 paths. All 1,206 certificate checks passed.

#### Can a smaller enrollment change which mode wins?

On [H06’s two funded accounts](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#3-formal-problem), suppose the dealer can choose one or two lots **before** seeing the opening basis. Keep the same 65,536 in each wallet and reoptimize all later orders. One-lot mixed beats each of the other five choices on both Sharpe and expected exponential loss at each of the 27 forecast triples on all three markets. This holds for every known probability $0\le e\le1$ that a second passive short qualifies for funding. The claims compare each plan on the physical law. The six policies use the prescribed tie rule and optimize the stated objective under their forecasts. This comparison establishes no Sharpe optimum over arbitrary trading rules or forecasts outside the grid.

| Market | One-lot maker minimum Sharpe | One-lot taker minimum | One-lot mixed minimum | Two-lot mode with positive edge throughout at the preset $e$ | Its minimum |
|---|---:|---:|---:|---|---:|
| Wide funding | .01004209 | .00757027 | .01031936 | Mixed | .00799510 |
| Thin first bid | .00464964 | .00919280 | .00973834 | None | — |
| Exposed hedge | .00746770 | .01101047 | .01182902 | None | — |

The one-lot seller cannot miss a payment on a second lot. The funding calculation has $d=k$ even on the latest eligible one-lot sale. With two shares the adverse case can also arise from carrying the cash asset without a full short. For instance, on Thin first bid at half the slope and volatility estimates and correct markout, two-lot maker earns 5.160996 tick-lots per hour in expectation. Yet its expected loss factor is 1.050746, worse than the unit factor for retaining cash. At the preset eligibility probabilities, 18 of the 243 two-lot cases have positive mean and a factor above one. All 18 use maker with half the true volatility, nine on Thin first bid and nine on Exposed hedge. All 243 one-lot cases have positive mean and factor below one.

**Allowing the second lot to qualify at any frequency.** The [comparison at correct forecasts](metrics.md#three-strict-mode-regions) holds the size fixed. For the larger test the chosen orders can change with $e$. Use the following construction separately at each size, mode and forecast.

1. Price the early cover after funding. Its cost from that point is independent of the number of earlier eligible lots. Fix each cover choice by the stated order of precedence. For every short opening action compute conditional loss at $e=0,1$. For fixed later actions, each loss is affine in $e$ because only one eligibility draw is possible.
2. Split at each intersection of two such lines that minimizes loss. Over each interval the continuation value is affine, including its limiting values at both ends. The initial spot decisions now compare affine costs on that interval. Split again at each minimizing intersection. At every endpoint solve both stages with the actual tie rule. A tie in forecast loss need not be a tie in physical payments.
3. For each resulting open interval freeze the interior plan. Settle at both limits with that same plan. Mean $m$, raw second moment $r$ and expected loss are affine in $e$. A nonzero opening has positive variance at both limits because it can miss and it can fill without obtaining the full hedge. The variance inside is the interpolation of endpoint variances plus the nonnegative variance of the two endpoint means. A plan declining both opening levels is silent throughout that interval.
4. Let $m_*,r_*$ denote the one-lot mixed values. They are constant in $e$. For each trading rival check positive means and $m_*^2r-m^2r_*>0$ at the limits. The difference is concave, hence positive between them. Compare the rival's loss minus the one-lot mixed loss by the same endpoint test using affinity. For silence compare the loss directly with one, excluding the undefined Sharpe. Test the actual endpoint orders separately.

| Market | Open intervals over all choices | Endpoints with tie rule | Lower bound on the positive squared comparison | Lower bound on the loss advantage |
|---|---:|---:|---:|---:|
| Wide funding | 193 | 355 | 631.16978 | .01252121 |
| Thin first bid | 162 | 324 | 464.42276 | .00754394 |
| Exposed hedge | 171 | 333 | 23.90110 | .04879726 |

The squared comparison uses hourly raw moments in tick-lots. The loss advantage is dimensionless. The checks included the midpoint of each interval, both adjacent limits and the endpoint choices, with 2,590 evaluations over 552,048 weighted rows counting reuse. At the preset probability, the additional one-lot fixed-start simulations used the same six-hour horizon and eight tilts, with seed $73960000+1000i+100j+2k$ for zero-based market, mode and full lexicographic triple. All 2,187 comparisons on 31,850,496 paths passed within 2.613 standard errors without a repeat. On the 38,608 one-lot settlement rows each filled short qualified and no short exceeded the actual spot purchase.

**H07.** At one lot all 180 further cases earned positive edge. On Overlapping risks maker led fourteen times, mixed three times and the two tied three times. On Reliable immediate depth mixed led nineteen times and taker once. On Patient spot customers mixed won all twenty. All 1,620 certificate checks passed. The mixed simulation on Patient with slope and volatility high and markout low needed one repeat. Its largest discrepancy fell from 3.12486 to 1.44563 standard errors. All 1,620 accepted comparisons were within 2.892 standard errors on 24,117,248 paths including the repeat.

#### When can a larger customer order protect the comparison?

On the [two customer books](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#3-formal-problem) a dealer has two different decisions to make. First compare its service against the other mandates by expected gain after the charge for holding both assets. Then choose a mode and a fixed order size by the smallest **uncharged** Sharpe across the 27 forecasts. Hold 131,072 tick-lots at each site. The least standalone order margin is $27/64$ at one lot and $69/64$ at two. No error makes the service ineligible.

Use the [enlarged alternatives](metrics.md#when-does-a-second-paying-customer-justify-joint-pricing) with correct inputs and free final marking. At one lot their highest score is H06’s, with a perpetual position restricted to $[-2,0]$. For the two-lot comparison allow M10 up to two B lots as well, and allow a perpetual-only dealer both directions up to two contracts each way. The latter gives the higher bound. Each row below uses its own preset correlation. Counts refer to strict wins of H07 **mixed** out of 27. Falling short of an upper bound leaves the comparison with the original rival unresolved.

| Market | One-lot minimum score | Rival bound | Wins | Two-lot minimum score | Enlarged bound | Wins |
|---|---:|---:|---:|---:|---:|---:|
| Overlapping risks | 2.943848 | $261/64$ | 9 | 5.699016 | $2875/512$ | 27 |
| Reliable immediate depth | 22.159623 | $2797/128$ | 27 | 40.354861 | $7829/256$ | 27 |
| Patient spot customers | 8.316915 | $625/64$ | 10 | 15.746200 | $6817/512$ | 27 |

On Overlapping risks, set the slope and markout high and volatility low. One-lot mixed posts one tick inside on both books at both dates in every state. With hit probability $p=11/16$, each book ends with expected absolute deviation $2p-p^2$ and probability $2p-3p^2/2$ of needing restoration. A single hit has probability $2p(1-p)$. Two hits have probability $p^2$ and agree in direction half the time. Thus the expected hourly gain after all messages and fees is
$$
 4p(6-2-1/8)-4/8-(2/8)(4p-5p^2/2)=19997/2048.
$$
The signed trades are independent across books and centered. The two endowed B shares contribute eight squared lots over two shocks, while the trading deviations contribute $2(p+2p)$. The physical charge is $36(8+6p)/64=873/128$, giving $6029/2048$ after the charge. This exceeds the enlarged M10 score by just $4433/131072$. Across all 81 one-lot mixed cases the dealer beats M10 in 81, M11 in 72 and H06 in 46.

**How much dependence is necessary?** Keep the correlation *input* at its preset and let the physical correlation $0\le\rho<1$ vary. For each fixed pair of order tables, directions and hits determine the holdings independently of the two innovation signs. With mean gain $m$, sum over both customer dates after allocation. The physical score is
$$
 A+B\rho=m-\frac{v^2}{64}E\sum_t(q_{A,t}^2+q_{B,t}^2)
             -\rho\frac{v^2}{32}E\sum_t q_{A,t}q_{B,t}.
$$
The rival bounds in the table hold over this interval. On Overlapping risks with two lots, half slope, half volatility and high markout give maker and mixed the same line. Solving
$$
 \frac{11229480373}{2147483648}+\rho\frac{18451429227}{34359738368}
 =\frac{2875}{512}
$$
gives $\rho_0=4422099344/6150476409$, about .718985. Each of the 54 lines for those two modes meets or exceeds the bound at $\rho_0$ and strictly exceeds it at the limiting endpoint one. Thus either mode beats the bound for **every** forecast precisely when $\rho>\rho_0$. Below the threshold the displayed plan falls short. For two-lot mixed on Reliable and Patient the smallest scores across the forecasts and both endpoints zero and one exceed 35.07539 and 14.24223 respectively. At one lot, mixed beats its bound throughout the forecast grid only on Reliable, where it needs $\rho>430278016/529549485$. On the other two markets at least one fixed plan falls short throughout.

**Choosing the clip by Sharpe.** At the three preset correlations the minima per square root second are as follows.

| Market | Maker, one | Taker, one | Mixed, one | Maker, two | Taker, two | Mixed, two |
|---|---:|---:|---:|---:|---:|---:|
| Overlapping risks | .00824083 | .00470820 | .00734233 | **.00871761** | .00579438 | .00868479 |
| Reliable immediate depth | .01689891 | .01906151 | .01925264 | .01797806 | .01932018 | **.01999888** |
| Patient spot customers | .01110807 | .01077125 | .01515126 | .01113535 | .01074988 | **.01540852** |

These same three choices maximize the minimum for every physical $0\le\rho<1$ with forecasts held as above. For a fixed plan, remove the telescoping revaluation of the two B shares from continuing gain. The [variance calculation](metrics.md#which-customer-mode-leads-as-the-two-marks-become-more-correlated) uses $q_B-2$ where the charge uses $q_B$. With $Z$ denoting operating gain before innovations, compare the lines
$$
 D(\rho)=\frac{\operatorname{Var}Z+v^2E\sum_t[q_{A,t}^2+(q_{B,t}-2)^2+2\rho q_{A,t}(q_{B,t}-2)]}{m^2}.
$$
All means and endpoint variances are positive. Minimize the largest $D$ for each mode and size, since hourly Sharpe per square root second is $1/\sqrt{3600D}$. On each winner the largest line comes from low slope and both other inputs high. On Overlapping risks alone, correct slope with both other inputs high takes over at the intersection $45348331800015824198385407/50800187898225000768107520$, about .8926804.

Compare this proposed largest line against all 27 lines at both ends of each piece. For every other size and mode find one forecast whose line exceeds the proposed winner at both ends. Affinity extends each inequality through the piece. The smallest of these twenty guaranteed differences in $D$ exceeded .00855735. The comparison uses six fixed choices, each with orders optimized for its own forecast. It gives no guarantee for forecasts between the tested values.

The settlement calculation checked 486 cases and 1,324,288 weighted histories. A further 51 checks at changed physical correlations covered 91,856 histories including both sides of the three switches. The 243 two-lot simulations used the same six-hour horizon and tilts with seed $73970000+1000i+100j+2k$ for the full lexicographic grid indexed from zero. On Overlapping risks taker, high volatility and markout with correct slope required one repeat. Its largest standardized discrepancy fell from 3.1680 to .3845. All 2,187 accepted comparisons were within 2.697 standard errors. The tests used 32,374,784 paths including the repeat.

**H08.** On Competing exposures, mixed leads in twelve of the twenty additional comparisons and ties maker in eight. On Rare second buyer, maker leads in seven and ties mixed in thirteen. On Deep discount, taker leads in fourteen and mixed in six. The choices by highest minimum Sharpe stay the same, respectively maker or mixed, maker, and taker. All 180 additional cases have positive edge. The 1,620 simulation comparisons on 23,592,960 paths passed within 2.562 standard errors without a repeat. All 2,340 certificate checks passed.

#### What can a report about the primary size cost?

Use [Competing exposures](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#11-neighbours-and-when-to-choose-it) at activity $3/4$. Compare with a rival that announces its two affirmative prices and privately randomizes the sizes at those prices. Give the rival correct forecasts and perfect privacy on size. At price codes $(2,2)$, it offers sizes $(1,2)$ with probability $56372/95925$ and $(2,1)$ otherwise. Its guaranteed score before division by 4,096 is $R=5149105017247/686657896448$, about 7.49879240. With the H08 order concealed, maker beats this in eight of the 27 forecasts, mixed in sixteen. Each ties once, when only the slope is correct and the other two estimates are low.

Suppose a report can reach the party choosing the selection law **before** that party commits. Let $b=1$ indicate a two-lot primary order and $b=0$ any other primary size. The report depends only on this bit and independent randomness. After observing it the party can choose A or B, keeping all other conditional order, mark and settlement laws fixed. First leave the forecast lottery unchanged. For each $b$ sum the [true endpoint scores](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#4-policy) of its rows times their original probabilities, obtaining $A_b,B_b$. Put
$$
 g=\min(A_0+A_1,B_0+B_1),\quad h=\min(A_0,B_0)+\min(A_1,B_1),\quad
 D=|A_0-B_0|+|A_1-B_1|.
$$
Compare two reports giving the same total variation distance $1-2\delta$ between their laws under the two sizes, for $0\le\delta\le1/2$.

* **Noisy bit.** Flip the bit with probability $\delta$. Choosing the same law on both reports gives $g$ at worst. Using different laws gives the smaller of $(1-\delta)(A_0+B_1)+\delta(A_1+B_0)$ and its swap of A and B. When the two differences have opposite signs this minimum is $h+\delta D$. With agreeing signs a single law suffices. The guarantee is $\min(g,h+\delta D)$.
* **Occasional disclosure.** Reveal the bit with probability $1-2\delta$ independently of size and otherwise report nothing informative. Conditioning on disclosure gives $h+2\delta(g-h)$.

In mixed with half slope and high volatility, at **each** markout estimate, the dealer chooses $0{:}1/2{:}2$ with probability $4380/9343$ and $2{:}2/2{:}1$ otherwise. Each side is written price code then lots. The two weighted differences in the true market are $(54649894005,-47211902325)/156749529088$. The forecast lottery fails to equalize the true columns. At $\delta=3/8$ the noisy guarantee is 7.50532940 and the disclosure guarantee 7.48753511, on opposite sides of $R$. The respective strict thresholds on $\delta$ are $(R-h)/D\simeq.364941$ and $(R-h)/[2(g-h)]\simeq.393688$. These three forecasts explain all the difference at $3/8$. Mixed wins fifteen times with the noisy bit and twelve with occasional disclosure. Maker wins none. With balanced opposite differences the [original equalizer result](metrics.md#when-the-order-identity-leaks) applies and both reports cost the same.

**What can a dealer recover by changing the lottery?** Restore correct inputs. Let $K_0,K_1$ be any two known probability masses for a finite report. If law A is selected with probability $a_s$ after report $s$, a row in group $b$ faces weight $\lambda_b=\sum_s K_b(s)a_s$. Requiring each row $i$ to satisfy $B_i+\lambda_b(A_i-B_i)\le R$ gives exactly $\lambda_0\le u$ and $\lambda_1\ge v$ in the table. These are row scores before weighting by a lottery. The indicated rows bind at the two limits.

| Mode | $u$ | Binding row at $u$ | $v$ | Binding row at $v$ |
|---|---:|---|---:|---|
| Maker | $9992601359/38858792872$ | $1{:}1/2{:}2$ | $80796621259/165357141888$ | $2{:}2/1{:}1$ |
| Mixed | $2671287093/107960860672$ | $0{:}1/1{:}2$ | $80796621259/165357141888$ | $2{:}2/1{:}1$ |

Find the largest attainable $\lambda_1$ with $\lambda_0\le u$ by accepting reports in decreasing order of $K_1/K_0$, taking positive mass with zero denominator first and splitting the last group if necessary. To see why this suffices, for every $k\ge0$,
$$
 \lambda_1-k\lambda_0\le B(k)=\sum_s[K_1(s)-kK_0(s)]_+.
$$
Take $k$ equal to the ratio of the last group and fill to $u$. This attains $ku+B(k)$. If it reaches $v$, the same adverse response caps every lottery at $R$. Otherwise write $d_0=A_i-B_i>0$ and $-d_1=A_j-B_j<0$ on the two binding rows. Give the first row probability $p=kd_1/(d_0+kd_1)$. The excess over $R$ is
$$
 p d_0(\lambda_0-u)+(1-p)d_1(v-\lambda_1)
 \ge (1-p)d_1[v-ku-B(k)]>0 .
$$
This is an exact test of whether a strict improvement is possible. The two-row construction need only establish the improvement.

With disclosure probability $T=1-2\delta$, the largest $\lambda_1$ is $\min(1,u+T)$. For the noisy bit, the more informative report has likelihood ratio $(1+T)/(1-T)$. At the cutoff $u+v<1$, so that report alone suffices to attain $u$ under group zero. The two strict tests are therefore $T<v-u$ and $T<(v-u)/(v+u)$ respectively. Beyond the second boundary the maximum $\lambda_1$ can only rise, since adding independent flips can simulate a less informative report.

| Mode | Occasional disclosure cutoff | Noisy bit cutoff |
|---|---:|---:|
| Maker | .23146726 | .31037332 |
| Mixed | .46387577 | .90360367 |

For instance, with a 5% flip rate, mixed can still beat $R$ by .00044401 tick-lots rounded. Use the two indicated rows with first probability $19190931/19850387$. This conclusion depends on the signal concerning only the primary size. Revealing the prices or exact pair could permit a different response.

The fixed lotteries were checked over 9,984 settlement histories. The second calculation priced every pure row at both endpoints, 3,312 histories across 21 maker and 29 mixed rows. It verified either an adverse response capping all rows or a strict winning lottery for 2,146 mode and signal combinations. For each mode use both binary report laws on a grid of sixteenths and both three-outcome laws on a grid of sixths. Further checks covered equality and offsets $\pm10^{-6}$ at each cutoff.

#### Can biased ticket selection erase the H08 advantage?

Even if the other side sees nothing, the method of [drawing the private ticket](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#5-algorithm) matters. On Rare second buyer take a two-lot maker with estimated slope $1.5\kappa$, leaving all physical inputs unchanged. The chosen pair of instructions has the following scores at the two endpoints of the actual uncertainty set. A row specifies price code and size on each side. [H08 payment and exposure equations](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#4-policy)

| Primary and secondary | Score at A | Score at B |
|---|---:|---:|
| $1{:}1/1{:}2$ | $490993/131072$ | $460465/131072$ |
| $1{:}2/1{:}1$ | $472561/131072$ | $604465/131072$ |

The two rows both post at the near price on each side, which makes their scores independent of the slope forecast. A steeper forecast changes how they compare with deeper alternatives. The best single row under physical conditions is $2{:}2/1{:}1$, worth $498478795/134217728$ in its worse column. Weight the first displayed row by $w$ and the second by $1-w$. Column A increases by $18432/131072$ per unit increase of $w$, while B decreases by $144000/131072$. Requiring *both* to beat the single row gives
$$
 \frac{4858777}{6291456}<w<\frac{8032891}{9830400}.
$$
Equalizing gives $w=229/282$ and score $22913855/6160384$, a lead of about .00559335 tick-lots.

Suppose a uniform integer from zero to 511 is reduced modulo 282. Residues zero through 229 occur twice, all others once. Selecting the first row on residues strictly below 229 gives it mass $458/512=229/256$. This exceeds the upper endpoint. The B score falls to $951305/262144$, about .08501586 below the best pure guarantee. The error occurs even when every opening reaches the venue on time.

**Exact draw before admission.** Write the desired probability as $n/m$ in lowest terms. For a uniform word on $0,\ldots,W-1$, put $W=qm+r$ with $q\ge1$ and $0\le r<m$. Using every residue would give $(qn+\min(n,r))/W$ because each of the first $r$ residues occurs once more. Reject words at least $qm$. Each residue now has exactly $q$ representatives. With independent words the probability of $j$ rejections followed by the first row is $(r/W)^j qn/W$. Conditional on success the first-row probability is $n/m$, even when the number of permitted trials is fixed. If no draw is ready before enrollment, decline the appointment. Preparing each order separately from a fresh draw would change both the gross authorization and the joint risk.

For a strict lottery the smallest power of two $W\ge m$ has $r/W<1/2$. The expected number of attempts is $1/(1-r/W)$ from summing the survival probabilities. At a cap of $b$ attempts the failure probability is $(r/W)^b$. These formulas require independent uniform source words. Bounds checks alone cannot establish uniformity, independence or privacy.

**Verification.** Solve the three markets in all three modes at both sizes and all 27 forecast combinations. There are 366 pure plans and 120 strict lotteries. The largest denominator is 32,796,977. The greatest one-attempt rejection probability is $32447/65536$. Using the smallest word with uncorrected residues loses the strict forecast advantage in seven cases. Under physical inputs, 95 exact lotteries beat the best single physical row and only 86 biased ones do. All nine losses of preference were verified by pricing the same rows under both selection laws. For each lottery, using both weight rules at both endpoints produced 43,136 [settlement histories](profile.py) in total. Every physical score equalled its linear combination of the two row scores.

**Closing authority.** Across those 486 plans the ordinary paths use 1,212 opening reports and 7,680 distinct closing reports counted within plan. A mechanical test of every in-band position and permitted mark includes 96 additional closes. They all belong to Competing exposures taker with a two-lot cap and only a one-lot primary IOC elected. Omitting a ticket cannot create that extra lot. A contradictory account must stop. After a definitive reconciliation the operator can authorize a reduce-only recovery of the actual exposure within the enrolled cap, subject to funding and final depth. Keep that recovery outside the profile. The original branch index must never be reused to infer the amount still at risk.

**H09.** On Shallow retreat, mixed leads sixteen of the twenty new comparisons and taker four. On Noisy disposal, mixed leads six, maker three, and they tie eleven times. On Costly second lot, taker leads twelve and mixed eight. Mixed has the highest minimum Sharpe on all three markets over the full 27 estimates.

On Noisy disposal taker, high volatility and high markout eliminate the order at **each** slope estimate. In the [ticket score](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#price-the-whole-ticket), a one-lot IOC scores $-4973/16384$. Two lots score $-89417/65536-(945/128)\rho$ at forecast probability $\rho$. The value of withdrawal is zero. The dealer continues recording the disposal outcomes but bears no position or message charge. The price still changes. The initial contour check divided a numerical residual by a zero target. The corrected check uses absolute residuals at zero and retains relative error elsewhere. Every one of the 60 transition gains over these three cases was exactly zero. The largest absolute residual across the first four derivatives at two radii was below $3.47\cdot10^{-42}$.

The other 177 cases had positive edge. All 2,160 certificate checks passed. On Noisy disposal maker with low slope and high markout the largest simulation discrepancy fell from 3.10824 to .36578 standard errors on repeat. The 1,620 accepted comparisons were within 2.566 standard errors, using 24,117,248 paths including the repeat.

#### When does a better exit forecast lead to a worse ticket?

At the first funded decision of each stream, compare H09 retaining the two earlier public records with a dealer restarting the four weights at one. Both keep the full journal for validation. Thereafter both use the newly scored outcomes. Give them the **same** estimates for the order calculation and pay both on the original physical book. Compare their expected hourly gain after charging $v^2/64$ times the sum of squared opening fills. The comparison covers four paid decisions. The [neighbour comparison](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#11-neighbours-and-when-to-choose-it) instead removes only the first label and prices a single decision.

Let $z$ be the physical probability that the hidden predictor stays the same for the next date in its stream. Each other predictor then has probability $(1-z)/3$. The dealer keeps its original update. At the preset $z=13/16$ retaining the public history improved the score in 140 of 243 market, mode and forecast cases, tied in 75 and hurt in 28. The table gives those counts in that order. The last column gives the cutoff in $z$ **with correct pricing inputs**. The history helps above this value and hurts below it. Each printed cutoff is rounded.

| Market | Mode | Better | Equal | Worse | Score cutoff |
|---|---|---:|---:|---:|---:|
| Shallow retreat | maker | 8 | 6 | 13 | .76755406 |
| | taker | 24 | 3 | 0 | .68059280 |
| | mixed | 27 | 0 | 0 | .55228038 |
| Noisy disposal | maker | 12 | 12 | 3 | .79778323 |
| | taker | 0 | 27 | 0 | Always equal |
| | mixed | 11 | 15 | 1 | .79826506 |
| Costly second lot | maker | 27 | 0 | 0 | .44212722 |
| | taker | 6 | 12 | 9 | .79990377 |
| | mixed | 25 | 0 | 2 | .63185867 |

The [log score](metrics.md#what-if-no-opening-was-authorized) on paid labels improves above .59781376 approximately. At $z=.7$ the older records therefore help prediction but reduce the economic score in both active comparisons on Noisy disposal, even with correct ticket inputs. The dealer overweights persistence for that market.

**How the extra lot loses.** All three mixed reversals at the preset persistence halve both news and markout. Each difference concerns immediate orders. If $u$ is immediate availability and $x$ activity, the extra lot’s expected contribution conditional on a bad-exit probability $q$ is
$$
 (3/4)xu\left[g-a-2f-c-3v^2/64-hq\right].
$$
The first ticket is already paid. Given contact the second unit fills with probability $3/4$, incurs a second disposal and adds three squared lots to exposure. The passive close in mixed costs no extra tick.

* On Noisy disposal with high slope, the mistaken cutoff on $q$ is $853/3584$ instead of $93/896$. Only the last decision in each stream can differ. Four equal cues with the first three labels zero give $589/2528$ with history and $37/128$ on restart. The first is below the mistaken cutoff and the second above it. Both exceed the true cutoff. The expected count of extra double orders is $553/8192$ per hour. Each loses $1234575/1294336$ in conditional score, giving an hourly difference of $-8642025/134217728$. Even excluding the risk charge, cash falls by $760725/33554432$.
* On Costly second lot with correct or high slope, the mistaken cutoff is $389/896$ against $71/224$. Across the two streams the earlier funded dates add $3/4$ double requests in expectation. The later dates add $3/8$ and remove $175/8192$. The extra operating cash is $1324449/16777216$ and the extra risk charge $1708749/16777216$. The score falls by $96075/4194304$. This reversal disappears when persistence rises through .81843929 approximately.

**Certifying the cutoffs.** For one stream condition on $k$ stays in its three transitions. Each of the $4{3\choose k}3^{3-k}$ hidden paths has equal conditional probability. Each four-record word given that path has probability $7^H/16^4$ for $H$ correct bits, including the cue probabilities. For each word use only the available prefixes to choose the two tickets, then settle using the actual labels. Average the score difference within each group and multiply by two for the two streams. Call the resulting four numbers $d_k$. The hourly gap is
$$
 \sum_{k=0}^3 {3\choose k}z^k(1-z)^{3-k} d_k .
$$
In 153 cases the coefficients change sign once from negative to positive. Divide by $(1-z)^3$, set $r=z/(1-z)$ and divide again by $r$ to the power of the last negative index. Negative powers with negative coefficients are increasing, and so are the positive powers with positive coefficients. This gives a unique interior crossing. Exact sign tests bracketed each crossing within $10^{-12}$. In 75 cases all coefficients vanish. Four stay strictly negative and nine strictly positive. In the last two cases the second coefficient is negative. Restrict to $[0,1/4]$, $[1/4,1/2]$ and $[1/2,1]$ in turn. Substitute $z=l+(u-l)t$ on each interval and use the [same cubic expansion](metrics.md#which-forecasted-exit-cost-justifies-immediacy) in $t$. All resulting coefficients exceed .00287532, giving eleven strictly positive cases in total.

A forward calculation propagated the four hidden masses after each observed cue and label at $z=0,1/2,13/16,1$. The [calculator](profile.py) then settled the paired orders. The cash and charged differences matched exactly over 1,944 stream evaluations and 60,872 weighted outcomes.

**H10.** Mixed leads all twenty additional comparisons on Slow refill. On Narrow response it leads sixteen times and maker four. On Costly delay it leads sixteen times and taker four. Mixed retains the highest minimum Sharpe in all three markets. In Slow refill the minimum falls from .01521123 to .01399071 per square root second with both slope and volatility low, whatever the markout estimate. All 180 cases have positive edge and all 1,620 certificate checks passed. Slow refill maker with high slope and the other two inputs low needed one repeat. The largest discrepancy fell from 3.14518 to 1.82150 standard errors. All 1,620 accepted comparisons were within 2.758 standard errors. The runs used 24,117,248 paths.

#### When does permission to complete a hedge cost money?

Give the dealer the same pricing estimates with and without the right to buy spot on two successful dates. In the [one-date mandate](metrics.md#what-is-a-second-hedge-date-worth) a missed purchase can still be retried. Both dealers reprice every order in the same mode. Settle each on the original physical book, keeping 65,536 per wallet. The larger menu weakly improves the **forecast** objective in every case. The physical gain less the two exposure charges rose in 162 cases, tied in 75 and fell in six. Maker had 66 gains, twelve ties and three losses. Taker had 27 gains and 54 ties. Mixed had 69 gains, nine ties and three losses. The nine mixed ties occur on Costly delay at high forecast volatility. Selling only one lot makes a second successful hedge impossible.

All six losses occur on Slow refill with high slope and high volatility. The initial client buys two contracts, the first spot purchase fills only one of two, and the internal offset fails. This is the only history where the decisions differ. Its mixed probability is
$$
 P=(3/4)(12/16)(3/4)(15/16)(1/4)(6/16)=1215/32768.
$$
Here the first two factors give contact on the opening, and the third gives full allocation given contact. Maker substitutes $7/16$ for $12/16$ and $8/16$ for $6/16$, giving $945/32768$. The internal order at this history is independent of the first supplier update. The six-tick response therefore persists at the second purchase with probability $(1-1/4)^2=9/16$.

Fix the high volatility estimate $16.5$, giving $\widehat R=1089/128$ per squared lot. Let forecast reach $\hat r$ run from $27/64$ to $3/4$ and forecast markout from one to three. With the response still present, the two late posted orders have respective [incremental values](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#11-neighbours-and-when-to-choose-it)
$$
 (15/16)(161/128)-1/8,\qquad (15/16)\hat r(289/128)-1/8 .
$$
The first wins for $\hat r\le161/289$ including the tie. This requires a forecast slope at least $\log(161/289)/\log(9/16)\simeq1.0167862$ times the truth. On recovery both policies with the additional right choose the first post. With one successful date already used, the restricted dealer must stop.

The true risk allowance is only $121/32$. On recovery the first post adds $1151/512$ in expected score. On persistence the first post gives $-1729/512$ and the deeper one gives $-11689/8192$. The earlier position already requires a sale, so buying one more share adds no sale ticket. Multiply the conditional average by $P$.

| Mode | Extra score with deeper post on persistence | Extra score with nearer post on persistence |
|---|---:|---:|
| Maker | $22406895/4294967296$ | $-443205/16777216$ |
| Mixed | $28808865/4294967296$ | $-569835/16777216$ |

Thus a wrong volatility forecast alone still leaves a positive advantage in this comparison. Adding the high slope error changes which price the dealer offers. At that forecast mixed expects an advantage of $8746785/67108864$ and loses .033965 tick-lots in expectation. For the same fixed orders change only the true recovery probability $p$. The score gain is positive when
$$
 (1151/512)[1-(1-p)^2]+J_6(1-p)^2>0,
$$
where $J_6$ is the signed value of the selected order on persistence, including its negative contribution. The resulting requirements are $p>1-\sqrt{18416/30105}$ for the deeper post and $p>1-\sqrt{1151/2880}$ for the nearer one, about .217871 and .367819. The physical .25 lies between them.

**Checking that no earlier action changes.** For each mode and mandate use the stated ticket map on either side of the switch. Working back from restoration, compare its selected ticket with every feasible alternative followed by the proposed continuation. The only depth-two choice in that continuation is the last hedge on a persistent response. Hence the continuation is affine in $\hat r$ and each current comparison at most quadratic. Markout enters only at the opening and affinely. At each markout endpoint evaluate every gap at the two reach endpoints and midpoint of each piece. If these are $L,U,M$, respectively, use coefficients $L,2M-(L+U)/2,U$ against $(1-t)^2,2t(1-t),t^2$ in fractional distance $t$ from the left. Of 1,560 coefficients, eight vanish at the stated tie and the rest are at least $37515/262144$. This proves the policy on each piece. The continuous calculation is a sensitivity test of the ticket equations. The standard forecast interface uses the three discrete slope inputs.

For both sets of rights, the independent recursion charged fees when the lots actually traded. The physical checks used 166,128 weighted histories across both mandates, 243 mode and forecast cases and three recovery settings. Holding the maps fixed, the internal ticket after a purchase was independent of the first recovery in every case. Of the three recovery reports, only the offer at the last buying date could then change total paid income. Thus mean, raw second moment and charged score interpolate exactly in $(1-p)^2$ between the two endpoint markets. The preset checks verified this interpolation. A further 64 checks over 16,384 weighted histories covered both sides of the reach switch, equality and interior estimates.

**H11.** In twenty additional comparisons per market, maker wins eleven on Residual sale and shares nine with mixed. On Expensive news mixed wins eleven, taker six and maker shares three with mixed. On Costly competition mixed wins fourteen and taker six. Of the 180 new cases, 169 have positive edge and variance. Taker stays out eight times on Residual sale and three times on Expensive news. In the latter market both volatility and markout are high in all three refusals. The 1,969 certificate checks passed. On Residual sale mixed with high slope and markout and correct volatility, the largest discrepancy fell from 3.35519 to .16542 standard errors on the prescribed repeat. The 1,620 accepted comparisons were within 2.679 standard errors. The runs used 24,117,248 paths.

#### When does the rival's capacity change the choice of mode?

At the stated chance $u=1/2$ of a one-lot rival, the highest minimum Sharpe over 27 forecasts belongs to maker, mixed and taker respectively. The last two choices reverse the seven-point result. On Expensive news, taker's refusal removes it from the comparison and mixed's minimum of .00659616 beats maker's .00653683. On Costly competition, mixed's minimum falls from .01095152 to .00826210 per square-root second. Taker takes two and closes immediately at the scheduled exit under every forecast, retaining .01039290.

Vary $u$ while keeping capacity observable before commitment. In the [capacity comparison](metrics.md#when-a-smaller-rival-favours-taking), use the physical reply to each chosen ticket. Conditional on capacity, the forecast solution and the actual gain law are independent of $u$. Given contact and customer size, the raw second gain moment is the square of the conditional mean plus $v^2Y^2$. Charge the attempted message even without contact. Average over size and contact to obtain the mean $m_k$ and raw second moment $N_k$ at capacity $k$. In comparing any two plans use the sign of
$$
 D_{ij}(t)=(m_{i2}+tm_{i1})^2(N_{j2}+tN_{j1})
          -(m_{j2}+tm_{j1})^2(N_{i2}+tN_{i1}),\qquad t=u/(1-u).
$$
Use the cubic coefficient at $u=1$. Plans with no trades at either capacity disqualify that mode. All other conditional means and variances are positive.

* On Residual sale every maker plan beats the mixed plan taking two at both capacities. All four coefficients are positive for all five distinct maker laws. Maker therefore wins the minimum comparison throughout.
* On Costly competition both maker and mixed include the plan posting two at level four against one rival lot and two at level two against two. The four coefficients for taker against that plan are positive, so taker wins throughout.
* On Expensive news order each pair of tickets by increasing capacity. Put $A=((4,2),(4,1))$, $B=((3,1),(3,1))$ and $C=((4,2),(2,2))$. Maker's minimum is the lower of $A,B$ and mixed's the lower of $C,B$. To verify the reduction, group the 27 plans by their two conditional moment pairs. Of eight maker laws, the six beyond $A,B$ each have nonnegative coefficients against $A$ or $B$. Of seven mixed laws, the five beyond $C,B$ each have nonnegative coefficients against $C$ or $B$. $D_{CA}$ has signs $+,+,+,0$ in increasing powers.

Both $D_{BC}$ and $D_{BA}$ have signs $+,+,+,-$. Dividing by $t^3$ on the positive axis gives a strictly decreasing function from positive infinity to a negative limit. Evaluating with rational moments brackets their respective roots in **probability** $u$ by
$$
(.967801323512113,.967801323512114),\qquad
(.969581104554871,.969581104554872).
$$
Mixed's worst plan switches to $B$ first. Mixed leads strictly until the second root. From that root through one, maker and mixed tie. The calculation matched all 243 forecast and mode cases at the original frequency. Replaying distinct laws in the calculator at every eighth and at the four bracket endpoints on Expensive news gave 459 checks on 42,560 weighted histories.

#### Can the observed reply be correct while the opening is wrong?

For each feasible first ticket $A$, let $\widehat R(A)$ be the forecast rival response and $R(A)$ its actual best response. Give the second rule weight $\lambda\in[0,1]$ in the dealer's decision. Keep every estimate entering the dealer's own [ticket score](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#4-policy) unchanged. Maximize
$$
 (1-\lambda)\widehat V(A,\widehat R(A))+\lambda\widehat V(A,R(A)).
$$
The dealer knows the rival's rule to the extent assumed in this comparison. It cannot observe the future order before committing. Evaluate the selected action by $V(A,R(A))$ at physical inputs.

Correcting the entire response rule improves 57 of 243 two-lot plans and leaves 186 unchanged at the preset capacity frequencies. The predicted reply to the originally chosen order differed from the actual one at one or both capacities in 86 plans, only 44 of which improve. **Thirteen plans improve even though both predicted replies to the chosen orders were right.** The error was in the comparison with an order the dealer declined.

For example, on Residual sale with correct slope and high volatility and markout, maker and mixed at capacity two post one at level one. The rival posts $(4,2)$ as expected. For one at level two the forecast reply is $(1,1)$ but the rival would again post $(4,2)$. The two forecast score lines are $1249/2048$ and $(-758269+2858625\lambda)/2097152$. At $\lambda=58207/81675$ they tie and level one wins by menu order. Above the tie the dealer moves to level two. The physical score rises from $159/128$ to $51029/32768$. The one-lot capacity decision stays fixed, so the gain before the report is $(1-u)10325/32768$ tick-lots per hour.

To check the whole interval, intersect the score lines at each capacity separately. Keep intersections at the maximum and check every competing line against the selected one at both ends of each interval. Affinity proves dominance inside. Of 486 conditional decisions, 423 stay fixed, 60 switch once and three switch twice. All 66 switches strictly improve the physical score on this grid. The three double switches all concern Expensive news with a two-lot rival. For instance, with half the slope, correct volatility and high markout, maker and mixed move from $(2,2)$ through $(4,1)$ to $(3,1)$ at $2072/134825$ and $4376/8505$. The lower code wins either tie. This check covered 3,726 lines, 8,102 evaluations at endpoints and ties and 552 intervals. The calculator replayed 61 distinct conditional decisions over 5,600 weighted histories with the unused capacity set to silence.

**Between forecasts the sign can reverse.** On Expensive news mixed, keep slope correct and overestimate both volatility and markout by 25%, so $\widehat v=10$ and $\widehat a=5/4$. Against one lot the dealer takes one throughout. Against two, compare taking one with posting one at level three. Their forecast scores are
$$
 27345/16384,\qquad (390632443+76899375\lambda)/268435456.
$$
The post wins strictly above $264461/354375$. At the cut the IOC wins. Other orders lose at both endpoints and at the cut. For the post, the forecast reply $(2,1)$ would win priority. The actual reply $(4,2)$ leaves the post first. Both tickets therefore fill one on contact irrespective of customer size. At physical probabilities $91/128$ for the IOC and $354375/1048576$ for the post, each hit carries an excessive forecast debit of
$$
 (10^2-8^2)/32+(2\cdot57/64-1)/4=169/128 .
$$
The mistake penalizes the more frequent IOC more heavily. Correcting the rival alone lowers the physical conditional score from $10681/4096$ to $73413821/33554432$. Across both capacities at $u=1/2$ the dealer loses $14084931/67108864$ in score per hour. The two plans reproduced this difference on 280 weighted histories.

**H12.** Fast refill gives maker eleven wins and mixed nine. Firm exit gives taker eleven wins and mixed nine. On Opposite depth mixed wins sixteen times and taker four. Mixed now has the highest minimum Sharpe in all three markets, .00339946, .00637502 and .00191876 per square-root second. On Fast refill, low slope and markout with high volatility reduce maker's minimum to .00199424. On Opposite depth, taker stays out with high volatility and low markout at all three slope estimates.

Of 180 additional cases, 154 have positive edge, eighteen have zero and eight lose. The losses all concern Fast refill taker with high markout. In a silent case the two endowed shares still affect [finite returns](metrics.md#verifying-returns-with-an-endowed-queue-dealer). The six-hour check starts at par and includes the two shares' last price change. The four continuing rates use the trading gain alone. All 1,080 certificate checks passed and all 1,620 simulation comparisons were within 2.687 standard errors without a repeat.

#### How many shares may open if the last customer guarantees only one?

The [missed reduction calculation](metrics.md#what-if-the-early-reduction-never-leaves-the-dealer) tests the original policy after a service change. Now let the dealer know before quoting that at most one share may reach the final date. Keep two opening rights and all original early liquidity. Require restoration on every possible history.

At two executed shares, an early passive order can miss because $w<1$. A wait also leaves two. Require an early IOC for at least one, with the usual one-share cap on a downward offset. With one or zero executed shares every original action remains feasible. Maker must rule out any opening capable of filling two. At either depth the first three removals can all hit the dealer's side, so joining for two has positive probability of filling both. These tests exhaust the choices because timely early IOCs fill their stated quantity. Apply [H12's recursion](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#4-policy) on the surviving actions, charging every attempted order. A blanket one-share opening limit makes a further restriction in taker and mixed.

Across 243 forecasts by market and mode, the original plan can need a second final lot in 130 cases. Requiring a one-share finish changes the opening map in 85. Even under this restriction, in 84 cases the dealer opens two on some path. In each of those 84 the choice improves both expected cash and the physical score over allowing only one opening share. Both quantities tie in the other 159. Granting two final lots again improves the physical score in 92 cases, ties in 113 and reduces it in 38. In 23 of the 38, expected cash increases. The forecast score weakly improves whenever the feasible set grows.

On **Firm exit mixed**, halve all three estimates. With either final guarantee the dealer takes one at depth one and two at depth three. Only a two-share fill changes the early action. Conditional on taking two, the first outside request empties one of the two remaining one-share queues. With two final lots the dealer joins for two at the early date. With one final lot the dealer takes $k$ immediately.

| First request $z$, offset $U$ | Conditional probability | Required plan's early IOC size $k$ |
|---|---:|---:|
| $-1,-1$ | $3/32$ | 1 |
| $-1,0$ | $9/32$ | 2 |
| $+1,0$ | $15/32$ | 1 |
| $+1,+1$ | $5/32$ | 2 |

Let $p_1=25/128$ and $p_2=p_1(25/64)$ be the chances that the posted order fills at least one and at least two. The chance of needing both final lots before observing depth is $(7/16)(1-p_1)=721/2048$. Relative to the required early IOC, the extra expected cash and squared residual shares from joining are
$$
 (p_1+p_2)(U+1-z)-k(U-1-z)+c(p_2-\mathbf1_{k=2}),
 \qquad 4-3p_1-p_2-(2-k)^2 .
$$
Both early orders cost one message. Only full execution saves the final message. The first fill reduces squared inventory by three and the second by one. Average each expression over the four rows and multiply by $7/16$, the chance of a deep, active opening. The two increments are $1311093/2097152$ and $159145/131072$. Holding the orders fixed, the first exceeds $v^2/32$ times the second just when $v^2<374598/22735$. On the [funded grid](metrics.md#how-long-can-the-queue-dealer-keep-trading) the two-share plan scores higher for $v=1,2,3,4$ and lower for five and six. At the preset six the forecast improvement of $29197/65536$ becomes a physical loss of $1553517/2097152$ per hour.

The three menus used 98,348 weighted histories. A second calculation checked the one-share final guarantee by summing the incremental value of each early fill, then comparing all admissible opening orders. It verified the four continuing rates on all 243 restricted plans using 27,044 histories. Replaying the two fixed policies at each of the six news sizes used 864 more histories.

#### Must the size and price code depend on the refill?

Keep both final shares. Compare the normal policy with one which commits to a relative price code and intended size after learning the opening depth, original order, executed shares and first outside request, but before using the offset $U$. At the actual book convert the code to its monetary limit. Clip an intended two-share IOC to one if $U=-1$. Thus both policies still use the delivered touch. Only the first may revise its desired order in response to the offset.

For each opening, group reports with the same available information. For each candidate early order average its forecast score over the group's offsets with their conditional queue probabilities, including the clipping rule. Take the first maximizer, then optimize the opening using these values. Allowing a decision for each offset improves the forecast score in 117 of 243 cases and ties in the rest. At actual probabilities it wins 72, ties 122 and loses 49. Only six opening maps change. Holding the original opening fixed in both calculations gives 76 wins, 122 ties and 45 losses.

On Firm exit mixed take high slope and markout and correct volatility. Both policies take one at depth one and two at depth three. The only differences occur after $z=+1$. The following values exclude the common opening proceeds.

| Depth, offset | Conditional chance given depth and activity | With offset choice / committed code | Forecast scores | Physical scores |
|---|---:|---|---|---|
| $1,+1$ | $5/32$ | Improve for one / wait | $1/8,\ 0$ | $-1/8,\ -1/2$ |
| $3,0$ | $15/32$ | Improve for one / take one | $-21/16,\ -11/8$ | $-33/16,\ -15/8$ |

In either case, given $z=+1$, the offset is zero with probability $3/4$ and one with probability $1/4$. At depth three and offset zero, improving two ties improving one in the forecast, so one wins. Weight the physical differences by the second column, activity $7/8$ and the depth probabilities. The physical advantage per hour is
$$
 u\,105/2048-(1-u)\,315/4096 .
$$
It is positive only at $u>3/5$ and equals $-105/8192$ at the preset. The value of using the offset can therefore change sign with the frequency of shallow books, even with an unchanged opening rule.

The same actions hold strictly at forecast reach $125/512$, $5.95\le\widehat v\le5.97$ and $1.49\le\widehat a\le1.50$. For any fixed policy the score is affine in $(\widehat v^2,\widehat a)$. At each corner check every distinct reachable early deviation under the selected opening, then every other opening with its own optimal continuation. Collapse requests that clip to identical instructions on every possible offset in their group. All 268 corner gaps were at least $391/2621440$. Each competing fixed policy is bounded at the corners by the best continuation there, proving the strict inequalities throughout the rectangle. The reversal survives removal of the size tie.

The independent queue calculation matched 162 opening distributions and checked 12,150 conditional score calculations. Replaying the original, committed and fixed-opening plans required 109 distinct decision maps and 25,700 weighted histories. The depth threshold also matched 24 calculator evaluations covering both policies at true and high slope on six frequencies including .599, .600 and .601.

**H13.** Mixed wins all twenty additional comparisons on Thin sample. On Early buyer it wins ten, taker wins four and they share six. On Wide concession maker wins one, mixed wins nine and they share ten. Mixed still has the highest minimum Sharpe across all 27 forecasts in each market. Its minima are .00656574, .00430067 and .00421544 per square-root second respectively. Of 180 additional cases, 172 have positive edge and variance. The eight exceptions are Wide concession taker with high estimated volatility, where the dealer declines both opening reports. The 1,972 certificate checks passed and all 1,620 simulation comparisons were within 2.833 standard errors on the first attempt.

#### How much accuracy does the funding calculation need?

Keep the [actual payment](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#4-policy) capped at three ticks and rounded to the nearest $1/32$ with ties to even. Change only how the dealer prices that liability in advance. Compare the exact payment rule with three approximations, using the same forecasts of all other quantities. Each candidate includes the opening and its reduction if filled. All scores below include the cost of an unsuccessful instruction.

On the 243 market, mode and forecast cases, omitting rounding changes three plans. All three occur on Thin sample taker with low volatility and markout, one for each estimated slope. On the eight-lot report, after taking two the correctly rounded forecast makes immediate reduction and waiting tie. Waiting wins the tie. Ignoring rounding favours reduction. Evaluated on the actual market, waiting gives up $175/512$ in score per visit before observing volume. The dealer underestimated the charge for carrying the second contract through the shock.

Ignoring the cap changes 28 plans. Of those, 25 lose forecast score when evaluated with the correct payment and three tie. The correct rule improves the **physical** score in eleven and lowers it in seventeen. Ignoring both rounding and the cap selects the same 243 plans as ignoring the cap alone on this grid. This coincidence disappears between grid points.

**A bound between forecasts.** Keep the three slope estimates. Vary volatility and markout continuously from half to one and a half times their true values. Conditional on the earlier volume, fix a complete ticket $T=(i,y,j)$ with requested size $y$ or silence. Denote expected filled residual by $E[q]$ and its second moment by $E[q^2]$, including zero on a miss. For $s=\widehat v^2$ and $a'=\widehat a$, its score under any one funding rule is
$$
 L_T(s,a')=C_T-E[q^2]s/32-E[q]a'.
$$
Here $C_T$ sums the opening concession, early price, funding debit, final crossing cost, both execution fees and all messages under the forecast contact probabilities. The funding debit uses the sample only if that trade occurred. The two slope coefficients are independent of the funding calculation.

For each exact winner $A$ and approximate winner $B$, intersect the two sets of inequalities against their respective menus with the forecast rectangle in $(s,a')$. Include silence first and then increasing price, size and reduction code. A comparison against an earlier action must be strict. First take closed inequalities. A strict comparison can hold somewhere on the intersection exactly when it holds at the average of its distinct vertices, since its gap is nonnegative and affine. Testing the average thus handles segments and singletons too. On a nonempty region the supremum of $L_A-L_B$ under the exact funding rule occurs on a maximizing face of the closure. Test the average of that face's vertices for attainment with the same tie rule.

| Approximation | Nonempty regions | Different decisions | Largest conditional forecast score forgone, tick-lots per visit |
|---|---:|---:|---:|
| Omit rounding | 219 | 72 | $91/4096$ |
| Omit cap | 193 | 56 | $91/256$ |
| Omit both | 245 | 108 | $3367/9216$ |

These are attained bounds on the loss in the objective used for pricing, conditional on the report. They assign no probabilities to regions. The following witnesses use Wide concession with high slope and correct markout.

* In mixed after one earlier lot, post two at level one. The first sample mean is 26, so $F_0=35/32$ and the debit after immediately reducing one is $11/32$. With contact probability $91/128$, the score of reducing over waiting is $91(3s+32a'-253)/4096$. Without rounding replace 253 by 254. At $s=74$, the approximation chooses to wait on equality. The exact rule gains $91/4096$ in forecast score. In the actual market $s=49$ and reducing instead of waiting **costs** $3367/2048$ conditional on this report.
* In maker after eight earlier lots, post one at level one and wait. The raw debit is $253/72$, the rounded uncapped debit $7/2$ and the actual debit three. With $s=7120/91$ for the uncapped calculation or $63716/819$ when both operations are omitted, the approximate ticket ties silence at zero. Silence wins. The exact rule selects the post and gains its contact probability $91/128$ times the excess unit debit, giving the last two bounds.

A separate calculation rebuilt the affine scores from executed cash, reweighting contact and miss probabilities at the changed slope. It verified 7,128 coefficients. Intersecting all pairs of boundary lines and testing feasibility reproduced all 657 regions and 2,636 vertex occurrences. This checks the entire stated rectangle for each slope, with no interpolation of an optimized policy between slopes.

#### Can more frequent mistakes in the volume report raise the physical score?

Apply the [binary volume report](#how-reliable-must-the-volume-report-be) to each forecast. Give the opposite label independently with probability $\delta\in[0,1/2]$. Reveal the true earlier volume after commitment and before reduction. For label $n$, opening $A$ and prior probabilities $\pi_1=u,\ \pi_8=1-u$, compare
$$
 (1-\delta)\pi_n V_n(A)+\delta\pi_{9-n}V_{9-n}(A),
$$
where $V$ uses the forecast and its best continuation given the actual volume. Division by the label probability leaves the winner unchanged. For physical valuation substitute the actual conditional scores of these same orders and sum over labels.

Perfect disclosure beats the uninformative label in forecast score in 108 cases and ties in 135. On physical scores it wins 90, ties 138 and loses fifteen. For 23 cases some intermediate error probability beats perfect disclosure. In eight it beats both endpoints. All eight occur on Wide concession with high forecast volatility, five in maker and three in mixed. Taking $\delta=1/32$ suffices for all eight.

For example, in maker with high slope and volatility and correct markout, posting one at level one and waiting scores $8005/16384$ and $-5827/16384$ in the forecast at actual volumes one and eight. The physical scores are $7575/4096$ and $4117/4096$. The higher label always selects silence. With prior $1/4$ on one lot the lower label gives the post forecast contribution $(8005-25486\delta)/65536$. Submit only below $8005/25486$. At equality silence wins. The physical contribution below the switch is $(7575+4776\delta)/16384$. It rises from $7575/16384$ at perfect disclosure to $8769/16384$ at $\delta=1/4$, then falls to zero at the switch. Eight earlier lots occur three times as often, and their orders remain profitable despite the dealer's adverse forecast.

Intersect the candidate score lines for both labels, retaining ties at the maximum. Check the selected lines against each alternative at both ends of each interval. Evaluate physical scores at ties and both one-sided limits, since the chosen actions can have different actual values. This gave 7,140 inequalities over 710 label and interval combinations. A separate signed ledger verified 1,215 ticket settings against 18,960 weighted histories. The advantage of the noisy report depends on using the specified mistaken forecasts. A dealer optimizing under the physical law can always reproduce that report by independent randomization.

**H14.** On Balanced fees mixed wins fourteen of the twenty additional comparisons, maker one and the two share five. On Costly second fee taker wins eleven, mixed two and maker shares seven with mixed. Mixed wins all twenty on Scarce refill. The best minima stay with mixed, maker and mixed jointly, and mixed respectively. The five silent cases are all Balanced fees taker. The other 175 have positive edge and variance.

On Costly second fee taker with high slope and markout and low volatility, the largest discrepancy fell from 3.21907 to 1.69425 standard errors on the prescribed repeat. All 1,620 accepted comparisons were within 2.757 standard errors. The checks used 24,117,248 paths and passed 895 certificate comparisons. A separate calculation debited the customer fees paid in cash, interim D purchases and actual final replacement of missing D. It recovered the same operating income without booking a second expense for the mark of a surrendered token.

#### Can a better chance of replacing the fee unit rescue a mistaken opening?

Keep the [two customer orders](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#4-policy) and terminal restorations. Compare H14 with a dealer that cannot replace D between customers. Both optimize the first bid and can use either fee currency on each bid. In the second recursion restrict the intermediate action to skipping. An opening fill still consumes the elected currency. Solve the final customer at the actual remaining balance.

Access to a conversion improves forecast score in 137 of 243 cases, ties in 106 and changes the opening in 112. On physical score it wins 108, ties 106 and loses 29. In 29 of the wins the higher score comes with less cash. These are differences per funded visit before the customer arrives. A dealer with the correct forecast can always decline the extra order.

First hold each plan fixed at its estimated orders with the original refill input $b=3/4$. Change the physical chance $b$ of filling a D post. An interim post is used at most once, so expected cash, its raw second moment and score are affine in $b$. Compute each at zero and one. For the physical score difference, 106 pairs tie throughout, 46 favour access throughout and 89 switch from a loss to a gain at 25 distinct cutoffs. Two still lose at $b=1$. The 972 evaluations included the original market, both endpoints and the policy without interim access. They covered 13,708 weighted histories.

**The two persistent losses.** On Costly second fee maker and mixed, overestimate both slope and markout by half with volatility correct. Both dealers post two at level one. The restricted dealer pays cash and keeps both D. H14 pays in D, attempts replacement only at the low midpoint and posts for the second customer only if a D is available. After a first fill the second bid posts at level two for as many lots as there are D, up to two. A first miss leads to the same second order under both policies.

Let $p=105/128$ be the first contact probability, $z=pr$ the second, $c=1/8$, and define
$$
 J_1=7-a-5/8,\qquad J_2=2(7-a)-12/8-c .
$$
The second customer pays eleven ticks against the mark and each spent D must be replaced at four. The stock shock charge rises by $5/8$ or $12/8$ from the two shares already held. The cash opener needs an extra final replacement message if the two-lot second order fills. The D opener needs that message even if its second order misses. This explains the single $-c$ in $J_2$.

After taking the first fee in D, the incremental value of a conversion at midpoint $\ell$ relative to skipping is
$$
 U(\ell,\rho)=-c\,\mathbf1_{\rho>0}
 +p_\rho[4-\ell-\mathbf1_{\rho=2}+zJ_1-c],
 \qquad (p_0,p_1,p_2)=(0,b,1).
$$
On success the dealer saves a replacement at four and can send the one-lot second bid. The difference in score against paying cash first is
$$
 p\left[2-zJ_2+\frac{U(2,\rho_L)+U(5,\rho_H)}2\right].
$$
The two-tick saving is $2(5-4)$. Before any conversion the message for final D restoration offsets the cash opener's message for the second bid. Use $r=225/256,a=3$ for physical value and $r=(15/16)^3,a=9/2$ for the forecast. For $(\rho_L,\rho_H)=(1,0)$ the physical difference is $(-146363910+118586475b)/67108864$. Its zero lies above one.

**Now disclose the true refill probability before the opening.** Retain the other forecast errors. For each first bid and pair of conversion roles, solve the last bid at each balance. The forecast score is affine in $b$. Keep the interval where each such line beats all others, breaking equalities in the order of the [policy](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#5-algorithm). On the two cases above the maximizing choices are as follows.

| Mode | First range | Intermediate range | Final range |
|---|---|---|---|
| Maker | Pay cash through $2883322/13179945$ | Pay D and post only when cheap through $524288/597033$ | Pay D and post at either price |
| Mixed | Pay D and cross only when cheap below $8985641/13179945$ | Pay D and post only when cheap from that cut through $524288/597033$ | Pay D and post at either price |

At high refill probability the physical advantage becomes $(-74902275+77298795b)/33554432$. Access wins strictly at $b>237785/245393$, about .969. Merely counting a fill on the old low-price rule would miss the new high-price order. Across all 243 cases, 47 have both a positive and a negative difference somewhere in $[0,1]$. None loses throughout. The calculation compared 7,533 lines. Checks at switches, endpoints, physical score zeros, the preset and intervening midpoints gave 1,607 calculator evaluations on 24,808 weighted histories.

#### When does choosing a different fee currency increase the risk bill?

Retain the interim book. Compare a separate election on each bid with the better forecast score from two standing instructions, cash only or D only. Choose cash if the scores tie. Keep the choice of price, quantity and replenishment. On the 243 cases, separate elections improve the forecast score 110 times and tie 133 times. The physical score improves 58 times, ties 133 times and falls 52 times. In 43 of the 52 losses cash actually rises. All 729 plans reconciled to the two wallets on 10,434 weighted histories.

On **Scarce refill taker**, write $A=\widehat a$ and $S=\widehat v^2$. The table gives the only plans required for the maxima over $3/2\le A\le9/2$ and $4\le S\le36$. Immediate orders do not use the slope. Following an opening miss, each of the first three plans takes two for D. A replacement here means crossing for one D after a first fill.

| Opening | Replacement after a fill | Second customer after a fill | Forecast score |
|---|---|---|---|
| Two for cash | None | Two for D | $(22033-3840A-465S)/1024$ |
| One for D | At either price | Two for D | $(36386-5760A-525S)/2048$ |
| One for D | Only when cheap | Two for D if replaced, one otherwise | $(541256-84960A-7275S)/32768$ |
| Skip | None | Two for D | $(1588-240A-15S)/128$ |
| Skip | None | One for D | $(2992-480A-15S)/512$ |

For a fixed map sum the settled gain with markout set to zero in the cash equation. Subtract $A E[q]+S E[q^2]/32$ for total stock $q$ at the revision. Each line follows by weighting fills by $x=15/16$ and the low conversion price by $3/4$. A miss leaves the wallet full, so a common late maximizer suffices at both midpoints. There are five late choices with a full wallet. After a fill, for each midpoint count pairs of an allowed conversion and a late ticket. Cash leaves five choices. Paying one D gives four without conversion and five with it. Paying two D gives three and four respectively. This yields
$$
 5+2\cdot5\cdot5^2+5\cdot9^2+5\cdot7^2=905
$$
maps. Restricting the menu to either standing instruction leaves $57+105-1=161$, counting complete silence once. The first row requires changing currency. Compare its five-row maximum with the maximum of the last four rows.

For each proposed winner intersect its inequalities against the other displayed rows with the rectangle. At every vertex compare against all eligible maps, which suffices by affinity. The five-row and four-row comparisons used twelve and ten distinct vertices respectively, giving 12,470 checks. The calculator reproduced all 905 maps' coefficients on 12,876 weighted outcomes. The first row wins strictly just when
$$
 128A+27S<512 .
$$
At equality the smaller opening in the second row wins the tie. The first row's region is the triangle with vertices $(3/2,4),(3/2,320/27),(101/32,4)$. Throughout this triangle the second row is the best standing plan.

Why can the gain in cash be misleading? Conditional on a first fill the larger order earns $2(11-5)-11=1$ more before resale. It also avoids spending $(3/4)3+(1/4)6+1/4=4$ on D and the submission. The extra share costs one tick to sell. The increase in squared stock is three before the second customer and seven if the second trade fills. Multiply by first contact to obtain
$$
 \Delta\mathcal J=x[4-a-(3+4x)v^2/32].
$$
At the actual $a=3,v=4$ the larger order earns $15/16$ more cash but loses $285/128$ in score. With half the volatility forecast, the estimated advantages are $795/512$ at half markout and $75/512$ at correct markout. In both cases the forecast values the extra stock too cheaply.

**H15.** On Late B turnover maker wins eleven of the twenty added comparisons and shares nine with mixed. On Early A sale maker wins four, mixed five, taker two and maker and mixed share nine. On Expensive residue mixed wins ten, taker nine and maker and mixed share one. Sixteen taker cases on the first two markets send no order at high markout. The other 164 have positive edge and variance.

Two mixed cases needed a repeat. On Late B turnover with high slope and volatility and correct markout the largest discrepancy fell from 3.38863 to .09769 standard errors, rounded up. On Expensive residue with low slope, high volatility and low markout it fell from 3.18005 to 1.89339. All 1,620 accepted comparisons were within 2.960 standard errors. The checks used 24,641,536 paths and verified 884 certificate comparisons.

#### Can a second authorized sale change the safest mode choice?

Choose a mode before the [H15 allowance](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#3-formal-problem) arrives. Maximize the minimum physical Sharpe over the 27 forecasts, requiring positive edge and variance at every forecast. The desk will see its actual allowance before bidding. On Early A sale expanding the seven forecasts to 27 brings mixed into a tie with maker at the preset. The two minima fall from .00923155 and .00919644 for maker and mixed respectively to .00916278 per square-root second. The explanation depends on $p$, the chance of two sale permissions.

For each mode and forecast compute the conditional mean and raw second moment of cash at each allowance. As in the [correct-forecast calculation](metrics.md#when-does-the-second-permission-change-the-mode), each pair of moments mixes linearly in $p$. For plans $i,j$ write
$$
 D_{ij}(t)=(m_{i1}+t m_{i2})^2(N_{j1}+tN_{j2})
           -(m_{j1}+t m_{j2})^2(N_{i1}+tN_{i2}),\qquad t=p/(1-p),
$$
where $m,N$ denote those conditional moments. The squared means in the two variances cancel on cross multiplication. For positive means and variances a positive sign favours $i$. At $p=1$ compare the cubic coefficients. Every nonsilent row has strictly positive mean and variance at both endpoints, hence throughout. In the first two markets taker is silent at high markout for every $p$.

The following rows suffice to reproduce the extrema. Use the two-lot policy and all its contingent sales. L, T and H denote low, true and high estimates in slope, volatility, markout order. The two order columns give the A and B purchases in that order. A number alone is a far post in lots, “take” crosses the ask and zero skips.

| Market and row | Mode and estimates | One permission | Two permissions |
|---|---|---|---|
| Late B turnover L | Maker or mixed LLH | 0, 1 | 0, 2 |
| Early A sale A | Maker LLL or mixed LLT | 2, 1 | 2, 2 |
| Early A sale B | Maker or mixed LLH | 2, 0 | 2, 2 |
| Early A sale C | Mixed LLL | take 2, 1 | take 2, 2 |
| Expensive residue F | Mixed LLL | take 2, 2 | take 2, 2 |
| Expensive residue G | Mixed LLH | 2, 1 | 2, 2 |

**Late B turnover.** Of the five maker and six mixed moment vectors, each mode attains L and every other vector has four strictly positive coefficients against it. The modes tie for the best minimum for every $p$.

**Early A sale.** Maker has seven vectors and mixed eleven. Every remaining maker vector has nonnegative coefficients against A. Every remaining mixed vector has nonnegative coefficients against at least one of A, B and C. Thus the two floors are the smaller of A and B, and the smallest of A, B and C respectively.

| Difference | Signs by increasing power of $t$ | Open interval for the crossing in $p$ |
|---|---|---|
| $D_{BA}$ | $+,-,-,0$ | $(.351003369600154,.351003369600155)$ |
| $D_{CB}$ | $-,-,-,+$ | $(.735781386241475,.735781386241476)$ |
| $D_{CA}$ | $-,-,-,+$ | $(.763871620164492,.763871620164493)$ |
| $D_{GF}$ | $+,+,-,-$ | $(.549257444600378,.549257444600379)$ |

The first polynomial decreases for positive odds. Dividing the next two by $t^3$ gives increasing functions. Dividing the last by $t$ gives a decreasing function. Substitution at the indicated rational endpoints gives opposite signs in each row. The maker floor changes from A to B before C reaches either one. Maker therefore wins alone up to the $C,B$ crossing, exclusive. Mixed ties from that crossing onward. Crossing for two A when the news charge and markout are both underestimated is most costly to this comparison when B must compete for a single sale.

**Expensive residue.** Each of the other eleven mixed vectors has nonnegative coefficients against F or G. F gives the floor below the $G,F$ crossing and G above it. Maker HLL has four negative coefficients against F. Maker LLL has signs $-,-,-,0$ against G. Taker LLL has four negative coefficients against both. At $p=1$ the lowest of all fourteen maker values equals G. Thus mixed wins strictly until certainty of a second sale, when maker ties. With correct estimates taker instead leads below about .079797728. Replaying a representative of every distinct vector within each mode at all eighths and both ends of the relevant brackets gave 792 calculator checks on 39,808 weighted histories.

#### Does deferring the allocation always pay?

Compare [the binding split](metrics.md#choosing-which-asset-can-use-the-last-sale) with H15 at the same estimates and in the same mode. Each can choose the opening pair and see both fills before the first sale. Only H15 can defer assigning the remaining authority until the second turnover report. In 243 comparisons H15 wins 158 and ties 85 on forecast score. On physical score it wins 137, ties 85 and loses 21. In nine of those losses H15 earns more cash. The independent calculation priced 26,892 openings, tested 61,236 pairs of contingent continuations and reconciled 23,008 histories for 486 plans.

Each conditional score difference is fixed once the initial allowance is known. Mix the two differences with weights $1-p,p$. Nineteen comparisons switch sign inside the interval, at ten distinct probabilities. At both endpoints, each switch and $1/16384$ to either side, 95 comparisons on 9,600 paid histories confirmed the change while all forecast advantages stayed positive.

For instance on **Expensive residue mixed**, set the estimates to $(3\kappa/2,3,1)$ and leave the physical news scale $v$ variable. Both dealers take two A and post two B far for either allowance. The sales differ only after both fill, with probability $x^2hr=33075/65536$. H15 holds all four lots for the later report. The other dealer sells one B early and assigns any remaining unit to B.

* With one permission the pooled desk saves $(6+8)/2=7$ in expected outside discounts. Selling B early saves four. The number of messages is the same.
* With two permissions the pooled desk saves fourteen. The binding split saves four on the early sale and eight with probability one half, and needs an extra message costing $1/8$. The conditional cash advantage is $49/8$.
* The squared exposure through news rises from $2^2+1^2$ to $2^2+2^2$. The forecast charges $27/32$ for the difference. The physical charge is $3v^2/32$.

Thus the physical score advantage is
$$
 \Delta\mathcal J=\frac{33075}{65536}\frac{96+100p-3v^2}{32}.
$$
For $v=6,7,8$ the pooled plan wins above $p=3/25,51/100,24/25$ respectively. At the preset $p=3/4$ increasing news from six ticks to eight reverses the preference while increasing neither plan's expected cash. Both continue to earn a positive score there.

**Keep the option to decline.** The binding plan's physical score is
$$
 \mathcal J_{\rm split}=(19444332+7168224p-194369v^2)/2097152.
$$
The constant and slope come from cash at the two allowances. The squared news coefficient is the same at both because that plan sells one lot before news whenever either book fills, selling B when both fill. Adding $\Delta\mathcal J$ gives the pooled score. For integer $v\le5$ the pooled plan wins throughout. For $9\le v\le10$ the split wins throughout. At $v=11$ the split beats zero only above $4074317/7168224$. From twelve ticks through 32 decline both, even though both cash means stay positive. This compares the two plans chosen with the original estimates against silence. A dealer able to change the estimates could choose other orders.

Replaying 105 combinations of news and allowance probability, including all three score crossings between the plans and nearby points, gave 9,344 physical histories. The largest conservative monthly wallet requirements were 58,243 in A and 61,119 in B. Separate evaluations of the two score expressions at the endpoints, preset and around their zeroes gave 201 checks.

**H16.** On Costly deadline maker wins thirteen of the additional twenty comparisons, mixed two and both share five. Mixed leads all twenty on Responsive pair and taker leads all twenty on Fleeting exits. The choices by highest minimum Sharpe remain maker, mixed and taker. The maker minimum on Costly deadline falls from .00294430 to .00275813 per square-root second when all three estimates are high. All 180 new cases have positive edge and variance. The 1,620 comparisons were within 2.477 standard errors over 23,592,960 paths with no repeat. The 1,260 certificate checks passed. A separate ledger priced both entries and all early and final reductions at the actual gross limits, charging submitted tickets on misses too.

#### Can more reliable reversals leave more stock risk?

Hold the selected [H16 orders](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#4-policy) fixed while varying the physical probability $u$ of filling each attempted early reversal. Both confirmations still come **after** both decisions. Conditional on buying $n$ A and selling $k$ B, let $y,j$ be the amounts requested for early reversal, both zero on later intake. Put $D_0=n-k$. Independent whole fills give
$$
 H(u)=E[(Q_A-Q_B)^2]=Q+Ru-Su^2,\qquad
 Q=E[D_0^2],\quad R=E[y^2+j^2-2D_0(y-j)],\quad S=2E[yj].
$$
The joint fill probability $u^2$ enters because both reversals cancel some common exposure. In contrast the mean cash is $A+Bu$. Use the cash with both requests missing for $A$, still paying for the orders. At the interim relative level $w$ every successful share saves the difference of the exit discounts and removes the remaining relative drift. Each fully reversed side also saves a final ticket. Hence
$$
 B=E\left[(y+j)\{\ell-e+d(1-\eta)w\}
       +c(\mathbf1_{y=n>0}+\mathbf1_{j=k>0})\right].
$$

Across all 243 plans, $B>0$ and the physical score $A+Bu-v^2H(u)/16$ is positive and strictly increasing at the preset news scale. It suffices to check its value and derivative at zero because $S\ge0$. In 228 plans exposure peaks strictly inside at $R/(2S)$. The other fifteen have $R\le0$ and exposure never increases. The formulas agreed with 1,119 calculator evaluations on 157,392 weighted histories, including both endpoints and each interior maximum.

**A participation boundary.** Keep the orders and forecasts, now allowing actual news $v$ to vary from one to 32 ticks. Write the physical score as $a_0+a_1u+a_2u^2$. It is positive at both endpoints and strictly negative somewhere between exactly when
$$
 a_0>0,\quad a_0+a_1+a_2>0,\quad
 a_1<0<a_1+2a_2,\quad a_1^2>4a_0a_2 .
$$
These conditions put the minimum inside and below zero. They hold in 596 of 7,776 plan and news combinations. In 39 of those the original absolute news estimate is still within 50% of the new physical scale. This stress on the execution probability and physical news is separate from the unchanged-market grid above.

For **Responsive pair taker** keep the original six-tick news estimate, now half the physical twelve. The original plan starts on a negative relative level and buys two A, then attempts to sell two B. If flat it can also start at the second negative report. With a first-date double fill it attempts two reductions on each book at $w=1$ only. After a B miss it tries to sell one A at $w=-1$ and two otherwise. Averaging the above terms with $x=7/8$, $\rho=1/2$ and the two signed transitions gives
$$
 32768(A,B,Q,R,S)=(53791,38080,5600,9408,12544).
$$
The physical score times 32768 is $3391-46592u+112896u^2$. Its two zeros lie in $(.094351433171455,.094351433171456)$ and $(.318346979526957,.318346979526958)$ by opposite signs at the stated rational endpoints. Between them this installed plan is worse than declining, even though expected cash stays positive.

**What if the trader knows the new fill probability?** Throughout $1/5\le u\le1/3$ reoptimizing with the six-tick forecast still selects the same reachable actions. Correcting news to twelve eliminates the late start. After a first-date double fill the dealer waits with the matched position. After a B miss it tries to sell both A at every interim report. Its score is $33/64+(1855/2048)u$. At $u=1/4$ the two programs compare as follows.

| News estimate | Expected cash | Expected squared mismatch | Forecast score | Physical score |
|---|---:|---:|---:|---:|
| Six | $63311/32768$ | $7/32$ | $47183/32768$ | $-1201/32768$ |
| Twelve | $12127/8192$ | $21/256$ | $6079/8192$ | $6079/8192$ |

To certify this interval solve the last entry first. At $w=-1$ the six-tick forecast gives $55/512$ and the twelve-tick forecast zero. Both give zero at the other levels. This prices the fallback on a first-date miss. For each proposed A size $n$ there are $(n+1)^3$ maps for the A-only inventory, one choice at each next level. With proposed B size $k>0$ there are $[(n+1)(k+1)]^3$ additional maps for a B fill. Choose a pair of maps, one for each possible B outcome. Count waiting once. This gives
$$
 1+\sum_{n=1}^2(n+1)^3\left(1+\sum_{k=1}^n[(n+1)(k+1)]^3\right)=26063
$$
programs per opening level and forecast. For each compare its quadratic forecast score to that of the proposed winner at both endpoints and at any interior minimum of the difference in favour of the winner. The least margins over all other programs are $7/5120$ and $35/1024$ respectively. This counts 156,378 programs including the winners. The calculator checked 24 fixed decisions at different probabilities and fourteen reoptimized plans, including both sides of the upper root, on a combined 5,706 weighted histories.

#### What does a second reversal ticket buy?

Allow just one submission at the interim reduction window. Choose either book and size after seeing $w$. Retain all terminal orders and let both dealers reoptimize intake. This differs from [fixing a size before seeing the report](metrics.md#what-is-the-second-flexible-reversal-worth). At the original physical markets two tickets give higher forecast score, physical score and cash in all 243 comparisons. Expected squared mismatch rises in 88, stays equal in 86 and falls in 69. The A decision table changes seventeen times and the B table 42 times. The independent calculation repriced 14,580 A choices, 23,328 B choices and 29,889 reversal choices, matching the ledger over 72,216 histories of 486 plans. The largest monthly cash requirement was 45,687.

For **Fleeting exits**, take each of the 54 maker and mixed forecasts. Hold these absolute estimates fixed. Both desks choose the same pair of opening levels $i,j$ for that forecast. The pairs $(2,2),(2,1),(1,1),(0,0)$ occur six, four, seventeen and 27 times respectively. The first-date double fill has probability $P_* = P_iP_j/4$ since entry then requires $Z_0=-1$. Both sides trade two. Only after this outcome can the interim orders differ.

These choices hold for $0\le\rho<1$. Compare every chosen action with all alternatives at zero and one half. The terminal expectation and reversal maxima use the fixed conditional mean $w/4$ of the final level. With these and the last entry fixed, the first completion differences are affine in $\rho$. The same then holds for the opening differences. The chosen action agrees at both tests and twice the half-point gap less the zero-point gap is nonnegative, allowing a tie in the limit at one. Identically zero differences retain the original tie rule. This checked 16,686 inequalities, including comparisons with the chosen action itself.

At $w=-1$ both wait. At $w=0,1$ H16 tries to reverse both pairs of shares and the restricted dealer tries only B by the size tie rule. The extra A ticket adds
$$
 -1/8+(1/8)[1/8+2(4+39w/4)]=(57+156w)/64
$$
to expected cash. The expected squared mismatch rises from $4u$ to $8u(1-u)$, an increase of $3/8$ at $u=1/8$. The conditional masses of these two levels are $(1-\rho)/2$ and $(1+2\rho)/8$. Weighting the two cash savings and the extra news charge gives
$$
 \Delta\mathcal J=\frac{3P_*}{1024}
 [294-5v^2+(132+2v^2)\rho].
$$
Both tickets win through seven ticks of physical news. At eight, nine, ten and eleven ticks they win above $1/10,37/98,103/166,311/374$ respectively, with equality at the thresholds. From twelve through 32 the one-ticket plan wins. This compares plans based on unchanged estimates. Extra capacity itself can always be left unused.

Check participation separately. At eight ticks and $\rho=1/10$ both maker plans with the original low estimates score about $-.36733$. Neither beats declining. For a positive example use mixed with $(3\kappa/2,9/2,3)$ at actual $(\kappa,9,2)$. At $\rho=0$ the one-ticket score is $1360150693/536870912$ against $1321789093/536870912$ with two, despite lower cash. Both score $8512853729/3288334336$ at $37/98$. At $1/2$ the two-ticket score leads by $3110400/134217728$.

For one representative of each opening pair, the comparison checked all integer news scales at persistence zero, one half and three quarters, plus all crossings and $1/16384$ either side. The 432 comparisons covered 139,968 histories. A further fifteen checks on the mixed example covered 4,860 histories with both scores positive.

**H17.** Mixed wins all twenty added comparisons on Rising margin and taker all twenty on Reliable contact. On Volatile close mixed wins nine, taker one and maker and mixed tie ten times. All 180 cases have positive edge and variance. The 1,620 simulation comparisons were within 2.960 standard errors over 23,592,960 paths without a repeat. The 1,260 certificate comparisons passed. The [earlier enumeration](metrics.md#checking-the-interest-receipts) also checks the one-lot cap. The results below use two lots.

On Volatile close the worst maker Sharpe falls from .01872017 to .01858987 per square-root second and the mixed minimum from .01895868 to the same .01858987. Both attain it at high slope, low volatility and either low or correct markout. Taker stays at .01826571. A commitment based on the seven estimates would select mixed alone. The larger set admits either maker or mixed.

#### Does the direction of the next customer change the preferred mode?

Let $p$ be the chance the second customer needs the same side as the first. Give each dealer this probability before deciding whether to accept the first order. Keep the three other estimates on the grid and choose the mode with the largest minimum physical Sharpe. The first appointment still cannot reveal the second direction. Denote maker, taker and mixed by M, T and X in this table. A pair or triple of letters means a tie.

| Market | Start at $p=0$ | Boundary in increasing order | At boundary | Just above |
|---|---|---|---|---|
| Rising margin | T | $r_1$ | TX | X |
| Reliable contact | T | $r_2$ | MTX | MX |
| Same | | $1526/5137$ | T | T |
| Same | | $786662/1475857$ | MX | MX |
| Same | | $63892/95955$ | T | T |
| Volatile close | MX | $1438/16529$ | T | T |
| Same | | $r_3$ | MTX | MX |

Each last result continues through $p=1$. The three continuous crossings, in table order, have open brackets
$$
 (.087954636229592,.087954636229593),\quad
 (.273159657065816,.273159657065817),\quad
 (.165172653412120,.165172653412121).
$$

**Why four changes occur without a Sharpe tie.** Given a confirmed first receipt, the [second decision](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#4-policy) knows the direction. Every first action therefore has an affine forecast score in $p$. The four changes below occur when two of these scores agree. In each case a forecast with all three inputs halved attains the relevant mode minimum on both sides. The score gap is new action less old action, conditional on the opening report. At equality H17 first prefers silence, then a smaller improvement index and then the smaller size.

| Market and mode | Initial contracts | Old to new | Forecast score gap | Limiting minimum Sharpe before and after |
|---|---:|---|---|---|
| Reliable contact T | 8 | Take two to take one | $(77055p-22890)/8192$ | .03237500 to .03947706 |
| Reliable contact M and X | 8 | Far two to far one | $(4981017375p-2654984250)/536870912$ | .03067795 to .03262388 |
| Reliable contact T | 10 | Take two to wait | $(95955p-63892)/8192$ | .02910618 to .04387140 |
| Volatile close T | 8 | Take two to take one | $(247935p-21570)/32768$ | .02138614 to .02600728 |

At eight contracts a single fill, even one that creates new interest, leaves room for a second lot. Two lots consume the position limit. At ten, a creation on one lot can itself exclude the next purchase. Waiting can preserve the later trade without paying for a failed first attempt.

**Checking every interval.** For each first action intersect its score inequalities against the other choices separately at eight and ten contracts. Pool the endpoints over modes and forecasts within a market. On each intervening open interval fix the resulting orders. Conditional on unlike and like directions, compute the two cash means and raw second moments with the actual fees, prior and creation law. Each has positive mean and variance. The unconditional mean $M_i$ and raw second moment $N_i$ of plan $i$ mix the conditional values with weights $1-p,p$. For each pair of different moment vectors compare
$$
 M_i^2 N_j-M_j^2 N_i .
$$
This [cubic comparison](metrics.md#when-the-initial-count-changes-the-mode) remains valid even when the two vectors come from different forecasts. Keep identical polynomials tied. For the other differences factor the rational polynomial, isolate every distinct real root inside the interval and evaluate on either side. Use the vanishing comparisons to retain ties at each root. Rank the minimum within each mode first, then take the largest of the three. Evaluate the original action tie rule anew at every order boundary, including zero and one.

| Market | Open order intervals | Vector pairs over intervals | Additional interior root locations |
|---|---:|---:|---:|
| Rising margin | 135 | 4,059 | 15 |
| Reliable contact | 75 | 2,300 | 14 |
| Volatile close | 154 | 14,459 | 52 |

At $r_1,r_2$ the controlling comparison is taker against mixed with all three estimates low. Both openings take two for taker and post two far for mixed, whatever the opening count. At $r_3$ taker takes one at eight and two at ten under the same estimates. Mixed posts two near in both states under high slope and low volatility and markout. Substitution of these vectors gives strictly positive taker-minus-mixed differences at the lower ends of all three brackets and strictly negative differences at their upper ends.

The calculator replayed one representative per moment vector and mode at every order boundary and midpoint. At the three presets, the endpoints, both sides of the three continuous crossings, the four action switches and $10^{-7}$ either side of each switch, it replayed all 81 forecast and mode combinations per market point. On 748 market points, 11,618 plans and 902,664 weighted histories the paid means, raw second moments, admission checks and rankings agreed.

#### Which use of the count matters most?

Reoptimize the first and second orders under each forecast. Before the opening report restrict just the initial **order**, just its **level** or just its positive **size**. The last two restrictions still allow silence at either count. Every dealer can use the actual statement and wallet for the next decision. For two-state restrictions apply the ordinary tie order at eight first and ten second. In each cell below the numbers count wins, ties and losses for unrestricted H17 in 243 comparisons.

| Restriction on first ticket | Forecast score | Physical score | Expected cash |
|---|---|---|---|
| Same order | 219, 24, 0 | 217, 24, 2 | 217, 24, 2 |
| Same level whenever active | 38, 205, 0 | 24, 205, 14 | 26, 205, 12 |
| Same size whenever active | 136, 107, 0 | 129, 107, 7 | 136, 107, 0 |

The opening and continuation checks covered 2,430 and 23,976 action values respectively. The independent calculation paid the three signed principals, reserved fees and messages before checking margin and matched 71,340 weighted histories across 972 plans. A reduction can pass when the first two-lot deposit would fail under the new interest count. It still has to cover maintenance.

**When choosing the price changes the result.** Use Rising margin mixed at correct slope throughout $1/2\le A=\widehat a\le3/2$ and $9/4\le S=\widehat v^2\le81/4$. Every permitted second order takes. With a fixed opening level the best pair is one far at eight and two far at ten. H17 also selects two far at ten.

After a one-lot fill at eight, a repeat expansion remains feasible. Let $K$ indicate a second fill and $e$ its relative direction. Relative to a first miss the final position changes from $eK$ to $1+eK$, where $E[K]=7/8$ and $\Pr(e=1)=3/4$. The increases in mean, mean square, mean absolute value and probability of a nonzero position are respectively $1,15/8,9/16,-3/32$. Including both fees and the possible saving of one exit ticket, the gain from a first single before price improvement is
$$
 D=4-f-(9/16)f+(3/32)c-A-15S/256=(977-X)/256,\qquad X=256A+15S .
$$
The three levels add $H_i(D+i)$ to a common fallback after paying the first submission. The crossings at $D=3$ and $34/15$ give the following rule, including the physical effect of installing it.

| Forecast region at eight | First order | Cash gain over fixed level | Physical score gain |
|---|---|---:|---:|
| $X\le209$ | Take one | $23275/1048576$ | $-39865/524288$ |
| $209<X\le5951/15$ | Near one | $44331/1048576$ | $903/524288$ |
| $X>5951/15$ | Far one | 0 | 0 |

For the last two columns evaluate $[H_i(D+i)-H_2(D+2)]/2$, taking $D=721/256$ for cash and $586/256$ for physical score. The factor one half is the probability of starting at eight. At the second boundary the forecast gain over the fixed level is zero but the near order wins the tie.

All fixed action comparisons are affine in $A,S$. At the four corners verify the second decisions, the best order at ten and the best of the 25 pairs with a common level, counting double silence once. Then compare the proposed winner at eight with all actions at each vertex of its strip. There were eight distinct vertices. The checks covered 656 second values and 56 first values at the rectangle corners. Each threshold was tested for three volatilities, on the tie and $1/16384$ either side in $A$, with 72 plans and 6,048 paid histories.

**When observing the true count reduces the physical score.** The two reversals against a common first order occur on Volatile close maker and mixed with $(\widehat\kappa,\widehat v,\widehat a)=(\kappa/2,21/2,3/2)$. Compare the far single with waiting. From flat the second ticket posts far on a repeat direction and near on the opposite side. After a first single it posts far on a permitted repeat, abstains on a blocked repeat and reduces on an opposite direction, near for maker or immediate for mixed. All other first actions score below both candidates at both counts under this forecast.

Let $t$ be the posterior probability of ten contracts at opening. Weight the two [conditional first scores](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#4-policy) by $1-t,t$. The forecast advantage of the far single is $(B-1670364675t)/8589934592$. Write $L,H$ for its physical advantage at eight and ten respectively, keeping the forecast continuation. Both are positive.

| Mode | $B$ | $L$ | $H$ |
|---|---:|---:|---:|
| Maker | 1079774576 | $14365150001/8589934592$ | $40054488941/137438953472$ |
| Mixed | 1286918576 | $14137594001/8589934592$ | $36413592941/137438953472$ |

The dealer waits at and above $\tau=B/1670364675$. With prior $u$ the physical advantage of the informed plan over a common decision is $-uH$ for $u<\tau$ and $(1-u)L$ otherwise. For example at $u=1/2$ the forecast rejects the high-count single even though it improves physical score. Observing the true count still improves the dealer's **forecast** optimum at every interior prior.

With equal priors suppose instead that only the opening signal reports the wrong count with symmetric probability $\epsilon\le1/2$. Keep the true authorization checks and second statement. The posteriors are $\epsilon,1-\epsilon$. Up through $\epsilon=1-\tau$ the low signal selects the single and the high signal selects waiting. Relative to the exact signal, physical score changes by $-\epsilon(L-H)/2$. Above the threshold both signals select the single and the change is $H/2$. The jump comes from dropping the forecast-driven refusal. A correct valuation can always ignore information it does not need. These tests checked sixteen prior comparisons and 518 signal policies, including the thresholds and $1/16384$ to either side, with 114 calculator plans on 7,732 histories.

**H18.** Maker and mixed share first place in all twenty added comparisons on Costly split. Taker wins eleven and mixed nine on Durable limits. Mixed wins eighteen and taker two on Fleeting limits. The best minimum on the latter changes from mixed to taker. The mixed floor falls from .01552335 to .01322768 per square-root second at low slope and high markout with correct or high volatility. Taker holds at .01468908. All but three of the 180 cases trade with positive edge and variance.

**Checking no trade.** The first run stopped after 27 complete cases. In Costly split taker the high volatility and markout forecasts suppress every order. The certificate tried to divide its two contour radii by the largest absolute cash gain, zero. When every supported gain is zero, tilting leaves the transition matrix unchanged. The certificate now requires all four rates to be exactly zero in that case. It retains the two original radii and relative tolerance for trading cases. At both caps and all three slopes the six constant laws gave identical matrices at $0,\pm1/8,\pm1$. The [reason for abstaining](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#10-limits-and-failure-modes) is the loss on even one certain purchase after the forecast risk charge.

The individual checker reproduced all 96 earlier simulation records, 474 formula comparisons, 459 certificates and 272,960 decisions. The longest call took at most .120 ms. The corrected joint run with the same seeds matched all 27 saved cases byte for byte. Two taker cases required larger samples. On Costly split at high slope and volatility with correct markout the largest discrepancy fell from 3.05810 to 1.29519 standard errors, rounded up. On Durable limits with correct slope, low volatility and high markout it fell from 3.05398 to 1.38201. The complete run used 24,641,536 paths and passed 1,260 certificate checks. All 1,620 accepted simulation comparisons were within 2.173 standard errors.

#### Can the 27 forecasts miss the least favourable order?

Yes. On Costly split at half slope, correct markout and **nine** ticks of forecast news, maker and mixed both post two far at B alone, whatever the toll. The grid missed this plan. Its physical Sharpe is .00899689 per square-root second, below the .00916495 minimum on the grid. The following are the minima over the **entire** range of three estimates from half to three halves of truth. Require a positive edge and variance throughout before selecting a mode.

| Market | Maker | Taker | Mixed | Best minimum |
|---|---:|---:|---:|---|
| Costly split | .00899689 | Can abstain | .00899689 | Maker and mixed |
| Durable limits | .02458316 | .03405865 | .02458316 | Taker |
| Fleeting limits | .01322768 | .01468908 | .01322768 | Taker |

Use [H18's order notation](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#4-policy). For either toll the forecast score of a fixed pair is affine separately in $R=\widehat r$, $A=\widehat a$ and $S=\widehat v^2$. Only the customer's retention draw uses $R$, once. The payments and risk charge for a fixed allocation are affine in $A,S$. Let $R$ run from $r\sqrt r$ through $\sqrt r$. Take $A$ from $a/2$ through $3a/2$ and $S$ from $v^2/4$ through $9v^2/4$. This covers all intermediate slope estimates by monotonicity of the exponential. The argument uses the [physical allocation law](metrics.md#checking-paid-routes-across-two-books) with the estimated retention weights. The companion's three prescribed slope inputs suffice for checking the endpoints and center.

**Lower bounds.** Eliminate a pair if a single rival scores strictly more at all eight corners, or weakly more everywhere at the corners and wins equalities by the prescribed order. Interpolation in each variable proves the elimination throughout. For each mode cross the surviving set at zero toll with that at two. First allow the two choices to come from different estimates. This enlargement gives a lower bound after pricing each resulting plan under physical inputs.

| Market | Maker survivors at zero and two | Taker | Mixed | Enlarged plans |
|---|---|---|---|---:|
| Costly split | 8, 9 | 3, 3 | 12, 11 | 213 |
| Durable limits | 5, 3 | 1, 1 | 4, 3 | 28 |
| Fleeting limits | 5, 3 | 1, 1 | 3, 4 | 28 |

The corner test used 3,120 scores and excluded 310 pairs counting markets, modes and tolls separately. The calculator priced 269 plans over 4,654 histories. On Durable and Fleeting limits the bounds are attained. At low slope, correct volatility and high markout the maker and mixed plans use $(F_2,F_2)$ for free splits and $(F_2,N_2)$ for costly splits. Taker uses $(I,I)$ for both.

On Costly split seven apparent improvements on the **lower** bound in each of maker and mixed require incompatible estimates. Five would switch between two distinct openings, each of whose scores is independent of the toll. The same comparison and tie rule apply under both tolls. The remaining two select $(N_n,F_1)$ for free splits and $(-,F_1)$ at two, $n=1,2$. Put
$$
 Z=xhR,\qquad G=39/4-A-3S/32 .
$$
At two the extra value of $(-,F_2)$ over $(-,F_1)$ is $ZG/2$, since B can absorb both lots half the time. Selecting the smaller bid requires $G\le0$. At zero the value of adding $F_1$ at B to a near A bid is $-1/2+Z(G-1/2)/n$. For $n=1$ the extra share always fits when the far bid is reached. For $n=2$ it fits only when the A cap is one. A second site needs a separate closing ticket. Both differences are strictly negative when $G\le0$. This rules out the remaining combinations.

**Attainment between the grid points.** At $R=7/8,A=1$ the scores of $(-,F_2)$, $(F_2,F_2)$ and $(-,F_1)$ at either toll are respectively
$$
 \frac{29767}{4096}-\frac{1575S}{32768},\qquad
 \frac{4843}{512}-\frac{315S}{4096},\qquad
 \frac{9371}{2048}-\frac{315S}{16384}.
$$
A single site with size two receives one or two lots equally often given contact at its price. Two sites with size two receive both lots on one site. A single one-lot post receives one. Substitution in the score gives these lines. Comparing all actions at the two intersections proves $(-,F_2)$ wins on $71816/945\le S<280/3$. At the lower end skipping A wins the tie, at the upper end the smaller B order wins. The companion confirmed the orders at nine ticks and on both sides of each switch less than $10^{-10}$ ticks away. An eight-corner comparison also certifies the same choice through $13/16\le R\le7/8$, $15/16\le A\le17/16$, $80\le S\le82$.

At the physical reach, let $z=xhr$. This plan loses the opening half-unit alone with mass $1-z$. Each of the four outcomes $q(35/4\pm8)-1$, $q=1,2$, has mass $z/4$. The first four raw moments agree with the settled histories. Mean $206321/32768$ and variance $146082861855/1073741824$ give the table after converting the hour to seconds.

#### Which mistake comes from pricing the two books separately?

Test two changes to the dealer's valuation. First, charge risk on $y_A^2+y_B^2$, omitting $2y_Ay_B$ despite the common closing shock. Second, price each site's order as though the other were absent, retaining the same customer, cap and survival draws. The latter can count demand twice even with the common risk charge. With both changes the optimization separates by site. Keep the same menus and apply each chosen pair to the original single seller. Evaluate **all** forecast scores in the table with proper routing and the full risk charge at the stated estimates. Each cell counts H18 wins, ties and losses among 243 comparisons.

| Dealer's pricing mistake | Forecast score | Physical score | Expected cash |
|---|---|---|---|
| Omit the risk cross term | 121, 122, 0 | 97, 122, 24 | 80, 122, 41 |
| Ignore demand taken by the other site | 121, 122, 0 | 121, 122, 0 | 117, 122, 4 |
| Both | 145, 98, 0 | 139, 98, 6 | 97, 98, 48 |

The separate optimizers assigned positive probability to buying more than two shares in 144 cases under their assumed fills. The physical ledger enforced the two-share cap every time. The independent enumeration matched all 10,530 two-lot candidate scores, replaying 972 plans on 17,124 paid histories.

**When two separately chosen bids earn more.** The six physical score losses in the last row all occur on Costly split maker or mixed at $\widehat\kappa=3\kappa/2,\widehat v=12$. Take $1/2\le A=\widehat a\le3/2$. Vary attendance $x$ and the frequency $u$ of paying two to split. At either toll a single near bid scores
$$
 xhD-1/2,\qquad h=3/4,\quad D=15/4-A .
$$
Here $D$ deducts both fees, one closing ticket and $12^2/32$ from the nine-tick concession after allowing for markout. Through $x_0=8/[3(15-4A)]$ both dealers abstain. Above it H18 posts one near at B only, winning the tie by skipping A. The separate desks each post one near. Check all opening pairs at $x=1$ at both ends of the markout interval. The best single beats every double for H18 and is the best local action on either site. Lowering attendance multiplies all proceeds except opening charges by $x$, making a second submission even less attractive to H18.

Under physical routing both near orders can fill at zero toll whenever retention costs at least $3/2$. At toll two the seller needs retention cost four to split. The probability of a second fill is $z=xh(1-u+ur)$. When a single fill changes site the cash law is unchanged. The second lot brings $29/4$ after markout, fees and closing message. The squared position rises by three. At $v=8$ the extra risk charge is six. Thus relative to H18 the physical score gain from two active bids is
$$
 5z/4-1/2 .
$$
It is positive for $x>8/[15(1-15u/64)]$. At $u=3/4$ the crossing is $2048/3165$, where both score $4321/2110$. At $x=15/16$ the two bids gain $14707/65536$. Adding this difference to H18's single score $(21/4)xh-1/2$ also identifies an active loss for the separate desks when $x_0<x<1024/(4992-225u)$. This can happen with low estimated markout. Checks at entry, zero score and equal score and to either side included 216 settings, 432 plans and 2,936 histories. Both desks traded and tied on eighteen tests.

**Keeping the routing rule but omitting the cross term.** At zero toll add the second near ticket above $x_0$. At toll two the additional near ticket offers $xh\widehat rD-1/2$, with $\widehat r=343/512$. In mixed mode taking A while posting B offers $xh(D-1)-1/2$ over posting B alone. The immediate ticket costs one more tick per share and survives with probability $h$ conditional on attendance. A single remaining share still suffices for the B post. Submit the better extra order only for a positive gain. Immediate wins their comparison at $A\le487/676$ including equality. At that boundary and the preset attendance and toll frequency the separate-risk mixed plan scores $457/128$ physically against $223859/65536$ for two independent desks and $817/256$ for H18. Keeping common risk while ignoring competing demand selects the same single as H18 throughout this example. The four valuation rules were checked in 1,464 comparisons by submission count at unit attendance, both markout endpoints and the intersection. A further 138 settings covered 552 plans on 6,012 histories.

**H19.** On Brief opportunity, mixed leads ten new comparisons, maker two and both tie eight times. The mode with the best minimum switches from mixed to maker. On Patient sellers mixed leads all twenty new comparisons but taker still has the better minimum. On Changing access mixed wins all twenty and keeps the best minimum. Of 180 new cases 161 earn positive edge. Brief opportunity taker is silent three times. On Patient sellers, maker loses in all eight new cases with a low markout estimate and stays silent in all eight with a high estimate. The [change in seller composition](#which-forecast-errors-turn-a-gain-into-a-loss) explains why the larger bid loses.

All 1,260 checks of the policy and rates passed. Patient sellers maker with all estimates low and Changing access maker with low slope, low volatility and high markout required repeats. Their respective maximum deviations in standard errors fell from 3.078 and 3.370 to .908 and 2.144 or less. Including the repeats, the calculator generated 24,641,536 paths. All 1,620 accepted simulation comparisons were within 2.712 standard errors.

#### Does a missed forecast between grid points change the seller comparison?

The minima below hold for **every** estimate from half to three halves of the physical input in each coordinate. The values are Sharpe rates per square-root second on the physical market. A mode that can lose or stop trading fails the requirement of positive edge and variance throughout.

| Illustrative market | Maker | Taker | Mixed | Highest minimum |
|---|---:|---:|---:|---|
| Brief opportunity | .01505896 | Can abstain | .01417691 | Maker |
| Patient sellers | Can lose or abstain | .01580600 | .01566377 | Taker |
| Changing access | .01030844 | .00300993 | .01288325 | Mixed |

One forecast attains all the displayed minima except Patient sellers mixed. Halve the slope and raise both estimated price moves by half. For Patient sellers mixed the correct estimates attain its minimum. The issue is whether moving continuously between estimates could induce a worse pair of decisions.

Use [H19's conditional price](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#4-policy), with $b_0=127/128$. Write $R=\exp(-\widehat\kappa)$, $T=b_0^{-8\widehat a}$ and $V=(b_0^{8\widehat v}+b_0^{-8\widehat v})/2$. Each ranges over a closed interval with rational endpoints at these presets. Reach enters through $1,R,R^2$. In a fill of $j$ shares the adverse factor for type $z$ is $T^{jz}$. The two news signs contribute $V$ for one share and $2V^2-1$ for two, by squaring the sum. Because the purchases are mutually exclusive, the conditional loss of each fixed triple $(i,n,k)$ has degree at most two separately in $R,V,T$. This interpolates the decision problem analytically. Only the prescribed three estimates per input are passed to the implementation.

**Eliminating orders.** In each coordinate set $y$ to the fraction of the way from its lower to its upper endpoint. Use weights $((1-y)^2,2y(1-y),y^2)$. They are nonnegative and sum to one. For values $f(0),f(w),f(1)$ with $0<w<1$, use coefficients
$$
 f(0),\quad \frac{f(w)-(1-w)^2 f(0)-w^2 f(1)}{2w(1-w)},\quad f(1).
$$
The weighted sum matches at three distinct points, hence matches the quadratic. Apply this operation in each coordinate with $w$ from its true estimate. Reconstructing the conditional values from the fill factors agreed exactly for all 5,022 scores at the original grid. There were 558 further exact checks at normalized coordinates $(1/4,3/4,1/2),(1/3,2/3,3/5),(7/8,5/8,1/8)$.

At either report discard a triple if another has smaller coefficients throughout, or weakly smaller coefficients throughout and earlier tie priority. In the order maker, taker, mixed the numbers remaining at the lower and upper reports are respectively $(2,1),(3,3),(3,2)$ on Brief opportunity, $(4,4),(2,2),(5,5)$ on Patient sellers and $(2,2),(2,3),(3,2)$ on Changing access. Cross each pair of lists and settle all 78 plans, covering 2,174 calculator histories. Fourteen plans would violate the displayed results if the reports could use unrelated forecasts.

* For Patient sellers, after silence, a near single or a two-share bid two ticks back, the waiting probabilities by type agree at both reports. This follows by checking the customer comparison for each cost and guard. Holding the bid fixed, the difference between the losses for two late sizes therefore scales by the positive report $H$. Neither the ordering nor the tie choice can change. This excludes two taker combinations and three mixed combinations.
* For each remaining violation bisect the joint range in the order $R,V,T$, cycling as needed. For coefficients $(a,b,c)$ the two halves have triples $(a,(a+b)/2,m)$ and $(m,(b+c)/2,c)$ where $m=(a+2b+c)/4$, by substitution. Apply the same elimination at both reports in each half. Stop when every violating pair has lost at least one of its actions. The seven remaining Patient sellers mixed combinations disappear in 112 terminal boxes at depth at most twelve. The two Changing access combinations disappear in eleven boxes for maker and four for mixed at depths at most six and three. The comparisons use exact fractions and closed boxes, retaining any action that might win on a face.

#### When does a second buying opportunity hurt?

Allow the dealer to choose between bidding early and buying late **after observing the public report**, with $nk=0$. A late purchase still permits the same mixed-mode resale. This restriction removes no pure-mode action. On the 81 mixed cases, unrestricted H19 has smaller predicted exponential loss in 70 and ties in eleven. On actual settlement the advantage holds for both mean gain and expected exponential loss in 69 cases. Eleven still tie. One reverses on both measures. Independently choosing the seller's best role for each delay, type and guard, then replaying the dealer's actions, matched the calculator over 6,072 unrestricted and 5,820 restricted histories across all modes.

The exception is Brief opportunity with half the estimated slope and both price moves estimated 50% high. Let $A=(2,2,0)$, $B=(2,2,1)$, $C=(1,2,0)$ and $D=(2,2,2)$ in discount, opening size and late size. The restricted dealer chooses $A,C$ in order of increasing appointment probability. With both opportunities H19 chooses $B,D$. At the lower report the extra ticket trades only with a customer who waited. At the higher report a late purchase option **changes the opening bid**. At $C$ every attending seller crosses. At $D$ some wait or withdraw. These are the [two seller populations](metrics.md#how-does-customer-choice-change-the-value-of-a-quote).

| Policy | Forecast loss | Physical loss | Expected net tick-lots per hour |
|---|---:|---:|---:|
| Both opportunities | .82509800 | .76299561 | $368375409/67108864$ |
| One opportunity | .83022559 | .74735413 | $47969/8192$ |

**Which priority matters?** Vary the known chance $s$ of beating the outside buyer without changing the seller's guaranteed sale on appointment success. Every fixed-plan loss is affine in $s$ because the IOC either wins or misses. Write $d(s)$ for forecast loss of the first action minus that of the second. Each change occurs just above $-d(0)/(d(1)-d(0))$. At equality the first action wins by the triple order.

| Report and change | $d(0)$ | $d(1)$ | Threshold |
|---|---:|---:|---:|
| $3/8$, $A$ to $B$ | −.000203438 | .001468949 | .1216452504 |
| $5/8$, $C$ to $D$ | −.022027858 | .010951993 | .6679186675 |

Checking all 21 triples at the endpoints and each exact switch proves the choices throughout by linearity. Under correct forecasts the restricted dealer chooses $C$ at both reports. H19 then changes from $C$ to $D$ only at the lower report, above .6288226034. With the mistaken forecasts and equally likely reports, the second opportunity helps between the two thresholds. Immediately above the second threshold it hurts. The physical advantage is negative there on the right and at $s=1$, so remains negative between them.

**Which objective matters?** Above the second threshold let $(a_L,b_L)$ and $(a_H,b_H)$ be the reductions in physical exponential loss and the increases in mean gain from having both opportunities, conditional on the report. Each is affine in $s$. Both lower-report advantages are positive and both higher-report advantages negative. With higher-report probability $u$, the loss advantage vanishes at $u_L=a_L/(a_L-a_H)$ and the mean advantage at $u_Y=b_L/(b_L-b_H)$. At the preset priority $15/16$ the loss advantages are .0051817665 and −.0364647300. The cash advantages are $423675/4194304$ and $-27976039/33554432$. Thus at
$$
 484200/4480777 \simeq .10806162 < u < u_L \simeq .12442263
$$
both opportunities improve exponential loss while cutting average earnings. At $u=1/2$ they cost .36636947 tick-lots per hour on average.

This ordering persists from just above the second switch through priority one. Evaluate $b_La_H-a_Lb_H$ at the right limit, midpoint and one. The three coefficients in the preceding quadratic representation are .000571420, .000656796 and .000631236, rounded. All are positive, so $u_L>u_Y$ throughout. The conditional gains and their signs follow from the same endpoint test. Replaying 42 cases at the switches, at the prior thresholds and to either side verified 1,764 conditional scores and 1,860 settlement histories.

**H20.** On Deep passive reach, mixed wins ten of the twenty additional comparisons, maker three and the two tie in seven. Maker alone now has the highest minimum Sharpe, .01563381 against .01549282 per square-root second for mixed. Both minima require a high reach slope estimate and low news. Maker's minimum occurs at the correct markout, mixed's at half markout. On Costly disposal taker wins twelve and mixed eight, with mixed keeping the best minimum. On Balanced transfers mixed wins ten and shares first place with maker ten times. Both retain the best minimum. Six taker policies stay flat. The other 174 cases have positive edge and variance. All 1,260 policy and rate checks passed. All 1,620 simulation comparisons were within 2.960 standard errors on the first run.

#### When will the participation dealer stay flat?

In [H20](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#4-policy), waiting at the opening need not mean staying flat. An outside pair of transfers can release a child to a dealer who did nothing earlier. Here is the exact test for **neither** purchase, covering all three forecast inputs from half to three halves of truth on Deep passive reach and Balanced transfers, taker mode. This calculation interpolates the loss factors between the implementation's discrete forecasts.

Both presets have $g=d=1$. Immediate orders fill, so the slope estimate has no effect. Given opening quantity $Q>0$, sell all $Q$ at the next appointment. Indeed the [sale guard](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#how-reliable-must-the-disposal-appointment-be) holds since even the smallest estimated adverse move per lot is $1/2$. A larger sale preserves every previously feasible last quantity $K$, weakly lowers pressure $D$ and reduces final stock. The intermediate and final taker sale discounts are identical. The extra sale therefore saves at least half a tick per extra share in expected pressure cost, more than the possible extra ticket of $1/8$. For a fixed $K$ the independent news factor decreases with the final holding, further reducing expected exponential loss. Full disposal strictly improves every partial solution.

Write $b=127/128$, $T=b^{-8\hat a}$ and $V=(b^{8\hat v}+b^{-8\hat v})/2$. After disposal $D=2+B-\mathbf1_{\{Q=2\}}$. An opening round trip costs $(Q+1)/4$ for $Q>0$, zero for $Q=0$. A final purchase of $k>0$ earns $k(j-5/4-\hat aD\pm\hat v)-1/4$ under the forecast. Its three possible loss factors are
$$
 F_0(D)=1,\qquad F_1(D)=b^{8j-12}T^D V,\qquad
 F_2(D)=b^2(2-V^{-2})F_1(D)^2.
$$
Minimize over $0\le k\le B+\mathbf1_{\{Q>0\}}$ separately at each report, then weight by $1-u,u$ and multiply by the opening cost factor. Call the result $L_Q$.

Set $Z=F_1(1)$ and
$$
 Z_*=\max\left\{\frac{b^6-u}{1-u},\frac{b^6}{1-u+uT}\right\}.
$$
**Stay flat exactly when $Z\ge Z_*$**, including equality. To see necessity, let the dealer buy two initially and at most one at the final fixing. To avoid improving on inactivity, $(1-u)\min(1,Z)+u\min(1,TZ)$ must reach $b^6$. As $T>1$, this requires both displayed bounds. If either bound fails, the unrestricted dealer can improve on inactivity.

For sufficiency, $Z_*$ decreases weakly in $T$. At $\hat a=9/8$ even the maximum news estimate leaves $Z<Z_*$ in both markets. In the remaining range $TZ_*\ge b^6T/(1-u+uT)>.987$, using $T\ge b^{-9}$ and checking both $u$. Moreover $V\ge Z_*/(b^{8j-12}T)>1.0307$ by evaluating the lower bound at $\hat a=3/2$. Consequently $T^2Z>1$ and $b^2(2-V^{-2})TZ>1$. At $D=2,3$ buying two cannot beat buying one. Opening with one costs a factor $b^{-4}$ and the best continuation has factor at least .987, so $L_1>1$. With a two-share opening the previous inequality now gives $L_2\ge1$. Opening silence has $L_0=1$ and even on a transfer the dealer declines. The tie rule keeps the account flat.

| Illustrative market | Least $\hat a$ allowing inactivity at highest news | Least $\hat v$ allowing inactivity at $\hat a=1.5$ | Actual mean just before stopping at that $\hat a$ |
|---|---:|---:|---:|
| Deep passive reach | 1.16247979 | 12.97240469 | $53/16$ |
| Balanced transfers | 1.40499421 | 3.94092173 | $5/4$ |

The price estimates are in ticks and the means in tick-lots per hour. Solve the monotone equality $Z=Z_*$ at the indicated endpoint. Immediately below the boundary in $V$, buy two, sell both, then buy one without transfers. After transfers buy one if $T\le(1-u)/(b^6-u)$ and none otherwise. The dividing estimate is 1.21754789 ticks on Deep passive reach, outside the box at 1.53704476 on Balanced transfers. The first market's mean if buying one after either report is $43/8$. In all three active schedules a positive physical gain in expectation disappears at the decision boundary.

For verification enumerate all final quantities for each possible earlier purchase and sale, including holding through the second appointment. The 54 prescribed forecasts reproduced every taker choice and opening loss. From the first threshold in $T$ at maximum news to $b^{-12}$ take sixteen equal steps and check at each right endpoint. Add the interior transfer switch. Test $V$ at equality and $10^{-12}$ to either side at these 33 points. The combined 153 tests used 3,366 terminal scores and 612 physical settlement histories.

#### Can a three-lot cap improve the objective?

On Deep passive reach taker it can, even though the dealer never holds more than two lots. Compare a limit on cumulative purchases $Q+K\le3$ with a limit of one on the second purchase after a positive opening. Reoptimize the initial quantity for each. The distinction matters because buying just one initially can leave room for two later. The [earlier fourth-share test](#how-valuable-is-the-fourth-share) used correct estimates and a different service.

Write a schedule as $(Q,K_0,K_1)$, with subscripts indicating the two transfer reports and full disposal as above. Its forecast loss is
$$
 L(Q,K_0,K_1)=b^{-2(Q+1)\mathbf1_{\{Q>0\}}}
 \left[\tfrac58F_{K_0}(2-\mathbf1_{\{Q=2\}})+\tfrac38 F_{K_1}(3-\mathbf1_{\{Q=2\}})\right].
$$
Use the digits together as a schedule label. The next table gives the only schedules needed in the forecast range.

| Schedule | Physical mean in tick-lots | Physical loss factor |
|---|---:|---:|
| 000 | 0 | 1 |
| 210 | $53/16$ | .90011224 |
| 211 | $43/8$ | .83096961 |
| 112 | $205/32$ | .90148884 |
| 212 | $241/32$ | .83857947 |

There are two feasible schedules with $Q=0$ and six with each positive $Q$. For each omitted schedule subtract the loss of 211. To verify positivity put $T=(T_-+sT_+)/(1+s)$ and $V=(V_-+wV_+)/(1+w)$, using the transformed endpoints for $\hat a$ from .5 to 1.5 and $\hat v$ from 4.5 to 13.5. Multiply by $(1+s)^6(1+w)^2$. In expanding a power $T^i$ use $(T_-+sT_+)^i(1+s)^{6-i}$ and likewise for $V$ with degree two. All $9\times7\times3$ coefficients exceed .0018911471. The lower bound survives division by the positive factors and passage to either upper face, since the leading coefficients there are positive too. The calculator checked 378 schedule prices and settled the fourteen schedules on 56 histories.

Let $V_F$ solve $L(212)=L(211)$ and $V_3$ solve $L(112)=L(211)$, taking the unique positive root in each case. The first equation reduces to
$$
 b^{62}T^2(2V_F^2-1)=V_F.
$$
Each difference is quadratic with positive leading coefficient and negative constant. For $V\ge1$, 212 beats 112 because with either final quantity the extra half tick or more saved per share on pressure outweighs the quarter tick of extra opening cost. Hence $V_3<V_F$. The first root decreases in $T$ because $(2V^2-1)/V$ increases. At $T=b^{-4}$ the root is below 1.186. For $V\le V_F$, even $b^{54}T^2V<.938$, so 211 beats 000 and 210. Above $V_F$ the three menus agree, since both 112 and 212 are then worse than 211.

* Below $V_F$ full access selects 212. At equality it selects 211 by the smaller late quantity. Limiting a repeat to one selects 211 throughout this region including equality. It lowers physical loss precisely below $V_F$, giving up $69/32$ in hourly mean.
* With three cumulative purchases, the dealer chooses 112 through $V_3$, winning the tie with its smaller opening. From there through $V_F$ it chooses 211. Thus the cumulative limit improves physical loss only for $V_3<V<V_F$. Below that interval the smaller opening gives less protection against aggregate pressure.

| Forecast response $\hat a$ | News ticks at $V_3$ | News ticks at $V_F$ |
|---:|---:|---:|
| .5 | 8.51604859 | 9.56213933 |
| 1 | 5.67495341 | 8.66455457 |
| 1.5 | No real news level | 7.73250103 |

Use 80 bisections on $[0,1.186]$ for each quadratic. At the last response $V_3<1$ while $V\ge1$. All 81 reoptimized schedules on the three menus at 27 forecasts matched the independent comparison on 324 calculator histories. Limiting the repeat to one improves loss in twelve of those 27 forecasts. The cumulative limit improves it in six. The forecasts with different reach slopes repeat the same taker decision.

#### Why can a more pessimistic forecast help on Costly disposal?

A higher adverse estimate also makes selling the existing stock look more attractive relative to holding it. It can **authorize a sale** that the correct forecast excludes. In the following comparisons only the estimate of the adverse response changes, from two to three. Keep the actual price response at two and the other forecasts correct. Each case buys two if the opening order fills. The entries under sale give the distances on a two-lot order for $B=0,1$ respectively. A dash means no order.

| Mode | Sale at two | Sale at three | Mean hourly gain at two and three | Physical loss at two and three |
|---|---|---|---|---|
| Maker | —, 1 | 1, 1 | 7.39500, 7.62602 | .73401800, .72310225 |
| Taker | —, 0 | 0, 0 | 16.28125, 18.71875 | .46037507, .35432080 |
| Mixed | —, 1 | 1, 0 | 13.80463, 19.58588 | .55284460, .35907494 |

Take the taker case. On no transfers the forecast margin on selling two before any repeat business is $2(2\hat a+1-6)-1/8$. It rises from $-17/8$ to $15/8$. Physically the dealer sacrifices two tick-lots by selling instead of retaining both shares, counting the saved close ticket. The sale releases another lot. Buying and closing it contributes $12-1/4-1-2-1/4=17/2$ in expectation. The net gain is $13/2$ with probability $3/8$, adding $39/16$ per hour. With transfers the orders are unchanged. The original standalone condition would still reject this no-transfer sale under the physical law.

**Isolate the two effects.** Use a separate response $A$ in the guard alone. A sale at discount improvement $i$ for $n>0$ enters the menu exactly at
$$
 A=\frac{6-i-\mathbf1_{\rm taker}+1/(8n)}{2+B}.
$$
Hold all forecast prices at truth as $A$ rises from two to three. Recompute the last purchase, permissible sales and opening optimum. Each menu stays fixed until the next threshold. Compare at the left endpoint of each interval, at an interior point and at three. The orders and settlement probabilities are constant within each such interval because $A$ enters only the guard.

* At $97/48$, mixed switches to an immediate double sale after transfers.
* At $65/32$, maker and mixed add a two-tick double sale without transfers.
* At $81/32$, those two sales move to one tick and taker adds an immediate double without transfers.

These are all changes to the settled laws. Counting separately by mode, the calculation used 18 distinct thresholds or endpoints. The final column of the table is reproduced exactly by changing only the guard. Conversely, keep the guard at two and use three only for pricing. All three modes retain their original physical scores. Over all 243 H20 combinations of market, mode and forecast, there were 25 strict improvements in both cash and physical objective over the correctly informed dealer, all on Costly disposal with a high adverse estimate. In every one the guard change alone reproduced the improved loss. With the original guard no improvement survived. The three calculations per combination settled 8,048 histories. An operator imposing a standalone sale condition independently of the forecast must enforce that separate condition before using this comparison.

#### Can the transfer report itself make the dealer worse off?

In the [comparison at correct estimates](#does-hiding-the-transfer-count-require-the-same-sale-on-every-history) the dealer benefits from conditioning its sale on outside transfers. Under a mistaken forecast the flexibility can cost money. On Deep passive reach mixed, set the slope estimate 50% high and both price estimates 50% low. Compare to a dealer required to send the same sale after a given opening fill at either report. Keep the sale guard for both. An immediate sale cannot serve as the common order because it fails the guard without transfers.

Both dealers bid for two at distance two. After filling, H20 offers both at distance two without transfers and sells immediately with transfers. The other dealer offers both at distance two or both at one, according to the prior $u$. After selling, both bid for one at distance one without transfers or take two with transfers. After an opening miss they bid for one at distance two only if transfers occurred. A missed sale leaves no room for another purchase.

| Conditional loss under forecast | Without transfers | With transfers |
|---|---:|---:|
| H20 | .5846878252 | .4173030168 |
| Common sale two ticks away | .5846878252 | .4557765952 |
| Common sale one tick away | .5867515664 | .4341035365 |

All combinations of an opening and a common sale after a fill give 25 lines after optimizing subsequent decisions. Weight the columns by $1-u,u$. The two common orders tie at $u_0\simeq .0869426905$. Compare with all other lines at zero, $u_0$ and one to prove optimality on both intervals. The nearer common sale wins from equality. H20 has lower forecast loss for $0<u<1$.

Now settle under physical reach and prices. Subtract the common dealer's result from H20's. Against the farther sale both differences are zero without transfers. With transfers the loss difference is −.02139387 and the cash difference is −1.27775769. Against the nearer sale the loss differences without and with transfers are .00901311 and −.00578233, and the cash differences .93637331 and −.71162189. Each pair $(d_0,d_1)$ has zero average at $d_0/(d_0-d_1)$. Thus the common rule has smaller loss for $u_0\le u<.60918166$, and earns more as well for $.56818934<u<.60918166$. At $u=3/8$ the informed dealer earns .31837511 more on average but increases loss by .00346482. The endpoint calculations settled 348 histories. Reoptimizing at the three switches, to either side by $10^{-7}$ and at the preset checked both dealers on 330 more histories including the two endpoint plans for each.

### Cross-checking cash and holdings

A separate calculation replayed the bound decisions on the settlement histories for the 630 active control and forecast cases of H01–H10. It used the same market primitives. It reconstructed inventory by time between actual fills and releases, checked instantaneous maxima separately and recovered both regressions from paid wealth and price changes. At an independent renewal, separate any bounded change on the opening stock before calculating the continuing variance, then restore it in the finite regression. With memory across visits, solve for the stationary probabilities and accumulate the variance of the centered gain plus the change in conditional continuation value. H05 includes time in transit even before receipt is reported.

The checks of mean, variance, inventory, relaxation and the two regression entries agreed at the displayed precision, including cases without an identified relaxation regression. In H01–H05 the largest relative difference on the nonzero printed quantities checked was below $4.38\cdot10^{-8}$. All 5,670 H04 conditional choices had a unique minimizing order. For H06–H10 the maximum difference in calendar probability before rounding was below $2.49\cdot10^{-14}$. Repricing the two capacity choices also reproduced their 315 pairs of hourly gains. These are checks on the passage from executed orders to the reported statistics. A fault common to both uses of a market primitive could survive them.

### What remains exposed without a customer

On the eight ordinary presets none of the scheduled services is available. All 585 calls over the declared observation states gave no order. The checking calculation covered all 480 market and mode combinations, both return horizons and the 300 headline values on Common. These cases divide into two groups.

* H01, H02, H06, H08–H11 and H13–H20 start flat. Wealth stays constant in all 360 cases. Strict loss is impossible. The buffer scale is zero and volatility-adjusted performance is undefined.
* H03, H04, H05, H07 and [H12](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#7-profile) keep shares. In these 120 cases gain is $Q(S_T-S_0)$, with fixed share count $Q$. The symmetric starting law and positive diffusion give zero mean, positive variance and strict loss probability one half. The slope on the underlying is $Q$, curvature zero and the continuing buffer scale unbounded. On Common use the fair mixture of the eight sign states for the funded account. The all-positive start in the finite simulation tests a **conditional** law. In particular, for shares of A, averaging the initial direction eliminates a transient mean of about .00005 in one-day ROI that would be present from the positive sign.

With mark one initially and committed capital $C$, a negative final price is equivalent to ROI below $-Q/C$. This boundary is $-1/2$ for [two A wallets](metrics.md#marking-two-holdings-of-the-same-share) and [one A wallet](metrics.md#one-local-wallet-without-a-scheduled-customer). It is $-5/11$ for [B with perpetual collateral](metrics.md#what-remains-exposed-when-the-customer-sessions-are-absent). H12 funds three A1 shares and three units of cash on the ordinary presets, just as H04 does. Its separate queue mandate starts with two shares. In all five strategies the 1% and 5% quantiles and the average of the worst 5% fall below the boundary on Toxic flow at both horizons and on Jump-prone and Slow block at 30 days. These arithmetic tails cannot determine a physical spot loss limit.

**A 5% quantile can miss the problem.** On Rebate venue at 30 days the H03 and H05 tables give a 5% quantile of $-.47333920$. Yet the 1% quantile is $-.66945282$ and the mean below the 5% cut is $-.59358616$. The two wallets hold the same stock. Two independent streams of informed orders can move its single mark. The probability of a negative final price is about 4.114% here, against .800% with the single stream in H04, H07 and H12. Assigning a second independent price to the second holding would change this comparison. Imposing a price floor would also require a new law.

To reproduce the probability use the [sine integral and error bounds](metrics.md#what-does-the-cash-allocator-hold-without-a-resale-appointment). At this horizon the standard deviations of the price move are .57549482 and .41513413 for two streams and one respectively. Evaluate the standardized CDF at minus the reciprocal of each. With cutoff $12/\sqrt{\eta}$, where $\eta$ is the fraction of variance from diffusion, the two probabilities round to .04113756524 and .00800121812 at both 131,072 and 262,144 equal subintervals. At the finer resolution the quadrature errors are below $5.64\cdot10^{-12}$ and $1.11\cdot10^{-12}$ respectively. The common truncation bound is below $1.19\cdot10^{-34}$, excluding roundoff. Across the 240 funded return entries with shares, direct inversion differed from the 1,200 published quantiles by less than .000182 standard deviations and from the 240 signed shortfalls by less than .000160.

## Failure tests on the operating account

### Can H01 promise a maximum breach probability?

The [H01 mandate](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#3-formal-problem) charges the dealer 16 tick-lots in the objective for exceeding a dated drawdown of nine. This shadow cost never changes the cash ledger. It reduces risk in all 45 operating cases compared with maximizing expected marked gain alone. Only 16 reach the least possible breach probability. A customer who specifies a probability ceiling needs a separate test.

Fix one market, one mode and one opening inventory. Write $P$ for the probability of a strict breach at any of the three statements and $G$ for expected marked gain in tick-lots over those 720 seconds, including execution and message costs. The dealer has the same credit, appointments and service obligation as H01. The additional experiment allows a lottery **before the first sign** over complete feasible plans in the chosen mode. A dealer without that authority can use the deterministic endpoints. Linear interpolation between them then gives only an upper bound on attainable gain.

The table starts flat. The first probability uses the published policy. The middle columns maximize gain subject to $P\le\alpha$. The last two columns give the least risk among plans attaining the unconstrained maximum and that maximum. All three Persistent policies at charge 16 would violate a 5% ceiling. Their customers could still be served profitably at a zero ceiling for this one window.

| Market | Mode | $P$ at charge 16 | $G$ at $\alpha=0$ | $G$ at $\alpha=.05$ | $P$ at maximum gain | Maximum gain |
|---|---|---:|---:|---:|---:|---:|
| Persistent | Maker | 0.083799 | 1.949638 | 4.792233 | 0.136233 | 5.878876 |
| Persistent | Taker | 0.087461 | 0.593750 | 2.285088 | 0.141540 | 3.185547 |
| Persistent | Mixed | 0.075518 | 1.339417 | 3.316276 | 0.129721 | 3.998052 |
| Thin | Maker | 0.014099 | 1.129944 | 1.873935 | 0.073507 | 1.988795 |
| Thin | Taker | 0.032227 | 0.593750 | 2.167531 | 0.123585 | 2.804688 |
| Thin | Mixed | 0.067726 | 1.256104 | 3.081655 | 0.121250 | 3.528735 |
| Sparse | Maker | 0.018219 | 0.598824 | 1.239761 | 0.055590 | 1.249173 |
| Sparse | Taker | 0.000000 | 0.265625 | 0.808718 | 0.091973 | 0.983154 |
| Sparse | Mixed | 0.000000 | 0.553848 | 1.119084 | 0.090975 | 1.261525 |

**Where the mode changes.** On Persistent offers maker leads throughout $0\le\alpha\le1$ by at least $79983/131072$ tick-lots. On Thin passive follow-up mixed leads throughout by at least $2067/16384$. On Sparse invitations the decision changes at
$$
\alpha_*=\frac{1156583139}{14159970304}=.08167977\ldots .
$$
Maker leads below it, mixed above it, and the two tie there. Taker never leads. This comparison selects a mode before observing the sign. The [operating Sharpe comparison](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#6-modes) uses the actual repeated policy and carries holdings into later windows.

To see the switch, Sparse maker has attained its maximum $5365159013/4294967296$ at risk $466323/8388608$. The mixed endpoints straddling the crossing have probability numerators $2007315,2775315$ over $33554432$ and gain numerators $1263915701,1344939701$ over $1073741824$. Their slope is $211/64$. Choosing the higher-risk plan with probability $103165403/108032000$ gives exactly the maker maximum. This lottery limits the unconditional probability. The higher-risk plan alone exceeds the ceiling at the crossing. A requirement conditional on the selected plan is stricter.

**Why zero is possible from flat.** In each of the nine market and mode combinations the dealer must pass the first invitation. Otherwise a one-lot fill with an adverse five-tick move, followed by two inactive customers and two further four-tick moves against the position, loses more than nine even at the best concession. Every positive first size permits that fill. At the second invitation service is compulsory. Offering two permits a full fill against an adverse move and another four ticks against both lots on an inactive close, also exceeding nine. Hence the second size must be one.

Let $a=xp$ for maker and $a=x$ otherwise, with the activity $x$, follow-up $p$ and second-lot reach $R$ of [H01 §2](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#2-environment-and-assumptions). The early concession $b$ is three ticks for maker and two otherwise. At the hidden close a one-lot post earns $g_1=(7x-1)/16$ in expectation and a two-lot post earns $g_2=(7x(1+R)-1)/16$. Each side is selected half the time. Each filled lot earns two less the fee of $1/8$ and adverse mark of one. Each post costs $1/16$. Old inventory has zero expected move at this appointment. Both post values are positive at these presets and $g_2>g_1$.

Taker cannot post. Where posting is allowed, after an unfilled second ticket quote two each way. After a fill, quote two against the position and add one in its direction only after favourable news. To check safety, an unfilled early ticket costs $1/16$ and the worst two-lot closing loss from flat is $6+3/8$. With one lot held, the largest prior deficit is $3+3/16$. With only the reducing side posted, the greatest further drop is $5+1/16$ if the customer trades the other way. A reducing fill leaves either zero exposure or one reversed lot with two concessions. Adding a same-side ticket allows a loss of $8+1/4$ on a full same-side fill. This is safe from a fresh peak. After adverse news the earlier deficit is at least $2+3/16$, so even omitting the opposite ticket to save $1/16$ cannot make that fill safe. The maximum safe gain is therefore
$$
a(b-9/8)-1/16+
\mathbf1_{\{\text{posting allowed}\}}\left[(2-a)g_2+\tfrac12 a g_1\right].
$$

**Why the guarantee expires.** With one lot already held, three inactive slots and three moves against it force $P\ge((1-x)/2)^3$. With two lots, two such slots suffice. A disjoint event is an opening invitation to increase the capped position, positive customer depth and adverse news. The dealer cannot fill and loses ten on the existing lots. Thus $P\ge((1-x)/2)^2+x/4$. These bounds are positive for every nonzero holding in the three presets. Resetting the running high cannot remove the exposure.

#### How to reproduce the probability ceiling

Use [H01’s signed lot and deficit recursion](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#4-policy), retaining the absorbing breach flag. Delete an order if it leaves service owed after the second appointment or has even one positive-probability successor without a legal continuation. After the last settlement the attainable pair is $(\mathbf1_{\{\text{breached}\}},0)$. For each feasible size pair take a continuation $(P_j,G_j)$ after each observed branch $j$ with probability $w_j$ and paid gain $y_j$. The resulting point is
$$
\left(\sum_j w_jP_j,\ \sum_j w_j(y_j+G_j)\right).
$$
Branches that share an observable successor use the same continuation when optimizing at a common charge. At the opening, average the two sign-specific decisions in the same way, with weights $1/2$ and no immediate gain.

At each state keep the upper boundary in increasing risk order, starting at the highest gain of any minimum-risk plan. Discard points dominated by lower risk and at least as much gain. The remaining boundary ends at the lowest risk attaining maximum gain. Between consecutive vertices the slopes decrease strictly after removing collinear points. To combine branches, start at each left endpoint. Merge all their segments by decreasing slope, multiplying both coordinate increments by their branch probability and taking equal slopes together. Then take the upper concave boundary across offered sizes.

To prove the construction, fix a nonnegative charge $h'$ per breach. Conditional on any size pair the maximum of $G-h'P$ is the weighted sum of the successor maxima plus expected immediate gain. Each successor moves to its next vertex when $h'$ decreases past that segment’s slope. Weights preserve slopes. Taking the best size then gives the supporting line across all choices. Induction gives an upper bound even for policies remembering every earlier observation. A charge strictly between successive slopes selects a deterministic maximizing plan at their shared vertex. At a boundary charge either endpoint attains the same score, so a lottery between those complete plans attains the whole segment. This also proves the comparison at a ceiling where the best plan leaves some risk allowance unused.

Using exact fractions in the shared appointment law gave 322 vertices and 277 segments over 45 openings. At each intervening charge the original Bellman calculation with all gains scaled by the charge denominator and the breach cost replaced by its numerator gave the same point on replay. At every segment slope it gave the common endpoint score. All 45 scores at 16 matched the published control. The minimum-risk cases at 16 are both two-lot signs for taker and mixed in every market, both two-lot signs for Thin maker, and flat Sparse taker and mixed.

A separate tree updated transaction cash and revalued inventory at each statement, testing all six ordered differences between the four balances. It agreed on all 45 cases at charges zero and 16 and at minimum risk, and on 1,392 distinct decisions at 16. Given the 41 flat slopes, the separate tree chose both the least and greatest risk among tied optima at each charge. This recovered all 50 flat vertices. The mode comparisons evaluated every pair of gains at the combined breakpoints including zero and one, with 16, 17 and 14 points respectively. Differences are linear between consecutive points. The only other crossing, Thin maker against taker near .02712741, lies below mixed.

### How long can H01 stay within nine tick-lots?

On Thin passive follow-up the [H01 taker](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#6-modes) has only a .06532% chance of ending the day down. Its chance of **ever** falling more than nine tick-lots below a prior statement during that day exceeds 99.9999995%. Both calculations start flat with the same orders. The terminal return can recover after a breach.

The dealer scores each [three-appointment window](environment.md#three-appointments-on-a-continuing-perpetual-account) separately. A new window resets the score and the high used in the decision. Inventory and wealth carry over. Keep the original policy and ordinary estimates throughout. Observe its gains on three clocks.

* **Window** records every 720-second close.
* **Statement** records every 240-second mark. The contractual test restarts the high at each window opening. An account owner may instead retain the highest statement seen since inception.
* **Payment** also records each ticket debit and the execution gain net of its fee before the next mark. Consecutive charges can be grouped because they only lower wealth. Each fill at the old mark improves wealth here. All the payments on a side can likewise be grouped before the shock.

Include opening wealth on each clock. The following table uses 120 windows. The first two probability columns give strict losses at day end and breaches of nine at statements in the **first** window. The next three give the probability of **no breach all day**. Reset uses contractual statements, retained uses all statements without resetting, and payment retains the high across all payments and marks. The median is the first window by which at least half the paths have breached nine under retained statement monitoring.

| Market | Mode | Terminal loss | First breach by 720 s | Reset survival | Retained survival | Payment survival | Median window |
|---|---|---:|---:|---:|---:|---:|---:|
| Persistent | Maker | 3.73344e-06 | 0.083799 | 5.35332e-12 | 2.09616e-16 | 2.04053e-32 | 4 |
| Persistent | Taker | 0.000563417 | 0.087461 | 5.80619e-07 | 1.47954e-13 | 2.93392e-24 | 4 |
| Persistent | Mixed | 0.000324377 | 0.075518 | 5.18155e-10 | 7.89497e-18 | 1.14602e-32 | 3 |
| Thin | Maker | 0.0856374 | 0.014099 | 5.75676e-14 | 8.57702e-21 | 2.71366e-26 | 3 |
| Thin | Taker | 0.000653201 | 0.032227 | 0.00128615 | 4.85155e-09 | 4.72161e-12 | 6 |
| Thin | Mixed | 0.00106229 | 0.067726 | 3.15662e-08 | 2.47387e-15 | 1.93469e-25 | 4 |
| Sparse | Maker | 0.175356 | 0.018219 | 8.94252e-10 | 7.64419e-16 | 7.48722e-19 | 4 |
| Sparse | Taker | 0.204537 | 0.000000 | 0.00019481 | 1.41798e-09 | 1.11002e-10 | 6 |
| Sparse | Mixed | 0.168852 | 0.000000 | 2.35104e-07 | 6.24814e-14 | 4.09714e-17 | 5 |

On Sparse mixed the first window is safe at every statement. It can still end with inventory. Even with contractual resets, the chance of lasting the day without a breach is only $2.35104\cdot10^{-7}$. Raising the frequency of observation also changes the comparison between markets. Thin taker has the largest retained statement survival, while Sparse taker leads at payment times. Within each market taker survives best on both clocks. Its long-run Sharpe leads only on Thin.

**Calculation.** On a window path let $y$ be the closing gain and $\ell,h$ the smallest and largest gains including zero. Let $r$ be the maximum earlier gain minus a subsequent gain within the window. Use each clock's own sequence. With opening wealth $d$ below the previous high, a peak before the window can contribute at most $d-\ell$ to the drop, attained at the window low. A peak inside contributes at most $r$. The path avoids a strict breach of $B$ precisely when
$$
r\le B,\qquad d\le B+\ell.
$$
The next deficit is $\max(d,h)-y$. Even after changing the monitoring rule, the dealer still uses the contractual deficit for its order. Sum the surviving path probabilities into a matrix on ending inventory and next monitoring deficit. For the reset comparison send every surviving path to deficit zero with its actual inventory. Start from flat and zero deficit, multiply 120 times and sum the remaining mass. Multiplying the flat first-window survival probabilities would discard the incoming holdings.

**A larger limit.** Take $B=40$, equal in size to opening margin. Keep the peak throughout the day. These entries are **breach probabilities**. Every window observation is also on the payment clock. Of the Thin taker paths that breach at payment times, $1-.1622751/.2549108$ or 36.34% escape detection at window closes.

| Market | Mode | Window | Statement | Payment |
|---|---|---:|---:|---:|
| Persistent | Maker | 0.5883652 | 0.7748054 | 0.8187150 |
| Persistent | Taker | 0.5635768 | 0.7086363 | 0.7487681 |
| Persistent | Mixed | 0.6663852 | 0.8143897 | 0.8532312 |
| Thin | Maker | 0.9495015 | 0.9832674 | 0.9859192 |
| Thin | Taker | 0.1622751 | 0.2269297 | 0.2549108 |
| Thin | Mixed | 0.5986581 | 0.7406971 | 0.7814293 |
| Sparse | Maker | 0.9476668 | 0.9798704 | 0.9818879 |
| Sparse | Taker | 0.6315531 | 0.7078871 | 0.7179578 |
| Sparse | Mixed | 0.8761321 | 0.9325242 | 0.9389793 |

The [drawdown convention](metrics.md#edge-risk-and-tails) distinguishes these finite maximum drops from the adjustment exponent. A drop of 40 from a gain of 60 still leaves a gain of 20. Conversely, a dealer can fail to reserve a ticket before losing 40. All day-long calculations above assume operating credit and the signed price grid. [arXiv:2411.18374 pp. 2–6, 9–12]

**Numerical checks.** The [calculator](profile.py) produced 20,420 window paths over the nine policies and five signed opening positions. The final inventory, wealth gain and price change agree jointly with the window kernel. The first-window mean gains and breach probabilities agree with the [mandate calculation](../hard/H01-inventory-under-a-running-drawdown-service-budget.py). A second enumeration used the two signs, depth, follow-up and news directly. It reproduced the dated paths and all nine one-day terminal loss probabilities to the published precision. Reflection preserves the joint law of absolute ending position and all three gain summaries. At nine, forward integer counts with signed holdings and backward integer counts with absolute holdings agreed at the displayed precision on all three clocks, with and without resetting.

At forty, measure gain in sixteenths. There are $3(640+1)$ combinations of absolute position and deficit. Start with survival one in every state and round each backward step down to a multiple of $2^{-54}$. Nonnegative row sums at most one imply a total error at most $120\cdot2^{-54}$. To implement the product, write the survival numerator in base $2^{27}$ as $a2^{27}+b$. The integer row weights have sum at most their denominator $D\le2^{35}$. For weighted sums $A$ of $a$ and $F$ of $b$, the next numerator is
$$
2^{27}\lfloor A/D\rfloor+
\left\lfloor ((A\bmod D)2^{27}+F)/D\right\rfloor.
$$
Both sums fit in signed 64-bit integers and the last dividend is strictly below $2^{63}$. Both ends of each probability interval give the printed value. All 27 results differed by less than $2\cdot10^{-14}$ from forward propagation without deliberate rounding.

**Positive prices.** Carry mass at mark 100 through all 360 slots, branching over the first sign, its opposite and an independent last sign in each window. In a slot with dealer sign $e$ the moves $\pm4$ each have probability $(1-x)/2$ and $\pm4-e$ each have probability $x/2$. Discard destinations at or below zero. The day loses .187136276 of mass on Persistent and Thin and .185763866 on Sparse. Summing instead by each window's minimum and closing change gives the same result. Also requiring a positive outside bid at every slot opening discards paths with $M-3e-1\le0$ in the first two slots or $M-4\le0$ in the last. Total excluded mass then reaches .200484821 and .199321277 respectively. Thus even conditional on positive marks and outside bids, retained statement survival at nine is at most $4.85155\cdot10^{-9}/.799515179<6.07\cdot10^{-9}$. This uses only the bound on the intersection by unconditional survival. Price validity and survival depend on the same news.

### Can H01 fund the next window?

Start with 40 and no further deposits. Require every ticket the original dealer intended to send to be admissible, and maintenance to hold through the last statement. Over **two** windows the mark stays at least 70. This isolates funding from the signed-price problem. Stop counting a path at its first failure. The two cause columns partition failures through 1,440 seconds. The “still owed” column gives the unconditional probability of failure before the current window's first admitted service ticket. It overlaps the cause columns. A legally admitted IOC counts even if unfilled.

| Market | Mode | Failure by 720 s | Failure by 1,440 s | Admission | Maintenance | Still owed | 99% balance |
|---|---|---:|---:|---:|---:|---:|---:|
| Persistent | Maker | 0.2702980 | 0.4498345 | 0.4493547 | 0.0004797 | 0.1018448 | 66.425 |
| Persistent | Taker | 0.2871094 | 0.4240034 | 0.4232937 | 0.0007097 | 0.0723886 | 64.1 |
| Persistent | Mixed | 0.3145752 | 0.4938232 | 0.4927718 | 0.0010514 | 0.1108124 | 67.7 |
| Thin | Maker | 0.0732422 | 0.3734943 | 0.3716211 | 0.0018733 | 0.1530033 | 67.825 |
| Thin | Taker | 0.0000000 | 0.0008240 | 0.0008240 | 0.0000000 | 0.0008240 | 33.9125 |
| Thin | Mixed | 0.2622070 | 0.4084531 | 0.4076806 | 0.0007725 | 0.0831669 | 65.3 |
| Sparse | Maker | 0.0673828 | 0.2908167 | 0.2904512 | 0.0003655 | 0.0552682 | 61.825 |
| Sparse | Taker | 0.0000000 | 0.0000000 | 0.0000000 | 0.0000000 | 0.0000000 | 33.05 |
| Sparse | Mixed | 0.0292969 | 0.2438235 | 0.2434883 | 0.0003353 | 0.0531038 | 60.5625 |

The last column is the smallest opening balance covering at least 99% of the intended two-window order paths. It measures the operating requirement. If enrollment requires the entire two-lot allocation at inception, use the larger of this column and 40. Round up to the wallet quantum. The [support calculation](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#10-limits-and-failure-modes) asks for enough collateral on every path. Neither calculation establishes the return of a modified policy that trades through rejections.

**Why a reduction can be rejected.** Thin taker fails on exactly one sequence of invitations, orders, fills and statement marks. Sell one at 102, miss the next buy, hold through the close, then pass on another sell invitation. The marks are $100,105,109,114,119$. The loss is $69/4$. The mandatory buy must pay $1/16$ and reserve even for **zero** fill, leaving the short outstanding at initial margin. It needs opening funds of
$$
69/4+1/16+119/5=3289/80>40.
$$
The three independent signs selecting the first sale, hidden sale and next window's sale contribute $2^{-3}$. All four news draws must be positive. Activity occurs in the first, third and fourth slots only. The failing mass is $2^{-3}2^{-4}(3/4)^3(1/4)=27/32768$. The apparent safety of the first window misses this rejection.

**Reserve calculation.** Let $Y$ be cumulative gain just before submitting $k>0$ tickets with total bid and ask sizes $u,v$ at mark $M$ and position $q$. Write $g=23/8$ for an early passive fill and $15/8$ otherwise. Apply the [opening ticket test](environment.md#funding-the-opening-tickets) to the whole cohort, including the position already held. The opening cash must be at least
$$
k/16-Y+\max_{0\le i\le u,\ 0\le j\le v}
\{M\lvert q+i-j\rvert/5-g(i+j)\}.
$$
Here $i,j$ count filled lots. Reservation covers all permitted subsets even though only one direction actually fills in a slot. The empty subset covers both debits on a two-sided submission. Every earlier prefix costs weakly less and has a subset of the same fill possibilities. At the old mark the reserve covers maintenance on every such position. At each settled mark require opening cash at least $M\lvert q\rvert/10-Y$, using updated holdings and gain. Check maintenance even on a pass.

For a given path the greatest of these requirements is the maximum of affine functions of the window's opening mark. Keep the largest intercept at each slope $0,.1,.2,.4$. The operating policy uses wealth differences, so these functions can be evaluated at the actual mark carried from the first window. For starting cash $c$ retain first-window paths with requirement at most $c$. Multiply each mass by the second-window probability of requiring at most $c+Y_{\rm close}$ conditional on the carried position and mark. Sum, then invert this nondecreasing coverage on the $1/80$ lattice. The probabilities at each reported cutoff and one step below straddle .99.

**Verification.** A separate forward sum carried signed position, integer mark, wealth and dated statement history through all six appointments. It agreed within $2\cdot10^{-15}$ at 40 and on both sides of each coverage threshold. The [account methods](profile.py) matched the maximum over subsets in 3,643 nonempty order tests. Charging in submission order, every cohort passed at the first multiple of $1/1024$ covering its requirement and failed one unit of that grid lower. After each possible one-sided fill and residual release, the test applied all six mark changes. All 66,162 maintenance comparisons matched, with equality admitted.

### Can H02 lose money at the right fill rates?

All three [Occasional contact policies](../hard/H02-buying-information-with-a-small-firm-quote.md#6-modes) decline the first trade. Their late quotes lose money if enough of the available lots arrive before adverse revisions. This can happen even when the frequencies of zero, one and two available lots are exactly right. The value of buying information then depends on **which frequencies the dealer can verify**.

Use one [diagnostic visit](environment.md#illustrative-diagnostic-presets) with 100 funded units, nominal forecasts and the original first report, news, fee and closing laws. Keep the adverse sign $z$ drawn at inception. Test two different failures of independence in the [late customer law](environment.md#customer-and-depth-law).

* **By report.** After each actual first order and report $y$, keep the full distribution of available depth at each late price. Allow its association with $z$ to vary by order and report. This describes a joint distribution and requires no disclosure of private notices to the next customer.
* **By type.** Keep the same distribution at each late price before conditioning on any first report. Conditional on $z$, the late supplies are independent of the first choice and its outcome. The first report can now predict depth through the common type. This test allows a change of fill frequency after a particular first report.

For each test let $\alpha$ be the probability of drawing late supplies from an unknown law in that class, using the original independent draw otherwise. The mixture choice is hidden and independent. All prices and sizes must face the same joint law within a test. The table uses $\alpha=1$. Each cell gives **expected cash gain / expected score** in tick-lots. “Original” keeps the orders selected by the [published policy](../hard/H02-buying-information-with-a-small-firm-quote.md#4-policy). “Replanned” chooses the complete plan with the largest guaranteed score. The cash column for that plan uses the same adverse law. The [profile](../hard/H02-buying-information-with-a-small-firm-quote.md#7-profile) remains at $\alpha=0$.

| Market | Mode | Baseline | By report, original | By report, replanned | By type, original | By type, replanned |
|---|---|---:|---:|---:|---:|---:|
| Selective | Maker | 1.688577 / 1.302056 | 0.365091 / −0.021431 | 1.177103 / 0.840019 | −2.587994 / −2.828802 | 0.000000 / 0.000000 |
| Selective | Taker | 1.246959 / 0.835109 | 1.044811 / 0.632960 | 1.044811 / 0.632960 | −0.120019 / −0.450880 | 0.000000 / 0.000000 |
| Selective | Mixed | 2.700151 / 2.238862 | 1.607378 / 1.146089 | 2.419389 / 2.007539 | 0.333972 / −0.046328 | 1.145984 / 0.815122 |
| Occasional | Maker | 1.632812 / 1.290039 | −0.992188 / −1.334961 | 0.000000 / 0.000000 | −0.992188 / −1.334961 | 0.000000 / 0.000000 |
| Occasional | Taker | 0.314453 / 0.116699 | −0.873047 / −1.070801 | 0.000000 / 0.000000 | −0.873047 / −1.070801 | 0.000000 / 0.000000 |
| Occasional | Mixed | 1.940430 / 1.297729 | −1.137695 / −1.780396 | 0.458232 / 0.084914 | −1.137695 / −1.780396 | 0.000000 / 0.000000 |
| Deep | Maker | 9.462402 / 9.129150 | 8.897949 / 8.564697 | 8.897949 / 8.564697 | 8.897949 / 8.564697 | 8.897949 / 8.564697 |
| Deep | Taker | 7.550781 / 7.169922 | 7.191406 / 6.810547 | 7.191406 / 6.810547 | 7.191406 / 6.810547 | 7.191406 / 6.810547 |
| Deep | Mixed | 9.462402 / 9.129150 | 8.897949 / 8.564697 | 8.897949 / 8.564697 | 8.897949 / 8.564697 | 8.897949 / 8.564697 |

On Occasional contact, only mixed can secure a positive score in the first test. It tries one immediate lot and seeks two by IOC only after an admitted miss. The exact guaranteed score is $22793863/268435456$. Under the second test every mode optimally abstains. On Selective demand, the original mixed approach still earns cash in the second test but fails its risk objective. Declining the late trade after denial raises its guaranteed score to $6837743/8388608$. The mixed dealer still takes two after a confirmed miss. All three Deep concession plans remain optimal.

**Why the first bound is sharp.** At late index $a$, the first and second depth tails have probabilities $r_1=v_a$ and $r_2=3v_a/4$. For a request of size $n$, sum the first $n$ tail indicators to obtain the fill. Given report $y$, at most $\min(\pi_y,r_i)$ of the probability can belong both to the adverse sign and to tail $i$. Under independence this mass is $\pi_y r_i$. By the [paid gain identity](../hard/H02-buying-information-with-a-small-firm-quote.md#what-changes-when-the-first-order-trades), moving probability from favorable to adverse on one additional lot changes its gain by $-2A$. Quantities, ticket probabilities and squared position keep their distributions. Subtract from the baseline cash and score, conditional on the report,
$$
2A\alpha\sum_{i=1}^{n}\big[\min(\pi_y,r_i)-\pi_y r_i\big].
$$
For an attaining draw use a fresh uniform number on $[0,\pi_y]$ if adverse and on $[\pi_y,1]$ otherwise. Its conditional distribution given the report is uniform on the whole unit interval. Supply lot $i$ at each price if the number falls below its $r_i$. The distant post never gets more size than the nearer one. All tail intersections simultaneously attain their upper bounds. A private lottery over late choices cannot improve this guarantee.

**Why the second bound differs.** Conditional on the adverse and favorable signs, write the two tail probabilities $r_i+t_i$ and $r_i-t_i$. Their fair mixture preserves $r_i$ and $|t_i|\le b_i=\min(r_i,1-r_i)$. For the $i$th additional lot let
$$
G_i=D+a-2f-b-c\mathbf1_{\{q=0,i=1\}}
-\rho J^2[2(q+i)-1].
$$
Here $b$ is the taker closing concession from H02. The incremental score on the lot is $G_i-Az$. The late submission charge is independent of depth. The first execution after a flat report also triggers the exit charge, and the last term is the increase of the inventory penalty. Averaging the two signs at posterior $\pi_y$, the conditional score changes by
$$
\alpha\sum_{i=1}^n t_i\big[(2\pi_y-1)G_i-A\big].
$$
For cash remove the penalty from $G_i$. In the second test the risk charge can change because the distribution of late size at a given price now depends on the report.

On Selective and Occasional, $|G_i|\le A$ throughout the menu for both versions. Thus $t_i=b_i$ minimizes every action's score and cash. Use the preceding uniform construction with cut $1/2$ regardless of the first order or report. It achieves every bound while preserving conditional independence from the first experiment given type. On Deep the inequality can fail. Under that same common law, comparison with every plan still selects no probe followed by the published late order. With no probe the posterior is $1/2$, so this law minimizes that plan's score. It therefore gives both a lower bound attained by the plan and an upper bound for any competitor, including a randomized one.

One diagnostic separates these cases. Under the second assumption the conditional probability of reaching lot $i$ is $r_i+\alpha(2\pi_y-1)t_i$. If an informative report leaves this probability unchanged, it forces $\alpha t_i=0$ for that tail. An order capped at one lot cannot establish that conclusion for the second lot. On a denied test $\pi_y=1/2$, so even observing the full size there cannot reveal this dependence.

#### When does the private size advantage disappear?

Use the [Selective demand neighbour comparison](../hard/H02-buying-information-with-a-small-firm-quote.md#11-neighbours-and-when-to-choose-it) with $1/2\le p\le7/8$, and put $v=xp=15p/16$. For **both** tests throughout $0\le\alpha\le1$, the best mixed plan starts by posting at distance two. A hit ends opening activity. A confirmed miss calls for two immediate lots. Only the action on denial changes. Compare its conditional incremental scores for one near lot, two distant lots and a pass,
$$
N=11v/32-1/8-12\alpha\min(v,1-v),\qquad
D_f=259Rv/128-1/8-21\alpha Rv,\qquad 0.
$$
Indeed denial leaves the prior unchanged. The nearer first lot earns $1-1/4-1/8-9/32=11/32$ before the submission fee, and a second would earn $-3/32$ before any extra selection. The distant bid adds one tick per lot, hence $43/32+(3/4)(29/32)=259/128$. Its two tail probabilities sum to $7Rv/4$, each below half. Taking after denial has negative incremental value even before adding dependence. One distant lot loses to two for $\alpha<29/384$. Thereafter the single distant lot already loses against passing since $(43/32-12\alpha)Rv\le(14/32)Rv<1/8$.

The enlarged H09 control can veto either trade, but must choose one common positive size. Its score falls short precisely when $N>\max(D_f,0)$. Otherwise it can choose two lots or pass after denial. The pooled M02 and single-lot M16 restrictions still cost strictly throughout, because the only optimal continuation on a miss is the two-lot IOC and that order never maximizes on denial. These statements compare the permissions in §11.

The near and distant scores start positive, with the near one larger. They reach zero at
$$
\alpha_N=\frac{11v-4}{384\min(v,1-v)},\qquad
\alpha_D=\frac{2331v-1024}{24192v}.
$$
A distinct two-lot interval occurs only for $\alpha_N<\alpha_D$. Below $v=1/2$ the sign of $\alpha_D-\alpha_N$ is the sign of $819v-386$. Above it the sign is that of $-3024v^2+3607v-1024$. Thus the two-lot interval exists exactly for
$$
\frac{386}{819}<v<\frac{3607+\sqrt{624145}}{6048}.
$$
Inside, switch from one lot to two at $N=D_f$, and from two to silence at $\alpha_D$. Outside, switch directly to silence at $\alpha_N$. At equal scores keep all maximizing actions for the comparison. At a triple tie even the pass is optimal.

| Late passive reach $p$ | End of strict private size advantage | First optimal pass on denial |
|---|---:|---:|
| $1/2$ | $37/5760$ | $37/5760$ |
| $3/4$ | $7275/259712$ | $39359/1088640$ |
| $7/8$ | $643/8832$ | $643/8832$ |

At $p=3/4$ only about 2.80% weight on the adverse coupling is needed to erase the private size advantage. This probability concerns the dependence of late supply on the coming mark. The [report reversal test](metrics.md#how-accurate-must-a-final-report-be) instead corrupts the early evidence.

**Checking the entire range.** Fix a plan. Between changes in the minimum formulas its score is affine in either $v$ or $\alpha$ when the other input is fixed. Each difference is a weighted average of its four corner values. Split the $v$ interval at each interior solution of $r_i=\pi_y$ or $r_i=1/2$ for the late menu. Including endpoints gives
$$
15/32,\quad4096/8577,\quad1/2,\quad14565376/23474139,\quad16384/25731,\quad2/3,\quad105/128.
$$
At each of these values check both $\alpha$ endpoints and both laws. The 203 plans that skip the test or use distance three trail the proposed plan even with a pass forced after denial, by at least .81512. Each of 196 plans at distance one gains $3285/8192$ by switching to distance two with identical continuations, since the response laws coincide and each hit earns one extra tick. Among the 196 plans starting at distance two, hold each denial decision fixed. The 189 alternatives that change the action on hit or miss lose by at least .18211 against the corresponding proposed actions. These 16,464 comparisons leave only the denial choice above. The switches also agreed with direct maximization at eight values of $p$, including .77549 and .77550 on opposite sides of the upper boundary.

**Checking the settlement.** For each of 309 report and action cases across the nine baseline menus, enumerate the possible depth columns and both nominations, adverse states and news signs. The [shared matcher and funded account](profile.py) charged and settled 6,408 paths back to flat. To check the first bound independently, put the adverse mass in the three depth columns subject to each column capacity and their fixed total. If two columns are strictly inside their bounds, move mass between them in whichever direction does not raise the linear objective until one reaches a bound. Hence checking assignments with at most one interior column suffices. All 1,027 such allocations, counting the separate menus, confirmed the minima. For the second bound use prior mass one half and then multiply by each report likelihood. The 749 extreme allocations for Selective, Occasional and the Deep no-test actions confirmed those minima. Compare all 2,313 complete plans under both constructions. Across the 44 intervals of optimality in $\alpha$ at the ordinary presets, 43,242 score comparisons at endpoints and midpoints confirmed the winning plans and ties.

#### What if the dealer knows it is flat but loses the reason?

On [Selective demand](../hard/H02-buying-information-with-a-small-firm-quote.md#4-policy), an admitted miss tells the dealer something about the seller. A denial says nothing about willingness to sell. Even when the dealer cannot always tell these apart, **the initial one-lot post at distance two remains optimal**. At nominal reach, losing half the labels cuts the guaranteed mixed score from 2.238862 to 1.932070 tick-lots per visit with a private random choice, or to 1.832368 with a deterministic response.

Keep 100 cash units funded, mixed execution, the original independent late supply and $1/2\le p\le7/8$. Suppose an authenticated final report proves zero execution, no outstanding order and the correct charge. On a fraction $u$ of these nonfills, neither the reason nor the timing that distinguishes the reasons survives. Hits and the remaining reports are accurate. After seeing the first order, the reporting process can select different erasure rates for denials and misses. Within each reason erasure is independent of type, future outcomes and any private draw. Maximize the worst expected [score](../hard/H02-buying-information-with-a-small-firm-quote.md#3-formal-problem) under those rates. This information experiment differs from [reversing a label](metrics.md#how-accurate-must-a-final-report-be). The published dispatcher still stops on incomplete records. An uncertain fill requires reconciliation.

For $d=2$ put $w_D=1/4$, $w_M=2859/8192$ and $E=u(w_D+w_M)$. With $E>0$ the fraction $r_e$ of erased cases that were denials can be anywhere in
$$
I_E=\left[\max(0,1-w_M/E),\ \min(1,w_D/E)\right].
$$
Indeed erase $Er_e/w_D$ of denials and $E(1-r_e)/w_M$ of misses. With the reason known, post one at $a=1$ on denial and take up to two on a miss. After a hit stop opening. Write $T$ for taking up to two and $P$ for posting two at $a=1$. Subtract their conditional order scores $B_y$ from those of the orders with an intact report. Writing the loss on denial first and the loss on a miss second gives
$$
T:(b_T,0),\quad P:(b_P,c_P),\qquad
b_T=\frac{15(44p+189)}{2048},\quad b_P=\frac{135p}{2048},\quad
c_P=\frac{105(291069-321565p)}{1951744}.
$$
Both the opportunity cost and the score include the inventory charge. For example, the second near lot on denial costs $3xp/4$ times $3/32$, giving $b_P$. Here $0<b_P<\min(b_T,c_P)$. The two order losses cross at $r_*=c_P/(b_T-b_P+c_P)$. A private draw taking with probability $\eta_T=(c_P-b_P)/(b_T-b_P+c_P)$ and posting otherwise costs exactly $b_T r_*$ under either reason.

| Possible denial shares | Action on an erased label | Worst score loss per visit |
|---|---|---:|
| $r_*\in I_E$ | Use the draw | $E b_T r_*$ |
| $\max I_E<r_*$ | Take | $w_D b_T$ |
| $\min I_E>r_*$ | Post | $(E-w_M)b_P+w_M c_P$ |

At $E=0$ there is no loss. Put $r_0=w_D/(w_D+w_M)=2048/4907$. The draw applies up to $u_*=\min(r_0/r_*,(1-r_0)/(1-r_*))$. At that boundary any mixture of the draw and the adjacent pure action ties. Above it take if $p<817911/974935$ and post if $p$ is larger. At equality $u_*=1$ and all mixtures of $T,P$ tie at full erasure. At $p=7/8$ the switch is $950400/1231657$. The loss then continues to rise because posting two still costs $b_P$ on each extra erased denial.

**Why no other ticket helps.** Take the feasible share closest to $r_*$. It lies between $r_0$ and $r_*$ since $r_0$ is always feasible. At that share the orders in the table minimize loss and achieve their worst case. To verify this for all seven orders, write $(b_i,c_i)$ for any of the five other pairs from $B_y$. At $r_0$ each costs at least $6(1-r_0)$ since $c_i>6$ at both endpoints and varies affinely. Even $T$ costs less than $2r_0$. At $r_*$ multiply the difference from $T$ by $b_T-b_P+c_P$ to obtain
$$
F_i(p)=c_P(b_i-b_T)+(b_T-b_P)c_i.
$$
These are quadratics or simpler. With $p_-=1/2$, $p_+=7/8$, evaluate $F_i(p_-),\,2F_i((p_-+p_+)/2)-(F_i(p_-)+F_i(p_+))/2,\,F_i(p_+)$. The smallest of all fifteen numbers is $35083125/7806976$. Their weights at $p=p_-+\xi(p_+-p_-)$ are $(1-\xi)^2,2\xi(1-\xi),\xi^2$. Positivity follows throughout. Interpolate in the denial share against the same better ticket from $r_0$ to the crossing. That gives the lower bound even against randomized orders. For deterministic orders the other five lose at least $6\min(E,w_M)$ under maximal miss erasure. The best deterministic guarantee therefore has loss
$$
\min\{b_T\min(E,w_D),\ c_P\min(E,w_M)+b_P\max(0,E-w_M)\}.
$$

The score with intact labels is $(1351680p+36548111)/16777216$. Even subtracting $w_D b_T$ leaves $30742031/16777216$. With $d=0,3$ each fixed plan scores below .36 at both endpoints even with intact labels. Each score is affine in $p$, so the same bound holds throughout. Choosing $d=1$ gives identical nonfill probabilities and losses but earns one tick less on each first hit, costing $3285/8192$. These comparisons also rule out a gain from randomizing the first order when the reporting process sees that order.

At $p=3/4$ the draw takes with probability $57139/92400$ up to $u_*=216268800/326447989$. The worst loss is $\min(36235726779u/59055800320,1665/4096)$. The best deterministic response to erasure is $T$. Its loss stops growing at $u=r_0$, where the advantage of the draw peaks at $4337103/28835840$. At $u_*$ both choices guarantee the same score. To compare actual cash drop the inventory charge from each fixed order. Against expected cash with intact labels of $5662627/2097152$, the conditional cash losses of $T$ are $(495/512,0)$ and those of the draw are $(2819127,6977127)/6307840$. Taking the worse endpoint of $I_E$ for each gives minimum expected cash gains of 2.458452 for $T$ and 2.292744 for the draw. A score tie can matter to the cash account.

**Verification.** The [shared matcher](profile.py) settled 28,688 weighted outcomes for 1,342 report and action combinations at 22 reach values. At 886 combinations of reach and erasure, we compared all pure orders and every binary draw equalizing the two endpoint losses. Independently we maximized the minimum loss for a fixed denial share over the interval endpoints and every crossing of order losses. Both calculations gave the table. A separate enumeration of hidden signs, depth and charges checked 125 combinations. At nominal reach the two ledgers also agreed exactly on cash and score for 14 cases after matching the opening distance and selecting the same pure order on a score tie.

### Where should H03 put the initial cash?

On [Durable bids taker](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#10-limits-and-failure-modes) the two original wallets can guarantee only nine consecutive visits. Yet the probability of an actual order exceeding the funds available during the first day is about .756%. To decide whether to enroll, distinguish two events.

* **Advance check.** At the start of a visit, before the nomination, one site cannot cover every possible instruction path for that visit. H03 requires this check without an operating line.
* **Order refusal.** If allowed to proceed, an actual order, including its message cost and pending obligations, would be unaffordable. This measures how much the advance check can exclude. It gives no permission to take on a client obligation without funding.

Start at par with two shares and 250 cash on each book. Keep the [two queues and five appointments](environment.md#two-funded-queues-for-one-signed-assignment), ordinary forecasts and independent new visits. Restore the same number of shares at each location, carrying its cash. No transfers, outside credit or other receipts. The event is failure at either site through the specified visit, with no test for the next one. A day has 360 visits and 30 days have 10,800.

| Market and mode | Advance check, day | Order refusal, day | Advance check, 30 days | Order refusal, 30 days |
|---|---:|---:|---:|---:|
| Busy second queue, taker | .00000562335 | .00000486287 | .01118705 | .01087974 |
| Durable bids, taker | .01154098 | .00755999 | .01154193 | .00756086 |
| Each of the other seven cases | Below .000023 | Below .000011 | Below .000023 | Below .000011 |

A 1% refusal limit would admit both taker policies for a day. The advance check excludes Durable bids even at that horizon. On Busy second queue taker, mean cash rises by 5.060546875 per visit on A1 and only .064453125 on A2. Operating profit in A1 cannot prevent a refusal in A2. At 30 days, A2 alone contributes more than .01087973 probability of a refusal.

**Choosing one split before the mandate is known.** Keep all four shares and 500 total cash. Choose the initial cash on A1 in eighths, committing the rest to A2. Use that split on any one of the nine active market and mode combinations. Minimize the largest failure probability over those nine. The range column gives **every** A1 amount on that grid that holds all nine below 1%, inclusive. The brackets bound the maximum probability at the best split. The last column bounds the maximum from below for every other grid choice.

| Horizon | Event | A1 range | Best A1 / A2 | Binding case | Probability bracket | Other splits exceed |
|---|---|---:|---:|---|---:|---:|
| Day | Advance check | 205.875–248.25 | 215.5 / 284.5 | Durable taker | [.00083611, .00083650] | .00083770 |
| Day | Order refusal | 202.875–253 | 215.5 / 284.5 | Durable taker | [.00054143, .00054183] | .00054249 |
| 30 days | Advance check | 205.875–246.25 | 209.25 / 290.75 | Busy taker | [.00339917, .00340024] | .00341250 |
| 30 days | Order refusal | 202.875–247 | 206.25 / 293.75 | Busy taker | [.00314753, .00315069] | .00316623 |

The extra cash on A2 has a cost. At the best 30-day split for refusals, Costly delay maker's refusal probability exceeds .003105 even though it was below .000000015 with equal balances. The table optimizes a common precaution across mandates. A dealer who already knows its assignment can use its own pair of cash laws. The continuing ROI rows assume credit, and cannot be used to value a service stopped at a funding failure.

#### How to bound a failure on either book

Use the [one-visit reserve calculation](metrics.md#how-many-assignments-can-two-cash-balances-guarantee). In this calculation measure all cash in eighths. For each realized visit record the local change $g_i$, the largest initial balance needed along that path $b_i$ and the maximum of $b_i$ over supported paths $B_i$. Specifically, maximize pending purchase costs less cumulative net cash change at each order event. Count each ticket, including cancellations, while retaining the reserve on an older child until finality. Shares restored after the last trade cannot pay an earlier charge. The [signed cash identity](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#which-payments-recur) and the FIFO replay agree on local payments and on both final holdings.

Let $F_n(c)$ be the probability of failure in the next $n$ visits at one site, starting with $c$ there and credit at the other. Start at zero for $n=0$. Put $l=B_i$ on every path for the advance check or $l=b_i$ for the pathwise test. Apply
$$
F_{n+1}(c)=\sum_{g,l}p_i(g,l)
\left[\mathbf1_{\{c<l\}}+\mathbf1_{\{c\ge l\}}F_n(c+g)\right].
$$
Keep the joint mass of bill and increment. Every allowed successor has $c+g\ge0$. The control does not react to the two cash balances before the first funding stop. Thus drawing the continuing assignments in advance and marking each site's first failure separately gives exactly the same **first failure on either site**. One cannot multiply the two survival probabilities. Both sites acted on the same client, allocation and price shock.

**Joint bound.** Choose $0<z_i<1$ satisfying
$$
E[z_1^{g_1}]\le1,\qquad E[z_2^{g_2}]\le1,\qquad E[z_1^{g_1}z_2^{g_2}]\le1.
$$
Each failure requires the location to start some visit below $B_i$. At each location follow the factor $z_i^{c_i-B_i+1}$ until the first such start, then freeze that factor forever. While both balances are still above or at the thresholds, the expected product after one step is at most the current product by the joint moment test. With just one moving factor the corresponding marginal test suffices. Once both have crossed, the product is at least one, even if they crossed at different dates. Iteration bounds the probability of two failures by the **initial** product $J_0$. For either event, writing $F_i$ for that site's result,
$$
\max(F_1,F_2,F_1+F_2-J_0)\le \Pr(\text{either fails})\le\min(1,F_1+F_2).
$$
This argument uses no independence across sites. The joint moment test is essential to this particular product bound.

| Market | Mode | $z_1$ | $z_2$ | Joint moment less than |
|---|---|---:|---:|---:|
| Busy | Maker | 681/1024 | 7969/8192 | .80877 |
| Busy | Taker | 975/1024 | 16323/16384 | .96222 |
| Busy | Mixed | 1541/2048 | 15281/16384 | .83473 |
| Durable | Maker | 14667/16384 | 7881/8192 | .80585 |
| Durable | Taker | 989/1024 | 8103/8192 | .61112 |
| Durable | Mixed | 6691/8192 | 7977/8192 | .42352 |
| Costly | Maker | 15809/16384 | 1995/2048 | .97653 |
| Costly | Taker | 2027/2048 | — | No second-site bill |
| Costly | Mixed | 15699/16384 | 15137/16384 | .81018 |

Costly delay taker needs no second wallet cash. Its one-lot mandate uses A1 throughout. Set $F_2=0$ and use the single-wallet recursion. In the remaining cases the product correction matters even near the best split. For example at 215.5 / 284.5 on Durable taker it is below $3.88\cdot10^{-7}$. This is small enough to separate the best daily split from all the alternatives.

**Verification and numerical error.** The [calculator](profile.py) and a replay that reserved buys and held shares on sales agreed on all 1,588 signed visit histories. Sum the probability of each pair of local increments for the moment tests, and of each local increment and reserve for the recursions. Test the three moments by rational arithmetic. For a local denominator $2^d$ in lowest common terms use the probability grid $2^{-p}$ with $p=62-d$. The largest $d$ here is 22. Each backward step has a nonnegative integer numerator at most $2^{62}$ before dividing by $2^d$ and rounding down. This loses at most $n2^{-p}$ after $n$ visits since the continuation probabilities sum to at most one. If two successive arrays agree exactly on this grid, further applications to that array are identical. Keep the error bound for the entire horizon.

Use zero failure probability at and above a cash cutoff $U\ge4001$ with $z_i^{U-B_i+1}<2^{-60}$. At the first exit across this cutoff the conditional probability of a later failure is below $2^{-60}$ by the marginal moment test. This error applies once. The largest cutoff used was 11,958 eighths. Apply the joint inequality to the resulting lower and upper probabilities, rounding the subtracted product up to the next multiple of $2^{-60}$. For any split already below a required starting balance, use the larger marginal as the lower bound. For each split take the largest lower and largest upper bound across mandates. The winning upper bound lies below every competing lower bound in all four tests. None of the 144,036 cases needed an assumption of independent account outcomes. An independent forward count on Durable taker A2 using quarter units and the two actual disposal attempts recovered the day probabilities .011540960697 and .007559979309 at 250. The small additional chance of A1 failing is included in the first table.

### What if both immediate orders fill together?

The advantage of [H03 on Durable bids](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it) survives arbitrary dependence between simultaneous IOC fills. The minimum advantage is **16.12 percentage points** to two decimals of completion probability over the best policy allowed one new child at a time. On Costly delay the same kind of dependence can change the amount of client inventory a dealer should accept.

Use the mixed [two-book appointment](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#2-environment-and-assumptions) with 900 funded. Keep the two individual IOC probabilities $u=s_1,v=s_2$, all FIFO draws and the original inventory, charges, news and restoration. Change only the chance of two fills when both immediate orders are sent in one release. Call it $a$ at the first allocation and $b$ at the last. For either joint probability $w$, the probabilities of both, A1 only, A2 only and neither are
$$
w,\quad u-w,\quad v-w,\quad 1-u-v+w,\qquad
\max(0,u+v-1)\le w\le\min(u,v).
$$
Use a fresh draw at each release, independent of the sweeps and past history. Both probabilities are known when solving the altered model. Independence in the published profile sets $a=b=uv$. Completion always conditions on a paid intake. The [entry score](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#4-policy) includes the chance of a miss.

#### A sharp guarantee on Durable bids

Take $31/64\le u\le33/64$, $47/64\le v\le49/64$. After intake of two, post one on A1 and send one immediate order on A2. Request cancellation of the A1 order if still outstanding at review. A fill before cancellation counts. Its chance of selling is $q=3/16+(13/16)(1/4)=25/64$ from the early sweep and the cancellation race. At the last release use A2 for one remaining lot and both immediate orders for two. This fixed plan guarantees at least
$$
F=qv+(q+v-2qv)v+(1-q)(1-v)(u+v-1)\ \ge\ 11913/16384.
$$
The terms count two early sales, one with a successful retry, and none with two later sales using the lowest possible $b$. The expression increases in $u$ and $v$. In particular the derivative of $(1-v)(u+v-1)$ in $v$ is $2-u-2v$, and adding the first two terms gives $2q+2v(1-2q)+(1-q)(2-u-2v)>0$.

With at most one new child per release the optimum is $P=v^2+(1-v)/16$. Try A2, repeat on success, and after a miss post two on A1 for the large sweep. The best alternative after one sale succeeds with probability at most $v$. From no sales and no working child the best single fresh two-lot order has success $1/16$. To check the first decision, a single A1 IOC obtains $uv+(1-u)/16$. For first actions wait, post one on A1, post two on A1, post one on A2 and post two on A2, the largest optimized probabilities at the four corners are respectively
$$
1/16,\quad6811/16384,\quad713/2048,\quad61/256,\quad79/256.
$$
Each is below even the minimum $2277/4096$ of $P$. A fixed continuation after these first actions uses at most one immediate draw. Its success is affine in $u,v$, so the corners suffice. This competitor includes both fixed-site restrictions.

Subtract to get
$$
F-P=(1-v)\left[2qv+(1-q)(u+v-1)-1/16\right]\ \ge\ 21135/131072.
$$
The difference increases in $u$ and decreases in $v$ on this rectangle. The two bounds are attained in different markets. For the smallest success set $(u,v)=(31,47)/64$, and for the smallest gap use $(31,49)/64$. In both take $a=u,\ b=u+v-1$. Comparing all eleven first allocations with their optimized continuations yields the stated post and IOC pair with probabilities $11913/16384$ and $99887/131072$. The runner-up in both cases uses two immediate orders, giving $1487/2048$ and $1553/2048$. Thus the original $47/64$ lower bound on success needs its independence assumption. The fixed plan attains both worst-case guarantees even without knowing $a,b$.

The original passive two-lot intake still occurs. Replace the completion bound in [the opening comparison](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it) to get a score of at least $(49/64)[14-3-10(1-11913/16384)]-1/8=3254557/524288$. This exceeds the one-lot upper bound $3023/512$. The passive advantage over immediate intake remains at least $7/256$.

#### When does better completion reduce intake?

On Costly delay set $u=v=1/4$, so $0\le a,b\le1/4$. Conditional on two lots, only two first allocations can win. Let $l=\max(b,1/16)$.

| First disposal orders | Best probability of finishing two lots |
|---|---:|
| Post one on A1 and take one on A2 | $P_S=301/1024+(21/64)(l-1/16)$ |
| Take one on each | $P_T=a+(1/2-2a)/4+(1/2+a)l$ |

For the split choice, cancel at review. The A1 fill chance up to cancellation is $1/8+(7/8)(1/2)=9/16$. For the second choice the first fills follow the joint table. With one left either site can take with probability $1/4$. With two left and no working order, take on both for probability $b$ or post two on A1 for $1/16$. No other combination beats these. Each individual one-lot sale has probability at most $1/4$, two separate orders other than paired IOCs are independent, and a passive two-lot sale needs the large sweep. A surviving A1 child cannot improve those bounds. These cases give both rows.

At $b=0,1/16,1/4$, the other nine first allocations achieve at most $1075/4096,1075/4096,337/1024$ respectively. A fixed plan starting with any of those nine sees a joint draw only at the last release. Its completion probability is affine in $b$, so it stays below $P_S$ on both segments.

**The dealer offers two lots precisely when $P_S\ge P_T$.** The two-lot economic score breaks a completion tie in favor of the split. To see the size decision, the best one-lot opening scores $55687/16384$ with success $43/64$. The following bounds include all opening, disposal and closing charges.

* With the split, follow the cancellation rule above. Use an immediate A1 order for one remaining lot. For two use the two-lot post below $b=1/16$ and paired IOCs above it. With the post the opening score is $505121/131072$. With paired IOCs it is affine in $b$, taking values $568121/131072$ and $1093/256$ at $1/16$ and $1/4$. Even the lowest score beats one lot.
* With paired IOCs first, the best two-lot score subject to completion priority is at most $23681/8192$, below one lot. After two misses, at $b=1/16$ both final routes tie on success. At lower $b$ any completion-maximizing choice after those two misses still maximizes completion at equality. At higher $b$ the paired route is compulsory and its economic score decreases. The two expected quantities and local charges stay fixed, while raising $b$ by $\delta$ raises $E[R^2]$ by $2\delta$. Thus equality gives an upper bound. There the score is affine in $a$, with endpoint values $23681/8192$ and $43447/16384$. In each size, posting at intake earns one more tick per lot at the same fill rate as crossing.

For $a=b$ the change occurs at $(\sqrt{4281}-43)/128\approx.1752293063$, the positive root of $128a^2+86a-19=0$. At full coincidence $a=b=1/4$ the two-lot service would finish with probability $7/16$, up from $301/1024$ at independence. The obligation to choose the route most likely to finish makes that larger assignment less attractive before the client trades.

**Verification.** In the [shared matcher](profile.py) multiply each simultaneous IOC branch mass by the new joint probability for that fill pair divided by its original probability. This preserves the conditional queue and news law. A separate calculation added the four possible fill pairs to the two zero-order queue transitions. All 143 optimized comparisons across the two markets agreed on entry, conditional probability and the first allocation. The 159 settlement checks included forced two-lot service where the dealer elected one. They reconciled 31,068 histories, the realized cash in both wallets and the expected score. Seven exact ties and perturbations of $10^{-6}$ on both sides confirmed the boundary. With equal joint probabilities the selection changed between .1752293063 and .1752293064. Twelve further checks of the explicit cancellation plans covered 1,608 histories.

### When do two H04 prints carry only one signal?

On Thin immediate depth the [second taker buy](metrics.md#a-three-way-execution-test-with-the-same-sign-forecast) at $w=0$ after two buys barely pays for the risk. It ceases to be optimal when the probability of repeating the first symbol reaches about .00004986. The **whole policy** still earns positive cash until that probability reaches $6515/12499$. These are different reasons to change a decision.

Keep the [two dated opportunities](environment.md#local-spot-prices-with-a-hidden-temporary-component), even when neither has a trade. In this stress, with probability $\alpha$ the second customer record has the same symbol as the first, including covered silence. Otherwise draw it independently conditional on the hidden sign and activity. This makes each marginal identical to [H04's likelihood](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#the-posterior-and-the-fair-price). The coin is independent of the other draws and invisible to the dealer. A duplicate packet from a single event still counts only once.

For $0\le\alpha\le1$ replace $l(o)l(v)$ by
$$
l(o)\big[(1-\alpha)l(v)+\alpha\,{\bf1}_{v=o}\big].
$$
For unequal records with positive probability the common multiplier cancels in the posterior. For equal records the extra weight is proportional to $l(o)$, so even two successive buys may provide just one observation. Own opening fills still have no signal given the order. Preserve the actual adverse move on a second passive execution.

The following figures use the three [illustrative presets](environment.md#local-price-presets). The installed tree assumes independence. At the first switch a different decision on a reachable history ties the installed optimum. The next two columns give the installed tree's break-even probability under the exponential loss and its expected operating cash at full repetition. A dash means the loss stays strictly below the no-trade value one. The last column gives the smallest worst-case loss when the dealer knows only $0\le\alpha\le1$.

| Market | Mode | First switch | Installed loss reaches 1 | Installed $E[G]$ at 1 | Minimax loss |
|---|---|---:|---:|---:|---:|
| Thin | Maker | .00563034 | .24308929 | .33732605 | .99752938 |
| Thin | Taker | .00004986 | .01876799 | −.09130859 | 1 |
| Thin | Mixed | .04596335 | .37138402 | .13598633 | .99752938 |
| Costly | Maker | .02363041 | .44934833 | .15051270 | .99560992 |
| Costly | Taker | .23535574 | — | .85711670 | .98772090 |
| Costly | Mixed | .03729639 | .77256291 | 1.74298096 | .97763836 |
| Strong | Maker | .01174601 | — | .26672363 | .98804217 |
| Strong | Taker | .27583951 | .36064081 | −.02478027 | 1 |
| Strong | Mixed | .23588496 | — | .97308350 | .97453963 |

A fixed tree has affine loss and cash in $\alpha$ by conditioning on the coin. For either quantity with endpoints $u_0,u_1$, solve for a level $b$ at $(b-u_0)/(u_1-u_0)$ when the slope is nonzero. Only the two negative taker cells cross zero cash, Strong at $22067/23923$. The robust taker can abstain on those two markets. In Costly mixed even a profitable policy can be undesirable under the specified risk criterion.

**Computing the switches.** At each second history and confirmed position, sum the loss for each admissible instruction against the unnormalized joint masses above. Use [the paid closing levels](metrics.md#does-doubling-the-number-of-residual-cells-change-the-decision) and both possible sides even on a miss. Take the lower envelope of the lines. Partition each first history at every continuation switch. On each open interval sum the selected lines over second symbols and opening fills, multiplying by the first cash loss factor and the corresponding fill or miss probability. Compare the resulting lines for all first instructions, splitting again at crossings. Sum minima over first histories. Zero mass gives zero contribution. Keep a complete tree for each piece, including its decisions on unequal records up to the left limit at one.

The last tree on each row has nonnegative loss slope. Its worst loss is therefore at one, where it is optimal by continuity. Every competing policy must incur at least this much there, proving the minimax column even against randomized alternatives. Assigning arbitrary continuations to histories impossible at one could change the slope. On Costly mixed the limiting tree earns $4041/4096$ at one. It takes in the direction of a nonzero first print and retries a miss on a matching second print. On a first fill it never adds after a repeat. On a silent pair it does nothing.

#### Can the earlier tick recover its value?

Compare the [mixed full and prints-only dealers](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#11-neighbours-and-when-to-choose-it) at the preset activity and equal capital. With both dealers reoptimizing, subtract the full loss from the prints-only loss at the union of their breakpoints. Linear interpolation on each subinterval is exact. On Thin and Strong the minima are .00079878369 and .00013913510 respectively. On Costly the additional tick is strictly valuable except on the closed interval with endpoints approximately .41909445 and .79420242 and at one. In that interval both dealers can defer, then take once on two matching nonzero prints. Above it a dealer seeing $w=o\ne0$ benefits from acting sooner. At one, both dealers can use the same first attempt and retry.

The **installed** mixed dealer loses its strict advantage over the reoptimized prints-only rival much sooner. Compare its single loss line against that rival's pieces. Equality occurs at .19754079 on Thin, .08549412 on Costly and .61341480 on Strong, rounded. It loses above each threshold. These comparisons change the evidence law. The original preferences use conditional independence.

#### Can reported agreement identify the order?

With the specified repeat mechanism and known $p$, the frequency of matching symbols has mean $Q+(1-Q)\alpha$ where $Q=E\sum_i l(i)^2$. For Thin, Costly and Strong the independent probabilities are $129/256,81/128,677/1024$. Invert this relation on complete visits. That inversion relies on what is being repeated.

Consider two alternative events. In the first, copy only presence or absence, drawing any new direction independently given $y,g$. In the second, draw presence independently and copy the direction only when both records contain a trade. With just one trade draw its direction from the original sign law. Let $O=p(1-p)+15/256$ and $A_o=O+15/256$. These are the probabilities of opposite prints under independence and presence copying. Indeed a busy visit contributes $p(1-p)$ to each. A quiet visit contributes $(1/2)(1/2)^2\,2(5/8)(3/8)$ under independence and twice that with common presence.

Use presence copying with probability $\alpha$, direction copying with probability $\alpha A_o/O$ and independence otherwise, for $\alpha\le O/(O+A_o)$. This matches the full-symbol stress in two ways.

* Conditional on $y$, both laws have the same presence pairs and the same marginal sign on a single trade. Only the component copying presence changes the frequency of two trades, just as full-symbol copying does.
* Each opposite-sign pair has half the total opposite mass. The alternative has total $\alpha A_o+[1-\alpha(1+A_o/O)]O=(1-\alpha)O$. The same-sign cells now follow by subtraction from the marginals. The earlier price has the same independent law.

Thus even the joint law of $(w,o,v,y)$ agrees. The hidden busy probabilities can differ. On Thin maker take $\alpha=3/25$, $w=0$, two buys and a missed first midpoint bid. Both laws give probability $2267/2710$ to $y=1$. Under full copying the busy probability is $1072/1355$ and under the alternative it is $7624/9485$. The second midpoint bid fills with probability $x(1+\Pr(g=1\mid w,o,v))/4$. Keep the conditional sign and activity together in the payout. Its loss factors from here are .9998653461 and 1.0005031740. Every other order costs more than one. The first dealer should bid and the second should abstain. Their switches occur at .12199000 and .11310535. Follow the [calibration rule](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#9-calibration-interface) and require evidence on comparable second fills and misses before accepting that extra risk. A common rounded-price history and sign forecast cannot resolve it.

**Verification.** The nine full and three mixed prints-only envelopes have 49 pieces in total. Solving again at both ends and the midpoint of each piece gave identical values and tie-resolved instructions in 147 comparisons. For each piece's interior tree and each of the twelve solutions taken directly at one, apply the [shared matcher](profile.py) at both endpoint laws. All 122 gain distributions matched a separate 32-bin integration and cash replay over 65,040 paid histories. The alternative dependence calculation matched every public and hidden-sign cell at $\alpha=.01,.12,.25$ on each market. Each of the 18 optimal maker losses at those points agreed with the matcher.

#### Would knowing the passive fill rate settle the question?

Even with the same fill rates at every reported history, a second H04 bid can turn from optimal to undesirable. What matters here is the sign distribution **among fills**. The closing report identifies that sign on this market.

Use [Thin immediate depth maker](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#the-posterior-and-the-fair-price), with $450U$ funded and the full-symbol copying probability $\alpha=3/25$ above. Keep the one-print law conditional on $(y,g)$ at each date and the two joint laws of $(w,o,v,y)$ and $(w,o,v,g)$. Thus even knowing the true sign frequencies for each public history and the busy frequencies separately is allowed. Keep the earlier rounding, private customer and closing laws. Require the print pair to remain independent of the rounding variables given $(y,g)$. Allow different dependence in the two directions.

**All compatible laws.** Write $L_{yg}(o,v)$ for the conditional copying law. The full family is
$$
L_{yg}^{\delta}(o,v)=L_{yg}(o,v)+\delta\, y(2g-1)ov,\qquad
-33/640\le\delta\le33/640.
$$
A busy market admits no silence. Holding the joint law with each sign therefore fixes the quiet cells with silence too. In the remaining two-by-two sign table the changes in every row and column must sum to zero. They are consequently a multiple of $ov$. The two required joint laws force opposite multiples across activities and across signs, since the hidden pairs have equal prior mass. In the busy table the smallest nonzero cell is $17/200$. In the quiet table each opposite-sign pair has mass $(22/25)(5/16)(3/16)=33/640$, less than either diagonal. Requiring nonnegative cells gives exactly the displayed interval. Imposing simultaneous sign reversal symmetry would set $\delta=0$.

**Which bid to send.** Take $w=0$, two successive positive prints and a missed first midpoint bid. The first miss has no sign or activity content. The four conditional likelihoods of the prints at $\delta=0$, for positive busy, negative busy, positive quiet, negative quiet, are $(117/200,17/200,79/640,171/3200)$. Their sum is $271/320$. Define
$$
P_y=\frac{2267}{2710},\qquad P_g=\frac{1072}{1355},\qquad
T_{yg}=\frac{117/200+\delta}{271/320}.
$$
These are respectively the probabilities of a positive sign, a busy market, and both. From [the fill rule](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#4-policy), a midpoint bid fills with probability $h=3(1+P_g)/16=7281/21680$. Busy paths have twice the fill probability of quiet paths. Conditional on a passive fill the positive fraction is therefore
$$
\theta=\frac{P_y+T_{yg}}{1+P_g}\ \in\ [1987/2427,2152/2427].
$$
The other cell-specific fill probabilities also stay fixed since they use only the activity marginal.

Remove the sunk first ticket. For side $s'=+1$ on a buy and $-1$ on a sale, set $k=0$ at midpoint and $k=1$ on joining the old queue. The fill chance is $h_k=h/4^k$. A miss costs $1/8$. On a fill pay two execution fees and two tickets in total, and incur the two-tick adverse move. The [cash gain](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#3-formal-problem) is $k-5/2+s'[y(5+I)+4j]$, where $\Pr(I=1)=3/8$ here. With $\phi(a)=(127/128)^{8a}$ put
$$
A_{\pm}=\phi(-5/2\pm5)(5+3\phi(\pm1))(\phi(4)+\phi(-4))/16.
$$
The bid loss is $(1-h_k)\phi(-1/8)+h_k\phi(k)[\theta A_++(1-\theta)A_-]$. Exchange the two weights for a sale. Silence costs one. The midpoint bid beats silence exactly for
$$
\theta>\frac{(1-h)\phi(-1/8)+hA_- -1}{h(A_- -A_+)}
\approx .8522157139.
$$
Against the better of those two actions, both sales and the joining bid lose at the two endpoints and the crossing. Each loss is affine in $\theta$, which proves the rule. Decline at equality. With $\delta=0$ bid, with $\delta=-.001$ abstain. Across the full interval the bid's conditional expected cash gain stays positive, from $4943/21680$ to $41057/86720$. Its loss factor nevertheless ranges from 1.00934024 down to .99039046.

**An observable check after settlement.** On a second passive fill the customer side in the price law equals $s'$. For the reported closing midpoint $100+M$, the sign of $M+2s'=y(5+I)+4j$ is exactly $y$ since the news amplitude is only four. For bids, count the share of comparable fills followed by a closing midpoint above 98. This estimates $\theta$ on the stated law. Count every comparable fill including loss-making ones. The test requires complete linked closing reports and the specified shock bounds. It cannot supply the hidden sign in advance.

**Value of learning the dependence.** If one unknown $\delta$ governs the whole visit, the maker optimized at $\delta=0$ minimizes worst-case loss. Its decisions reverse with all the signs. Under that reflection the law at $\delta$ becomes the law at $-\delta$ and the cash payment is unchanged. Its loss is both even and affine, hence constant at .9971117431. Every other dealer, including one using private randomization, faces at least this loss at zero. Allowing the adverse law to change separately after seeing each reported pair would invalidate the argument.

If $\delta$ is known, the first orders stay the same. For positive $\delta$, on the reachable history $(w,o,v,q)=(0,-1,-1,0)$ stop selling at .00073278893. At $(-1,1,1,0)$ start bidding above .04601620405. For negative $\delta$ reflect all signs. The boundaries are rounded. Use silence on a tie. The optimized loss falls to .9961489991 at either extreme.

**Verification.** At eight values of $\delta$, including the exact bid crossing and offsets of $10^{-7}$ on each side, the [shared matcher](profile.py) agreed with an independent sign, news and closing-price calculation on all 40 conditional choices. Of 3,072 histories, 1,792 had the required first miss. The fixed and optimized full plans settled 10,960 histories. To verify the whole interval, price each selected tree at both endpoints. When two endpoint optima differ, solve again at the intersection of their loss lines. If a third tree wins there, split and repeat. Once the same line is optimal at both ends it is optimal throughout by affinity. After combining equal lines, the five pieces agreed at both ends and the midpoint in 15 further settlement checks covering 10,304 histories. Changes to unused continuations after a first trade the dealer declined do not add switches on a live path.

### Can H05 trust a route with the right mean delay?

Even a route with the right mean **and** the right probability of meeting each deadline in the first visit can reverse the shipment decision. In Durable first bid mixed, one lot, the following change leaves the long-run mean at 3.886858 tick-lots per visit and raises variance from 21.675486 to only 21.702705. Yet it raises the exponential loss factor from .815957 to .894831. Holding the stock at one site costs .865736 on that scale. A lower factor is better.

**Change only the delay after a missed opening.** Keep the [delivery law](environment.md#what-is-known-when-a-delivery-is-due) up to the first 240-second boundary. Conditional on no report there, let $K$ be the number of further whole visits lost before the visit containing the report. Put $u=w_D^8$. The original probability of $K=k$ is $(1-u)u^k$ for $k\ge0$. Within the completing visit use the original report time conditional on arrival in that visit. It is independent of $K$ since shifting the exponential density by $240k$ multiplies it by $u^k$. Actual delivery still precedes the report by 12 seconds.

Move mass $\delta=(1-u)u$ from $K=1$ to $K=0$ and $K=m$ in proportions $1-1/m$ and $1/m$, for an integer $m\ge1$. Use $m=120$ in the example above. The mean of $K$ is unchanged. Its second moment rises by $\delta(m-1)$. Every shipment still completes. The dealer knows this law but cannot observe the branch before receipt. No stock can be used without its report. No additional order is permitted during the stall.

**Price the wait.** For [H05's rule](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#the-cost-of-stock-in-transit) that ships only on a mismatch, write the original two rows of expected loss by destination as $(a,b)$ from ready and $(c_p,u)$ from pending. Here $b$ includes the charged shipment, $c_p$ includes every completing sale and replacement weighted by its original probability, and $C_p=c_p/(1-u)$ is the factor conditional on completion. The unweighted probability of going from ready to pending is $s=w_D^7/2$. An entire pending visit with no report has operating gain zero. For a trial growth factor $y>u$, the value of a fresh pending state relative to a ready state is
$$
h_m(y)=C_p E[y^{-1-K}]
=\frac{c_p}{y-u}
+\frac{c_p u}{y}\left(1-\frac1m+\frac{y^{-m}}m-y^{-1}\right).
$$
The first term sums the original geometric series. The second replaces the mass at one. The factor of the fixed shipping policy solves $y=a+b h_m(y)$. The right side decreases from infinity, and at one is strictly below one in every case. Thus there is a unique root in $(u,1)$. For $y<1$ the correction increases strictly with $m$ because $(y^{-m}-1)/m$ equals $({y^{-1}-1})$ times the mean of the first $m$ increasing powers starting at one.

Let $L$ be [the best factor without shipment](metrics.md#checking-the-delivery-decision-independently) in the same mode. A local customer with ready stock costs $E$ and a mismatch costs $O$, giving $L=(E+O)/2>u$. A shipment away from a matching customer costs strictly more than $E$ even if all future losses on a still missing receipt are set to zero. The lower bound $z^{-8F}[(1-w_D^3)O+w_D^3-w_D^7]$ exceeds $E$ on all 18 rows. Therefore only the mismatch needs a comparison. Take the smaller of $L$ and the shipping root. At this value the two possible ready rows give a minimum equal to the value itself. For pending age $j$, use the positive column
$$
C_p E[y^{-1-(K-j)}\mid K\ge j].
$$
It obeys the pending recursion by splitting on $K=j$, and is constant beyond $m$ by geometric survival. There are finitely many values. The [positive-column argument](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#verification-of-the-controller) now proves the optimum against history-dependent dispatch, even with an observed pending age. The sale decisions on receipt have the same ready continuation for all outcomes. Holding wins equality.

Each cell below gives two first losing integers $m$. The first compares the published shipping rule with the strongest **mixed** dealer unable to ship. The second compares it with the best holder **in its own mode**, where the optimal dispatch changes. For each benchmark $y$ test the sign of $a+b h_m(y)-y$. A positive sign favours holding. Every sign comparison was strict at the reported integer and its predecessor.

| Illustrative service | Lots | Maker | Taker | Mixed |
|---|---:|---:|---:|---:|
| Dear late stock | 1 | 128 / 133 | 104 / 200 | 129 / 129 |
| Dear late stock | 2 | 98 / 100 | 83 / 152 | 99 / 99 |
| Durable first bid | 1 | 87 / 88 | 81 / 103 | 87 / 87 |
| Durable first bid | 2 | 63 / 67 | 60 / 74 | 64 / 64 |
| Fading premium | 1 | 144 / 173 | 132 / 210 | 150 / 150 |
| Fading premium | 2 | 103 / 127 | 95 / 153 | 108 / 108 |

Moving only a fraction $\xi$ of the specified mass multiplies the correction by $\xi$. At $m=120$ for Durable mixed one lot, the same-mode tie comes at $\xi=(L-a-b h_1(L))/(b[h_{120}(L)-h_1(L)])\simeq .01156469$. The extra mass at $K=120$ per new shipment is only $w_D^7\xi\delta/120\simeq2.93\cdot10^{-9}$. An average transfer time and short record of successful deliveries give little information about this tail. The [calibration interface](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#9-calibration-interface) needs the unresolved ages as well as the completed receipts. These numbers are a stress on the exponential objective, with no estimate of a live network's failure probability.

**Why mean cash misses it.** Take one cycle from a ready opening to the next ready opening. Its length $T$ is one visit unless the shipment remains pending, in which case it is $K+2$. Its gain $Z$ includes the dispatch bill and the actual eventual sale and repurchase. The distribution of $Z$ is independent of $K$ conditional on entering pending. Let $\psi(\theta)$ be the log growth per visit for cash tilt $\theta$. Substituting the payment factors $e^{\theta G}$ and $y=e^{\psi(\theta)}$ in the ready equation gives $E e^{\theta Z-\psi T}=1$ by summing the two cycle types. The geometric tail and bounded operating cash allow two derivatives near zero, and the derivative in $\psi$ at zero is $-ET<0$. Differentiate once and twice to obtain
$$
\bar g=\frac{EZ}{ET},\qquad V=\frac{E[(Z-\bar g T)^2]}{ET},\qquad
V_m-V_1=\frac{s\bar g^2\delta(m-1)}{1+s/(1-u)}.
$$
Only the second moment of $T$ changes. The unchanged means are positive in all 18 cases. The bounded endowment revaluation leaves the growth rates unchanged. The original per-second convention divides both mean and variance by 240.

#### Does a shorter mandate always favour shipping?

Use $m=120$ and the full mass shift. Count only **operating** payments through the last visit. There is no terminal location requirement or penalty for outstanding stock, and the dealer still owns every unit in transit. With $j$ visits remaining write $R_j$ for optimal expected loss starting ready and $P_j$ starting just pending. Set $R_0=P_0=1$. Use $W_i=C_p R_i$ for $i\ge0$ and $W_i=1$ otherwise. The negative subscript denotes a completion outside the mandate. Put $D_i=1$ for $i\le0$ and $D_i=c_pR_{i-1}+uD_{i-1}$ otherwise. This last quantity prices an ordinary geometric wait followed by the same ready policy. Then for $j\ge1$,
$$
\begin{aligned}
P_j&=[1-u+\delta(1-1/m)]W_{j-1}
+\frac{\delta}{m}W_{j-1-m}+u^2 D_{j-2},\\
R_j&=\min\{L R_{j-1},\,aR_{j-1}+bP_{j-1}\}.
\end{aligned}
$$
The first line counts completion with no whole missed visit, the new long stall, and the original geometric mass at $K\ge2$. The ready alternatives differ only on a mismatch. To evaluate the fixed dispatch rule always take the second expression. Compare either result with $L^j$ for a ready nonshipper.

* **Durable mixed, one share.** The fixed rule first loses at 99 visits. Its loss divided by $L^j$ rises from .963003 at 98 to 1.111710 at 99. At one day the ratio is 9,592.81, with absolute operating loss factor $2.7590\cdot10^{-19}$. Both factors are small. They measure the expected exponential criterion. A probability of cash loss requires the gain distribution. When dispatch can depend on the time left, hold for 66 or more remaining visits and ship on a mismatch for the final 65. The one-day ratio falls to .029523.
* **Dear mixed, one share.** Ship on mismatches with 185 or more remaining, hold with 80 through 184 and ship again with 1 through 79. The apparent exception arises because there can be enough time to earn after a long delay, or so little time that few later sales are at stake.
* **Fading mixed, two shares.** The fixed shipping rule loses with 115–157, 231–324 and 345–360 visits in a one-day comparison, winning at the other positive horizons through 360. At 360 the ratio is 10.18420. The optimal dispatch holds with at least 72 remaining and ships on a mismatch with 71 or fewer, bringing the ratio to .002297.

The adaptive ranges were checked through 10,800 visits. They are conditional on being ready. Keep waiting on a missing receipt even on the first date where a new shipment would be worthwhile.

**Verification.** Rebuild the two payment rows with the [calculator](profile.py), removing the bounded stock revaluation. Independently compare all 174 local sale maps across sizes, modes and markets without shipment. Exact rational signs and a separate recursion conditional on the age of a pending shipment agreed on both sides of the 36 switches. Direct cycle moments recovered the original two-state derivatives and the variance increments. For the finite problem all coefficients in the displayed recursion are positive. Evaluate twice with coefficients converted from fractions and all operations rounded down or up at 48 significant digits. The two runs separated every decision and fixed-rule comparison through 10,800 visits, with final relative interval widths below $10^{-38}$. For the three adaptive examples, a second implementation compared all four dispatch maps, pricing completion at age $k$ using $\Pr(K=k\mid K\ge k)$. It rounded the loss relative to holding outward on a $2^{-224}$ grid. It agreed on the switching dates, including all five reversals in the one-day Fading comparison.

#### Does an early delivery change the first price?

On [Durable first bid](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#two-local-sale-decisions), mixed mode with one share, two routes can have the same distribution of delivery times, the same frequency of repeat demand at the first site and the same loss factor for the installed strategy. Yet after an early receipt one warrants an immediate sale and the other a resting offer. The useful measurement is how often the **next request stays at that site given that a new shipment arrived in time for the first sale**.

Keep the published delay distribution, including the original pending tail. On a new shipment allow the next request and the first usable receipt to be dependent. Use the same joint law for either direction and either first site. All price signs, customer quantities and execution draws retain their conditional laws. Across visits the requests renew independently. Unshipped stock and a shipment pending from a previous visit face the ordinary request law. The dealer sees the receipt before pricing but cannot see the next request. This stress requires remembering whether this visit began with a new dispatch. The [baseline policy](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#5-algorithm) needs no such distinction.

Let $M=(1-w,w-w^3,w^3-w^7,w^7)$ give the four report masses from [the delivery calculation](metrics.md#checking-the-delivery-decision-independently). The report permits both sales, just the second, neither sale with credit by the end, or neither with credit still missing. Let $y_i$ be the joint mass of report category $i$ and a repeat request. Then $0\le y_i\le M_i$ and $\sum_i y_i=p$. Every such vector is feasible by assigning repeat probability $y_i/M_i$ inside each category. At a first sale after a new shipment to the requested site, the repeat probability is
$$
r_s=y_1/M_1,\qquad
\max(0,1-(1-p)/M_1)\le r_s\le\min(1,p/M_1).
$$
The bounds follow by filling or emptying the other three categories first. Both are attainable.

Let $H<1$ be the optimal late factor. For first action $a$ write $C_a=Q_1(a,1)$ and $K_a=1$ for silence, otherwise $K_a=z^{-8c}(1-l_1(a))$ with $l_1$ the first execution probability. The first miss reveals no news and leaves the same stock. The conditional loss is therefore
$$
V_a(r_s)=C_a-(1-H)K_a r_s .
$$
Compare all permitted actions at the endpoints and at pairwise crossings $(C_a-C_b)/[(1-H)(K_a-K_b)]$ for unequal slopes. The table gives every interior change among the 18 market, size and mode combinations. At each exact tie improve by one tick, following the original priority. At the second sale nothing depends on $r_s$ once the actual request is known.

| Market | Lots | Mode | Feasible $r_s$ | Switch, rounded | Below | Above |
|---|---:|---|---|---:|---|---|
| Dear late stock | 1 | Maker | $[4/5,1]$ | .90719421 | Improve | Join |
| Dear late stock | 1 | Mixed | $[4/5,1]$ | .84039217 | Improve | Join |
| Durable first bid | 1 | Mixed | $[1/2,1]$ | .68956761 | Take | Improve |
| Durable first bid | 2 | Mixed | $[1/2,1]$ | .91028490 | Take | Improve |

**What a loss score conceals.** Write $E$ for the optimal first factor when already local, $O$ for holding elsewhere and $d=z^{-8F}$ for the toll factor. For shipping on mismatch only, the ready row of the two-state loss matrix becomes
$$
A_a=\tfrac12\{E+d[M_1 C_a+M_2+M_3-(1-H)(K_a y_1+y_2)]\},\qquad
B=d M_4/2.
$$
A second-only receipt pays the late factor only on a repeat. The pending row $(P,u)$ is unchanged. Hence the installed loss factor $(A_a+u+\sqrt{(A_a-u)^2+4BP})/2$ sees the dependence only through $K_a y_1+y_2$.

For the one-lot Durable mixed offer $K_a=(1-3/8)128/127=80/127$. Take the two feasible vectors
$$
(1/4,3/8,15/128,1/128),\qquad
(3/8,301/1016,10/127,0).
$$
Both give $K_a y_1+y_2=541/1016$ and an installed loss factor of .81481880. The first gives $r_s=1/2$. Taking immediately after that receipt lowers the factor to .81346026. The second gives $r_s=3/4$ and the original improved offer remains optimal. For calibration, count both requests even when the dealer sold on the first. Conditioning on visits with an unsold share can remove the very histories needed to price the alternative.

**What survives without the conditional estimate.** All 18 plans still dispatch on a mismatch and hold on a match. For a match, shipping away can help only on a switch of site with a timely report. Even assigning zero future loss on an unresolved transfer, the factor is at least $d[1-M_4-(1-H)(1-p)]>E$ in all 18 cases.

On a mismatch, the worst joint law for any fixed first price minimizes $K_a y_1+y_2$. Since $0<K_a\le1$ here, allocate repeats first to categories 3 and 4, then to category 1 and lastly to 2. On all three presets this gives the feasible vector
$$
y^*=(M_1,p-M_1-M_3-M_4,M_3,M_4).
$$
Let $L_X$ be the best mixed factor without a transfer at the same size. For each installed action the exact inputs give $L_X>u$ and
$$
(L_X-A_a(y^*))(L_X-u)>BP .
$$
The shipping root is therefore below even $L_X$. Its smallest advantage exceeds .00080241 on Dear late stock taker, one share. Using the best conditional price can only improve the result. In the same mode the holding factor is at least $L_X$, so switching to holding cannot improve the root. Together with the pending row and the match comparison this verifies dispatch by the [positive-column argument](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#verification-of-the-controller).

If the dealer must commit before learning the dependence, choose the first price at $r_s=1$ after an early new receipt. The same $y^*$ maximizes the loss for that choice and at $y^*$ the choice is optimal. These two inequalities certify the worst-case optimum even against randomization. Two installed prices change. On Dear late stock maker with one lot, joining reduces worst loss from .80391035 to .80369342. On Durable first bid mixed with two lots, improving reduces it from .76530198 to .76443499. Existing local inventory still uses $p$.

**Verification.** For each configuration, fix the first usable receipt and whether the customer stays. Run the [shared matcher](profile.py) through the actual first order, conditional second order and required restoration. Remove the change in marked value of the initial bundle. These 3,400 histories give the conditional rows. Check each winning line against all alternatives at both ends of its interval, giving 138 exact comparisons. A vertex of the constrained mass table has at most one coordinate away from a bound, since otherwise two could be shifted in opposite directions. Enumerating the eight distinct vertices per preset gave 432 action and vertex tests of the common worst law. The distinct roots in the example and the worst factors were bracketed by evaluating the characteristic polynomial on either side of its larger root with rational endpoints less than $3\cdot10^{-39}$ apart. This exercise varies dependence alone. The [delay-tail stress](#can-h05-trust-a-route-with-the-right-mean-delay) changes the pending row and can overturn dispatch.

### What if the size of the H06 hedge predicts the next move?

Consider Exposed hedge taker. Two shares bought on spot followed by only one perpetual sale leave the dealer long one share through an 18-tick shock. If a small hedge fill predicts a fall, the short can be least available precisely when it is most useful. At the adverse endpoint below, the installed two-lot taker still earns 2.48517 tick-lots per hour on average but its expected exponential loss reaches 1.06048. Retaining cash costs one on that scale.

Keep [H06's release sequence and contact rates](environment.md#conditional-executions). Conditional on contact at the P1 opening, the outside quantity $Z$ is one or two equiprobably. In this stress replace independence of $Z$ and the first post-funding news sign $j$ by
$$
\Pr(j=t\mid Z)=\tfrac12[1+\rho\,t(2Z-3)],\qquad t=\pm1,\qquad -1\le\rho\le1.
$$
Equivalently draw the fair sign first and draw the potential quantity conditional on it. A contact still has its original probability independent of the sign. All other draws retain their laws, including early eligibility for funding. For a rival opening a long P1 position, mirror the customer's side and reverse the sign in the bracket. Implement this with separate potential sizes conditional on the common sign. The dealer learns neither the sign nor the size before submission.

For a two-lot short request with positive fill $k$, multiply the old path probability by $1+\rho j(2k-3)$. On a miss or a one-lot request retain the old weight. An executed single on a one-lot limit pools both potential quantities. The [calibration test](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#9-calibration-interface) can use the average of $j(2k-3)$ on completed two-lot requests with contact, including the partials. A feed that shows only one-lot requests cannot identify this parameter from executions. A mark observed only after both news moves can still identify $j$ here because the second move has half the magnitude. Remove the initial pressure move first.

For any installed H06 plan let $s$ denote the spot quantity. The first news contribution is $jv(s-k)$. On $s=k=2$ it cancels, and on $s=2,k=1$ it has expectation $-\rho v$. The remaining cash law given the fills does not depend on $j$ because the approved cover depends only on $s,k,b$. Thus the mean has slope $-v\Pr(s=2,k=1)$. On the same partial-fill histories, higher $\rho$ replaces a positive move by a negative one. Expected exponential loss is nondecreasing. All entries below use the [actual paid legs](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#from-executions-to-the-cash-law) on the illustrative two-lot controls, in endpoint order $-1,+1$. Interpolate means, **raw** second moments and loss factors. Recover the variance after interpolation.

| Service | Mode | Mean per hour | Variance per hour | Expected loss factor |
|---|---|---:|---:|---:|
| Wide | Maker | 11.25494 / 8.95806 | 343.66825 / 298.22000 | .799492 / .866449 |
| Wide | Taker | 6.46204 / 4.52844 | 208.82452 / 187.53658 | .878481 / .977626 |
| Wide | Mixed | 11.20760 / 8.74666 | 342.88575 / 303.39819 | .759406 / .840738 |
| Thin | Maker | 3.09959 / 2.65465 | 138.05486 / 117.09365 | .984031 / .990648 |
| Thin | Taker | 7.60699 / 5.96637 | 225.45853 / 198.50858 | .949373 / .998282 |
| Thin | Mixed | 6.48068 / 5.42600 | 218.80037 / 184.04094 | .900771 / .920930 |
| Exposed | Maker | 5.35073 / 3.41274 | 161.67050 / 114.70039 | .962695 / 1.025911 |
| Exposed | Taker | 6.36115 / 2.48517 | 95.53918 / 87.19154 | .808357 / 1.060477 |
| Exposed | Mixed | 9.02037 / 5.14439 | 160.86950 / 118.87235 | .739258 / .901759 |

#### Which quantity should be enrolled?

The [one-lot mixed advantage](#can-a-smaller-enrollment-change-which-mode-wins) survives the whole stress on Sharpe for the installed policies. Its mean $m_*$ and raw second moment $r_*$ are constant. Against each rival's $m,r$, test $m_*^2 r-m^2r_*$ after confirming positive means and variances. The expression is concave in $\rho$. The smallest endpoint differences exceed 2091.43 on Wide, 536.43 on Thin and 23.90 on Exposed in hourly units. The expected loss comparison changes on Exposed. With the original orders two-lot mixed has lower loss than one-lot mixed below $-.60057661$ and ties at the exact root. At $-1$ their losses are .739258 and .771711 while their Sharpe rates are .0118532 and .0123747 per square-root second.

**When dependence is known**, leave the stage-two cover unchanged. In the [short-order calculation](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#4-policy), average the two news signs with their conditional weights above. Each candidate yields an affine loss in $\rho$. Find the intersections attaining the minimum. Between successive intersections use those minimizing short orders to form the four or fewer opening loss lines at each basis. Split again where the cheapest line changes. At each endpoint use the specified order of precedence. The following changes affect reachable histories. Thresholds are rounded.

* On Wide, maker adds a two-lot spot bid one tick below par at basis nine below $-.59423488$. Mixed adds the same bid below $-.29574045$. At basis 25, with two spot shares and payment $-12$ per eligible short, mixed replaces the immediate short by a post at the mark above $.33373657$. At equality the post wins.
* On Thin the executed plans retain their original actions. On Exposed, maker and taker give up the last two-lot opening at $.18024604$ and $.52025401$ respectively. At equality silence wins. Their Sharpe then becomes undefined.
* Comparing all six optimized mode and quantity choices, the only additional change of winner is on Wide. Two-lot mixed now beats one-lot mixed on loss below $-.80627174$ and on Sharpe below $-.79938391$. At $-1$ it earns 14.86280 on average with variance 378.27776, loss .714260 and Sharpe .0127363. One-lot mixed leads above the corresponding boundaries. Each equality gives a tie on its own criterion.

For the new Sharpe comparison, use the two-lot mixed plan with the extra spot bid, keeping its orders fixed over the interval where they are optimal. Against one-lot mixed the concave comparison above changes from negative to positive between $-.799383908245624$ and $-.799383908245623$ and stays positive through the bid withdrawal. Against the new two-lot maker plan use $P=m_{\rm mixed}^2r_{\rm maker}-m_{\rm maker}^2r_{\rm mixed}$. Put $t=(\rho+1)/.41$. Expanding the cubic in $(1-t)^3,3t(1-t)^2,3t^2(1-t),t^3$ gives coefficients above 2856, 2426, 2033 and 1674 respectively. They certify positivity through $-.59$, covering both bids' joint activity. Against the remaining plans the endpoint check applies on each piece. The changed mixed short on Wide at positive $\rho$ also trails one-lot mixed throughout its piece.

**If only an interval is known**, optimize the loss at its upper end. That selected H06 plan has worst loss there by the partial-fill argument. No other rule can beat the known-law optimum at that endpoint, so this solves the worst-case problem. For the full interval and flexible enrollment choose one-lot mixed in all three services.

#### Which rights let a rival reverse the comparison?

Use Exposed hedge with the two-lot mandate. Keep the [enlarged rival menus](metrics.md#how-much-is-the-first-basis-observation-worth) and compare expected loss on the same two funded accounts. The independent first ticket must ignore the opening basis but can choose its size. H06 always pays for both exits when needed. The intervals below give where H06 mixed wins strictly at the preset $e=3/4,u_1=63/64$. Round only after comparing. An open endpoint denotes equality at the exact crossing.

| Alternative | Free final mark for rival | Rival pays ordinary mixed exit |
|---|---:|---:|
| P1 alone | $[-1,.41794406)$ | $[-1,.43839315)$ |
| Independent first ticket, unrestricted P1 | $(-.79008334,.25380350)$ | $(-.83253205,.41536600)$ |
| Same, but at most one contract after buying exactly one spot share | $[-1,.31942375)$ | $[-1,.43839315)$ |
| Same independent first ticket, P1 quantity always bounded by spot fill | $[-1,.98374117)$ | $[-1,1]$ |

At $-1$ the enlarged rival buys at most one share at par. After that purchase it can request two contracts. A single fill leaves zero common exposure, while a double fill leaves it short one just before the certain fall. This pays even with a charged close. Restricting that one choice removes the reversal at negative dependence, even if an uncovered perpetual trade remains legal after missing the spot order. At the other extreme the dealer can avoid the partial hedge by trading a single contract alone. With both the spot cap on P1 and an ordinary paid close, the smallest gap in H06's favour is above .0188139.

**Uniform comparison.** For $125/128\le u_1\le1$ and $0\le e\le1$, H06 mixed still beats the independent first ticket with unrestricted P1 and free marking for
$$
\rho_-<\rho<\rho_+,\qquad \rho_-\simeq-.74046624,\quad \rho_+\simeq.01530922.
$$
The two exact endpoints solve the equality against that rival at $(u_1,e)=(125/128,0)$ on its respective first-ticket pieces. At all four corners the H06 plan ignores the low basis, bids at par for two at the high basis and immediately shorts the confirmed amount. The sole positive early reduction is a one-tick favourable post with $s=k=1,b=1$. Those actions are optimal throughout the sign range at the corners. For any fixed rival tree the loss difference is affine separately in $e,u_1,\rho$ because each draw occurs once. Interpolating the four corner gaps at fixed $\rho$ proves the interval claim against every rival. Outside the interval the weakest corner supplies a tie or a reversal. On the closed subinterval $[-.74,.015]$ the eight corner differences all exceed .00001525.

**Checks.** Reweighting 3,872 [calculator](profile.py) histories across the eighteen installed plans reproduced the original losses at zero, the mean slopes and the unchanged one-lot cash histograms. A second solve assigning quantity before clipping agreed with the contingent losses, including the actions at the exact breakpoints. For the Exposed comparison, replaying debits, funding, collateral and both leg settlements for 287 plan evaluations gave the same endpoint losses across 91,952 weighted paths. The 5,104 distinct account calculations included 864 with a hedge larger than spot. The quantity restrictions and paid exits used another 50 evaluations on 19,072 paths, counting reuse. The smallest uncommitted spot cash across the two tests was 49,151.5. Initial margin slack exceeded 62,178 and final maintenance slack exceeded 63,822.

#### Can the same funding payments warrant a different hedge?

On [Wide funding](environment.md#conditional-executions), suppose the dealer acquires two spot shares at the high opening basis. The funding sample is negative and the dealer must decide how to sell the perpetual. A second short executed just after the fixing shields the dealer from the next common price move **without** incurring a second funding debit. A single short leaves a share exposed. Both trades produce exactly the same funding statement. The distinction can also change the decision to buy spot before the funding sample is published.

Use the [hourly H06 contract and menu](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#4-policy), with the original independent news. Conditional on any fill of a two-lot passive short order, write $(k,d)$ for total and funding-eligible lots. Fix the price and keep the chance of contact independent of the final sample. Preserve the distribution of $d$ at **each** sample and of $(k,d)$ pooled equally over the two samples. Keep the one-lot and IOC laws unchanged. For $\sigma=\operatorname{sign}D$ the full set of such conditional laws is
$$
\begin{array}{c|ccc}
(k,d)&(1,1)&(2,1)&(2,2)\\\hline
\Pr(\cdot\mid\text{contact},\sigma)&
[1-\sigma\rho(1-e)]/2&(1-e)(1+\sigma\rho)/2&e/2
\end{array}
\qquad -1\le\rho\le1.
$$
Indeed $d=2$ fixes the last cell. The probabilities in the middle column across the two samples must sum to $1-e$. Choose one of them anywhere from zero through $1-e$ and the first cell follows by subtraction. If $e=1$ the law is unique. The argument applies separately to each passive price. The parameter may differ between them. This condition concerns orders offered at a fixed price. Switching which price to submit according to the sample can change the observed frequencies.

**The two thresholds.** Use two-lot mixed mode. Let $\rho$ denote the parameter at the mark and let $q_-=7(1-\rho)/16$ be the probability of $(2,1)$ among such orders receiving any fill when $D=-12$. The observed proportion needs a denominator including the single fills. The published mixed dealer takes at both samples after buying two shares at basis 25, so its own passive orders at that size cannot identify $q_-$.

* At $B=25,s=2,D=-12$, post at the mark if $q_-\ge .46523635665$ and take below it.
* At $B=9$, before the sample is available, bid for two spot shares one tick below par if $q_-> .66923093751$. Otherwise withhold. At $B=25$ continue bidding at par.

The thresholds are rounded. Use the exact comparisons below at a tie. The first gives priority to posting and the second to withholding. For a positive payment of 12 and two shares, take at either basis. A one-share position and an early reduction use the original conditional choices.

**Calculation.** With $s=2$ let $L_z(k,d)$ denote the [short-order loss](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#4-policy) conditional on $(k,d)$ under code $z$, including the ticket. For a passive order with contact probability $p_z$ the change is
$$
p_z\,\sigma\rho_z(1-e)[L_z(2,1)-L_z(1,1)]/2 .
$$
Only the two cells with one eligible contract exchange mass. Future reductions still minimize the same conditional loss, since no future innovation depends on which of the two customer orders cleared before funding. On a positive fixing the immediate factors .29902932 and .51529418 for high and low basis are below the best passive alternatives even at their most favourable endpoints, .42960759 and .60348115 respectively.

At the high basis and negative fixing, the four losses for silence, posting at the mark, posting one tick above and taking are
$$
3.140692867,\quad
.808140386+.246933179\rho,\quad
1.338387880+.179888774\rho_2,\quad
.792485468.
$$
Divide the immediate factor minus the intercept at the mark by the slope at the mark. This gives $\rho_H\simeq-.06339738663$. Posting one tick above loses for every $\rho_2$.

For $B=9$ enumerate each first order with each possible short decision at the negative sample after a full spot purchase. For other outcomes use the optimal short decision from the appropriate one-share or positive-sample menu. Each resulting first-order loss is affine in the parameter for the price selected. The only nonempty first order that ever beats one bids a tick below par and posts the two-lot hedge at the mark after a negative sample. Its loss is $1.037916432+.071584913\rho$. Setting it equal to one gives $\rho_L\simeq-.52967071432$. Among the other nonempty pairs, the smallest endpoint value is 1.02048714, using that same spot price and a short offer one tick above the mark. The lower basis therefore cannot justify paying for the opening on the strength of the other passive price alone.

For an exact check, use the rational probabilities and the loss powers from the policy. For each basis, at $\rho=-1,\rho_L,\rho_H,1$ and both endpoints of $\rho_2$, compare the chosen value with all four opening codes crossed with all four short codes for that two-share negative fixing. All 256 comparisons passed. The differences are affine on each intervening rectangle, so no interior point overturns the decisions. When a spot bid is withheld its subsequent short controls are irrelevant. An unobserved dependence at the other passive price can change such an unused control.

**Choosing a mode and size.** For the following comparison use a common $\rho$ at the two prices and the same capital for every plan. Solving every continuation first gives the following hourly mixed loss with two lots. Coefficients are rounded.

| Range | Basis 9 bid | Short at basis 25 with two shares and negative fixing | Expected loss |
|---|---|---|---|
| $-1\le\rho<\rho_L$ | Par less one tick | Post at mark | $.820993230+.066758792\rho$ |
| $\rho_L\le\rho\le\rho_H$ | None | Post at mark | $.802035014+.030966336\rho$ |
| $\rho_H<\rho\le1$ | None | Take | $.800071830$ |

At $\rho=-1$ repricing raises mean hourly cash from 9.97713190 to 14.63093993 tick-lots and variance from 324.656024 to 393.904066 tick-lots squared. Loss falls from .80007183 to .75423444. The installed two-lot mixed plan keeps the same distribution throughout the stress because it never uses an affected short order. It is also optimal against the worst possible dependence, even allowing different parameters by price. Every competitor has worst loss at least its loss at independence, where the installed plan minimizes loss.

With two lots required, mixed minimizes loss everywhere on Wide funding but maker leads on Sharpe exactly for $\rho_H<\rho<.23290593753$, with the upper endpoint rounded. Maker retains mean 10.10650194 and its variance is $322.26303529+46.65823495\rho$. The upper equality follows by equating the two variance-to-squared-mean ratios. At $\rho_H$ the selected mixed order is still passive. Its Sharpe is .00960868 per square-root second, dropping to .00922875 just to the right when it takes. This jump in the ratio coexists with continuity of the minimized loss. If both enrollments are allowed, one-lot mixed leads all six choices on both criteria, with loss .73455698 and Sharpe .01234001.

**Checks.** Reweight the affected settlement histories by $1-\sigma\rho(1-e)$ for $(1,1)$ and $1+\sigma\rho$ for $(2,1)$. Leave every other weight unchanged. Reconstruct cash from the spot purchase and sale, short proceeds less both possible covers, dated funding, fees and tickets. The [calculator](profile.py) and this ledger agreed on 17,216 histories across 76 plan evaluations, including repeated endpoint plans. Across the three services, sizes and modes, 162 checks at $-1,0,1$ reproduced the conditional eligible counts and the pooled joint law for every order. All 38 endpoint plans minimized loss. Another 60 comparisons recovered the loss on each piece from its affine coefficients. Only the two decisions above changed on reachable histories under a common parameter.

To verify the Sharpe comparisons, compute mean $m$ and raw second moment $r$ on each piece. Both are affine because a history can contain at most one affected order. The means and variances are positive throughout by endpoint checks and concavity of $r-m^2$. For two choices compare $f=m_1^2 r_2-m_2^2 r_1$ to zero. It has degree at most three. On $[l,h]$ put $x=(\rho-l)/(h-l)$. Expansion in $(1-x)^3,3x(1-x)^2,3x^2(1-x),x^3$ gives coefficients
$$
f(l),\quad f(l)+(h-l)f'(l)/3,\quad f(h)-(h-l)f'(h)/3,\quad f(h).
$$
The four weights are nonnegative and sum to one. For each claimed strict ordering all four coefficients had the same strict sign on each piece, apart from the final mixed versus maker comparison, which is affine with the crossing above. At a control switch use the actual tie rule before comparing moments.

### Can H07 depend on both customers filling together?

A dealer can get each hit probability right and price the pair incorrectly. On [Reliable immediate depth](environment.md#customers-in-two-correlated-assets) the first one-lot mixed decision to sell A and buy B can move from two immediate orders to a deep B bid and back to two immediate orders. Neither the displayed prices nor the covariance of price news change.

Keep the [H07 appointments](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#3-formal-problem) and vary only the dependence of the two hits in one window. Conditional on its history and directions, let the individual probabilities at the chosen prices be $p,q$. For $-1\le x\le1$ take
$$
 w=(1-|x|)pq+\max(x,0)\min(p,q)+\max(-x,0)\max(0,p+q-1).
$$
Both hit with probability $w$, only A with $p-w$, only B with $q-w$ and neither with $1-p-q+w$. Nonnegativity gives exactly the two endpoint bounds. At zero use independent uniforms. At $+1$ test both thresholds on one uniform, at $-1$ test B on its reflection about $1/2$. Draw afresh each date and use the same thresholds for all possible tickets, with narrower reach nested inside wider reach. This specifies the law before the dealer chooses prices. Keep direction pairs independent and fair and news independent of execution given directions. Neither ticket can depend on the other receipt.

In the [joint quote equation](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#4-policy), replace $pqD_{AB}$ by $wD_{AB}$. Against silence the conditional hit probability of the other book in A's reservation calculation becomes $w/p$ when $p>0$. Keep the charge on **all** shares and contracts at both innovations and pay for restoring each actual deviation. These are stresses of the published independent-arrival policy.

#### Which orders change when both dates have the same dependence?

With one known $x$, the last decisions compare affine scores on each side of zero. Split at intersections attaining the maximum. Average the winning lines over directions for each holding. On one such piece a first-date score is at most quadratic since the four weights are affine and so are the continuations. Split again at the winning intersections. At equality choose the smaller A code then the smaller B code. The [price codes](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#3-formal-problem) below give A first, with 1 and 2 for posts and 3 for immediate.

* **Reliable, one-lot mixed.** At initial directions $(-1,1)$ use $(3,2)$ on $[x_-,x_+]$ and $(3,3)$ outside. The thresholds are about $-.75272760$ and $.80095235$. On the pieces adjacent to $-1$ and $1$, respectively, the score of $(3,2)$ less that of $(3,3)$ is
$$
 \frac{82148651+107696830x-1910125x^2}{2^{28}},
 \qquad
 \frac{1349278509-1686122650x+1910125x^2}{2^{32}}.
$$
Each has one zero on its piece. The opening order on A stays immediate. The continuation after the B purchase changes even though its separate hit probability at either price stays fixed.
* **Patient, two-lot mixed.** Only one decision changes. At the second date, holding two contracts and two shares with directions $(-1,1)$, the advantage of $(3,1)$ over $(3,2)$ is $(3465|x|-2409)/65536$. Use the nearer B bid for $|x|\ge73/105$. The state including its direction pair has probability $(171-5x)/4096$ below zero and $(171-11x)/4096$ above. To obtain it, sum the first-date A-only fill weights with positive A direction and divide by 16 for the two direction draws. Multiply this probability by the positive part of the advantage to get the entire expected loss from ignoring the dependence. The largest is $363/524288$ tick-lots at $-1$.

Across the three markets, two clips and three modes there were 18 opening changes, all in maker or mixed, and 62 second-date changes. Four of the latter require holdings of zero probability under the opening decisions on either side and at equality. They concern Overlapping maker at $(1,3)$ twice for one lot and $(0,4)$ once for two lots, and Reliable maker at $(1,3)$ once for one lot. To bound the cost of keeping the original plan, evaluate it on the same pieces and subtract its quadratic score from the optimum. Check endpoints and any interior stationary point. The largest loss across the eighteen cases is $77667/131072$ tick-lots on Reliable two-lot maker at $-1$.

#### What if the dealer cannot identify the dependence?

Allow any conditional coupling with the same marginals at every decision. The continuation includes the worst future coupling. The cross difference does not depend on price for a given holding, direction and enrolled clip. Thus a positive $D_{AB}$ makes the lower endpoint worst for **every** ticket pair, a negative one the upper endpoint. Silence is immune. Take this endpoint first, then maximize over prices. Backward induction gives both a guaranteed score and a single feasible law attaining it against every alternative at each step. Private randomization cannot improve this bound. For a preselected policy use the same procedure without the maximization.

In all eighteen cases, both for the installed plan and the guaranteed optimum, $d_A d_B D_{AB}<0$ wherever both tickets are feasible. At the last date the product is $-2\eta v^2\rho n^2$. At the first date adding the cross difference of the four continuations gives at most $-5131/4096$. Thus the worst law uses the same uniform for directions alike and reflected uniforms for directions opposed. It concentrates joint fills when exposures reinforce each other and separates them when they would offset. Even the restriction to a law depending only on the two current directions permits this outcome.

The table gives **mixed** scores in tick-lots per hour. Both plans pay for restoration. The last column maximizes a rival's score even over favourable dependence.

| Market | Lots | Original at independence | Original worst | Best guarantee | Guaranteed plan at independence | Best rival bound |
|---|---:|---:|---:|---:|---:|---:|
| Overlapping | 1 | 4.460388 | 4.220768 | 4.237500 | 4.444176 | 4.078125 |
| Overlapping | 2 | 9.280436 | 8.529815 | 8.628912 | 9.061102 | 5.758443 |
| Reliable | 1 | 26.118632 | 25.561010 | 25.583121 | 26.036665 | 21.851563 |
| Reliable | 2 | 46.125130 | 44.734589 | 44.971735 | 45.915279 | 30.609050 |
| Patient | 1 | 10.058918 | 10.003729 | 10.003729 | 10.058918 | 9.765625 |
| Patient | 2 | 17.698001 | 17.560754 | 17.561446 | 17.696466 | 13.314453 |

Use the [same funded rivals](metrics.md#when-does-a-second-paying-customer-justify-joint-pricing) and their free terminal mark. M11 and H06 have a single executable book. Only M10 can benefit from choosing a favourable endpoint, and only at date two following a confirmed B fill. For that decision reverse the endpoint test, taking the maximum across sizes as well. For one lot the enlarged H06 score still bounds both other rivals. At two lots grant M10 the larger B clip and also allow unrestricted P1 trading alone. M10 then sets the bound on Overlapping and Reliable, P1 alone on Patient. Even the installed mixed rule clears these bounds. On Overlapping with two lots the guaranteed plan changes the opening sale pair from $(1,1)$ to $(1,3)$. It sacrifices about .21933 at independence to gain .09910 in the worst case.

#### Can the highest Sharpe change without repricing?

Keep all six original mode and size policies. Let each date and direction pair have its own mixture of independent, common and reflected uniforms. Hold those probabilities fixed across hours and draw independently at each appointment. This tests a common market for all plans. Use the [recurring gain](metrics.md#which-customer-mode-leads-as-the-two-marks-become-more-correlated) with the endowed stock's telescoping term removed. Write $m$ and $r$ for its first and raw second moments. Conditional on directions and allocations, add the variance of news on deviations to the square of the remaining cash gain to compute $r$.

There are $3^8=6561$ assignments choosing a pure law for each of eight date and direction cells. The pair $(m,r)$ for arbitrary mixtures is a weighted average of these points with the same weights for all policies. Each history uses each cell at most once. All vertex means and variances are positive, so mixtures have positive means and variances too. To certify a candidate $i$ over $j$, check
$$
  \left(\min_{\rm vertices}m_i/m_j\right)^2 >
  \max_{\rm vertices}r_i/r_j .
$$
Each ratio stays between its vertex extremes by positive denominators. Cross multiplication then gives $m_i^2(r_j-m_j^2)>m_j^2(r_i-m_i^2)$.

* On Reliable one-lot taker wins throughout. On Patient one-lot mixed wins throughout. The left side divided by the right exceeds 1.00319 and 1.05001 respectively against every competitor.
* On Overlapping two-lot maker clears that test against all except two-lot mixed. For this pair, direct comparison favours mixed at 15 assignments and maker at the other 6,546. These counts describe the constructed vertices. They assign no probability to a change of leader.

For a crossing on Overlapping, start at independence. At each appointment with probability $z$ use the common uniform if the dealer can sell both assets and the reflected pair otherwise. At $z=1$ the two-lot maker still earns more, 14.02230 against 13.62859, but has variance 420.86684 against 396.68324. Its Sharpe per square-root second is .01139189 against .01140454. Each mean here is affine and each second moment quadratic in $z$. Interpolate them at $0,1/2,1$. After removing a positive factor, $m_{\rm maker}^2r_{\rm mixed}-m_{\rm mixed}^2r_{\rm maker}$ has coefficients in ascending order
$$
\begin{aligned}
&564401060681149014015818733351,\quad -586940482585975013268432703068,\\
&-4193127335390353091019298262,\quad -98927381995635026040243676,\quad 577288602104726298448615 .
\end{aligned}
$$
The negative linear coefficient alone dominates the positive derivative term on $[0,1]$. The sign changes from positive to negative between $199391779/208800802$ and $201101598/210591305$. Maker leads below the unique tie at about .9549378024, mixed above.

**Checks and identification.** An independent solution with both marked positions reproduced all 720 baseline actions. Comparing each selected polynomial with its alternatives on 116 pieces gave 39,144 nonnegative gaps, counting the two sides of zero separately. Across 108 policy and law evaluations, reweighting [calculator](profile.py) visits by the lengths of the intersecting uniform intervals gave 211,552 positive histories. Their mean, second moment and charged score matched a separate calculation from holdings. Eight more paid replays checked the crossing including $z=.9$. To detect the problem, retain the paired receipts on **both** hits and misses at each date, side pair and price pair. With both orders submitted, compare the fraction of joint fills with the product of the two observed hit fractions in that cell. Pooling the directions can conceal the dependence. A withheld order supplies no such observation. Where joint outcomes are unidentified, the endpoint bound requires only the marginal hit probabilities and the unchanged conditional news law.

### What if a second H08 lot predicts a worse mark?

On [Rare second buyer](environment.md#two-orders-exposed-to-the-same-selection-law), the two-lot taker's guaranteed score can fall from 1.253235 to .167786 tick-lots per hour without changing the frequency of any fill quantity or even the probability of losing money. A dealer testing markout only per contact can miss the deterioration. A single lot still guarantees .703369.

Keep the [H08 selection game](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#3-formal-problem). At endpoint A change the available size on the primary customer only. At B change it on the secondary only. A bad sign means $j=-1$ for primary and $j=1$ for secondary. Keep the other customer independent of both sign and size conditional on activity, and keep independent news unchanged. The law is fixed before the private draw.

**A feasible stress for the whole menu.** Conditional on activity, the selected customer's contact of probability $p$ coincides with a bad sign with probability $p-p^2/2$ by averaging over the two signs. Split passive reach into disjoint intervals $(l,r]$ with endpoints $0,p_{\rm deep},p_{\rm near}$. Treat the separate immediate opportunity as $(0,u]$. Draw the two opportunities independently conditional on the sign. A passive customer in the first interval can reach either affirmative price and has the same available size at both.

In a band with mass $H=r-l$ and bad mass $B=H[1-(l+r)/2]$, the mass $J$ of two available lots and a bad sign must satisfy
$$
 \max(0,B-H/4)\le J\le\min(B,3H/4).
$$
Indeed the remaining three masses are $B-J,3H/4-J,H/4-B+J$. Dividing each sign's masses by $1/2$ and including its miss probability supplies a conditional generator. Preserve these totals and interpolate from $3B/4$ to the upper endpoint with weight $\xi\in[0,1]$ in every band. The lower endpoint gives a separate favourable check. Both extremes preserve the joint fill quantities, both sides' contact rates conditional on the mark, and the unconditional mark distribution. A one-lot order cannot distinguish these laws.

For a price code $i$, sum $\min(B,3H/4)-3B/4$ over all bands reaching it and call the result $D_i$, indexed by the appropriate side. In the [two score columns](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#4-policy), subtract
$$
 2ax\xi D_i\,\mathbf1_{\{\text{selected side requests two lots}\}}
$$
from that endpoint. Moving one extra unit from good to bad replaces $+a$ by $-a$ on that unit. Neither the opening and closing bills nor the charge for squared net inventory changes in expectation. The bound is sharp even allowing a different adverse assignment in every band. Every coefficient of $J$ in every row is nonpositive, and the upper endpoints are attainable simultaneously. If the adverse fraction is known only to be at most $\xi$, solving at that upper limit gives the best guarantee.

**What to measure.** On a submitted two-lot order let $I$ indicate contact, $K$ a double fill, $Z$ the signed price move in the order's direction and $t_i=t$ on primary or $1-t$ on secondary. Averaging over active hours and misses gives
$$
 E[ZI]=-ax t_i p(1-p),\qquad E[Z(K-3I/4)]=-2ax t_i \xi D_i.
$$
For the first equation the size does not enter. In the second, subtracting three quarters of the contact contribution cancels the original independent size law. Average those products by submitted price and side. When the first expectation is nonzero, dividing the second by the first identifies $2\xi D_i/[p(1-p)]$. A missing second lot on a one-lot submission supplies no information about $K$. The calculation requires complete receipts, clipping at two and the same conditional law on the submitted orders. [Calibration limits](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#9-calibration-interface)

#### Which tickets still earn their risk charge?

The scores below take the worse of A and B **after** weighting the private tickets. The last two columns use $\xi=1$. A fresh solution there protects against all the adverse assignments just described.

| Market | Mode | Original score | Original orders under stress | Repriced under stress |
|---|---|---:|---:|---:|
| Competing exposures | Maker | 7.567937 | 7.164006 | 7.222944 |
| | Taker | 1.392578 | .654297 | 1.269531 |
| | Mixed | 7.632461 | 7.293103 | 7.294356 |
| Rare second buyer | Maker | 3.791360 | 3.683808 | 3.694459 |
| | Taker | 1.253235 | .167786 | .703369 |
| | Mixed | 3.812859 | 3.270134 | 3.694459 |
| Deep discount | Maker | 15.247468 | 15.066560 | 15.066560 |
| | Taker | 12.843628 | 12.659058 | 12.659058 |
| | Mixed | 15.254776 | 15.072881 | 15.090011 |

Use the strategy's notation $i{:}z/l{:}y$ for the two price codes and offered lots. For every two-row support use the [equalizing weights](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#4-policy) with the revised columns.

* **Taker.** Competing and Rare switch from two to one at $1/6$ and $77/152$, respectively, including equality. Compare $(713-378\xi)/512$ with $325/256$ on Competing and $(20533-17784\xi)/16384$ with $2881/4096$ on Rare. Deep keeps two.
* **Maker** keeps the original support in all three markets. So does **mixed** on Competing.
* **Rare mixed** starts with $0{:}1/1{:}2$ and $0{:}2/1{:}1$. Just above the positive root of $660252708\xi^2+32644801147\xi-123072327=0$, about .0037697563, replace the second row by $2{:}2/1{:}1$. Above $721558311881/5785266342877\simeq.12472344$ also replace the first by $2{:}1/1{:}2$. The resulting policy equals maker. At each tie the earlier pair wins.
* **Deep mixed** increases the probability of $0{:}2/2{:}1$ against $1{:}2/2{:}1$ from $69/256$ to one. The first weight is $(63232\xi+5313)/[256(77-5\xi)]$ until $2057/9216$, then one.

For a certificate write $d_i=A_i-B_i$ for each complete row. On a segment with two rows, order them so that $d_i>0>d_j$, put $D=d_i-d_j$ and $N=B_j-B_i$. The probability on $i$ is $-d_j/D$ and the adverse weight on A is $N/D$. Check $0\le N\le D$ and $(B_i-B_k)D+(d_i-d_k)N\ge0$ for every eligible $k$. These inequalities make the selected value an upper bound against every alternative. For a pure row check its worse column against every row in that column, using A for the pure optima above. The expressions are at most quadratic. Testing endpoints and any interior minimum gives the stated pieces. The two Rare mixed thresholds come from equality for the entering row. On Deep the first weight reaches one.

#### Can loss counts or Sharpe reveal the problem?

Holding the original lottery fixed, **strict hourly loss probability is unchanged** on all nine illustrative services and roles. For example, Rare taker loses in 71.673584% of hours both before and after the stress. Its mean cash at $t=3/8$ falls from 2.281555 to 1.874512. To check this on a row with a two-lot order, condition on the other fill (zero or one). Let $L_{u,-}$ and $L_{u,+}$ count how many of the two independent news signs give negative [paid cash](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#8-derivations) with $u$ selected lots, given bad and good signs respectively. Reassigning one unit of probability from the independent allocation to bad double and good single changes the conditional loss rate by
$$
 \tfrac12(L_{2,-}-L_{2,+}-L_{1,-}+L_{1,+}).
$$
For Rare taker both pairs are $(2,0)$. The difference vanishes in all 150 comparisons over the entire three-market menu. This cancellation depends on the prices, fees and news support. It need not survive a new lottery. The amount lost can change even with the same number of negative outcomes.

With the installed orders and $t=3/8$, mixed, maker and taker respectively maintain the highest Sharpe on Competing, Rare and Deep throughout $0\le\xi\le1$. **After repricing**, mixed still wins on Competing. Maker leads on Rare, tied with mixed only above the second support change. On Deep the leader changes from taker to mixed at $\xi\simeq.01208862517$. The early change comes from moving probability toward the immediate primary purchase or sale while keeping the passive restoration. At $\xi=1$ the mixed Sharpe rises from .01923399 with the old weights to .02033517 with the new ones. Taker gives .01934503 per square-root second.

Here is a way to reproduce the small crossing. For a policy with common positive weight denominator $D$, write its first and second raw cash moments as $M/D,R/D$. Obtain the two numerators by multiplying each ticket's affine moment by its affine weight numerator and summing. Use the two-lot Deep taker with $D=1$, $M=(108407-567\xi)/8192$, $R=(1256515-19845\xi)/4096$. Until the mixed lottery ends use
$$
\begin{aligned}
 D&=77-5\xi,\\
 M&=(319362137479-21937689856\xi)/268435456,\\
 R&=(24065374814208\xi^2-2440469306543264\xi+8872519036282979)/274877906944.
\end{aligned}
$$
Compare $M_i^2 R_jD_j-M_j^2R_iD_i$ after checking $M>0$ and $RD>M^2$. For taker less mixed this polynomial has negative derivative and opposite signs at .0120886251667 and .0120886251668. On the remaining piece it is negative. For a sign certificate on $[0,1]$, write a degree $n$ polynomial with ascending coefficients $a_k$ in the basis $\binom nj \xi^j(1-\xi)^{n-j}$. Its coefficients are $\sum_{k\le j}a_k\binom jk/\binom nk$ by multiplying each $\xi^k$ by $(\xi+1-\xi)^{n-k}$. These give strict signs for all 69 denominator and moment checks, 28 further comparisons and the crossing derivative. The last Rare maker and mixed expressions are identical.

#### Does hiding both orders still help?

Give the [neighbours](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#11-neighbours-and-when-to-choose-it) the same size risk, full repricing and their enlarged permissions on Competing exposures. Even the original, unchanged H08 lotteries beat all three over $5/8\le x\le7/8$, $0\le\xi\le1$. The least maker lead is .00789957 tick-lots at $(5/8,1)$. The least mixed lead is .11139086 at $(5/8,0)$. These compare guarantees on 4,096 committed units each.

* H02's best one-sided lottery uses the two-lot secondary at code 2 and the two-lot primary at code 2 as alternatives. For H09's four fixed-size menus, price every row under B when the primary size limit is one and A when it is two. The largest resulting bound is attained by the single row $0{:}1/1{:}2$ under B.
* M02 sets the highest rival bound. It fixes both prices, randomizing sizes between $(1,2)$ and $(2,1)$. At first use codes $(2,2)$ with probability $(65904\xi+56372)/(134375\xi+95925)$ on the first size pair. Above .6499696841 approximately use codes $(0,1)$ and probability $(252\xi+40)/(499\xi+201)$. For the exact tie equate the scores and remove their positive denominators. The resulting polynomial $13281020408448\xi^3-16764617363633\xi^2-6161937193974\xi+7440672593367$ has one zero in the interval. Its derivative is negative at both ends and convex.
* To verify the fixed-price bound, use the two-row test for each of the six price pairs. If $N<0$, choose B and the first size pair alone. This occurs for $(0,1)$ below $18/247$ and $(0,2)$ below $1384297/5135325$. Testing the resulting row inequalities and comparing each alternative with $(2,2)$ leaves only $(0,1)$ capable of beating it. In the H08 comparison the worse original column is B for $\xi>0$. At $x=3/4$, subtract each candidate M02 score from that column. The maker gap at $(0,1),\xi=1$ is .00947947807, the mixed gap at $(2,2),\xi=0$ is .13366903215. Subtract the respective exact endpoint gaps from each of the two differences and clear positive denominators. The four residual quadratics are nonnegative by endpoint and interior-minimum checks. The winning supports pay the same two opening charges. Their gaps therefore scale by $x/(3/4)$. The dual inequalities against all other rows also hold at both activity endpoints and interpolate at fixed $\xi$.

**Settlement checks.** For each of the 159 menu rows across modes and markets, take each endpoint law, the independent sizes, both extremes and the halfway adverse assignment. Reweight [PairRound](profile.py) visits by the new conditional allocation mass divided by the original one. Recomputing signed principal, fees, messages, net close and news charge on 39,832 positive histories matched all 1,272 scores. At the physical mixture, 960 contact products and 360 double-fill contrasts matched the identification equations. Another 42 evaluations of original and repriced policies around the switches used 3,056 positive records across 80 row and law evaluations, counting reuse across parameter points.

### What if H09 loses a validation during a reduction?

The [public validation](environment.md#a-public-score-for-the-second-exit-lot) for window $k$ is due at second 480 from its start. This is second 120 of window $k+1$. Any first reduction has resolved by 114, but its second image has yet to arrive. A stop applied indiscriminately at this instant can prevent a required sale or cover.

Consider one fresh hour. Independently for each expensive outside ladder ($y=1$), its validation fails to arrive with probability $e$. All cheaper ladders validate on time. Actual images, private reports, funding and the firm reductions remain sound. Keep forecasts based on the validated prefixes. On the first failure deny new entries on both streams through the end of the hour. Keep the score pending, preserve the journal and require reconciliation before any new hour. This stress gives no time or price for resumption.

**Control at the boundary.** In the [dispatcher](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#5-algorithm), bar entry separately from clearance of an already funded reduction. At second 132 match the new image to its own first ladder and mark, confirm the first reduction and all older expiries and verify position $d\max(z-1,0)$. For a confirmed remaining lot, with the genuine order and wallet checks still satisfied, pass the cleared reduction view and execute at 144 or 150. The unrelated pending validation belongs to the other stream. It is not an outstanding trade. Withholding clearance blocks even this reduction. A bad reduction image, actual order uncertainty or failed funding still requires reconciliation. Do not override those checks.

Number the windows 1 through 8. Only a first validation failure on 4 through 7 can coincide with an owed second exit. Its following opening must have filled two. If a blanket stop suppresses that last message, the apparent gain at the current mark relative to closing increases by
$$
 h y_{k+1}+f+c+\mathbf1_{\rm taker}.
$$
This is the avoided displacement on the **current** ladder plus one fee, one message and possibly a tick for crossing. The dealer is left with one signed lot $d$. The comparison ends there. An unearned reduction, later reset or next customer cannot restore the account.

#### Which hours go missing?

Let $s=1-e$, $B_k=\sum_{r=1}^k y_r$ and $B_0=0$. Conditional on the two full four-record words the mass of first failure at $k$ is $e y_k s^{B_{k-1}}$. All reports succeed with mass $s^{B_8}$. Take $0^0=1$. The two-stream probability of a fully validated hour is
$$
 P_{\rm all}=\left(\frac{1048576-2097152e+1852800e^2-804224e^3+140623e^4}{1048576}\right)^2.
$$
The expression inside the square is the sum of each [stream word's probability](metrics.md#what-if-no-opening-was-authorized) times $s$ to the number of bad ladders in that word. The words are independent before applying the stopping rule. A common stopping time couples their payments.

Set $F$ to the first failed index or 9 if none. For $l=5,\ldots,8$ an opening can go ahead when $F\ge l-1$. In particular the fifth decision needs only the first **three** validations. Write $Y_l$ for the paid window gain with its mandated exits under uninterrupted service, allowing zero on withdrawal. Then
$$
 W=\sum_{l=5}^8 \mathbf1_{\{F\ge l-1\}}Y_l,\qquad
 EW=\sum_{l=5}^8 E[s^{B_{l-2}}Y_l].
$$
For the score subtract $v^2z_l^2/64$ at each served window on its actual fill $z_l$. For the complete-hour mean divide $E[s^{B_8}\sum_lY_l]$ by $P_{\rm all}$. For the strict loss, first condition on $F$ and the words, convolve the admitted payment laws and count sums below zero. The word after the stop is used only to integrate hypothetical outcomes. The dispatcher cannot see it.

At $e=1/2$ just 12.5495% of hours validate fully. The table compares tick-lots per started hour with the conditional mean on those retained hours. Both use actual reductions. The last column gives the probability per started hour that a blanket stop would leave an outstanding lot.

| Market | Mode | Paid mean | Mean on complete hours | Paid score | Strict loss | Owed second exit at failure |
|---|---|---:|---:|---:|---:|---:|
| Shallow | Maker | 4.37099 | 15.94279 | 3.97375 | .15565 | .08062 |
| | Taker | 3.37284 | 12.27931 | 2.93069 | .15943 | .06754 |
| | Mixed | 4.67785 | 17.22831 | 4.16737 | .08717 | .09450 |
| Noisy | Maker | 2.01135 | 6.89833 | 1.77337 | .25123 | .01157 |
| | Taker | 1.24486 | 4.07031 | .90885 | .19783 | 0 |
| | Mixed | 2.14697 | 7.33131 | 1.77439 | .16221 | .01157 |
| Costly | Maker | 3.68806 | 13.63432 | 3.61780 | .13612 | .04598 |
| | Taker | 2.78293 | 9.62957 | 2.71553 | .06081 | .02047 |
| | Mixed | 3.85959 | 14.00221 | 3.78288 | .08826 | .04275 |

For Shallow mixed, the probability that the second exit is due at failure is
$$
 C(e)=\sum_{k=4}^7 E[e y_k s^{B_{k-1}}\Pr(z_{k+1}=2\mid\text{words})].
$$
Use three quarters of the chosen contact probability for a two-lot order and zero otherwise. At $e=1/2$, $C=.09450067$. The joint probability of that event and $y_{k+1}=1$ is .03174012. A suppressed last exit therefore overstates marked wealth by 2.93698 tick-lots on average conditional on the event. The exposure probability peaks at .09480638 near $e=.46398210$. At $e=1$ it falls to .05874197 because many hours stop before any opening.

Across the entire interval the paid mean and score decrease strictly with $e$ for all nine policies. On complete hours the two conditional quantities increase strictly except on Noisy taker, which always asks for one lot and leaves both constant. On a single fresh hour the ratio of mean to standard deviation is largest for mixed on Shallow, maker on Noisy and taker on Costly, whether using every started hour or complete ones. Mixed earns the highest paid score on each market. There is no assumption about the long-run return during a stoppage.

For verification, group the word probabilities at each first failure by $B_{k-1}$ and for complete hours by $B_8$. Multiply by the corresponding cash or score before summing. This gives degree at most six in $e$ for the paid mean and at most eight for the complete numerator. Check the sign of the first derivative for a paid mean and of $N'P_{\rm all}-NP_{\rm all}'$ for a complete numerator $N$. For the ratios, compare squared means times opposing raw second moments since all means and variances are positive and the conditioning probability is common. Using the [polynomial coefficients](#can-loss-counts-or-sharpe-reveal-the-problem) on $[0,1]$ gives the stated strict signs and the two zero derivatives. For $C'$ the signs in order are $+,+,+,-,-,-,-$. Divide by $(1-e)^6$ and put $u=e/(1-e)$. After dividing again by $u^2$ the resulting function decreases strictly from positive to negative. The root is between .4639821022506 and .4639821022507 in $e$.

#### What can a rival infer from permission to trade?

Revisit [the first funded Shallow decision](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#11-neighbours-and-when-to-choose-it), window 5, keeping both competitors' stop rules identical. A rival denied the first label still knows that its validation arrived. Weight the earlier outcome $y_1$ by $s^{y_1}$ before averaging its ticket scores. The H09 forecast given the actual prior labels stays valid. Conditional on them, the earlier validation coins give no additional signal about $y_5$.

At activity $x=3/4$ the unconditional expected score advantage on this window is
$$
 \frac{1+s}{2\cdot 2^{28}}
 \begin{cases}
 12654315s+12303360s^2,&s\le3767/21991,\\
 1356120+6093675s+4386600s^2,&s>3767/21991 .
 \end{cases}
$$
The leading factor $(1+s)/2$ is survival on date 2 in the other stream. To recover the rest, group the public words by $(b_1,2b_3+y_3,b_5)$. For a common rival ticket sum its score loss relative to the ticket with the full record, weighted by word probability and $s^{y_1}$, inside each group. Minimize before multiplying by $s^{y_3}$. Only six groups have a positive gap for $s>0$.

* At $(0,0,0)$ and $(1,2,1)$ the rival takes two. Each minimized loss is $350955s/2^{29}$.
* At $(0,2,0),(0,3,0),(1,0,1),(1,1,1)$, each minimized loss before the $s^{y_3}$ factor is the smaller of $12015s/2^{19}$ for taking two and $(169515+548325s)/2^{26}$ for posting two at code 2. The former wins a tie. The two expressions cross at the stated cutoff.

As in the original comparison, one immediate lot covers the opening charge throughout $5/8\le x\le7/8$, so multiply the gap by $x/(3/4)$. At $e=0$ this gives the original $3945465x/67108864$. The advantage is strict until $e=1$. Then successful validation alone reveals the concealed zero label.

#### Can a partial journal estimate uninterrupted service?

Only under the specified missing-report law with $s>0$, known validation probabilities and unchanged potential orders and executions. Count paid $W$ directly for a stopped account. For the separate target $E\sum_l Y_l$, put $I_l=\mathbf1_{\{F\ge l-1\}}$, $J=\mathbf1_{\{F=9\}}$. Compare two estimates per **started** hour,
$$
 U=J s^{-B_8}\sum_{l=5}^8Y_l,\qquad
 V=\sum_{l=5}^8 I_l s^{-B_{l-2}}Y_l.
$$
Evaluate a term only when its indicator equals one. Each exponent then uses known labels. Both estimates have the target expectation because the conditional probability of observing a term cancels its multiplier. For $l<r$, $I_l I_r=I_r$. Consequently the earlier window's inverse probability survives in the cross term,
$$
 E[V^2]=\sum_{l=5}^8 E\!\left[s^{-B_{l-2}}\left(Y_l^2+2Y_l\sum_{r>l}Y_r\right)\right],\qquad
 E[U^2]=E\!\left[s^{-B_8}\left(\sum_lY_l\right)^2\right].
$$
For each word pair, use the [ticket mean](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#price-the-whole-ticket) evaluated at the actual label without the variance charge, average the squared cash over fill quantity and the two news signs and multiply the means for different dates. Group by the bad-label counts in these equations. Across all nine policies the second moments of $U,V$ have degrees eight and six in $1/s$, with positive leading terms. All eight nonconstant coefficients of $E[U^2]-E[V^2]$ in $1/s-1$ are positive, with zero constant. Thus $V$ has lower variance at every interior failure rate. The respective variances still grow as $\Theta(s^{-8})$ and $\Theta(s^{-6})$ as validation vanishes on bad ladders. On Shallow mixed at $e=1/2$ they are 8394.51 and 1749.58 versus 146.81 without interruption. At $s=0$ a required history can have zero probability of surviving. These estimators no longer apply.

**Checks.** On Shallow mixed, an independent sum over 65,536 word pairs matched the stopped laws. The [order reader](profile.py) checked 640 openings and 5,120 signed reductions, including both exits after a full fill. All those reductions were withheld on removing genuine clearance. The baseline matched 1,390 hourly outcomes. At $s=1/2,1/3,1/4$, direct enumeration of first failures with the actually observable weights matched the paid moments and both inverse probability calculations for all nine policies. The current ladder and the previous stream's validation retained separate identities throughout.

### What if displaying the first H10 bid changes the next offer?

On **Slow refill**, after selling one contract the dealer can bid for a share at the index. The mixed controller does so even though it will get another chance to buy. The value of showing the bid depends on what the supplier learns from it. If an unexpected offer stops further discretionary trades, the optimal first bid disappears at a display response probability of about **1.84%**. A dealer authorized to keep trading on the new information can keep bidding until about **21.09%**. The difference is the value of retaining the other client's order and the second hedge opportunity.

Use [H10’s five appointments](environment.md#a-hedge-supplier-that-reprices-the-next-offer) with both wallets, clip two and $x=3/4$. Change just the first supplier response, borrowing the idea of [supply conditioned on a firm display](environment.md#one-refill-before-a-two-lot-sweep) from M18. After a **passive** first bid for $n$ lots with allocation $l$, the supplier uses $n$ in place of $l$ with independent probability $u$. Immediate purchases always use actual size. With $B$ the unobserved response indicator, the published premium is
$$
 D_2=I_2H[l+B(n-l)],\qquad D_3=I_3 D_2,\qquad D_4=I_4(D_3+Hm).
$$
Take $B=0$ on silence or an immediate order. The usual recovery indicators are independent of $B$. Nothing changes in the distribution of current fills or in the mark. This experiment measures a possible failure of the execution-only law. The published profiles retain $u=0$.

#### What does the original controller refuse?

At second 132, $D_2>Hl$ contradicts the confirmed allocation. The [original callback](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.py) refuses that image even with clearance set. Freeze all optional trading. A subsequent zero premium cannot reinstate the mandate. For the stopped calculation assume separate, already secured authority to sell the $l$ shares and cover the $z$ shorts at the final index after checking both journals. These are passive closing prices. Verify the depth, time and actual balances again. An unexplained premium can also invalidate the original closing image. Without independent authority and execution evidence the two positions remain open and the following settlement cannot be booked.

For a posted underfill, the probability of stopping given $n,l$ is $u(1-\rho)$. All other outcomes have probability zero of this stop. Conditional on stopping, the first two tickets have already cost $2c$. There is no internal cover and no second purchase. Both news signs act on $z-l$. Subtract the purchase principal from the final spot sale and the final cover from the contract sale to obtain
$$
 Y_{\rm stop}=z(g+i_0-ao)+l(i_1-2)-v(j+k)(z-l)
              -2f(z+l)-c(3+\mathbf1_{l>0}).
$$
The score subtracts $2R(z-l)^2$ from this cash. The table uses the original mixed orders up to the stop. All entries are per started hour. Cash and score are tick-lots. For intermediate $u$, interpolate **each** column between its baseline and the $u=1$ outcome, starting the stop column at zero. The only changed draw is a single Bernoulli choice.

| Service | Stop at $u=1$ | Cash, baseline → stopped law | Score, baseline → stopped law | Strict loss, baseline → stopped law |
|---|---:|---:|---:|---:|
| Slow refill | $4563/65536$ | 17.753272 → 17.557900 | 15.248936 → 14.586884 | .438406 → .455133 |
| Narrow response | $27/1024$ | 19.196845 → 19.121914 | 15.761749 → 15.244654 | .439461 → .445622 |
| Costly delay | $4455/32768$ | 13.373733 → 13.025187 | 6.510241 → 3.928420 | .603566 → .623188 |

For example, Costly delay mixed opens with a two-lot post. After a sale of one or two it posts for that many shares. The stop probability divided by $u$ is
$$
 \frac{27}{64}\frac12
 \left[\frac14\frac9{16}+\frac34\left(\frac9{16}+\frac7{16}\frac14\right)\right]
 =\frac{4455}{32768}.
$$
The last summand includes the **partial** purchase. Conditional on the alert, cash averages $1387/44$ but the exposure charge averages $7335/176$. The dealer can lose score even while earning a substantial spread.

#### When should the desk change the bid?

Compare two contracts agreed **before** the opening. The first requires the stop above. The second permits trading against a supplier who can react to the full display. In the latter, validate $D_2$ against the first ticket as well as its receipt. At date 3 accept only persistence or clearing of the actual $D_2$. At date 4 accept only clearing or $D_3+Hm$. The largest legal premium at that last date is $4H$ because the first two-lot post can miss and the next two-lot purchase can fill. Among the winning mixed orders $D_4>2H$ occurs with probability zero, $567u/524288$ and $15309u/8388608$ in preset order. Even though $D_4$ cancels out of the sale proceeds, discarding such a closing instruction can leave both legs open.

Use the [accrued fee convention](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#continue-from-actual-inventory) and let $p_l$ denote the unconditional allocation law of the proposed first spot bid given $z$. Compute the later values on the admitted premium grid. To the original value of a positive passive bid add
$$
 u(1-\rho)\sum_{l<n}p_l\,[W(z,l,n)-V_2(z,l,Hl)].
$$
Under the stop rule, $W=V_4(z,l,0)-R(z-l)^2$. With the additional authority, $W=V_2(z,l,Hn)$. The subtraction removes exactly the original continuation conditional on persistence. A recovery at date 2 already leads to the correct zero-premium state. Neither the first news exposure nor the opening receipt changes. The original expected value of silence therefore remains the comparison point.

For Slow refill at $z=1$, subtract silence from the value of posting one at code 2. With $(1-p_A r)(1-\rho)=(1-135/256)3/4$ multiplying the lost continuation, the two differences are
$$
 \frac{46993}{1048576}-u\frac{10207923}{4194304}
 \quad\text{and}\quad
 \frac{46993}{1048576}-u\frac{3564297}{16777216}.
$$
The first gives $187972/10207923$ and the second $751888/3564297$. At either threshold choose silence. Equal score need not imply equal cash. At the first boundary, withholding gives 18.033266 per started hour against 17.749675 for displaying. The expected sum of squared residuals rises from .664577 to .739576. Multiplying the increase by $121/32$ accounts for the entire difference before rounding.

Keep the stop rule and optimize all orders again. The mixed opening stays fixed on each market. The table gives the first hedge as (code, lots) after each possible positive sale. Code zero buys immediately. At each lower boundary the new row applies.

| Service and range of $u$ | Opening sale | After one | After two |
|---|---|---|---|
| Slow refill below $187972/10207923$ | (0,2) | (2,1) | (1,1) |
| Slow refill from $187972/10207923$ | (0,2) | Skip | (1,1) |
| Narrow response throughout | (1,2) | Skip | (1,1) |
| Costly delay below $3670016/34898789$ | (1,2) | (1,1) | (1,2) |
| Costly delay from $3670016/34898789$ to below $114688/691569$ | (1,2) | (1,1) | (0,2) |
| Costly delay from $114688/691569$ | (1,2) | (0,1) | (0,2) |

On Costly delay the three candidate scores have intercepts $(55922548211,53841649139,53445287411)/2^{33}$ and slopes $(-22177675827,-128\cdot18672363,0)/2^{33}$. Equating consecutive lines gives the two switches. After the second, taking on the first hedge date removes the risk of this stop. The dealer can still post on the client book and on the final sale. With full authority to recognize display responses instead, the original mixed hedge choices remain optimal on both Narrow response and Costly delay throughout. Only Slow refill switches at the higher boundary above.

#### Can the one-date rival win?

Give the [one-successful-date dealer](metrics.md#what-is-a-second-hedge-date-worth) the same stop rule, customer prices and independent closing rights. Let it optimize from the start. Against the **unchanged** H10 mixed plan it wins strictly above $4538752/10207923$ on Slow refill and above $3848933/34898789$ on Costly delay. It never wins on Narrow response. Even H10 taker beats the unchanged mixed score on Costly delay for $u>320765705/821395401$. Taker never displays a first hedge. With **both** mixed plans optimized, H10 retains a strictly positive advantage. The minimum gaps in preset order are .049698, .195148 and .011388 tick-lots to six places. The other two rivals remain inside the one-date menu because a fresh internal fill following a positive spot purchase exhausts the two-lot cap.

To check the inequalities, for $a$ positive price codes enumerate silence, $a$ single-lot openings with $1+a$ possible responses and $a$ two-lot openings with $(1+a)(1+2a)$ contingent responses. This gives 37 maker, 9 taker and 97 mixed plans. With no spot rights just seven mixed openings remain. Each plan has an affine score after the later decisions have been solved. Intersect its weak inequalities against every competing line with $[0,1]$. Compare surviving lines at every endpoint of either dealer's intervals, breaking ties by smaller size then smaller code. At zero response probability on Narrow response the one-date rival ties between bidding for one and two after two sales. Use one. For the stop rule, 108 evaluations of winning plans at $u=0,1/2,1$ checked the scores against 26,080 histories, settling each stopped path from its original principal and actual mark revisions. A separate sum over 10,472 histories for the two mixed mandates with continued authority matched all 27 scores including ties. The original unrestricted laws also matched the [shared calculator](profile.py).

For calibration, use first posts with $l<n$ and retain the stopped records. The fraction with $D_2=Hn$ estimates $(1-\rho)u$. On fully filled positive posts the fraction with $D_2=Hl$ estimates $1-\rho$. Their ratio identifies $u$ only with both kinds of observations, common recovery and positive persistence. When recovery is certain the effect is unobservable and has zero value here. A shift in demand following a displayed order would require a different contact law.

### Which H10 hedge is authorized after a partial sale?

There are two tests. A state can occur under *some* feasible sequence of orders, yet be impossible after the orders in the selected [hedge plan](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#5-algorithm). Even a state that passes both tests still needs a confirmed journal.

**An extra receipt.** In Costly delay taker, a two-lot mandate sells at most one contract. At second 72 with mark 8195 a confirmed sale requires a one-lot spot order at 8197, with ceiling 8197.125 and expiry 102. The full value table also contains a best response to two contracts. A duplicate receipt incorrectly certified as two sales previously authorized a purchase of two. If every one-lot sale is counted twice, the chance of acquiring excess stock would be
$$
(3/4)(10/16)(7/16)(3/4)=315/2048 .
$$
The first factors are activity and sale contact. The last two are spot contact and availability of two. The portion with a positive opening pressure sign is $5/8$ of this, or $1575/16384$. This calculation stipulates the duplicate. It supplies no estimate of reporting reliability.

**How to test the state.** Start with just $(s,y,D_0)=(0,0,0)$. For each supported state use only its chosen ticket. Advance the holdings through every allocation of positive mass, then apply the actual recovery law to the outstanding premium plus $H$ times new spot purchases. Union the resulting triples for the next date. By induction every included triple has a positive-probability path from flat, and every possible prefix of the selected plan is included. Store these keys through date three. The full value table remains available to price alternatives.

On both caps, the three markets and three roles, take all 27 combinations of the three forecast levels. For each case use reported recovery, zero recovery and certain recovery. The 1,458 plans have 20,169 discretionary cells in aggregate. At each interior recovery the one- and two-lot grids have 11 and 22 cells respectively. At an endpoint the premium is determined by holdings at dates two and three, giving 9 and 16. The independent fee-date recursion reproduced every choice and value.

Across 27,945 views including the close, 23,658 had a path under the chosen orders. The new test preserved all 7,995 optional and 5,463 closing responses on these views. Of the remaining 4,287, certifying the holdings alone used to produce 144 first hedges, 336 internal covers and 300 late hedges. All 780 are now withheld. The 855 nonempty terminal responses outside the selected paths require independent confirmation of the actual holdings and authority to close. A withheld hedge does not discharge either wallet.

The plan constructor computes its own immutable table and permitted states. Replacing a clip recomputes both. Verification rejected 18 attempts to supply another order table, 54 restricted comparison plans presented for dispatch, 108 invalid caps and 144 Boolean movement forecasts. It also rejected 180 invalid physical movement inputs before reusing a market. A forecast can be fractional. The actual contract requires whole ticks.

### Why can two shares at the close have one unit of impact?

At date four the residual premium can be $0,H$ or $2H$ when both spot purchases filled one each. The earlier premium may have cleared before the second purchase. A check restricted to zero or $Hy$ would sometimes suppress a valid close in eight of nine ordinary market and mode combinations at cap two.

On Slow refill mixed, consider tickets $(0,2),(1,1),(0,1),(1,1)$ and allocations $(2,1,0,1)$. Require the first response to clear at either intervening gate and the last to persist. The path mass over mark signs is
$$
\frac{27}{64}\frac{15}{16}\frac38
\left[1-(3/4)^2\right]\frac{15}{16}\frac34
=\frac{382725}{8388608}.
$$
Both closing orders have size two. The six-tick premium on the last ask lowers the spread component by six and raises the basis component by six. The sale price is unchanged. Both spot purchases cost one tick relative to the mark, the opening earns 36 before selection, eight executions in lot units cost one in fees, and six submissions cost $3/4$. Only one net lot faces the first news shock. Thus cash is $129/4-4o-11j$. With $E[o\mid\text{sale}]=1/4$ the mean is $125/4$. The physical score is $125/4-121/32=879/32$.

### When does an H10 second hedge protect a losing hour?

On Slow refill taker, two sales followed by an unfilled one-lot hedge and a missed internal cover leave $(t,s,y,D_t)=(3,2,0,0)$. With the ordinary slope and adverse amplitude two, consider news estimates near $\sqrt{104}$. The mass of this inventory is
$$
(3/4)(12/16)(3/4)(9/16)(6/16)=729/8192.
$$
The last two factors are misses. Both hedge orders beat silence near this boundary. The second share costs an additional two ticks now, one on sale, and two fees of $1/8$. Both sizes incur the same submissions when they fill. Conditional on the extra allocation the final squared exposure falls from one to zero. The advantage of requesting two is therefore
$$
(7/16)(3/4)(\hat v^2/32-13/4).
$$
The smaller request wins equality. These are the only differing decisions on the two grids for the following reports.

The published binary32 decimal 10.198039 squares to less than 104. The widened decimal 10.198039054870605 squares to more. At $o=j=1$ the mark is 8205. The exact mass of this signed state is $(729/8192)(5/8)(1/2)=3645/131072$. At 192 the spot IOC has ceiling 8207.125 and expiry 222. Caching the unconverted inputs formerly made both sizes follow the first report. After normalization the short, widened, short sequence requests one, two, one. Reversing the starting precision gives two, one, two.

**What changes in the account?** Couple both policies using the same contact and customer size. Only mass $21/64$ at this inventory changes the final allocation $m$ from one to two. With a positive purchase all six orders are sent. By the [paid gain identity](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#3-formal-problem),
$$
Y_m=131/4-4o-(13/4)m-22j-11k(2-m).
$$
Here $Y_2\ge1/4$ and $Y_1<0$ only for three positive signs. The opening sign conditional on two sales is positive with probability $5/8$. The two independent news signs remain fair. Before using the observed mark, strict loss falls by $(21/64)(5/8)(1/2)^2=105/2048$. At the particular mark 8205 the first two signs are known, giving a reduction of $21/128$.

At this inventory the larger request costs $273/256$ in expected cash. At physical volatility eleven it reduces the risk charge by $2541/2048$, improving score by $357/2048$. Multiply each change by $729/8192$ for the full hour. Cash falls by $199017/2097152$, score rises by $260253/16777216$ and loss probability falls by $76545/16777216$. Reconstructing cash independently on all 120 and 136 paths matched the [shared calculator](profile.py).

### What was due at the late H10 decision?

The first individual verification of these revisions recorded a mixed Costly delay call taking 13.195791 ms elapsed and .096125 ms on its thread. The markout estimate was half the physical amplitude. The 10 ms limit applies to elapsed time. Replaying all 15,568 calls in the group took at most .054459 ms per decision.

Input 476 at repetition five was a **pass**. At 132, two short contracts were matched by two shares. The marks had moved from 8192 to 8189 and then 8204. The two offers were 8218 on spot, with $D_2=12$, and 8200 on the perpetual. Even at that discount the internal buyer has no remaining right. A purchase would leave more spot than outstanding contracts. The next optional spot purchase is also barred for either recovery outcome.

The report requires negative opening pressure, two contracts sold, two spot shares acquired, a surviving first premium and positive first news. Its exact mass is
$$
\tfrac12\left(\tfrac34\tfrac9{16}\tfrac34\tfrac34\right)
\left(\tfrac7{16}\tfrac34\right)\tfrac12\tfrac12
=5103/524288.
$$
The opening parentheses include activity, contact, pressure multiplier and size. If the journal confirms both earlier positions and the closing rights remain secured, the dealer must still sell two spot and buy two contracts at the final mark. The four possible pairs of mark and premium have conditional masses $3/8$ at each of $(8189,0),(8219,0)$ and $1/8$ at each of $(8189,12),(8219,12)$. Use the mark less $1/8$ for the spot floor and the mark plus $1/8$ for the contract ceiling through 282. Keep the orders and proofs separate.

The spot entry was at 8190 and the contract sale at 8211. Each account pays $3/4$ for four executed lot units and two submissions. Spot and perpetual earnings are respectively $(-11/4,173/4)$ at 8189 or $(229/4,-67/4)$ at 8219. All six matching histories among 280 therefore earn $81/2$ conditional on both closes. A delayed pass costs no omitted trade here. Without a certified completion both obligations remain unresolved.

The full individual repeat passed 974,400 timed decisions at a maximum of 9.314 ms rounded up, 351 formula comparisons and 864 simulation comparisons. Both generated blocks reproduced under the revised rule.

### Can the H11 opening and receipt list be changed separately?

Doing so can strand the entire fill. On Expensive news mixed, clip two and rival capacity two, the ordinary immediate order buys one at 8185 with an all-in ceiling of 8185.125 through 55. Replacing only the selected quantity by two leaves a valid-looking order. It buys both contracts with probability $(7/8)(13/16)=91/128$. The old receipt list still names a one-lot request, so it cannot authorize the closing sale after that purchase.

For each of the 18 ordinary plans and both capacities, substitute each other positive opening legal for the mode and clip. The earlier dispatcher accepted all 144 substitutions. Every positive receipt from the new ticket then failed the original closing test. The [revised controller](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.py) computes both winning orders and their receipt list on construction. It rejected all 144 substitutions and 36 attempts to add an impossible closing mark. The fixed tickets used to compare mandates have no live dispatch rights.

### Why allow an H11 reply the dealer never predicted?

Take the correct capacity report and the true physical price support. For each selected order, form three sets of possible receipts, using the forecast best reply, the actual best reply, or every legal reply. A key contains capacity, opening code and size, direction-adjusted inventory and direction-adjusted mark change. Count each key once per plan before expanding the two directions. For each reply, walk the one- or three-lot customer through the price levels in priority order and combine each allocation of positive probability with both news signs.

| Cases | Plans | Capacity rows with different replies | Rows with different receipt sets | Plans missing an actual reduction if only predicted replies are allowed | Missing keys |
|---|---:|---:|---:|---:|---:|
| Ordinary and six separate forecast shocks, both clips | 126 | 46 of 252 | 16 | 5 | 10 |
| All 27 forecast triples, both clips | 486 | 264 of 972 | 88 | 21 | 42 |

The larger panel has 7,626 keys over legal replies, 7,456 under the predicted reply and 7,280 under the actual reply. There are 218 forecast-only keys and 42 actual-only keys. Each of the latter requires a one-lot reduction after a partial fill. An independent reconstruction checked 31,104 signed views, including inconsistent reports. The original order and its actual fill must still be identified in the journal.

**One physical execution.** On Expensive news maker or mixed at half the slope, let $K=2$. The first order is $(2,2)$. The dealer expects $(4,1)$ behind it, but the actual reply $(1,2)$ buys the first two lots from a large seller. A third lot reaches the dealer with probability
$$
(57/64)(7/8)(1/2)(225/256)=89775/262144
$$
conditional on capacity, or half that before the report. With a bid at 8183, the signed revisions $-9,+7$ give marks 8183 or 8199. A forecast-only test would expect two lots after this large seller and refuse both one-lot receipts. The marked opening gains are $-1/4,63/4$. Selling the confirmed lot passively at the new mark leaves $-1/2,31/2$, with mean $15/2$. Refusing the reduction leaves a live position.

**If the rival’s costs move after commitment.** Keep our original ticket. At each rival premium $w=0,1/8,\ldots,16$ recompute the reply and allocations. Of 4,644 cases over 18 plans and two capacities, 3,235 change the response and 382 require a reduction excluded by the old reply. All 382 concern maker or mixed with clip two, capacity one and first order $(4,2)$. For reply $D$ let $A_D$ denote its score with zero premium and $B_D$ its expected allocation. Solve $A_D-wB_D\ge A_E-wB_E$ against all four other replies including silence. At equal scores use the earlier menu entry.

* On Residual sale the level-three single earns $14898299/8388608-(1771875/4194304)w$. At $14898299/3543750$ the rival withdraws, first at $34/8$ on the tariff grid. Now a small seller reaching level four gives us a single lot with conditional probability $398671875/4294967296$. A purchase at 8184 followed by a sale at 8194 or 8198 earns 9.5 or 13.5.
* On Expensive news the level-three single stays first through $114699/28472$. The level-four single then ties our price and queues behind us. The rival withdraws from $260056552691/36358875000$. On the grid these changes begin at $33/8$ and $58/8$. Both permit a one-lot receipt with conditional probability $558140625/17179869184$, the small-customer probability times the level-four reach.

This stress changes what the rival does after we have committed. A change to our contract requires renewed clearance.

### How can a change of forecast precision move H11 to the touch?

On Expensive news mixed at cap two, use the ordinary slope and adverse amplitude one. Write $z=\hat v^2$, $r=225/256$, $p=57/64$ and $h=(7/16)r^2$. Suppose the first dealer posts $(3,1)$ and the second can sell or buy two. The [reply scores](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#4-policy) of $(4,2)$ and $(2,1)$ are respectively
$$
(7/16)r^3 p(155/8-z/8)-1/8,
\qquad (7/16)r(251-z)/32-1/8.
$$
The deeper order receives two only on a large arrival. The second option goes ahead of the first dealer. The scores cross at $z_0=184079299/1837049$. Code two wins equality. Moving ahead deprives the first dealer of the small customer on mass $h(1-p)=2480625/67108864$.

At this boundary our level-three score falls from $h(283-z_0)/32-1/8$ to $hp(276-z_0)/32-1/8$. The immediate single earns $(91/128)(187-z_0)/32-1/8$. The three values are 1.80554681, 1.52855079 and 1.80333344. The winning ticket switches from the post to the immediate order, so even the optimized score drops by $1065895439/481571373056$. With capacity one the immediate order wins on both sides.

The published decimal of the binary32 signal is 10.010185. The widened report is 10.010185241699219. Their squares straddle $z_0$. Check the 11 first actions and all five or nine replies at each outer endpoint and at the crossing, using the appropriate limiting responses on each side. For a fixed pair the score is affine in $z$, so those inequalities suffice over both intervals. The old cache used the first report for both. The new one reproduced the expected alternation starting at either precision.

**Which order and which close?** At 12, a purchase with $K=2$ has probability $1/4$. Post one at 8182 or buy immediately at 8185, with respective ceilings 8182.125 and 8185.125 through 55. With true volatility eight the physical reply to both is $(4,2)$. The fill probabilities are $h$ and $91/128$. The post loses only on a miss. The immediate order loses on a miss or unfavorable news. The physical charge is twice the fill probability. Summing all 280 physical paths gave the following changes from the post to the immediate request.

| Conditioning | Expected gain | Risk charge | Score | Strict loss probability |
|---|---:|---:|---:|---:|
| Both capacities, both directions | $39115139/67108864$ | $391097/1048576$ | $14084931/67108864$ | $-18361/2097152$ |

Conditional changes at $K=2$ are twice as large. At $K=1$ they vanish. Retain the original decision through the close. Switching to the other plan after opening would fail the ticket match on mass $354375/2097152$ for the post or $91/256$ for the immediate order. For example, with a buy, a large seller and negative news the mark is 8183. At 72 the opening plan requires a one-lot reduce-only sale there, net floor 8182.875 through 102. The two opening prices give completed cash $1/2$ and $-5/2$. Losing the plan cannot discharge this obligation.

The full individual check passed 289,408 timed decisions with a maximum of 2.069 ms rounded up, 291 formula comparisons and 864 simulation comparisons. The baseline and robustness tables reproduced unchanged.

### What if H11 learns the rival’s capacity from an imperfect report?

On **Residual sale**, the value of a capacity report depends on the decision it supports. The [first dealer](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#4-policy) starts changing its maker order just above 58.13% accuracy. It beats the one-lot alternatives on Sharpe only above 85.87%. Using the same report to decide whether a fill is possible can leave a real contract open even at 99% accuracy.

Keep the three [competition markets](environment.md#a-second-dealer-responds-to-the-first-firm-quote) with clip two and $u=1/2$. Change only the report to the first dealer. Conditional on either true capacity $K$, a report $\widehat K$ is correct with probability $\alpha\in[1/2,1]$ and otherwise gives $3-K$. Draw the error independently of the customer, reach, sign and news. The second dealer knows its own capacity and sees the standing order. Each visit starts afresh. The baseline requires a binding capacity declaration. This stress asks what a separately authorized service using an estimate would require.

#### Can a bad report prevent a good reduction?

First send the original ticket for $\widehat K$ and apply the original receipt test as if $\widehat K=K$. On the report of one lot, maker and mixed both post two at level $i=4,4,3$ in market order. If $K=2$ the best reply is two at $i-1$. When the three-lot order reaches level $i$, two go to the rival and **one** to the first dealer. The signed revision is $dX=-a\pm v$. At capacity one, even a better rival price leaves at least two lots for that display on a large sweep. A small sweep cannot generate either of those revisions on these presets. The first dealer therefore refuses its own one-lot reduction at second 72.

The probability per visit is $(1-\alpha)A$, where $A=p x b r^{i-1}/2$. The half is the probability of true capacity two. Conditional on refusal each direction and each news sign have probability one half. The table marks the open position after paying the opening fee and message. An authorized passive close would cost another $f+c=1/4$ and extinguish it. Without a close the gain is still exposed. Taker has no such rejection because the early order trades with a different customer.

| Service | $A$ | Signed revisions | Marked gains at refusal | At least one refusal in 720 visits at $\alpha=.99$ |
|---|---:|---|---|---:|
| Residual sale | $1196015625/8589934592$ | −6, −2 | 1.75, 5.75 | 63.33% |
| Expensive news | $4544859375/34359738368$ | −9, 7 | 1.75, 17.75 | 61.44% |
| Costly competition | $2480625/16777216$ | −3, 1 | 3.75, 7.75 | 65.54% |

Up to the first refusal and with operating credit, independent renewals give survival $[1-(1-\alpha)A]^{720}$. To keep the probability of any such failure below 5% requires $\alpha>1-(1-.95^{1/720})/A$. All three thresholds exceed .99946. This calculation assumes no other reason to stop. It does not treat an unresolved account as flat in the next hour.

**Receipt rule for the altered contract.** Retain the authenticated journal $(d,\widehat K,i,n)$, including the actual price and size selected on that report. In the [preparation step](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#5-algorithm), take the union of supported $(Y,dX)$ over true capacities having positive probability given $\widehat K$ and every legal rival reply for each. Intersect with any stronger confirmed evidence. Still require the matching decision, actual private fills, clearance, no unresolved order and the correct clock and book. With a binding declaration or $\alpha=1$ the original check applies. Never reinterpret a contradictory binding declaration as an estimate after seeing the fill.

For $\alpha<1$ the only new pairs on these presets are $(1,-a\pm v)$ on report one with a two-lot post at level two or farther. At level one the rival cannot lead. A one-lot request cannot lose a second allocation. Report two already permits every smaller rival order. The [matcher](profile.py) replayed 936 grouped histories across nine original plans and both report outcomes. For all 69 single tickets counted across markets and modes, the union admitted 2,208 of 6,900 closing statements including 72 newly legal ones. It rejected 4,692 inconsistent statements and another 8,832 with altered clearance, pending balance, time or journal code. All comparisons below require valid reduction authority.

#### Which orders use the report?

Estimate the error rate from reports paired with independently certified capacities, including visits with no order. A one-lot reply alone leaves both capacities possible. Both reports have probability $1/2$. Given report $\widehat K$, the probability of $K=\widehat K$ is $\alpha$. For every legal opening $A$, compute the two [conditional scores](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#4-policy) using the true response at each capacity. Select the first maximizer of
$$
 \alpha V_{\widehat K}(A)+(1-\alpha)V_{3-\widehat K}(A).
$$
Use the same weights on conditional expected paid gain $m$ and raw second moment $N$ of the chosen action, then average over the two reports. The hourly score chooses the ticket. The ranking of modes uses $m/\sqrt{3600(N-m^2)}$ with the unconditional moments. Averaging rival sizes first would change the FIFO allocation.

Each pair in the table gives (level, lots). Level zero is immediate. The last column gives the exact condition for replacing the indicated ticket. Keep the initial order otherwise. Taker ignores the report and takes two, one and two lots respectively across the three markets.

| Service | Mode | Report | Initial | Replacement | Condition |
|---|---|---:|---|---|---|
| Residual sale | Maker | 1 | (1,2) | (4,2) | $\alpha>536359724/922640625$ |
| Residual sale | Maker | 2 | (1,2) | (2,1) | $\alpha>3671/4275$ |
| Residual sale | Mixed | 1 | (0,2) | (4,2) | $\alpha>1492320244/1537734375$ |
| Expensive news | Maker | 2 | (4,2) | (1,2) | $\alpha\ge11737868323/19477968750$ |
| Expensive news | Mixed | 1 | (0,1) | (4,2) | $\alpha>4682777881/6492656250$ |
| Costly competition | Maker | 1 | (1,2) | (3,2) | $\alpha>219692/320625$ |
| Costly competition | Mixed | 1 | (0,2) | (3,2) | $\alpha>6074692/6091875$ |

For a market and mode with only one row, use its initial ticket on the other report throughout. For example, on Residual sale after report two, $(1,2)$ scores $2859/2048$ at either capacity. Ticket $(2,1)$ scores $51029/32768$ if the report is right and $54491/131072$ otherwise. Equating the weighted values gives $3671/4275$. At equality the lower code wins. Check each row by comparing the selected line to the entire ticket menu at both endpoints of each interval. Affinity preserves every weak inequality between them.

**Mode selection.** Maker leads on Residual sale and mixed on Costly competition throughout. On Expensive news, mixed leads through $\alpha=4682777881/6492656250$, inclusive. Above it taker leads. At the switch the two mixed actions have equal score. Replacing the immediate order on report one raises unconditional mean cash from 4.029541 to 4.155554 tick-lots at the boundary but lowers Sharpe from .009242902 to .007615263. Taker's .007775620 lies between them. Better information can change the preferred mode even when the optimal score within every mode is nondecreasing.

#### When is a one-lot rule preferable?

Give both sides the same noisy report on Residual sale. Keep the [neighbour menus](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#11-neighbours-and-when-to-choose-it) and $1/2\le s\le3/4$, $w\in\{0,1/8,1/4\}$. Here $u=1/2$ remains fixed. A single lot posted at level four on either report earns Sharpe .007607935 with a passive close. It beats the score-maximizing H11 maker through $\alpha=3671/4275$. Above that threshold the maker beats every distinct active plan among all 441 combinations. The rival restricted to the first two passive levels can tie the maker through the first switch at $536359724/922640625$, then loses strictly.

There is a different boundary if a picker can choose the entire rule to maximize Sharpe. Compare $S$, the constant one-lot plan above, with $D$, the two passive orders $(4,2)$ and $(2,1)$ on reports one and two. For **all** report qualities either $S$ or $D$ is best among the 441. The crossover lies in
$$
 .76539176356787 < \alpha_* < .76539176356788 .
$$
$S$ wins below, $D$ above and both tie at the root. At accuracy .8, for instance, $D$ earns .007684509 against .007607935 for $S$. The optimal maker under the inventory charge still uses $(1,2)$ on report two, earning .007400822. Its score of 1.498752 beats 1.465240 for $D$. Changing the objective changes which information is worth acting on.

**Certificate.** Between switches, $m,N$ are affine in $\alpha$ for any fixed pair. On an interval $[l,r]$ with endpoint means $m_l,m_r$ for the first pair and raw second moments $N_l,N_r$ for the challenger, put $t=(\alpha-l)/(r-\alpha)$. The product $m^2 N$ across these two plans, multiplied by $(1+t)^3$, has coefficients
$$
 (m_l^2 N_l,\ m_l^2 N_r+2m_l m_r N_l,\ m_r^2 N_l+2m_l m_r N_r,\ m_r^2 N_r).
$$
Subtract the coefficients with the plans interchanged. Use the leading coefficient at $r$. With both means positive this tests the [Sharpe ordering](metrics.md#when-a-smaller-rival-favours-taking). A negative or zero challenger mean cannot beat a positive one. In the mode test all four differences have one strict sign for each pair on each of the 4, 3 and 3 intervals in market order. Check the selected ticket at a tie using the indicated weak or strict boundary.

For $D$ against $S$ the signs on $[1/2,1]$ are $-,-,+,+$. Dividing by $t$ gives a strictly increasing function for $t>0$. Direct rational evaluation yields opposite signs at the bracket endpoints. To reproduce it, the moments for $S$ are $(30389485829/2^{35},1246955201671/2^{38})$. For $D$ they are $(21008048227/2^{34},5427434725217/2^{39})$ at $1/2$ and $(121842123283/2^{36},8985852369467/2^{39})$ at one.

Exclude the two plans and silence. All four coefficients are strictly positive against each of the remaining 438 plans for $S$ up to the **upper** bracket endpoint and $D$ from the **lower** endpoint. For the actual maker, $S$ beats each of the first two policies on its closed interval. Against the two-level menu all 167 other active plans lose on the first interval, and all 168 lose on the next two. The [calculator](profile.py) reproduced the allocation moments with each opening held fixed across capacities and the appropriate charge for each exit. These tests passed at both endpoints of $s$ and each of the three $w$ values. Neither $S$ nor $D$ uses the immediate customer. For fixed reference moments, comparing against a mixture adds the reference second moment times the variance of challenger means to the weighted comparisons. This proves the same bounds for intermediate $s$ and independent private lotteries on the admitted plans.

### Can H12 predict every queue change and still get the fill wrong?

On Fast refill, post two behind the outside share. Let the first request trade that outside share, then let another supplier join behind us at 35 seconds. At 40 seconds the displayed quantity falls from three to two. A trade fills our first share. Cancellation by the last supplier leaves our two shares first in line with no fill. If the opposite queue empties next, the same history of displayed quantities and the same new midpoint lead to different inventory, fees and exit orders. [T §6.1] [T §6.3]

Keep the [first request](environment.md#a-spot-book-until-either-best-queue-empties) a trade. At each of the four later proposals, keep the side and whether a unit is added or removed. For a removal flip an independent coin with probability $\xi$ of cancelling the newest **outside** share on that side. Trade at the head on the other outcome or when there is no outside share. No one can cancel the dealer's order. Each queue length, the first depletion date and side, redraw $U$ and price change $X$ agree path by path with the original law. This extends the [tagged order test](metrics.md#checking-a-tagged-order-against-both-queues) by separating two sources of removals. The original profiles use $\xi=0$.

Track the outside shares ahead, dealer shares left and outside shares behind in FIFO order, together with the opposite depth. On a cancellation remove a share behind if possible and otherwise one ahead. On a trade remove the first available unit and append the time to the execution list only if it belongs to the dealer. Stop at the usual first zero or timeout. Keep the request sign even after an IOC has emptied the opposite touch. The [early and final controls](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#4-policy) are unchanged conditional on the actual report because no later random input depends on these cancellation marks.

#### Which results depend on the cause of a removal?

For any fixed order let $C_k$ be the result averaged uniformly over the $\binom4k$ ways of placing exactly $k$ cancellation marks among the four later dates. Integrate proposals and outcomes as usual. A mark on a dormant date or addition has no effect. By independence the result is
$$
 \sum_{k=0}^4\binom4k \xi^k(1-\xi)^{4-k} C_k.
$$
Apply this to probabilities, expected opening fills, score and the first two **raw** cash moments separately. The five weights are nonnegative and sum to one. At the three presets the differences in score between the original winner and every other opening were positive for all five coefficients at each depth. The test covered 210 differences at cap two and 120 at cap one. The smallest across both was $3/256$ on Opposite depth taker. None of the opening orders changes.

| Market and mode | Expected fills at $\xi=0\to1$ | Cash per visit | Score per visit | Probability of negative trading cash |
|---|---:|---:|---:|---:|
| Fast refill maker | .463357 → .310830 | .440490 → .251365 | .435454 → .248105 | .665890 → .773318 |
| Firm exit maker | .176765 → .116391 | .373597 → .178223 | .199907 → .065513 | .408107 → .438564 |
| Opposite depth maker | .500438 → .432918 | .219417 → .170319 | .153619 → .113636 | .265061 → .295045 |
| Opposite depth mixed | .937938 → .870418 | .758990 → .670206 | .721954 → .635055 | .500109 → .539630 |

The other five modes use only immediate orders or silence at opening. The four affected policies have decreasing coefficient sequences for expected fills, cash and score and increasing ones for loss. Replacing each mark by a uniform draw below $\xi$ couples the mark count in increasing order. This proves the stated monotonicity throughout. The table uses trading cash $G$. At a finite horizon the two endowed shares still add the [endpoint mark change](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#cash-growth-and-finite-returns).

On Opposite depth mixed the two endpoint laws have different opening dates with probability $605705415/2^{33}$ per visit, including $37059435/2^{33}$ where only dates change in the opening receipt. Expected absolute deviation falls from 61.834 to 58.551 share-seconds. Against par, including each stage's own costs, the changes in opening, early and final cash are respectively
$$
 (-17399721150,\ 9305406495,\ -4108050975)/2^{37}.
$$
The risk debit falls by $259163940/2^{37}$. The score loss is therefore $11943201690/2^{37}$. An independent queue list and signed settlement replay checked 208 grouped visit outcomes at each of $0,1/2,1$, including both reductions. At zero it matched the [calculator](profile.py) by cash, mark and calendar holdings.

**Mode choice.** In Fast refill let $m,N$ be mean and raw second moment of maker cash, and $b,B$ the corresponding constants for mixed. Test $m^2 B-b^2 N$. Multiply the three degree-four polynomials for each term, using the same value at all five coefficients for any constant. With $t=\xi/(1-\xi)$ multiply through by $(1+t)^{12}$. In increasing powers the first seven coefficients are positive and the last six negative. After division by $t^6$ this is strictly decreasing for $t>0$. Rational evaluation brackets the unique crossing at
$$
 .56392974356369<\xi_*<.56392974356370.
$$
Maker leads below it and mixed above, with a tie at the crossing. Both beat taker. All thirteen coefficients have the same strict sign within each other pairwise comparison. Taker leads on Firm exit and mixed on Opposite depth throughout. As in the [depth calculation](metrics.md#which-queue-mode-leads-as-depth-changes), compare positive means and verify positive variances before squaring.

#### When does joining the deeper book still beat the alternatives?

Use the [Opposite depth comparison](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#11-neighbours-and-when-to-choose-it) with the mixed role. Allow the choice between a trade and an outside cancellation to depend on the queue history, the current order and the proposal. Keep future arrivals, redraws and news independent as before. Even if the priority of the cancelled outside unit is unknown, the following bounds apply.

* A trade at every removal maximizes the number of dealer fills path by path. The original outside unit must leave before any tagged fill and every fill requires another removal.
* Removing outside shares whenever possible minimizes fills. At any time the remaining tagged quantity cannot exceed the minimum of the original tagged size and all same-side lengths so far. This upper bound on remaining size is attained by removing outside shares first. An addition never raises the running minimum. A removal reduces it only when no outside unit remains. This is the $\xi=1$ result for quantity.
* For a join, conditional on $z,U$, value $y$ fills by $y(g+1-2f)+V^*(y,z,U)$ using the [early solution](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#4-policy). With $z=-1$ the two marginal values are $(5/8,3/4)$ at $U=0$ and $(13/8,7/4)$ at $U=1$. For $z=1$ they are $(9/2,35/8)$ at both offsets. The adverse case $z=U=-1$ has **negative** increments, but a downward offset requires the dealer's whole side to empty. Both laws therefore fill the entire post on that event. These arguments bound the mixed score even though fewer fills need not reduce every maker score.

For cap one, the worst advantage of the specified opening over any other choice at the same depth is at least $368545605/2^{33}$ over the whole comparison box. At cap two all differences except joining two versus taking two at depth three are at least $214072365591909/2^{51}$. Compare the lower score of the selected action to the upper score of the alternative. The endpoint laws are separately affine in $p,\phi,x$ for fixed orders, so the 32 and 48 inequalities at the corners suffice.

For the remaining comparison let $D$ be the lower join score minus the immediate score, divided by activity $x$. The identical opening message cancels. Interpolate the following numerators bilinearly and divide by $2^{50}$.

| First pressure $p$ | Refill $\phi=5/8$ | Refill $\phi=7/8$ |
|---|---:|---:|
| $23/32$ | 92,008,486,143,423 | −202,203,891,749,739 |
| $25/32$ | 558,070,916,945,649 | 238,274,854,018,299 |

Thus $D>0$ gives strict advantage against the enlarged neighbour class for any interior depth mixture by the original full-join probability bound. For example, $p>54871973625856/73413124294673$ suffices for the full refill range. The centre $p=3/4$ passes. Conversely, at $D\le0$ cancelling outside shares first lets a rival match the optimum by taking one at depth one and two at depth three. The rival never needs to join. This is a loss of strict preference, even at equality where H12 breaks the tie in favour of posting.

For the independent marks at $p=23/32,\phi=7/8$, the actual deep join advantage divided by $x$ is
$$
 \frac{32783153278101}{2^{50}}-
 \frac{20894211765}{2^{36}}\xi+
 \frac{888454035}{2^{33}}\xi^2-
 \frac{555891525}{2^{36}}\xi^3.
$$
The five conditional coefficients by mark count have signs $+,-,-,-,-$. Using $t$ as above gives a decreasing polynomial with a unique zero at $.09907796051924<\xi<.09907796051925$. The other 54 full-cap corner comparisons have strictly positive coefficients throughout. The two affected corners differ only in $x$.

**Verification at the boundary.** A separate backward calculation at each removal minimized and maximized the next score over a head trade and all available outside cancellations before averaging over later proposals. It recovered the mixed bounds. For the seven nonempty depth and ticket combinations, the original 33 positive-fill reports and 88 dated reports remain possible for $0\le\xi<1$. At one, two reports disappear. A full passive fill with $b=1,z=-1,U=1$ is impossible for either posted size. The last dealer lot can trade only when no outside lot remains on its side, so that trade itself stops the race. Tightening the receipt set rejected exactly those four directional views among 66 early checks. On Opposite depth mixed those four hypothetical states already called for full early disposal, leaving all 76 terminal checks unchanged. Preserve the verified contract and reconcile any conflicting report before placing another order. To identify cancellations later, require tagged events and order identities. Aggregate depth and the time and direction of every depletion cannot distinguish these laws.

### What if an unrelated H13 trade prints at the mark?

A print at the mark can **reduce** the payment when the second pricing window would have been empty and **increase** it when the dealer traded in that window. The same event can eliminate the benefit of knowing how many contracts traded before the dealer entered.

Change one assumption of the [two-window service](environment.md#a-traded-premium-with-two-customer-opportunities). After the second ticket expires at 2395, withdraw all remaining external orders. Otherwise a better price could intercept the new trade. With probability $\pi$ an independent seller posts one lot at $P$ and an independent buyer takes that lot at 2399. Neither party is the dealer. Record the actual trade in the window ending at 2400. Its report arrives at 2411, before the 3600 settlement but too late to revise either order. Use an independent draw on every visit, including after silence. The dealer sends no additional ticket, pays no extra trading fee and receives no allocation.

Let $B$ indicate this trade, $W$ be the completed first mean deviation and $e$ the dealer's early quantity. The second sample has signed deviation amount $-(b+j)e$ and unsigned volume $e+B$. Apply the [settlement rule](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#cash-eligibility-and-the-empty-window) to the **realized** two samples. With $\mathcal B$ denoting clipping and rounding, the unit debit is
$$
 F_{e,B}=\begin{cases}
 \mathcal B(W/24),&e+B=0,\\
 \mathcal B((W-(b+j)e/(e+B))/48),&e+B>0.
 \end{cases}
$$
On an early miss the added observation advances the last update, halving the uncapped first contribution. On an early match the elapsed time is unchanged and the negative second contribution halves. In the latter case the unrounded debit rises by $(b+j)/96$. Multiply the realized amount by $q=y-e$ only. With no change of policy, the effect on expected cash and on score is the same because inventory and news are unchanged.

#### When does the dealer lose its closing instruction?

Keep the baseline orders. Every positive residual with $B=1$ has a different debit on the three markets. Without an early execution the rounded decrease ranges from 17 to 46 units of $1/32$. After an early execution the increase ranges from one to three such units. For instance, on Thin sample with eight earlier lots and two filled at the far level, a missed early exit changes the unit debit from $96/32$ to $50/32$. An executed early post changes it from $47/32$ to $49/32$ on the one remaining contract.

The [current dispatcher](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.py) checks the bill implied by the contracted flow. It rejects a different debit even when the quantity and the new mark look valid. The table gives the coefficient of $\pi$ per visit. The first two columns concern the rejected instruction. The last assumes a separately authorized final reduction and keeps the original opening and early decisions.

| Market and mode | Refusal probability | Mean contracts left open | Change in expected settled cash |
|---|---:|---:|---:|
| Thin sample maker | $343/1024$ | $5145/8192$ | $71687/131072$ |
| Thin sample taker | $7/16$ | $7/8$ | $133/256$ |
| Thin sample mixed | $1239/2048$ | $9569/8192$ | $115087/131072$ |
| Early buyer maker | $21/64$ | $7/16$ | $525/2048$ |
| Early buyer taker | 0 | 0 | 0 |
| Early buyer mixed | $21/32$ | $21/32$ | $-21/1024$ |
| Wide concession maker | $91/128$ | $91/64$ | $3549/2048$ |
| Wide concession taker | $13/64$ | $13/32$ | $117/512$ |
| Wide concession mixed | $91/128$ | $455/512$ | $2457/16384$ |

For the three columns average $\mathbf1_{q>0}$, $q$ and $q(F_{e,0}-F_{e,1})$ over the original visits. For example, Early buyer mixed always reduces one of two on a fill. The opening chances are $7/8$ and $7/16$ at equal weights and the extra bill per remaining contract is $1/32$. At a refused close the marked gain exceeds the hypothetical settled gain by $c+q(f+t)$ with the inventory still open. Freeze enrollment and reconcile under the [failure procedure](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#10-limits-and-failure-modes).

For a service that permits the extra trade, authenticate both complete windows by event identity, including proof of completeness when no trade is reported. Check the exact count, price, quantity and time of the outside trade. Recompute the debit above, match it to the amount charged on the signed residual and keep the original tests of the journal, mark, position, cleared account and untouched new sample. Only then authorize the ordinary reduce-only close. Accepting whichever of two possible bills happens to match would conceal a missing or duplicated trade.

An independent ledger matched all 152 baseline records at cap two. All 68 with a positive residual failed the original closing test on adding the trade. Across every legal intake and reduction, both directions and both news signs, an experimental journal replay checked 1,920 statements. It authorized 1,488 necessary closes through the [matcher](profile.py), left the other 432 flat and rejected 17,856 inconsistent inputs. The catalogue policy still requires that no unrelated trade enter the second window.

#### How does the print change the optimal orders?

Suppose the revised service can authorize those closes. Fix the first ticket $(i,z)$ and the reduction $j$ conditional on filling. The indicator $B$ is unknown at both decisions. For either value of $B$, insert $F_{e,B}$ in the [gain calculation](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#cash-eligibility-and-the-empty-window). Average over the opening fill, early reduction and news, subtracting $v^2q^2/32$ from cash for the score. Write $A(0)$ and $A(1)$ for these two conditional scores. Independence gives
$$
 A(\pi)=A(0)+\pi\{A(1)-A(0)\}.
$$
Compute both bills **before** averaging. A fractional outside lot in the denominator would change the time weighting even on paths with no print. The first two raw cash moments obey the same interpolation for fixed orders. The variance also contains the dispersion of the two conditional means.

At cap two the table lists every change from the [original tickets](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#6-modes). Read down the table as $\pi$ increases. The second action applies only on a fill. Ties favor silence, then lower opening price code, then smaller size. At the early release prefer waiting, then posting, then crossing. No Early buyer order changes.

| Service and mode | Prior lots | Condition | Opening and reduction |
|---|---:|---|---|
| Thin sample maker and mixed | 8 | $\pi\ge13/94$ | Far two, wait in place of the early post |
| Thin sample maker | 1 | $\pi\ge7/45$ | Near two, wait |
| Thin sample taker | 8 | $\pi>142/315$ | Leave silence for immediate two, wait |
| Thin sample mixed | 8 | $\pi\ge1015/1753$ | Immediate two, wait |
| Wide concession mixed | 8 | $\pi\ge3/19$ | Near two, wait in place of the early cross |
| Wide concession taker | 8 | $\pi>189/520$ | Leave silence for immediate one, wait |

For example the Thin sample taker at eight lots compares $-71/64+315\pi/128$ with zero. The Wide concession mixed dealer there compares $5937/4096-273\pi/4096$ for crossing early with $1143/1024+2093\pi/1024$ for waiting. To check completeness, intersect each candidate line's weak inequalities against all legal plans and resolve every surviving endpoint by the tie rule. At zero print probability the reconstructed distributions agreed with all 296 calculator records over both size limits.

On each interval between switches keep its selected plans fixed. Average the raw moments at each endpoint over $n$, then use the [cubic comparison](metrics.md#which-mode-wins-when-the-opening-volume-changes) with interpolation weight $(\pi-\pi_{\rm left})/(\pi_{\rm right}-\pi_{\rm left})$. Both means are positive and both variances are positive in every comparison. For each leader against the other two, all four coefficients are positive, except for the identically zero maker versus mixed comparison on Wide concession from $3/19$ onward. Check the actual tie orders at each switch because equal scores need not imply equal gains. **Mixed leads Thin sample and taker leads Early buyer throughout.** Maker leads Wide concession strictly below $3/19$, then ties mixed with identical orders.

#### When can a dealer ignore the earlier volume?

Give a competitor the [same opportunities as in the H13 comparison](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#11-neighbours-and-when-to-choose-it). It can use the earlier volume after committing its opening. Keep Thin sample terms with $1/4\le u\le3/4$, $3/4\le x\le1$, $15/32\le h\le17/32$, $23/32\le r\le25/32$ and $1/4\le w\le3/8$. Write $R=hr$ here for conditional far reach. At either cap $K$, after one prior lot the mixed dealer takes $K$ immediately and waits. After eight, compare the two full quantities followed by waiting. Adding back the opening ticket $c$ and dividing the score by $x$ gives

| Cap | Far | Immediate |
|---:|---:|---:|
| 1 | $R(5/2+5\pi/4)$ | $1/2+39\pi/32$ |
| 2 | $R(39/8+23\pi/8)$ | $7/8+45\pi/16$ |

For instance the far pair earns $2(7-2f)$ before disposal. Subtract two adverse ticks, $4v^2/32$, the closing message and two debits of three. A print saves $2(3-50/32)=23/8$. Offering one early instead of waiting adds $R[w(29/32-47\pi/16)-1/8]$ to that column. Indeed a match saves two original debits and incurs one of $47/32$, saves one adverse tick and $3v^2/32$, and costs five ticks. A print lowers that saving by $2(46/32)+2/32$. The early post ceases to pay by $\pi=55/282$ even at the highest $w$.

Here is a check that no other candidate changes the opening. Compare fixed plans at all 16 corners in $(x,h,r,w)$ and both endpoints of each probability interval. At $n=1$ the immediate order followed by waiting beats every alternative over $[0,1]$. At $n=8$ use $b_1=25/32$ and $b_2=18/25$.

1. On $[0,1/4]$ the far order followed by waiting beats all alternatives except its possible early post at cap two.
2. On $[1/4,b_K]$ waiting beats every other continuation of the full immediate order. The far order followed by waiting beats all remaining plans except that full immediate order.
3. On $[b_K,1]$ the immediate order followed by waiting beats all alternatives.

The least strict difference tested was $3633/524288$ in score before capital division. Each fixed difference is separately affine in the five variables because each independent event occurs at most once. Interpolating in each coordinate proves the inequalities throughout.

Equating the two waiting columns gives the last switch for each cap,
$$
 \pi_1=\frac{80R-16}{39-40R},\qquad
 \pi_2=\frac{78R-14}{45-46R}.
$$
Both denominators are positive. The derivative numerators are $2480$ and $2866$, so the respective ranges are $[1402/3267,2202/2867]$ and $[6287/15105,9407/13265]$. Both switches occur after the early post stops paying. Below $\pi_K$ the unique best openings disagree across reports. Every common opening then incurs strictly positive expected regret even with optimal later choices. Randomizing averages such regrets. At and above $\pi_K$ the immediate order followed by waiting attains both conditional maxima and the competitor can match the informed dealer.

At the illustrative Thin sample inputs these thresholds are $234/379$ and $1015/1753$. For example at cap two, comparing every common order with separate reductions after each report gives a score advantage of $106491/262144$ at zero and $506891/1540096$ at $13/94$, falling to zero at $1015/1753$. Divide by the common capital of 73,728 to compare mandates. Even though mixed continues to lead the three modes, sufficiently frequent outside trading removes the reason to pay for earlier volume on this service.

### What if H14 owns a fee unit it cannot spend yet?

Separate **owned D** from **spendable D**. On Scarce refill mixed, if just over $37/1200$ of successful interim purchases are locked through the next customer, the preferred opening changes from taking one for D to posting two for cash. The extra unit can still save a terminal purchase. Its invoice and ownership survive the lock.

Change one settlement condition of the [fee wallet](environment.md#two-customer-bids-with-a-fee-wallet). Charge the actual conversion price on a match as before. Independently with probability $\delta$ the acquired unit is unavailable to the stock pool until second 1400. A confirmed receipt reports this restriction before the second bid. Release the unit with certainty after that order's expiry at 1315 and final report by 1327, before the stock sale statement at 1860. There is no extra submission or fee. This hypothetical contract isolates delayed use from uncertain execution. The published [H14 policy](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#5-algorithm) requires spendable settlement. An unexplained restriction still calls for a freeze.

#### What the next bid and both exits must remember

Let $D=2-k_1 y+e$ count owned units, $l$ count locked units and $d=D-l$ be spendable. Require $0\le l\le e$ and $k_2 n_2\le d$. On a fill $z$, deduct $k_2 z$ once from both balances. At unlock add $l$ to spendable only and clear the restriction. The last purchase is for $2-D+k_2 z$. Treating a locked match as a miss overstates this amount by one.

For the revised service bind the lock receipt to the actual conversion order. At the second bid verify the price, role, match count, ownership and spendable amount separately. Preserve the selected ticket including its fee choice for both later statements. Check the release receipt and require the recorded $z$ to have positive probability **under that ticket**. Reconcile owned D, stock sale and final restoration in order. Never infer a release from a balance change alone. The [original cash bound](metrics.md#cash-and-fee-units-needed-before-the-next-order) for the full menu still suffices. Every allowed sequence of paid orders was already in that menu. A locked unit only removes second bids.

Use the baseline opening and conversion at cap two. The first probability column is the chance of requesting too much D, divided by $\delta$. On such a history the deficit is one. The next two columns use the best legal replacement bid. The loss is conditional on reaching the locked history, measured against timely use. The last column is the probability divided by $\delta$ that a repaired bid fills and the old closing checks reject the resulting size.

| Market and mode | Overcommit | Original bid → legal bid | Conditional score lost | Rejected size |
|---|---:|---|---:|---:|
| Balanced fees maker | $75/1024$ | Near one D → far two cash | $8925/8192$ | $46875/4194304$ |
| Balanced fees taker | $5/32$ | Immediate one D → skip | $7/64$ | 0 |
| Scarce refill maker | $6615/32768$ | Near one D → far two cash | $2115/2048$ | $4862025/67108864$ |
| Scarce refill taker | $15/16$ | Immediate two D → immediate one D | $45/32$ | $225/256$ |
| Scarce refill mixed | $225/256$ | Immediate two D → immediate one D | $105/32$ | $3375/4096$ |

Multiply opening fill probability by conversion success averaged over the two prices. For Scarce refill mixed this is $(15/16)(3/4+(1/4)(3/4))=225/256$. Multiply again by $15/16$ for the repaired one-lot fill. With both D owned and one locked, this fill leaves two shares and one D. The [original callback](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.py) expects zero or two shares from the second bid. It rejects both the stock sale statement and, tested separately after a confirmed sale, the token purchase statement. These are tests of the same history. The probabilities cannot be added. Costly second fee taker buys a replacement with probability $15/32$ but already skips that later bid. The three remaining cases make no interim purchase.

The independent account reproduced 146 baseline histories. Thirty included a conversion fill and 28 of those would overcommit on a lock. Sending the callback only the free balance with a positive purchase count fails reconciliation. Falsely recording a missed immediate order also fails. A missed post can look plausible. For example on Scarce refill mixed a locked expensive post and a withdrawal by the second seller occur together with probability $(15/16)(1/4)(3/4)\delta(1/16)=45\delta/4096$. The wallet is full after release. Carrying a fictitious miss through to the end requests a third D. The [matcher](profile.py) rejects that purchase against the true balance.

#### Why the price can change at the same spendable balance

Take Scarce refill maker at cap one. Halve the estimated reach slope and adverse revision together while keeping volatility correct. This gives $\hat r=7/8$, $\hat a=3/2$, $v=4$. The first bid posts one far for D. After a fill, post for a replacement only on the cheap book. Its forecast incremental value before purchase and submission is $4247/1024$ for either release time. Comparing all five openings gives $25182823/4194304$ for this choice against $3125921/524288$ for the nearest competitor, posting one near for D.

A missed conversion leaves one spendable unit. A locked purchase also leaves one spendable unit. In either case a D-funded second purchase incurs four in replacement cash, $3/2$ in forecast markout and $3v^2/32=3/2$ in additional risk. After a miss the final purchase message is due already. Conditional margins at the near and far bids are $14-4-3=7$ and $15-4-3=8$. The forecast ties because $(7/8)8=7$. Choose near. With two owned, a second fill now causes a new final message costing $1/4$. The far bid wins by
$$
 (15/32)\{(7/8)(31/4)-27/4\}=15/1024
$$
in forecast score. Both beat silence and the cash bids. The price distinction comes from the last message, even though the same one D is available to pay today's fee.

#### Which choices survive a known lock probability?

Use the [H14 customer bid recursion](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#4-policy) with $F_l(y,D)$ equal to the best second bid value including silence, subject to $k_2n_2\le D-l$. Use the owned balance in the terminal value. Before the conversion, replace the incremental value of one D by
$$
 h_D(\delta)=(1-\delta)F_0(y,D+1)+\delta F_1(y,D+1)-F_0(y,D).
$$
An authorized post adds $b(h_D(\delta)-\ell)-c$, a cross adds $h_D(\delta)-\ell-1-c$ and skipping adds zero. These give the exact backward solution because the release status is observed only after buying. For fixed first ticket and conversion roles the score is affine and nonincreasing in $\delta$. The successful but locked unit reduces the second menu and leaves all cash flows for surviving tickets unchanged.

Compare all such lines with the [original tie rules](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#4-policy). For example, with two authorized lots and both roles, seven opening choices leave D intact and six permit three roles at each price on a fill. This gives $7+6\cdot9=61$ lines. At cap two only the following opening and conversion changes occur.

* **Balanced fees maker** changes the near pair from D to cash at $\delta\ge21191/26775$. Compare $(38682223-669375\delta)/8388608$ with $149033/32768$. The cash election removes the conversion.
* **Scarce refill taker** takes one for D and replaces it at either price below $11/90$, then only at the cheap quote until $1151/4050$. At that second boundary it skips the opening, retaining the second opportunity. The three scores are $(5353-1350\delta)/1024$, $(21247-4050\delta)/4096$ and $157/32$ in that order.
* **Scarce refill mixed** takes one for D through $37/1200$, then posts two far for cash. The derivation below also gives the comparison with its neighbours.

For each first ticket and pair of roles, bind the best legal later bids and run the [calculator](profile.py) twice, once with each release rule. Keep the same opening and conversion in both runs. Condition only on the restriction after a purchase. Across both caps and all three schedules and modes, 846 evaluations agreed with a separate account on 14,520 weighted histories. Compare each line with the proposed maximum at both ends of each stated interval.

For Sharpe, interpolate the first and raw second paid moments of each fixed plan over the same intervals. The [four cubic coefficients](metrics.md#when-the-fee-election-switches-the-leading-mode) comparing the leader with either alternative all exceed 30 in the given cash units. Means and variances are positive. Test the actual tied orders separately. On Balanced fees maker leads below $21191/26775$ and mixed leads from equality. Costly second fee retains taker and Scarce refill retains mixed throughout.

#### When does the advantage over a fixed conversion role vanish?

Use the [Scarce refill comparison](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#11-neighbours-and-when-to-choose-it) over $47/64\le u\le7/8$, $23/32\le b\le25/32$. The two-lot cash opening at the far bid has constant score $B=1301009/131072$. Call the plan taking one for D, crossing cheap and posting dear $T$. After an opening fill, one D left gives $F_0(1,1)=-129/32$. A replacement gives $F_0(1,2)=209/64$ when free and $F_1(1,2)=-1/64$ when locked. Hence $h_D(\delta)=(467-210\delta)/64$.

At the cheap price the [original conditional score](metrics.md#the-value-of-choosing-when-to-buy-the-fee-unit) is $10873/1024$. At the expensive price every unit increase in $b$ adds $(15/16)(467/64-5)=2205/1024$ at zero lock probability. Each successful conversion loses $105/32$ on a lock. Thus
$$
 T=T_0-L\delta,\qquad
 T_0=\frac{10873u+(1-u)(6748+2205b)}{1024},\qquad
 L=\frac{15}{16}\frac{105}{32}[u+(1-u)b].
$$
The exact boundary for strict preference over a dealer choosing its conversion role before the midpoint is
$$
 \delta<\frac{T_0-B}{L}.
$$
At equality the dealer still selects the immediate one-lot opening, but a rival with the cash bid can match its score. Above it both can use the cash bid. At $u=b=3/4$ the initial gap $11655/131072$ is consumed at rate $23625/8192$ per unit of lock probability, giving $37/1200$.

To exclude a third winner over the whole rectangle, write each of the other 59 lines as $P_0-Q\delta$, $Q\ge0$. The four inputs $T_0,L,P_0,Q$ are each separately affine in $u,b$. At every corner $T_0$ is strictly largest. At the proposed boundary the rival falls below $B$ precisely when $(T_0-B)Q-(P_0-B)L>0$. For all 16 **ordered** corner pairs $i,j$ and all 59 competitors, the least value of
$$
 (T_{0,i}-B)Q_j-(P_{0,i}-B)L_j
$$
was $1315931376375/35184372088832>0$. Multiply by the products of the two corner interpolation weights and sum. This gives the desired inequality at any interior point, including the products that a single interpolation would miss. Interpolate in $\delta$ up to the meeting of $T$ and $B$, then use $Q\ge0$ thereafter. The four corners required 488 calculator evaluations on 8,896 histories. The ratio defining the boundary is a weighted mean of its corner values with weights proportional to the original corner weights times $L_j$. Its range is $[4661/397950,6973/52290]$. The lower endpoint is the sharp cutoff for a strict advantage everywhere in this rectangle.

### How much does H15 need to know about joint fills?

On Expensive residue mixed, if both dealers know how the two sellers arrive together, being able to reassign the last permission is worth at least $6919/65536$ per visit. This holds for **every** joint distribution of their limits with the given marginals. Keep only the separate fill rates and let the rival know the joint law. Even with randomized opening bids, the best guaranteed difference at the illustrative $p=3/4$ falls to about $-0.09132$. The sign change concerns the difference in risk-adjusted proceeds. Both dealers still have profitable opportunities.

#### A single change in the seller law

Keep the [two-book service](environment.md#two-spot-books-with-a-shared-sale-limit), including independent turnover, allowance, news and separate cash accounts. Replace independence of the two customer limits by a fixed joint law, with independent visits. Use the same pair of potential limits across all bids considered by either dealer. Reaching a price fills the whole submitted size. Neither seller conditions on that size. The dealers know the allowance before bidding and learn both purchases before selling.

At any pair of bids let $a_1,a_2$ denote the two fill probabilities, zero for an omitted order. Let $t$ denote the probability of both. The four masses for neither, A alone, B alone and both are
$$
 (1-a_1-a_2+t,\ a_1-t,\ a_2-t,\ t).
$$
Their nonnegativity gives $\max(0,a_1+a_2-1)\le t\le\min(a_1,a_2)$. A single uniform draw $U$ attains all upper endpoints at once by filling each bid if $U<a_i$. Replacing $U$ by $1-U$ on B attains all lower endpoints. The same tests at $x,xh,xhr$ produce the required nested seller limits.

Write $V$ for the [optimal continuation](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#4-policy) at the given allowance. Use either the pooled desk or the [binding split](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#cost-of-assigning-the-remaining-units-before-the-next-report), which assigns the remaining units before the qualifying name is reported. For opening sizes $n,m$ define
$$
 \Delta_b=V(n,0)+V(0,m)-V(n,m)-V(0,0).
$$
Then $\Delta_b\ge0$. Take the optimal sales after a joint fill and retain only the A orders. The single-book problem has the entire allowance and can copy those orders, including any assignment to A before the report. The same holds separately for B. The two contributions add because prices, ticket bills and the two conditional variance charges add. Each single-book optimum is at least its retained contribution and $V(0,0)=0$.

The score from the calculator at independence changes by $-\Delta_b(t-a_1a_2)$. All opening receipts and messages have unchanged expectations. Thus the common draw gives the lowest score for every opening. Optimizing at that draw gives the best guaranteed **own** score, even among lotteries. This statement assumes optimal continuations under the physical inputs.

Cash can move the other way. With one permission and purchases $(2,1)$ on Expensive residue, the pooled desk waits after the double fill. Alone it sells one A early on an A fill or one B early on a B fill. The difference in squared exposure is $5-1-0=4$. The extra charge per unit increase of $t$ is $4\cdot36/32=9/2$. Here $\Delta_b=71/16$, so mean cash actually rises at rate $1/16$. Of 996 conditional bid pairs priced at cap two, the 14 with increasing cash all had these sizes, this schedule and one pooled permission.

**Receipt check.** When the joint law is part of the contract, require positive mass for the recorded pair after intake, including a double miss. Keep both original price codes, sizes and any private random choice in the journal. The published dispatcher checks marginal support under the independent law. On the common draw, Expensive residue mixed with one permission posts far on both books. Either seller alone is impossible. With two permissions it takes A and posts far on B, ruling out B alone. Across the three later dates these exclusions remove 51 statements that otherwise pass, including 11 proposed tickets. Under the reflected draw a double miss is impossible on those same bids. When dependence is unspecified, retain any pair possible under some allowed law. An inconsistency requires reconciliation of actual holdings and all earlier reservations before further dispatch.

The [calculator](profile.py) supplied the separate wallet debits and complete cash histories. Replace only the probability of the purchase pair, preserving each turnover and news outcome. Across both caps, all modes, schedules, allowances and both authority rules, 1,344 conditional openings gave 34,368 positive histories at independence, 27,648 under reflection and 24,768 under the common draw. A separate check of the optimal plans tested 11,776 statements. Imposing joint support excluded 1,649 of them with 504 proposed tickets.

#### The sharp comparison when both dealers know the law

Keep Expensive residue mixed with cap two. The dealer can choose any of 49 opening pairs at either allowance. The marginal probabilities at the ask, near bid and far bid are $x=7/8$, $h_0=21/32$ and $s=4725/8192$. For reproduction, these are the continuation penalties $\Delta_b$ in order of sizes $(1,1),(1,2),(2,1),(2,2)$. A skipped bid has zero penalty.

| Allowance | Pooled | Split |
|---|---|---|
| One | $9/4,33/8,71/16,25/4$ | $33/8,33/8,41/8,25/4$ |
| Two | $0,9/8,9/8,101/16$ | $0,4,3,7$ |

For each allowance the best pooled opening under the common draw guarantees respectively $879157/131072$ and $367323/32768$. Compare these guarantees against each rival's **highest** score, obtained by reflection. For 40 of the 49 openings with one permission and 47 with two, the difference is already at least $G=6919/65536$. The least differences in those groups are $16691/131072$ and $20181/65536$.

For the remaining nine and two openings, copy the two rival prices and submit sizes $(2,b)$ with the pooled sales. Both orders are positive. The same sellers reach the same levels. Evaluate the difference at both endpoints of $t$ and interpolate. All eleven differences are at least $G$. The reflected law attains the bound for both allowances. Both dealers then post far on both books with sizes $(2,b)$. The gain on a double fill is $11/16$ from the table and its probability is $2s-1=629/4096$. The proof applies separately at each allowance and hence at every $p$. It allows the opening to adapt to the specified joint distribution.

#### If only the rival knows the dependence

Consider a single visit. Require H15 to choose a distribution over opening pairs conditional on the allowance but without knowing the seller dependence. An independent private draw selects the actual pair. Give the rival the joint law before choosing its own bids. Neither sees future fills. The same unknown law applies under both allowances. Compare the expected scores at equal capital, allowing all later optimal sales. Here the objective is the largest guaranteed **difference** against the informed split dealer.

Use these three openings. $F$ posts two A and one B far. $D$ posts two of each far. $I$ takes two A and posts one B far. Use $F$ at one permission. At two, choose $I$ with probability $m/p$ when $p>0$ and $D$ otherwise. With $p=0$ the choice at two permissions is irrelevant. The table gives the score of each opening less the best split score at that allowance. The shifted law uses $U$ for A and $(U-x)\bmod 1$ for B. Since every positive B fill probability exceeds $1-x$, its fill interval wraps around zero. The shifted law has the same marginals as the other two. Counting the 8,192 equiprobable ranks gave 4,768 positive paid histories over the additional 196 opening, allowance and authority choices.

| Seller draws | One, $F$ | Two, $D$ | Two, $I$ |
|---|---:|---:|---:|
| Reflected | $6919/65536$ | $6919/65536$ | $-12039/16384$ |
| Common | $16691/131072$ | $-79835/131072$ | $70875/65536$ |
| Shifted | $40711/131072$ | $-72199/131072$ | $32197/65536$ |

Weight each row by $(1-p,p-m,m)$. The reflected row gives $G-55075m/65536$. It decreases with $m$. Equating it to each of the other rows gives two affine requirements for those rows to do at least as well. Take
$$
 m=\max\left(0,\frac{96526p-2853}{331735},\frac{16130p-3839}{35249}\right).
$$
These branches meet at $p_0=2853/96526$ and $p_1=293241317/487110144$. The resulting $m$ lies in $[0,p]$ by checking $0,p_0,p_1,1$.

**Why no other dependence can do worse.** Let $z$ be the far–far joint fill probability and $w$ the probability at the A ask and far B bid. Inclusion of the far A event in the ask event gives
$$
 2s-1\le z\le s,\quad x+s-1\le w\le s,\quad 0\le w-z\le x-s.
$$
For $F,D,I$ start from their respective reflected **own** scores $562657/65536,798937/65536,371931/32768$. Subtract $(71/16)(z-2s+1)$, $(101/16)(z-2s+1)$ and $(9/8)(w-x-s+1)$ respectively. Every rival submitting both bids has joint mass at least
$$
 t_{\min}=\max(0,a_1+a_2-1,z,\mathbf1_{a_1=x} w).
$$
Both bids reach at least as often as far bids, and an A taker facing any B bid includes the event used for $w$. Bound the rival's score above by its independent score plus $\Delta_b(a_1a_2-t_{\min})$. On a skipped book keep the independent score.

For a reproducible finite check, intersect the displayed polygon with the lines $z=a_1+a_2-1$ and $w=a_1+a_2-1$ over $a_i\in\{s,h_0,x\}$. Keep every pairwise intersection satisfying the polygon, including its own vertices. This gives 13 distinct points. At each point maximize the rival bound over 49 bids for each allowance. Subtract those two maxima from the corresponding pooled scores and average using the stated weights. At $0,p_0,p_1,1$ the minima are respectively
$$
 G,\quad G,\quad -549127975807/15961625198592,\quad -216519497/1155039232.
$$
All equal $G-55075m/65536$ at the respective inputs. On each polygon piece every fixed rival bound is affine, so every fixed difference is bounded below by its vertex minimum. This remains true after choosing the best rival. At each vertex use linear interpolation in $p$ on each branch for the result throughout.

**Why another opening lottery cannot improve the bound.** For the first branch use reflection alone. For the second average the reflected and common rows with weight $44317/66347$ on reflection. For the third average the reflected and shifted rows with weight $136593/246743$ on reflection. These weights equalize $D$ and $I$ in the last two comparisons. For each law let the rival optimize knowing that law, even when evaluating an average. Comparing all 49 opening pairs under each allowance gives the following maxima for the uninformed dealer's difference.

| Average used | One permission | Two permissions |
|---|---:|---:|
| Reflected only | $G$ | $G$ |
| Reflected and common | $30655043/271757312$ | $-286376601/2174058496$ |
| Reflected and shifted | $326161/1654784$ | $-216519497/1155039232$ |

Weight these by $1-p,p$. Each result equals the claimed guarantee on its branch. A lottery averages fixed scores and its worst law can do no better than the displayed average. This proves optimality. The guaranteed difference is positive precisely for $p<245240344/531616945$. At $p=3/4$ take $I$ with conditional probability $33034/105747$ on receiving both permissions. The guaranteed difference is $-421898113/4620156928$. This is the cost of conceding the information advantage under this comparison. The published H15 bids and profiles still assume independent sellers.

### What if H16 opens at the previous spread?

Restoring both stocks does not erase the closing prices. On Costly deadline taker, if the closing spread becomes the next opening half the time, daily skew is positive and monthly skew is negative. The same strategy keeps its original drawdown exponent. These results use the same orders and the same one-hour gain distribution.

Keep the [stationary pair service](environment.md#two-spot-books-with-a-stationary-price-difference) and change only the relative level at renewal. After completing both reversals and removing the common displacement, retain the last level with probability $\alpha$. Otherwise draw from $\pi$ as before. Make the choice independently each hour, before the first statement. Retain the true previous close for measuring returns. Begin with that close distributed as $\pi$ for the stationary calculations below.

At reset the endowed two shares of each name offset the relative move exactly. The [reserve for the full menu](metrics.md#funding-the-four-sides-of-a-spot-pair) still covers all histories. Since the terminal level is independent of the orders and the holdings have to be restored, there is no way to improve the next visit by changing a current bid. Backward induction gives the same [conditional actions](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#4-policy). The opening level can predict both current earnings and earnings in later hours.

Let $z$ be the opening and $b'$ the terminal relative level. Write $Y$ for [paid gain](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#from-receipts-to-wealth). The calculator's original branch weights $p_\omega$ already include $\pi_z$. To start from a specific previous close $i$, use
$$
 K_\alpha(\theta)_{ij}
 =\sum_{\omega:b'=j}p_\omega
 \left(1-\alpha+\alpha\mathbf1_{i=z}/\pi_z\right)e^{\theta Y}.
$$
These are three distinct conditional rows in general. Use the [block log spectral radius](metrics.md#from-executions-to-a-law-of-wealth) divided by 3600 for the long-run rate and $K_\alpha(\theta)^N\mathbf1$ for the three finite transforms. Weighting rows by $\pi$ cancels the adjustment, giving the original one-visit cash law, mean $M$, variance $V$ and time in each inventory. The terminal distribution is again $\pi$. For a fixed previous close the first hour need not have that law. At $\alpha=1$ a Costly deadline taker starting from zero never trades in its first hour.

#### Why variance falls and the order of the modes stays the same

Use the two centered functions $f_1(z)=z$ and $f_2(z)=2z^2-1$ from [the two conditional forecasts](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#why-the-opportunity-changes-at-fixed-signed-forecasts). Their mean squares are $n_1=1/2,n_2=1$ and their cross moment vanishes. Propagating over both steps and the reset multiplies them by $r_1=\alpha/16,r_2=\alpha\rho^2$. Thus the phase relaxation time is zero for a fresh draw and otherwise $-3600/\log\max(r_1,r_2)$ seconds. The stocks themselves return to target at every boundary.

Set $X=Y-M$, $a_j=E[Xf_j(z)]$, $b_j=E[Xf_j(b')]$ and $A_j=a_jb_j/n_j$. Conditional mean excess gain at the next opening is $\sum_j a_j f_j(z)/n_j$ by expansion on the three levels. Given today's close, the next hour inherits that forecast with weight $\alpha$. Each additional intervening hour contributes the corresponding $r_j$. Multiplying by today's excess gain gives the lag-$k$ covariance and hence
$$
 \operatorname{Cov}(Y_0,Y_k)=\alpha\sum_j A_j r_j^{k-1},\quad
 V_N=NV+2\alpha\sum_j A_j\sum_{k=1}^{N-1}(N-k)r_j^{k-1},\quad
 3600c_2=V+2\alpha\sum_j\frac{A_j}{1-r_j}.
$$
The second formula counts each pair twice. The third follows by summing the decaying modes. The day and month ROI standard deviations are $\sqrt{V_N}/262144$ for $N=24,720$.

In each of the nine active cases $a_1<0<b_1$. A high closing spread tends to accompany a gain and forecasts a worse opening. For $N\ge2$ the derivative of $V_N/(2N)$ is at most
$$
 A_1/2+\frac{\max(A_2,0)}{(1-\rho^2)^2}<-2.12.
$$
Keep only the first negative lag and bound a positive second contribution by the derivative of the infinite sum at one. The bound applies to the long-run limit as well. All nine variances per hour of service decrease strictly with $\alpha$ after the first hour.

To compare modes, subtract the better mode's $(V,A_1,A_2)/M^2$ from the worse mode's at zero persistence across visits. Denote the differences by $(v_0,v_1,v_2)$. At every horizon including the limit, the difference in variance per hour divided by squared hourly mean is bounded below by
$$
 v_0+2\min(0,v_1)/(1-1/16)+2\min(0,v_2)/(1-\rho^2).
$$
Drop positive terms and extend the negative ones to the infinite sum at full retention. The smallest lower bound across the nine comparisons was above 1.0278. Means remain positive. In descending Sharpe order Costly deadline gives maker, mixed, taker. Responsive pair gives mixed, maker, taker. Fleeting exits gives taker, mixed, maker. These rankings hold at all $N\ge1$ on the stationary start.

#### Which profiles change sign?

For the stationary change in A, $H=d(b'-i)$, reflection symmetry gives $EH=EH^3=0$. The two functions above give $E[ib']=r_1/2$ and $E[i^2 b'^2]=(1+r_2)/4$. Expanding gives $EH^2=d^2(1-r_1)$ and $EH^4=d^4(5/2-4r_1+3r_2/2)$. Put $e_0=E[Xzb']$. From the conditional branch weights the old close contributes $E[Xi]=\alpha a_1$, $E[Xi^2]=\alpha a_2/2$ and $E[Xib']=\alpha e_0$. The two centered regressors are orthogonal, giving
$$
 \beta=\frac{b_1-\alpha a_1}{d(1-r_1)},\qquad
 \Gamma=\frac{2[(b_2+\alpha a_2)/2-2\alpha e_0]}
 {d^2(3/2-2r_1+3r_2/2-r_1^2)}.
$$
The slope increases. The curvature numerator is affine, so endpoint signs and a single division settle all the crossings.

| Market and role | Variance per hour, fresh → full retention, long run | Hourly curvature turns positive above $\alpha$ | Long-run skew turns negative above $\alpha$ |
|---|---:|---:|---:|
| Costly deadline maker | 201.993034 → 161.138883 | 0.069463324 | Positive throughout |
| Costly deadline taker | 193.025487 → 170.712911 | 0.028647372 | .494360365 |
| Costly deadline mixed | 223.105592 → 180.922875 | 0.064820045 | Positive throughout |
| Responsive pair maker | 176.255020 → 145.664161 | Positive throughout | Positive throughout |
| Responsive pair taker | 239.180933 → 179.705554 | Positive throughout | Positive throughout |
| Responsive pair mixed | 224.814811 → 171.708783 | Positive throughout | Positive throughout |
| Fleeting exits maker | 109.831227 → 99.496454 | 0.102792614 | Positive throughout |
| Fleeting exits taker | 323.867301 → 254.615588 | 0.065402500 | Positive throughout |
| Fleeting exits mixed | 486.654731 → 358.238380 | 0.120044206 | .921819331 |

The thresholds are rounded. At each actual crossing the indicated quantity vanishes. To derive the skew column, use the same matrix with centered $X$ in the exponential. Normalize the leading right vector to have $\pi$-mean one. Call its first two derivatives at zero $g,h$. Both have zero mean. Write $P=K_\alpha(0)$ and $K_j$ for the centered matrix derivatives. Differentiating the eigenvalue equation once and twice gives
$$
 (1-P)g=K_1\mathbf1,\qquad
 (1-P)h=K_2\mathbf1+2K_1g-3600c_2\mathbf1.
$$
Here $1-P$ denotes identity minus transition matrix. The first eigenvalue derivative is zero by centering. The second and third equal the respective derivatives of its logarithm at zero. On each centered mode the inverse divides by $1-r_j$. Define
$$
 w_j=\frac{\alpha}{n_j(1-r_j)},\quad
 a'_j=E[X^2 f_j(z)],\quad b'_j=E[X^2 f_j(b')],\quad
 H_{ij}=E[X f_i(z) f_j(b')].
$$
Project the right sides onto each function. A conditional expectation of any current reward projects onto the old close with $\alpha$ times its opening projection, by the two renewal branches. Thus $g$ has coefficients $w_i a_i$ and $h$ has coefficients $w_i(a'_i+2\sum_j H_{ij}w_j a_j)$. Average the third derivative equation against $\pi$ to obtain
$$
 3600c_3=E[X^3]+3\sum_i w_i(b'_i a_i+b_i a'_i)
       +6\sum_{i,j}w_i w_j b_i H_{ij} a_j.
$$
Multiplying by $(1-r_1)^2(1-r_2)^2$ gives a polynomial of degree at most four. For power coefficients $p_j$, use $B_k=\sum_{j=0}^k p_j\binom{k}{j}/\binom4j$. Expanding $\sum B_k\binom4k\alpha^k(1-\alpha)^{4-k}$ recovers the polynomial. The coefficients were all positive for seven cases. For Costly deadline taker they were approximately $(2207.62,916.31,-128.87,-959.46,-1603.69)$ and for Fleeting exits mixed $(10336.26,6530.99,3453.84,1099.24,-538.44)$. In these two cases differentiation gives four times the cubic in the same basis with coefficients $B_{k+1}-B_k<0$. Each has exactly one root, bracketed by 44 bisections using the rational coefficients. The formula agreed with the calculator at $\alpha=0,1/4,1/2,3/4,1$.

**The finite horizon can give a different sign.** With uncentered increments use the row vectors $m_j$ of raw accumulated moments by closing state, initialized to $m_0=\pi$ and zero for positive orders. Expanding the power of accumulated gain plus the next payment updates them as
$$
 m'_j=\sum_{k=0}^j\binom jk m_k K_\alpha^{(j-k)}(0).
$$
Sum over destinations and center after each visit. Exact integer updates using a common per-step denominator $2^{28}$ checked every horizon through 720 on two examples. Costly deadline taker at $\alpha=1/2$ first turns negative at hour 89. Skew is $.00539932$ at 24 and $-.000322262$ at 720. Fleeting exits mixed at $\alpha=1$ first turns negative at hour 13. Skew is $-.00878240$ at 24 and $-.00330710$ at 720. Neither changes sign again within the term.

#### Why two drawdown exponents stay fixed

On Costly deadline and Fleeting exits the taker enters only from $z=-1$ on the first date and never opens late. The conditional cash transform from either other opening is one at all tilts. At the original positive adjustment root $R$ the weighted average transform at $-R$ equals one, so the transform from $-1$ also equals one. Thus every row sum of $K_\alpha(-R)$ equals one for every retention probability. The all-ones vector gives eigenvalue one and the row sum bounds every eigenvalue in modulus. This is the [nonzero adjustment root](metrics.md#edge-risk-and-tails). The visit from $-1$ has both positive and negative cash outcomes. Its strictly convex transform lies below one between the roots and above one beyond the negative root. All transition probabilities between the three closes are positive. Even at full retention, when only one row sum is strict, a second multiplication makes all row inequalities strict. This excludes any other positive root.

The roots remain .0126719563 and .0391382422 per cash unit respectively. The minimized transform need not stay fixed. On Costly deadline taker the strict loss rate rises from $1.02551835\cdot10^{-6}$ to $1.09565783\cdot10^{-6}$ per second between fresh and full retention. On Responsive pair mixed, where late entry is active, the adjustment root itself changes from .05149447 to .05441132.

The [shared calculator](profile.py) recomputed these kernels from 1,458 paid branches. At zero, half and full retention, direct moment updates checked stationary variances at 1, 2, 24 and 720 visits. Two complex contours checked the four long-run derivatives. At half and full retention, simulations of six visits from each fixed prior close tested the mean, eight cash tilts $\pm(1,2,3,4)/1024$ and two joint cash and price tilts $\pm(1/512,-1/64)$. In schedule, mode, retention and prior-close order $(0,-1,1)$ the 54 groups used 131,072 paths each and seeds $716310+10i+2j$, where $i$ indexes the first three choices and $j$ the close, both from zero. All 594 checks passed within 2.519 standard errors without a retry.

### What if another trade changes H17 open interest?

A single outside trade can restore a second expansion the dealer thought it had lost. On Rising margin mixed, a dealer seeing ten contracts can prefer *one* far lot or *two* far lots at the same first price, even if it knows both the frequency of customer creation and the frequency of outside retirement. The choice can depend on how often they happen together.

Keep the [dated margin and equity tests](environment.md#initial-margin-after-a-change-in-open-interest). After the first expiry and before the second report, allow one unrelated lot to retire a contract, transfer it or create one. Call its contribution $B_o=-1,0,1$ respectively, including on a miss or on abstention. Write $C_o=1$ for an opening counterparty that would create contracts and zero for a transfer. Draw the pair independently of initial count, order, access, direction and news, allowing dependence **within** the pair. The dealer sees the new total, without the bilateral labels. With first fill $y$ and second fill $k$ the reported counts are
$$
 Z_1=Z_0+C_o y+B_o,qquad
 Z_2=Z_1-\mathbf1_{y>0,\ e=-1,\ k=1}.
$$
The extra trade pays the dealer nothing. This stress replaces the assumption of no outside net change in [H17](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#2-environment-and-assumptions). The bilateral accounting follows the [change in both absolute positions](metrics.md#which-interest-report-governs-the-order).

#### Which probability belongs in the opening score?

After a miss the highest possible count is eleven. The deposit for one lot is then $8192/3$, affordable even after the first message. After two lots only a reduction is possible, irrespective of the count. After one lot at eight, $Z_1\le10$ and another lot fits. After one at ten the second expansion fits precisely when $C_o+B_o\le0$. A move to eleven already requires $2(8192)/3$ for both lots, more than even the best first receipt can fund. Maintenance and the [funded final close](metrics.md#how-much-can-the-interest-service-lose) are unchanged.

Set $w=\Pr(C_o+B_o\ge1)$. For opening level $i$ and size $n$, the difference between the conditional scores is
$$
 Q_8(i,n)-Q_{10}(i,n)=\mathbf1_{n=1} H_i p w D_+,
$$
where $D_+$ is the [value of a permitted second expansion](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#why-the-finite-decision-rule-is-optimal). Every other choice and payment depends on the new count only through the same permission. Thus using $w$ in place of $\omega$ in the original calculation reproduces the distribution of orders, holdings and paid gains after optimizing under the changed rule. It does **not** reproduce the reports that authorize the orders.

In particular, suppose an independent outside retirement occurs with probability $r_o$ and otherwise interest is unchanged by outsiders. Then $w=\omega(1-r_o)$. At the Rising margin center use $w$ for the high report, zero for the low report and $w/2$ for a dealer that cannot see the first count. The [two switches](metrics.md#what-is-the-value-of-the-opening-count) occur at effective probabilities $597/1963$ and $344/88335$ in descending order. The low opening stays one near lot. As retirement becomes more likely the other openings change as follows, choosing the smaller size or nearer price at equality.

| Opening information | Two far to one far at $r_o$ | One far to one near at $r_o$ |
|---|---:|---:|
| Ten contracts | $1167/1963$ | $263629/265005$ |
| Count hidden | $371/1963$ | $262253/265005$ |

Across the [entire preference box](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#11-neighbours-and-when-to-choose-it) the optimized count advantage stays strictly positive exactly when $(5/8)(1-r_o)>5643/13741$, or $r_o<23561/68705$. The [repetition thresholds](#when-does-the-contract-count-change-the-first-order) give necessity at $p=7/8,\omega=5/8$ and sufficiency throughout. Keeping the original near single at eight and far double at ten gives a smaller range. This pair's score is constant in $r_o$. Each difference against a common opening is separately affine in $u,p,\omega,r_o$. Intersecting the seven inequalities at each of eight corners gives the first tie at $r_o=1050041/3366545$, against one far lot at $(u,p,\omega)=(1/4,7/8,5/8)$. Changing the low order to one far lot still earns $1071/65536$ more than the best common order there. An independent settlement calculation checked 1,302 opening scores on 46,536 paths with the first direction normalized.

#### Can the dealer identify the lost permission?

Write $a_o=\Pr(B_o=-1)$ and $b_o=\Pr(B_o=1)$. An outside creation always blocks the second expansion after one lot at ten. An outside transfer blocks it only alongside customer creation. Hence
$$
 w=b_o+\Pr(C_o=1,B_o=0),\qquad
 \max(b_o,\omega-a_o)\le w\le \min(1-a_o,\omega+b_o).
$$
To attain the lower endpoint allocate the $\omega$ creation mass first to the two nonzero outside outcomes, then to transfers. Reverse the allocation for the upper endpoint. Mixing the two assignments attains every intermediate value.

The actual change $Z_1-Z_0$ on one-lot fills identifies $w$ directly by the frequency of strictly positive changes. Even if there are only two-lot fills and misses, denote the change frequencies by $d_j$ after two and $m_j$ after zero. Then
$$
 w=m_1+d_2,\qquad \omega=m_{-1}-d_{-1}+d_2+d_3.
$$
The miss identifies the outside law. A change of two after two requires creation and an outside transfer. A change of minus one requires no creation and an outside retirement. A change of three requires both creations. The ambiguous change of one can be omitted. This inference requires the common joint law across sizes and misses, sufficient observations at each size used and correct dating of the reports. With only two-lot fills, $w$ can lie anywhere from $d_2+d_3$ to $d_1+d_2+d_3$ in the absence of other information. All of $d_1$ can come from creation with retirement, or from transfer with outside creation. The first assignment contributes nothing to $w$, the second contributes the full mass. On the probability grid of twelfths, 6,188 joint laws gave both identities and attained both marginal bounds for all 1,183 marginal triples.

For example, at the Rising margin center set $a_o=1/2,b_o=0$. Now $1/4\le w\le1/2$. At ten the optimal order switches from one far lot to two at $597/1963$. If the desk is allowed to randomize and wants the smallest worst loss against a dealer knowing the joint law, it can send one far lot with probability $425/1963$ and two otherwise. Keep the realization private until submission and require identical customer and outside laws for each size. The result concerns **regret** conditional on ten. The [ordinary calibration rule](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#9-calibration-interface) requires support for a common optimum before proceeding.

To see this, sending two instead of one loses $L=1311975/8388608$ at the low endpoint. Sending one instead of two loses $R=2373903/4194304$ at the high endpoint. A probability $h=L/(L+R)$ of one equalizes the losses at $hR$, about .12254 tick-lots. The optimum is a maximum of affine scores, so the loss against this mixture is convex in $w$ and cannot exceed the larger endpoint loss. Conversely, weight the low and high laws by $1-h,h$. Their average $w$ is exactly the indifference point. No opening can beat the two tied orders on this average, so none can reduce the worst loss below $hR$. Without private randomization two far lots minimize the worst loss at $L$. Each other order loses more at one or both endpoints by the [seven scores](#when-does-the-contract-count-change-the-first-order).

#### Which reports require a new authorization?

In the changed model build the second receipt set from each possible first execution and every positive joint mass. Combine probabilities of equal reports. Generate the final keys from the actual second decisions, using the original signed variation and fee debits. Counts can now range from seven through thirteen at the second report and six through thirteen at the last. A transfer of two at eight followed by an outside retirement and a successful reduction leaves one lot to close at six. Two newly created contracts at ten with another outside creation can require closing two at thirteen. Merely widening the count check cannot establish that the first action, direction, wallet and settlement agree.

Hold fixed the two mixed openings in the Rising margin example and consider outside retirement alone. At ten, every retirement yields a second count outside the original support for the reported fill. At eight, only a filled near single with customer creation leaves a supported report after retirement. It looks like a transfer. The unsupported second mass is therefore $r_o[1-(1/2)(21/32)(3/4)]=193r_o/256$. The part with a position is $r_o[(21/32)(1/4)+1029/2048]/2=1365r_o/4096$. With the second policy rebuilt, the corresponding test of the **old** final table rejects nonzero closes of mass $22393r_o/32768$. This last comparison assumes the new second instructions were available. It cannot be added to the probability of suspension at the preceding appointment.

A separate test expanded the first receipts and priced every subsequent order through the [shared matcher](profile.py), including reductions at the two new endpoints. Across the three services and three modes, five independent outside laws and four additional dependent cases on Rising margin mixed gave 506 opening scores and 36,640 settlement histories. Summing over the actual reports reproduced the joint order, inventory and cash law under the effective probability in every case. The published implementation accepts only the original calendar. Suspend and reconcile if unrelated trades can change interest. A refusal leaves all outstanding exposure on the account.

### Can H18 rely on a two-share limit without a common seller?

A one percent chance that the two books serve separate sellers is enough to rule out both opening pairs in the [Durable limits comparison](metrics.md#what-is-the-value-of-quoting-for-the-routed-parent) if the desk must never hold more than two shares. On that illustrative market, a reliable statement of whether the seller is shared is worth .36055 tick-lots per visit in expected score at one percent. With a guarantee of one seller the statement is worth zero.

Keep the [two books and local cash accounts](environment.md#two-spot-books-serving-one-routed-seller). Change only the seller arrangement. Independently of attendance and the charge, draw separate sellers with probability $\rho$, otherwise the original single seller. With no attendance both asks disappear. Conditional on attendance, each separate seller owns two shares and uses only its own book. Each offers one at the ask, with the original survival probability $s$. Each can sell up to two in its later sweep, subject to the local balance. The two retention draws are independent with the original law. There is no split to charge. Keep one adverse move on attendance and a common innovation. The initial books, published toll and delivery clock are identical for both arrangements.

For a local seller, an immediate order buys one with probability $s$, a near bid buys its full size with probability $h$, and a far bid buys its full size with probability $hr$. There is one instruction per book. Given two active sellers these draws are independent. Hence for **any** $\rho>0$ all displayed and immediate commitments can fill together with positive probability. Of the 36 mixed pairs, only the 20 with total size at most two are safe. Randomizing cannot admit an unsafe pair with positive weight.

At charge zero the original $(N_2,I)$ can give three shares with probability $hs=105/128$ conditional on separate active sellers. At two the pair $(F_2,N_2)$ can give four with probability $h^2r=11025/16384$. Including attendance and both charges, the probability of exceeding two at the center is $171255\rho/262144$. These outcomes are reasons to withhold the bids before dispatch. A subsequent refusal to sell leaves the excess in the wallets.

#### What should the dealer submit with uncertain ownership?

Let $x,p,u$ denote attendance, probability of the larger child cap at A for a common seller, and probability of charge two. Use the [same comparison box](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#11-neighbours-and-when-to-choose-it). For pair $b$ and toll $K$ write $m_b$ for opening tickets. The next table gives scores conditional on activity before those tickets. Maximize
$$
 V_K(b)=x[(1-\rho)L_K(b)+\rho L_s(b)]-m_b/8.
$$

| Pair | One seller, $L_0$ | One seller, $L_2$ | Separate, $L_s$ |
|---|---:|---:|---:|
| $N=(N_1,N_1)$ | $637/32$ | $153307/8192$ | $5103/256$ |
| $J=(I,N_1)$ or its reverse | $10087/512$ | $10087/512$ | $10087/512$ |
| $D=(N_2,-)$ | $(644+637p)/64$ | $(644+637p)/64$ | $1281/64$ |

For $N$ one near fill earns 11.5 after sale and risk, two split fills 22.75. At charge zero the common seller trades twice with probability $h$. At two it trades once with probability $h(1-r)$ and twice with $hr$. Separate sellers give $2h(1-h)$ and $h^2$. For $J$ the immediate purchase leaves at least one available share even from a common seller. Each arrangement therefore gives the same independent opportunities with probabilities $s,h$. For $D$ two fills earn 22.875 on a single book. A separate local seller always has the larger cap. Each omitted safe pair is weakly dominated by a fixed row at each toll. Check the difference against each row at the eight $(x,p,\rho)$ corners. At least one row has all eight differences nonnegative for that pair. Interpolation in each variable proves the bound. At $\rho=1$ either site can supply $D$.

At zero charge choose the better of $N,D$. At two compare all three. At the center, in increasing order of $\rho$, the switches are

| Charge | Change | Equality at |
|---|---|---:|
| Two | $J$ to $N$ | $1155/1427$ |
| Two | $N$ to $D$ | $59869/72765$ |
| Zero | $N$ to $D$ | $4007/4410$ |

Each equality follows by subtracting the two affine scores. Thus the toll report first matters, loses its value, matters again and finally loses its value. At each of these three equalities the two charge states have a common maximizing pair. Over the full box, for $\rho>0$, the report has strictly positive value everywhere exactly for $\rho<1487/1869$. The earliest free switch follows by minimizing $V_0(N)-V_0(D)$ at $x=3/4,p=7/8$ near its zero. Equivalently check all four corners at zero and at the proposed cutoff. Until that point $J$ still beats $N$ at charge two. At that corner from the cutoff onward $D$ wins or ties at both charges, since it already beats $J$ and gains faster than $N$. For every positive $\rho$ the two-lot competitor can use the same safe menu, eliminating the original advantage over it.

#### What can a pair of receipts prove?

A guarantee of ownership before dispatch and evidence from execution have different values. Let $U_K$ be the original optimum with the single seller. If an authentic statement identifies the arrangement before bidding without disclosing activity, it allows $U_K$ in the shared case and $D$ in the separate case. For $\rho>0$ its value at a given charge is
$$
 (1-\rho)U_K+\rho(x\,1281/64-1/8)-\max_{b\in\{N,J,D\}} V_K(b).
$$
Weight by $1-u,u$. At the center this gives $37806339/104857600$ at $\rho=.01$ and $691681/2097152$ at $\rho=1/2$. As $\rho$ tends to zero from above, the value tends to $378721/1048576$, the original gap to a dealer allowed to submit two lots in total. At zero itself all 36 pairs are feasible without a statement. Any indication still allowing separate sellers with positive probability leaves the two-lot submission limit in force on that indication.

An execution impossible for one seller is evidence against the single-seller assumption. Consider the local quantities after both expiries, with the stated prices, fees and activity mark. Write $f_r=hr$. The table gives the probability that a correct receipt lies outside the original support **conditional on two active sellers**.

| Safe pair | Toll zero | Toll two |
|---|---:|---:|
| Two near singles | $2h(1-h)$ | $h(1-h)$ |
| One near and one far single | $f_r(1-h)$ | $f_r$ |
| Two far singles | $2f_r(1-f_r)$ | $f_r$ |
| Every other safe pair | 0 | 0 |

At zero charge both near bids stand or fall together for one seller. A far sale requires the near sale too when the prices differ. At two, a common seller with a discount of $3/2$ sells only to A when both bids are near. At a discount of four it sells to both. Thus a B-only purchase contradicts the model. With different bids at four, splitting gives $3+2-2=3$, tying the near sale alone. The customer chooses one destination. With two far bids the same tie selects A. In either case any fill on the excluded far bid proves inconsistency. Each remaining safe pair either faces a single venue with both caps possible, or has independently attainable fills from zero to one at each used site. An ordinary receipt never proves that the next parent is shared.

For example, at $\rho=.01$ and charge two the best safe $J$ cannot reveal separate sellers by a single impossible receipt. A mixed-price pair of single posts maximizes that detection probability at $x\rho f_r=441/65536$ per appointment given this charge. It sacrifices $17513727/2097152$ tick-lots of expected score relative to $J$ at the center. At charge zero two far singles give the highest probability, $208593/67108864$, at a cost of about .76323. These are comparisons among genuine funded orders with the changed settlement law. No frequency of past agreement supplies the hard quantity guarantee.

For an authorized change of protocol, rebuild the [closing records](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#5-algorithm) from all positive-weight fill vectors of both arrangements. Keep each coupled to its actual debit pair, charge and closing mark. For example $N$ respects the cap but a single-parent table would refuse a legitimate sale with conditional probability $7/32$ or $7/64$ on the two separate active sellers, depending on the toll. The original strategy requires confirmed linkage. Suspend on loss of that evidence and reconcile any prior orders before releasing the reservations.

An independent replay checked 360 distributions under each arrangement, 2,736 conditional scores and 10,902 settlements under 760 safe policies using the [shared matcher](profile.py) with the altered fill law. A second calculation coupled local payments to the original closing decisions over all three markets and modes and checked every safe pair for a receipt outside the original support.

### Would H19 actually buy the quantity it promised?

On Brief opportunity, a dealer facing a seller who has already waited wants both shares. Yet promising **less** can give it a better opening. The distinction arises when nobody guarantees to buy the shares the dealer leaves behind.

Keep the [seller's appointment](environment.md#a-seller-choosing-whether-to-wait), but suppose that conditional on a successful appointment the outside buyer arrives with probability $t$, independently of type, choice and all other draws. On absence the dealer is first, with no buyer for any remaining shares. The seller keeps them. On presence the original priority and residual purchase rules apply. The dealer sees the live ask before learning the backup outcome. The independent buyer at the last sale remains firm. The original market has $t=1$.

Consider first an enforceable commitment to the later IOC size $k=0,1,2$ announced with the opening bid. Zero means no IOC. An opening cross still ends the seller's participation. On waiting the seller expects to sell $H[2t+(1-t)k]$ shares. Conditional on a live ask the dealer wins its requested quantity with probability $s_t=1-t(1-s)$. Lower backup reliability can reduce the seller's proceeds while making a sent IOC more likely to execute.

Allow also a disclosed distribution over $k$ with mean $m$. Draw privately after the seller has committed, independently of the backup. The customer values expected sales linearly. In the [customer comparison](metrics.md#how-does-customer-choice-change-the-value-of-a-quote) replace $H$ by
$$
 H_c=H[t+(1-t)m/2]
$$
**only** to decide whether the seller crosses, waits or refuses. Use the actual $H$ to admit a waiting customer. At the resulting crossing and waiting probabilities use $s_t$ in the [paid loss](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#4-policy). Denote that loss for late size $j$ by $L_j$. Average it over the draw. The promised mean is sufficient for the seller. For the dealer an even chance of zero or two generally gives a different loss from a certain one. The first settlement check confused those orders. Scoring each realized size separately restored exact agreement.

#### Optimal commitments

Use the mixed menu and the stated exponential loss. Write $N,F$ for two lots at discounts one and two, and $N_1$ for one lot at discount one. In the table a pair gives the opening bid and the late size. For a noninteger $m$ use its two adjacent integers, taking the higher one with probability $m-\lfloor m\rfloor$. Use $m_*=(4/(5H)-2t)/(1-t)$ only in the indicated ranges.

| Service and access $H$ | Best deterministic promise | Best allowing a lottery |
|---|---|---|
| Brief opportunity or Changing access, $3/8$ | $(F,2)$ throughout | Same |
| Brief opportunity, $5/8$ | $(F,1)$ through $7/25$, then $(N,0)$ | $(F,m_*)$ through $t_*$, then $(N,0)$ |
| Patient sellers, $13/16$ | $(N,0)$ through $64/65$, then $(N_1,1)$ | Same |
| Patient sellers, $7/8$ | $(N,0)$ through $32/35$, then $(N,2)$ | Same |
| Changing access, $7/8$ | $(F,0)$ through $16/35$, then $(N,0)$ through $32/35$, then $(N,2)$ | Replace the first choice by $(F,m_*)$ |

The two moving quantities keep $H_c=2/5$. With $D_0=5/2,d=1/2$ and an eligible $F$, the seller compares one unit of immediate surplus with $5H_c-1$. At equality the seller crosses. A larger mean loses these early executions. At the high Patient sellers reports the corresponding comparison with $N$ and zero late quantity is $3$ against $5Ht-1$. Thus the last $t$ sustaining this cross is $4/(5H)$. Through that threshold all attendees hit $N$ and the loss is .51851078895. The change just above the threshold can be discontinuous because the seller's choices are discrete.

For Brief opportunity at $H=5/8$, $m_*=1$ when $t=7/25$. Above that point put $A=32/25-2t$. The switch $t_*$ solves
$$
 (1-t)[L_0(F)-L_0(N)]+A[L_1(F)-L_0(F)]=0
$$
with the $F$ response fixed at $H_c=2/5$ and the $N$ bid attracting all attendees. Expanding in increasing powers of $t$ gives coefficients approximately $(-.005932979031,.013387368331,-.001236269467)$. The derivative is positive on $[7/25,16/25]$. Exact evaluation brackets the tie between .46297103093219 and .46297103093221. At $t=1/4$, using $m_*=26/25$ gives loss .74094314766 against .74121058734 for one firm lot. Both lead to the same early sales and a live ask with probability $2625/32768$.

#### Checking every intervening probability

Fix an opening. At fixed mean and customer response, a mixture with positive probabilities at all three sizes can move mass in direction $(1,-2,1)$ or its opposite without changing total probability or mean. Take a direction of nonincreasing loss until one mass vanishes. Thus it suffices to compare all pairs of sizes, including zero and two. Opening randomization revealed before customer choice averages the corresponding conditional losses.

For each size pair, the attainable loss is affine in the mean between successive customer switches. Compare the two endpoint values, including the limit from the waiting side of each tie. The endpoints are integers or solutions of
$$
 H[2t+(1-t)m]D_z=2d+\max(0,n(D_z-i)\mathbf1_{J\ge i}).
$$
Split $[0,1]$ at every $t$ where one of these boundaries passes size zero or one. The ordering of the other boundaries follows from their constant $H_c$. On each open interval the draw weights are affine functions of $t$ divided by $1-t$, and each fixed-response $L_j$ is affine in $t$. Multiply a competitor's excess loss by $1-t$ and check the resulting quadratic at both endpoints and any interior minimum. Check $t=1$ and all other exact boundaries under the original tie rule. Inside the narrow root bracket above, compare each remaining choice with one of the two crossing choices and use monotonicity for that pair. At every stated optimum the minimizing value is attained.

The two menus gave 10,423 quadratic comparisons over 158 intervals and 170 direct boundary tests. The [shared matcher](profile.py) used $H_c$ for choices and $H$ for actual eligibility, with the draw weights applied to complete paid histories. On Brief opportunity and Changing access, 272 checks used 311 deterministic branches and 4,282 settlements. A separate Patient sellers computation checked 1,386 deterministic plans and 18,918 settlements. The original mixed table agreed at $t=1$ for every bid and continuation.

#### What happens without an enforceable promise?

At a live ask keep the seller population fixed when reconsidering the order. For Brief opportunity the two type-specific values of $R_z(0,1)$ are .81071448 and .91911088, against .67469468 and .86717599 for two. For Changing access they are .72486322 and .93165694 against .55282940 and .91325287. These figures include the closing charge. Even at the lowest priority $s$, the one-share loss including the IOC charge is below one for both types on both markets. It improves with priority. Two therefore strictly beat both alternatives at **every** posterior. The seller can anticipate two, so $H_c=H$ throughout. The seven opening scores become affine in $t$. At both endpoints $F$ wins on the low report and $N$ on the high report in each market, establishing the same ordering of the winner throughout. For Brief opportunity at $5/8$ the loss is .74439779725. The gain from a smaller lottery requires binding future conduct, even though the size can be drawn privately.

On Patient sellers the same inference fails. Under $(N,0)$ below the switches there is no waiting. No conditional type law exists there for an unexpected ask. Let $q$ be an assigned adverse probability in that event. Comparing a single share with silence requires
$$
 q\ge\frac{1-1/(128s_t)-R_0(0,1)}{R_1(0,1)-R_0(0,1)}
$$
for silence to be optimal. This follows by setting $\ell(-1/8)[1-s_t+s_t E R_Z(0,1)]\ge1$. At this bound, about .43, two shares are already worse than one by the [size comparison](#why-can-the-bid-change-at-the-same-overall-fill-rate). The prior $1/8$ instead favors one. At the same opening a promise of two induces only patient nonadverse sellers to wait and two is then strictly optimal on a live ask. After the two switches in the table the actual adverse probabilities on live asks are $1/8$ for $N_1$ at low access and zero for $N$ at high access. Their promised sizes are voluntary.

A binding commitment, an order the dealer would send on its own and a response at an impossible observation are separate claims. The [original service](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#10-limits-and-failure-modes) requires the full outside purchase. It does not authorize these lotteries or an order after an inconsistent report.

### What if a settled sale misses the H20 volume fixing?

On Balanced transfers a two-share sale to the end buyer can clear the dealer sector's entire overhang. In the original [participation schedule](environment.md#a-seller-responding-to-gross-volume), that sale always releases another share. Suppose instead that the dealer receives cash and gives up stock as before, while the seller counts the sale only if its public print reaches the final fixing. Announce the counted quantity at 2040 with no subsequent adjustment. This stress changes neither the dealer's actual sale nor the customer's earlier commitment. A [missing disposal instruction](metrics.md#what-if-the-disposal-instruction-never-leaves) changes both the cash and the shares.

Let $B$ indicate the two unrelated transfers and $Q,R,K$ be the first purchase, disposal and second purchase. A completed sale has one print for the entire execution. Let $A$ indicate timely inclusion. Keep the two earlier transfers timely. Now
$$
 V_{\rm settled}=5+2B+R,\quad V_{\rm counted}=5+2B+AR,\quad
 N=B+A\mathbf1_{R>0},\quad D=2-R+N,\quad q=Q-R+K.
$$
The dealer, other dealers, end buyer and parent have $q,2-Q+N-K,R,2-N$ additional or remaining shares respectively. They still sum to four. With $Q=R=2,B=A=0$ the dealer's account is flat, $N=D=0$ and the closing displacement is $\pm v$. Add those endpoint marks to the [return calculation](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#8-derivations) before computing price regressions. On Balanced transfers neither mark belongs to the original endpoint set. Losing the print has no direct cash cost, but changes who can buy next and the mark carried into the following hour.

Retain the [sale guard](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#4-policy). When selling $n$ shares in place of holding them all, the pressure relief on unsold shares now adds $a(n-A)(Q-n)$ on a fill, before any further intake. It is nonnegative. The only new positive case is $Q=2,n=1,A=0$. The original guard remains conservative at the same forecast. Continue to reserve and reconcile the full sale before crediting any prospective purchase.

#### How early must the sale print?

Let $x$ be the inclusion probability on an immediate execution and $y$ on a passive one, independently of other draws conditional on the order. The immediate sale occurs thirty seconds earlier, so consider $0\le y\le x\le1$. With common reporting delay $T$ and eligibility through the fixing, these probabilities are $\Pr(T\le696)$ and $\Pr(T\le666)$ seconds. The calendar reports the result after the disposal decision. It gives no dealer a choice of which trades to count.

At 2040 optimize under the confirmed $N,D$ and actual cash. At 1320 average the resulting continuation factors for $A=0,1$ **before** choosing the sale. In [H20's recursion](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#4-policy) this replaces the final value following a sale by $(1-z)W_3^0+zW_3^1$, with $z=x$ for immediate and $y$ for passive. A miss has the same continuation for either flag. The message charge and disposal proceeds enter once. At 600 integrate the optimized values over $B$ as usual.

At the Balanced transfers preset in mixed mode open with two at distance two, and after a miss sell nothing. After a full opening, compare selling both immediately with selling both passively at distance $2-B$. The table gives the intermediate expected exponential factors before credit for the opening. Use the exact recursion for ties.

| $B$ | Immediate if omitted $I_0$ | Immediate if counted $I_1$ | Passive if omitted $P_0$ | Passive if counted $P_1$ |
|---|---:|---:|---:|---:|
| 0 | 1.142631593 | .898181730 | 1.005096092 | .858178114 |
| 1 | .898181730 | .791448483 | .888409041 | .805663939 |

Comparing each role against all other sizes and distances at its two endpoints establishes these two choices throughout. Sell immediately precisely for
$$
 x\ge b_B(y)=\frac{I_0-P_0+(P_0-P_1)y}{I_0-I_1}.
$$
The two lines are approximately $.562632758+.601014773y$ at zero and $.091561810+.775251426y$ at one. The first stays above the second. At equality the lower distance wins. On the diagonal only the second line is crossed, at .40739662206. At $x=1$ a passive sale at $B=0$ must have inclusion probability above .72771462743 to beat selling immediately.

To verify the opening, enumerate the seven first tickets. On an opening miss there is no intermediate sale. After one or two shares there are four or seven choices at each of the two transfer reports. Optimize the last bid for each actual fixing. This gives $1+3(4^2)+3(7^2)=196$ plans with losses affine in $x,y$. The three vertices of the triangle and four intersections of the lines with its edges give 1,372 comparisons. At each vertex the stated sale choices attain minimum loss and every other first bid strictly trails. Linear interpolation within each piece proves the claim. At $x\ge b_0(y)$ a single sale instruction works at both transfer reports. Even full knowledge of the transfers then adds nothing at 1320.

#### Can the dealer still beat a single purchase?

Keep the [original comparison region](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#11-neighbours-and-when-to-choose-it) and the same realization of each service opportunity for the competing policies. Put $x=y=z$ for the next table. Both paid plans bid two at distance two, sell both at distance two without transfers and make the largest feasible later bid at distance two. They differ only in the disposal after transfers. Values are conditional on the inclusion rule, averaging over all events from the start at the preset. Interpolate each column pair linearly.

| Sale after transfers | Mean at zero | Mean at one | Loss at zero | Loss at one |
|---|---:|---:|---:|---:|
| Near post | 5.711759 | 7.954254 | .735299905006 | .671989134008 |
| Immediate | 5.423137 | 7.801118 | .737993923088 | .668070387192 |

Switching to immediate execution sacrifices mean income and lowers the loss factor above the crossing. To extend the comparison, use the [six independent reach probabilities](metrics.md#how-much-does-distinguishing-a-transfer-from-a-sale-buy) and both endpoints for transfer probability $u$ and timely reporting $z$. At each last decision a far bid for the maximum feasible size minimizes loss at every reach corner. The conditional comparisons extend by interpolation. Against each of the other 194 opening and sale plans, compute the smallest excess loss over the near plan and separately over the immediate plan on the 256 vertices. The larger of these minima always exceeds .00026224. Thus each competitor loses to at least one fixed plan throughout. This argument concerns sales after the chosen opening, which fills zero or two. Optimal sales after an alternative single purchase can vary.

At $z=0$ the near plan always wins, at $z=1$ the immediate plan. If $d_z$ is the loss of immediate less near, the switch is $d_0/(d_0-d_1)$. It ranges from .10016916 to .74223721 on the expanded box. These are extrema at the vertices because each interior numerator and denominator is an interpolation with the same weights and the denominator is strictly positive. The smallest threshold takes low reach on both opening and disposal passes and high reach on both later passes. The largest reverses them.

**One purchase, free tickets.** The sharp minimum advantage on the common-reach region is .008936942588 in loss factor, rounded. This bound survives **unequal** inclusion probabilities. Consider the entire rival menu with no purchase after an opening fill. A credited sale can only increase pressure on the remaining shares. It supplies no additional eligible purchase. Thus evaluating the rival at $x=y=0$ gives a lower bound on its loss. An opening miss has no sale to count.

For a paid upper bound on loss use the near plan. Its disposal either misses or sells both shares. On a success, $D=N$ and the new bid is for $N$ shares. With reach $w$ at distance two, its subsequent expected factors for $N=1,2$ are
$$
 (1-w)\ell(-1/8)+\tfrac w2\sum_{s=\pm1}
 \ell\big(N(27/4-N+3s)-1/4\big).
$$
For $N=0$ use one. At both endpoints of $w\in[(223/256)^2,(227/256)^2]$ these three values decrease strictly with $N$. At the lower endpoint they are $1,.789990,.698233$ to six decimals. Therefore using zero inclusion for the paid plan is conservative too.

At zero inclusion the best free plan bids and sells two at distance two for either transfer report and buys the available single after a miss. The least excess over the paid near plan on the 128 independent corners exceeds .00779781. For common reach average corner gaps by number of high passes, using the nonnegative [group weights](metrics.md#how-much-does-distinguishing-a-transfer-from-a-sale-buy). The seven averages at $u=1/4$ begin at .008936942588 and increase to .009974210242. At $u=3/4$ they start at .050482323456 and increase to .053304395570. The smallest value is attained at $r=223/256,u=1/4,x=y=0$.

**A common sale after either transfer report.** For equal inclusion rates this rival also trails throughout the original region. Group plans opening with a far double by the distance of their two-share disposal, putting every remaining plan in a fourth group. At each vertex take the best rival in the group before averaging by number of high passes. Compare distances zero and one and the fourth group against the immediate plan, distance two against the near plan. The respective lower bounds in order zero, one, two, other are .004368524511, .001287630837, .000991568334 and .035187648510 to displayed precision. The third is attained at $u=1/4,r=227/256,z=0$. A lottery of common sales preserves the bound. The example $x=1,y=0$ above explains why identical inclusion rates matter for this result.

The [calculator](profile.py) replayed 1,424 settlements for 90 endpoint policies. A separate calculation checked six points on the reporting triangle using 180 histories, weighting each branch by its chosen disposal role. The overhang check caught a test that had counted a sale of two as two new releases. Replacing the quantity by the indicator in the release identity reconciled all marks and payments. The original service requires a complete counter. To apply a changed rule, record both volume totals, the inclusion evidence and the settled debit, reserve all confirmed purchases and use the actual pressure at closing. An unexplained missing print still requires suspension.

## Individual checks before the tier audit

The following historical counts cover one completed draft check for each of H01–H10, including the last wording review when available. These are historical results. The tier check below tests the edited implementations. The draft checks covered 338 distinct formula families within entries at 2,908 parameter points under the $10^{-6}$ relative test with exact agreement required at zero. The 5,420 additional certificate comparisons tested such details as optimal actions, probability mass and the derivatives of the cash transform. The H08 wording review repeated an identical list of formula checks. Count its 37 families and 291 points once.

For each strategy the checker ran 33 baseline simulations, repeated the nine active controls in the forecast test and ran 54 changed forecasts. Each simulation tested mean wealth and the finite transform at four negative and four positive tilts. The second copies of the controls used the same seeds, path counts, estimates, targets and standard errors. In total, the 960 trials used 100,672,512 path draws including 11,796,480 on those repeats. Several markets and modes share random draws. This count describes computational work.

Of 8,640 comparisons, 1,377 had zero standard error and matched exactly. These were the 144 flat ordinary cases and nine forecast changes that left no exposure. On the remaining comparisons the largest absolute difference was less than 2.403 standard errors, on H04 mixed with half the true slope on Strong public signal. No simulation in these ten completed checks needed the fourfold retry. A timing failure and a statistical miss have different consequences.

### Decision deadlines

The ten successful runs timed 705,424 ordinary calls and 4,911,088 calls with fixed forecasts. The latter include the repeated controls. Each stayed within 10 ms elapsed. Earlier attempts and separate diagnostics included the following failures. These are group maxima in milliseconds. A maximum does not count all the late calls or estimate the probability of a late order.

| Entry | Elapsed maxima above 10 ms in the documented groups | Evidence |
|---|---|---|
| [H03](metrics.md#checking-the-two-queue-dispatcher) | 14.099167, 14.4031 | Both maker. Neither had a simultaneous measurement of processor time. |
| [H04](metrics.md#checking-the-local-price-dispatcher) | 17.564083, 12.256958, 28.465042, 15.49075, 15.1337, 10.151959, 11.760208 | The last maker diagnostic used .050834 ms on its own thread. The earlier misses have no such explanation. |
| [H05](metrics.md#checking-delivery-deadlines) | 19.322167, 10.697708 | Maker and mixed on Fading premium with half the volatility estimate. The second occurred even after simplifying the fee calculation. |
| [H07](metrics.md#timing-the-customer-decisions) | 22.333125, 14.499417, 27.179209, 11.4248, 13.148459, 10.642416, 10.4577, 20.5232, 10.938291, 16.768792 | Six later misses have enclosing thread times below .144 ms. Moving the timing work ahead of the numerical workers did not eliminate elapsed misses. |
| [H09](metrics.md#verifying-the-delayed-exit-dispatcher) | 16.693458 | Maker on Costly second lot under half volatility used .035291 ms on its thread. Keep scoring a public label even if the dealer misses its order. |

The checker kept the elapsed limit throughout. Newer checks time each group before the numerical workers start. In each worker they reconstruct the same input and order sequence and verify its digest. Earlier [H07 testing](metrics.md#timing-the-customer-decisions) also caught a fee calculation that rejected the changed market while freezing the policy. The corrected comparison rebuilds the admissible observations at that fee while preserving the order choices.

A live dispatcher must compute the last safe send time, reserve for any order already sent and withhold a decision that misses the earlier of this time and the 10 ms deadline. If a required reduction can no longer execute, leave the exposure in the account and reconcile it. The model's scheduled close can no longer price that path. Neither fast processor times nor a successful run on the development host guarantees service on a particular AWS instance.

### H09 on a missed opening or reduction

Four additional individual checks on [Costly second lot](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#5-algorithm) each stopped at one late decision while the Common comparison was being recomputed. Each input below is the zero-based index in its own timing group. The deadline is 10 ms elapsed. The separate thread measurements do not identify the cause of a delay.

| Mode and forecast | Input | Receipt second | Elapsed / thread ms | Intended response |
|---|---:|---:|---:|---|
| Maker, high volatility | 81 | 2232 | 11.288792 / .042000 | Buy one to reduce a short at 8197, fee-inclusive cap 8197.125, expiry 2262. |
| Taker, control | 2123 | 2532 | 13.814875 / .043250 | With forecast $673/1184$ buy one at 8184, fee-inclusive cap 8184.125. |
| Taker, high markout | 732 | 2172 | 14.043250 / .026084 | With forecast $29371/46592$ sell one at 8200, fee-inclusive floor 8199.875. |
| Taker, low volatility | 851 | 1572 | 16.065708 / .042667 | Reject the invalid zero mark. One lot is still long in the supplied statement. |

If the first buy never leaves, the short remains open. On a one-lot opening the scheduled second reduction requires a zero position after the first. Sending a replacement then would violate the stated reconciliation test. Stop and preserve the actual position. With a confirmed unsent opening in either of the next two cases, retain the public evidence for scoring. Missing that ticket earns no customer concession and costs no entry message. A missing response alone leaves the instruction unresolved.

Between the second and third checks the implementation replaced two generator expressions per record with explicit integer updates of the four expert weights. Both implementations agreed with all 170 conditional probabilities and returned identical orders on 8,448 test inputs and 392,688 additional calls across both order caps and the 27 forecasts. All 180 additional simulation and certificate records agreed exactly. The shorter update does not guarantee a timely callback. It does not enter the reduction or invalid-mark branches.

A fresh individual H09 check after the code change timed 135,168 ordinary decisions and 943,488 with fixed forecasts. All 1,078,656 calls met the 10 ms limit, with the longest at most 9.335 ms. The 96 finite-horizon records matched the earlier accepted run, including the seeds, targets, estimates and standard errors. All 864 comparisons passed on the first attempt. The largest discrepancy was below 2.102 standard errors. The check also passed 756 certificate comparisons and 297 formula comparisons across 36 claims. This run and the four earlier misses measure different executions on the same host.

### Which histories did the timing checks exercise?

The draft checks applied each forecast to the original timing inputs. That includes important rejection cases. It can miss a valid order when a different opening size changes all subsequent statements. For [H03](metrics.md#checking-the-two-queue-dispatcher) maker on Durable bids, raising estimated volatility by half reduces the opening from two lots to one. The original two-lot confirmations are now inconsistent. Replaying the actual one-lot intake adds 26 distinct inputs. Two issue allocation instructions and four restore holdings. The other twenty issue nothing. The 416 timed calls on those inputs reached .294083 ms elapsed.

For each of the 630 controls and altered forecasts, prepare its own plan and trace the shared market with that plan. Retain the original timing inputs, including all deliberate errors. Append each previously absent release once within that case. H01 includes all five possible opening inventories and H05 includes pending deliveries at either site. H09 tests the supported exit quantities separately from the public histories. These are tests of possible inputs to a callback. They carry no probability weights. H01 previously kept a representative by service status, stage, holding and submitted sizes. H02 grouped by stage, direction and receipt history. The latter key omitted the closing mark even though the close limit moves with it.

| Rule | Cases with added inputs | Added inputs | Of which issuing instructions | Largest elapsed time among added calls (ms) |
|---|---:|---:|---:|---:|
| H01 | 63 | 18,461 | 12,902 | 13.420000 |
| H02 | 63 | 1,550 | 1,006 | 1.622333 |
| H03 | 12 | 242 | 86 | .304375 |
| H04 | 12 | 814 | 662 | .074917 |
| H06 | 4 | 32 | 28 | .082125 |
| H07 | 14 | 1,473 | 1,469 | .162541 |
| H10 | 5 | 116 | 36 | .063500 |
| Total | 173 | 22,688 | 16,189 | 13.420000 |

H05, H08 and H09 needed no additions on these traces. Two fresh interpreters with different hash seeds produced identical input and decision digests. A separate run timed just the additions, sixteen calls per input after warmup, with cleanup between groups. Of 363,008 elapsed measurements, **at least one exceeded 10 ms**. One group had a maximum over the limit. The largest thread time across all groups was .410375 ms.

That group was H01 taker on Persistent offers with estimated markout at 150% of truth. The 13.42 ms call took .157625 ms on its own thread. The group covers 217 closing passes, 18 passes at the second decision, eleven second orders after service and fourteen compulsory second orders. The maximum does not identify which input ran late. The same 4,160 calls repeated with a maximum of .105417 ms. A diagnostic that retained indices on a further 16,640 calls reached .233833 ms. All returned the same orders as before. The original timing failure stands. The [timing helper](profile.py) now reports the number of calls strictly over 10 ms and the zero-based input and repetition of the first maximum. It records these after the last timed call. Tests with controlled clock readings covered equality, offsets of one nanosecond on either side, and tied maxima in later repetitions. See [the cost of losing that decision](metrics.md#what-happens-if-the-second-h01-decision-is-late) before using the timely profile.

### Which orders were due when a callback ran late?

Before the extension to twenty Hard entries the tier run reproduced all 150 Common rows for the original fifty entries. The individual checks for H02–H06 and H08–H10 passed on 4,455,968 measured calls with a maximum of 5.16675 ms. Two checks stopped on elapsed time. The table includes those two failures and five more in diagnostics or subsequent runs. Each row records a distinct late call, separate from the earlier 13.42 ms observation. Indices count from zero within each measured sequence. An intended ticket describes the answer of the rule on that input. It does not imply a fill.

| Check | Market and forecast | Input | Elapsed / thread time (ms) | What the timely rule requests |
|---|---|---:|---:|---|
| H01 mixed, first tier run | Persistent offers, baseline | 89 | 19.768 / .173541 | Offer two from a long position of two at the last appointment. |
| H07 mixed, first tier run | Reliable immediate depth, half the true slope | 173 | 10.169625 / .064833 | Restore both accounts as calculated below. |
| H01 maker, repeat | Sparse invitations, 150% volatility | 222 | 11.030584 / .175292 | Bid for two at the last appointment while short one. |
| H01 maker, replay of that group | Same | 192 | 14.242209 / .206250 | Submit one bid from flat at the second appointment with service still due. |
| H01 taker, original calculation | Thin passive follow-up, baseline | 150 | 10.235833 / .196 | Sell two immediately with service still due. |
| H01 taker, revised calculation | Sparse invitations, 150% volatility | 290 | 17.508958 / .166625 | No order. One lot remains short. |
| H01 maker, revised calculation | Persistent offers, baseline | 455 | 18.181 / .116666 | From flat, bid for two and offer two at the last appointment. |

The H01 mixed input repeated 4,096 times with a maximum of 5.125375 ms. Its 9,168-call group reached .162584 ms. Two 4,096-call repeats of Sparse maker input 222 reached at most .151958 ms. The second replay of that group produced the miss at input 192. The same ordered inputs and decisions reproduced the recorded digest. Both Sparse maker histories matter. Losing the last bid can leave the short open. Losing the earlier bid can fail the service requirement without creating a position.

**Checking the H01 drawdown calculation.** For earlier statements with wealth $W_j$ and current wealth $W_i$, form $b_j=16(W_j-W_i)/(\tau z_0)$ in sixteenths of a tick-lot. Reject a noninteger. A prior breach occurs exactly when $\max_{k\le j} b_k-b_j>144$ for some $j<i$, since the same current value cancels from both terms. Initialize the peak with the first earlier balance, even when negative. Only at the current date include $b_i=0$. If no breach is recorded, test and index the current deficit $\max(0,\max_{j<i} b_j)$, zero with no history. An earlier deficit of exactly 144 is allowed. This reduces the number of rational comparisons on the live path.

The two calculations returned identical instructions on 141,227 comparisons including receipt times, invalid histories, balances on either side of the drawdown limit and the releases added under altered forecasts. A separate grid test checked four tick and lot combinations, all three resolutions and both fractional and very large balances. Both routines selected the correct index in 2,856 safe and 2,928 breached cases and rejected 1,584 off-grid cases. In paired measurements with 491,600 calls per implementation, the median of the 66 group medians fell from .048000 to .031625 ms. Each implementation had one late call in this experiment. Faster arithmetic alone did not ensure timely dispatch.

**H07 on the two restoration books.** In [the two-customer law](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#2-environment-and-assumptions) the statement delivered at 132 seconds shows both marks at 8196 and holdings $(-1,0)$ against the opening $(0,2)$. Buy one P1 contract reduce-only and two B1 shares, posting both at 8196 with a fee-inclusive reservation of 8196.125 and expiry at second 162. A local discard before transmission leaves both deviations. Sending only the contract order leaves the spot purchase outstanding if the contract fills. Keep each pending order reserved until its own confirmation. A missing restoration terminates the renewal calculation.

The probability of this statement can be checked independently. Each mark has gained four over two moves, with news steps of ten and adverse steps of two. This requires both customers to buy on each date and each news sign to reverse. The directions have probability $1/16$. With correlation $\rho=7/8$ the reversal probability is $2((1+\rho)/4)^2+2((1-\rho)/4)^2$. On both paths through the required holdings the half-slope policy takes on both books at both dates. B fills twice and A exactly once, with conditional probability $2p^3(1-p)$ at $p=27/32$. Multiplying gives $11120895/2147483648$, about .518%. Summing the joint law of both marks and holdings gave the same fraction. It measures how often these inputs reach the policy, not the probability of a timing failure. Replaying the input 4,096 times took at most .037958 ms per call and all 15,136 calls in the full group took at most .050083 ms each. Loss of authorization, outstanding messages or a change of mode withheld both requests.

**Subsequent individual checks.** H01 and H07 each passed a complete rerun including their 33 baseline cases and 54 changed forecasts. All 491,600 H01 calls met the deadline, with a maximum of 5.18525 ms. The 1,031,952 H07 calls took at most 5.73279 ms. Each measurement spans three ordinary groups and 63 forecast groups including their controls. The earlier misses still constrain use of the timely profiles. These results complete the individual reruns for the first ten entries. The next ten sections record the checks of H11 through H20.

### H11 after retaining the opening journal

Two checks of Expensive news taker exceeded 10 ms. Both had one-lot sale instructions in the opening journal. The baseline closing statement at index 8183 showed one short and no book. Input 34 in repetition 9 took 10.9215 ms elapsed and .033083 ms on its thread. A complete book would have required an immediate purchase at 8184. In a second check at half the markout estimate, input 32 in repetition 7 had the book but reported three long. That rejection took 13.820833 ms elapsed and .052458 ms on its thread. Neither report authorized an order. The first short still requires attention.

On 8,192 repeats of each rejected report the maxima were .040417 and .035459 ms. The two 4,032-call groups reached .061792 and .049833 ms. The completed run with both capacity exclusions timed 289,408 calls across 66 groups. Its largest elapsed time was .845916 ms and its peak thread time .091584 ms. Preparation took at most .878626 seconds and reported memory stayed below 192 million bytes. All 291 formula comparisons and 864 fixed-start comparisons passed. Only the three computing rows changed in the regenerated baseline and robustness tables. The [earlier missed deadline](metrics.md#checking-the-first-dealers-orders) and the two new misses remain relevant to deployment.

### H12 after reconciling both reductions

The completed run measured 490,400 calls in 66 groups. The highest elapsed and thread times were 1.53563 and .087292 ms. The largest reported preparation was 1.20064 seconds and peak process memory was 252,084,224 bytes. All 279 formula comparisons and 864 fixed-start comparisons passed, the latter within 2.585 standard errors. The separate [receipt checks](#which-fills-can-precede-a-queue-reduction) exercised 1,254,660 calls on optimized plans with a maximum of 6.325833 ms. The regenerated baseline and robustness results changed only in the time, memory and preparation rows.

### H13 after checking the settled debit

After limiting the callback to two decision lookups, the 66 groups passed 379,872 timed decisions. The longest took 5.66613 ms elapsed and .040666 ms on its thread. Peak thread time was .112625 ms. Preparation took at most .55319 seconds and reported memory peaked at 187,432,960 bytes. The 405 formula comparisons passed. All 864 fixed-start comparisons were within 1.829 standard errors. The [independent settlement tests](#can-a-residual-be-closed-after-a-missed-reduction) measured up to 5.189125 ms on 1,239,040 calls and 5.663 ms in the separate debit sweep. An earlier run of that sweep reached 8.495834 ms. The regenerated profile and robustness tables have identical financial values to the draft. Time, storage and preparation entries now describe the receipt checks and the smaller inactive branch.

### H14 after checking the fee wallet

The 66 timing groups covered 488,496 decisions. The maxima were 6.27346 ms elapsed and .170208 ms thread time. Preparation took at most .579347 seconds and reported memory peaked at 193,724,416 bytes. All 312 formula comparisons passed. The 864 fixed-start comparisons were within 2.644 standard errors. The regenerated baseline and robustness tables changed only the computing entries.

The [independent ledger](metrics.md#checking-the-fee-wallet-return-distribution) and companion again agreed on 10,059 scores, 2,961 actions and 2,090 histories across 126 plans. Their fresh calculator outputs were byte-identical. Some unrounded values differ from the earlier run. Against the integer laws at two lots all 630 quantiles agreed. The relative errors in the defined nonzero mean, standard deviation, skew and excess were below $3.568\,10^{-16}$. The maximum absolute log loss probability error was below $2.886\,10^{-13}$ and shortfall error below $1.554\,10^{-13}$ of capital. The 29 positive monthly probabilities below floating-point range remain distinguishable in logs.

**Stress timings.** The separate [receipt tests](#can-both-balances-agree-with-an-impossible-trade) peaked at 9.365875 ms in 1,554,350 optimized calls and 14.353667 ms in 3,129,921 forced calls. Only the maximum elapsed time was retained in the latter experiment. The action and cause of the delay are unknown. A further 463,692 forced calls recorded elapsed and thread time separately. One took 10.062708 ms with .047750 ms of thread time. The first post had missed and the second customer sold one for cash. After its resale the wallet still held both D. That last statement required silence. All 81,288 orders in this follow-up met the limit. Withhold a late instruction and reconcile both assets before any new commitment. A late mandatory order threatens renewal even if the marked account shows a surplus.

### H15 after reconciling both purchases

The first run had one late maker call among 14,240. It took 14.9412 ms with .103458 ms of thread time. The last statement claimed one share of A after two had been acquired and both sold. The correct response was rejection. An independent [boundary test](#which-two-book-statements-can-authorize-a-sale) also recorded a 10.963583 ms rejection with .044291 ms of thread time. Moving the two balance tests ahead of the pricing lookups lets contradictory quantities stop earlier. The final boundary run peaked at 2.007917 ms for 195,372 calls. These observations do not identify the cause of either delay.

The completed 66 groups passed all 307,744 decisions. The maxima were 6.51675 ms elapsed and .327875 ms thread time. Preparation took at most .754112 seconds and reported memory peaked at 237,305,856 bytes. All 291 formula checks passed and 864 fixed-start comparisons were within 1.638 standard errors. A fresh H14 check after sharing the seller rule also passed all 488,496 decisions with a 4.33204 ms maximum.

The [independent calculation](metrics.md#checking-the-shared-sale-limit-distribution) matched 15,981 scores, 6,804 actions, 53,120 cash components and 587 occupation weights in 126 plans. All 1,260 day and month quantiles agreed at the two size caps. Across active laws the largest relative errors against the integer enclosures were below $4.429\,10^{-13}$ for the drawdown root and $1.019\,10^{-16}$ for the loss rate. Absolute log loss probability error stayed below $4.275\,10^{-13}$ and shortfall error below $2.257\,10^{-13}$ of capital. The opening tick fraction is one third of the spread. The regenerated tables update computing entries only.

### H16 after checking the two exit instructions

The first full rerun passed 461,616 calls, peaking at 8.13542 ms. Five subsequent runs stopped on a deadline violation. The first reported two misses and retained the slowest input alone. The timing routine now returns every late input index, repetition, elapsed time and thread time from the recorded arrays after measurement. The limit remains 10 ms. Deterministic clock checks included calls exactly at the limit and one nanosecond over it.

| Market and estimate | Input, repeat | Elapsed and thread ms | Intent at that report |
|---|---|---|---|
| Fleeting exits maker, $1.5\kappa$ | 58, 13 | 20.904375, .052667 | Levels $(-1,0,0)$, negative news, no entry. Both tickets empty. The other late input is unknown. |
| Costly deadline maker, control | 187, 10 | 11.045791, .066458 | Reject a claim of five A after buying two. Four would permit posting two at 8199. |
| Costly deadline maker, $1.5v$ | 242, 11 | 10.540333, .079500 | Only the A reduction filled. Post to replace two B at 8188. |
| Costly deadline mixed, $1.5v$ | 392, 15 | 13.437541, .086917 | The late opening filled on both books. Post to sell two A at 8202 and buy two B at 8188. |
| Fleeting exits taker, control | 886, 12 | 11.2141, .182291 | After selling A, take two B at 8206. |

The three final purchase histories have physical masses $922640625/1099511627776$, $1366875/536870912$ and $3375/4194304$ respectively. Missing either required restoration prevents renewal with two of each asset. In the first row the actual empty history has mass $83/4096$. Keeping the levels and news fixed while varying customer receipts gives seven histories altogether with total mass $1/32$. One of them requires both a two-lot A sale at 8182 and a two-lot B purchase at 8192. The prices alone cannot reconstruct a missed order. None of these probabilities estimates scheduler reliability.

The balance equation now precedes price lookups. Receipt checks use ten precomputed sets. The last two misses above occurred even with that change. The completed run with numerical libraries restricted to one thread passed 461,616 decisions across 66 groups, with maxima of 1.81196 ms elapsed and .120167 ms of thread time. Preparation peaked at 1.09644 seconds and memory at 224,362,496 bytes. The observations do not identify the cause of the misses or establish a real-time guarantee. All 340 formula checks passed. The 864 fixed-start comparisons were within 2.503 standard errors. After sharing the fill support, H14 and H15 also passed their 488,496 and 307,744 decisions, with maxima of 8.41496 and 2.33825 ms.

An [independent account](metrics.md#checking-the-stationary-spread-distribution) reproduced 126 plans, 20,124 histories, 160,992 payments, 574 calendar weights and 252 regression coefficients. All 1,260 quantiles agreed with the integer bounds across both clips. Maximum relative errors were below $1.013\cdot10^{-16}$ for the terminal loss rate and $3.872\cdot10^{-13}$ for the drawdown exponent. Absolute errors were below $3.251\cdot10^{-13}$ for log loss probability and $6.529\cdot10^{-14}$ for shortfall in capital units. The regenerated profile and forecast tables changed only computing costs.

### H17 after enforcing the interest and direction probabilities

All 1,065,920 calls in 66 groups passed. The maxima were 2.04583 ms elapsed and .151209 ms of thread time. Preparation took at most .616498 seconds and memory peaked at 185,237,504 bytes. All 318 numerical formula checks passed. The 864 fixed-start comparisons came within 1.449 standard errors. The [three earlier late rejections](metrics.md#checking-the-interest-receipts) remain relevant to dispatch risk. Regenerating the two tables changed 36 computing rows and no financial values.

The independent journal and companion produced identical return summaries over both horizons. All 1,008 opening and 9,912 continuation values, 7,000 paid histories and 56,000 channel payments agreed. The [integer check](metrics.md#checking-the-interest-return-distribution) reproduced all 1,260 quantiles. In 102 of the 126 monthly cases, binary64 rounds a strictly positive loss probability to zero. Check the finite log probability instead. Across both horizons and caps absolute log errors stayed below $4.623\cdot10^{-13}$ and absolute shortfall errors below $6.134\cdot10^{-14}$ of capital. Across 26 distinct laws relative errors stayed below $9.832\cdot10^{-17}$ for the loss exponent and $3.908\cdot10^{-13}$ for drawdown. Joint variation of all three forecasts gave 486 positive-mean plans. In 219 the initial count strictly changed the optimal score, exactly the cases with different first actions.

### H18 after restricting the live split charges

The support correction, the [omission test](#which-routed-reports-are-reachable) and the final linked article each passed 272,960 decisions in 66 groups. Peak elapsed times were .296417, 2.1355 and 2.44738 ms. Across these checks thread time reached .10225 ms, preparation .502994 s and resident memory 190,660,608 bytes. The last run passed 474 formula comparisons including 54 omission tests. All 864 fixed-start results came within 1.857 standard errors. The regenerated baseline and robustness blocks changed 27 computing rows. Financial results stayed unchanged.

The independent solver agreed on 15,228 scores under joint misestimation, 48,600 histories and 66,928 cash components. At both caps on the ordinary and single-error cases, the independent policy and companion yielded identical day and month results. The [integer distributions](metrics.md#checking-paid-routes-across-two-books) matched all 1,260 quantiles. Absolute errors were below $4.469\cdot10^{-13}$ for log loss and $6.785\cdot10^{-14}$ of capital for shortfall. Across 36 distinct laws the relative errors were below $9.338\cdot10^{-17}$ and $4.515\cdot10^{-13}$ for the loss and drawdown exponents.

### H19 after restricting the live appointment reports

In the first run, taker input 588 on repetition six took 14.965959 ms elapsed and .102208 ms of thread time. The closing view on Patient sellers had no touch. With one share, debit 65,402 eighths, $H=7/8$ and mark 8163, withholding was correct. Restoring the two-by-two book at 8162/8164 calls for a one-share IOC at a net floor of 8161.875 through second 2755. Closing realizes a loss of 13.5. [Suspending without a sale](metrics.md#what-does-an-unsent-h19-order-cost) leaves a marked loss of 12.25 and one share exposed. The processor time alone cannot explain the elapsed delay. Separate checks of 16,384 calls on each view took at most .054583 ms with the damaged book and .074875 ms with the valid one.

The unchanged retry passed 313,648 decisions in 66 groups, with maximum elapsed and thread times .072417 and .063209 ms. Preparation took at most .575857 s and resident memory reached 235,405,312 bytes. All 389 formula checks passed and 864 finite comparisons came within 1.420 standard errors. The check of the linked article reproduced these counts and financial results. Its peaks were 1.88275 ms elapsed, .094666 ms of thread time, .394218 s of preparation and 217,235,456 bytes of resident memory. The regenerated tables changed 27 computing rows, with no changes to financial results.

The independent calculation covered 486 plans under joint forecast errors, 7,290 scores, 41,606 histories and 86,208 cash components. The maximum discrepancy across 4,374 transform checks was below $1.349\cdot10^{-15}$. The dispatcher reproduced 5,649 orders and 5,985 decisions to abstain and refused 118,872 altered statements. For the ordinary and six separate errors at both caps, the [integer distributions](metrics.md#checking-hourly-payments-over-one-and-thirty-days) matched all 1,260 quantiles. Absolute errors were below $3.066\cdot10^{-13}$ for log loss and $2.786\cdot10^{-13}$ of capital for shortfall. The 26 distinct laws include one constant and one negative-mean law. Across 123 positive-mean cases relative errors were below $7.121\cdot10^{-17}$ for the loss exponent and $3.117\cdot10^{-13}$ for the drawdown root.

### H20 after checking reservations and transfers

The [disposal availability calculation](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#how-reliable-must-the-disposal-appointment-be) matched all 144 opening scores on 1,336 paid outcomes. There are 37 pieces across the 18 markets, modes and caps. Checking both ends of each piece gave 308 comparisons. The 19 interior crossings were checked at their rational values and a millionth on either side. The ordinary and six single-error panels retained all financial results. Nine resource rows now distinguish inactive markets. An independent calculation reproduced 1,575 active cells and checked 2,383 changes in volume frequency, price response, news and charges.

The joint replay agreed on [all 18,162 scores and 5,436 histories](metrics.md#verifying-participation-and-settlement), including 43,488 paid components and 1,151 inventory probabilities. Both caps matched all 1,260 day and month quantiles. Log loss errors were below $3.956\cdot10^{-13}$ and signed shortfall errors below $6.270\cdot10^{-14}$ of capital. Across 47 distinct laws, one constant and four strictly positive, the 119 finite-root comparisons gave relative errors below $9.767\cdot10^{-17}$ and $4.606\cdot10^{-13}$ on loss and drawdown exponents respectively.

**Two missed deadlines.** Both late calls correctly refused invalid reports. A late valid order would still require suppression at the sender.

* Mixed on Balanced transfers, input 711 at repetition seven, took 16.761417 ms elapsed and .118 ms of thread time. At source 1320 the report gave four due instead of zero. With five counted lots, two shares and debit 131,027 eighths, the corrected statement authorizes a passive two-share sale at 8193, net floor 8192.875, expiry 1375. This history occurs with probability $50625/131072$. Conditional on reaching it, the normal continuation earns 9.11640422 in expectation. Confirmed omission with continued service leaves gains $-19/4,29/4$ with equal probabilities, two shares through the news and no new child. A missing acknowledgement cannot justify that continuation.
* On Deep passive reach mixed with estimated adverse response halved, input 44 at repetition eight took 12.373375 ms elapsed and .053291 ms of thread time. At source 2040 the debit was Boolean true. It compares equal to the correct integer one in Python. Check the type before using the record as a key. The legitimate record for an opening miss without transfers has no child either. Only that valid record can support normal continuation.

Replaying each damaged input and its valid counterpart 16,384 times gave respective elapsed maxima of .076500 and .060208 ms in the first case and .034167 and .048250 ms in the second. The exact cause of the long elapsed times remains unresolved. The unchanged complete run passed 329,008 decisions in 66 groups, reaching .092959 ms elapsed and .106541 ms thread time, .469324 s preparation and 231,751,680 bytes of resident memory. All 612 formula tests passed and all 864 finite comparisons were within 1.574 standard errors. A final run after linking the comparisons reproduced those results and the same number of decisions. Its maxima were .067375 ms elapsed, .056500 ms thread time, .421853 s preparation and 225,624,064 bytes of resident memory.

## What happened at the missed deadlines in the expanded tier?

The first run over all twenty Hard entries reproduced the 180 Common rows. Fourteen entries passed their complete checks, including 6,431,232 timed calls in 924 groups, with a maximum of 6.85662 ms. Six stopped at the 10 ms elapsed limit after 1,671,376 calls across 126 groups. Each of the six had one late decision. The table identifies each one by zero-based input and repetition within its group. The last column gives the maximum elapsed time on a separate replay of that group. A successful replay leaves the original miss in the record. The enclosing thread times cannot establish why the calls ran late.

| Mode and illustrative market | Estimate | Input / repetition | Elapsed / thread ms | Calls in group | Replay max ms |
|---|---|---:|---:|---:|---:|
| H01 maker, Sparse invitations | Volatility ×.5 | 565 / 10 | 16.794500 / .101292 | 10,384 | .123167 |
| H06 maker, Wide funding | Ordinary | 8 / 1 | 11.388250 / .288375 | 27,488 | .050000 |
| H07 mixed, Patient spot customers | Reach slope ×1.5 | 863 / 9 | 15.891458 / .099916 | 15,136 | 4.800083 |
| H09 maker, Shallow retreat | Markout ×1.5 | 553 / 9 | 14.235292 / .054708 | 14,976 | 1.501291 |
| H13 maker, Wide concession | Ordinary | 850 / 4 | 21.975833 / .069250 | 17,792 | 1.152958 |
| H15 mixed, Early A sale | Ordinary | 441 / 12 | 15.419958 / .328792 | 14,240 | .593000 |

Each comparison below assumes a confirmed discard before sending anything at that release. Keep every prior debit. If a ticket might have gone out, reconciliation must cover it before applying any of these balances. The probabilities describe histories in the model. No distribution for processor delays is assumed.

**H01 has already served.** At second 300 the dealer is flat with equity $8091/16$ from 500 and mark 95. This relative history needs a two-lot short at the opening. A buy invitation, activity, two-lot reach, negative news and the subsequent sale invitation have probability $(1/2)(3/8)(25/64)(1/2)(1/2)=75/4096$ given that opening. The first purchase at 97 has met the obligation. The timely response offers two at 98 with net floor $775/8$ through second 420. Withhold it and [stop through the last appointment](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#10-limits-and-failure-modes). The window ends up $91/16$ without further risk.

For timely dispatch, enumerate both subsequent customer and news draws, updating the last order using the confirmed second position. From inception the conditional expected gain is $421117/65536$. A strict drawdown beyond nine has probability $1551/65536$ on statements and $8397/65536$ on payments and marks. For example, a sale of two at 98 puts equity at 511.375 before a five-tick rise and 501.375 after it. Payment drawdown is ten and statement drawdown only 4.3125. Withholding costs $48381/65536$ in expected gain and $23565/65536$ in score after the sixteen-unit charge for a statement breach. The paid account and both [calculator transitions](profile.py) agreed on the joint law of terminal inventory, gain and mark move.

**H06 declines the opening.** The first [Wide funding](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#4-policy) statement at second 12 has basis nine, no spot and no short. This basis has probability one half. Maker sends nothing. With all 32 subsequent outcomes flat there is no fee, funding transfer or replacement. The elapsed miss still fails the timing check.

**H07 would buy on both books.** At second 72 both marks are 8184 and holdings are $(0,2)$. A simultaneous fall of eight on both books require the initial positive directions and two negative news signs. The initial P1 order alone missed. Including the new positive directions gives probability $(1/4)(1/16)(13/32)(1/4)=13/8192$. Buy one P1 immediately at 8176 and post one B1 at 8177, both with fee .125 and expiry 102. Withholding leaves the endowed pair, with no restoration due. The initial ticket cost $1/8$ is already sunk.

With [the two-customer law](environment.md#customers-in-two-correlated-assets) let $I,J$ indicate the two hits with independent probabilities $15/16,11/16$ and $j_A,j_B$ be the next fair signs with correlation $5/8$. From this statement the timely trading increment through restoration is
$$
-\tfrac14+I(45/8+6j_A)+J(37/8+6j_B).
$$
This deducts both order costs and the actual replacement bills. Add $2(-2+6j_B)$ for the change in value of the original stock on either path. The marked means are $269/64$ timely and $-4$ stopped. The worst outcomes are $-18,-16$ respectively and both lose with probability one half. Timely restoration is needed with probability $251/256$. Average the news risk $36[I^2+(2+J)^2+5I(2+J)/4]$ to obtain $106209/256$ timely versus 144 stopped. The score advantage of acting is $525/64-(106209/256-144)/64=65055/16384$. The 3,584 timely and 3,572 modified visit histories agreed with the conditional change in all 1,227 pooled cells of holdings before restoration, final B displacement and trading gain.

**H09 loses a two-lot bid.** At second 2172 the [validated stream](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#forecast-before-acting) is $(2,1,0)$ with current cue zero. Summing its two possible fourth labels and multiplying by the half probability of the buy direction gives $37/16384$. The conditional probability of a bad second exit is $121/296$. The order joins at 8184, capped at 8184.125 including fees, through second 2202. The actual probabilities of zero, one and two lots are $(19268,3375,10125)/32768$. For fill $z$, bad-exit bit $y$ and independent fair news sign $k$, gain through both reductions is
$$
z(7+4k)-(1+3z)/8-8y\,{\bf1}_{z=2}.
$$
Summing the seven paid outcomes gives expected cash $35315209/9699328$ and score $32068459/9699328$ after the charge $z^2/4$. The shared stream calculation gave the same law. Omission earns zero and keeps the account flat. Retain the public label when validated even with no bid.

**H13 refuses an uncleared close.** The supplied report at 3672 has clearance false. [H13](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#5-algorithm) must reject it. The adjacent valid input differs only in clearance. It has a two-lot short, no earlier reduction, a debit of $35/32$ per lot and mark 8200. This valid path has probability $(1/4)(13/16)(7/8)/4=91/2048$. With clearance, buy two reduce-only at 8200 with cap 8200.125 through second 3715. A confirmed omission on that different input would leave marked gain $-19/16$ instead of the settled $-35/16$. Saving one unit in fees and submission leaves the two shorts outstanding. The recorded late decision itself denied permission.

**H15 loses the last authorized sale.** The [two purchased quantities](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#5-algorithm) are $(2,1)$, both first sales are zero, turnover is $(1,4)$ and one sale remains. The allowance, two order fills, turnover and signs give probability $(1/4)(3375/8192)^2(3/4)(1/4)=34171875/4294967296$. At second 1872 post one B at 8185 with net floor 8184.5 and expiry 1915. The ordinary last step then sells two A at 8187. Settled wallet gains are $(23/2,1/2)$.

If the B order never went out, the last statement at 2772 still has one permission and three shares. The callback rejects that history even with clearance. Freeze, preserve commitments and reconcile both accounts. The marked gain is 26 with both holdings still open. As a separate recovery test, grant authority to sell to both fallback buyers after confirming omission, at prices 8187 and 8177. This gives gains $(23/2,-15/2)$. The settled scores after the same $5/2$ news charge are $19/2$ timely and $3/2$ under that recovery. The two 64-outcome calculations differ only on this event, giving an unconditional difference of $34171875/536870912$ in both cash and score. The frozen account has no such settlement.

### Second run across the twenty Hard strategies

This run reproduced all 180 Common rows. The complete checks for fourteen strategies covered 5,847,712 calls in 924 groups, with a maximum of 8.80004 ms. Five stopped at the 10 ms limit after 1,567,024 calls across 110 groups. One call ran late in each of H03, H07, H12, H14 and H17. The remaining 1,078,656 calls in 66 H09 groups cannot certify that strategy because the calculator source changed during verification. The following analyses distinguish those results from the separate individual checks. Each replay preserves the original deadline and covers the entire affected group.

### When is the last queue report too late?

In the second run across all twenty Hard entries, **H03 taker on Busy second queue**, with estimated reach slope multiplied by 1.5, missed the 10 ms limit. At zero-based input 289, repetition 15, the elapsed time was 15.625458 ms and the enclosing thread used .037417 ms. The 7,360-call group had median .0075 ms and maximum thread time .188166 ms. Replaying the unchanged group gave a maximum elapsed time of .088958 ms. This does not identify the cause of the delay.

The late call refused an expired report. The source was 192 s. Delivery at 204 permits departure at 204 with lag zero or at 210 with lag six. The input gave 210.001 with lag zero. In the five tests numbered 285–289, only the two valid departures authorize an A1 sale of one at 100 with net floor $799/8$ and expiry 228. The pending, stopped and late cases all withhold. A valid order executes at 216 or 222. The late input itself costs no ticket.

**What a missed valid sale would leave.** The customer delivered two at 94. One was sold on A1 before the deadline. The revised mark is 101, holdings are $(3,2)$ and the assignment already fell one lot short. In the [appointment law](environment.md#illustrative-split-markets) the positive nomination, intake and relevant news have joint probability $3/16$. A first A1 sale with A2 missing, followed by an unsuccessful A1 attempt, has conditional probability $(1/2)(3/4)(1/2)$. Missing both first orders and then selling only on A1 has conditional probability $(1/2)(3/4)(1/2)(3/4)$. Thus the two histories have masses $9/256$ and $27/1024$. At each lag 18 of 328 physical histories gave this report, with total mass $63/1024$.

The four accepted A1 orders and four executed lots cost one in all. Net A1 cash is $200-188-1=11$. The one or two unsuccessful A2 tickets cost .25 or .50. A confirmed discard of the valid restoration would remove the proceeds of 100 and save .25 in charges. A1 cash would change by $-88.75$, leaving one additional share marked at 101. The resulting increase of 1.25 in marked gain comes with a failure to restore stock. Freeze the service until the executed quantities and balances reconcile.

The individual check after [restricting the live queue states](#which-of-the-two-queues-can-have-a-live-order) passed 375,712 decisions in 66 groups. The maxima were .172542 ms elapsed, .12975 ms on the thread, .681447 s preparation and 211,664,896 bytes of resident memory. The 33 baseline profiles, three Common headlines and 54 changed forecasts reproduced. All 281 formula checks passed. All 864 finite comparisons were within 2.295 standard errors.

### What did the late two-customer decision cost?

In the second tier run, **H07 maker on Reliable immediate depth**, using half the actual news amplitude, took 20.416125 ms elapsed and .095708 ms on the calling thread at input 487, repetition 5. Replaying the 16,080 decisions gave an elapsed maximum of .078375 ms. The earlier miss stands. At second 72 the dealer would post one P1 sale at 8202 with net floor 8201.875 and one B1 purchase at 8165 with cap 8165.125. Both expire at 102.

Start at par with 131,072 at each account including the two B shares. Both pairs of customer directions are $(-1,+1)$. On the first release the P1 sale misses and the B1 purchase fills at 8177. Both news signs are negative. The probability of this statement, including the second directions, is $(1/4)(1/4)(1/2)(15/32)(1/4)=15/4096$. The delivered marks are $(8184,8180)$ and holdings are $(0,3)$. The two wallets now have 131,071.875 and 106,510.75 in cash.

**Confirmed sends.** Let $u,w$ indicate that the second P1 and B1 orders actually went out. Let $I,J$ indicate fills with independent probabilities $3u/4,w/2$. Write $j_A,j_B$ for the second news signs, with mass $(1+7j_Aj_B/8)/4$ per pair. Ending marks relative to par are $X_A=-6+10j_A$ and $X_B=-14+10j_B$. Under a [stop through the next reset](metrics.md#what-if-both-dispatches-stop-at-one-appointment), holdings remain $(-I,3+J)$. The first B purchase earns 15 at par, less two tickets and one fee. The second orders would gain 10 and 27 per fill at par, before fees. Hence
$$
G_{\rm stop}=(117-u-w+79I+215J)/8,\qquad
W_{\rm end}-W_0=G_{\rm stop}-I X_A+(3+J)X_B .
$$
If the two orders and the later restoration are timely, include the sale of $1+J$ shares and the purchase of $I$ contracts at the new marks. Pay $(2+J+2I)/8$ in closing fees and tickets. Through reset and at the preceding endpoint this gives
$$
G_{\rm timely}=G_{\rm stop}-I X_A+(1+J)X_B-(2+J+2I)/8
= (1+125I+102J)/8+10[-I j_A+(1+J)j_B],\quad
W_{\rm end}-W_0=G_{\rm timely}+2X_B .
$$

| Orders sent at 72 s | Later restoration | Mean at endpoint | Mean through reset | Loss through reset | Expected second news variance |
|---|---|---:|---:|---:|---:|
| Neither | Stopped | $-219/8$ | $117/8$ | 0 | 900 |
| P1 only | Stopped | $-499/32$ | $701/32$ | 0 | $2325/4$ |
| B1 only | Stopped | $-337/16$ | $447/16$ | 0 | 1250 |
| Both | Stopped | $-297/32$ | $1127/32$ | 0 | $6925/8$ |
| Neither | Separately cleared | $-221/8$ | $3/8$ | $1/2$ | 900 |
| Both | Timely | $-313/32$ | $583/32$ | $19/128$ | $6925/8$ |

Average $100[I+(3+J)^2-7I(3+J)/4]$ for the last column, using the full physical amplitude. The separate clearance row sells one B share at the closing mark and pays .25 after the omission. Comparing 4,096 timely and 4,084 separately cleared histories in the calculator reproduced the exact change in all 14 affected cells of directions, holdings, closing B displacement and cash. With both tickets suppressed, the actual stop leaves three B shares even though no reset outcome loses money. For every stopped row at least one excess B share remains. A higher reset gain under an interruption cannot qualify that account for renewal.

### When does the last H07 release need both orders?

Two later maker calls on Reliable immediate depth had the same A mark at 132 s. The first required two restorations. In the second the positions were already correct. The [two-book policy](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#5-algorithm) needs confirmed holdings as well as the clock and prices.

**Markout estimate ×1.5.** Input 711 at repetition 5 took 16.891667 ms elapsed and .052042 ms on the thread. The 15,152-call replay peaked at .069875 ms. Marks $(8208,8216)$ require both direction pairs to be $(+1,-1)$ and all four news signs positive. To reach holdings $(1,1)$, each book must fill on exactly one of the two dates. Both dates display the nearer passive orders for every relevant first fill. For specified fill dates $i,j\in\{0,1\}$ on P1 and B1 the mass is
$$
(1/4)^2(15/32)^2(3/4)(1/4)(1/2)^2=675/1048576.
$$
Sum over four equally likely date pairs to get $675/262144$. The [calculator](profile.py) retains the final B move and the trading gain. Conditioning only on the customer directions, final holdings and B move would give $3/1024$ across sixteen paths. Both A signs must also be positive, a conditional factor $(15/16)^2$. Direct settlement agreed on all ten distinct cells of trading gain and first holdings across those paths.

The P1 purchase cost $8174+8i$. The B1 sale earned $8207+12j$. Post a reduce-only sale at 8208 with floor 8207.875 and buy at 8216 with cap 8216.125. Both are due to fill at 156 and expire at 162. Six submissions and four filled lots cost $10/8$. From par the timely gain through reset is
$$
G=8208-(8174+8i)+(8207+12j)-8216-10/8=95/4-8i+12j.
$$
Before reset add 48 for the two B shares. Every unsent restoration saves .25 at that mark. An unclosed long P1 loses 16 at reset. A missing B share avoids a loss of 24.

| Confirmed closing sends | Holdings after fills | Change from timely gain through reset | Conditional mean through reset |
|---|---|---:|---:|
| Both | $(0,2)$ | 0 | 25.75 |
| B1 only | $(1,2)$ | $-63/4$ | 10 |
| P1 only | $(0,1)$ | $97/4$ | 50 |
| Neither | $(1,1)$ | $17/2$ | 34.25 |

A late calculation withholds both. The single-send cases apply only with proof of a partial dispatch. No row with missing stock or an open contract permits renewal. A missing acknowledgment cannot establish a saved ticket charge.

**Ordinary estimates.** Input 1618 at repetition 7 took 16.719375 ms elapsed and .060792 ms on the thread. The 45,008-call replay peaked at 2.659458 ms. At $(8208,8192)$ with holdings $(0,2)$ neither book needs restoration. The two A directions and signs are positive. The B directions cancel and the B signs cancel. Fix the order of the two B directions. The mass of the directions and news together is $(1/4)^2\cdot 2(15/32)(1/32)=15/8192$. Only three allocation cases survive.

| B directions | Both code pairs in order | Required fills | Conditional allocation mass | Gain at par |
|---|---|---|---:|---:|
| Sell, buy | $(1,1),(1,2)$ | None | $(1/4)(1/2)(1/4)(79/128)$ | $-4/8$ |
| Sell, buy | $(1,1),(1,1)$ | Both B orders only | $(1/4)^2(1/2)^2$ | 17.25 or 37.25 |
| Buy, sell | $(2,0),(1,1)$ | None | $(109/256)(1/4)(1/2)$ | $-3/8$ |

In the middle row the B sale at 8207 and repurchase at 8189 or 8169 incur six charges of $1/8$. The combined report mass is $5415/33554432$. A late empty response forfeits no sale or purchase here. Reconcile the earlier tickets before reauthorizing the accounts.

### Which opening did the depth predictor lose?

The second tier run could not certify H09 because the [queue count correction](#which-of-the-two-queues-can-have-a-live-order) changed the shared calculator during that check. Exclude that run. The next individual check recorded a **maker on Noisy disposal** at half the true news amplitude taking 18.442334 ms elapsed and .073417 ms on its thread. Replaying the 14,976 calls took at most .355417 ms per decision. Input 312 at repetition 10 was a genuine opening.

At second 1452 the [delayed predictor](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#forecast-before-acting) has history $(0,3)$, cue one and a sell invitation. Eight four-record words match these observations. Their combined mass is $1/32$ before the direction and $1/64$ including it. The bad-exit probability is $91/128$. Post one lot at 8199, with fee-inclusive floor 8198.875 and expiry 1482. The fill probability is $(3/4)(9/16)(225/256)=6075/16384$. A fill at 1470 requires a reduce-only purchase at 1530 at the new mark, either 8199 or 8189. The order expires at 1542. The bad-exit label affects the cost of a second lot only.

The opening alone costs $1/8$. A round trip costs two tickets and two executions, $1/2$ in total. The three gains $-1/8,-1/2,19/2$ have masses $(20618,6075,6075)/32768$. The mean is $208391/131072$. Subtracting $25/64$ per executed opening gives expected score $1515253/1048576$ at the physical inputs. A confirmed discard earns zero, requires no purchase and leaves the dealer flat. Still validate the public record at second 1920.

**What if later orders are cleared?** Keep the public observations and grant authority to continue after confirming nothing was sent. At the next opportunity in this stream the four probabilities, in order of the present label and next cue, are $7771/18944,121/296,17221/46592,79/104$. Each still selects the same one-lot ticket. For these eight words, the loss probability on the two remaining invitations in this stream rises from $(26693/32768)^2$ to $26693/32768$. One gain of $19/2$ covers either possible loss. The public observations still enter the scoring obligation.

Suppress just this signed opening whenever it occurs. Combining the altered stream with the independent second one reduces hourly mean by $208391/8388608$, from 6.57892679 to 6.55408465. Variance falls from 87.07383949 to 86.89535137, yet the probability of a strictly negative hour rises from .45133203 to .45287948. Repricing the eight words separately matched all 156 changed cells of cash and final news sign in the [shared calculation](profile.py). This experiment specifies which order fails. It does not estimate how often a processor misses its deadline.

**Check the inputs before using a stored plan.** In Python, the Boolean true and the numbers one and 1.0 can identify the same cache key. Previously, a limit of true failed on an empty cache but could authorize this order after a one-lot plan had been computed. An estimate of true could also match a one-tick estimate. Enforce the declared integer limit and the numerical forecast types before consulting the cache or comparing with an already bound plan. Testing both sizes, all three markets and modes, and all 27 combinations of estimates preserved the decisions on 392,688 calls, including 338,304 with orders. All 2,430 invalid size reports and 324 Boolean estimates that previously authorized a ticket now withhold it.

### Can a cached H09 forecast authorize the wrong quantity?

Yes. On Shallow retreat, consider a taker who sees history $(1,0)$ and cue zero at 1452. The two public records encode the cue and result as $2b+y$. The [forecast update](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#forecast-before-acting) gives $\rho=121/296$. The mass of this report including a buy direction is $37/4096$. The immediate order buys at 8186 with a fee-inclusive ceiling of 8186.125 and expiry 1482. Both sizes beat withdrawal near the following boundary.

With selection forecast one and the ordinary slope, the per-lot margin before the fixed opening cost is $6-1-2/8-1/8-1=29/8$. The second lot executes with probability $(45/64)(3/4)$. On that event the innovation charge increases by $3\hat v^2/64$. Thus two lots beat one precisely when
$$
\frac{29}{8}-8\frac{121}{296}-\frac{3\hat v^2}{64}>0,
\qquad \hat v^2<\frac{280}{37}.
$$
Equality selects one. The published decimal of the binary32 report is 2.7509212. Converting to binary64 first gives a decimal of 2.7509212493896484. Squaring the two decimal reports puts them on opposite sides of this boundary. The numbers compare equal as binary inputs. Looking up the unconverted tuple previously let the first plan supply the second order. Normalize each report according to the feed convention **before** looking up or comparing any plan. The corrected orders in short, widened, short order have sizes two, one, two. A feed that widens before publication has already changed the input.

**What does the extra lot earn?** Under physical volatility four the conditional difference in cash is $(45/64)(3/4)(29/8-8\rho)=14175/75776$. Deducting $(45/64)(3/4)(3\cdot16/64)$ changes this to a score difference of $-15795/75776$. The two forecasts disagree on six funded reports. Each has the same retreat probability.

| Completed history length | History and next cue | Total probability per stream, either direction |
|---|---|---:|
| Two | $(1,0),0$ and $(3,2),1$ | $37/1024$ |
| Three | $(0,3,2),1$, $(1,3,2),1$, $(2,1,0),0$ and $(3,1,0),0$ | $37/2048$ |

None of the four longer histories starts with either shorter one. A stream therefore changes once with probability $111/2048$ and otherwise never. Two independent streams give probability $1-(1937/2048)^2=442335/4194304$ of a change and expected count $111/1024$. Multiply the conditional differences by that count. Using the shorter report throughout adds $42525/2097152$ to hourly cash and subtracts $47385/2097152$ from the physical score. For loss, price each of the 256 complete words in a stream under each policy, retain the joint payments on its two funded dates and convolve the two streams. The [shared hourly law](profile.py) gives an increase of $142498177054357882725/37778931862957161709568$, about .00377190, in strict loss probability.

**Authority to reduce.** Checking all 27 forecast triples, both caps, three markets and three modes gave identical choices on 77,760 ordinary signals before and after the change. The revised plan computes its own lines. A caller cannot submit an alternative score table. A separate test constructed 62,208 disposal views with both mark signs, directions, labels, appointments and all positions allowed by the phase cap. The 31,104 flat views sent nothing. Of the rest, 26,272 fit a selected opening size on that date and 4,832 exceeded the largest such size while remaining within the signed service limit. Each positive holding led to just one reduce-only lot. The latter reports test emergency handling after independent reconciliation. They carry no mass in the priced model.

### Can a frequently losing last bid reduce the chance of a losing hour?

For Noisy disposal maker, halving the markout estimate produced two late responses in an individual check of the revised dispatcher. Both callbacks were at 2532 for a purchase, with par 8192 and no unresolved orders. Times below are in milliseconds. The probabilities include direction.

| Input, repetition | History, cue | Probability | Retreat probability | Elapsed | Thread |
|---|---|---:|---:|---:|---:|
| 411, 1 | $(1,1,3),0$ | $91/16384$ | $289/416$ | 19.248833 | .160667 |
| 491, 7 | $(1,3,2),1$ | $37/16384$ | $121/296$ | 20.748291 | .068125 |

The 14,976 calls in the affected group subsequently took at most .069125 ms each. Both original decisions exceeded the 10 ms elapsed limit. The full H09 retry covered 1,078,656 timed decisions with a maximum below 7.829 ms, 297 formula comparisons and 864 simulation comparisons. The probabilities describe invitations. These checks do not measure the frequency of late responses.

Both calls should post one at 8185, cap 8185.125, expiring at 2562. On a fill at 2550, sell the lot at the new mark of 8185 or 8195 at 2610. No second exit is due. The [one-lot payment law](#which-opening-did-the-depth-predictor-lose) has gains $-1/8,-1/2,19/2$ with weights $(20618,6075,6075)/32768$. Its strict loss probability is $26693/32768$. Expected cash is $208391/131072$. The expected physical risk charge is $(6075/16384)(25/64)$, leaving a score of $1515253/1048576$. A confirmed omission has zero cash, charge and ticket loss. The public label is still due at 3000. If transmission is uncertain, keep the possible fill reserved until the private journal establishes whether a sale is required.

**Conditional hour.** Condition on either public report before using private cash information. Let $B$ be accumulated gain on dates five through seven. The earlier funded date of this stream, date six, also selected a one-lot far post in both histories. Its different reported labels cannot alter that payment. Convolve this one-lot law with the other stream's joint two-date law. Of the 38 possible balances, the smallest nonnegative one is $15/4$. Neither loss on the final bid can move such an hour below zero. A gain of $19/2$ instead eliminates a loss with probability
$$
\frac{6075}{32768}\Pr(-19/2\le B<0)
=\frac{6075}{32768}\frac{157666678039612057081}{2^{68}}.
$$
With the bid, mean hourly cash is 6.46925771 and loss probability .44630083. With confirmed omission they are 4.87936055 and .54533762. Given a known balance, replace the interval probability by its indicator. A separate enumeration of the account entries matched all 107 unconditional hourly cash masses under this forecast.

### Does missing a mixed opening reduce the probability of a loss?

The loss probability rose in all three [H09](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#5-algorithm) cases. Each call used cue zero and a reconciled flat account. The last used a 50% overestimate of markout. The first two used the physical inputs. Each separate replay covered the whole timing group. All times are milliseconds.

| Market | Input, repetition | Elapsed | Thread | Replay calls | Replay maximum |
|---|---|---:|---:|---:|---:|
| Noisy disposal | 1251, 0 | 12.847375 | .051459 | 45,056 | .098584 |
| Shallow retreat | 344, 0 | 10.841250 | .079875 | 45,056 | .095208 |
| Costly second lot | 381, 3 | 15.746125 | .099875 | 14,976 | .398583 |

For each stream keep the complete words beginning with the specified history and having next digit zero or one. Divide the mass of words with next digit one by their total to get the bad-exit probability. Halve the total for the specified direction. These are model frequencies of the invitations. A late callback does not imply that any order reached the book.

* **Noisy disposal, history $(0,3,1)$.** Two words give signed mass $175/65536$ and bad-exit probability $127/200$. At 2532 buy one immediately at 8187, cap 8187.125, through 2562. Contact has probability $(3/4)(15/16)=45/64$. If filled, sell at 8185 or 8195 through 2622. The no-fill gain and two completed gains are $-1/8,-5/2,15/2$, with masses $(38,45,45)/128$. Mean cash is $881/512$.
* **Shallow retreat, history $(1,0)$.** Eight words give signed mass $37/4096$ and bad-exit probability $121/296$. At 1452 post two for sale at 8200, net floor 8199.875, through 1482. Repurchase the first executed lot at $8193-4k$ through 1542, then the second eight ticks higher if the bad-exit bit is one, at the same price otherwise, through 1602. This reverses the direction of the [earlier two-lot invitation](#what-happened-at-the-missed-deadlines-in-the-expanded-tier) with the same fill probabilities and cash law. Conditional mean cash is $35315209/9699328$. The next paid opportunity in this stream can select an immediate one- or two-lot order or a two-lot post. Its mean conditional on this history and cue is $71062913/19398656$, including the next observations.
* **Costly second lot, history $(1,1,0)$.** Two words give signed mass $175/65536$ and bad-exit probability $373/800$. At 2172 post one bid at 8182, cap 8182.125, through 2202. Contact has probability $(3/4)(10/16)(225/256)=3375/8192$. Sell a filled lot at 8187 or 8191 through 2262. The gains $-1/8,9/2,17/2$ have masses $(9634,3375,3375)/16384$. Mean cash is $170683/65536$. Deduct $4/64$ per fill for risk to obtain $337991/131072$. Using the forecast instead of the actual response subtracts a further $1.5(3375/8192)$ from this score.

**Confirmed omission, then authorized continuation.** Set the missed opening and its reductions to zero. Preserve the public labels due at 3000, 1920 and 2640 respectively, even on an empty execution record. For each eligible word, split its mass equally between the affected direction and the other one. Keep the other invitation in that stream, including its dependence on the observed label. Convolve with the independent stream. In each row the reduction in hourly mean equals the signed mass times the conditional mean cash above.

| Market | Mean cash, timely → omitted | Strict loss probability, timely → omitted | Changed cash values | Changed pairs of cash and final news sign |
|---|---:|---:|---:|---:|
| Noisy disposal | 6.95808623 → 6.95349146 | .19932073 → .19958585 | 170 | 327 |
| Shallow retreat | 14.51356763 → 14.48067777 | .07186189 → .07210139 | 305 | 566 |
| Costly second lot | 11.42138639 → 11.41443185 | .14139631 → .14163209 | 84 | 147 |

Directly repricing just the affected words reproduced every changed mass from the [shared stream calculation](profile.py). A suppressed final order still leaves the final news draw in the mark. A delayed acknowledgment alone cannot support this flat-account calculation.

### Can a smaller authorized order change the preferred mode?

Yes. On [H09 Costly second lot](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#6-modes) the two-lot mandate favours taker on Sharpe. At a one-lot cap mixed leads over the same range of customer activity. Both limits describe maximum authorization. A two-lot mandate may choose to trade one or abstain.

**Where the ranking reverses.** Set the cap to one before the hourly solve, at ordinary estimates. A second disposal never occurs, so the shortfall forecast has zero coefficient in the ticket comparison. Keep scoring the observations. Write $p=bx$ for contact and $g'$ for the gain on a hit after the adverse response, both fills' fees and the exit submission, before the opening submission and the fair signed innovation. The [ticket lines](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#price-the-whole-ticket) maximize $b(g'-4/64)$ over permitted codes after comparing to silence. For code $i$ the contact factor is $7/8$ immediately, $5/8$ on the near post and $(5/8)(225/256)$ on the far post. Use $g'=8+i-3-3/8-\mathbf1_{\rm taker}$. The selected lines all pay more than the opening bill even at $x=5/8$.

| Mode | Opening | $b$ | $g'$ | Sharpe per square-root second at $x=3/4$, cap one | Cap two |
|---|---|---:|---:|---:|---:|
| Maker | Far post | $1125/2048$ | $53/8$ | .02477302 | .02054263 |
| Taker | Immediate | $7/8$ | $29/8$ | .03177857 | .02740969 |
| Mixed | Immediate | $7/8$ | $37/8$ | .03553895 | .02431536 |

There are four independent paid windows at cap one because neither the selected code nor its payment depends on the labels. An opening costs $1/8$. A contact adds $g'\pm2$ with equal probabilities. Hourly cash has
$$
m=4(pg'-1/8),\qquad V=4p[4+(1-p)g'^2].
$$
The variance includes both conditional news and uncertainty about contact. The [shared calculator](profile.py) gave these moments at $x=5/8,3/4,7/8$ in all three roles. For mixed against rival $j$, expand $(m_{\rm mixed}^2 V_j-m_j^2 V_{\rm mixed})/x$ in the [four cubic weights](metrics.md#which-forecasted-exit-cost-justifies-immediacy) on this interval. The smallest coefficient is $75622449/131072$ against taker and $429826810800495/137438953472$ against maker. Both are positive. With one lot the mixed dealer can buy immediately and sell passively without depending on the second price. At two lots the optimizing mixed tickets accept substantially more of that risk.

### How many two-lot hours can the reserve cover?

Consider a fixed calendar of $N$ hours, with one market, mode and forecast and no outside credit. Choose the cap of every hour before seeing any cues. Switch plans at an hour boundary only after confirming a flat position and reconciling the public records. Never replace an unapproved two-lot order with a single. This test measures a funding alternative to the constant-cap profiles.

For cap $i=1,2$, write $H_i$ for the [highest opening balance requirement](metrics.md#when-can-the-disposal-account-stop) and $D_i$ for the largest loss in one hour. Putting hour $i$ before $j$ requires $\max(H_i,D_i+H_j)$. If $H_i-D_i\ge H_j-D_j$, both terms are at most $D_j+H_i$ since $D_j\ge0$. Either order leaves the same worst total loss for the rest of the calendar. Swapping inverted adjacent hours proves that decreasing $H-D$ minimizes required cash at any fixed counts.

Across the 63 mode, market and forecast combinations the larger cap always has weakly higher $H-D$ and $D$. Put the $k$ two-lot hours first. Omit a term for an empty block. The smallest sufficient balance is
$$
B_N(k)=\max\{H_2+(k-1)D_2,\ kD_2+H_1+(N-k-1)D_1\}.
$$
A sequence of worst losses followed by the corresponding worst reservation attains each included requirement. The balance is nondecreasing in $k$ since $D_2\ge D_1$ and $H_2-D_2\ge H_1-D_1$. Round up to the next eighth after taking the maximum. At an opening balance of 4096 the ordinary estimates give these limits.

| Market | Mode | $H_1$ | $D_1$ | Most two-lot hours in 24 | Most in 720 | Unrounded 720-hour requirement at maximum |
|---|---|---:|---:|---:|---:|---:|
| Shallow retreat | Maker | 1637.15 | .5 | 24 | 71 | 4086.925 |
| | Taker | 1640.275 | 2 | 24 | 42 | 4087.425 |
| | Mixed | 1639.15 | .5 | 24 | 30 | 4095.425 |
| Noisy disposal | Maker | 1641.675 | 2 | 24 | 26 | 4084.225 |
| | Taker | 1652.675 | 14 | 24 | Infeasible | — |
| | Mixed | 1649.675 | 10 | 23 | Infeasible | — |
| Costly second lot | Maker | 1635.15 | .5 | 24 | 42 | 4083.425 |
| | Taker | 1637.15 | .5 | 24 | 37 | 4076.425 |
| | Mixed | 1637.15 | .5 | 24 | 42 | 4083.425 |

For Noisy disposal mixed, the first 23 hours at cap two and last at cap one need 4064.475 before rounding. Putting the one-lot hour first needs $10+3299.975+22(34.75)=4074.475$. All two-lot hours need 4099.225. The first calendar earns 166.918796 in model expectation. For 720 hours, even cap one throughout requires $1649.675+719(10)=8839.675$.

**Which count to choose?** Expected cash, operating score and variance each add over the $k$ hours at cap two and the $N-k$ hours at cap one. The policy renews independently when fully funded. For positive total mean $M$ and variance $V$, the second derivative of $M^2/V$ with respect to $k$ is $2(M'V-MV')^2/V^3$. The maximum on the feasible integers is attained at an endpoint. At both horizons a lower authorization throughout maximizes Sharpe whenever service is feasible. For 24 hours one lot throughout wins strictly in 48 comparisons and ties in 15. For 720 hours the counts are 46 and six, with eleven infeasible even at cap one. This compares **calendars**. The ticket objective within each hour continues to price exposure conditional on actual fills.

The larger cap raises the ordinary operating score in eight cases and ties in Noisy disposal taker. A mistaken forecast can reverse that comparison. In Noisy disposal maker, halving either volatility or markout raises expected cash by .219338 per hour when the cap increases but lowers the physical score by .074487. In Costly second lot taker, halving markout lowers cash by .244902 and score by .360134. These were the only three declines in score.

For each of the 126 policies the stream calculation and the full hourly law agreed on the mean, variance and worst loss, covering 21,058 weighted hourly outcomes. Interleaving all supported paid ticket and label sequences matched the two-stream reservation formula. All 128 seven-hour schedules for each of the 63 comparisons confirmed the ordering bound. Checking every feasible count for 24 and 720 hours gave the same endpoints as the convexity test.

**Time-ordered check.** For each feasible ordinary row and horizon, take the largest feasible $k$ and use the [periodic kernel](profile.py) with $k$ complete hours at cap two followed by $N-k$ at cap one, dropping any empty run. Use a fixed flat start before the first score and one traversal of that calendar. The means and variances agreed with the sums above to relative tolerance $10^{-9}$. For each tilt, the log transform also agreed within $10^{-9}$ with the sum of the individual stream log transforms, counting both independent streams every hour.

Independently sample the integer stream gains in eighths by drawing a uniform integer below the common denominator and locating it among the cumulative masses. Keep the two dates of a stream together. Use 32,768 paths per calendar and seed $9052010+4r+2j$ for zero-based table row $r$ and $j=0,1$ for 24 and 720 hours respectively. Compare the mean and transforms at $\pm1,\pm2,\pm3,\pm4$ divided by 1024 for a day or 4096 for a month. All 144 comparisons on 524,288 paths passed on the first trial. The largest discrepancy was below 2.087 standard errors. A transform of the total cannot detect a reversal of these independent hours. The earlier reservation checks test their order.

### Did the last H12 release require a trade?

Both checks concern the 132 s release at opposite depth three, pressure $+1$ and no early ticket. The [queue law](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#5-algorithm) has the same physical reach under the altered estimates. Let $r$ be reach, $\phi$ the chance of refill and $x=r/2,\ y=(1-r)/2$. After the first request four more events are possible. For either reported history multiply the conditional probability below by $(1/2)(1/2)(7/8)(1/4)(1/2)=7/256$ for direction, depth, activity, pressure and news.

**Fast refill maker, volatility ×1.5.** The second tier run recorded 15.839417 ms elapsed and .022250 ms of thread time at input 743, repetition 5. This report lacks the touch and must be refused. Replaying all 13,056 calls gave a maximum of .078541 ms. The corresponding complete input 736 has bid 8194 and ask 8196 with two shares each. The dealer has bought two at 8190 behind one earlier share. The first request removed one opposite lot. For both purchases to execute and the relative offset to be zero requires
$$
x^3[\phi+3(\phi/2+y)].
$$
Three consecutive removals on the dealer's side require refill. Otherwise one of the first three events is different and the fourth removes the last dealer lot. An opposite event, of total probability $1/2$, still requires refill. A new lot on the dealer's side joins behind, preventing depletion. At $r=25/64,\phi=3/4$ the three possible fill pairs $(40,45),(40,50),(45,50)$ give total signed mass $39046875/68719476736$.

**Opposite depth taker, markout ×1.5.** The individual check recorded 10.875666 ms elapsed and .091084 ms on the thread at input 128, repetition 15. Replaying the 5,376 calls gave a maximum of .065708 ms. Here the dealer sold one at 8193 at second 24. After the first request both queues have depth one. The required offset of $-1$ needs the dealer's side to deplete first without refill. By symmetry its probability is
$$
\frac{1-\phi}{2}\left[1-(1-r)^4-\frac{17}{8}r(1-r)^3-\frac58 r^2(1-r)^2\right].
$$
Subtract survival of both queues. With one removal after $j=0,1,2,3$ additions the removed side must already have received an addition, giving total coefficient $\sum_j(1-2^{-j})=17/8$. With two removals only two orders of events survive. Two additions followed by two removals survive with conditional probability $(1/2)(1/4)+(1/2)(1/2)=3/8$ according as the additions share a side or split. Alternation starting with addition gives $1/4$. More removals cannot leave two nonempty lines. At $r=49/64,\phi=3/4$ the signed mass is $224525399/68719476736$.

**Settlement on the two complete reports.** Both orders expire at 175. The maker sells two at 8195 with floor 8194.875. The taker buys one at 8192 with cap 8192.125. Begin with 24,576 cash and two shares at 8192. Charge $1/8$ per submitted ticket and per executed share. For a confirmed discard subtract neither the missing order's fee nor its submission cost.

| Complete report | Timely terminal cash | Cash and stock on discard | Marked gain, timely / discarded | Gain after reset, timely / discarded |
|---|---:|---|---:|---:|
| Fast refill, mark 8195 | 24585.25 | 8195.625 and four shares | 15.25 / 15.625 | 9.25 / 3.625 |
| Opposite depth, mark 8191 | 24576.50 | 32768.75 and one share | −1.50 / −.25 | .50 / .75 |

In both cases the signed payments agree across the ordinary and changed forecasts. Enumerating 256 continuation strings per market with explicit order lists matched the fill dates and offsets. The [calculator](profile.py) gave the same factors on both sides of the original inputs and at refill zero and one. Neither discarded close permits renewal. A missing touch alone gives no authority to substitute the complete report.

### Could the fee wallet renew after either delayed response?

Neither H14 mixed response authorized an order. Compare each with a separate, consistent input to identify the risk of withholding a valid ticket. The [fee wallet](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#5-algorithm) begins with 65,528 cash, two D worth four each and no A shares. Both consistent reports include an interim D price of five and no conversion. Each posted restoration trades at the mark. A missed submission saves $1/8$, while a spent D stays spent.

**Balanced fees, volatility ×.5.** Input 176, repetition zero, took 11.095375 ms elapsed and .071250 ms on the thread. It reports three first fills on a maximum order of two. The 6,560-call replay peaked at .055417 ms. On input 170 the first offer received nothing, the second bought two shares at 8183 for two D in fees, and the stock mark fell to 8188. The probability is $(3/8)(3/4)(5/8)(1/2)=45/512$. At the ordinary estimates the first miss probability becomes $39/64$, giving $585/4096$ for this report.

At 1872 sell two at 8188 through 1915. After settlement restore two D at four. Two customer bids and two restoration messages give final gain $2(8188-8183)-8-4/8=1.50$. If the valid sale is confirmed unsent, withhold the later D purchase as well. The account holds $65528-2(8183)-2/8=49161.75$ cash, two shares and zero D. Gain is 1.75 at the delivered mark and 9.75 if the stock is carried to par.

**Costly second fee, markout ×.5.** Input 409, repetition zero, took 19.764917 ms elapsed and .066708 ms on the thread. A mark of 8192 is impossible after a three-tick decline and a two-tick innovation of either sign. The 6,560-call replay peaked at .077292 ms. Input 400 gives 8191. Both customer bids filled two lots. The probability is $(105/128)(1/2)(23625/32768)(1/2)=2480625/16777216$. The first bid paid 8177 plus five in cash per lot. The second paid 8181 and one D per lot. After selling four at 8191 the cash account holds
$$
65528-2(8177+5)-2(8181)+4(8191)-3/8=65565.625.
$$
At 2472 replace two D at four through 2515. This costs 8.125 in cash and restores eight in marked assets. Gain is 29.50. A confirmed discard leaves 29.625 and zero D. At ordinary estimates the first bid instead pays 8176 and its fill probability is $23625/32768$. The same report has mass $558140625/4294967296$ and timely gain 31.50.

The [wallet calculator](profile.py) agreed with a separate charge-by-charge calculation on all 64 histories for these two policies and their ordinary counterparts. Withhold just the D replacement on complete stock settlement and marked gain increases by a ticket cost exactly when a D order was due. Withhold both restorations and add a further ticket cost only if there was stock. Revalue the actual remaining shares at reset. Neither hypothetical discard of a valid order permits renewal without restoring both wallets.

### Why did H17 need a close absent from its ordinary timing group?

The mixed [Reliable contact](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#4-policy) callback with half the physical $\kappa$ took 12.233750 ms elapsed and .076334 ms on the thread. Input 1058 at repetition 7 was one of 24 added to the ordinary 1,044 because of a change in policy. The 17,088-call replay peaked at .054 ms.

**Which customer price changed?** Start at eight contracts and buy one at 8185 at second 654. Creation raises the count to nine. The next client also wants to sell. After the first purchase the dealer has $32821/8$ and can meet the initial requirement $2(8192)/5$ even after reserving $.25+.125$ for another order. There will already be a closing message with one contract. For a second bid at discount $13+j$, the incremental score on a fill is
$$
13+j-2/8-1-(2^2-1)2^2/32=91/8+j.
$$
The terms after the bid discount cover both execution fees, the expected adverse revision and the increase in inventory cost. Multiply by contact probability and subtract .25 for the bid. The near post beats the immediate order since $(15/16)(99/8)>91/8$. The far post wins exactly above reach $99/107$. Physical reach $225/256$ puts the far post behind by $285525/524288$. The mistaken reach $15/16$ puts it ahead by $4725/32768$. The [continuation table](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.py) gives both differences.

**What did the changed ticket earn?** Buy one at 8177 at second 1614. The customer closes one, so the count remains nine. Negative news moves the mark to 8189. For each bid the physical hit probability is $(15/16)^2(225/256)=50625/65536$. The initial count, first direction, news sign, creation and repetition of the side give report mass
$$
(1/2)^3(7/8)(3/4)(50625/65536)^2=53820703125/1099511627776.
$$
Equity in eighths moves from 32768 to 32821 to 32938 and then to 32890. At 2712 post a reduce-only sale of two at 8189 with net floor 8188.875, fill at 2754 and expire at 2755. The dealer pays another .50 and ends flat with 4110.75, a gain of 14.75. Confirmed omission leaves 4111.25 at the mark and two open contracts. Maintenance of 1637.80 is covered. Absent a repair before second 3600, holding both extra lots for the remaining 846 seconds from the scheduled fill adds 1,692 lot-seconds and 3,384 squared-lot seconds to exposure. The [settlement rule](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#10-limits-and-failure-modes) still bars a restart.

The ordinary bid at 8178 instead gives a closing report of 32882 eighths, mass $239203125/4294967296$ and timely gain 13.75. The ordinary plan correctly refuses the statement with 32890 eighths. Checking only the original inputs would miss a required reduction.

### Rechecks of the affected decisions

The [H03 rerun](#when-is-the-last-queue-report-too-late) and the five complete individual checks below cover all six entries left unresolved by the second run. Each individual check used the original 10 ms elapsed limit across 66 groups. Thread time is the largest measured anywhere in the corresponding check. Preparation includes setup of the numerical workers. The memory column is the highest reported resident size of one process. The last column is the largest absolute simulation discrepancy in standard errors.

| Entry | Calls | Elapsed ms | Thread ms | Preparation s | Bytes | Formula comparisons | Discrepancy |
|---|---:|---:|---:|---:|---:|---:|---:|
| H07 | 1,032,064 | 7.28775 | 0.231417 | 2.22322 | 200,163,328 | 307 | 2.0103924 |
| H09 | 1,078,656 | 5.03917 | 0.202375 | 1.77588 | 262,356,992 | 297 | 2.1012450 |
| H12 | 490,400 | 2.57579 | 0.081458 | 0.662383 | 249,741,312 | 279 | 2.5845459 |
| H14 | 488,496 | 3.79 | 0.139416 | 0.453633 | 187,367,424 | 312 | 2.6436373 |
| H17 | 1,065,920 | 4.40554 | 0.116583 | 0.617814 | 190,005,248 | 318 | 1.4480379 |

Each check reproduced 33 baseline profiles, three Common results and the 54 changed forecasts. Each of the 864 mean and exponential moment comparisons per strategy passed on the first trial. For H07 the calculation includes the joint statement test and the guard against Boolean estimates. H09 checks explicit limits and forecasts before matching a stored plan. The 36 generated rows changed in H07 cover time, memory and offline cost. No generated row changed in H09. These runs certify their own tested inputs. The original late calls remain evidence of dispatch risk.

### Which H01 orders were due at the closing appointment?

During the [H01](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#5-algorithm) input review, four separate checks of development versions stopped at one late closing decision each. All four ran while the Common comparison was being recomputed. The limit was 10 ms elapsed. Processor time alone cannot explain the delay. Each replay repeated the entire indicated group on that same version. The misses remain in the record.

| Market and mode | Forecast multiplier | Input / repetition | Elapsed / thread ms | Group calls | Replay maximum ms | Opening lots | Probability of this statement |
|---|---|---:|---:|---:|---:|---:|---:|
| Thin taker | Reach slope ×1.5 | 339 / 2 | 17.163709 / .126750 | 6,288 | .372875 | −2 | $27/2048$ |
| Persistent mixed | Markout ×.5 | 410 / 13 | 12.673459 / .085666 | 7,152 | 1.512750 | 2 | $3/128$ |
| Thin taker | Markout ×.5 | 224 / 14 | 10.377417 / .085208 | 6,896 | .309291 | −1 | $21/2048$ |
| Persistent mixed | News ×.5 | 228 / 6 | 16.567042 / .126500 | 7,552 | .148542 | 0 | $45/8192$ |

The probabilities condition on the indicated opening lots under that plan and the actual customer law. They measure the chance of the input, never the chance of a late response. For each row fix the opening sign, both news signs and the two depths consistent with the marked statements. Together the signs give a factor of $1/8$. Write $x$ for activity and $R$ for reach. The first row requires two lots then no customer, giving the further factor $xR(1-x)$. The second requires no customer then activity, giving $(1-x)x$. The last two require no customer then one lot, giving $(1-x)x(1-R)$ in their respective markets.

Both taker accounts reached the close flat. In the first case the opening IOC bought two and the second sale missed. In the third the opening sale missed and the second IOC bought one. Both owed no further service and could send no resting order. The second and fourth calls, both mixed, need separate treatment.

#### Why would two long lots go without an offer?

The opening offer of two on Persistent offers met an empty book. The second invitation would have enlarged the capped position. Marks rose from 100 to 104 and then 107. Equity after the first charge and the two moves was $8223/16$ from 500, a fresh high. The dealer could offer up to two at 109. The decision was to pass.

Fix two long, no prior breach, a current deficit $0\le d\le1$ and forecast adverse move $0\le a\le3/2$, both on the sixteenth grid in their respective units. News is four. Set $c_n=\mathbf1_{\{n>0\}}/16$ for the cost of selling up to $n$ lots. The expected gain and probability of breach from this appointment are
$$
\begin{aligned}
G_n&=(15/8-a)\frac{x}{2}(\mathbf1_{\{n>0\}}+R\mathbf1_{\{n=2\}})-c_n,\\
P_n&=\frac{1-x}{2}\mathbf1_{\{d+c_n>1\}}+
       \frac{x}{4}\mathbf1_{\{d+c_n+2a>1\}}.
\end{aligned}
$$
The first term of $P_n$ is a down move of four without a customer. The second is a down move of $4+a$ when the customer would hit a bid. Both leave two long. When the customer instead hits a sale, the holding falls to at most one and even the worst remaining mark loss fits the allowance. A pass on that selling side faces at most $2(4-a)$ of loss and no charge.

A positive post has the same breach risk at either size and earns more at two. At $d=1$ it adds at least $(1-x)/2$ of risk, costing two in the score. At $d+2a=1$ it adds at least $x/4$, costing three. Both exceed the largest two-lot gain, $4829/4096$. Away from these two equalities the extra charge cannot change either indicator on the stated lattice. Two lots then win even at the smallest gain $761/4096$. The shared settlement law confirmed all 1,275 action values and the chosen 33 passes and 392 sales across 425 states.

At the delayed statement $d=0$ and $a=1/2$. On the adverse branch, two lots lose exactly nine. The placement charge would cause breach. Under the actual $a=1$ both choices breach with probability $3/16$, and posting two earns another $2117/4096$ in expectation. Thus the inaccurate forecast costs gain even on timely dispatch. The delayed response itself loses no order here.

#### Which side could have raised the closing loss?

In the fourth row an opening buy of two missed. The next sale of two filled one. Equity fell from 500 to $7999/16$ and then $1987/4$ at marks 104 and 109. The deficit was $13/4$ with one lot short. With estimated news of two ticks the closing decision was to bid for two at 107 and offer one at 111. With actual news of four the correctly specified plan would bid for two alone.

If the decision is late, suppress both instructions. If a transmission breaks after starting, identify which side reached the book and reserve it until its outcome is certain. The following conditional calculation includes an offer alone as a delivery failure. The normal release sends the bid first. Gain measures only the last slot. Loss compares the final balance with 500. The breach test uses the dated high including earlier statements.

| Confirmed admissions | Expected gain | Probability of loss | Probability of breach | Gain less 16 times breach probability |
|---|---:|---:|---:|---:|
| Neither | 0 | $11/16$ | 0 | 0 |
| Bid only | $2117/4096$ | $749/1024$ | 0 | $2117/4096$ |
| Offer only | $17/64$ | $1/2$ | $3/16$ | $-175/64$ |
| Both | $3205/4096$ | $557/1024$ | $3/16$ | $-9083/4096$ |

For each possible sign $e$, filled quantity $k$ and news sign $Z$, subtract the execution principal $ek(109-2e)$, fee $k/8$ and ticket charges from the current cash $605.75$. Mark the resulting $-1+ek$ lots at $109+4Z-e\mathbf1_{\{N>0\}}$. Weight each sign pair equally and use depth masses $(64,45,147)/256$. This direct accounting agreed with the shared kernel on all four admission sets at both news amplitudes. Only a sale followed by positive news breaches under the physical law. That branch has probability $x/4$. With the two-tick forecast no branch breaches, even after selling. The extra offer therefore improves the forecast score while reducing the true score.

Withholding both orders leaves the dealer short one, gives up $3205/4096$ in expected gain and increases the probability of finishing down by $147/1024$ compared with timely dispatch. It also avoids the deeper drawdown. Neither order had been required for service. Positions, applied charges and the stop on further releases still need reconciliation at the boundary.

### Which delayed decisions would change a position in the third run?

The third run reproduced the 180 Common results. All 23 numerical sources retained their original digests. Sixteen complete checks covered 7,753,344 calls in 1,056 groups with a maximum of 9.591 ms. Those checks reproduced 528 ordinary profiles and 864 changed forecasts, passed 5,533 formula comparisons and matched 13,824 simulated quantities. Four other checks stopped at the elapsed deadline, one miss each in 748,976 calls across 57 groups. The final column is the maximum on a separate replay of the same group. Each index starts at zero. Replays retain the original deadline. None of the elapsed misses can be dismissed on the strength of the thread measurement.

| Strategy and market | Forecast | Input / repetition | Elapsed / thread ms | Calls in group | Replay maximum ms |
|---|---|---:|---:|---:|---:|
| H01 taker, Thin passive follow-up | Ordinary | 229 / 12 | 19.545417 / .136500 | 7,328 | .144792 |
| H03 taker, Busy second queue | Reach slope ×.5 | 93 / 4 | 13.373334 / .044333 | 7,360 | .103458 |
| H04 mixed, Thin immediate depth | News ×1.5 | 236 / 2 | 13.629625 / .063833 | 9,824 | .054041 |
| H07 mixed, Overlapping risks | News ×.5 | 7 / 2 | 12.649875 / .052583 | 16,080 | .081875 |

The probabilities below refer to the specified customer histories. No timing frequency enters the profile. On a late response suppress new tickets, keep accounting for prior submissions and latch the applicable stop. A confirmed omission and an order awaiting acknowledgement have different consequences.

#### How much does the last H03 purchase protect?

[H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#10-limits-and-failure-modes) received a release dated 144 at time 162. Its six-second lag matters. A zero-lag replay would deliver the same quantities at 156 and miss the input. The dealer sold two at 106 on A1. Both books then received an immediate buy for one. Only A2 bought, leaving stocks $(0,3)$ and one lot due. Outside depths two and three require no early sweep and no intervening race on either book. Multiply the direction, intake, two immediate outcomes, two early survivals and two race survivals under the [physical law](environment.md#illustrative-split-markets) to get
$$
p=\tfrac12\tfrac34\tfrac12\tfrac14\tfrac7{16}\tfrac{23}{32}\left(\tfrac12\right)^2
=\frac{483}{131072}.
$$
The planning reach is $3/4$. The physical one remains $9/16$.

The timely order buys one on A1 at 100 with fee-inclusive limit $801/8$, effect at 174 and expiry 180. It fills with probability $1/2$. For a confirmed omission, assume the subsequent accounts have been reconciled and both funded restoration orders remain authorized. Let $100+X$ be the new mark with $X=-1,7$ equally likely. At 222 buy the indicated A1 quantity at $101+X$. At 228 sell one A2 at $99+X$. The A2 gain is $X-2$ throughout, after two execution fees and two submissions of $1/4$ each. A1 has four executed lots at $1/8$ each, and four tickets if timely or three if suppressed. For example a timely fill gives $212-100-(101+X)-4/8-4/8=10-X$ on A1.

| Last buy outcome | Unfinished at deadline | A1 closing buy | A1 cash gain | Combined cash gain $G$ |
|---|---:|---:|---:|---:|
| Filled | 0 | 1 | $10-X$ | $8$ |
| Sent, no fill | 1 | 2 | $9-2X$ | $7-X$ |
| Confirmed unsent | 1 | 2 | $9+1/8-2X$ | $7+1/8-X$ |

The timely assignment completes with probability $1/2$ and earns 6 in expectation. A suppressed order precludes completion and earns $33/8$. From par, marking the four endowed shares adds $4X$ to either balance. The residual charge is $(4R)^2/16$ for unfinished quantity $R$, giving mean scores $11/2$ and $25/8$. Suppressing this input every time it occurs at lag six would reduce completion by $p/2$ and cash by $15p/8$ per visit. The [calculator](profile.py) reproduced the changes in both local balances, fees, messages and holdings by withholding only this particular ticket. If transmission is uncertain, keep one lot reserved until the final notice. Buying two to restore A1 while the earlier purchase might still execute risks buying one too many.

#### Why did the other three calls issue no order?

**H01.** Start two short with equity 500. A buy invitation, one lot available and positive news have probability $(1/2)(3/4)(7/16)(1/2)=21/256$. At the next statement the dealer is short one with mark 103, equity $7981/16$ and prior service satisfied. The decision at 360 declines the sale. A taker cannot cross the anonymous closing book. Write the two remaining mark moves as $4j+I$ and $4k+B$, where $j,k$ are independent fair signs, $I$ is one with probability $3/4$ and zero otherwise, and $B$ has masses $(3/8,1/4,3/8)$ at $-1,0,1$. The signed terminal gain is $-19/16-4(j+k)-I-B$. It averages $-31/16$ and finishes negative with probability $3/4$. A dated drawdown beyond nine requires both positive news signs and $I+B\ge0$, with probability $(1-3/32)/4=29/128$. The dated account gave the same twelve terminal gain masses. Withholding leaves the dealer exposed to both moves.

An earlier group replay took 19.466875 ms at input 181, repetition zero, with .026167 ms on the thread. That closing input had an unresolved ticket, so it must refuse. The original input 229 also took 11.472083 ms at repetition 437 in a separate 4,096-call single-input test on a revised version, with .113792 ms on the thread. Its full 7,328-call group on that version peaked at .127208 ms.

**H04.** The [price reports](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#the-posterior-and-the-fair-price) have centres 100 throughout and prints $-1,+1$. The first order was silent. With the two original shares intact, each latent direction contributes $9/256$ of busy mass and $45/4096$ of quiet mass. The input probability is $189/2048$ and the busy posterior is $16/21$. The directions remain equally likely even after conditioning on a fill. An immediate order gives up one tick. A passive order gains at most one tick before a conditional adverse move of two. All three order types also pay fees and messages. Their expected incremental gain is strictly negative, so convexity of the decreasing exponential loss makes silence strictly better. All fifteen reachable closing reports after this release also require no order.

**H07.** The [two customer books](environment.md#customers-in-two-correlated-assets) report marks $(8184,8196)$ and holdings $(0,2)$ at second 132. The displacements $(-8,4)$ force negative dealer directions at both dates on both books, two negative news signs on A and opposite news signs on B. Neither inventory can return to its original count after a fill with those directions. All four near passive orders missed. Their ticket cost was $1/2$. The two endowed shares gained eight before reset. Over the 4,096 histories, the customer directions, holdings and B move alone account for mass $625/2097152$. Requiring the A signs too gives
$$
(1/4)^2(5/16)^4\,2(15/32)(1/32)=9375/536870912.
$$
There is no closing ticket on either book.

#### What if only one of the two H07 sales reaches the book?

During a separate H07 development check the mixed response to Overlapping risks with estimated reach slope halved took 15.613666 ms at input 474, repetition 6. Thread time was .041167 ms. The same 14,592 calls peaked at .188 ms on replay. The report at 72 s has marks $(8200,8196)$, holdings $(0,2)$ and two opportunities to sell. Both news signs were positive after the first customer directions $(-1,+1)$. The initial P1 immediate sale and distant B1 bid both missed. The chance of the report is
$$
 (1/4)^2(15/32)(1/8)(157/256)=2355/1048576 .
$$
Post one lot at 8206 on P1 and one at 8202 on B1. The respective net floors are 8205.875 and 8201.875 through second 102. Either order could fill at 96. Suppress both on a late decision. If the interruption came during transmission, reserve each possible execution until reconciled.

Here each row assumes confirmed delivery of the indicated orders and authorization to restore actual deviations after reconciliation. Let $s$ count delivered sales and let $I,J$ indicate their fills, independently with probability $11/16$ on each delivered order and zero otherwise. Use the physical [paired news signs](environment.md#customers-in-two-correlated-assets) $j,k$. The spread over mark is six, the signed response costs two and the sale fee, closing fee and closing ticket cost three eighths. Including the two earlier messages, cash through the next reset is
$$
 G=-(2+s)/8+I(29/8-6j)+J(29/8-6k).
$$
Before reset add $2(6+6k)$ for the original shares marked from par. At the second move the conditional variance of the whole position is $R=36[I^2+(2-J)^2-7I(2-J)/4]$. The score column deducts the remaining risk charge only.

| Delivered sales | Mean $G$ | Mean $R$ | Mean $G-R/64$ | Probability of loss before reset | Probability of loss through reset |
|---|---:|---:|---:|---:|---:|
| Neither | $-1/4$ | 144 | $-5/2$ | $1/2$ | 1 |
| P1 only | $271/128$ | $657/8$ | $427/512$ | $91/512$ | $21/32$ |
| B1 only | $271/128$ | $279/4$ | $263/256$ | $5/32$ | $21/32$ |
| Both | $287/64$ | $9639/256$ | $63833/16384$ | $455/8192$ | $4375/8192$ |

The single sales have equal expected cash. Selling B directly removes more exposure than offsetting it with the correlated short. Under both sales at least one buyback is due with probability $231/256$. Enumerating the four possible fill pairs and the news signs gave the same changes in holdings, gain and B displacement as the [calculator](profile.py) with each delivery restriction applied only to this report. If the closing service is unavailable the cash comparison no longer applies.

#### Can a delayed pass prevent a later H01 order?

An individual recheck on the revised calculator recorded an 18.795459 ms maker response on Thin passive follow-up with the reach slope halved. The enclosing thread used .131917 ms. This was input 289 on repetition one. A replay of the 8,400 calls peaked at .699916 ms.

Start one short. The first invitation permits a buy. The customer is active and negative news follows, but the passive order misses. This occurs with probability $(1/2)(3/4)(1/2)(3/4)=9/64$. Equity rises by five less the initial ticket to $8079/16$. At 300 seconds the timely policy declines to sell. A late response also sends nothing but [stops further submissions](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#10-limits-and-failure-modes).

With the position unchanged the next mark is 91, 92, 99 or 100 with respective probabilities $(1,3,1,3)/8$. The uninterrupted plan bids for two and offers one on the first two marks. It stays silent on the other two. The stopped plan cannot place either order. For an independent payment check, let $m$ denote that next mark, $e$ the hidden closing sign, $j$ the independent news sign and $N$ the closing depth with masses $(16,21,27)/64$ at zero, one and two. Put $I=1$ only on the two low marks with the plan still active. The fill is $z=I\min(N,2)$ for a buy and $z=I\min(N,1)$ for a sale. The gain from inception is
$$
 79/16+95-m-I/8+15z/8+(-1+ez)(4j-e\mathbf1_{N>0}).
$$
Averaging the four equally likely sign pairs gives mean $9309/2048$ with trading available and $67/16$ stopped. The [dated account](profile.py) also gives probabilities of terminal loss $41/128$ and $1/4$. Both have breach probability $9/128$. Stopping loses $733/2048$ in mean gain and all of the $21/256$ chance of finishing flat. Here a late pass affects the next decision even though it suppresses no current ticket.

### What passed after the H01 through H09 changes?

The following individual checks used the revised controllers. H01 through H06 used the shared calculator through the H07 changes. H07 and H08 also included the paired-market checks. H09 added the disposal-market checks. The controller sources and both generated blocks matched the files integrated from those checks. The largest reported times and memory below are rounded up. A pass on one controller does not certify a combined run with later changes to the calculator.

| Entry | Timed decisions | Max elapsed ms | Max preparation s | Peak MB | Formula comparisons | Simulation comparisons |
|---|---:|---:|---:|---:|---:|---:|
| H01 | 491,600 | 6.727 | 5.217 | 203.375 | 202 | 864 |
| H02 | 99,424 | 0.203 | 0.379 | 188.613 | 219 | 864 |
| H03 | 375,712 | 0.454 | 0.837 | 190.530 | 281 | 864 |
| H04 | 726,240 | 5.311 | 1.040 | 242.271 | 296 | 864 |
| H05 | 357,504 | 1.727 | 0.985 | 172.803 | 340 | 864 |
| H06 | 657,536 | 0.131 | 0.880 | 178.439 | 324 | 864 |
| H07 | 1,032,064 | 6.494 | 1.924 | 212.485 | 307 | 864 |
| H08 | 186,752 | 0.255 | 0.636 | 214.549 | 291 | 864 |
| H09 | 1,078,656 | 7.828 | 1.527 | 221.873 | 297 | 864 |

H01 and H09 use the full repeats after the recorded misses. Each entry reproduced 33 ordinary profiles and the three Common headlines. Each also checked nine active controls and 54 shocks, with 25 values per shock. Compared with the preceding draft, 117 generated rows changed, all for time, memory or offline work. The changes include zero preparation for services that are unavailable, the cost of binding valid orders before use and the work of checking reports against their mandate. None of these revisions changed an ordinary or stressed financial result on the published inputs.

## Pairs

The final column links to each dealer's preferred region in §11. A dash means neither lists the other among its three nearest neighbours. A link in just one direction gives no claim about the reverse market.

### H01 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H01 / E01 | E01 can sell a second tranche farther out after exhausting the first price. H01 can remove the second lot because of an earlier equity high, but any remaining lots on that side share one price. | — |
| H01 / E02 | E02 keeps the confirmed cost and age to set a one-lot exit target. H01 can add to an old position at a new appointment and can owe service even when no trade has ever filled. | — |
| H01 / E03 | E03 can improve just the bid to move the customer's midpoint test. H01 can be obliged to submit after passing the first invitation, and its choice of size leaves the customer's sign unchanged. | — |
| H01 / E04 | At one short E04 fixes both clips from inventory, increasing the bid relative to the ask. H01 can keep the same covering bid yet remove the ask entirely on the history with a higher peak. | — |
| H01 / E05 | E05 can distinguish a sale down from the inventory cap from a purchase up to the same position on identical equity statements. H01 can halve both offers at flat after an earlier equity high, where E05 has already released both sides. | [E05](../easy/E05-inventory-release-at-two-distinct-thresholds.md#11-neighbours-and-when-to-choose-it) |
| H01 / E06 | E06 can trim a bid when the same four exit lots move from two per level to three and one. H01 can trim both sides with unchanged depth after a different ordering of two earlier executions raised the peak. | — |
| H01 / E07 | E07 can cancel only the standing order exposed by a new sweep. H01 has to respect the firm invitation through expiry and can count an admitted miss toward the next decision's service requirement. | — |
| H01 / E08 | E08 can refuse just the extra passive lot because large trades are disproportionately informed. H01 can refuse that lot with the same customer mix because it alone would push a bad settlement beyond the remaining drawdown allowance. | — |
| H01 / E09 | E09 changes both reservations on reversal of the preceding aggressor sign. H01 keeps the service price and can alter its closing size on identical marks because of a different intermediate balance. | — |
| H01 / E10 | E10 can pay one tick for priority if the old price retains enough backing. H01 can be forced to enter after passing the first invitation, with a contractual concession and no discretion to pay for precedence. | — |
| H01 / E11 | E11 can restore the former inside after a cancellation but pass on the identical gap left by a trade. H01 can be obliged to quote with no gap at all after declining the first invitation. | — |
| H01 / E12 | E12 ages a public directional forecast to the expected time of effect and moves both prices. H01 keeps its contractual concessions and can cut either clip because of a previous loss relative to peak equity. | — |
| H01 / E13 | E13 moves its centre toward the disclosed anchor even when inventory is zero. H01 can alter closing size on two identical public price paths with different private balance histories. | — |
| H01 / E14 | E14 opens on the side predicted by the signed volume of earlier parent trades. H01 can accept an unfilled invitation as service and later offer both sides without seeing either parent's volume. | — |
| H01 / E15 | E15 admits a new position only at a sufficient discrepancy between touch and contract mark. H01 can post both closing sides around an undisplaced mark and shrink both after the more hazardous prefix. | — |
| H01 / E16 | E16 can halve its clip after a larger mark excursion while a flat account's equity stays constant. H01 can halve both closing sizes after different intermediate earnings with identical marks and final wealth. | [H01](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#11-neighbours-and-when-to-choose-it) · [E16](../easy/E16-sizing-exposure-from-realized-mark-variance.md#11-neighbours-and-when-to-choose-it) |
| H01 / E17 | E17 lets the timing of the last opposite customer decide which side may open. H01 can let an admitted miss satisfy service and then offer both closing sides even if no customer ever traded. | — |
| H01 / E18 | E18 can buy after a selling sweep when the displaced price covers the cost of a later offset. H01 mixed can pass the first Sparse invitation and must then serve the second even without an intervening sweep. | — |
| H01 / E19 | E19 needs executed outside volume before releasing another unit of the block. H01 can cut a closing order after a higher balance peak and can carry inventory across windows without accruing any disposal credit. | — |
| H01 / E20 | E20 can sacrifice an early sale to retain room for a two-lot customer. H01 can require a sale offer after an earlier pass even when that submission would reduce future headroom and earns no size premium. | — |
| H01 / M01 | At two long lots M01 moves just the outward bid to its far price and can acquire a third lot. At one short H01 can remove the residual sale offer solely because an earlier high increased its deficit, keeping the two-lot bid unchanged. | [H01](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#11-neighbours-and-when-to-choose-it) · [M01](../medium/M01-inventory-opportunity-cost-at-a-reflecting-cap.md#11-neighbours-and-when-to-choose-it) |
| H01 / M02 | M02 can improve only the side facing a forced seller. H01 may have to submit on the second invitation despite an uninviting book, because it declined the first and owes a firm order. | — |
| H01 / M03 | Turnover ahead of M03 can turn cancellation into retention while the visible level stays the same. H01 has no incumbent at a new statement and can withdraw a closing sale at unchanged holdings because an earlier high left too little drawdown room. | — |
| H01 / M04 | A gap of two ticks behind the best bid can make M04 enter one tick above the second occupied bid. H01 can serve on the second invitation with no vacancy and even discharge its obligation through an admitted IOC that finds no depth. | — |
| H01 / M05 | Removing the next occupied A2 bid can disable M05's A1 buy even with the same best prices. H01 can retain a two-lot closing bid yet cut the opposing sale after a deeper equity setback on an unchanged book. | — |
| H01 / M06 | A better execution probability at A2 can draw both sides of M06's next service away from A1. H01 can skip an initial buy with one long lot, then offer two after a five-tick fall solely because it still owes service. | — |
| H01 / M07 | Reversing the move into the same B1 close reverses M07's opening side before P1 moves. H01 can go through identical mark changes with different earlier fills and cut its closing size only on the path nearer the loss limit. | — |
| H01 / M08 | A change in expected early completion can remove only the second passive lot from M08's funding trade. H01 can send an invited IOC that earns no funding and treat a depth miss as completed service when deciding whether to enter again. | — |
| H01 / M09 | At fixed wealth a higher maintenance fraction can cut M09 from two lots to one to survive the interim mark. With the same legal tier and final balance H01 can instead halve both closing sizes because the earlier buy preceded the sale. | [H01](../hard/H01-inventory-under-a-running-drawdown-service-budget.md#11-neighbours-and-when-to-choose-it) · [M09](../medium/M09-marginal-exposure-at-a-maintenance-mark-boundary.md#11-neighbours-and-when-to-choose-it) |
| H01 / M10 | After a spot receipt M10 can pay for a perpetual short only when the expected reduction in factor exposure covers the spread. H01 can offer an additional perpetual sale with no spot leg and withdraw it if a prior equity peak was higher. | — |
| H01 / M11 | A cheapening of B can divert a funded second bid lot away from A in M11 despite identical A demand. H01 can change both closing sizes with flat inventory and unchanged buying power solely because it reached a different peak. | — |
| H01 / M12 | M12 can fund an otherwise losing round trip when four lots of earlier volume put the next tariff within reach. H01 can skip a discretionary appointment after just one admitted miss because the service obligation counts submission even with zero executed volume. | — |
| H01 / M13 | With two points banked M13 can decline a later passive pair despite renewed purchasing power. H01 can still offer two each way after two earlier fills if their sequence kept the closing deficit small enough. | — |
| H01 / M14 | M14 can leave a profitable opening unused to keep its only message for a better later book. H01 may have to serve now when the opposite invitation would exceed its position cap, and a miss still leaves the later submission available. | — |
| H01 / M15 | M15 can cut off late fills by shortening a firm order at entry when selection rises. H01 has fixed expiries and can instead halve the next pair of offers after a round trip that ended flat but created a larger peak. | — |
| H01 / M16 | When the last two depth reports disagree, the first can make M16 wait for the safer entry. H01 can make the opposite choice with no depth signal, serving on the first invitation because the next would add to an already full position. | — |
| H01 / M17 | M17 can switch its entire four-lot intake between posting and taking when only the future disposal concessions change. H01 can leave a position outstanding past the last invitation and adjust that invitation's size to an earlier high despite identical future prices. | — |
| H01 / M18 | M18 can post instead of taking when that extra displayed lot deters enough future supply. H01 can satisfy its submission obligation with an IOC that never adds displayed quantity, then choose the closing clip from the account's drawdown. | — |
| H01 / M19 | M19 can bid more stake to move from third to second only while the rival ahead is young enough. H01 can halve both closing clips on a book with no such rivals because the account previously stood higher. | — |
| H01 / M20 | Later transmission can make M20 replace just one of two lots before its original fills have been reported. H01 requires a settled statement and may leave a short open while cutting the offer to zero because earlier earnings created a higher peak. | — |
| H01 / H02 | At equal current equity and one short, H01 maker removes only its offer after the higher past peak. H02 ignores those peaks but posts one after denial and crosses for two after an admitted miss. H01 stops on rejection and never treats the other nonfill as evidence about the customer’s type. | — |
| H01 / H03 | H01 can pass the first Sparse invitation and must then serve the second even if execution is unlikely. H03 may decline the assignment entirely, but once it accepts two lots it can commit one child to each queue and review their ranks separately. H01 cannot split one obligation across venues and H03 owes no admission before intake. | — |
| H01 / H04 | A higher intermediate balance alone can make H01 shrink both closing sides from two to one with the same marks and final cash. H04 prices the same current book differently when an earlier rounded centre changes while the positive print stays fixed. Its continuation ignores paid peaks and H01 has no print-based choice between taking and posting. | — |
| H01 / H05 | H01 carries a surviving position into the next window and resets its high while reinstating the duty to quote. H05 can start the next visit with no usable stock at either site because a paid shipment is outstanding. H01 cannot dispatch inventory and H05 cannot discharge a service duty by submitting an empty IOC. | — |
| H01 / H06 | In H01 mixed an admitted early IOC satisfies the service duty even when empty, leaving a choice of closing quotes. H06 cannot authorize its short from a missed spot purchase. It can bid for two shares on a high opening basis and skip a low one before any P1 fill. H01 has no spot or basis decision. | — |
| H01 / H07 | H01 can cut just the closing offer after a higher past equity peak with unchanged short position. H07 ignores that peak but can turn the same B purchase from silence to a deep bid when the other customer switches sides, before either executes. No second paying asset enters H01’s size choice. | — |
| H01 / H08 | H01 can reduce both closing quotes from two lots to one after an earlier equity peak and can finish with inventory. H08 must restore its net balance but can secretly alternate which opening side receives two lots on the same public image. H01’s deterministic size table cannot conceal such a draw and H08 has no peak-conditioned closing choice. | — |
| H01 / H09 | With equal current cash and holdings H01 varies the closing clip with the earlier high. H09 instead changes its first paid size when an idle disposal record changes, even though all earlier orders were forbidden. H01 never scores that outside ladder, and H09 cannot vary a funded size solely with a past equity peak. | — |
| H01 / H10 | H01 may keep an existing short through the last mark and remove only the offer that could deepen its drawdown. H10 must cover the short but can first bid for an extra spot hedge after a supplier resets its ask. H01 never trades spot and H10’s paid close has no discretion tied to past wealth. | — |

### H02 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H02 / E01 | E01 places the second limit behind a first tranche on the same image. H02 can switch from a one-lot post to taking two after a reported miss and must resolve its diagnostic order before committing either. | — |
| H02 / E02 | E02 needs an actual opening execution to start an exit deadline at its cost basis. H02 can change its late entry even while flat because an admitted order that never traded excluded some customer types. | — |
| H02 / E03 | E03 can change both inside prices before a compulsory customer's single decision. H02 has one nominated side per opening and can pay for a live test whose outcome changes a later order on that side. | — |
| H02 / E04 | E04 can quote more on the reducing side without changing its price. H02 can withhold new exposure after a test hit and choose different prices and sizes on two reports that both leave it flat. | — |
| H02 / E05 | E05 suppresses an outward order after a reducing fill from the cap, reopening only at the inner threshold. H02 can reduce a proposed purchase after a denial without having acquired or released any inventory. | — |
| H02 / E06 | E06 can lose its bid solely because deleting one visible price destroys cover. H02 can cross for two on the same late book where it would post for one had its earlier order been denied. | — |
| H02 / E07 | E07 times renewed exposure from a public depletion even if it never quoted. H02 can distinguish two quiet intervals only by paying for a live order and learning whether it reached the book. | — |
| H02 / E08 | E08 uses the expected response conditional on filling beyond the first lot at a common price. H02 can pay for just the test lot and then change the price as well as size following an observed nonexecution. | — |
| H02 / E09 | E09 shifts the centre after a public sign change to charge for the unpredictable part of the next trade. H02 can revise value after an admitted miss with no new sign at all. | — |
| H02 / E10 | E10 can reject an improvement when little depth would remain as a backstop. H02 can accept a costly first quote for its effect on a later choice even when it changes nothing about the available depth. | — |
| H02 / E11 | E11 needs an outside cancellation to permit replacing a deleted tick. H02 can learn from its own admitted order ending without a trade and then cross on a renewed book with no such vacancy. | — |
| H02 / E12 | E12 can revise price purely because a public flag is older at effect. H02 can learn different conditional marks at exactly the same decision time depending on whether the first limit was admitted. | — |
| H02 / E13 | E13 can price a deviation using the disclosed long-run anchor without placing an order. H02 can alter the information it receives by paying for a different test price before a larger commitment. | — |
| H02 / E14 | E14 can revise its opening level when the signed volume of a completed outside sequence changes. H02 can change its next size with the entire external trade record still empty after a private denial or miss. | — |
| H02 / E15 | E15 can exploit a published discrepancy on its very first image and must reduce a held lot. H02 can offer a paid probe before choosing whether the evidence justifies additional exposure in that direction. | — |
| H02 / E16 | E16 changes the maximum potential position on a new squared price change. H02 can face two identical flat accounts with identical public marks and still take a larger order only after an admitted miss. | — |
| H02 / E17 | E17 can switch its only opening side when an outside buyer arrives a little later. H02 can change its own test price to alter what the resulting private nonfill says about the next same-side order. | — |
| H02 / E18 | E18 requires a dated external sweep with enough room for recovery before entry. H02 can spend a ticket to learn from an eventual miss and then increase its order without seeing any outside trade. | — |
| H02 / E19 | E19 can withhold the first reduction when only two outside lots have traded and four are needed. H02 can pay for a test that leads to a larger second intake after a quiet interval, with a mandatory close independent of turnover. | — |
| H02 / E20 | E20 preserves a contiguous two-lot opening from a public size announcement. H02 can change the late size on two histories that both leave the full capacity untouched because only one test reached the book. | — |
| H02 / M01 | M01 widens a purchase as the carried holding approaches its reflecting limit and can keep that stock across customers. H02 can take two from flat after a miss where denial would lead to a one-lot bid, then must clear any actual position. | — |
| H02 / M02 | Holding the renewed book and pressure fixed, H02 can take two after a confirmed miss and post one after denial. M02 can improve just the forced seller's side before any private trial by changing the projected share of informed fills behind older lots. | [H02](../hard/H02-buying-information-with-a-small-firm-quote.md#11-neighbours-and-when-to-choose-it) · [M02](../medium/M02-pricing-the-mix-of-forced-and-informed-hits.md#11-neighbours-and-when-to-choose-it) |
| H02 / M03 | M03 can join an occupied price and keep or cancel its remainder when informed sweeps endanger that rank. H02 deliberately improves the price and uses a fully exposed miss to justify taking more on a fresh book. | — |
| H02 / M04 | M04 trades behind the first occupied price when a sufficiently large sweep can reach a vacancy before refill. H02 can buy evidence inside the spread on an unchanged opening touch and turn down the next invitation solely because the diagnostic lot traded. | — |
| H02 / M05 | After a fill M05 can sell remotely even when that price would fail an opening test. H02 can take two on the original book following an eligible miss, a response that leaves M05 with no deviation to replace. | — |
| H02 / M06 | M06 can put both sides on the higher scoring site and tie up its next service interval even after an early receipt. H02 can spend the first ticket on one side precisely to revise the second trade after that receipt. | — |
| H02 / M07 | M07 can take one on an observed leader move and uses the next appointment only to reduce. H02 can pass an opening trial and initiate later from flat, or use an eligible miss to justify taking two on the later invitation. | — |
| H02 / M08 | M08 can open two immediately despite no previous exposure because both will qualify for the transfer. H02's trial is capped at one, and a confirmed miss of that lot can justify taking two only at the later opportunity. | — |
| H02 / M09 | M09 can widen its entire two-lot reservation as the reserved crash probability rises despite unchanged admission odds. H02 can double late size at the same eligible equity by distinguishing full unfilled exposure from outright denial. | — |
| H02 / M10 | M10 can quote a better B price for access to a cheap subsequent P hedge, then recompute the hedge after a real fill. An unfilled H02 trial can trigger its largest purchase without a client position to hedge. | — |
| H02 / M11 | M11 reserves cash for a second share before learning whether either seller has arrived, with the two bids competing for principal. H02 can reserve its second lot until an admitted first miss has shifted the odds in its favor. | — |
| H02 / M12 | M12 can pay to execute both sides of the qualifying pair and reopen at a lower fee. H02 can profit from paying for the first order even if it never executes, since an eligible miss supports a larger later entry at unchanged fees. | — |
| H02 / M13 | After the same first miss M13 can switch between one and two lots when a public report changes likely rival points. At unchanged public reports H02 can switch from posting one to taking two when private confirmation establishes exposure. | — |
| H02 / M14 | An early miss exhausts M14's right to try again, so a better forecast of late availability can delay its first trade. H02 can seek full early exposure specifically because a miss justifies a larger fresh instruction. | — |
| H02 / M15 | M15 can leave an unfilled lot active through the next customer by selecting a later expiry at entry. H02 needs the early order conclusively retired before a miss can justify crossing for two fresh lots. | — |
| H02 / M16 | M16 can defer its very first order on a prediction of disappearing depth from three public reports. H02 can take two after an improving post expires untouched, exceeding even a perfectly informed retry under M16's one-lot mandate. | [H02](../hard/H02-buying-information-with-a-small-firm-quote.md#11-neighbours-and-when-to-choose-it) |
| H02 / M17 | M17 can reject a whole block if the future mandatory liquidation schedule makes its concession too small. H02 can buy information with a single firm lot and increase its later intake specifically because the first quote did not trade. | — |
| H02 / M18 | M18 can expose a lot because its display changes the probability of rival refill even after expiry. H02's test leaves customer type unchanged but a confirmed miss can make it take two on an otherwise identical renewed book. | — |
| H02 / M19 | M19 can debit its scarce stake on the first post to improve rank against recent competitors even if no fill follows. H02 can use an admitted nonfill to lower the probability of adverse selection from one half to 64/953 and cross on the next opportunity. | — |
| H02 / M20 | M20 can send two fresh lots while still funding two possibly executed old ones. H02 must distinguish an admitted miss from a denial before choosing whether to cross for two or post one on the renewed book. | — |
| H02 / H03 | H02 can pay to learn from a single order, then enlarge the same side after an admitted miss while declining that size after denial. H03 has no disposal target after a missed intake. Following a hit it can divide the opposite trade across two live queues and cancel either child while exposed to a race. H02 has no surviving first order at its next choice. | — |
| H02 / H04 | A denied probe and a confirmed miss can leave identical books and balances but cause H02 to select different late clips. H04’s first nonfill carries no further likelihood. H04 can switch a first bid from a post to an IOC using only the earlier rounded centre at the same positive print, before any private evidence exists for H02. | — |
| H02 / H05 | H02 buys information before its second quote and differentiates two nonfills even at identical stock. H05’s first sale miss conveys no such signal. It can instead pay to relocate a bundle before either prospective buyer trades and must suppress offers while it travels. No H02 test can move the initial inventory between wallets. | — |
| H02 / H06 | In Selective demand an admitted miss can induce H02 to cross for two on the original side. H06 cannot open its second leg after a missed first bid. Given settled shares, it can sell perpetuals against them and price which shorts qualify for funding before the cutoff. H02 has neither a second instrument nor a payment date. | — |
| H02 / H07 | H02 waits for a conclusive private outcome before choosing the next size, even if the first ticket never trades. H07 can price an A sale and a B purchase jointly before either answer, switching the B bid off when only A’s direction changes. H02 cannot make that simultaneous offer and H07’s next decision has no probe likelihood. | — |
| H02 / H08 | H02 can post one lot, learn it was eligible but unfilled, then cross for two on the same side. H08 commits before any response and thereafter can only restore. It can privately choose which of two opposite orders gets the larger clip under one already fixed law. H02’s single nominated side cannot implement either joint draw. | [H08](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#11-neighbours-and-when-to-choose-it) |
| H02 / H09 | H02 mixed can post one after a denial and take two after an admitted miss. Even granting a veto, H09 cannot resize on this private distinction. It can change size on public exit evidence from dates with no trading authority, when H02 cannot run a test. | [H02](../hard/H02-buying-information-with-a-small-firm-quote.md#11-neighbours-and-when-to-choose-it) · [H09](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#11-neighbours-and-when-to-choose-it) |
| H02 / H10 | An admitted but unfilled test can prompt H02’s largest opening. An unfilled P1 sale gives H10 no spot right at all. After two sales and one hedge, H10 can condition a second purchase on recovery of the supplier’s offer after an internal miss. H02 cannot create or observe a second book’s own-execution cost through its test. | — |

### H03 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H03 / E01 | E01 can serve a sweep at successively worse prices for the customer on one book. H03 can place two disposal children at different venues and reserve them jointly against one already filled intake. | — |
| H03 / E02 | E02 steps away from its cost target once a holding is old enough. H03 can keep an older priority claim on one venue and replace a different child on the other to complete two lots by a common date. | — |
| H03 / E03 | E03 can make the customer's buy decision change by improving the bid. H03 takes the client's direction as given and can split the resulting sale across two independently consuming FIFO queues. | — |
| H03 / E04 | E04 changes both potential order sizes at fixed prices as signed inventory moves. H03 can keep the same remaining quantity but change whether to cancel an incumbent because its rank and the other site's prospects have changed. | — |
| H03 / E05 | E05 can stop adding on one side until two inventory levels have been traversed. H03 can cancel an unfilled child while keeping its sibling alive, still owing the same original target even after a change of site. | — |
| H03 / E06 | E06 tests the size left if the larger displayed exit level disappears. H03 can commit a second child on another venue while the first is still exposed and must reconcile actual allocations even if aggregate inventory returns to target. | — |
| H03 / E07 | E07 withdraws the side endangered by a fresh sweep. H03 can benefit from the same-side queue being consumed ahead of it and retain that order while revising a commitment elsewhere. | — |
| H03 / E08 | E08 can deny the last lot at a given price because it selects the larger informed requests. H03 can admit two together and immediately split their disposal because two independent one-lot fills count toward one deadline. | — |
| H03 / E09 | E09 can move both quotes without any inventory change when the latest sign switches. H03 can choose different venues for the same disposal sign after one queue advances, even before either child trades. | — |
| H03 / E10 | E10 spends a tick to get ahead of an occupied price with enough depth behind. H03 can keep an earned rank at that price and pursue the remaining lot on another book without moving the incumbent. | — |
| H03 / E11 | E11 can take over an abandoned inside price after verifying why it vanished. H03 can keep an occupied FIFO position at one venue and release another child elsewhere while the first quantity is still committed. | — |
| H03 / E12 | E12 moves a price according to how much directional drift survives until effect. H03 can spend money on a disposal with negative expected cash contribution when it improves the probability of meeting the deadline. | — |
| H03 / E13 | E13 can open from the current mark's deviation from a fixed anchor. H03 can send to both funded queues after one intake and owe two local restorations even when the aggregate residual is zero. | — |
| H03 / E14 | E14 takes the direction of its opening from signed outside volume and closes on the next image. H03 can use turnover to reassess rank at each site and keep or cancel a child without revising the target sign. | — |
| H03 / E15 | E15 can initiate on the distance of a displaced local book from its native mark. H03 can commit across venues at a common mark and settle a partial remote disposal with a separate local repurchase. | — |
| H03 / E16 | E16 can change the acceptable inventory using only a flat period's mark history. H03 can coordinate orders for the entire acquired residual even at constant marks, revising each venue's commitment when ranks change. | — |
| H03 / E17 | E17 chooses which customer to serve from the earlier direction of timely completion. H03 can improve the odds of completing a given signed assignment by posting at two locations before learning either outcome. | — |
| H03 / E18 | E18 can enter against an outside sweep and wait for the book to recover. H03 can act on a queue depletion by retaining a working disposal while the remaining assignment is offered to the second venue. | — |
| H03 / E19 | E19 cannot sell the next lot until unrelated executions provide volume credit. H03 can issue two protected disposal orders immediately after the paid intake, jointly reserving both quantities against the target. | — |
| H03 / E20 | E20 can retain two free lots for a later customer who requires both. H03 can instead combine two single-lot executions in different queues to meet a single already confirmed obligation. | — |
| H03 / M01 | M01 selects a deeper outward price to ration the last free position slot. H03 can split the final release into an A1 take and an A2 post after confirming cancellation of both A1 lots, then owe two local restorations even when aggregate disposal is complete. | — |
| H03 / M02 | A rise in the probability of forced selling can move M02's bid into a more aggressive queue band. H03 can forgo the better passive price on one book to complete both assigned lots through simultaneous immediate offsets on distinct books. | — |
| H03 / M03 | M03 can initiate a join from flat solely for the option of keeping a favorable rank through review. H03 can protect a surviving child and route the unreserved part of an already delivered assignment to another site, subject to one common target. | [H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it) · [M03](../medium/M03-retention-of-earned-price-time-priority.md#11-neighbours-and-when-to-choose-it) |
| H03 / M04 | M04 opens in a gap and revises the chance that an earlier refill takes the last executable lot. H03 can give up earned priority during review to free quantity for a later release, conditional on what both queues have already executed. | — |
| H03 / M05 | M05 can reject a local bid for lack of stressed replacement depth and leave a successful remote hedge in different wallets. H03 can split a paid two-lot assignment over both queues and must restore each wallet even when the two disposals succeeded. | [H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it) · [M05](../medium/M05-executable-replacement-at-a-funded-second-book.md#11-neighbours-and-when-to-choose-it) |
| H03 / M06 | M06 can offer both directions at one site before any customer has committed. With the two lots already assigned H03 can reserve one sale per site simultaneously, then retry only A2 even when A1 was the site that missed. | [H03](../hard/H03-completing-a-client-inventory-across-independent-fifo-queues.md#11-neighbours-and-when-to-choose-it) · [M06](../medium/M06-location-of-a-single-customer-liquidity-commitment.md#11-neighbours-and-when-to-choose-it) |
| H03 / M07 | On a timely positive B1 innovation M07 can buy P1 and wait for the jump before reducing. H03 can sell acquired stock before repricing by posting at A1 while taking at A2, counting both against one delivery obligation. | — |
| H03 / M08 | M08 can hold an extra signed unit through the fixing when its expected early entitlement covers exit costs. H03 can commit a lot immediately at each of two sites to avoid carrying even one uncompleted unit into the deadline. | — |
| H03 / M09 | M09 tests a single lot against a larger stress than the entire order and can refuse service despite legal initial margin. H03 can fund a two-lot intake and reserve the two opposite children against confirmed deliveries across separate queues. | — |
| H03 / M10 | M10 can leave a purchased B lot unhedged if the best P1 order costs more than the variance saved. H03 can favor a certain disposal over a richer sale that can miss, because it ranks completion before expected proceeds. | — |
| H03 / M11 | M11 can shift the extra bid to B when B gets cheaper while reserving both purchases from one wallet. H03 can deploy two separately funded sales against one accepted A intake and send both again after two immediate misses. | — |
| H03 / M12 | After a completed round trip M12 can open a fresh qualifying lot for cheaper future executions. H03 can owe simultaneous A2 repurchase and A1 surplus sale after full disposal, with no further sale allowed against the target. | — |
| H03 / M13 | M13 can add a second passive lot when a large sweep predicts less dilution of the resulting score. H03 can prefer two immediate orders on separate queues for their joint probability of completing the assigned quantity before repricing. | — |
| H03 / M14 | M14 can save one message to post on the opposite side at the second wide book. H03 can issue two same-direction disposal tickets at once, then restore two local balances even after both have traded. | — |
| H03 / M15 | M15 signs the last eligible match before the first customer arrives and can deny later fills regardless of review availability. H03 can still have a resting A1 sale after an A2 miss and use a fresh A2 instruction only for the unreserved quantity. | — |
| H03 / M16 | M16 can defer before submitting when its depth filter predicts a costly two-tick deterioration. H03 can send a first immediate lot to each site and after just one miss route the whole remaining assignment to the site with better survival. | — |
| H03 / M17 | M17 can spread an accepted four-lot block across dates according to the cost of holding stock through intervening shocks. H03 can clear two lots simultaneously on different sites, giving completion precedence over the economic value of a slower unwind. | — |
| H03 / M18 | M18 can place a single firm lot to deter refill and then cross on finding a rival ahead at the next opening. H03 can allocate one assigned lot to each of two independent queues without having to change the other dealer's supply. | — |
| H03 / M19 | M19 can purchase earlier rank among recent arrivals at the same price. H03 can cancel the A2 child after the A1 lot sells and repost that free lot at A1 after confirmation, preserving the common disposal cap. | — |
| H03 / M20 | M20 can submit a fresh order with old executions still unresolved by reserving four lots in total. H03 may request cancellation on both books but cannot reuse either assigned lot until it knows whether a sweep beat the cancel. | — |
| H03 / H04 | H03 can offer one share in each of two queues after a paid purchase, preserving or canceling ranked children at review. H04 has no live child at its second opening. It can buy or abstain after two positive prints depending on the earlier rounded tick. H03’s allocation uses remaining lots and ranks without inferring that hidden displacement. | — |
| H03 / H05 | H03 can offer an endowed share on each of two books simultaneously to meet one accepted deadline, retaining queue rights into review. H05 can pay a toll to move its sole bundle before a sale and must wait for local credit. H03 cannot transfer and H05 cannot split a shipment into concurrently working disposal orders. | [H05](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#11-neighbours-and-when-to-choose-it) |
| H03 / H06 | H03 can sell at two sites at once and retry the outstanding part before the deadline. H06 sells contracts only after acquiring stock and can receive funding on the first lot matched at second 96 while the lot matched at 102 misses the payment. | — |
| H03 / H07 | With two lots left H03 can send an immediate child to each site and retry only the remaining target after one execution. H07 has no shared completion target. It can switch a B bid off when only the A customer changes side, even with both lots available. H03 cannot vary an independent second asset’s exposure. | — |
| H03 / H08 | H03 can request cancellation at review while an earlier child is still exposed, then allocate only the confirmed remainder. H08 has no intermediate control over the two submitted orders. It can privately switch the larger clip between opposite sides in one book. H03’s parallel children must share the same disposal direction and serve previously filled lots. | — |
| H03 / H09 | H03 can preserve a first child’s FIFO place or release it subject to a last intervening fill. H09 must resolve each reduction before another and has no cancellation review. It can shrink the initial order using a validated earlier exit even after complete abstention. H03 starts a fresh assignment without carrying such a prediction. | — |
| H03 / H10 | H03 can split a paid two-lot obligation across two venues at once, counting an execution at either toward the deadline even if local stocks still need restoration. H10 can instead buy one hedge, invite a contract seller and buy again only if the residual and supplier price warrant it. H03 lacks this induced offer premium and H10 cannot split one disposal across simultaneous FIFO queues. | — |

### H04 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H04 / E01 | E01 offers two distinct limits on one side without needing the previous price. H04 can change the side or role of its single opening lot when the earlier rounded price changes at the same current touch. | — |
| H04 / E02 | E02 can quote different exit prices for equal positions with different acquisition costs. H04 can change its next opening on a covered silence and must restore at the delivered closing centre irrespective of acquisition cost. | — |
| H04 / E03 | E03 can submit both improving orders together to set the customer's comparison point. H04 can withhold after a silence that rules out high activity and may place only one signed lot at that opening. | — |
| H04 / E04 | E04 lets a larger position enlarge the opposite clip while preserving both bands. H04 fixes the opening clip at one and can switch between joining, improving and crossing as the estimated displacement changes. | — |
| H04 / E05 | E05 can tell which side just reduced inventory from its high boundary. H04 can infer a change in the chance of a future price move from the second external print even when the dealer has never traded. | — |
| H04 / E06 | E06 limits intake by the depth that survives losing an entire level. H04 can take a lot after inferring a temporary local discount from earlier prices and prints, with no independent index for testing exit depth. | — |
| H04 / E07 | E07 lets the most recent qualifying sweep replace the existing pause. H04 combines successive reports and can revise the probability of a price correction during a covered interval with no print. | — |
| H04 / E08 | E08 can add a second lot at the chosen price when its incremental toxicity falls. H04 offers one at a time and can revise the price of the next lot after public evidence even when the first failed to trade. | — |
| H04 / E09 | E09 subtracts the predictable sign component from the impact priced into its two limits. H04 can act differently with the same most recent sign because the earlier rounded centre still changes the inferred extent of recovery. | — |
| H04 / E10 | E10 requires enough depth behind an improving quote to cover the proposed lot. H04 can elect to join instead and incorporate how a second passive execution changes the expected mark on shares already held. | — |
| H04 / E11 | E11 can distinguish the cancellation and execution that leave identical best prices. H04 can distinguish identical current books and latest public trades by retaining an older rounded centre, without seeing why a level vanished. | — |
| H04 / E12 | E12 directly observes the directional flag and translates both sides by its remaining drift. H04 can update the odds of a busy market from a covered silence and choose one side without receiving any flag. | — |
| H04 / E13 | E13 can quote oppositely at a mark of 100 when the announced anchor changes from 95 to 105. H04 can infer different corrections from prints with identical price records and no announced anchor. | [H04](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#11-neighbours-and-when-to-choose-it) · [E13](../easy/E13-providing-liquidity-against-reversion-of-the-marked-asset.md#11-neighbours-and-when-to-choose-it) |
| H04 / E14 | E14 can give the larger of two signed prints greater weight in predicting further volume. H04 can learn from the absence of a print and an earlier rounding cell even when no volume accumulated. | — |
| H04 / E15 | E15 can use a contract mark to identify the direction hidden by a centred local book. H04 can change its decision on the same current touch and signed prints when just the earlier rounded price changes. | [H04](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#11-neighbours-and-when-to-choose-it) · [E15](../easy/E15-trading-a-local-concession-against-the-published-contract-mark.md#11-neighbours-and-when-to-choose-it) |
| H04 / E16 | E16 can resize even after two equal and opposite moves using their squared magnitudes. H04 can change price or side on the sign of a local print while the sequence of displayed prices stays fixed. | — |
| H04 / E17 | E17 uses whether the opposite customer met a particular deadline to choose the opening side. H04 can distinguish equal sequences of signed prints by the earlier rounded centre without needing a completed outside pair. | — |
| H04 / E18 | E18 enters against an identified displacement with a known pre-sweep mark. H04 can infer temporary distortion even with no identified sweep and update the estimate on a second covered silence. | — |
| H04 / E19 | E19 converts outside volume after the intake into a binding resale allowance. H04 can trade before the first holding on an earlier public print and must restore at the close even without further volume. | — |
| H04 / E20 | E20 can alter early quantity to protect a later order requiring two available lots. H04 can change which side to quote for a single share after another print even with unchanged headroom and no size announcement. | — |
| H04 / M01 | One more long contract can move M01's bid away from the mark despite identical external prices. On Strong public signal the H04 mixed bid after one positive print moves from midpoint to immediate when the earlier rounded centre rises from 100 to 101. | — |
| H04 / M02 | M02 can tighten one side on a forced-flow warning even without earlier trades. On Thin immediate depth H04 taker can buy after two positive prints with an earlier tick of 101 yet pass with 99 and the same current ask. | — |
| H04 / M03 | A withdrawal of older volume can make M03 preserve a live bid whose priority is invisible in aggregate depth. H04's first bid expires before review and, after a miss, covered silence can rule out a new bid that a second positive print would support. | — |
| H04 / M04 | M04 can enter between two occupied prices solely because their separation leaves an executable gap. H04 can take a single exposed offer after a favorable rounding history without a second occupied level on either side. | — |
| H04 / M05 | A larger gap below the executable remote bid can push M05's local buy below its join threshold. H04 can instead switch a midpoint buy to an immediate purchase on a different earlier rounded quote at identical current prices and public trade sign. | — |
| H04 / M06 | M06 can move a pair of orders to the other site after only its available ticket budget changes. H04 can withhold an immediate buy despite two positive prints solely because the earlier rounded quote points to a worse resale price. | — |
| H04 / M07 | M07 can reverse its order on P1 by changing just the older B1 observation. H04 can change its order on the second opening by changing just the earlier local tick even when the two prints imply the same probability of an upward move. | [H04](../hard/H04-inferring-a-hidden-temporary-component-of-a-spot-price.md#11-neighbours-and-when-to-choose-it) · [M07](../medium/M07-predictive-transmission-from-a-related-book.md#11-neighbours-and-when-to-choose-it) |
| H04 / M08 | Reversing the fixing changes which side M08 can open even with both touches fixed. H04 can switch from withholding to taking a buy on identical current quotes and two positive prints when the old price changes the inferred closing tick. | — |
| H04 / M09 | Changing a published haircut can force M09 to shrink its displacement trade while its valuation mark is unchanged. H04 can buy inside the spread without any published mark after using the old quote to locate the price within today's tick. | — |
| H04 / M10 | An executable second hedge level can let M10 take two perpetual lots against one confirmed spot trade. In Costly resting orders H04 can take a second spot lot after two positive prints and then restore the whole deviation on that book. | — |
| H04 / M11 | M11 can take A and post B at the same release, budgeting full limit costs before either resale. H04 can defer its only opening buy until the second print confirms a favorable inference from the local tick history. | — |
| H04 / M12 | M12 can take a qualifying lot on the strength of the executed count even after inventory returns to zero. H04 can stay flat through the first release and then buy on two public prints without accumulating any private volume. | — |
| H04 / M13 | A report of likely low competing points on larger sweeps can make M13 offer an extra lot at the same price. H04 can pay an extra tick for its single lot when an earlier rounded price changes the expected recovery. | — |
| H04 / M14 | Higher expected availability later can induce M14 to save its one opening request despite positive early value. On Thin immediate depth H04 can post a midpoint bid on the first positive print and try again after a miss if the second print agrees. | — |
| H04 / M15 | M15 can exclude a later buyer whose fill predicts a larger price rise by shortening the offer before observing the first outcome. H04 can wait through the first opportunity and then take a fresh offer after the second public print at the same local prices. | — |
| H04 / M16 | M16 can pay through two more ticks of withdrawn depth or defer based on reports of displayed quantities. H04 can switch between an inside post and a take with depth fixed because a rounded price informs the expected recovery per share. | — |
| H04 / M17 | M17 takes or posts a nominated block in light of the three known release terms, then prices reductions independently of sunk receipts. H04 can withhold its first bid and initiate a single purchase only after two prints and an old tick support recovery. | — |
| H04 / M18 | M18 can change its prospect of a future fill by adding displayed volume. On Thin immediate depth H04 maker repeats the midpoint bid after a miss but suppresses it after a fill, at earlier centre 101 and two positive prints. The first bid has no effect on supply. | — |
| H04 / M19 | Earlier arrival of a competing order can rule out paying for second place in M19 with current depth unchanged. H04 can improve a bid to the midpoint or take the offer at the same depth by conditioning on an older price. | — |
| H04 / M20 | M20 prices a second commitment before it knows if the first execution has used the cheap exit. On Costly resting orders at earlier centre 100, H04 mixed can sell back a confirmed purchase on a negative second print or add a lot on a positive one. | — |
| H04 / H05 | Two positive prints can lead H04 to buy or abstain at the same ask depending on the earlier rounded centre. H05 buys only to replace an actual sale. It can pay to send a bundle to a depleted site before quoting, leaving no local shares available until confirmation. H04 can trade its local endowment but cannot move it. | — |
| H04 / H06 | H04 can choose a first spot bid using two local reports with no observable anchor or second market. H06 can skip a low basis and bid for two at a high basis with identical spot terms, then sell contracts up to the confirmed purchase. H04 cannot open the short and H06 has no inference from covered silences. | — |
| H04 / H07 | H04 can change a bid from passive to immediate when the earlier tick changes at a fixed print and current price. H07 ignores that history but can turn a B bid on when the A customer switches from selling to buying, before either execution. H04 has no simultaneous second customer book. | — |
| H04 / H08 | H04 can wait for a second signed print without sending a first order and then buy on the updated evidence. H08 has no second opening and can privately alternate between opposite allocations of its three-lot authority before either order discloses the choice. H04 can submit only one direction at each release and has no such private draw. | — |
| H04 / H09 | H04 can take or decline the same ask after two positive prints at unchanged sign probability because the earlier tick shifts the distribution of exit prices. H09 instead cuts the admitted size after an earlier idle exit proves expensive, then restores each filled lot separately. H04 never scores a public two-lot sweep and H09 never infers displacement within an earlier tick. | — |
| H04 / H10 | H04 can buy directly on evidence of local recovery before any dealer trade. H10 cannot buy spot until a client short exists. With one hedge and an unfilled internal offset it can decline a further purchase if its own earlier fill has raised the ask. H04’s prior execution changes stock but cannot raise a supplier premium. | — |

### H05 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H05 / E01 | E01 can allocate an outer tranche immediately behind the inner one. H05 can relinquish every locally tradable share before an order by dispatching the bundle, then offer it only where delivery is confirmed. | — |
| H05 / E02 | E02 works to replace a one-lot sale at a price derived from the receipt until its deadline. H05 can move the unsold bundle to the customer's site and owes local replacement of actual sales at the closing mark. | — |
| H05 / E03 | E03 can add an inside bid to redirect the next customer's trade. H05 cannot change which site requests stock but can pay to move the shares there before either sale. | — |
| H05 / E04 | E04 can alter buy and sell sizes as net inventory changes. H05 can lose the first sale without a change in total stock because the necessary bundle was still in transit at its location. | — |
| H05 / E05 | E05 can keep a side disabled after the position leaves the cap. H05 can resume sales on receipt of a shipment without a reducing execution, even after a visit with no local stock. | — |
| H05 / E06 | E06 can tighten both intake limits on a loss of displayed exit cover without moving holdings. H05 can disable local trading by paying to send the actual shares away, making a later credit essential to serving demand. | — |
| H05 / E07 | E07 can reopen an outward quote at a fixed time since a public sweep. H05 can still be unable to offer after a full visit because the destination wallet has yet to credit the shipment. | — |
| H05 / E08 | E08 selects the marginal passive lot using a size-dependent informed fraction. H05 can decide whether to ship a complete bundle before knowing whether a single share or the whole sale will be requested. | — |
| H05 / E09 | E09 uses the previous trade sign to price the surprise in the next direction. H05 can dispatch shares on a mismatch between stock and a requested site even with no history of signed trades. | — |
| H05 / E10 | E10 can lead an occupied price only with sufficient older depth as protection. H05 can pay a transfer toll for access to a later sale at another site and then decide whether to join behind an older share. | — |
| H05 / E11 | E11 fills a gap only when an outside order was canceled. H05 can dispatch real inventory before any order disappears and miss a profitable sale solely because delivery has yet to be credited. | — |
| H05 / E12 | E12 shifts both limits when dissemination delay leaves less predictable drift. H05 can abandon an otherwise worthwhile shipment when delay would keep the stock unusable through both sale dates. | — |
| H05 / E13 | E13 turns a disclosed displacement of the wealth mark into a new opening price. H05 can pay to relocate stock even when both books use identical marks because only one has a near-term buyer. | — |
| H05 / E14 | E14 can open in anticipation of continuing external volume. H05 can ship on the first customer's location before any print and lose the next opportunity when demand switches back to the source. | — |
| H05 / E15 | E15 can trade a local dislocation without physically moving any shares. H05 can pay for a delivery while the marks agree and is required to replenish sold units in the wallet that supplied the customer. | — |
| H05 / E16 | E16 can block new exposure after a volatile round trip even when trading capital is untouched. H05 can have two fully funded wallets and still miss an appointment because the stock is between them. | — |
| H05 / E17 | E17 changes opening direction when the observed opposing customer was late. H05 can commit to moving the inventory on a mismatch of sites before learning where the next buyer will appear. | — |
| H05 / E18 | E18 can acquire a lot at the depressed post-sweep price and offer it once depth returns. H05 can send already owned shares without any execution and uses only a confirmed credit to make them available for sale. | — |
| H05 / E19 | E19 waits for enough outside turnover to permit another reducing lot. H05 can offer the entire bundle on arrival with no outside prints and must buy any executed quantity back at that location. | — |
| H05 / E20 | E20 can make a smaller early offer to preserve the two lots a later customer demands. H05 can pay to move an unsplit bundle between sites before selling even one share and may miss both sales in transit. | — |
| H05 / M01 | M01 backs off one side as inventory approaches its bound and waits for subsequent customers to reverse the holding. H05 can pay a delivery toll before quoting at all and must repurchase the exact sold amount at the selling site. | — |
| H05 / M02 | At a fixed mark M02 can revise its queue price when pressure changes which customer sizes will reach the dealer. H05 may forfeit a rich bid while stock awaits destination credit and serve a later request only on receipt. | — |
| H05 / M03 | M03 can keep one resting order because earlier shares left, preserving its queue place without a new ticket. H05 may send the entire bundle to a different location before either sale, accepting a chance of missing both customers while it travels. | — |
| H05 / M04 | M04 can insert a bid above the deeper visible level in anticipation of a residual sweep. H05 can reverse the shipping decision when transit slows despite unchanged books, and its first partial sale prevents another offer at either site. | — |
| H05 / M05 | M05 can buy on A1 and sell on A2 only after confirmation, recovering aggregate stock without moving a share. H05 can dispatch the share before the first sale and must buy the sold quantity back where it sold. | [H05](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#11-neighbours-and-when-to-choose-it) · [M05](../medium/M05-executable-replacement-at-a-funded-second-book.md#11-neighbours-and-when-to-choose-it) |
| H05 / M06 | With separately funded shares M06 can choose either site for two-sided service and stay there through an early fill. H05 can pay to relocate the only share, miss the first customer in transit and offer to the next only if credited there. | [H05](../hard/H05-restocking-a-depleted-trading-location-by-delivery.md#11-neighbours-and-when-to-choose-it) |
| H05 / M07 | M07 can open a short on a falling leader while the traded contract's current price is unchanged. H05 can withhold an attractive sale when the bundle is elsewhere and change its dispatch on a revision to delivery speed alone. | — |
| H05 / M08 | M08 can sell short on a positive fixing and leave a later passive fill ineligible for the payment. H05 must have all promised stock locally credited even to offer a sale, and can pay to move it before a customer arrives. | — |
| H05 / M09 | M09 can limit a two-lot offer to one as maintenance consumes its stress allowance. H05 with a two-share bundle must wait for both shares to arrive and cannot offer the second after selling just the first. | — |
| H05 / M10 | M10 can fund a short against the common component of a new B position without delivering B. H05 can move its actual stock to meet a request and owe an exact buyback at the destination even after the new mark is known. | — |
| H05 / M11 | M11 can split available principal between bids on distinct assets and resell both confirmed increments. H05 can tie up the entire bundle during a transfer and has to decline any second customer once the first takes even one share. | — |
| H05 / M12 | M12 can invest in an extra trade before the volume reset to discount a later pair. H05 can pay a delivery toll to reach this visit's buyer even though a partial sale will end its opportunity to sell the rest. | — |
| H05 / M13 | M13 can cut an otherwise funded passive clip as rival participation dilutes the reward. H05 can move the full bundle to a different wallet and join there for a better selling price even without a reward payment. | — |
| H05 / M14 | M14 can choose to save a ticket but cannot retry an expired opening even with stock available. H05 can try a fresh sale after a miss when the next customer requests the stocked location, but must stop after any partial fill. | — |
| H05 / M15 | M15 can authorize a second customer to take the residual of a partially filled post by extending its expiry. H05 keeps the remaining share off the market after a partial sale and may serve a second customer only if the first took nothing. | — |
| H05 / M16 | M16 can defer a purchase even with the displayed lot still present when old size reports predict withdrawal. H05 can delay a sale despite durable bid depth because the customer requests a site still awaiting confirmation of stock. | — |
| H05 / M17 | M17 can break an acquired block into smaller scheduled releases and must dispose of every lot. H05 can ship before any sale, then after a partial hit must buy that quantity back instead of working the remainder. | — |
| H05 / M18 | M18 can alter the probability of competing supply by exposing a lot before an outside supplier decides. H05 can transfer its stock before any display, risking both customer opportunities if the destination cannot confirm delivery in time. | — |
| H05 / M19 | M19 can spend tokens to move one order ahead of a recent rival while preserving the oldest lot. H05 can pay for delivery and still join behind existing stock because the better sale price compensates for lower execution probability. | — |
| H05 / M20 | M20 can submit against spare capacity before the first execution report arrives, allowing both orders to fill. H05 must withhold a second sale until zero prior execution is certain even if one share would remain after a partial fill. | — |
| H05 / H06 | H05 can ship existing stock to the requested site before offering it and loses the sale if the receipt is too late. H06 must acquire its spot leg by trade and can short only the executed amount before a dated payment. A transfer cannot create that contract, and matching the short cannot credit an empty destination wallet. | — |
| H05 / H07 | H05 can move one physical bundle between sites and suspends both offers during transit. H07 has no shipment control. It can sell A and buy B at the same release, with the B quote disappearing when the A customer changes side. Even immediate delivery in H05 leaves only one customer location eligible at a time. | — |
| H05 / H08 | H05 can decline a local sale while a paid delivery is unresolved, then sell after the same bundle is credited. H08 moves no cargo and can secretly switch the two-lot side of a pair before either order is exposed. H05 must sell at one eligible location and can buy only to restore sold stock. | — |
| H05 / H09 | H05 can put the only available bundle in transit before the first request can trade, then forgo both sales if no receipt arrives. H09 can observe earlier exit depth even without inventory and change the next opening quantity using its validated record. H05 prices a fixed shipment size and H09 has no transfer or missing-credit decision. | — |
| H05 / H10 | H05 can ship before a sale, then replace exactly what sold at that location. H10 cannot send stock between wallets. It can instead buy a hedge after a short, try to cover through a second client and revisit the hedge offer after a miss. A first positive sale in H05 ends all further customer offers for that visit. | — |

### H06 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H06 / E01 | E01 can post successive prices for one sale with no cash-asset holding. H06 must first buy the cash asset and can offer at most the executed quantity at one perpetual price before funding. | — |
| H06 / E02 | E02 can postpone a close to earn a specified margin on the opening lot. H06 can cover a matched short early after observing the new basis, even though that exposes the purchased share to the next price move. | — |
| H06 / E03 | E03 can improve both sides together to change how a mandatory trade is routed. H06 can change the short's limit on learning the signed payment and has no simultaneous opening purchase on the contract. | — |
| H06 / E04 | E04 can buy contracts from flat and enlarge that bid when short. H06 sizes the initial short from the preceding spot allocation, with a contract purchase permitted only to cover. | — |
| H06 / E05 | E05 reopens the blocked side after an actual inward move through the release level. H06 can suppress every new short after a failed spot bid even when the perpetual account has always been flat. | — |
| H06 / E06 | E06 admits a sale using the remaining displayed asks after the largest level disappears. H06 can admit a short after buying the shares themselves, even if a later lack of buying interest would leave them unmatched. | — |
| H06 / E07 | E07 lets the age and sign of a sweep veto a new position or trigger a cancel. H06 can move to an immediate sale to secure payment eligibility after the confirmed spot purchase. | — |
| H06 / E08 | E08 can withhold only the last passive lot when larger hits predict a worse mark. H06 offers the actual spot allocation on the perpetual and prices the chance that the second execution misses funding. | — |
| H06 / E09 | E09 subtracts forecast aggressor persistence when forming both limits. H06 can switch from no bid to buying two shares on a larger opening basis with no change in contract trade signs. | — |
| H06 / E10 | E10 can improve the touch when the remaining older depth will back the clip. H06 can post the short only after buying spot and allows the new fixing estimate to change that contract decision. | — |
| H06 / E11 | E11 can replace a canceled best price without a prior execution. H06 can sell the contract only against purchased shares and may prefer an immediate order to a better quote arriving too late for payment. | — |
| H06 / E12 | E12 shifts both orders with the survival probability of a public flag. H06 can open on a high basis with no directional signal and subsequently choose how soon to remove the funding hedge. | — |
| H06 / E13 | E13 prices a change in the wealth mark toward its anchor even on an otherwise empty book. H06 can lock in offsetting units while retaining the basis change and the signed payment on eligible contracts. | — |
| H06 / E14 | E14 can change its order direction with the larger external print. H06 always starts the package by buying spot and can vary the later contract price on news of the capped payment. | — |
| H06 / E15 | E15 can sell one perpetual from flat if its bid is sufficiently high relative to the mark. H06 can buy the underlying before that sale and retain unmatched shares if the contract never executes. | — |
| H06 / E16 | E16 can cut the permissible position after a larger mark excursion from flat. H06 can retain both legs despite substantial outright risk because a matched share and contract cancel the common move. | — |
| H06 / E17 | E17 chooses its opening side from the timing of an earlier outside pair. H06 can start with a cash purchase before any such pair and change the perpetual order when the payment sample arrives. | — |
| H06 / E18 | E18 opens against a dated sweep after checking how much price recovery remains. H06 can initiate from the spot and perpetual basis even without a sweep and earn a dated payment on the eligible short. | — |
| H06 / E19 | E19 can release an acquired block only against enough outside volume. H06 can sell contracts immediately at their scheduled opening after buying spot, counting filled shares even in the absence of any subsequent print. | — |
| H06 / E20 | E20 can cut an initial clip from two to one to leave room for a later whole order. H06 seeks to match the confirmed spot quantity and may collect funding on just one of two executed contracts. | — |
| H06 / M01 | A high opening basis can induce H06 to buy A1 before any contract trade. M01 can move its bid back when two existing P1 lots leave one free slot, then keep those contracts into the next visit. | — |
| H06 / M02 | Forced selling can justify a tighter M02 bid because a larger sweep clears older lots. H06 can change the offer against acquired stock when the announced premium reverses the payment due on a P1 short. | — |
| H06 / M03 | M03 can keep an incumbent bid when the older lot disappears without a change in displayed size. H06 can choose whether to cover a short early on the basis now embedded in P1 while retaining all of the original spot holding. | — |
| H06 / M04 | A vacancy between bids lets M04 intercept residual demand one tick above the deeper bid. H06 can initiate on a full ladder and then offer precisely the acquired shares as contracts at the announced fixing. | — |
| H06 / M05 | Losing the second A2 bid can disqualify an M05 purchase on A1 by leaving no stressed replacement price. H06 sizes the contract sale from the A1 receipt and can earn funding on only the first of two short fills. | — |
| H06 / M06 | M06 can relocate the entire next service from A1 to A2 when more customers can reach the same terms there. H06 needs the A1 purchase itself to secure a later P1 short, even if A2 would pay more for a standalone visit. | — |
| H06 / M07 | Two B1 moves ending at the same price from opposite directions can reverse M07’s P1 order. H06 can buy A1 against a standing contract premium with no leader move and await the fixing before offering P1. | — |
| H06 / M08 | M08 can wait flat for either payment sign and fund two receiving lots when reserving spot principal would leave room for only one. On Exposed hedge H06 buys spot before the fixing and beats even an unhedged dealer given a free close at immediate short availability of at least 125/128. | [H06](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#11-neighbours-and-when-to-choose-it) · [M08](../medium/M08-funding-entitlement-at-the-settlement-cutoff.md#11-neighbours-and-when-to-choose-it) |
| H06 / M09 | Raising maintenance alone can cut M09’s order because the second lot puts both at risk of a forced sale. With ample margin H06 can instead omit the initial spot bid when the opening contract basis is low. | — |
| H06 / M10 | Moving the P1 mark and both touches together preserves M10’s variance credit for a whole hedge against B, though a covariance change can remove that credit. H06 can switch its A1 bid off on this basis change alone and wins on Exposed hedge against first tickets independent of the basis. | [H06](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#11-neighbours-and-when-to-choose-it) |
| H06 / M11 | A cheaper B ask can redirect the last share of M11’s shared cash allocation away from A. H06 can commit spot funds before selling the acquired quantity as contracts, with the sale terms sensitive to the signed fixing. | — |
| H06 / M12 | M12 can pay to complete a sixth executed lot because it cuts next period’s tariff. H06 may pay to cross P1 after obtaining spot because delaying this fill can cost the current transfer even if no later customer trades. | — |
| H06 / M13 | A rival’s low score on large sweeps can justify a second passive M13 lot by increasing its reward share. H06 can switch to an immediate short for an entire spot receipt to bring both lots inside the funding cutoff. | — |
| H06 / M14 | M14 can leave the first customer unserved to keep its only message for a more promising second visit. H06 must win the first spot execution to be able to sell any contracts at the next appointment. | — |
| H06 / M15 | M15 can forbid a late match by shortening the original order when selection worsens. H06 can leave the expiry fixed and pay through the P1 spread to qualify the matched short before the funding transfer. | — |
| H06 / M16 | The first of three depth reports can make M16 defer an already nominated lot to a fresh entry book. H06 can secure spot before the contract terms are final, then pay for immediacy only on the short sale at a favorable fixing. | — |
| H06 / M17 | Offering cheaper early disposal can turn M17’s passive four-lot intake into an immediate trade at the same discount. After a partial A1 fill H06 can instead open an entirely new P1 position with the acquired quantity and collect the transfer before closing both books. | — |
| H06 / M18 | Even after a missed M18 post, the observed display can deter a competing supplier and make a fresh join worthwhile. A missed spot purchase leaves H06 without the shares needed for a short, while a partial fill authorizes a smaller contract sale. | — |
| H06 / M19 | M19 can spend tokens to move from fourth to second at the same tick when the earlier rival is young enough. H06 can leave queue priority unchanged and select a different contract offer on learning what shorts will pay or receive. | — |
| H06 / M20 | M20 can resize a replacement from its first transmission time while the original fills are still unknown. H06 requires the A1 receipt before it can offer a single P1 lot and scales its short to the quantity confirmed. | — |
| H06 / H07 | H06 can buy A first because of the opening basis, then sell up to the confirmed shares before funding. H07 has no executable A spot leg. It can sell P1 alongside a paid B purchase before either receipt and can buy P1 from flat. H06 can only buy P1 to cover and a B customer cannot authorize its short. | [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#11-neighbours-and-when-to-choose-it) |
| H06 / H08 | H06 can choose a contract price after learning the spot allocation and funding sample, including whether to cross to obtain timely exposure. H08 cannot delay one opening until another executes. It can privately switch the larger side between opposite P1 orders. H06 permits only a matched short at that stage and never a simultaneous opening bid. | — |
| H06 / H09 | On Exposed hedge H06 can pass at low basis and bid for two shares at high basis before selling a contract. H09 has no basis leg. It can cut an opening from two to one based on an earlier observation-only exit. H06 has no predictor updated by an idle disposal ladder. | — |
| H06 / H10 | On Exposed hedge H06 can bid for two spot lots before the first contract and skip the low basis. H10 must wait for a confirmed client sale. On Slow refill H10 can buy one hedge, miss the client offset and bid for another after recovery. H06 has no second spot acquisition even when a first purchase filled only partly. | [H06](../hard/H06-matched-spot-perpetual-carry-with-leg-execution-risk.md#11-neighbours-and-when-to-choose-it) · [H10](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#11-neighbours-and-when-to-choose-it) |

### H07 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H07 / E01 | E01 can quote two marginal asks on the same instrument to a large buyer. H07 chooses a single price on each customer book and can change the A offer when B alone gets a paying bid opportunity. | — |
| H07 / E02 | E02 targets a later offset on the same contract at a margin over cost. H07 can bid for a correlated share concurrently with a sale, earning another customer concession before either trade has been confirmed. | — |
| H07 / E03 | E03 compares a pair of inside improvements that can steer one order to a different side. H07 can face two independent customers who both trade, making the covariance of the two resulting positions affect even the first quotes. | — |
| H07 / E04 | E04 can vary both clips on the same book while preserving the prices. H07 can vary the price code on B at a fixed clip because its two endowed shares interact with a newly offered A trade. | — |
| H07 / E05 | E05 remembers an earlier inventory cap after the dealer sells down one lot. H07 can approve additional B exposure at the same B holding when a short A position offsets its risk, independently of the path to those balances. | — |
| H07 / E06 | E06 can cut size when one of two prices carries most of the exit depth. H07 can accept another share despite a large existing stock because a correlated short on the other book reduces the combined variance. | — |
| H07 / E07 | E07 suppresses a side for a fixed interval from depletion and can cancel a live quote. H07 commits both customer decisions before either allocation and can make the same B order attractive by reversing A demand. | — |
| H07 / E08 | E08 can remove an extra share from a single quote when large requests select worse marks. H07 can remove an entire B bid because the A customer's requested direction makes the joint hit risky. | — |
| H07 / E09 | E09 prices how surprising the next aggressor will be relative to the preceding sign. H07 can act on the two present customer directions jointly, even if neither side persists to the next appointment. | — |
| H07 / E10 | E10 can improve ahead of enough old depth to cover the new lot. H07 can make a B order attractive by pairing it with a separately paying A trade even before learning if either book will execute. | — |
| H07 / E11 | E11 can restore the exact inside tick erased by a cancellation. H07 can withhold a B quote with the same B prices and endowment because the other paying customer would increase exposure in the same direction. | — |
| H07 / E12 | E12 can reprice on an ageing directional signal without any new customer. H07 can reprice on a change of the other customer's side through the probability and risk of a joint execution. | — |
| H07 / E13 | E13 acts on the distance to the contract's stationary anchor. H07 can quote for a third share in B when an A short offsets it even if neither asset has a predictable return toward an anchor. | — |
| H07 / E14 | E14 signs its sole opening with previous outside volume and later offsets what filled. H07 can offer to buy B and sell A on simultaneous requests before receiving either execution report. | — |
| H07 / E15 | E15 can require less displacement to close an existing lot than to open it. H07 can value a new trade through an offsetting customer on another asset while both marks coincide with their respective centres. | — |
| H07 / E16 | E16 can stop adding risk when an excursion cuts the admissible position. H07 can add a correlated B share alongside a new A short because the covariance charge applies to both holdings jointly. | — |
| H07 / E17 | E17 can reverse its next opening on a late buyer after a seller. H07 can commit the bid for B and the A sale concurrently, pricing the chance that neither, either or both customers will trade. | — |
| H07 / E18 | E18 can enter on the temporary impact of a single completed sweep. H07 can act on two simultaneous demands without a displaced price, allowing one profitable customer to offset the risk of the other. | — |
| H07 / E19 | E19 needs gross outside trading after its intake to earn release credit. H07 can obtain offsetting exposure through a second asset in the very same opening without accumulating any post-fill volume. | — |
| H07 / E20 | E20 can reserve two places for the same later customer by making the first ticket smaller. H07 can preserve room by omitting an entire fixed-size order while simultaneously quoting a different asset. | — |
| H07 / M01 | M01 can spend its last unit of room by quoting farther out before seeing the next customer side. H07 observes both sides first and can withhold a B purchase solely because the available A direction has reversed. | — |
| H07 / M02 | Changing the older lots ahead of a bid can alter M02’s inferred loss on shares reached by forced sellers. H07 can accept a B purchase because an A buyer offers a simultaneous offset before either fill is known. | — |
| H07 / M03 | A cancellation ahead of its existing ask can make M03 preserve the old ticket. H07 prices two fresh commitments together and may leave one book silent because its fill would compound the other book’s exposure. | — |
| H07 / M04 | M04 can wait behind two shares at 97 by bidding 96 into the gap above 95. H07 can sell a contract and buy B on the same release, using their covariance even when neither book has a vacant level behind the best. | — |
| H07 / M05 | After a local purchase M05 sells the same asset from remote stock to restore the total while leaving venue balances unequal. H07 can sell P1 before B trades and must restore each different asset to its own target. | — |
| H07 / M06 | M06 can refuse to switch sites until a position at the first site has been restored there. H07 can accept both customers together and count the B purchase against the risk from the A sale before either executes. | — |
| H07 / M07 | M07 may buy P1 after a B1 uptick regardless of any permission to trade B. H07 can instead sell P1 while bidding for B because of the current client directions and covariance, even if both prices are unchanged. | — |
| H07 / M08 | Moving the expected second fill past the funding cutoff can reduce M08’s passive size. For H07 a change in the sign of the B customer alone can alter whether the two simultaneous trades reinforce or offset portfolio risk. | — |
| H07 / M09 | Holding all quotes fixed, M09 can reduce its contract intake on a new maintenance schedule. H07 can sell an endowed B share to its own customer and reduce the risk on those holdings even if the P1 sale misses. | — |
| H07 / M10 | On Overlapping risks at correlation 7/8 H07 can sell P1 to a paying client even if its simultaneous B bid misses. M10 can pay for a hedge after a confirmed B fill and wins on its own test when a second paying client rarely arrives. | [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#11-neighbours-and-when-to-choose-it) · [M10](../medium/M10-whole-lot-factor-hedge-after-an-inventory-fill.md#11-neighbours-and-when-to-choose-it) |
| H07 / M11 | On Split, M11 can move the third reservation between two spot sellers when the B price changes. On Patient spot customers at correlation 5/8 H07 can serve a paying P1 customer alongside B, beyond the reach of the spot dealer even with free cash allocation. | [H07](../hard/H07-internalizing-one-clients-risk-with-another-assets-customer.md#11-neighbours-and-when-to-choose-it) · [M11](../medium/M11-allocating-shared-cash-to-two-simultaneously-funded-bids.md#11-neighbours-and-when-to-choose-it) |
| H07 / M12 | Four past executions can make a qualifying M12 round trip worth its standalone loss. H07 can accept an otherwise unattractive B purchase with positive cash margin because an available A sale reduces the variance charge on the combined positions. | — |
| H07 / M13 | Having two points from a prior service can make M13 skip its second bid as fresh points dilute the existing award. H07 can switch that B bid on or off without a prior trade simply by reversing the current A customer’s side. | — |
| H07 / M14 | A flat M14 account with a reported miss has spent its only chance to submit an opening before reset. H07 can issue two orders on the first date and reprice both again on the second according to their joint fills. | — |
| H07 / M15 | M15 can commit the same passive size and price for one or two customers by changing its signed expiry. H07 can withhold both tickets on one pair of directions and release both on another, with no change to either lifetime. | — |
| H07 / M16 | Two identical latest snapshots can leave M16 waiting on account of the earliest depth observation. H07 can release both orders immediately because the paired customer directions offset risk on the current holdings. | — |
| H07 / M17 | M17 can price a four-lot intake against the timing of three sales before quoting anything. H07 can sell from its opening B stock alongside a P1 sale and commits to repurchasing the B shortfall on restoration. | — |
| H07 / M18 | M18 can change its first order when a visible post would discourage later competing supply, even if the post expires untouched. H07 can change a B bid because a current A sale offsets the risk of both transactions filling. | — |
| H07 / M19 | A recent addition can make M19 spend its limited stake for earlier allocation on a one-tick book. H07 can spend a tick of price concession on A to obtain an offset for simultaneously quoted B exposure without purchasing a rank. | — |
| H07 / M20 | M20 can shrink its replacement on evidence that the old order may already have used the cheap exit. H07 can make two first commitments together and condition the next pair on the actual signed holdings after both reports. | — |
| H07 / H08 | H07 can turn a B bid off when only the A customer reverses, with both clients still free to trade. H08 has only one contract and no second asset’s covariance exposure. It can privately exchange the one- and two-lot assignments between opposite quotes under the same public history. H07 fixes one affirmative clip per enrollment and quotes one direction per book. | — |
| H07 / H09 | H07 can admit a B purchase alongside an A sale and reject it alongside an A purchase with identical B evidence. H09 never admits a second simultaneous customer. It can alter the opening size on a public disposal outcome that was scored while flat. H07’s fixed clip and current portfolio cannot distinguish those idle histories. | — |
| H07 / H10 | H07 can post a B bid alongside a P1 sale before either fills. A paid B client can justify the pair even though no A spot purchase is possible. H10 instead pays for spot after a confirmed short and can price a second hedge from its own surviving premium. H07 lacks the impact state and H10 lacks an independent B order. | — |

### H08 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H08 / E01 | E01 can expose two distinct marginal limits on the same side. H08 can secretly exchange the larger clip between bid and offer on an identical opening image, with just one limit per side. | — |
| H08 / E02 | E02 can change the intended margin price after a change to the paid opening fee and abandons the target at a fixed age. H08 privately chooses both tickets before either fill and restores the net at the new mark. | — |
| H08 / E03 | E03 can shift a single customer's side by changing the resulting midpoint. H08 can randomize between pairs to balance two possible links between fills and the mark, and both opening tickets can execute. | — |
| H08 / E04 | E04 increases reducing size deterministically at a fixed tick as the position grows. H08 can buy one immediately or post for two from the same flat account in successive realizations of the private draw. | — |
| H08 / E05 | E05 can withhold one side until a reducing fill releases it. H08 can vary both opening sizes before acquiring any inventory and later issues just the reduction required by the two confirmed outcomes. | — |
| H08 / E06 | E06 can change the firm size by inspecting the relative volumes at two occupied prices. H08 can randomize the larger side with identical depths because either side's allocation may reveal the adverse mark. | — |
| H08 / E07 | E07 can remove the endangered quote on learning of a sweep and leave the other live. H08 must conceal its choice and commit both sizes before either order reveals the draw or any trade occurs. | — |
| H08 / E08 | E08 selects the same-price extension using the extra lot's conditional loss alone. H08 can change the bid size when the opposing order changes the likely net close even with the bid's own selection law held fixed. | — |
| H08 / E09 | E09 uses an observed outside sign to translate both reservations deterministically. H08 can choose different pairs on the identical public history to limit the damage from either possible allocation and mark relationship. | — |
| H08 / E10 | E10 can refuse to lead for lack of support behind the improved tick. H08 can move a second lot between opposite orders by a private draw while retaining positive size on both sides. | — |
| H08 / E11 | E11 can decline an inside vacancy known to come from a sweep. H08 can enter both sides without a vacancy and hide which side carries two lots until its opponent is committed to a common law. | — |
| H08 / E12 | E12 uses a reported sign to change the centre as a flag ages. H08 can randomize at a fixed expected mark because the relation of the mark to each side's fills is uncertain. | — |
| H08 / E13 | E13 shifts its quote pair toward an announced level when the marked contract itself is off centre. H08 can exchange the larger bid and offer across draws while every unconditional mark forecast stays fixed. | — |
| H08 / E14 | E14 can make a large earlier buy determine the sole active side. H08 can leave both directions executable and exploits the reduction in the closing order when both sides trade. | — |
| H08 / E15 | E15 opens only one side on a sufficiently large mark discrepancy. H08 can accept that same immediate trade alongside a larger passive order on the other side, with a single net reduction after the reports. | — |
| H08 / E16 | E16 can move its exposure limit when the middle mark changes on the way to an identical final price. H08 can change which side receives two lots on an identical history through private randomization. | — |
| H08 / E17 | E17 admits one side according to a completed outside pair's timing. H08 can commit both sides before either response and reduce the size of its closing trade when simultaneous opposing allocations partly offset. | — |
| H08 / E18 | E18 can commit one lot against an external sweep whose expected recovery clears costs. H08 can commit three gross lots across the two sides and only then learn how much net exposure requires closing. | — |
| H08 / E19 | E19 can retain both lots through the first release for lack of participation credit. H08 can expose two opposing orders together, net their actual partial fills and close the residual without first counting external trades. | — |
| H08 / E20 | E20 can surrender the second early lot to keep a later order feasible. H08 can award that lot to the opposite side on the same appointment while keeping both limits private until commitment. | — |
| H08 / M01 | Two contracts already held can push the next M01 purchase to the farther level while the sale stays near. H08 starts flat and can privately switch which side gets two opening lots while guaranteeing a score against either selection law. | — |
| H08 / M02 | M02 can improve just the side indicated by a fresh liquidation warning after counting older lots. On Competing exposures a concealed H08 draw changes both prices and sizes, beating even private size choices at publicly fixed prices. | [H08](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#11-neighbours-and-when-to-choose-it) |
| H08 / M03 | At review M03 can spend a cancellation fee to escape a queue reached only by large informed orders. H08 commits its price pair before contact and can split probability across rows whose worst losses come from opposite sides. | — |
| H08 / M04 | Moving a competing lot into a vacant tick changes which sweep can reach the M04 bid. H08 can instead switch a two-lot commitment from bid to offer on identical public depth to protect against the opposite selection law. | — |
| H08 / M05 | M05 reserves enough A2 cash for a deteriorating replacement ask before permitting the local sale. H08 can promise opposite sides together on P1, reserving every possible net short even if its bid never trades. | — |
| H08 / M06 | Swapping reachable demand between equally priced locations can move both M06 quotes to A2. At unchanged demand on a single P1 book H08 can privately choose between taking one primary lot and posting for two, adjusting the opposite offer at the same time. | — |
| H08 / M07 | A rising leader can authorize only a P1 purchase for M07 before the move transmits. H08 can expose both sides in one decision and conceal which price pair it will use until the common selection law is fixed. | — |
| H08 / M08 | M08 can buy or sell solely according to which side collects the announced transfer. H08 commits both sides at once and can vary the chance of a large bid privately even with identical individual fill probabilities across selection laws. | — |
| H08 / M09 | A wider forced-sale ladder raises M09’s two-lot haircut even when entry costs stay fixed. H08 can instead split a three-lot gross commitment asymmetrically across the two sides and owe only a single net close. | — |
| H08 / M10 | A B purchase can make a whole P1 short worth paying for in M10 although the same hedge would lose money on the smaller holding. H08 can expose a P1 offer and bid together from flat and hide which price receives the larger commitment. | — |
| H08 / M11 | M11 can shift a scarce third share between A and B bids when an extra B share becomes more likely to arrive. H08 allocates three lots across opposite sides of one book and can keep the price and size combination private until commitment. | — |
| H08 / M12 | M12 differentiates two flat accounts by whether the next completed pair will secure a cheaper tariff. H08 can quote two different price pairs with identical public history because committing to either one publicly exposes its more vulnerable side. | — |
| H08 / M13 | Holding mean reach fixed, M13 can offer an extra lot when deep sweeps coincide with fewer rival points. H08 can guard against two different couplings by drawing both price and size before anyone learns which side fills. | — |
| H08 / M14 | M14 can prefer silence now to retain one message for the opposite side later. H08 can release the bid and offer together, varying the private price pair to keep either selection law from exploiting a predictable commitment. | — |
| H08 / M15 | M15 can reserve the whole clip for the first arrival by excluding a late customer at the matcher. H08 can promise two lots to one side and one to the other on the same date, drawing the exposed side privately. | — |
| H08 / M16 | M16 can defer a nominated bid until a withdrawal resolves and retry after a confirmed miss. H08 must choose both opening sides before either outcome and can hide a two-lot offer behind a lottery that also permits a two-lot bid. | — |
| H08 / M17 | Changing the order of future resale concessions can change M17’s initial willingness to cross for the entire block. H08 can cover both customer directions in private proportions and avoid a closing trade altogether when allocations cancel. | — |
| H08 / M18 | M18 can join early because a visible bid discourages a rival from arriving before its next bid. H08 needs the joint price draw kept private until the selection law is fixed and can switch sides for the larger clip without any later opening. | — |
| H08 / M19 | M19 can win smaller sweeps by paying for second place ahead of two recent orders at the same price. H08 can hide which price receives two lots and protect against opposite selection signs even when every order has ordinary priority. | — |
| H08 / M20 | M20 can price a second bid from the release time of a cancelled bid whose fills remain unknown. H08 releases opposite sides under one concealed draw and nets actual fills before sending any further instruction. | — |
| H08 / H09 | At fixed public evidence H08 can privately move the two-lot clip between bid and offer before either response. H09 selects one positive size from the public prefix. On Shallow retreat it can switch that size when only the earliest validated idle outcome changes. H08 has no predictor retaining that outcome between appointments. | [H08](../hard/H08-two-sided-quotes-against-one-adverse-joint-law.md#11-neighbours-and-when-to-choose-it) · [H09](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#11-neighbours-and-when-to-choose-it) |
| H08 / H10 | H08 can bind opposite quotes in one private draw and cover just their signed net after both reports. H10 cannot place the covering bid with the initial sale. It can instead hold one spot hedge, attempt an internal reduction and return to spot after a supplier reset. H08 has no intervening hedge or decision on a recovered offer. | — |

### H09 against Easy, Medium and later Hard entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H09 / E01 | E01 sets two simultaneous entry prices, with the outer tranche behind the inner one. H09 prices both opening lots together but can delete the second when prior public exits predict an expensive later reduction. | — |
| H09 / E02 | E02 retains the paid entry price through its search for a profitable offset. H09 updates its next entry limit from the cost of an outside sweep even after a date with no authority to open. | — |
| H09 / E03 | E03 can improve opposite sides at once to influence one user's trade direction. H09 receives a nominated direction and may switch from a two-lot post to a one-lot IOC solely on the public disposal history. | — |
| H09 / E04 | E04 can quote more to reduce an existing position and less to increase it at unchanged prices. H09 can shrink the size from flat when the probability of having to sell the second lot cheaply increases. | — |
| H09 / E05 | E05 uses the last private execution to decide whether the outward side stays blocked. H09 can cut the first opening size after outside liquidity retreats on dates when no private fill was possible. | — |
| H09 / E06 | E06 distinguishes four exit lots split three and one from two and two with identical aggregate predictors. H09 can change the chosen clip on the same present ladder when the first of two earlier public outcomes changes. | [E06](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#11-neighbours-and-when-to-choose-it) |
| H09 / E07 | E07 suppresses the exposed opening until its sweep timer runs out. H09 can admit one lot immediately despite expensive second-lot disposal and revises the forecast even on dates that prohibit entry. | — |
| H09 / E08 | E08 judges a second lot by the adverse response conditional on larger executions. H09 can drop that lot with no change to entry markout because a forecast now makes its second exit expensive. | — |
| H09 / E09 | E09 charges for the innovation in the next trade sign even with no predictable return. H09 can move from a passive pair of lots to a single immediate lot as outside disposal scores change under a constant opening sign. | — |
| H09 / E10 | E10 pays for precedence only with enough depth at the old touch. H09 can halve an immediate order with that depth unchanged after earlier observations make retreat on the second exit more likely. | — |
| H09 / E11 | E11 can restore the former best after verifying an outside cancellation. H09 can learn from an observed deterioration of the second exit on a day when it was never allowed to replace any order. | — |
| H09 / E12 | E12 discounts the drift sign with age and translates both reservations at a fixed clip. H09 can halve an immediate order with the expected mark unchanged when a past label shifts its forecast from 175/512 to 337/512 on Shallow retreat. | — |
| H09 / E13 | E13 can switch its bid and offer levels solely with the announced equilibrium of the mark. H09 can change the first paid order when only the earlier publicly measurable cost of disposing of two lots changes. | — |
| H09 / E14 | E14 predicts future prices using the signed quantity of earlier executed trades. H09 scores the ability to dispose of a second lot even without dealer executions and pays the actual cost only on the outstanding residual. | — |
| H09 / E15 | E15 can continue to seek a replacement at its fee-adjusted mark boundary. H09 can predict a costly second exit before entry but must reduce any remaining lot on the specified second book image even at that cost. | — |
| H09 / E16 | E16 can resize on a change in squared mark variation alone. H09 can select different quantities with the current depth and variation cue held fixed because earlier realized disposal costs changed the predictor weights. | — |
| H09 / E17 | E17 can switch the chosen opening sign on the arrival time of an opposite outside lot. H09 takes the opening direction as given but can change the price and size after an earlier exit observation on an idle date. | — |
| H09 / E18 | E18 prices a reversal of a dated external displacement from the pre-sweep level. H09 can decline the marginal lot because of predicted exit depth even with a fixed expected price move and no sweep at entry. | — |
| H09 / E19 | E19 accrues the right to offer another reducing lot from subsequent external volume. H09 forecasts the second exit cost before opening and must send the remaining reduction at its date even when it is expensive. | — |
| H09 / E20 | E20 can protect capacity for a single later two-lot request at a premium. H09 can avoid a second entry lot to escape a later adverse price on disposal, where the two reduction opportunities each take just one. | — |
| H09 / M01 | At two long lots M01 can preserve room for a more urgent seller by retreating to its farther bid. H09 starts its funded decision flat and can reject the second lot because an earlier public disposal proved costly when the dealer had no order. | — |
| H09 / M02 | A pressure report changes the forced fraction among trades able to reach M02 through a given queue. H09 can keep that queue unchanged and cut the order to one after outside disposal records raise the forecast cost of exiting two. | — |
| H09 / M03 | Turnover ahead of an old bid can make M03 keep its place without paying for replacement. H09 carries a validated forecast across dates with no live order and can demand another tick to insure its second disposal. | — |
| H09 / M04 | A recent depletion raises the chance of losing the vacant price to a rival in M04. H09 can shift from taking two to posting two after earlier exit shortfalls even if the current entry ladder has no gap. | — |
| H09 / M05 | M05 can reject a local purchase when remote bid depth cannot support a timely replacement. H09 can take two contracts on one book and submit the second reduction only after the first receipt confirms a residual. | — |
| H09 / M06 | M06 can move the entire opening to a new site if enough customers can reach it at unchanged prices. H09 can cut an opening from two to one on unchanged entry terms after observing the outside cost of two successive disposals. | — |
| H09 / M07 | Reversing the last B1 innovation reverses the M07 trade while leaving the prevailing B1 quote intact. H09 can keep the entry direction and move from immediate to passive on past public exit outcomes alone. | — |
| H09 / M08 | A late second fill can lose the payment that would have justified a two-lot M08 post. H09 can decline its second lot on evidence of retreat at the second exit, even with every entry lot guaranteed the same terms. | — |
| H09 / M09 | At constant depth M09 can cut from two to one if the second lot would trigger a mandatory sale under ordinary stress. H09 can make that cut with ample equity after observing costly disposals in periods when it carried nothing. | — |
| H09 / M10 | M10 can lower its charge to a B seller because a subsequent whole contract removes common risk. H09 can instead require a better entry for two lots because prior public exits predict a costly second reduction on the same contract. | — |
| H09 / M11 | M11 can bid for two assets at once and reserve the final unit of pooled cash for the better marginal purchase. H09 can suppress the second lot even with cash to spare because the second sale faces a different bid after a retreat. | — |
| H09 / M12 | M12 credits future tariff savings only when its earlier fills put the discount within reach. H09 mixed on Shallow retreat can change from taking two to posting two when only the first public exit outcome changes and the forecast rises from 25/104 to 121/296. | — |
| H09 / M13 | An M13 dealer with no points can double its post when a deep sweep predicts little competition for a reward. H09 can halve its order after learning that a second unit is expensive to liquidate, even after two observation dates with no trades of its own. | — |
| H09 / M14 | A forecast of a dry second window can induce M14 to spend its only message now. H09 can reprice its one chance at the current opening on an earlier disposal outcome and still has a separate instruction for each resulting exit. | — |
| H09 / M15 | M15 can let one early fill stand and prevent a second late fill by its original deadline. H09 can refuse the extra unit from the outset because earlier public evidence raises the expected loss on its separate second sale. | — |
| H09 / M16 | M16 uses three displayed entry quantities to decide whether to defer a nominated lot. H09 can shrink the first funded clip after an older disposal label changes even with the three entry reports fixed and no opportunity to defer. | [H09](../hard/H09-online-insurance-against-a-changing-exit-depth-predictor.md#11-neighbours-and-when-to-choose-it) |
| H09 / M17 | A binding schedule of cheaper later sales can persuade M17 to post today for the whole block and choose its resale clips afterward. H09 can reduce today’s offer to one on an inferred exit shortfall, with no discretion to postpone either required reduction. | — |
| H09 / M18 | M18 can expose a firm order partly to discourage an additional rival before its retry. H09 can change its first funded bid on a disposal observed while it had no authority to display anything. | — |
| H09 / M19 | M19 can spend scarce stake to advance a bid only when a rival’s dated addition is eligible. H09 can improve its entry price on the same queue when older public records lower the predicted cost of selling the second unit. | — |
| H09 / M20 | M20 can decline a replacement because the old transmission may already have committed both cheap exit slots. H09 can price its first bid from past public exits with no unresolved fill, then sell each confirmed lot separately. | — |
| H09 / H10 | H09 changes its first funded size using an exit ladder observed on a date without trading and closes filled units separately. H10 carries no score across visits. On Slow refill it can hedge one of two client shorts, miss the internal reduction and bid again only after the supplier resets. H09 cannot create or trade that response. | — |

### H10 against Easy and Medium

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H10 / E01 | E01 can reserve two sale prices simultaneously against one cap. H10 can sell two at one client limit and split the compensating spot purchase across dates if the first purchase makes the next one dearer. | — |
| H10 / E02 | E02 can stop seeking its margin at the age limit of a single held lot. H10 can hedge just part of a short and wait for a cheaper second purchase after the dealer's first purchase moved the ask. | — |
| H10 / E03 | E03 can bid and offer together to influence the direction of the next trade. H10 can leave a first client sale partly exposed while seeking a later client purchase that would avoid paying the spot supplier again. | — |
| H10 / E04 | E04 can shift size toward a purchase as net shorts increase while leaving its price fixed. H10 can switch from waiting to bidding for another spot lot after supplier recovery with no change in its short or spot holdings. | — |
| H10 / E05 | E05 releases a disabled side only on a sufficient inventory reduction. H10 can reopen a hedge bid when the supplier's premium disappears, even after the intervening client failed to reduce exposure. | — |
| H10 / E06 | E06 underwrites an opening against a hypothetical loss of displayed cover. H10 can actually buy one spot lot against the executed short and postpone the next purchase because its first execution raised the cost. | — |
| H10 / E07 | E07 can cancel after seeing an outside sweep and reopen when a fixed interval passes. H10 can resume spot purchases on a supplier reset after its own execution while client exposure remains unchanged. | — |
| H10 / E08 | E08 can exclude the extra share from an otherwise unchanged quote because of its conditional markout. H10 can keep two in the sale and separately request only one hedge while waiting for offsetting customer flow. | — |
| H10 / E09 | E09 can change the contract purchase limit solely on a new outside trade sign. H10 can change the final spot bid with an identical client history when the price impact of the dealer's own earlier purchase dissipates. | — |
| H10 / E10 | E10 can place a better bid because an older bid will still back the purchase. H10 can buy at a cost to cover the client's short and revisit the same supplier after a failed internal offset. | — |
| H10 / E11 | E11 can restore an inside price vacated without any execution. H10 can raise the supplier's next price only through an actual purchase, then seek an offsetting client before deciding whether to pay it. | — |
| H10 / E12 | E12 translates both prices using the age of an external drift flag. H10 can postpone a spot purchase because a second client could eliminate the exposure before the dealer pays for the remaining hedge. | — |
| H10 / E13 | E13 can act on reversion in the wealth mark even if it has never traded. H10 can act on recovery of the supplier ask after its own purchase without assigning that premium to the stock it holds. | — |
| H10 / E14 | E14 prices projected demand from outside volume after excluding the dealer’s own prints. H10 pays a premium on a later purchase because of the dealer’s own earlier hedge even if the offsetting client never trades. | — |
| H10 / E15 | E15 can open against the current contract mark and seek only the reversing contract trade. H10 can add spot as a paid hedge, try the client offset and buy again on a supplier reset after an unsuccessful offset. | — |
| H10 / E16 | E16 can limit an outright position using three recent contract marks. H10 can vary its next hedge at the same contract marks and holdings because spot supply has recovered from its first purchase. | — |
| H10 / E17 | E17 can reverse the next opening direction after observing a late outside offset. H10 can hedge part of an actual client short and seek the remaining offset from either another customer or the spot supplier. | — |
| H10 / E18 | E18 can buy the first lot after an outside sell sweep and earn on recovery. H10 can delay its second purchase to avoid paying the premium created by its own first purchase and earns nothing by marking up that share. | — |
| H10 / E19 | E19 can make another reduction legal through balanced external prints that add no signed flow. H10 can bid for a spot hedge before any such prints and adjust the next bid on the price impact of its own fill. | — |
| H10 / E20 | E20 can turn down an early lot because it would make later whole-order service impossible. H10 can accept both opening lots and then defer a hedge to give a one-lot offsetting client a chance to trade. | — |
| H10 / M01 | M01 widens the outward price as the remaining room for another contract shrinks. H10 can hold the short and spot counts fixed yet resume a second spot purchase only when the supplier’s earlier surcharge clears. | — |
| H10 / M02 | M02 can improve a bid behind a known volume of older orders when forced sellers become more likely. H10 values a later P1 customer against a spot purchase whose cost depends on the dealer’s own earlier hedge. | — |
| H10 / M03 | The disappearance of older volume can save an M03 order from cancellation while displayed depth stays flat. H10 can let an internal cover bid expire, observe a cheaper replenished ask and then buy the outstanding hedge on another book. | — |
| H10 / M04 | M04 values a new bid between occupied levels by the chance that residual demand reaches it before a competitor. H10 can take a later client’s offer to cover part of an existing short instead of paying for another spot lot. | — |
| H10 / M05 | An A2 sale by M05 uses prefunded shares and can leave the same total stock split differently across locations. H10 buys spot only after selling a contract and can complete a partial hedge if its earlier purchase stops affecting the ask. | — |
| H10 / M06 | A fill on A1 obliges M06 to clear any deviation locally before serving A2. A P1 sale unlocks the first A1 purchase for H10, which can then defer a second purchase when the first raised the ask. | — |
| H10 / M07 | After transmission M07 closes the follower lot without carrying the leader forecast forward. H10 can leave its short open and buy another spot lot after the supply recovers, without a new signal from any leader. | — |
| H10 / M08 | M08 can take two receiving lots before settlement even when only the first passive lot is worth posting. After selling two contracts H10 can buy one spot lot and skip the next if another customer supplies one contract for cover. | — |
| H10 / M09 | A high maintenance requirement can bar M09’s second lot even with a favorable recovery price. H10 can keep two shorts, buy one spot hedge and condition the second hedge on whether its own first execution still affects the cost. | — |
| H10 / M10 | M10 wins its B client test by paying for a whole A hedge against a different asset’s risk. On Slow refill with positive recovery and activity from 5/8 to 7/8 H10 wins by bidding for the missing spot lot after a missed cover, when M10 lacks a fresh primary fill. | [H10](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#11-neighbours-and-when-to-choose-it) · [M10](../medium/M10-whole-lot-factor-hedge-after-an-inventory-fill.md#11-neighbours-and-when-to-choose-it) |
| H10 / M11 | M11 can fund simultaneous A and B bids by shifting cash between them before either seller arrives. H10 must first confirm a P1 sale and can wait out the increase in the A ask caused by its own purchase. | — |
| H10 / M12 | At four settled lots M12 can pay the spread to earn a future fee reduction by completing two more. At unchanged fees H10 can cover one contract with another client, removing the need to buy a second share from a supplier still charging a premium. | — |
| H10 / M13 | M13 can skip a passive lot because points already earned reduce the extra reward from another fill. In H10 a spot execution raises the later ask, so a replenished book can justify a second purchase even after the contract cover fails. | — |
| H10 / M14 | A first miss exhausts M14’s right to send again before the quota resets. H10 can post a second spot bid after a missed contract cover because the residual hedge still matters and the original supplier may have replenished. | — |
| H10 / M15 | M15 can shorten a post to exclude a costly late fill without changing its quantity. H10 can request one spot lot, then decide on another only after reconciling the internal order and observing the remaining supplier premium. | — |
| H10 / M16 | Worsening entry depth can make M16 wait before it has committed any inventory. H10 can delay the second spot purchase because its own first fill raised the ask, leaving the hedge decision open while a customer can still cover one short. | — |
| H10 / M17 | M17 can sell part of its intake early or reserve it for a cheaper disposal date on the same book. H10 can buy spot after a short sale without reducing a single contract and later sell the hedge separately from covering the short. | — |
| H10 / M18 | An untouched M18 post can discourage a rival from replenishing. On Slow refill with activity from 5/8 to 7/8 and positive recovery, H10 wins when untouched posts leave P1 supply unchanged and only the hedge dealer can buy spot again after an executed purchase raises the ask. | [H10](../hard/H10-internalizing-client-inventory-versus-paying-transient-hedge-impact.md#11-neighbours-and-when-to-choose-it) |
| H10 / M19 | M19 can pay to displace recent competing orders even if the resulting post never trades. H10 can bid for a second share after the first purchase’s surcharge clears, with neither trade relying on preferential queue rank. | — |
| H10 / M20 | M20 uses the first send time to size another order before learning whether the original traded. H10 can observe the exact short and hedge balances after the cover window and still reverse its next decision solely on supplier recovery. | — |

### H11 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H11 / E01 | E01 can let a sweep pay two successive prices on one side. H11 commits both lots at one price and can move it two ticks closer to the customer when the rival gains capacity. | — |
| H11 / E02 | E02 can demand a higher resale price after a dearer opening fill until that lot ages out. H11 can change its opening bid on the rival's capacity report, then owes the full reduction at the new book regardless of entry cost. | — |
| H11 / E03 | E03 can improve either or both inside prices and thereby change which side a compulsory customer takes. H11 already knows the side and can induce a rival to switch from waiting behind one lot to stepping ahead of two. | [H11](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#11-neighbours-and-when-to-choose-it) |
| H11 / E04 | E04 can sell two from one long, becoming short at the same reservation. H11 can vary price and size while flat as competing capacity changes, and its only later ticket must stop at flat. | — |
| H11 / E05 | E05 can block a bid one lot inside the cap after a sale while admitting it at the same inventory after a purchase. H11 starts each contest flat and can halve its displayed quantity when the rival gains a lot of capacity. | — |
| H11 / E06 | E06 can trim the opening quantity when the same total exit depth becomes concentrated at one price. H11 has a funded exit for either size and can trim a firm order because a larger display would lose priority to a better reply. | — |
| H11 / E07 | E07 can cancel the exposed post after a sweep and keep the opposite quote. H11 prices the risk of being displaced before sending its only opening ticket and must leave a post firm even when a rival improves. | — |
| H11 / E08 | E08 can retain the first lot on both sides and reject an extra passive lot on its own expected markout. In H11 adding a lot at the same bid can induce an undercut and lose the whole one-lot sale. | — |
| H11 / E09 | E09 can shift both reservations after an outside sign reversal even if its own order missed. H11 can change the mark expected on a filled share at the same direction and customer mix because competing priority screens out small orders. | — |
| H11 / E10 | E10 can spend one tick for precedence only with enough old depth left to cover the lot. H11 can cross a six-tick spread before the rival arrives or compete for the later residual at a chosen inside level. | — |
| H11 / E11 | E11 can restore a tick vacated by cancellation while refusing the identical gap left by a trade. H11 can commit two lots on an intact book before the second dealer decides whether to improve. | — |
| H11 / E12 | E12 discounts an external drift flag through delivery and execution delay to move both prices. H11 takes the authorized side as given and can switch from resting to immediate execution when the rival's capacity doubles. | — |
| H11 / E13 | E13 can shift both quotes toward a public anchor while the book stays centered on the mark. H11 can wait behind a smaller supplier for the large customer's remainder and is already flat when the index resets. | — |
| H11 / E14 | E14 chooses its opening side from two signed trade groups and prices a later change in executable quotes. H11 can commit two lots on an assigned side before the customer size that drives the mark is known. | — |
| H11 / E15 | E15 can withhold a one-lot opening when the opposite price widens the spread at the same favorable ask. At unchanged prices H11 mixed can instead switch from a bid to taking that ask when the other dealer can supply two. | — |
| H11 / E16 | E16 can halve both clips after a larger intermediate mark excursion ending at the same price. H11 can halve one firm offer at unchanged news variance because another supplier can now serve two lots. | — |
| H11 / E17 | E17 can reverse its chosen side when the same opposite trade arrives one slot later. H11 can choose an early execution over competing for the assigned side and has a single backed reduction for every fill. | — |
| H11 / E18 | E18 reads the size of an executed sweep to price a one-lot recovery trade. H11 can post before size is revealed and let a higher-priority rival absorb the first lot, leaving only large orders able to reach it. | — |
| H11 / E19 | E19 can release one share now and another later as outside volume earns resale credit. H11 can change the acquisition price with rival capacity and must close its entire fill at one appointment even without intervening volume. | — |
| H11 / E20 | E20 can take one lot early and still reserve two for a later order requiring enough total depth. H11 has one opening and can prefer a single displayed lot because it makes the rival willing to queue behind it. | — |
| H11 / M01 | With two lots long M01 moves the bid back and can still buy a third. Starting flat on Residual sale, H11 maker cuts its bid from two lots to one when the competing buyer’s cap rises. | — |
| H11 / M02 | M02 can improve just the bid when a forced seller is likely, counting the lots already ahead. At fixed outside depth H11 can induce a rival to bid ahead by displaying a second lot, leaving only large sales to reach it. | — |
| H11 / M03 | M03 can cancel a surviving order when earlier departures have made its rank dangerous. H11 must stand by its first ticket even after an undercut and can offer less at the outset to keep the other dealer behind. | — |
| H11 / M04 | M04 inserts a lot one tick ahead of the second occupied bid and prices the chance of a refill at the best. H11 can improve the best bid and still end up behind a dealer responding to its displayed size. | — |
| H11 / M05 | M05 reserves cash to replace a local sale on a second book and buys there only after confirmation. H11 prices a competing seller on the same book and buys back exactly its own allocation at the reserved close. | — |
| H11 / M06 | M06 can move both quotes to whichever funded venue offers the higher combined gain. On its single book H11 can concede first place to a smaller rival to earn more per lot on the rest of a large trade. | — |
| H11 / M07 | M07 can buy or sell on the same local book according to the last change on B1. With direction fixed, H11 can switch from posting for the later customer to taking the earlier offer when rival capacity rises. | — |
| H11 / M08 | M08 can drop its second passive lot if that lot is unlikely to qualify for a funding payment. Even at zero funding H11 can drop its second lot because a larger display would induce a better competing price. | — |
| H11 / M09 | M09 can restrict entry to one lot when a maintenance check could force liquidation before the recovery. H11 can restrict entry to one with both lots funded because the second lot changes the competing order. | — |
| H11 / M10 | M10 can short two perpetual lots after one spot purchase if its total factor exposure warrants it. H11 can share one large customer with another supplier and must reverse exactly its own fill in the original contract. | — |
| H11 / M11 | M11 can assign the third funded share to either of two simultaneous spot bids. H11 can change the division of one sale by varying a single bid, with the second buyer committing its own funds independently. | — |
| H11 / M12 | M12 can pay for a qualifying round trip when the resulting discount makes later orders more valuable. With fees fixed H11 can sacrifice a second opening lot to preserve priority on the first before either supplier trades. | — |
| H11 / M13 | M13 can add a second lot when large sweeps coincide with low rival scores, even at unchanged reach. H11’s extra lot can provoke a better competing price and cost the first lot its fill. | — |
| H11 / M14 | M14 can reserve its opening message and decide after seeing whether the later book is live. To reach the later customer H11 has to post before seeing the competing dealer’s order. | — |
| H11 / M15 | M15 can sign an early expiry to exclude the remaining lots from a second, more adverse customer. H11 has one passive opening cutoff and can change which order sizes reach it by inducing a rival to trade first. | — |
| H11 / M16 | M16 can defer its first attempt after three depth reports suggest withdrawal before execution. H11 knows the other supplier's capacity and can quote for the two lots left after that supplier wins the first. | — |
| H11 / M17 | M17 can delay or split disposal of an accepted block across several dates. H11 can trim the initial display to discourage an undercut but must close every filled lot together at the reserved appointment. | — |
| H11 / M18 | M18 can deter replenishment with a display that expires untouched, then bid again in the thinner queue. H11 has one opening and can make a rival improve its price instead of waiting behind by doubling the quantity displayed at the same tick. | [H11](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#11-neighbours-and-when-to-choose-it) |
| H11 / M19 | M19 can spend stake to pass recent orders at the same price while older lots stay protected. H11 wins price ties by time and can offer less size to dissuade a later dealer from beating its price. | — |
| H11 / M20 | M20 can resize a replacement before the earlier fill is known and reserve for both tickets. H11 chooses a single firm size that can change the next dealer's quote, then has only a reduction against confirmed fills. | — |
| H11 / H01 | H01 can remove the offer that enlarges a short solely because earlier equity set a higher peak. H11 must cover the short in full and can cut its opening size to keep a second dealer behind it. | — |
| H11 / H02 | H02 can take two after a confirmed miss yet post one after denial of the same trial. H11 gives the next opening decision to a separate supplier whose own profit from following the displayed lot enters our first price. | — |
| H11 / H03 | H03 can reserve two disposal queues against a filled intake and cancel a child to free the last lot for reassignment. H11 commits one opening size before learning how much of one sale a better rival price will intercept. | — |
| H11 / H04 | H04 can choose a new spot side from an earlier tick, public trades or silences and confirmed stock even after a first miss. H11 gets one nominated side and chooses how much to display before the competing dealer prices the same flow. | — |
| H11 / H05 | H05 can pay to ship stock before a sale and lose the sale if credit arrives late. H11 can leave a second lot undisplayed to preserve first place against a rival who would otherwise improve. | — |
| H11 / H06 | H06 can buy spot on the opening basis, then condition the short on actual stock and the announced payment. H11 changes its opening price with the competing supplier’s capacity and restores the resulting fill on the same book. | — |
| H11 / H07 | H07 prices two paying customers together because a second fill can offset risk on the first asset. H11 sizes one ticket to protect its share of a single customer’s order from a competing supplier. | — |
| H11 / H08 | H08 can conceal a draw over opposite orders and pay to close only their net fill under one adverse law. H11 posts openly on one side and can keep priority by cutting a lot that would induce a profitable undercut. | [H11](../hard/H11-pricing-a-firm-quote-against-a-competing-dealer-with-limited-capacity.md#11-neighbours-and-when-to-choose-it) |
| H11 / H09 | H09 can trim an opening after seeing outside depth retreat on dates when it could only observe, then pays separately to close each filled lot. H11 can trim at unchanged disposal terms because a larger display makes it profitable for a rival to move ahead. | — |
| H11 / H10 | H10 can resume hedging after the premium caused by its own spot purchase disappears, even with no new client fill. H11 can induce a rival to bid ahead merely by displaying more, before either supplier has filled. | — |
| H11 / H12 | H12 changes the race to empty either touch by joining or taking, then prices an early reduction from the reported redraw. H11 anticipates another supplier’s decision to move ahead of a firm order and has no discretionary reduction after the sweep. | — |
| H11 / H13 | H13 can reduce one lot before funding because the execution changes the premium payable on the other lot. H11 can shrink the firm display before any trade because it changes whether the next supplier improves or waits behind. | — |
| H11 / H14 | H14 elects a fee currency on each bid and can buy a replacement token before quoting again. H11 uses the competing dealer’s per-lot charge to forecast which displays invite undercutting. | — |
| H11 / H15 | H15 can save a sale allowance until turnover identifies which of its two stocks qualifies for cheap disposal. H11 prices the rival’s opening capacity before committing and cannot direct how the rival deploys it. | — |
| H11 / H16 | H16 may decline the second asset after a purchase and later choose both reversal sizes on a new spread report. H11 prices a rival’s prospective supply before its single commitment and must reverse exactly its allocated lots. | — |
| H11 / H17 | H17 can reserve margin for a later customer whose admission depends on whether the first trade created contracts. H11 prices another supplier’s announced capacity before the first trade because its bid can divert that trade. | — |
| H11 / H18 | H18 controls both bids and pays for both local exits when the seller splits its order. H11 controls one bid and can lose priority when its displayed size makes outbidding it profitable for another dealer. | — |
| H11 / H19 | H19 can take a later ask from a seller who waited after seeing the bid. In H11 a rival buyer can outbid the dealer for that seller’s lots and the dealer has no second opening. | — |
| H11 / H20 | H20 can sell to an independent buyer, count the executed volume and bid again for a newly due child. H11 prices a supplier’s reaction to visible quantity before execution and has only a compulsory close after allocation. | — |

### H12 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H12 / E01 | E01 lets a single sweep reach a second price after the inner lot trades. H12 can keep the first price alive by joining it with two lots and thereby let the opposite queue empty first. | — |
| H12 / E02 | E02 can raise its resale target with the original invoice until the lot ages out. For the same purchase at second 24 and the same exit book, H12 can take the bid or wait according to the first request. | — |
| H12 / E03 | E03 can improve either or both prices and change which way the customer trades. H12 receives an assigned side and can change which queue empties first even on paths where its own post never trades. | — |
| H12 / E04 | E04 can offer two from one long and finish short at an unchanged price. H12 can change its opening role with opposite depth, then every sale following a buy must stop at the original holding. | — |
| H12 / E05 | E05 can refuse a fresh purchase at a holding it would accept coming from below, remembering the last cap reached. H12 can change the exit for identical holdings and fill dates when the first request changes sign. | — |
| H12 / E06 | E06 can cut size when the same exit volume becomes concentrated at one of two prices. H12 has a committed final exit and can join for two when a deeper opposite touch leaves longer for the bid to trade. | — |
| H12 / E07 | E07 can cancel an exposed post after a sweep and preserve its opposite quote. H12 leaves one post firm until the race ends and can use the first request to sell early even after its own purchase ended matching. | — |
| H12 / E08 | E08 can reject just the extra lot at a fixed price because larger customers convey worse news. In H12 adding that lot can prevent the queue from emptying on the first dealer fill and change the resale price for that fill. | — |
| H12 / E09 | E09 can shift both reservations on a reversal of the previous outside trade sign. H12 commits before the first request and can use its direction to time a sale even if that request never prints. | — |
| H12 / E10 | E10 can improve both occupied prices by one tick when enough old depth backs each lot. With the same one lot ahead and the same prices, H12 mixed takes one against a single opposite lot and joins for two against three. | [H12](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#11-neighbours-and-when-to-choose-it) |
| H12 / E11 | E11 can restore a tick lost to cancellation while refusing the same gap left by a trade. H12 joins an occupied price and can change its exit when the emptied queue refills at its old price. | — |
| H12 / E12 | E12 can move both prices by the expected drift left in an aging public signal. H12 can empty the opposite touch before the first request and still use the later direction report to decide how long to hold. | — |
| H12 / E13 | E13 earns on a return of the marked price toward its anchor while carrying a lot. H12 can switch from joining to taking its exit on a refill while the wealth mark stays at par. | — |
| H12 / E14 | E14 can choose a side from two groups of signed outside executions. H12 already has its side when it commits and can wait to sell on a favorable first request even if that request found an empty book. | — |
| H12 / E15 | E15 can decline the same favorable ask when the spread widens at an unchanged mark. H12 can switch from taking that ask to joining the bid when only the ask quantity rises. | — |
| H12 / E16 | E16 can halve both clips after a larger intervening mark excursion ending at the same price. H12 can exchange an immediate lot for a two-lot post at unchanged news variance when the opposite queue deepens. | — |
| H12 / E17 | E17 can reverse its next opening side when a prior opposite trade arrives one slot later. H12 can defer selling the entire purchase after a favorable first request because the last customer is committed. | — |
| H12 / E18 | E18 prices a recovery trade after an outside sweep has displaced the book. H12 can cause the first depletion itself with an immediate buy before any outside arrival. | — |
| H12 / E19 | E19 can release one share now and another later as outside turnover earns credit. H12 can sell both immediately after a refill or offer both after a price drop on the same two opening fills. | — |
| H12 / E20 | E20 can limit its early intake to preserve two lots of room for a later all-or-none order. H12 admits a partial fill of its only opening post and can lose the remaining fill as soon as the opposite side empties. | — |
| H12 / M01 | M01 moves its outward bid back as purchases approach the inventory cap. H12 can switch from taking the ask to joining the bid at the same two-share holding because the deeper ask gives that bid longer to fill. | — |
| H12 / M02 | M02 can price a bid from the expected mix of forced and informed sellers before any trade. H12 can exhaust the offer itself and use the first buyer or seller request to decide when to resell, even if that request never executes. | — |
| H12 / M03 | M03 can keep both early queue places or cancel a vulnerable remainder after turnover. With one lot still ahead of its bid, H12 can switch from taking to joining solely because the offer grows from one share to three. | [H12](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#11-neighbours-and-when-to-choose-it) |
| H12 / M04 | M04 can meet the fifth lot of a sweep in a vacant tick behind the best four. H12 can join a book with consecutive occupied ticks and keep trading possible after the first outside lot leaves. | [H12](../hard/H12-quoting-through-a-race-to-empty-either-touch.md#11-neighbours-and-when-to-choose-it) |
| H12 / M05 | M05 can reject a local bid because it lacks a funded remote sale. H12 can buy the only offer, end the current sequence before any outside trade and resell on the same book after the new prices arrive. | — |
| H12 / M06 | M06 can choose where to quote both sides and stay there while an inventory imbalance persists. On Firm exit H12 maker has one book and one assigned side, joining against three opposite shares but abstaining against one. | — |
| H12 / M07 | M07 can reverse direction when the change on its reference book reverses. H12 starts with a nominated direction and can hold an acquired share after a buy request but immediately resell after a sell request at the same new prices. | — |
| H12 / M08 | M08 can restrict a passive order to one lot because a later fill may miss the funding cutoff. H12 can take a single share on a spot book precisely because it empties the offer and can change the next bid. | — |
| H12 / M09 | M09 can forgo its second lot to survive an interim maintenance test. On Firm exit H12 mixed can sell two endowed shares and repurchase just one before news even when both are available. | — |
| H12 / M10 | M10 can short a different instrument after a spot purchase to remove common factor risk. H12 can offer an acquired share ahead of the new best ask or behind the outside share there, reserving a later sale of any remainder. | — |
| H12 / M11 | M11 can divide three funded shares between two concurrent bids against separate sellers. H12 can add two shares to one bid to keep that queue alive when the first seller removes the outside lot. | — |
| H12 / M12 | M12 can accept a losing round trip to secure a fee discount on later trades. In H12 the first lot taken can change the next available price by exhausting a queue even when fees never change. | — |
| H12 / M13 | M13 can vary the second lot with the share of a reward pool it expects on a large sweep. H12’s second posted share can keep the bid alive after the first fills, changing the resale price even if that second share never trades. | — |
| H12 / M14 | M14 can save a submission for a second opening after seeing a forecast of book availability. H12’s later slots are for restoration only, so a dealer that passes up the initial join cannot bid after the opposite queue empties. | — |
| H12 / M15 | M15 selects a signed expiry that can exclude a later customer. H12 keeps the same deadline and can end matching earlier with an immediate purchase of the last offer or postpone depletion by posting extra size. | — |
| H12 / M16 | M16 can wait for reliable depth after filtering three earlier reports. On Fast refill H12 taker buys the single offer but declines at depth three, since buying one there would leave the opposite queue alive. | — |
| H12 / M17 | M17 prices an entire block from the schedule of later disposal costs. H12 can take one of three available shares and use the first subsequent request to decide whether to return it before news. | — |
| H12 / M18 | M18 can deter a later addition and improve a new order’s place after expiry. H12’s untouched bid can reverse which side empties first with the very same outside orders and no second opening. | — |
| H12 / M19 | M19 can spend stake to move ahead of recent rivals at an unchanged price. H12 joins behind the original share and can improve its chance of trading simply because the opposite touch takes longer to empty. | — |
| H12 / M20 | M20 can send a replacement while earlier fills remain uncertain. After two confirmed purchases and a first sell request, H12 mixed can join the new offer on a downward shift and sell immediately on a refill. | — |
| H12 / H01 | H01 can meet a service obligation early and cut a later size at a higher recorded equity peak. H12 changes the opening role at a fixed rank when extra opposite depth gives a posted lot longer to trade. | — |
| H12 / H02 | H02 buys evidence with a first quote and can open a larger position after a confirmed miss. H12 has no second entry and uses the first request and new touch to price the disposal of its actual fill. | — |
| H12 / H03 | H03 can send two disposal orders to separate books against an all-or-nothing intake and cancel either survivor. H12 can acquire just one of two posted shares when depletion of the opposite touch cuts off further fills. | — |
| H12 / H04 | H04 may reverse its intended trading side as local trades and silences change the forecast of a spot price. H12 takes a nominated side and can end the race immediately by buying the last offer. | — |
| H12 / H05 | H05 pays for delivery to make stock eligible for a local sale and may miss both customers in transit. H12 can buy the last offer and choose a sale price once it sees whether the offer refilled or moved. | — |
| H12 / H06 | H06 can withhold the short leg of a funded spot purchase after seeing the payment terms. H12 can withhold an early resale after seeing the first request and where the book reopened. | — |
| H12 / H07 | H07 can change its first quote when a paying customer on another asset offers a useful covariance offset. H12 can change from taking to joining when only the number of shares on the opposite side increases. | — |
| H12 / H08 | H08 privately draws opposing orders and saves the closing ticket if their fills offset. H12 commits one side, lets its added shares delay depletion and can reduce at a new price once the old orders expire. | — |
| H12 / H09 | H09 can drop its second opening lot after observing the cost of outside exits on earlier dates. H12 can join with two at unchanged rank when a deeper offer makes it less likely that buying pressure stops the bid from trading. | — |
| H12 / H10 | H10 can wait for a hedge premium caused by its own purchase to decay before buying again. H12 can alter the next executable price with an unfilled bid that keeps the bid queue alive until the offer empties. | — |
| H12 / H13 | H13 may sell one contract before a fixing to alter funding on another. H12 can join with two shares after the bid empties or sell both immediately after a refill at the same reference mark. | — |
| H12 / H14 | H14 may buy a fee token between customer bids to preserve a cheaper payment choice. H12 can only sell after its opening purchase and can choose the resale price after the first depletion. | — |
| H12 / H15 | H15 can defer assigning a scarce sale permission until it knows which asset qualifies. H12 can spend the opening opportunity taking the last opposite lot and price its sale from a book that this trade helped reset. | — |
| H12 / H16 | H16 may bid again on a new relative price after a miss or choose two reversal sizes after a completed pair. H12 has one opening and decides how much of its partial fill to reverse when the queue race ends. | — |
| H12 / H17 | H17 can expand after a first fill if the updated market-wide contract count leaves enough margin. H12 can only unwind and may wait for the last exit when the first request predicts a favorable move. | — |
| H12 / H18 | H18 can display more than the seller owns by funding bids on both routes and letting the seller choose a split. H12 sizes a single bid to determine how many removals it takes to empty that side. | — |
| H12 / H19 | H19 can follow its expired bid with a purchase from a customer who preferred waiting. H12 can exhaust the last offer and use the first outside request to decide whether to resell early. | — |
| H12 / H20 | H20 can use a funded sale to free space for another purchase when gross volume triggers a new child. H12 can join a replenished touch to resell and every subsequent trade must shrink the opening deviation. | — |

### H13 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H13 / E01 | E01 lets a sweep reach two successively dearer tranches. H13 offers a block at one price and includes the entire fill in the funding calculation on whatever it keeps. | — |
| H13 / E02 | E02 can raise its resale target with the original invoice until a deadline. On two purchases of the same size, price and age, H13 maker can offer one early or wait because the funding sample contains different earlier volume. | — |
| H13 / E03 | E03 can move both inside prices to redirect a compulsory customer from buying to selling. H13 has an assigned side and can pass an immediate two-lot trade when the prior volume makes carrying it too expensive. | — |
| H13 / E04 | E04 can sell through flat at the same reservation when its long position rises. H13 can halve the bid while still flat and every later sale must reduce the confirmed purchase. | — |
| H13 / E05 | E05 can bar a fresh bid after leaving the upper inventory limit until enough has been sold. H13 starts each visit flat and can change how much to buy with the weight of a single earlier trade. | — |
| H13 / E06 | E06 can cut its order when a fixed amount of exit depth shifts from two equal levels to one large and one small level. H13 has a funded final exit and can cut size at identical depths because more contracts traded before its opening. | — |
| H13 / E07 | E07 can cancel a live bid and protect its opposite quote after a sweep. H13 leaves its single offer firm and counts only actual matches when computing what it owes at funding. | — |
| H13 / E08 | E08 can refuse the extra lot at an unchanged price because only larger customers reach it. H13 can refuse a second lot even when the same customer would fill one or two with equal probability. | — |
| H13 / E09 | E09 shifts both reservations with the last outside sign even on a miss. H13 can change from taking two to posting two when the printed quantity rises at an unchanged price on the same assigned side. | — |
| H13 / E10 | E10 can improve each backed price by one tick and still leave old depth available for an offset. H13 can improve by two ticks and value a subsequent sale by the funding it saves on the other contract. | — |
| H13 / E11 | E11 restores an inside price lost to cancellation and refuses the same gap left by a trade. For H13 a canceled lot contributes nothing to the premium and a matched lot can change the bill even after depth is restored. | — |
| H13 / E12 | E12 moves both quotes as a directional flag loses predictive value with age. At the same release time H13 taker can buy two or stand aside on identical prices according to the weight of the earlier print. | — |
| H13 / E13 | E13 can hold a lot to earn the return of the wealth mark toward its anchor. H13 settles funding before the mark changes and can reduce the debit on one lot by selling another. | — |
| H13 / E14 | E14 chooses a side from two groups of signed outside trades and discards a group containing its own fill. H13 must include its own actual fills in the premium and can choose an exit that changes the next payment. | — |
| H13 / E15 | E15 can refuse an unchanged favorable ask when the spread widens. H13 can refuse the same ask with both prices and the mark fixed because an earlier eight-lot trade leaves the funding charge at its cap. | — |
| H13 / E16 | E16 can halve both clips after a larger intervening mark excursion ending at the same price. H13 maker can halve a two-lot order at unchanged mark history and news variance when earlier sample volume rises. | — |
| H13 / E17 | E17 can reverse its next opening side when a previous opposite trade arrives one slot later. H13 can let both contracts on the assigned side pass through funding or close one early to change the bill on the other. | — |
| H13 / E18 | E18 uses the prints of a sweep to price a return from the displaced book. H13 can switch its opening role after the visible book has been fully replaced because the earlier volume still enters the premium. | — |
| H13 / E19 | E19 can release both lots on eight outside lots traded after acquisition. H13 can sell one before any such turnover and lower the funding charge on the remaining contract. | — |
| H13 / E20 | E20 can take one early to preserve room for a later two-lot order. H13 can take one and close it before funding, after which no second intake is allowed and the changed fixing applies to zero holdings. | — |
| H13 / M01 | M01 moves a further buy back at two lots and keeps the sale near. H13 starts flat and can move a two-lot buy from the ask to a passive bid because the same prior trade price now carries eight lots of weight. | — |
| H13 / M02 | M02 prices a bid from the chance of a forced sale among orders that reach it. H13 can change its bid at unchanged customer probabilities because the price of a completed purchase enters the funding bill. | — |
| H13 / M03 | M03 can cancel a bid after inspecting its earned place. H13 maker can post the same two lots at the same tick on both histories and offer one back before funding only after eight earlier lots. | — |
| H13 / M04 | M04 places a backstop in the vacant tick behind an occupied best. H13 improves the best price inside the spread and can choose between two improvements as the cost of carrying a filled lot changes. | — |
| H13 / M05 | M05 uses the executable sale price and depth on the second book to cap a local buy. On Early buyer H13 taker buys and resells one contract on the same book before the payment. | — |
| H13 / M06 | M06 can move its next commitment to a different book when both are free. On Wide concession H13 mixed buys at the same passive price for either volume but crosses to reduce only after the larger print. | — |
| H13 / M07 | M07 can reverse the opening side when the last change on the related book reverses. H13 has an assigned direction and can switch execution role without any change in either the mark or the provisional rate. | — |
| H13 / M08 | M08 chooses the receiving side from a final fixing and can limit the second passive lot because it may arrive late. H13 can buy two on the paying side and sell one early to change the debit on the other. | [H13](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#11-neighbours-and-when-to-choose-it) |
| H13 / M09 | M09 can refuse the second lot to preserve access to a later sale after a maintenance test. H13 maker on Early buyer cuts two to one when the earlier volume rises to eight even with both lots fully funded. | — |
| H13 / M10 | M10 can leave the acquired asset in stock and short a different contract against it. H13 can reduce one of its two contracts in the next sample and pay a revised rate on the remaining contract. | — |
| H13 / M11 | M11 can divide its purchasing power between two concurrent bids. H13 can use the entire clip on a single holder and decide whether to offer one contract back after the first volume report closes. | — |
| H13 / M12 | M12 can complete a costly round trip to earn a cheaper fee tier later. H13 can change the current payment through a partial sale while the remaining lot is still held and all execution fees stay fixed. | — |
| H13 / M13 | M13 values a second passive lot from competing points in a shared reward pool. H13 taker can incur a funding debit on two lots after an immediate purchase even when there are no reward points. | — |
| H13 / M14 | M14 can save its last message for a second opening. H13 cannot enter after a first miss, and a later message can reduce the existing position and alter the bill on the residual. | — |
| H13 / M15 | M15 can exclude late sellers by changing the opening expiry. H13 uses the same expiry delay on both histories and can remove one unit from the eligible balance by a second trade before funding. | — |
| H13 / M16 | M16 uses three earlier reports to decide whether to wait for firmer depth. H13 taker on Thin sample buys two after one prior lot and passes after eight at unchanged immediate depth and survival probability. | — |
| H13 / M17 | M17 can take four and reduce two at each of two interim dates when early sales are cheap. H13 has one interim sale of one lot, whose price can change the subsequent payment on the lot held back. | [H13](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#11-neighbours-and-when-to-choose-it) |
| H13 / M18 | M18 can deter a competing order with displayed depth even if its own bid expires untouched. An unfilled H13 bid contributes zero to the sample, while an actual trade changes the payment calculation. | — |
| H13 / M19 | M19 can buy a better place among recent orders without moving its quoted price. H13 maker on Thin sample improves the touch by one tick and prices the resulting trade into the open premium. | — |
| H13 / M20 | M20 can replace an order before its final fills are known. H13 requires the confirmed entry size and matching signed sample total before the second release can offer a single reducing lot. | — |
| H13 / H01 | H01 can reduce the next offer after losing a gain on an earlier equity statement. H13 can change its first price at unchanged equity when the same opening premium comes from a different number of executed lots. | — |
| H13 / H02 | H02 may use a denied probe and an eligible miss to choose different new orders. H13 prices an already reported trade quantity and cannot acquire a contract after a missed opening. | — |
| H13 / H03 | H03 can split a confirmed intake across two queues that may both trade before the deadline. H13 can sell one contract to a single early buyer and thereby change the funding due on the other. | — |
| H13 / H04 | H04 can change the side of its next trade as local prices and customer prints reveal a temporary displacement. H13 receives the side and uses a public price subtotal to value the funding cost of each possible fill. | — |
| H13 / H05 | H05 pays to deliver stock before it can accept a customer at the receiving location. H13 can carry a contract through funding or offer it back before the next price sample closes. | — |
| H13 / H06 | H06 can buy the underlying before the announced fixing makes it worthwhile to open a matching short. H13 can open an outright long and its trade changes the fixing itself. | — |
| H13 / H07 | H07 can price the first client's order using the chance of a paid offset on another asset. H13 offers an offset on the same contract because a sale can lower the next charge on the remaining position. | — |
| H13 / H08 | H08 can privately randomize a pair of opposing orders and let the two fills offset. H13 takes one assigned side and prices a reduction only after the actual intake enters the funding sample. | — |
| H13 / H09 | H09 can tighten a size limit after observing earlier disposal costs even while abstaining. H13 can change the opening role on the current sample's volume with the same quoted premium and exit depth. | — |
| H13 / H10 | H10 can buy again after its first hedge has stopped making the supplier expensive. H13 can sell one contract before funding to lower the amount due on another without changing any later execution price. | [H13](../hard/H13-supplying-perpetual-liquidity-when-trades-enter-the-funding-premium.md#11-neighbours-and-when-to-choose-it) |
| H13 / H14 | H14 can replenish a scarce fee asset before bidding again. H13 cannot bid again after a purchase and can change its bill through the price and execution of a genuine resale. | — |
| H13 / H15 | H15 can reserve a shared disposal allowance until it sees which of two names qualifies. H13 prices one early disposal by how it changes the payment on contracts left for the fixing. | — |
| H13 / H16 | H16 can attempt a new entry after a miss or reverse two positions as the relative price recovers. H13 must reduce any filled position on the original contract and cannot retry a missed intake. | — |
| H13 / H17 | H17 may add a second contract when a transfer leaves the market-wide count low enough. H13 can only reduce and prices an early sale by its effect on the funding bill even with ample margin. | — |
| H13 / H18 | H18 can improve two separate bids before a customer chooses how to divide its order. H13 posts a single size that trades in full or expires and enters the volume-weighted sample only on execution. | — |
| H13 / H19 | H19 may buy later from the customer who preferred posting to hitting its bid. H13 can only reduce after a successful opening and an early sale changes the charge on any surviving contracts. | — |
| H13 / H20 | H20 can sell to make room for a new purchase when turnover releases another child. H13 can use a sale to change the funding price on contracts already held and cannot purchase again. | — |

### H14 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H14 / E01 | E01 lets the same sweep pay two different prices. H14 bids at one price per seller and can pay cash on the first pair to keep both fee tokens for the second. | — |
| H14 / E02 | E02 can raise a resale target with the opening invoice until its deadline. H14 sells both purchases together at the revised book and can replace a fee token before the second seller arrives. | — |
| H14 / E03 | E03 can improve both sides to redirect a compulsory customer. H14 faces two sellers in succession and can change how it pays the first at identical bid price and size. | — |
| H14 / E04 | E04 can sell through flat by changing size alone. H14 can halve a later purchase at the same stock holding when its fee token bid misses and can sell only owned shares. | — |
| H14 / E05 | E05 can bar a new purchase until inventory falls through a release threshold. H14 can restore the larger bid while still holding all the stock by buying one unit of the fee currency. | — |
| H14 / E06 | E06 can cut size when the same exit depth is split less evenly between prices. H14 can restore a two-lot bid at unchanged exit depth when the separate conversion order fills. | — |
| H14 / E07 | E07 can cancel one exposed quote after an external sweep. H14 leaves the conversion bid firm through its deadline and can switch the next purchase to a cash fee after a miss. | — |
| H14 / E08 | E08 can discard the extra lot because only larger orders reach it. H14 can buy one to preserve a fee token even when the seller would fill two with the same probability. | — |
| H14 / E09 | E09 can change both reservations on a reversal of the last outside sign. H14 faces the same selling direction twice and can change the second bid price after a confirmed token purchase. | — |
| H14 / E10 | E10 spends one tick for precedence if enough of the original queue remains to back its size. H14 can improve by two ticks and reserve two fee tokens against the resulting single order. | — |
| H14 / E11 | E11 can restore a tick lost to cancellation while ignoring an identical gap left by a trade. H14 can change its next order after a token fill even with the entire stock book unchanged. | — |
| H14 / E12 | E12 can shift both prices as an older direction signal loses predictive value. H14 can switch from taking to posting a replacement token when its price rises at the same appointment. | — |
| H14 / E13 | E13 can profit by holding inventory as the marked price returns to an anchor. H14 can buy a fee token above its constant mark to make a two-lot purchase possible on cheaper fee terms. | — |
| H14 / E14 | E14 selects a side from two groups of outside volume and removes own participation from the signal. H14 can change the second bid size on its own settled conversion alone. | — |
| H14 / E15 | E15 can decline an unchanged favorable ask when the spread widens. H14 can take one or two at the same ask and spread depending on how many fee tokens settled. | — |
| H14 / E16 | E16 can halve a clip after an intervening mark excursion. H14 can double its second bid at unchanged variance when a refill leaves enough tokens to pay the entire fee. | — |
| H14 / E17 | E17 can reverse its chosen side when a previous opposite customer arrives one slot later. H14 faces only sellers before the stock revision and can buy back a token even when declining the second seller. | — |
| H14 / E18 | E18 prices a recovery trade after a sweep displaces the stock book. H14 can cross a separate book to replace a spent fee unit with no stock sale or reversal of the stock price. | — |
| H14 / E19 | E19 waits for outside turnover before releasing an acquired block in parts. H14 can add to the block after buying a fee token and then owes one complete sale regardless of outside volume. | — |
| H14 / E20 | E20 may sell short to a buyer and can preserve room for a later whole order. H14 starts with no stock and can change the second purchase from one to two solely on settlement of a fee token. | — |
| H14 / M01 | M01 moves its outward bid back when a third purchase would exhaust its inventory allowance. H14 maker can move the next bid nearer at unchanged stock of two because a separate purchase has supplied the fee unit. | — |
| H14 / M02 | M02 can improve a bid when more sellers reaching it are forced traders. With customer behaviour fixed H14 mixed can move from a cash fee to a token fee as the chance of a cheap replacement rises. | — |
| H14 / M03 | M03 can preserve an older order's place through a review. H14 starts each bid with clear priority and can offer two farther away after a failed token purchase or one nearer after a fill. | — |
| H14 / M04 | M04 intercepts the part of a sweep that reaches behind the best price. On Balanced fees H14 maker improves the bid by one tick and pays cash for two shares after spending both tokens and failing to replace one. | — |
| H14 / M05 | M05 sells an equivalent share remotely to offset a local purchase. H14 can buy a different asset after a stock fill, restoring a fee unit while keeping the full stock position exposed to news. | — |
| H14 / M06 | M06 can switch the next customer commitment between two locations for the same asset. H14 cannot send its stock customer to the conversion book, where a bid replenishes the means to pay the next fee. | — |
| H14 / M07 | M07 uses a move on the related book to set the direction of a new trade. On Scarce refill H14 mixed can cross to buy a fee unit at three or post at five while the stock bid remains a purchase. | — |
| H14 / M08 | M08 counts the eligible position at a later funding cutoff. H14 gives up one D per matched token-paid share even if the entire position is sold before the hourly service ends. | — |
| H14 / M09 | M09 can decline the second lot because of an interim maintenance test. H14 mixed can take one instead of two after the conversion misses despite ample cash for either purchase and no margin test. | — |
| H14 / M10 | M10 can hedge a purchased share by shorting a contract with a common price factor. H14 can pay three to replace a fee unit marked at four, leaving all acquired shares subject to the same later revision. | — |
| H14 / M11 | M11 allocates scarce cash between two simultaneous customer bids. H14 can fund both stock purchases in cash but has to choose which trade merits the two tokens when at most one can be replaced in between. | — |
| H14 / M12 | M12 can pay for a qualifying round trip to cut the next tariff. H14 can pay the higher cash charge now to preserve both fee units for the next customer without any change to the tariff schedule. | [H14](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#11-neighbours-and-when-to-choose-it) |
| H14 / M13 | M13 can raise its second bid size when larger sweeps coincide with fewer competing reward points. H14 can raise its second bid size on an actual token receipt with no reward payment or change in sweep demand. | [H14](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#11-neighbours-and-when-to-choose-it) |
| H14 / M14 | M14 can withhold an order to preserve the last message. H14 has a fresh submission at each date but spending two fee units can still prevent another two-lot token election. | — |
| H14 / M15 | M15 extends an order to include a later seller when the additional lots pay for their selection risk. H14 keeps the expiry delay fixed and can change the next seller's price and fee asset after a conversion miss. | — |
| H14 / M16 | M16 filters earlier depth reports before deciding whether to wait for a later entry. H14 can use the delivered conversion price to choose immediate or passive replenishment after the first customer has traded. | — |
| H14 / M17 | M17 can commit to four lots and sell two before the next mark change. H14 may add stock at a second bid, yet the only intervening purchase is for a missing fee unit and leaves all stock exposed. | — |
| H14 / M18 | M18 can post early to discourage a competing addition without trading. A missed H14 replenishment spends a ticket and supplies no fee unit, so even the second customer's bid size can change. | — |
| H14 / M19 | M19 spends stake for a better place among recent arrivals. H14 reserves tokens to pay for matched shares at an already clear price and releases the full reservation on expiry without a fill. | — |
| H14 / M20 | M20 can replace an order before its prior fills are confirmed. H14 requires the actual token receipt before increasing a second token-paid bid from one lot to two on Scarce refill. | — |
| H14 / H01 | H01 can size a later offer from the earlier equity peak even after inventory returns to zero. H14 can cut its second bid when a failed conversion leaves too few tokens for its preferred fee election. | — |
| H14 / H02 | H02 uses a small first order to learn what a later contract is worth. H14 can buy a fee unit between independent stock customers and changes the second size when that unit arrives. | — |
| H14 / H03 | H03 can split sales of one intake across independent queues and cancel an unneeded remainder. H14 can pay cash on the first purchase to save both fee units for a second customer. | — |
| H14 / H04 | H04 can reverse direction when local trades change its estimate of a temporary price distortion. H14 has two buying opportunities at known discounts and can bid more when a fee unit becomes available. | — |
| H14 / H05 | H05 can deliver an owned share to the location that needs it, with no use of that share in transit. H14 buys a different asset that can be surrendered for fees on the next stock order. | [H14](../hard/H14-paying-trading-fees-from-a-scarce-second-currency.md#11-neighbours-and-when-to-choose-it) |
| H14 / H06 | H06 can match an acquired share with a short contract eligible for funding. H14 can spend a fee token to acquire a share and replace that token while keeping the full stock exposure. | — |
| H14 / H07 | H07 can choose one customer's price for the offset offered by another asset's customer. H14 can buy a replacement token to support a larger bid even though the token offsets none of the stock's price risk. | — |
| H14 / H08 | H08 commits two opposing prices privately and can save an exit when both trade. H14 buys twice on the same side and may replenish the fee wallet after learning whether the first bid traded. | — |
| H14 / H09 | H09 can cut the opening size after recording earlier costly exits even on dates when it stayed flat. H14 can cut the next bid because one missed token purchase leaves only one payable fee unit. | — |
| H14 / H10 | H10 can wait for the surcharge caused by an earlier hedge purchase to decay before buying more. H14 can take a cheap fee unit or post for a costly one while the stock exposure stays unchanged. | — |
| H14 / H15 | H15 keeps a disposal permission available for whichever asset qualifies later. H14 can buy back a spent fee unit on a separate book before choosing the next payment currency. | — |
| H14 / H16 | H16 can abandon the other leg after a first purchase and later reverse two stocks at a changed relative price. H14 can make both stock purchases without a token conversion by paying cash. | — |
| H14 / H17 | H17 can admit another contract when a transfer leaves the market-wide margin requirement low. H14 can restore a two-lot fee election by purchasing one missing token before the second order. | — |
| H14 / H18 | H18 funds both bids before a seller chooses how to divide one order. H14 waits for the first receipt and any token purchase before quoting to an independent second seller. | — |
| H14 / H19 | H19 prices the chance that the same customer will wait and post an offer. H14 may pay cash to preserve both tokens for the next customer even after the first has traded in full. | — |
| H14 / H20 | H20 may sell stock to make room for another purchase triggered by turnover. H14 keeps all shares until after the second bid and can restore payment capacity by buying a fee token. | — |

### H15 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H15 / E01 | E01 can let one sweep reach two prices on a single asset. H15 bids once in each of two assets and can reserve the last sale for whichever holding earns a cheaper exit. | — |
| H15 / E02 | E02 can raise a resale target when the original invoice rises. H15 can delay selling the same two A lots at the same age and purchase price because a B purchase also filled. | — |
| H15 / E03 | E03 can move both inside prices to change which side a customer takes. H15 receives two independent sellers and can pay the ask on one book when the desk gains another sale. | — |
| H15 / E04 | E04 can reverse a long position through flat by offering more at the same price. H15 sells only actual holdings and can withhold a sale of B when it has also acquired A. | — |
| H15 / E05 | E05 can withhold a purchase until a previous high inventory has fallen through a second threshold. H15 can enlarge its opening commitment from flat when a second sale is authorized. | — |
| H15 / E06 | E06 insures the exit against losing the larger of two visible levels. H15 can route the last permitted sale to B and sell A at a steeper discount later even though both books have firm exit depth. | — |
| H15 / E07 | E07 can cancel a live quote on one side after a sweep. H15 leaves each bid firm and can postpone both sales after seeing both fills even when each book separately permits one. | — |
| H15 / E08 | E08 can decline a second lot that only larger customers would reach. H15 can buy two A but just one B because the holdings compete for the same later sale even when each seller fills its bid in full. | — |
| H15 / E09 | E09 can shift both reservations when the last outside trade reverses sign. H15 faces sellers in both books and can switch from posting for A to taking A on a larger sale allowance alone. | — |
| H15 / E10 | E10 can spend a tick to lead when enough old depth backs its order. H15 can cross for two A while posting for B and then use the cheaper sale for one B if its turnover qualifies. | — |
| H15 / E11 | E11 can restore a price lost to cancellation and refuse a matching gap left by a trade. H15 can switch the next sale from A to B when only the identity of the high-turnover book changes. | — |
| H15 / E12 | E12 can move both prices as a delivered drift signal ages. H15 can hold B through news at the same release time and current mark to keep open an opportunity to sell A. | — |
| H15 / E13 | E13 can earn by holding a position while the mark returns toward its anchor. H15 can hold both names through independent news to sell whichever gains access to the smaller discount. | — |
| H15 / E14 | E14 selects a side from signed external volume that predicts further trading. H15 can assign the same remaining sale to A or B at unchanged combined turnover because only one name qualifies. | — |
| H15 / E15 | E15 can refuse an unchanged favorable ask when the local spread widens. H15 can accept the same ask at unchanged spread and mark when an additional sale becomes available across the books. | — |
| H15 / E16 | E16 can cut both clips after a larger intervening mark excursion. H15 can withhold an immediate A sale at unchanged A inventory and variance when a B fill creates a competing use of the allowance. | — |
| H15 / E17 | E17 can reverse its next opening side when a previous opposite trade arrives late. H15 can hold both purchases for one later sale and use a separate buyer for the other asset. | — |
| H15 / E18 | E18 prices a one-lot recovery after an external sweep displaces the book. H15 can sell B at its current mark after high turnover even if A alone rose on the intervening news. | — |
| H15 / E19 | E19 can release both lots of one asset on eight outside lots. At the same B turnover H15 can sell B early if only B filled or wait if A also filled, then use the last sale on either asset. | — |
| H15 / E20 | E20 can take one lot early to preserve room for a whole later purchase. H15 can acquire both assets at once and delay assigning the last sale until one book qualifies. | — |
| H15 / M01 | M01 backs off a further purchase when it would exhaust the position allowance. On Expensive residue H15 can improve its A bid from a far post to an immediate buy while still flat because it has permission for a second inexpensive sale. | — |
| H15 / M02 | M02 prices the chance that a seller reaching its bid is a forced trader. H15 can take two A when their adverse revision is unchanged because one can leave before news without exhausting the desk's sale allowance. | — |
| H15 / M03 | M03 can cancel a bid after inspecting its earned queue place. H15 bids inside the spread and can withhold an eligible sale on one book even with a guaranteed buyer, saving the permission for later. | — |
| H15 / M04 | M04 places a bid in a vacant tick behind the best and buys only after earlier depth is consumed. H15 can improve both best bids and reserve the last permitted sale for whichever book later qualifies. | — |
| H15 / M05 | M05 can restore exposure with a remote sale of the same asset. H15 can redirect a sale authorization between books but cannot use the sale of A to close an obligation in B. | — |
| H15 / M06 | M06 selects one venue for a customer commitment in a single deliverable. H15 can accept both customers, sell one A early and leave the remaining sale authority unassigned across the two different assets. | — |
| H15 / M07 | M07 can use a change on a second book to reverse the customer side. H15 has two sellers and can alter its opening price on A with no predictive price relationship between the names. | — |
| H15 / M08 | M08 can trim an order because a second late fill may miss funding. H15 can trim a B bid before any turnover report because adding two B would compete with A for the same later sale. | — |
| H15 / M09 | M09 may reject a second lot when a maintenance test threatens its resale. H15 may have cash for all four lots yet take only two A and bid for one B because of later disposal costs. | — |
| H15 / M10 | M10 can offset an acquired lot with a short position in a related contract. H15 buys from two sellers, keeps both positive positions exposed to independent news and can sell only one name at the second program date. | — |
| H15 / M11 | M11 can move opening cash to B when its cheaper ask makes an extra bid worthwhile. H15 has separate, fully funded accounts and can defer assigning the last sale until the eligible name is known. | [H15](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#11-neighbours-and-when-to-choose-it) |
| H15 / M12 | M12 can accept an expensive round trip because its own volume earns a lower fee. H15 excludes its trades from qualifying turnover and consumes one unit of the common allowance on an early sale. | — |
| H15 / M13 | M13 can earn a larger cash reward when rival points are scarce. On the second H15 report four outside lots qualify one name for up to two sales while the other name must use the costly closing book. | — |
| H15 / M14 | M14 can save a message for a later opening in one contract. H15 receives fresh message capacity on both books yet one earlier sale can leave room for just one inexpensive sale across them. | — |
| H15 / M15 | M15 can extend a bid to catch a later seller. H15 uses the same expiry delay for every order and can postpone an authorized sale even though the first buyer would certainly take it. | — |
| H15 / M16 | M16 infers how likely depth is to disappear before entry. H15 can choose which stock to sell after receiving the actual turnover totals, paying for a later outside sale in the other name. | — |
| H15 / M17 | M17 prices one whole block using three announced disposal costs. H15 can cross for two A and post for one B, then sell one A before news and reserve the other unit for either asset. | — |
| H15 / M18 | M18 can use a displayed order to discourage replenishment. H15 cannot affect the future turnover draw through its bid, but buying both stocks gives it a potential sale on either report. | — |
| H15 / M19 | M19 can buy precedence among recent orders at the same price. H15 already has a firm buyer at each eligible sale price and cannot pay for a third unit of program authority. | — |
| H15 / M20 | M20 sizes a replacement before the old fills are known. H15 waits for both purchase reports before assigning the first reductions and reserves their combined size against one allowance before sending either sale. | — |
| H15 / H01 | H01 can limit a later offer after a fall from an earlier equity high. H15 changes the price of the first A bid when an extra sale is authorized, with both account balances unchanged. | — |
| H15 / H02 | H02 can price a larger second order after learning why the first one failed. H15 commits both purchases before either receipt and uses the filled quantities to decide which sales can wait. | — |
| H15 / H03 | H03 can send two children to separate queues to complete one client's order. H15 holds two different assets and can save its last permission for whichever asset qualifies for the cheaper sale. | [H15](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#11-neighbours-and-when-to-choose-it) |
| H15 / H04 | H04 may buy again or reverse its trade when local prices reveal a temporary displacement. H15 can only sell after the two bids and learns which sale is authorized from later turnover. | — |
| H15 / H05 | H05 can move an owned share to meet a customer at a different location. H15 must retain each asset in its own account but can defer choosing which account gets the next sale. | — |
| H15 / H06 | H06 may open a matching short after the spot purchase and collect funding on eligible contracts. H15 can buy two unrelated stocks and sell one before news to preserve a cheaper exit for the other. | — |
| H15 / H07 | H07 can sell a perpetual to one client while buying another client's stock to reduce joint price risk. H15 can give up a cheap sale in one stock to retain the choice of selling either, even with independent price shocks. | [H15](../hard/H15-quoting-two-client-books-against-a-shared-future-disposal-limit.md#11-neighbours-and-when-to-choose-it) |
| H15 / H08 | H08 can draw opposing opening orders privately and let their fills offset. H15 can acquire both stocks at once, and the two fills compete for the same limited sale allowance. | — |
| H15 / H09 | H09 may cut size after an expensive exit reported on an earlier date when it made no trade. H15 sizes two bids from the current allowance and can carry an unused unit into the next sale window. | — |
| H15 / H10 | H10 can buy another hedge after the price effect of the first purchase has faded. H15 can sell before news and reserve the remaining authority for a different asset after news. | — |
| H15 / H16 | H16 can attempt entry again after a miss or reverse a pair when the relative price recovers. H15 buys both names at the start and directs its remaining sale permission according to confirmed outside turnover. | — |
| H15 / H17 | H17 may expand a contract position when the market-wide count leaves enough margin. H15 cannot expand after intake and can use the last sale allowance in either of two separately funded stocks. | — |
| H15 / H18 | H18 can place competing bids for the same seller whose trade on one route reduces demand on the other. H15 can receive both customers in full and only then has to ration its sales. | — |
| H15 / H19 | H19 can buy from the original seller who elected to wait and post. H15 can wait to sell a confirmed position until a new turnover report identifies which program can take it. | — |
| H15 / H20 | H20 can sell to make room for another purchase when gross turnover releases a new child. H15 cannot buy again, and each program sale reduces the authority left for the other book. | — |

### H16 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H16 / E01 | E01 lets one buyer reach successive prices in the same book. H16 can offer B only after A fills and can later buy back B even if its simultaneous A sale misses. | — |
| H16 / E02 | E02 can demand a higher resale price on a costlier invoice. H16 can halve an A sale at the same purchase price and age because its sale of B succeeded. | — |
| H16 / E03 | E03 can change which side a customer takes by moving the two inside prices. H16 can post to buy A and then cross to sell B only after a confirmed purchase. | — |
| H16 / E04 | E04 can sell through flat by increasing its offer. H16 can sell two B from its endowment after buying two A and later restore each holding separately. | — |
| H16 / E05 | E05 can bar a purchase until inventory returns through a second threshold. H16 can retry A after a miss but a purchase replaces that opportunity with a choice of two reductions. | — |
| H16 / E06 | E06 can cut the opening clip when losing one depth level would strand the exit. H16 can halve both early exits despite firm terminal depth because only one early order might fill. | — |
| H16 / E07 | E07 can cancel an exposed quote after an outside sweep. H16 commits both reductions before either receipt and must later replace any B still missing even if A has been sold. | — |
| H16 / E08 | E08 can withhold the extra lot reached only by larger customers. H16 can sell two A early on a B miss but just one on a B fill even though each customer takes its whole clip. | — |
| H16 / E09 | E09 can move both quotes when the last outside trade changes sign. H16 can sell one A on a B miss while keeping both A on a B fill at the same negative relative price. | — |
| H16 / E10 | E10 can spend one tick to lead a sufficiently deep queue. H16 can cross for two A and withhold both early reductions after selling two B, despite ample depth on both books. | — |
| H16 / E11 | E11 can replace a price deleted by cancellation and refuse the same gap after a trade. H16 can offer B after a confirmed A purchase has lowered both marks, without any outside cancellation. | — |
| H16 / E12 | E12 can move its reservations as a delivered drift signal ages. H16 can change the B sale with the same signed forecast and clock because the opportunity to reverse both positions changes. | — |
| H16 / E13 | E13 can buy or sell at the same contract mark according to its public anchor. H16 can halve an A sale when B has filled and simultaneously try to repurchase one B. | [H16](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#11-neighbours-and-when-to-choose-it) |
| H16 / E14 | E14 takes direction from signed volume that predicts a later trade. H16 can delay both reductions on a negative relative price and attempt both in full on a positive one without another volume signal. | — |
| H16 / E15 | E15 can reject a favorable opposite price when the spread around it widens. H16 can switch from posting to taking the same B bid at unchanged width and unchanged conditional mean. | — |
| H16 / E16 | E16 can reduce both clips after a larger intervening price move. H16 can cut an early A sale from two to one on an unchanged A price path because B also traded. | — |
| H16 / E17 | E17 can reverse the next opening side when an earlier opposite trade came late. H16 can first buy A at the later report, sell B after that receipt and restore both holdings at the deadline. | — |
| H16 / E18 | E18 buys or sells against the displacement left by a reported sweep. H16 can hold a matched pair through the next mark change yet sell two unmatched A at the same current marks. | — |
| H16 / E19 | E19 can release a second lot as outside turnover accumulates. H16 can try to sell one A and repurchase one B together, then restore different quantities on the two books if only one trades. | — |
| H16 / E20 | E20 can buy less now to preserve room for a later whole purchase. H16 gives up the later purchase on any earlier A fill and can then choose how many B to sell against that receipt. | — |
| H16 / M01 | M01 charges for the last unit of signed capacity on a perpetual. H16 can have two extra A and two fewer B, zero common risk at that instant and still pay for two distinct reversals. | — |
| H16 / M02 | M02 infers the share of forced orders among customers who reach a price. H16 changes its B offer as the persistence of the absolute price difference changes, keeping the A markdown fixed. | — |
| H16 / M03 | M03 can preserve a resting order's earned place. H16 receives the final A count before pricing B, so a missed A has no surviving priority to protect at the next report. | — |
| H16 / M04 | M04 can intercept the tail of a sweep behind the best bid. H16 can improve the best A bid and sell B only up to the number of A actually bought. | — |
| H16 / M05 | M05 can offset a local purchase by selling the same deliverable elsewhere. A sale of B in H16 leaves both a buyback due in B and an excess of A to sell. | — |
| H16 / M06 | M06 allocates one commitment to one venue for a single asset. H16 can deal with both customers in sequence and must then restore two different stocks. | — |
| H16 / M07 | M07 revises a follower quote on news from a book it never trades. H16 can switch from posting to crossing on B with both signed price forecasts unchanged. | — |
| H16 / M08 | M08 can favor an early fill to qualify for a dated payment. H16 can delay reversing a matched pair because the price difference may narrow further while the remaining common exposure is zero. | — |
| H16 / M09 | M09 limits a trade that could trigger liquidation at the maintenance mark. H16 can have ample cash to close both books yet reduce each by only one lot to limit the risk of a single successful reversal. | — |
| H16 / M10 | M10 pays for a whole-lot hedge in a second contract. H16 can sell two owned B against two new A and gain from convergence even with equal exposure to the common shock on both sides. | — |
| H16 / M11 | M11 divides a fixed cash tranche between two concurrent bids. H16 must wait for the A receipt before offering B even though its wallet can fund the reversal of all four lots. | — |
| H16 / M12 | M12 may buy an extra lot to reduce the next period's fee. H16 can cross for the second leg as the chance of another large price difference grows with the same charges on every trade. | — |
| H16 / M13 | M13 values an extra execution by its share of a fixed reward pool. H16 may pay to reverse just one of two paired lots on each book because either order can fail independently. | — |
| H16 / M14 | M14 saves the last message for a later opportunity. A missed H16 bid can be followed by a new bid, while a filled bid makes that retry unavailable even with enough messages. | — |
| H16 / M15 | M15 can extend a quote through a later match. Every H16 bid expires on schedule and a later A bid requires a fresh decision after confirming no earlier purchase. | — |
| H16 / M16 | M16 waits on evidence that executable depth may vanish. H16 can defer both reductions after observing a negative relative price with unchanged early execution probabilities. | — |
| H16 / M17 | M17 sets one reservation for an entire block using its disposal schedule. H16 can change the B sale after buying A and then resize the A sale and B purchase together on the next price report. | — |
| H16 / M18 | M18 can use displayed supply to change external refill. H16's two early orders have independent chances of execution even when requesting both at once changes the risk of an unmatched position. | — |
| H16 / M19 | M19 can pay to move ahead of eligible recent arrivals. H16 can cross for B to improve execution after a confirmed A purchase but cannot change the priority of a resting offer for a fee. | — |
| H16 / M20 | M20 sizes a replacement before knowing the old fill. H16 needs a confirmed zero A receipt to bid again and a confirmed positive one to authorize a B sale. | — |
| H16 / H01 | H01 can reduce an offer after a loss from an earlier equity peak while still owing service. H16 can pass twice or sell B against a confirmed A purchase without carrying a service obligation. | — |
| H16 / H02 | H02 distinguishes a denied bid from an eligible miss before setting the next price. H16 can try again after either silence or a miss, and a fill gives it the separate right to sell B. | — |
| H16 / H03 | H03 can use a sale on either queue to complete the same customer assignment. H16 must sell acquired A and replace sold B separately, even when the two price exposures cancel. | — |
| H16 / H04 | H04 can change a trade on evidence of temporary pressure from earlier local prints. H16 sees both marks and can sell a second asset after the purchase, then choose how far to reverse each leg. | — |
| H16 / H05 | H05 can ship a share to a customer elsewhere and loses local use until delivery. H16 sells B from stock without moving A and must buy B back on its own book. | — |
| H16 / H06 | H06 can collect funding on an eligible short and reduce the contract before its scheduled spot sale. H16 can sell some A before restoring B or restore B first when the relative price changes. | [H16](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#11-neighbours-and-when-to-choose-it) |
| H16 / H07 | H07 commits both customer orders before either receipt and can buy a perpetual independently. H16 prices the B sale after learning how much A arrived, then chooses both reductions on a later report. | [H16](../hard/H16-quoting-entry-and-exit-for-a-stationary-spread-between-nonconvertible-assets.md#11-neighbours-and-when-to-choose-it) |
| H16 / H08 | H08 can draw two opening orders privately and close only the net contract position. H16 observes a purchase before setting the sale and must reverse even matched quantities on separate spot books. | — |
| H16 / H09 | H09 can cut a bid after earlier public reports of costly exits even when it made no trade. H16 can vary a sale after a purchase with the same expected price move but different chances of an early exit. | — |
| H16 / H10 | H10 may pay for another hedge after the effect of its first purchase fades. H16 can buy again only after no purchase and can restore a sold asset even if its companion position remains open. | — |
| H16 / H17 | H17 can expand its perpetual holding when the first trade transfers an existing contract and leaves enough margin. H16 can sell an owned asset after a purchase but cannot add to that purchase. | — |
| H16 / H18 | H18 can bid on two routes where winning a share on one reduces the seller's remaining quantity. H16 can sell the second asset to a different customer only after a successful purchase. | — |
| H16 / H19 | H19 may buy later from the same seller who chose to wait and post. H16 receives another entry opportunity after any miss, with the new relative price determining the purchase and subsequent sale. | — |
| H16 / H20 | H20 can buy again when a sale frees capacity and advances a customer's turnover count. H16 can close either side of a completed pair without reopening the purchase opportunity. | — |

### H17 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H17 / E01 | E01 lets a sweep buy two tranches at successive prices. H17 can offer either one near contract or two at a single farther price as aggregate interest rises. | — |
| H17 / E02 | E02 can raise its resale target with the opening invoice. H17 can refuse another purchase at the same invoice and equity when the first seller opened a new short. | — |
| H17 / E03 | E03 can move the inside prices to influence which side a customer takes. H17 observes the eligible side first and can double the opening size when adding later becomes less likely. | — |
| H17 / E04 | E04 can sell through flat from a one-lot long. H17 can sell only the held lot on a reduction and can lose permission to add a second lot when market-wide interest rises. | — |
| H17 / E05 | E05 waits for its own inventory to cross a release threshold before bidding again. H17 can bid again from one long after a transfer but must stop at that same holding if creation raises the count to eleven. | — |
| H17 / E06 | E06 can cut a clip if losing one depth level would leave too little exit capacity. H17 can enlarge the first trade despite identical closing depth because a future expansion might be unaffordable. | — |
| H17 / E07 | E07 can cancel an exposed bid after an outside sweep. H17 can finish the first trade and reject a new bid for lack of initial margin while retaining permission to sell. | — |
| H17 / E08 | E08 can decline the extra lot that only a larger customer reaches. H17 can request both lots at one price when accepting one risks losing the next admission. | — |
| H17 / E09 | E09 can shift its prices after a change in the last outside sign. H17 can withhold a second bid after identical signed trades because one created a contract and the other transferred it. | — |
| H17 / E10 | E10 can improve one tick when old depth can support the exit. H17 can retreat a tick and double the offer while the old depth and current margin fraction remain unchanged. | — |
| H17 / E11 | E11 can restore a cancelled price but decline the same gap after execution. H17 can distinguish two identical prints by the change they produce in open interest. | — |
| H17 / E12 | E12 can move both reservations as a public drift signal ages. H17 can change the first price and size with the same oracle forecast and clock when the next deposit may rise. | — |
| H17 / E13 | E13 can reverse the opening side when the public anchor changes at a fixed mark. H17 keeps the eligible side and can double the first quantity at unchanged fair value and available equity. | — |
| H17 / E14 | E14 chooses a side from signed volume that forecasts a continuing order. H17 can decline a repeat customer on unchanged signed volume when the last trade created a new contract. | — |
| H17 / E15 | E15 can reject a favorable ask if the spread widens around it. H17 can refuse the same ask at unchanged spread and mark because the full resulting position requires a larger deposit. | — |
| H17 / E16 | E16 can cut its clips after a larger realized price excursion. H17 can lose room for a second lot before the oracle moves at all if the first trade creates a contract. | — |
| H17 / E17 | E17 can reverse the preferred opening side when a previous offset arrived late. H17 can open on the opposite side after a miss or retire a contract with that customer after a fill. | — |
| H17 / E18 | E18 can acquire one lot against the price displacement left by an external sweep. H17 can choose two at a farther concession before any trade when creating a contract could rule out later entry. | — |
| H17 / E19 | E19 can release another acquired lot as outside turnover accumulates. H17 can still close a lot at elevated initial margin while refusing an equal increase after the same volume. | — |
| H17 / E20 | E20 can leave room for a later two-lot order at a fixed position cap. H17 can seek both lots now because a one-lot fill might make even one more unaffordable. | — |
| H17 / M01 | M01 prices an extra lot by the remaining signed capacity at the dealer. H17 can lose the right to add a second lot despite the same position, mark and cash after the first purchase. | — |
| H17 / M02 | M02 charges for adverse price moves inferred from the mix of forced and informed customers. H17's opening counterparty can change the next deposit by opening a short while leaving the dealer's price revision unchanged. | — |
| H17 / M03 | M03 can retain a resting order to preserve its place ahead of later arrivals. The first H17 order has expired by the next report, but its execution can still bar the next order through contract creation. | — |
| H17 / M04 | M04 seeks the volume left after a sweep exhausts the touch. H17 can improve the touch by the same amount for two lots or one according to the cost of losing a later expansion. | — |
| H17 / M05 | M05 uses a separately funded remote order to replace a confirmed local fill. H17 can accept an opposite customer on its original book and retire a contract when both parties reduce. | — |
| H17 / M06 | M06 chooses where to spend a single customer commitment. H17 can spend all available size at the first date because a smaller purchase could lose the option to serve another seller on the same book. | — |
| H17 / M07 | M07 forecasts the follower from a second book's earlier price move. H17 can change its opening price and quantity while the current mark and forecast of the last mark both stay fixed. | — |
| H17 / M08 | M08 holds a qualifying balance to collect a dated payment. H17 may hold one lot through an update that transfers no cash but changes the initial deposit needed for the next lot. | — |
| H17 / M09 | M09 cuts size before an adverse mark could force both contracts to liquidate. H17 can raise its opening size from one to two when the prospect of losing a later expansion increases, even with maintenance fully covered. | [H17](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#11-neighbours-and-when-to-choose-it) |
| H17 / M10 | M10 offsets a client position with an integer hedge in a related contract. H17 can reduce only in the original perpetual, and a second customer closing the other side can reduce market-wide open interest. | — |
| H17 / M11 | M11 commits cash to two bids before either fill. H17 faces one eligible customer at a time and two equally profitable first fills can leave different collateral requirements for the next customer. | [H17](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#11-neighbours-and-when-to-choose-it) |
| H17 / M12 | M12 earns a lower fee by accumulating qualifying volume. In H17 equal executed volume can create new contracts or merely transfer them, with different consequences for later admission at the same fee. | — |
| H17 / M13 | M13 earns a larger share of a fixed pool when competing scores fall. In H17 a lower outstanding contract count can permit another trade, but the count itself pays nothing. | — |
| H17 / M14 | M14 conserves a scarce message for a later opportunity. H17 has a fresh message at the second date even when contract creation has made a repeat purchase unaffordable. | — |
| H17 / M15 | M15 chooses how long a customer can exercise a quote. H17 receives a settled fill or expiry before the effective margin change and can price that change with identical expiry on both opening sizes. | — |
| H17 / M16 | M16 can postpone entry on evidence that displayed depth may vanish. H17 can defer a currently affordable trade despite unchanged contact probabilities because filling one lot now can block a better customer later. | — |
| H17 / M17 | M17 funds the disposal of a whole block from a client concession. H17 can deliberately accept a second client in the original direction after learning that the first trade transferred existing exposure. | — |
| H17 / M18 | M18 can displace outside replenishment by displaying an extra lot. In H17 a display alone cannot change the contract count and even a filled order may leave it unchanged. | — |
| H17 / M19 | M19 buys precedence over eligible recent orders. H17 can choose a less aggressive opening price to reduce the chance of losing a future admission, with no ability to pay for priority. | — |
| H17 / M20 | M20 must protect a replacement against an unknown old fill. H17 knows the full prior execution and can still refuse a second same-side order solely because of the new market-wide contract count. | — |
| H17 / H01 | H01 can offer both sides after returning flat and vary both sizes with an earlier equity peak. H17 can raise the size on its single eligible side when market-wide interest threatens a later expansion. | [H17](../hard/H17-reserving-initial-margin-for-changes-in-open-interest.md#11-neighbours-and-when-to-choose-it) |
| H17 / H02 | H02 can buy information with a one-lot order and respond differently to denial and an eligible miss. H17 sees the contract count before paying for a trade and can reserve capacity for the next customer. | — |
| H17 / H03 | H03 can split a remaining sale across two queues and withdraw a child that may still execute. H17 must resolve the first order before a second can add to the same position under a new margin rate. | — |
| H17 / H04 | H04 can change a bid using old local prices that reveal a hidden displacement. H17 can change size on identical prices when one more contract would raise the deposit on the full holding. | — |
| H17 / H05 | H05 can dispatch stock before knowing which local customer will still be present on arrival. H17 keeps the same account and can lose permission to add another lot without losing any cash. | — |
| H17 / H06 | H06 can buy spot to support a short that earns funding on eligible lots. H17 can add another contract without a hedge when the last customer transferred an existing position instead of creating one. | — |
| H17 / H07 | H07 can accept a customer in a second asset to offset the first asset's risk. H17 can accept an opposite customer in the same contract even when the new margin test prevents any further expansion. | — |
| H17 / H08 | H08 privately draws a pair of opposing orders before either executes. H17 observes the contract count after the first execution and can then decide whether to increase or reduce its position. | — |
| H17 / H09 | H09 learns from public exit prices on earlier dates when it never traded. H17 can change its opening size on a fresh contract count while every prior price and account balance stays the same. | — |
| H17 / H10 | H10 can delay another spot hedge until the first purchase stops affecting the supplier's ask. H17 can lose the second trade at an unchanged quote because a new contract increased the required deposit. | — |
| H17 / H18 | H18 bids simultaneously for one seller whose first route can consume the entire order. H17 faces a separate later customer whose trade can be barred by the first customer's effect on market-wide interest. | — |
| H17 / H19 | H19 can buy later from the same seller if that seller waits and posts. H17 can buy again from a different customer even after a full first fill when the updated deposit permits expansion. | — |
| H17 / H20 | H20 can sell a share to free space and advance the turnover that releases another purchase. H17 can add a lot after the same traded volume only if the resulting contract count leaves sufficient margin. | — |

### H18 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H18 / E01 | E01 lets a buyer reach the second price only after taking the first. H18 can fill both lots at the worse bid on one book while the better bid on the other goes untouched. | — |
| H18 / E02 | E02 can raise its resale price with the opening invoice. H18 can pay for two local sales when one seller divides the order, even though both lots sell at the same mark. | — |
| H18 / E03 | E03 moves the two inside quotes to influence a customer's direction. H18 faces one seller and can move a sale from one book to the other by changing the first bid. | — |
| H18 / E04 | E04 can increase the offer to sell through flat. H18 can bid for four shares while flat, acquire at most two and resell each on the book where it traded. | — |
| H18 / E05 | E05 can bar a new purchase until inventory falls through an inner threshold. H18 can choose to post on both books from flat when a split would cost the seller more. | — |
| H18 / E06 | E06 protects an exit against the loss of one visible level. H18 can buy immediately on one book to secure a share that would otherwise go to its own bid on the other. | — |
| H18 / E07 | E07 can cancel the exposed quote after a sweep. H18 must leave both opening instructions unchanged while an immediate purchase reduces the shares available to the other bid. | — |
| H18 / E08 | E08 can refuse the extra lot reached only by a larger customer. H18 can gain a second lot at an unchanged bid when the same seller faces a higher charge for splitting. | — |
| H18 / E09 | E09 moves both quotes on a change in the last external trade sign. H18 can replace a bid and an immediate purchase with two bids on the same seller's split charge alone. | — |
| H18 / E10 | E10 can spend a tick to lead a queue backed by old depth. H18 can lose a tick and pay an extra sale charge by improving its bid on the other book for the same two shares. | — |
| H18 / E11 | E11 can restore a deleted price only if a cancellation caused the gap. H18 can receive a second share on A after missing an immediate purchase on B with no change to the A queue. | — |
| H18 / E12 | E12 shifts its prices as a public drift signal ages. H18 can change price on A and execution role on B at identical times and forecasts when using both books becomes costly. | — |
| H18 / E13 | E13 can switch sides at the same contract mark when the anchor changes. H18 can bid for two shares on each book at unchanged fair value and receive both shares on the cheaper route. | — |
| H18 / E14 | E14 can use earlier signed volume to predict another child order. H18 can remove one share from the later child by taking that same seller's first share on another book. | — |
| H18 / E15 | E15 opens against a discrepancy between the local quote and its own mark. H18 can leave an equally favorable ask untouched to bid for a different portion of the same routed sale. | — |
| H18 / E16 | E16 can trim both clips after a larger observed price move. H18 can change a two-share order from a near bid to a far bid as the split charge rises, with exactly the same price history. | — |
| H18 / E17 | E17 can reverse the next opening side after a late opposite trade. H18 can buy on both books from a single seller and must then find a separate buyer at each filled site. | — |
| H18 / E18 | E18 can buy against the displacement left by an outside sweep. H18 can take a share before the sweep and thereby cut the maximum later sale on the other book to one. | — |
| H18 / E19 | E19 can release more inventory when outside turnover earns permission. H18 can replace two local sales with one at unchanged total volume when the seller sends both shares to the same book. | — |
| H18 / E20 | E20 can restrict its early purchase to leave room for a later whole order. H18 can bid for two while buying one elsewhere because that purchase removes one from the seller's remaining order. | — |
| H18 / M01 | M01 backs off when a fill would cost the dealer its last unit of signed capacity. H18 may bid for four shares because the seller can deliver at most two across both books. | — |
| H18 / M02 | M02 revises a price for the mix of forced and informed sweeps that reach it. H18 can lose a share on A when the same seller chooses the deeper bid on B at the same forecast markout. | — |
| H18 / M03 | M03 can preserve its place ahead of a replacement in the same queue. H18 can lead both local queues and still have the better bid go untouched when splitting costs the seller two ticks. | — |
| H18 / M04 | M04 bids behind occupied depth to reach the remainder of a sweep. H18 can take the first share on B and thereby remove the second share from the demand for its leading A bid. | — |
| H18 / M05 | M05 waits for a local receipt before selling the same asset remotely. H18 chooses both purchases before either receipt, then sells each confirmed quantity on the book where it was acquired. | [H18](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#11-neighbours-and-when-to-choose-it) |
| H18 / M06 | M06 can post both sides at the single location most likely to attract a pair of orders. H18 can improve both bids for one seller whose routing decision depends on both improvements. | [H18](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#11-neighbours-and-when-to-choose-it) |
| H18 / M07 | M07 uses a change on the leading book to forecast the follower without trading the leader. H18 can take the offer on one book while bidding on the other with the same forecast for every acquired share. | — |
| H18 / M08 | M08 values the position eligible for a dated transfer. H18 can change from taking one share immediately to bidding for two on each book in response to a charge paid solely by the seller. | — |
| H18 / M09 | M09 reduces an opening to avoid a compulsory sale after an adverse mark. H18 funds the entire requested size on each book and can still limit total exposure to the seller's two shares. | — |
| H18 / M10 | M10 can reduce common exposure through an opposite trade in another contract. H18 buys one deliverable in both locations and pays four times the one-share risk charge when each receives a share. | — |
| H18 / M11 | M11 commits two bids against one wallet before independent sellers arrive. H18 has a full separate wallet on each book, yet raising its A bid can displace its own purchase on B. | — |
| H18 / M12 | M12 can accept a costly first lot to lower its future execution fee. An immediate H18 purchase leaves both dealer tariffs unchanged but removes one share from the seller's later routing problem. | — |
| H18 / M13 | M13 sees its marginal reward diluted by competing scores. H18 can gain when the seller trades both shares on a worse bid because the dealer pays less and needs only one local resale ticket. | — |
| H18 / M14 | M14 can save its last permitted message for a later customer. H18 has room for both bids even when sending the second would raise the price paid for a share the same seller was already bringing to the first. | — |
| H18 / M15 | M15 selects the last match eligible for a resting order. H18 has a fixed expiry on both books and prices the quantity still available to trade before either passive order expires. | — |
| H18 / M16 | M16 uses a sequence of public depths to decide whether to wait. H18 chooses both orders before learning which asks survive and prices its passive bid using the possible immediate purchase on the other book. | — |
| H18 / M17 | M17 prices a whole customer block against a choice of disposal dates. H18 can receive the two shares on different books and must fund a separate local sale wherever shares arrive. | — |
| H18 / M18 | M18 displays a lot to change how other suppliers replenish a queue. H18's bid can redirect the seller from the other book even with both outside suppliers' orders unchanged. | — |
| H18 / M19 | M19 can pay for an earlier place among recent arrivals. H18 leads the local queue on either inside bid, but the seller can bypass that queue to avoid paying for a second destination. | — |
| H18 / M20 | M20 may cut a replacement to allow for an unknown fill on the former order. H18 can bid for two shares on each book before either receipt because one common seller limits the combined fill. | — |
| H18 / H01 | H01 can reduce both sides of a later offer after giving up an earlier gain. H18 can move a bid to a worse price to collect both shares on one book and save a closing ticket. | — |
| H18 / H02 | H02 can price a second purchase after seeing whether an earlier bid was eligible to trade. H18 must choose both purchases before learning whether either order reached a live seller. | — |
| H18 / H03 | H03 can retry two failed sales after learning the outstanding target and both queue positions. H18 can bid for four shares at once because a single seller can deliver at most two. | [H18](../hard/H18-quoting-across-books-that-compete-for-the-same-routed-customer.md#11-neighbours-and-when-to-choose-it) |
| H18 / H04 | H04 can change a price after two histories end at the same local touch. H18 can change both bids at unchanged outside prices when the seller must pay to use two books. | — |
| H18 / H05 | H05 can send a share to a different location and lose the source sale while waiting for credit. H18 keeps the share where it trades and can change the seller's destination by changing the other bid. | — |
| H18 / H06 | H06 can follow a confirmed spot purchase with a short eligible for funding. H18 can win another spot purchase from the same seller only to the extent that the first leaves shares unsold. | — |
| H18 / H07 | H07 can earn a second concession on a different product while offsetting the first position. H18 can lose a fill at an unchanged bid by adding a worse bid for the same shares elsewhere. | — |
| H18 / H08 | H08 can protect its opposing quotes with a private draw before either executes. H18 can make two bids that the seller sees together before deciding whether to pay for a split. | — |
| H18 / H09 | H09 can learn the cost of a future sale on dates when it bought nothing. H18 has a committed resale price relative to the new mark and can change its purchases on a fresh routing charge. | — |
| H18 / H10 | H10 can delay a second hedge until the effect of its first purchase fades. H18 sends both bids together and a fill can reduce the quantity available on the other book without moving its price. | — |
| H18 / H19 | H19 can buy later if the seller chooses to wait and post. H18 can buy against a standing ask and compete for the residual with a bid sent before learning whether the ask survived. | — |
| H18 / H20 | H20 can release stock to a new buyer and trigger a further customer sale through recorded turnover. H18 can use up the remaining customer sale with two immediate purchases before any new bid is hit. | — |

### H19 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H19 / E01 | E01 can fill its second tranche only after the first. H19 can take two late shares only if the seller sold none to its opening bid. | — |
| H19 / E02 | E02 can raise its resale limit when a purchase costs more. H19 in mixed mode resells at the same new mark whether it bought on a discounted bid or took the later ask. | — |
| H19 / E03 | E03 can post both sides to change a compulsory customer's direction. H19 can change a seller's choice between crossing now and offering two later by raising its bid size alone. | [H19](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#11-neighbours-and-when-to-choose-it) |
| H19 / E04 | E04 can sell two from a holding of one and go short. H19 can buy two on either date but can use the later date only with no earlier purchase. Its sale exactly clears the acquired stock. | — |
| H19 / E05 | E05 can keep new bids closed until its position returns inside a band. H19 can rule out another purchase even after buying only one of two available shares. | — |
| H19 / E06 | E06 can price its next reduction against the loss of a visible level. H19 knows the final buyer will take every acquired share but can lose a late purchase to another dealer. | — |
| H19 / E07 | E07 can cancel an exposed quote in response to a sweep. H19 keeps any opening bid firm and can take an offer from the same seller only if no earlier purchase occurred. | — |
| H19 / E08 | E08 can reject a marginal lot reached only by a larger sweep. H19 can add one lot at the same price to draw a waiting seller into selling immediately. | — |
| H19 / E09 | E09 shifts both limits when the last trade changes sign. H19 can improve a two-lot bid at the same trade history when a later buyer becomes more likely. | — |
| H19 / E10 | E10 can spend one tick for priority over depth already on its side. H19 can improve a bid that already leads the queue to prevent a customer from waiting. | — |
| H19 / E11 | E11 can restore a deleted quote only after a cancellation. H19 can obtain a cheaper purchase by bidding before a customer even decides to post. | — |
| H19 / E12 | E12 changes its limits as a public drift signal ages. H19 can move a bid at the same time and prior expected mark on a change in the seller's chance of trading later. | — |
| H19 / E13 | E13 can switch direction as an external anchor moves. H19 can revise its closing forecast after a waiting customer’s ask appears with the reference unchanged. | — |
| H19 / E14 | E14 can use signed volume to predict a further order from a parent. H19 can exclude any later supply from the seller by trading just one of its shares now. | — |
| H19 / E15 | E15 can trade against a difference between the local quote and the mark. H19 can leave the same cheap ask untouched at opening and take only a later eligible customer offer. | — |
| H19 / E16 | E16 can shrink both clips following a larger observed move. H19 can change the opening quantity at identical volatility to change which sellers join the queue. | — |
| H19 / E17 | E17 can change the next entry side after an opposite trade. H19 always starts the hour flat and can change its bid on the new appointment alone. | — |
| H19 / E18 | E18 can buy after a sweep displaces the book. H19 can draw a purchase forward before any trade by improving the seller's immediate proceeds. | — |
| H19 / E19 | E19 can release a larger sale after more outside turnover. H19 must sell its entire purchase at the closing release even when no further outside trade occurs before it. | — |
| H19 / E20 | E20 can limit its opening purchase to preserve room for a later whole order. H19 can increase its opening bid size to leave only the safer sellers available later. | — |
| H19 / M01 | M01 changes its price for the value of the dealer’s last available inventory slot. H19 starts flat with room for two shares yet can bid for one to keep adverse sellers from trading immediately. | — |
| H19 / M02 | M02 prices the forced and informed lots left after earlier orders fill. H19 can double its bid size from flat and draw adverse sellers into crossing, leaving only clean offers for a later purchase. | [H19](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#11-neighbours-and-when-to-choose-it) |
| H19 / M03 | M03 can retain a valuable place ahead of newer orders. H19 lets every unfilled bid expire and prices a later offer from the sellers who declined to cross that bid. | — |
| H19 / M04 | M04 inserts a reserve behind an occupied touch to intercept a sweep. H19 can lead the bid queue and still receive nothing when a seller prefers to post both shares later. | — |
| H19 / M05 | M05 sends an order on the other book after confirming a local fill. H19 buys later on the same book only if the seller has yet to sell and a funded appointment opens. | — |
| H19 / M06 | M06 chooses the one location where its two quotes can serve customers. H19 prices one bid at a fixed location where improving the bid can remove the customer’s later offer. | — |
| H19 / M07 | M07 prices a delayed response to an earlier move in a related market. H19 can change its bid on a report about future access even when the unconditional closing mark stays fixed. | — |
| H19 / M08 | M08 values the funding transfer on positions held at a cutoff. H19 changes its price when a higher chance of selling at a later appointment raises the seller’s value of waiting. | — |
| H19 / M09 | M09 limits purchases to avoid a compulsory margin close. H19 can afford both shares and still restrict a bid because the second share would attract sellers whose arrival predicts a lower mark. | — |
| H19 / M10 | M10 chooses a hedge in a correlated instrument after a primary fill. H19 prices the information in the seller’s decision and resells the exact shares purchased at the new mark. | — |
| H19 / M11 | M11 divides one cash balance between bids for different assets. H19 can fund every order yet an immediate purchase of just one share removes the same seller from the later market. | — |
| H19 / M12 | M12 values an early trade for the lower fees it may earn next period. H19 can forgo an early trade to buy from a different mix of sellers at an unchanged tariff. | — |
| H19 / M13 | M13 prices the additional reward from a larger share of a finite pool. H19’s extra displayed share can make a patient seller cross now instead of waiting to post an offer. | — |
| H19 / M14 | M14 can preserve its last message for a later opportunity. H19 has a separate slot for the later purchase, but an early sale leaves the seller unwilling to return. | — |
| H19 / M15 | M15 chooses how long to leave a quote open to an adverse hit. H19 has a fixed deadline and can change which sellers wait past it by adjusting the quantity offered. | — |
| H19 / M16 | M16 infers from past depths whether the dealer should wait for better liquidity. H19 changes whether the customer waits by altering the immediate proceeds of selling. | — |
| H19 / M17 | M17 prices a full block against the cost of disposing of it over several dates. H19 can reject the second share at entry even when both shares have the same guaranteed resale at the new mark. | — |
| H19 / M18 | M18 displays a lot to affect replenishment by competing suppliers. H19’s bid changes whether the same customer takes liquidity now or supplies it later, even with the backup buyer’s terms fixed. | — |
| H19 / M19 | M19 can pay to move ahead of eligible recent orders. H19 faces a fixed chance of winning an eligible offer but can change which sellers post one. | — |
| H19 / M20 | M20 limits a replacement because an unknown earlier fill can still consume capacity. H19 can buy from a waiting seller only after confirming that any earlier bid expired unfilled. | — |
| H19 / H01 | H01 can cut both closing sizes after giving back an earlier gain. H19 can change the price of its first bid at the same balance when a seller has a better chance of finding a later buyer. | — |
| H19 / H02 | H02 can post again after learning that its first order never entered the book. H19 can bid for two shares immediately and cross later only against a seller who chose to wait. | [H19](../hard/H19-pricing-customer-choice-between-waiting-and-crossing.md#11-neighbours-and-when-to-choose-it) |
| H19 / H03 | H03 can retain a partially filled sale in one queue while trying to sell the remainder elsewhere. H19’s seller can take the initial bid or supply a later ask and cannot do both. | — |
| H19 / H04 | H04 can infer a temporary mispricing from prior local prices and trades. H19 can change which sellers reveal a standing ask by varying its first size at the same price. | — |
| H19 / H05 | H05 can send stock to a second site before the local buyer disappears. H19 can forgo an immediate purchase to leave the same seller a reason to post at the later appointment. | — |
| H19 / H06 | H06 can establish a funded short against an earlier spot purchase. H19 cannot acquire a second share from a seller who already hit its single bid and can buy two if that seller waits instead. | — |
| H19 / H07 | H07 can price an offsetting purchase in a different product while its first customer trades. H19’s first execution removes the only seller from the later purchase opportunity. | — |
| H19 / H08 | H08 can mix opposing prices privately before either customer responds. H19’s seller sees the full bid before choosing whether to cross it or supply the later ask. | — |
| H19 / H09 | H09 can reprice the next acquisition after observing exit costs on dates it declined to trade. H19 knows the resale terms and can use an eligible ask as evidence about who declined the first bid. | — |
| H19 / H10 | H10 can hedge after a client fill or defer while its earlier hedge stops affecting prices. H19 can take a later ask only without an earlier purchase and faces the same committed resale terms after either trade. | — |
| H19 / H20 | H20 can sell stock and receive another child from the same parent as turnover advances. H19’s seller gives up its later chance to post even if the first bid bought only one of its two shares. | — |

### H20 against the remaining entries

| Pair | Decision that separates the mechanisms | Preferred region in §11 |
|---|---|---|
| H20 / E01 | E01 lets a larger order reach a second price after exhausting the first. H20 can buy a second block after selling the first to someone else. | — |
| H20 / E02 | E02 raises its resale target when the opening invoice increases. H20 can lower its sale price at the same purchase cost when another dealer trades. | — |
| H20 / E03 | E03 moves the inside midpoint to change which way a customer trades. H20 can increase the quantity a seller owes by selling one share to a different buyer. | — |
| H20 / E04 | E04 can sell through flat at a fixed price. H20 can sell only its confirmed shares and a second sale lot can reduce the pressure on its next purchase. | — |
| H20 / E05 | E05 needs inventory to return inside a band to restore a blocked side. H20 can become eligible to bid while still flat when two outside transfers cause a sale to fall due. | — |
| H20 / E06 | E06 can cut its purchase when the visible exit loses depth. H20 can sell sooner with the same buyer and depth when transfers increase the quantity due at the next fixing. | — |
| H20 / E07 | E07 can withdraw its exposed bid after a sweep. H20 can take another offer from the parent after two transfers leave total dealer holdings unchanged. | — |
| H20 / E08 | E08 charges the marginal share for the adverse mark of a large fill. H20 can face greater pressure on its first purchase even if another dealer takes every later share. | — |
| H20 / E09 | E09 can move both prices with the last trade sign. H20 counts a pair of opposite trades toward the next sale regardless of which side traded last. | — |
| H20 / E10 | E10 can improve by a tick only with enough old depth behind it. H20 can pay for an immediate sale to make room for a child that sale helps release. | — |
| H20 / E11 | E11 can restore a price lost to a cancellation. H20 can buy after other dealers trade but a canceled order adds nothing to the quantity due. | — |
| H20 / E12 | E12 changes its fair value as a public sign ages. H20 can change the forecast at one instant by offering a second share to the independent buyer. | — |
| H20 / E13 | E13 can value a return toward a fixed anchor without trading. H20 can lift its expected closing mark by selling two shares instead of one to the same buyer. | — |
| H20 / E14 | E14 uses signed volume to choose one opening direction. H20 can change the disposal price and buy again after trades that add nothing to signed volume. | [H20](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#11-neighbours-and-when-to-choose-it) |
| H20 / E15 | E15 can open on a local price discrepancy alone. H20 cannot buy at the second release until the qualifying count makes another share due. | — |
| H20 / E16 | E16 reduces its clip when recent mark changes exhaust the volatility allowance. H20 can double its second bid at unchanged volatility after two outside transfers. | — |
| H20 / E17 | E17 can choose an opening sale after timely opposite flow. H20 starts with cash and can sell to the intermediate buyer only after acquiring shares from the parent. | — |
| H20 / E18 | E18 opens one restoration trade after a sweep and then allows only a reduction. H20 can buy a second time after a sale advances the customer’s volume count. | [H20](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#11-neighbours-and-when-to-choose-it) |
| H20 / E19 | E19 spends outside volume credit on its own reductions. H20 adds an executed sale to another seller's count and can bid for the newly released shares. | [H20](../hard/H20-absorbing-sales-triggered-by-gross-turnover.md#11-neighbours-and-when-to-choose-it) |
| H20 / E20 | E20 can reduce an opening purchase to preserve room for a whole late order. H20 can buy to its limit then free two places by a sale that creates one more share due. | — |
| H20 / M01 | M01 prices a fill for the future value of a free inventory slot. H20 can sell one share to free a slot yet leave sector holdings unchanged because the sale releases another share from the parent. | — |
| H20 / M02 | M02 prices the forced and informed shares reaching each queue. H20 knows the seller’s mandate and counts opposing transfers that create a child order even though their signed volumes cancel. | — |
| H20 / M03 | M03 can keep an incumbent ticket to preserve its rank. H20 starts each appointment with a fresh order and uses a record of completed lots to establish how much the seller owes. | — |
| H20 / M04 | M04 enters a vacant tick to intercept the balance of a sweep. H20 can receive a second offer after the first child was entirely filled because other dealers have since traded with each other. | — |
| H20 / M05 | M05 waits for a confirmed purchase before selling remotely. H20 sells to a local end buyer whose trade can trigger another acquisition in the same wallet. | — |
| H20 / M06 | M06 chooses a single location for both sides of a customer service interval. H20 can switch the same local sale from passive to immediate after two offsetting prints on that book. | — |
| H20 / M07 | M07 forecasts a delayed price change from a move on a related book. H20 anticipates an additional sale from two transfers even when the local disposal quote is unchanged. | — |
| H20 / M08 | M08 prices the position that will earn or owe funding on a settlement date. H20 values a sale for its effect on the quantity another participant must offer at a volume fixing. | — |
| H20 / M09 | M09 cuts the order that could force a collateral close. H20 buys only against available cash and can accelerate disposal after other dealers trade without any change in its own collateral. | — |
| H20 / M10 | M10 selects a whole hedge quantity in a correlated contract after a client fill. H20 can lower aggregate selling pressure by releasing two shares of the original asset while releasing one leaves it unchanged. | — |
| H20 / M11 | M11 funds simultaneous bids for two different assets out of one cash balance. H20 can buy four shares over an hour under a two-share limit by selling the first pair before the next fixing. | — |
| H20 / M12 | M12 counts eligible fills toward a lower future tariff. H20 excludes the parent’s own trades from its volume counter and can receive a new offer on two independent transfers with fees unchanged. | — |
| H20 / M13 | M13 prices a larger executed share of a fixed reward pool. H20 values a second share sold for the extra relief from inventory pressure even when the parent must deliver the same number as after selling one. | — |
| H20 / M14 | M14 can save a scarce placement for a later opportunity. H20 reserves all four appointments yet can forgo a later purchase when a failed disposal leaves no room to hold more. | — |
| H20 / M15 | M15 selects the last eligible match on a standing order. H20 uses fixed expiries and adds a disposal to qualifying turnover only when the buyer actually receives shares. | — |
| H20 / M16 | M16 infers the risk of disappearing depth from successive book images. H20 can change a disposal from passive to immediate at identical depth because the certified count predicts a larger next child. | — |
| H20 / M17 | M17 accepts one nominated block and uses the remaining dates only for reductions. H20 can sell out to a real buyer, count that sale and purchase a second child before its final close. | — |
| H20 / M18 | M18 can alter a supplier’s next order with a display that expires unfilled. H20’s expired offer adds zero to the counter while a completed sale can release another child. | — |
| H20 / M19 | M19 pays to overtake eligible recent arrivals. H20 can lead every passive queue and still choose an immediate sale because a miss would preclude buying the next child at full size. | — |
| H20 / M20 | M20 limits replacement while the executed quantity on an earlier order remains uncertain. H20 acts on confirmed purchases and disposals and can buy again only after the sales mandate releases new stock. | — |
| H20 / H01 | H01 can reduce both closing sizes when an earlier peak makes another loss costly. H20 can accept another block after selling out because that sale also advances the seller’s schedule. | — |
| H20 / H02 | H02 can distinguish a denied order from an eligible miss and post again. H20 can bid again after a full purchase if an intervening sale frees room for the newly due shares. | — |
| H20 / H03 | H03 divides an existing sale target among two queues and can retry after both orders miss. H20’s disposal to an independent buyer can increase the quantity a separate seller must offer. | — |
| H20 / H04 | H04 can change a bid after earlier trades reveal a temporary price distortion. H20 can change a sale at the same price and signed flow when two offsetting transfers have increased gross volume. | — |
| H20 / H05 | H05 can send its own stock to the wallet where buyers may need it. H20 can change its sale after transfers among other dealers that leave its own stock and aggregate dealer inventory unchanged. | — |
| H20 / H06 | H06 can establish a spot position to support a short through a funding date. H20 can sell its spot position and free room for a second purchase from the same seller. | — |
| H20 / H07 | H07 can offset a customer’s risk by taking an opposite position in another product. H20 can sell one share and face the original price pressure because the parent must release one more share. | — |
| H20 / H08 | H08 can privately randomize opposite quotes before either executes. H20 must confirm an actual purchase before it can offer stock to an independent buyer. | — |
| H20 / H09 | H09 can price a new purchase using earlier public exit costs observed while idle. H20 can price a new sale using completed transfers even when they leave the buyer’s price and signed volume unchanged. | — |
| H20 / H10 | H10 can defer another hedge while the effect of its first hedge on the supplier’s price decays. H20 can sell stock to free room and increase another seller’s next quantity without changing its price. | — |
