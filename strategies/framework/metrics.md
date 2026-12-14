# The standard P&L profile

Measure the gain in settlement currency on a self-financing book. Fix the market law, initial portfolio, eligible information, decision clock and policy, including its mode. Price a passive fill at its actual execution, mark all remaining inventory at the common reference, and charge funding, incentives and messages on their actual clocks. An unfilled hedge leaves the original exposure open. The interest rate on idle cash is zero in the illustrative presets. The capital denominator is committed at the start and gains are additive. [Environment and ledger](environment.md) · [T §14.1] [T §14.4] [T §20.1] [arXiv:1501.00676 pp. 19–22]

## From executions to a law of wealth

Let $Y_t=W_t-W_0$. In a spot ledger $W=X+\sum_i q^i S^i$ includes in-transit units, less actual liabilities. For a linear perpetual add variation since the last settlement and outstanding funding claims to the collateral ledger; equivalently use the offsetting execution principal in the synthetic marked ledger. Record deposits as external flows. The economic gain on a trade of signed size $ez$ executed at $P$, with a simultaneous move $dS$, is $ez(S_--P)+(q_-+ez)dS$ before fees. On an intervening move the exposure is $q_-$. A fill, an independent news jump and a settlement are separate events unless the model couples them. The event's recorded components must sum to its cash-marked gain path by path. [GLF pp. 4–6, 14–15] [T §14.1] [arXiv:2310.11771 pp. 6–8]

**Continuous time.** Use row generators and column vectors of conditional values. In phase $i$ the additive process has Brownian drift $a_i$ (currency/s) and variance rate $b_i^2$ (currency²/s). A marked event $e$ has rate $r_e$, destination $j(e)$, and conditional gain $U_e$ in currency. Several events can lead to the same phase. A nonzero-wealth event can also leave the phase unchanged. Condition over $dt$ on no event or one particular event and apply the Gaussian increment transform. The resulting operator on a column $v$ is
$$
(K(\theta)v)_i=(a_i\theta+b_i^2\theta^2/2)v_i+
\sum_{e:\,i(e)=i}r_e\{E_i[e^{\theta U_e}v_{j(e)}]-v_i\}.
$$
In particular a self-event of rate $r$ contributes $r(E e^{\theta U}-1)$ on the diagonal. Evaluating at zero gives the phase generator $Q$. The conditional moment semigroup has derivative $K(\theta)$ at zero elapsed time. Composing independent future evolutions conditional on the phase gives $E_i[e^{\theta Y_T}\mathbf1_{J_T=j}]=(e^{TK(\theta)})_{ij}$. Here $\theta$ has units inverse currency. If a return shock affects subsequent decisions, keep its required memory in the phase. [arXiv:2301.00224 pp. 23–25] [arXiv:2106.06982 pp. 4–10] [T §11.3]

**Blocks and timed instructions.** For a fixed duration $B$ let $M(\theta)_{ij}=E_i[e^{\theta Y_B}\mathbf1_{J_B=j}]$, including the ordered operations inside the block. At $n$ completed blocks the moment is $(M(\theta)^n\mathbf1)_i$. If the horizon ends $r$ seconds into the next block, right-multiply by its partial-block kernel applied to $\mathbf1$. A model of endpoint marks alone does not specify that kernel. For a deterministic cycle with several different steps take their ordered product and divide log growth by the cycle duration. Random block durations need their own clock or joint time-and-return kernel. [arXiv:1501.00676 pp. 3–8, 19–22] [arXiv:2301.00224 pp. 5–6] [arXiv:1812.00595 pp. 12–14]

**Periodic phase calculations.** `PeriodicKernel(kernels, schedule, start_step=s)` accepts block laws on the same labelled states and clock. Each schedule run names its conditional one-step law and duration in whole steps. The index $s$ identifies the first action. With $m$ completed steps, initial law $p$, and a column $v$ of terminal weights, the transform is $pM_s(\theta)\cdots M_{s+m-1}(\theta)v$. Indices wrap at the period. Conditioning first on the next state proves the multiplication order. The calculator takes powers of complete cycles and preserves the initial and final pieces. A partial step accrues its phase's specified holding law. An endpoint-only phase requires a whole step. `finite` computes a joint wealth/price transform; `log=True` retains rare positive real transforms using log sums over state paths. `finite_moments` composes the shared centered cash/price moment coefficients. State labels must retain everything affecting future orders and paid cash. These finite calculations do not establish a stationary law, adjustment root or intrablock breach. [arXiv:1501.00676 pp. 3–8, 19–22] [arXiv:2301.00224 pp. 5–6, 19–25]

The `periodic` verification command follows four Common FIFO books, funds the flat perpetual alone, and submits a reduce-only sell on selected public stress signs. Admission charges the message before the flat account rejects the order. Thus the gain in any observed interval is minus the charge times the number sent. The eligibility sign at the hourly funding boundary differs from the usual minute boundary. Across 48 independent physical paths, cash and message-channel changes agreed individually between pre-decision seconds 3,599 and 3,607. Conditional on the first delivered sign, the estimated mean gains in units of the charge were −2.81 and −4.41 versus targets −2.73 and −4.27. The mean and four finite transforms per starting sign agreed within 1.55 standard errors. Pooling ordinary minute ends would yield targets −3.51 and −3.49. [T §2.2] [T §7.1] [T §11.3]

**Rates across a settlement calendar.** Let $M_1(\theta),\dots,M_m(\theta)$ be the consecutive $B$-second marked kernels of one full cycle, $H=mB$, and $A(\theta)=\prod_{s=1}^m M_s(\theta)$ in chronological order. Conditioning successively on the next phase gives the transform over $k$ cycles as $pA(\theta)^k\mathbf1$. The Perron argument below applies to $A$ on its accessible recurrent class. Thus $\Lambda(\theta)=H^{-1}\log\rho(A(\theta))$. An ordinary step can preserve the current fee tier exactly even though a settlement step changes it. Determine communication on the cycle product. Retain the actual initial portfolio and all entry cash for finite horizons. Removing an acyclic prefix for asymptotic growth is justified under the bounded-duration and moment conditions below. [arXiv:2301.00224 pp. 5–6, 19–20]

Write $P_s=M_s(0)$, $\pi_1A(0)=\pi_1$, $\pi_{s+1}=\pi_s P_s$, and let $g_{s,k}$ be the column of conditional cash in income channel $k$ during step $s$. Conditioning before the step gives $\mu_k=H^{-1}\sum_s\pi_sg_{s,k}$ and average step-start law $m^{-1}\sum_s\pi_s$. The upper-right block of a product of matrices $\left(\begin{smallmatrix}P_s&g_{s,k}\\0&1\end{smallmatrix}\right)$ accumulates precisely this sum before multiplication by $\pi_1$. Substituting $BI$ for the reward columns accumulates elapsed time by starting phase. When positions also move between endpoints, the path evaluator accumulates the actual seconds held at each $q$ up to every physical event. Apply the same conditional weighting to these residence times or report the duration-weighted simulation estimate and its uncertainty. The position held for zero time at a matching event can still enter the hard bound. [T §11.3] [T §20.3]

For the first four cumulants, subtract the mean cash $B\mu$ at each step. Expand the centered step transforms through degree four and multiply their coefficients using the ordinary product rule. Apply the eigenpair recurrence below to the resulting cycle coefficients and divide the log derivatives by $H$. Restore $\mu$ to the first derivative. Separate real logarithmic scale factors in tilted matrix products so a long calendar cannot overflow solely because of repeated multiplication. The loss and adjustment roots use the resulting cycle growth rate. Their monitoring interval and the distinction between a fitted tail and its physical validation remain essential. [arXiv:2301.00224 pp. 5–6] [T §11.2]

The cycle gap can be far smaller than the precision of a direct subtraction between two already mixed rows. A signed row $x$ of total mass zero satisfies $(xP)_j=\sum_{i<n}x_i(P_{ij}-P_{nj})$. Compute this contrast matrix at each step before forming the product and track its logarithmic scale. Restrict differences of initial probability rows to the relevant recurrent boundary states at both ends. If $r$ is the resulting spectral radius, the phase relaxation time is $-H/\log r$ for $0<r<1$. A two-state test with 3,599 steps of second eigenvalue $.4$ and one of $.49$ gives $-3600/(3599\log .4+\log .49)=1.091423815$ seconds. The subdominant eigenvalue of the hourly product underflows as an ordinary floating-point number. [T §11.3] [arXiv:2301.00224 pp. 5–6]

**Long-run growth.** Start in a finite irreducible class with finite exponential moments on an open interval about zero. The nonnegative irreducible block kernel has Perron root $r(\theta)>0$ and vector $h>0$. Since $h/\max h\le\mathbf1\le h/\min h$, multiplying by $M^n$ bounds each row sum between fixed positive multiples of $r^n$. Thus
$$
\Lambda(\theta)=\lim_{T\to\infty}T^{-1}\log E_i e^{\theta Y_T}
= B^{-1}\log r(\theta).
$$
The same sandwich applied to $e^{TK(\theta)}$ gives the largest real eigenvalue of the continuous generator. A constant diagonal shift makes $K$ nonnegative if needed. At zero, $\Lambda(0)=0$. A simple eigenvalue and analytic entries give an analytic branch near zero by the characteristic equation. The variance of the finite exponential tilt is nonnegative, so each finite log moment, and hence its scaled limit, is convex. Under the local spectral separation (or the phase-cycle product for periodic chains) the finite log moment is $T\Lambda+O(1)$ with a differentiable bounded remainder near zero. Hence $c_n=\Lambda^{(n)}(0)$ are long-run cumulants per second. An unreachable class must never set the reported growth. With multiple reachable recurrent classes or an absorbing liquidation, analyze the stated initial distribution and stopping rule; these can produce a nonsmooth limit or degenerate stationary statistics. [arXiv:1501.00676 pp. 6–9, 19–22] [arXiv:2301.00224 pp. 5–6, 19–24] [arXiv:2106.06982 pp. 7–10]

## Edge, risk and tails

Write $\pi Q=0$ or $\pi M(0)=\pi$, normalized to $\pi\mathbf1=1$. Tag drifts and events by income source. For channel $k$ the continuous edge is $\mu_k=\sum_i\pi_i(a_{ik}+\sum_{e:i(e)=i}r_e E_i U_{ek})$. In a block take the stationary mean channel gain divided by $B$. This follows either by conditioning on one step or by differentiating the simple eigenvalue at zero with left vector $\pi$ and right vector $\mathbf1$. Sum quoted spread, signed fees/rebates, conditional markout (including fair-value discrepancy), inventory revaluation/drift, carry/funding, rewards, transfer/hedge costs and message costs. Separate an identifiable source with its actual sign. A gross executed value or an order reservation is not edge. Relabeling a component must leave the total invariant. Periodic funding uses the joint expectation of inventory and rate sampled at the eligibility cutoff. [T §14.1] [T §20.1] [arXiv:2605.06405 pp. 7–8] [GLF pp. 14–15]

The variance rate $s^2=c_2$ includes serial effects of inventory and fills. Summing instantaneous variances alone discards those effects. Sharpe rate $\mu/s$ uses **per square-root second**. Multiply by $\sqrt H$ for a frictionless asymptotic comparison over $H$ seconds with the same cash numeraire. For $s^2>0$ write the signed skew time as $T_3=\operatorname{sgn}(c_3)c_3^2/c_2^3$ seconds and the kurtosis time as $T_4=c_4/c_2^2$ seconds. Cumulant accumulation gives standardized skew $\operatorname{sgn}(T_3)\sqrt{|T_3|/T}$ and excess kurtosis $T_4/T$ to leading order. $T_4$ can be negative. If the distribution is deterministic, give its gain and variance and mark standardized statistics undefined. If a requisite moment diverges, identify that moment and its affected metrics. [T §5.2] [T §5.3] [T §11.2] [arXiv:1812.00595 pp. 12–14]

**Terminal strict loss.** The event is $Y_T<0$. For $\mu>0$, $\theta<0$ and finite moment, $\Pr_i(Y_T<0)\le E_i e^{\theta Y_T}$. Under regular light-tail conditions this bound gives the exact exponential rate $\iota=-\min_{\theta\le0}\Lambda(\theta)$. To see the lower bound, write $h_\theta$ for the positive right eigenvector and change measure by the mean-one likelihood $e^{\theta Y_T-T\Lambda(\theta)}h_\theta(J_T)/h_\theta(i)$. Under this measure the scaled log moment of the gain is $\Lambda(\theta+t)-\Lambda(\theta)$: the eigenvector ratios are bounded at both endpoints. Differentiability at $t=0$ gives concentration of $Y_T/T$ around $x=\Lambda'(\theta)$ by applying the exponential bound on both sides. Choose attainable $x<0$ tending to zero from below. Invert the likelihood on $|Y_T/T-x|<\epsilon<-x$ to obtain a lower log probability per second of at least $\Lambda(\theta)-\theta x-|\theta|\epsilon$. First shrink $\epsilon$, then take tilts to the interior minimizer with derivative zero. This proves the rate. Strict losses can be impossible: a process with solely positive compound-Poisson jumps and zero drift has $\Pr(Y_T<0)=0$ although it can stay at zero. For nonpositive mean with a non-negligible loss probability report rate zero; prove any exceptional boundary case from its support. [arXiv:2301.00224 pp. 5–6, 19–21] [arXiv:1501.00676 pp. 13–16]

**Loss of starting capital.** Set $\tau_L=\inf\{t:Y_t\le-L\}$, for $L>0$. Suppose $\mu>0$, there is a root $R>0$ interior to the negative-moment domain with $\Lambda(-R)=0$, and its tilted drift is negative. Under that tilt passage occurs almost surely. For the overshoot $O_L=-L-Y_{\tau_L}\ge0$, change measure first on $\{\tau_L\le t\}$ and then let $t$ increase:
$$
\Pr_i(\tau_L<\infty)=e^{-RL}h_{-R}(i)\,
\widetilde E_i\!\left[e^{-R O_L}/h_{-R}(J_{\tau_L})\right].
$$
A bounded overshoot, or a uniformly positive probability of an overshoot in a fixed bounded set, keeps the last factor between positive constants. Then $R^*=R$ is the exponential rate in **inverse currency**. There is also a proof of the logarithmic rate for unbounded overshoots. Let $m=-\Lambda'(-R)>0$ and take $t_L$ nearest $(1+\epsilon)L/m$ on the observation clock. Under the tilt, $Y_{t_L}/L$ concentrates at $-(1+\epsilon)$. Inverting the likelihood on $-(1+2\epsilon)L\le Y_{t_L}\le-L$ gives a breach probability at least a positive constant times $e^{-R(1+2\epsilon)L}(1-o(1))$. The stopped likelihood gives the upper bound proportional to $e^{-RL}$. Let $\epsilon$ tend to zero. A limiting prefactor requires additional renewal hypotheses, including attention to lattice effects. An absent root can signal bounded downside, heavy losses or a boundary optimum. A failed numerical root search establishes none of these by itself. If passage can occur within a block, the endpoint kernel describes endpoint monitoring; use an intra-block loss law or bound to extend the claim. [arXiv:2106.06982 pp. 8–13] [arXiv:2102.03238 pp. 7–8, 11–12, 15–20]

**Drawdown convention.** Write $D_t=\sup_{s\le t}W_s-W_t$. In a stationary two-sided phase history, reverse each increment and change its sign. The maximum of accumulated reversed losses is the current drawdown. For forward block gain measures $H_{ij}(du)$ the reversed loss measures are $\pi_j H_{ji}(-du)/\pi_i$. Multiplication over edges cancels intermediate stationary probabilities. Thus the reverse tilted matrix is diagonally similar to $M(-\theta)^\top$, giving the same root. For positive drift and a regular reversed passage law, $R^*$ also describes the stationary **current** drawdown tail. The same argument on continuous semigroups applies with continuous-time monitoring if the original paths are retained. A finite-horizon maximum $\max_{t\le H}D_t$ requires its own path calculation. With repeated independent losses an arbitrarily severe run can eventually occur with probability one. Report $R^*$ with its event and monitoring convention; compute the ultimate maximum-drop probability only for an explicitly specified horizon or stop. [arXiv:2411.18374 pp. 2–6, 9–12] [arXiv:2102.03238 pp. 7–12] [arXiv:2106.06982 pp. 10–13]

**Gaussian check.** If $Y_t=\mu t+sB_t$, completing the square in the Gaussian integral gives $\Lambda=\mu\theta+s^2\theta^2/2$. For $\mu,s>0$ the minimum occurs at $-\mu/s^2$ and the negative zero at $-2\mu/s^2$. Thus $\iota=\mu^2/(2s^2)$ and $R^*=2\mu/s^2$. A continuous crossing has zero overshoot so the ultimate initial-buffer breach probability is exactly $e^{-R^*L}$. Fill marks replace the quadratic function with the full kernel above. [T §5.2] [arXiv:2106.06982 pp. 8–11] [arXiv:2411.18374 pp. 9–12]

If wealth is constant at every physical time on every path reachable from the declared start, both strict terminal loss and a positive buffer breach are impossible. Both exponents are infinite, mean and variance are zero, and standardized moments and Sharpe are undefined. A companion can supply a physical proof via `tail.constant_wealth_path` and `tail.basis`. The calculator also checks the declared step gains, drifts and wealth variances. A fitted row with zero observed loss supplies only the sample evidence described below. [T §11.2] [T §20.5]

**Tail class.** Specify the horizon and side. “Bounded” means the gain on that side has a finite support endpoint. “Gaussian” means a Gaussian law or a proved Gaussian tail scale, with any mixture qualification stated. “Exponential” is the catalogue's light-tail category for other unbounded sides admitting a nonzero exponential moment; give the actual asymptote when known. A fixed-amplitude compound Poisson sum has unbounded support and all exponential moments and can decay faster than a simple exponential. “Heavy” denotes an unbounded side lacking every positive moment-generating argument in that tail's direction. Check the *cash* payoff transform; a log-return transform can exist while cash profit has an infinite positive exponential moment. Classify the two directions separately if they differ. A bounded inventory supplies neither a bounded event count nor a bound on Brownian wealth. [T §5.3] [arXiv:2106.06982 pp. 11–13] [arXiv:1812.00595 pp. 12–14, 42–44]

**Fixed-horizon tails in a bounded-lot FIFO book.** On the ordinary preset law fix a horizon $T$, bounded exogenous event rates and bounded order sizes. Suppose a dealer has a deterministic cap on both turnover and messages through $T$, finite inventory, flat or bounded per-share fees, capped funding at fixed notional and a bounded reward pool. Let $N$ dominate the total count of external events on books sharing its traded underlying. It can be chosen Poisson with finite mean. The common-price martingale part $M$ has bounded variance speed $v$. Stopping the exponential martingale at the first passage through $u$, and then applying the argument to $-M$, gives $\Pr(\sup_{t\le T}|M_t|>u)\le2\exp[-u^2/(2vT)]$. Each news or informed event adds at most a fixed price move. The same bounds cover a drift of bounded speed. [T §5.2] [T §7.1] [T §14.1]

The simulator's newly published price anchors stay in a range of width at most $K_T(1+N+\sup|M|)$. Outside that range an untouched deeper tick has external liquidity. Each removal spends at most its bounded lot count on new ticks. Each spread completion or backed-off dealer quote adds at most the fixed spread and policy offsets beyond an existing boundary. There are deterministically many mesh refreshes and dealer cohorts on $[0,T]$, while depletion-triggered refreshes add at most a fixed width per outside event. Thus accessible execution prices obey a bound of the same order. Bounded turnover and inventory give the same envelope for absolute terminal wealth gain. Cauchy–Schwarz now proves $E e^{t|Y_T|}<\infty$ at every finite $t$, without requiring the inventory to be independent of price. Unbounded support on either side must be established for each policy. This bound depends on the stated physical clock and price/size assumptions. It does not estimate the mass of an unobserved tail from a finite phase fit. [T §2.5] [T §5.3] [arXiv:2405.18594 pp. 7–11]

### Fixed-horizon tails with a held lot

Fix one day or thirty days and express a cash threshold as $y=xwz_0$. The preceding envelope gives a sharper upper bound as $x$ grows. For a dominating Poisson count of mean $a$, the exponential bound at tilt $\log(n/a)$ gives $\Pr(N\ge n)\le e^{-a}(ea/n)^n$ for $n>a$. If the wealth envelope exceeds $y$, the count or the Brownian maximum must exceed a constant times $x$ for sufficiently large $x$. The Brownian maximum has a Gaussian bound. Thus both wealth tails are at most $\exp[-c_T x\log x]$ for some $c_T>0$. [T §5.2] [T §7.1] [arXiv:1806.05849 p. 5]

For the reverse inequality, suppose a bounded set of histories of positive probability leaves a signed lot $q$ held with no executable dealer order during the last interval of length $h>0$. Choose one exogenous shock type of magnitude $J>0$ with positive intensity for each sign. Require $n$ shocks of one sign, silence of the other clocks and a bounded Brownian displacement. In the constant-rate market, or with the activity state held fixed, this event has probability at least $c\,a_h^n/n!$ for constants $c,a_h>0$. Its terminal gain is $\pm n |q|J+O_T(1)$ when the remaining funding and rewards are bounded. For either tail choose the first integer $n$ placing the entire event beyond $y$. Since $n!\le n^n$ and $n=\Theta(x)$, each probability is at least $\exp[-C_T x\log x]$ for large $x$. Together the bounds give $-\log\Pr(\pm Y_T> xwz_0)=\Theta_T(x\log x)$ on both sides. This class has finite exponential moments at every finite tilt. [T §11.2] [T §14.1] [arXiv:1806.05849 pp. 5–7]

E02 supplies such an interval under operating credit. On each continuous isolated preset, keep the spot just above the nearest tick to $P_0$, with negative basis, positive dislocation and a quiet outside book. Maker and mixed place two passive opening tickets every other decision, starting at $\Delta$. Taker stays flat. Both ROI horizons contain an even number of decisions. At the last odd decision, move the external ask below the submitted buy before effect. The buy rejects post-only and the sell can fill on one uninformed order with sufficient reach. For taker instead switch to negative dislocation before the last source image and let the ask remain within the protected buy limit at effect. Each required spot increment lies in an open interval. The resulting lot has no outstanding order before or at $T$. On news-free presets choose informed opportunities with reach below the outside touch. Each moves the spot even if it misses. [Opening and flow laws](environment.md#execution-of-the-first-protected-ioc) · [T §2.5] [arXiv:1806.05849 pp. 5–7]

On Common a passive opening buy can fill before its sibling expires. Until the last decision, a move before each attempted exit can cross and reject a post-only sale or make a protected IOC miss. Return the outside price to a bounded interior region before the next source image. Finitely many such open conditions on the shared price have positive probability. Taker can instead wait until the last eligible decision and open on a dislocation. On Slow block a quiet book admits two-sided passive opening cohorts every third block. Both horizons end on a multiple of three blocks. For a cohort submitted two blocks before $T$, a rise of the effective bid can reject the opening sale, and a queued outside seller can reach the remaining buy in that clearing. Its confirmations arrive after the penultimate decision. A taker can instead buy at that clearing from a qualifying earlier image. Both markets then permit any finite number of same-sign news shocks with no owner ticket at terminal clearing. Funding depends on the capped rate and the held lot at fixed notional. [E02 policy and timing](../easy/E02-quoting-to-a-round-trip-margin-until-an-inventory-deadline.md#6-modes) · [Price and flow clocks](environment.md#illustrative-test-environments)

The tail order describes the signed-price stochastic law. The implementation raises an error on an exceeded event or book-level limit. A finite check retained an actual held lot into the final quarter-decision for all 24 E02 preset/mode pairs at $12\Delta$. Applying one, three or nine terminal shocks in either direction before clearing changed wealth by the signed holding times the total price move in all 144 checks, to relative error below $1.1\times10^{-12}$. The analytical bounds supply the large-$x$ result.

#### Terminal exposure under the release rule

For [E05](../easy/E05-inventory-release-at-two-distinct-thresholds.md#4-policy), count time in decisions to either ROI horizon $N$. Keep basis $-w$, positive dislocation and quiet outside clocks. From the first positive mesh keep spot near the tick nearest $P_0$ plus .27 tick. Substitution excludes either IOC. Maker and mixed post unfilled pairs at $1,3,\ldots,N-1$ (Slow $1,4,\ldots,N-2$) until the final pair. At its effect raise spot $4w$ (Common two ticks), rejecting the sale. Fill the buy with one uninformed sell reaching $12w$ (queued for that clearing on Slow), or 33 uninformed one-lot sells through Common’s 32 prior lots.

For taker require dislocation to flip negative just before $N-1.5$ (Slow $N-3$). On Common move one further tick down at $N-1.25$ to restore ask depth. The buy submitted at $N-1$ (Slow $N-2$) fills, including on Calm. Slow’s report arrives after the last decision. These open price cells have positive probability.

In the final quarter-step one lot remains with no live or pending order. Require $n$ same-sign news shocks (Common on A1), or informed misses of reach in $(-w,0)$ on Calm and Large-tick. Each moves spot by $J$ in absolute value. Funding and rewards remain bounded. The [held-lot bound](#fixed-horizon-tails-with-a-held-lot) gives both $\Theta_T(x\log x)$ orders under operating credit before numerical caps. In 24 prescribed hour-long histories, all 144 continuations with one, three or nine shocks of either sign verified $\pm nz_0J$ to relative error below $1.1\times10^{-12}$. [T §11.3] [T §14.1]

#### Terminal exposure under the exit-depth test

For [E06](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#4-policy), measure time in decisions to either ROI horizon $N$. Keep basis $-w$, positive dislocation and quiet outside clocks. From the first mesh keep spot close to the tick nearest $P_0$ plus .27 tick, using minus .27 tick for isolated continuous takers. In the reduced books choose positive depth sign on passive paths and negative on taker paths. Both required lots pass the exit test. No earlier fill qualifies for a discount.

Maker and mixed submit unfilled pairs at $1,3,\ldots,N-1$, or $1,4,\ldots,N-2$ on Slow, through the last pair. At its effect raise spot by $4w$ (two ticks on Common). This rejects the sale. Fill the buy with one uninformed two-lot sell reaching $12w$, queued for that clearing on Slow. On Common use 34 one-lot sells through 32 prior lots.

For taker flip dislocation negative just before $N-1.5$ (Slow $N-3$, also flipping basis to $+w$). On Common lower spot one further tick at $N-1.25$. The two-lot purchase fills within the protected limit. Slow reports after the last decision. The required price cells have open interiors. Finitely many such conditions have positive probability.

The final quarter-step now has two lots and no executable dealer order. Require $n$ same-sign news shocks (on A1 for Common), or informed misses with reach in $(-w,0)$ for Calm and Large-tick. Funding and rewards remain bounded. Under operating credit before numerical caps, the [held-lot result](#fixed-horizon-tails-with-a-held-lot) gives both $\Theta_T(x\log x)$ orders. Across 24 hour-long prefixes all 144 continuations with one, three or nine shocks of either sign verified the gain change $\pm2nz_0J$ within $1.01\times10^{-12}$ relative error, including settlement. [T §11.3] [T §14.1] [arXiv:1806.05849 pp. 5–7]

#### Terminal exposure after a sweep pause

For [E07](../easy/E07-pausing-the-exposed-side-after-a-sweep.md#4-policy) let $N=T/\Delta$ at either ROI date. Keep basis $-w$, positive dislocation and quiet outside clocks. After the first mesh keep spot near the closest opening tick plus .27 tick. Use minus .27 on isolated continuous taker paths. On reduced books choose positive depth sign for passive paths and negative for taker.

Maker and mixed submit at decisions $1,4,\ldots,N-2$ on continuous books or $1,5,\ldots,N-3$ on Slow. Each unfilled pair stays valid for two decisions after effect. At the last admission raise spot $4w$ (two ticks on Common), rejecting the sale. The bid still appears in the private ledger at $N-1$. Just after that decision and before $N-.75$, let an uninformed sell reach $12w$ on the isolated continuous books. On Slow queue this sale for clearing at $N-1$. On Common send 33 uninformed one-lot sells through 32 prior lots. No depletion report reaches a dealer decision before the horizon.

For taker flip dislocation negative just before $N-1.5$ (on Slow at $N-3$, also switching basis to $+w$). On Common lower spot another tick at $N-1.25$. The purchase fills at $N-.75$ or on Slow at $N-1$ with a later report. All these finite counts and open price cells have positive probability.

The final quarter-step now has one held lot and no executable order. Require $n$ same-sign news shocks (on A1 for Common) or informed misses with reach in $(-w,0)$ for Calm and Large-tick. The [held-lot bounds](#fixed-horizon-tails-with-a-held-lot) give both $\Theta_T(x\log x)$ negative log-tail orders under operating credit before numerical caps. From 24 hour-long prefixes, 144 continuations with one, three or nine shocks of either sign verified gain changes of $\pm nz_0J$ to relative error below $2.47\times10^{-12}$ including funding. [T §11.3] [T §14.1] [arXiv:1806.05849 pp. 5–7]

#### Terminal exposure under the marginal-lot test

For [E08](../easy/E08-capping-the-marginal-toxic-lot.md#4-policy), follow the quiet price and sign histories in [the exit-depth example](#terminal-exposure-under-the-exit-depth-test), with the same final effect, rejected sale and outside sells for maker and mixed. At the .27 tick offset the Toxic flow bid and ask would respectively earn $.585w$ and $.815w$ before the conditional move of $1.1w$. Thus each posts one lot. In every other preset the loss on the second lot is at most $.35w$, below the $.5w$ reservation half-width. Both passive orders post two lots there. The two-lot outside sale reaches the live buy even when only one lot is posted. On Common the 34 single sales remove 32 prior lots and both posted lots. Takers instead use the final dislocation reversal and the two accessible lots within the IOC limit in all eight markets. [T §14.1] [arXiv:1806.05849 pp. 5–7]

Consequently $q=z_0$ for Toxic flow maker and mixed and $q=2z_0$ otherwise on these paths. At either ROI date a whole number of submission cycles fits the horizon. Keeping every earlier cohort unfilled costs a finite amount under operating credit. Before the last quarter-step all executable orders are gone. Apply the [held-lot proof](#fixed-horizon-tails-with-a-held-lot) with either sign of news, or informed misses on Calm and Large-tick. Both negative log-tail orders are $\Theta_T(x\log x)$ before numerical caps. Across 24 prescribed hour-long prefixes all 144 continuations with one, three or nine shocks of either sign changed terminal gain by $\pm n|q|J$ to relative error below $1.01\times10^{-12}$, including settlement. [T §11.3] [T §14.1]

#### Terminal exposure after a one-tick improvement

For [E10](../easy/E10-improving-one-tick-against-a-same-side-backstop.md#4-policy), let $N=T/\Delta$ be the even number of decision intervals to either ROI date. Keep basis $+w$, positive dislocation and quiet outside clocks. From the first mesh keep spot near the tick nearest the opening reference plus .27 tick. [Outside width](environment.md#when-can-the-one-tick-dealer-cross) determines two cases.

* Above two ticks, choose the negative depth sign. Substituting these values gives an eligible sale alone. Maker and mixed submit at decisions $1,3,\ldots,N-1$. Keep all but the last offer unfilled until expiry. Taker is idle.
* At one or two ticks, start with the positive depth sign. The ask has only four lots, and the bid fails the concession floor. Flip depth just before $N-1.5$ on continuous books or $N-3$ on Slow block. At $N-1$ or respectively $N-2$ the dealer sends a sale. The immediate reservation now qualifies. Taker and mixed execute at the bid. Maker rests one tick above that bid.

Fill the last resting sale with one uninformed buy. On Common it reaches the improved price first. On isolated books choose reach $12w$, with the purchase queued for the $N-1$ clearing on Slow. Large-tick uses the reduced allocation at a shared price. Each finite history permits an open set of price increments. The last quarter-decision has a one-lot short and no executable order. Require $n$ news moves with sign $s$ on the underlying, using A1 on Common. On Calm and Large-tick instead use informed misses with reach near $-w/2$. The change is $-snz_0J$ with shock magnitude $J$. Bounded settlement and the [held-lot bounds](#fixed-horizon-tails-with-a-held-lot) give both $\Theta_T(x\log x)$ negative log-tail orders on the operating law before numerical caps. For the 19 active cases use .26, .27 and .28 tick offsets over twelve decisions and .27 over an hour. All 456 signed continuations at $n=1,3,9$ verified the cash change to relative error below $1.01\times10^{-12}$. [T §11.3] [T §14.1] [arXiv:1806.05849 pp. 5–7]

## Finite-horizon distribution, inventory and convexity

**Transient law.** Specify an initial phase or mixture $p_0$ including inventory, active orders, signal and clock phase. For ROI, let $C>0$ be the capital reserved for the policy's full admitted order and position limits. Use the same capital through the horizon. From $G_T(\theta)=p_0 e^{TK(\theta)}\mathbf1$, or its block analogue, the derivatives of $\log G_T$ at zero are the **finite-horizon** cash cumulants $k_n(T)$. Division by $C^n$ gives ROI cumulants. Report mean, standard deviation, standardized skew, excess kurtosis, strict loss probability, quantiles at .01, .05, .50, .95 and .99, and mean ROI in the worst .05 of outcomes. One day is 86,400 seconds and thirty days is 2,592,000 seconds on the continuous catalogue clock. Use an actual initial distribution instead of an implicit large-time limit if the process starts flat or from a prefunded spot endowment. Substituting $Tc_n$ loses the endpoint and transient terms. [arXiv:1501.00676 pp. 3–8] [arXiv:2301.00224 pp. 5–6] [arXiv:1812.00595 pp. 12–14]

Our quantile convention is the lower generalized inverse $Q_p=\inf\{r:F(r)\ge p\}$ of the ROI CDF. Signed lower expected shortfall is $\alpha^{-1}\int_0^\alpha Q_u\,du$. If $v=Q_\alpha$ has mass, use
$$
\mathrm{ES}_{\alpha}=\frac{E[R\mathbf1_{R<v}]+v(\alpha-\Pr(R<v))}{\alpha},\qquad R=Y_T/C .
$$
This weights exactly a fraction $\alpha$ of outcomes. A positive signed ES means even the mean of that worst fraction is a gain. For loss probability at zero, keep all of the atom at zero out of the count. Never approximate the loss probability by half an atom without labeling the convention. [arXiv:2603.09164 pp. 8–9, 24–25] [T §20.5]

For a small finite model one can invert the **finite-horizon** characteristic function $\phi_T(u)=G_T(iu)$ or enumerate a lattice distribution. Here is the inversion formula including its atom. For $\epsilon>0$, differentiating $\int_0^\infty e^{-\epsilon u}\sin(uy)du/u$ in $y$ and integrating back gives $\arctan(y/\epsilon)$. Take $y=Y_T-x$, integrate over the finite-horizon law, and let $\epsilon\downarrow0$ by bounded convergence on the arctangent side. This yields
$$
\Pr(Y_T<x)=\tfrac12(1-\Pr(Y_T=x))-
\lim_{\epsilon\downarrow0}\frac1\pi\int_0^\infty
 e^{-\epsilon u}\frac{\operatorname{Im}(e^{-iux}\phi_T(u))}{u}\,du.
$$
Obtain the inclusive CDF by adding the atom. Resolve or bound the atom from the jump/no-fill law, and test the truncation and quadrature errors by independently increasing range and resolution. Gaussian and enumerated finite cases need no numerical inversion. Else use independent draws from the specified finite-horizon model with quantile and tail-count uncertainty. For rare loss, report an upper confidence bound if none of the paths lost: $N$ independent paths have zero losses with probability $(1-p)^N$, so the one-sided 95% bound is $1-0.05^{1/N}$. A Gaussian central approximation is only leading order under mixing and finite variance; it needs an error or comparison check at the requested tail probabilities. A Gaussian or fourth-cumulant fit by itself cannot certify the tails. [T §11.2] [T §20.5] [arXiv:2106.06982 pp. 11–13]

**Inventory.** Marginalize $\pi$ over phase coordinates to obtain $\Pr(q=x)$, $q_{\rm rms}=(\sum_i\pi_i q_i^2)^{1/2}$, and attainable position bounds. Include intra-block extrema in the bound and specify boundary versus calendar-time RMS when the position changes within a block. With several assets give per-leg and net factor exposures plus $E_\pi[q^\top\Sigma q]$. If a single scalar inventory statistic is needed for a headline, use the traded leg in share equivalents and name it. The continuous mixing time scale is $\tau=1/\min_{\lambda\ne0}(-\Re\lambda(Q))$. For a block phase law $P$, $\tau=-B/\log|r_2|$, where $|r_2|$ is the largest subunit eigenvalue modulus after removing the stationary mode. These definitions follow from $e^{t\lambda}$ and $r_2^n$; a Jordan block can add polynomial transients. A unit-modulus nonstationary mode precludes mixing on that clock. For a cyclic deterministic funding phase sample entire cycles or give phase-conditional laws. If only inventory's conditional expectation is of interest an orthogonal slow mode may never appear in its autocorrelation; give the full chain gap and any separately justified observable time. With a singleton state there is no decaying mode. [GLF pp. 10–12, 31–33] [T §7.4] [arXiv:2301.00224 pp. 19–20]

**Convexity.** Fix the reference asset and the initial distribution. At horizons $h=\Delta$ and $h=\tau$, draw the *joint* increment $x=\Delta S,\ y=\Delta W$ over the same interval. The fit is $a_h+\beta_h x+\tfrac12\Gamma_h x^2$. Thus $\beta_h$ has units of shares and $\Gamma_h$ shares per price unit. State the factor direction of a portfolio regression. With $v=(1,x,x^2)$, the normal equations are $E[vv^\top]b=E[vy]$, giving $\beta=b_2$, $\Gamma=2b_3$ with indices starting at one. This follows by setting the derivatives of the mean squared residual to zero. Singular designs identify only a subspace: with two possible values of $x$, curvature can be arbitrary at the same fit. Report “unidentified” and the support reason. If $\tau$ is undefined report the decision-interval fit and the reason for the missing second horizon. The population target requires the pertinent second and fourth moments. Obtain the moments from mixed derivatives of $E[e^{\theta y+\varphi x}]$ at zero, or compute least squares on jointly simulated paths with held-out uncertainty. An independent simulated price path destroys the exposure being measured. A martingale book can have a zero unconditional slope yet a large signed beta conditional on inventory. [T §20.6] [T §20.7] [T §5.4] [arXiv:1303.7177 pp. 20–25]

## Capacity, sensitivities and operating limits

Define a reproducible experiment for each policy parameter and each market input. Unless the strategy prescribes recalibration, hold its parameter vector fixed and rerun its declared decision rule, constraints and executions on the perturbed market. Exponential tilting above instead keeps the original policy and environment fixed. A flow or volatility intervention can change both the stationary inventory law and per-state rewards. For any positive scalar $x$ and nonzero edge define $E_x=x\partial_x\mu/\mu$. With a signed fee the same algebraic elasticity applies away from zero; at a zero or signed break also quote the marginal slope in dimensional units. At $\mu=0$ give one-sided edge slopes. Avoid log-transforming a rebate, a negative edge or a zero rate. These are model interventions, and later empirical estimates need an actual source of variation. [T §13.6] [T §17.5] [T §20.6]

| Entry | What changes and what the reader gets |
|---|---|
| Capacity | Scale all intended primary quote sizes by $z/z_{\rm base}$, state how hedges and capital limits respond, rerun allocation and accounting, and report $E_z$. Find the first sign change from positive to nonpositive marginal edge on the feasible branch; also report other local extrema if the branch is nonmonotone. On lots compare $\mu(z+z_0)-\mu(z)$ and bracket an optimum by legal sizes. Report a boundary optimum, unreachable threshold, or unbounded plateau explicitly. |
| Volatility | Vary the Brownian volatility scale proportionally on the affected legs. Keep correlations, jumps and other physical inputs fixed unless their structural dependence is stated. Report elasticity and break-even volatility. |
| Toxicity | Change conditional adverse move amplitude while keeping informed fraction and trade-size law fixed, or name an alternative incidence intervention. A change in cash gain on the new fill alone omits the mark on old inventory. Report elasticity and break-even choice. |
| Flow | Scale baseline arrival intensities at fixed reach, mark and excitation parameters. In a liquidity-sensitive price law retain any specified mechanical consequences. Report elasticity and break-even intensity. |
| Fees | Report separate maker/taker partials if both matter, or specify a scalar schedule shift and its precise units and incidence. Recompute fee-inclusive executable prices, roles and order admission. Report flat regions of a tier with their boundary step if a derivative alone is uninformative. |
| Decision latency | Vary $\Delta$ with physical feed, network, price, flow and venue clocks fixed. Vary effective arrival delay separately if the mechanism depends on it. Reevaluate stale quotes, eligibility and missed fills. Report elasticity and the set of profitable intervals or its verified brackets. |
| Latency class | Use the supremum of profitable admissible decision intervals. Under 0.1 s and at least 1 ms is **ms**; 0.1–10 s inclusive is **s**; above 10 s is **min**. At an open break, the supremum can itself have zero edge. State “none” if the profitable set is empty, and “at least” at a finite search boundary without a global bound. |
| Complexity | Give time and memory per live event as functions of books, depths, asset count and state dimensions; separate stored offline tables, precomputation and verification simulation. Time the actual Python decision branch on representative admissible states, including boundary cases, and record clock/machine, number of draws and an upper observed duration or quantile. Test against the 10 ms, 8 GB, 30 min/8-core limits and the minimum viable decision interval. |

For a smooth root, a sign-changing bracket plus bisection supplies an error interval; check residual in edge units. Local elasticities computed numerically must be stable when the perturbation is halved. At steps give left/right finite changes and the event that changes eligibility. A grid with no sign change gives evidence only on that grid. Proving a global break requires monotonicity, a bound covering the rest or a search of all finite admissible cells. Risk-neutral zero-edge inactivity has zero risk and undefined Sharpe. Treat abstention separately when comparing a mode frontier. [T §13.6] [T §14.5] [T §17.5]

### Comparing paid edge on matched paths

Use one independent market seed per path. Within a path vary the input, keeping the seed and initial condition fixed. Retain the policy’s actual effect on fills, commitments and later cash for every variant. Three successive measurement windows allow the first to warm up the account and the last two to estimate a rate and check for drift. For a prescribed minimum length $T_0$, let $P$ be the least common period of the decision, snapshot, message, batch and active fee and reward clocks, omitting inactive clocks. Use $T=P\lceil T_0/P\rceil$ seconds per window. An input change may alter $P$. The windows can therefore compare rates over different durations. Dependence within a seed belongs in the error calculation. [T §20.3] [T §20.5]

**Funding dates.** On a perpetual with operating credit, suppose the policy and physical evolution ignore accumulated gains. A hypothetical funding debit then leaves all holdings, orders and future eligibility unchanged. Express clocks in whole mesh units, set $g=\gcd(P,H_F)$, and let $U(t)$ denote the funding cash computed on the actual eligible balance at $t$. At each settlement the phase advances by $H_F/g$ modulo $P/g$. These integers are coprime, so each phase $0,g,\ldots,P-g$ occurs once per orbit. In a periodic operating law the mean funding rate is therefore
$$
\frac{g}{P H_F}\sum_{j=1}^{P/g} E[U(jg)].
$$
In each window subtract actual funding from gain before dividing by $T$. Add the sample average of $U(t)$ over all these phase occurrences divided by $H_F$. Check that every observation is a true pre-settlement snapshot. Starting transients can bias a short window. The substitution applies only to the mean. Retain the contractual dates for all terminal cash laws and for policies affected by wallet balances. In E04, enumerating payment residues verified 383 baseline and interval schedules, including 48 with seven distinct phases. [T §14.4] [Perpetual law](environment.md) · [Shared calculator](profile.py)

**A paired ratio.** Let $a_i$ be a scaled finite difference of edge and $b_i$ the baseline rate on the same path. A proposed elasticity $r$ satisfies the three-standard-error comparison exactly when
$$
(\bar a-r\bar b)^2\le9\,\widehat{\mathrm{Var}}(a-rb)/n.
$$
Here the variance uses divisor $n-1$ across independent paths. When $A=\bar b^2-9\widehat{\mathrm{Var}}(b)/n\le0$, the denominator is unresolved. Otherwise put $r_0=\bar a/\bar b$, $u=a-r_0b$ and $d=-9\widehat{\mathrm{Cov}}(u,b)/(nA)$. Expanding in $r-r_0$ gives the finite interval
$$
r_0+d\ \pm\ \sqrt{d^2+9\widehat{\mathrm{Var}}(u)/(nA)} .
$$
The interval is a sampling diagnostic. It leaves uncertainty about steps at ticks, model error and the choice of difference width. E04’s 120 narrow differences and 48 adjacent-clip comparisons produced 147 bounded ratios and 21 unresolved denominators. Substitution into the original inequality verified every finite endpoint. [T §20.5] [T §20.6]

For a nonlinear statistic such as the difference of two sample Sharpe rates, delete one complete seed at a time from both modes and recompute the difference $D_{(-i)}$. With independent seeds and a regular first-order expansion in the sample moments, a deletion changes a linearized sample mean by $(\bar x-x_i)/(n-1)$. Squaring and summing gives the following standard error, exact for a sample mean and first order for a smooth statistic.
$$
\widehat{\mathrm{SE}}(D)=\sqrt{\frac{n-1}{n}\sum_i (D_{(-i)}-\overline{D_{(-\cdot)}})^2}.
$$
Keep all dates of a path together, including when refitting sample weights. A zero or nearly zero estimated variance makes a Sharpe comparison unreliable. Use the same elapsed horizon for both rates. The resulting uncertainty is for that finite comparison. [T §20.5]

**Partly paired samples.** Suppose estimate $A$ uses $M$ independent paths and estimate $B$ shares its first $n$ paths. Set $a_i=(M-1)A_{(-i)}/M$ and $b_i=(n-1)B_{(-i)}/n$. With sample variance $s^2$ using the group’s size minus one as divisor, the squared standard error for $A-B$ is estimated by
$$
n s^2_{i\le n}(a_i-b_i)+(M-n)s^2_{i>n}(a_i).
$$
Omit the second term when $M=n$. Each nonempty group needs at least two paths. For two means, $a_i=A-x_i/M$ and $b_i=B-y_i/n$. Centering within the groups gives precisely the signed contributions of each independent draw to the difference, up to a common sign. For smooth fitted statistics apply this argument to their linearizations. This keeps the covariance on shared histories while allowing for different weights on the same draw. Tests on E05’s cash channels at $n=24$ and $M=24,48,64,128,152$ matched the direct mean calculation within $9\times10^{-14}$ relative error, with exact zero for constant channels. [T §20.5]

**Sensitivity to the choice of time step.** E04 compares a short-step projection with a second fit that treats the first hour separately and resamples each later hour independently. Write $z=y-EY$, $v=E[z^2]$ and $m_j=E[z^j]$ for a given hour’s cash law. Mixing a point mass at $y$ into this law with weight $t$ changes its mean at rate $z$. Differentiating the centered powers at $t=0$ gives $z^j-m_j-jm_{j-1}z$. Subtract $6v$ times the variance derivative for the fourth cumulant. Up to additive constants, the four derivatives are therefore
$$
I(y)=(z,\ z^2,\ z^3-3vz,\ z^4-4m_3z-6vz^2).
$$
For $n$ independent training paths the first-order uncertainty is the componentwise sample SD of $I$ divided by $\sqrt n$. The unweighted comparison adds a finite-sample allowance $(0,v,3v^{3/2},9v^2)/n$ on the corresponding cash scales. For $N$ hours add the first-hour uncertainty and $N-1$ times the continuing-hour uncertainty, allowing perfect correlation of the two estimates. Divide each order $j$ by $C^j$. For calibrated hours instead delete whole paths and refit as above. [T §11.2] [T §20.5]

Six times this estimate is E04’s numerical refinement threshold. It is a diagnostic for the two fitted clocks and has no claimed coverage probability. The fixed-start simulation checks separately require three standard errors. Differentiating the raw moment recurrence from $M'=(\log M)'M$ and independently solving the calibrated two-moment equations reproduced all 184 day and month thresholds to relative error below $2.2\times10^{-9}$.

**Diagnosing an hourly variance discrepancy.** A separate whole-path deletion check on the original fits put the Calm small-tick variance gap at 3.36 estimated standard errors. Let $s_j^2$ and $v_j$ be the variance of hour $j$ on the same $n$ training paths using divisors $n-1$ and $n$. Write $b_j$ for the fitted variance after averaging cash within bins. On independent two-hour paths use sample variances $u_j$ and covariance $c$. The hourly fit resamples independently. Expanding the variance of the two-hour sum gives the discrepancy
$$
u_1+u_2+2c-b_1-b_2
=\sum_{j=1}^2\left[(u_j-s_j^2)+v_j/(n-1)+(v_j-b_j)\right]+2c .
$$
This follows by inserting $s_j^2=nv_j/(n-1)$ and adding and subtracting $v_j$. The terms separate variation between samples, the choice of divisor, grouping within bins and omitted dependence across the hourly boundary. [T §11.2] [T §20.5]

On the 256-path Calm retry against the original 16 training pairs, the gap was $.00018621$ in squared settlement currency. The four contributions in order were $.00017401$, $.00000994$, less than $10^{-18}$ in magnitude and $.00000227$. The short-step fit was within one standard error at both horizons. This localized the repair to the pair of hourly cash distributions. See [E04’s physical checks](../easy/E04-recycling-inventory-through-size-at-fixed-ticks.md#8-derivations).

## Expression, scaling, value and later estimation

A table row has a mathematical expression, a sign and scaling regime, a calculator value at each admissible illustrative preset, and a status. **Exact** means exact for the declared model, with any evaluated number rounded; **leading order** names the limit, neglected term and validity range; **numeric** gives a converged grid or simulation estimate with its accuracy. Exactness of a discrete state equation does not carry over automatically to a continuous reference process it approximates. Use “unidentified”, “infinite” or “inapplicable” with a derivation when mathematically required. One input or state limit can make a metric singular. Never convert missing moments or failed tail tests to zeros. [T §11.2] [arXiv:2301.00224 pp. 9–17]

For scale checks write $A=wz_0$ in currency and $D=\Delta$ in seconds. In coordinates $Y'=Y/A,t'=t/D$, $\Lambda(\theta)=\Lambda_{\rm unit}(A\theta)/D$, where the subscript denotes the dimensionless SCGF. Thus an order-$k$ cumulant scales as $A^k/D$ times its dimensionless value, Sharpe as $D^{-1/2}$, $T_3,T_4,\tau$ as $D$, $\iota$ as $D^{-1}$, and $R^*$ as $A^{-1}$. Exponents need a sign/domain check in addition to units. A strategy must derive the *remaining* dependence on its regime numbers. State which groups move and which stay bounded away from zero or a break-even surface. Near a cancellation give the signed leading difference. Constants in $\Theta$ must be independent of the varied group. Quantile displacements can have a different order from the mean; give each. An exactly vanishing component has value zero identically. This dimensional identity follows by direct substitution into the log moment definition. [T §5.2] [arXiv:1501.00676 pp. 3–8]

| Metric | Estimator on a future observed series |
|---|---|
| Edge and attribution | Reconcile fills, jointly time-stamped common marks, fees, funding cash, claims, transfers and messages path by path. Estimate channel sum divided by elapsed time, time-weighted across regimes. Exclude external capital flows. Estimate fill-conditioned markout only at its stated lag. |
| Variance and Sharpe | Sum equal-clock increments into blocks longer than material dependence, use block variance divided by duration and mean-rate divided by its square root. Vary the block length and report uncertainty across nonoverlapping sessions; short-block serial covariance can materially change the answer. |
| Skew and kurtosis times | Estimate third central moment and fourth central moment minus three times variance squared on sufficiently long gain blocks, divide each cumulant by block duration and combine as defined. Examine stability versus duration and the sampling error of high moments. |
| Terminal loss exponent | At several horizons count strict losses; examine $-\log\hat p(T)/T$ with binomial bounds for independent blocks, or regenerate independent sessions. A zero count gives a bound. A fitted conditional marked kernel with held-out finite-horizon calibration is another estimator. |
| Buffer and drawdown exponent | For the named passage event estimate breach probabilities by initial buffer with comparable independent runs; for current drawdown use stationary time-sampled depths and account for serial dependence. Fit log survival slope only where well populated and compare to the fitted-kernel root. Keep peaks before the measurement window when required. |
| Tail class | Inspect empirical lower/upper support, survival curves, exceedance clustering and truncated-moment stability, along with known liquidation and jump rules. A finite sample alone cannot establish an exact MGF domain. |
| Convexity | Regress realized gain on matched reference increments using the fit and horizon above. Report coefficient uncertainty allowing overlapping windows, inventory conditioning and collinearity. |
| Inventory | Time-weight holdings and simultaneous per-leg collateral; record actual maxima, hard contractual bounds, and decay estimated from phase transitions or autocovariances of holdings. A realized sample maximum is a lower bound on attainable exposure. |
| Capital and ROI | Reconcile deposits, reserved orders and transferable collateral by account. On independent or dependence-adjusted horizon blocks at equal capital, compute standardized moments, the strict loss fraction, empirical quantiles and fractional-mass worst-5% mean. |
| Capacity and sensitivities | Estimate conditional fill/markout curves and feasible costs by size and book state; vary one calibrated input in the fitted policy evaluation at a time. Separately identify causal comparisons where fees, intensity or delays co-move with selection. Report one-sided changes at a tier or lot boundary. |
| Latency and compute | Join decision timestamps, matcher acknowledgments, actual fills and feed source timestamps on synchronized clocks. For latency viability combine those delays with the fitted execution law. Measure event runtime, memory high-water mark and offline clock/core use in the same production configuration. |

The later data requirements follow the thesis's execution-quality and attribution rules. The catalogue uses only the specified model and synthetic draws. [T §20.1] [T §20.2] [T §20.3] [T §20.5] [T §20.6] [T §20.7] [T §20.8]

## Worked example: a passive block maker

The **Gaussian block maker** verification contract in the environment fixes the cash, collateral and order-arrival laws. It isolates price risk between executions in a book that trades every block. Before each sweep the maker has posted $z$ shares on both sides, one offset $w$ from the venue's public peg. External flow determines whether it changes inventory sign or returns to the same position. The causal ordering matters: during the interval the old $q$ earns the common mark move. The index used by the peg moves away from the wealth mark on each side at the fill; the new inventory begins accruing Brownian risk after that sweep. This purposely constructed flow law makes an exact distribution possible. [Environment and verification inputs](environment.md#illustrative-verification-contracts) · [T §14.1] [GLF pp. 4–6]

Set $x_0=\lambda\Delta$, $F=x_0/(1+x_0)$, $V=Fz$, $u=V/2$, and $g=w-f_M-d-a\sigma\sqrt\Delta-\chi z$. Thus $g$ is effective capture per share, $d$ the toxicity component, $a$ the coefficient on price movement while stale and $\chi$ size-sensitive adverse selection. External orders buy and sell a total of $V$ shares across the two sides. Conditional on the next inventory $q'$, our buy volume is $(V+q'-q)/2$ and our sale volume its complement. Both are known to lie between zero and $z$ before the quote is sent. At prefill common price $S$, our bid fills at $S+D-w$ and our ask at $S-D+w$, with $D=d+a\sigma\sqrt\Delta+\chi z$. Each earns $g$ after fees and common-price marking. Our complete block gain is therefore $q\,\Delta S+Vg$. The cash reward does not depend on the unknown next sign. [T §14.1] [T §20.1]

The inventory transition $P$ has diagonal entries $(1+\rho)/2$ and off-diagonal entries $(1-\rho)/2$ with $0<\rho<1$. Because $q^2=u^2$ and the Brownian innovation is independent of the sign choice, $M(\theta)=P\exp(\theta Vg+\theta^2u^2\sigma^2\Delta/2)$. Multiplying by $\mathbf1$ gives the scalar exponential at every starting state. Conditional on the entire sign path, the wealth-noise integral at time $h$ is centered Gaussian with variance $u^2\sigma^2 h$ independent of the signs. Hence the unconditional law is Gaussian as well. For $h=n\Delta+r$ from immediately after settlement ($0\le r<\Delta$), mean gain is $nVg$ and variance is $u^2\sigma^2 h$. Cumulant rates are $\mu=Vg/\Delta$, $s^2=u^2\sigma^2$, $c_3=c_4=0$. The operating capital $C=m_{\rm init}P_0(z+u)$ includes the largest one-sided outstanding commitment. The true filled position is bounded by $u$, while the matcher reserves capacity for the whole open order. This contract assumes sufficient operating credit; a collateral stop would change its law. [arXiv:1501.00676 pp. 3–8] [arXiv:2301.00224 pp. 5–6]

For dimensionless scaling let $A_0=g/w$, $v=a\sigma\sqrt\Delta/w$, $t_d=d/w$, $k=\chi z/w$, $j_f=f_M/w$ and $v_S=\sigma\sqrt\Delta/w$. Then $A_0=1-j_f-t_d-v-k$. For $A_0>0$ and $0<\rho<1$, the following table states the expressions and positive-order scalings; zeros shown here are identities. All entries are exact under the verification contract.

| Metric | Derivation and scaling law |
|---|---|
| Edge and variance | Gross spread, fee, and adverse execution contribute $(V/\Delta)(w,-f_M,-D)$, with all other channel means zero. Net edge is $\Theta((wz/\Delta)\min(x_0,1)A_0)$ since $F=x_0/(1+x_0)$. Variance is $\Theta((wz)^2\min(x_0,1)^2v_S^2/\Delta)$ from the marked position. |
| Sharpe, skew and kurtosis | $\mu/s=2A_0/(v_S\sqrt\Delta)$, positive of that order. Higher Gaussian cumulants vanish, hence signed $T_3=T_4=0$. |
| Tail class and exponents | Gaussian gain at every horizon. Minimizing the quadratic SCGF gives $\iota=2A_0^2/(v_S^2\Delta)$ and its negative zero gives $R^*=8A_0/(wzF v_S^2)$, each positive and of its displayed order. Moving the deterministic spread credits from block end to a continuous drift changes the wealth path by at most $Vg$ at every time, leaving the infinite-buffer log rate unchanged. |
| Inventory, covariance and convexity | The two boundary positions have probability $1/2$ each by symmetry; bound and RMS are $u=\Theta(z\min(x_0,1))$. The nonstationary eigenvalue is $\rho$, giving $\tau=-\Delta/\log\rho=\Theta(\Delta/(1-\rho))$ as $\rho\uparrow1$. Symmetric Gaussian innovations make $\operatorname{Cov}(y,x^2)=0$, so $\Gamma_h=0$. In stationarity opposite signs cancel and $\beta_h=0$. From fixed $q_0$, add $E[q_i]\sigma^2\Delta$ for each complete increment and $E[q_n]\sigma^2r$ for the remainder, then divide by $\sigma^2 h$. This gives $\beta_h=q_0[\Delta(1-\rho^n)/(1-\rho)+r\rho^n]/h$ at both $h=\Delta,\tau$. Its sign follows $q_0$ and its magnitude is $\Theta(\lvert q_0\rvert\min(1,\Delta/[h(1-\rho)]))$. |
| Capital and ROI | $C=\Theta(m_{\rm init}P_0 z)$. For $n$ complete blocks and elapsed time $T$, let $M=nVg/C$, $H=u\sigma\sqrt T/C$. Mean and SD are exactly $M,H$, skew and excess are zero. $Q_p=M+H\Phi^{-1}(p)$, median $M$, other fixed quantile displacements of order $H$. Worst-fraction signed ES is $M-H\phi(\Phi^{-1}(.05))/.05$ by integration of the normal density. Loss probability $\Phi(-M/H)$ has large-positive-$b$ order $\Theta(e^{-b^2/2}/b)$ for $b=M/H$; integration by parts bounds the normal tail between $\phi(b)b/(1+b^2)$ and $\phi(b)/b$. |
| Capacity | $\partial_z\mu=(F/\Delta)(g-\chi z)$, so $E_z=1-k/A_0$. An interior maximum is $z^*=(w-f_M-d-a\sigma\sqrt\Delta)/(2\chi)$; profit is positive for $0<z<2z^*$ when the numerator is positive. In units of current size its order is $(1-j_f-t_d-v)/(2k)$. |
| Sensitivities | Differentiate $\mu=\lambda zg/(1+\lambda\Delta)$. In order $(\sigma,d,\lambda,f_M,\Delta)$ the elasticities are $-v/A_0,-t_d/A_0,1/(1+x_0),-j_f/A_0,-F-v/(2A_0)$. These signed orders apply away from zero denominators. Flow has positive elasticity and contributes no net income at zero flow. Fee elasticity changes sign under a rebate, while $\partial_{f_M}\mu=-V/\Delta$. |
| Breaks and latency | Setting $g=0$ gives $\sigma^*=(w-f_M-d-\chi z)/(a\sqrt\Delta)$, $d^*=w-f_M-\chi z-a\sigma\sqrt\Delta$, $f_M^*=w-d-a\sigma\sqrt\Delta-\chi z$. At positive $g$, $\lambda^*=0$. The profitable interval has supremum $\Delta^*=[(w-f_M-d-\chi z)/(a\sigma)]^2$ when the numerator is positive. Normalize each by its baseline, e.g. $\Delta^*/\Delta=[(1-j_f-t_d-k)/v]^2$. Within the hardware window classify by that upper break. |
| Compute | Determine two prices and two sizes. Update at most two fills and one inventory state per block. Work, memory and policy preparation are $\Theta(1)$ per contract, with no offline optimizer. Simulation of $N$ paths through $n$ blocks separately costs $\Theta(Nn)$. |

<!-- worked:begin -->
| Gaussian block maker · illustrative | Shared calculator value |
|---|---:|
| Spread / fees / markout per second | 0.053 / -0.005 / -0.0408 |
| Net edge / variance per second | 0.0072 / 1.35 |
| Sharpe per square-root second | 0.006196773354 |
| Signed skew time / kurtosis time | 0 s / 0 s |
| Loss exponent / capital-breach exponent | 1.92e-05 per second / 0.01066666667 per currency unit |
| RMS / position bound / relaxation | 6 shares / 6 shares / 150 s |
| Beta from positive inventory, decision and relaxation horizons | 6 / 4.547962867 shares |
| Stationary beta / gamma at both horizons | 0 / 0 |
| Capital / size elasticity / capacity | 60000 currency / 0.33333333 / 30 shares |
| Elasticities (volatility, toxicity, flow, fee, interval) | -4.1666667, -0.83333333, 0.5, -0.69444444, -2.5833333 |
| Breaks in their respective physical units | 0.24012497, 0.066, 0, 0.061, 92.256 |
| Timing and cost | min · constant decision work and storage |

| Illustrative ROI | Mean | SD | Skew | Excess | Strict loss | Q01 | Q05 | Q50 | Q95 | Q99 | Worst-5% mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 day | 0.010368 | 0.0056920998 | 0 | 0 | 0.034267575 | -0.0028738042 | 0.001005329 | 0.010368 | 0.019730671 | 0.023609804 | -0.0013731671 |
| 30 days | 0.31104 | 0.031176915 | 0 | 0 | 9.6470658e-24 | 0.23851165 | 0.25975854 | 0.31104 | 0.36232146 | 0.38356835 | 0.24673098 |
<!-- worked:end -->

## Numerical verification and interpretation

Reproduce the worked table with `python3 -B strategies/framework/profile.py worked` from the repository root. The exact Gaussian quantile and ES calculation uses the normal CDF and inverse CDF after verifying the conditional Gaussian payoff law. The calculator also obtains its edge, variance, gap and exponents through the same transition kernel used for other finite-state policies. A separate ledger simulation, which updates cash at bid/ask execution prices and then marks the new inventory, checks the derivation from the order sequence.

For the seven-state acceptance case the tilted matrix includes $q^2\sigma^2\theta^2/2$ on the diagonal and the full simultaneous mark on the two outgoing fills. At the upper bound retain the ask and suppress the bid. The calculator gives $c_1=0.796713471$, $c_2=1.343009881$, $c_3=-0.316177414$, $c_4=8.529304073$, $\iota=0.196080080$, $R^*=0.738772879$, RMS $1.654301686$ and relaxation $3.062448641$ seconds. The conditional finite mean over four seconds from flat is $3.279086672$; $4c_1$ values an initially stationary book instead.

To compute derivatives, expand $K(\theta)=\sum_{j\ge0}K_j\theta^j$, its dominant eigenvalue $r$ and right vector $h$ in the same power convention. Fix $h_0=\mathbf1$, $\pi h_k=0$ for $k>0$, $r_0=0$ in continuous time or 1 for a block. Collecting the coefficient of $\theta^k$ in $Kh=rh$, form
$$
d_k=\sum_{j=1}^k K_jh_{k-j}-\sum_{j=1}^{k-1}r_jh_{k-j},
\qquad r_k=\pi d_k,\qquad
(K_0-r_0 I)h_k=r_k\mathbf1-d_k.
$$
Solve with the normalization in place of one dependent equation. Continuous cumulants equal $k!r_k$. For a block write $r=e^l$, so $l_k=r_k-\sum_{j=1}^{k-1}j l_j r_{k-j}/k$; multiply by $k!/B$. This follows from differentiating $r'=l'r$. The acceptance check also evaluates the isolated eigenvalue at 96 complex angles on each of two radii. In its locally analytic series the discrete Fourier coefficient at $k$ extracts $r_k$ plus coefficients $k+96j$ scaled by successive powers of the radius. The largest relative discrepancy over four derivatives and both radii was $1.3\times10^{-11}$. This is a numerical cross-check at the tested scales; other grids need their own conditioning checks. [arXiv:2301.00224 pp. 19–25]

The seven-state fixed-start simulation uses 500,000 paths, seed 20261211. Sample means at tilts $-0.6,+0.6$ were $0.307578\pm0.002041$ and $16.9338\pm0.1010$ (one standard error), versus exact finite transforms $0.306475$ and $16.9580$. Strict loss occurred with frequency $0.043666\pm0.000289$, consistent with the stipulated $0.0437$. From flat, no fill has probability $e^{-16 e^{-0.75}}=0.000521989$. This is precisely the atom at zero: after a first fill the path spends positive time at nonzero inventory and the conditional Gaussian variance is positive. Independent characteristic-function inversion gives strict loss $0.0434348$; adding half the atom yields $0.0436958$. The printed target is consistent with that symmetric inversion convention. All catalogue losses use the strict event, and the simulator also checks the target as printed.

The worked model's six-block simulation from positive inventory used 350,000 paths, seed 74251. The mean and four negative/four positive transform comparisons all came within 1.07 standard errors of the finite kernel. The independent bid/ask ledger run came within 0.61 standard errors on the mean and four transform points. Both tests used their first prescribed seed. For a general policy use independent paths with a finite second moment of the sampled exponential (so $2\theta$ is admissible), at least four distinct nonzero tilts spanning both signs, and a fixed starting phase. Report the sample mean, sample standard deviation divided by $\sqrt N$, and discrepancy. Retain any first miss; recheck once with a new seed and four times as many paths. Investigate the model or computation after a second miss. A Monte Carlo success at a few arguments checks those arguments. It does not certify a far-tail probability by extrapolation.

**A test can miss a concentrated transform.** For $X=e^{\theta Y}$, write $M=EX$. The relative standard error of the mean of $n$ independent draws is $\sqrt{(E[X^2]/M^2-1)/n}$. The sample itself can severely underestimate this error when the largest contributions are missing. To quantify this, fix a cutoff with $q=\Pr(X\le x)>0$ and conditional mean $m<M$ and standard deviation $s>0$ below or at the cutoff. Conditional on all $n$ draws satisfying the cutoff, they remain independent. Let $I$ indicate $\bar X+3S/\sqrt n\ge M$ with $S^2$ the unbiased sample variance, and $p=E[I]$ on that conditional law. Multiplying the inequality by $I$ and taking expectations gives
$$
p(M-m)\le E[I(\bar X-m)]+3E[IS]/\sqrt n
\le (s/\sqrt n)\big[\sqrt{p(1-p)}+3\sqrt p\big].
$$
The two bounds use the covariance inequality and $E[S^2]=s^2$. For $D=(M-m)\sqrt n/s>3$, solve $D\sqrt p\le\sqrt{1-p}+3$ for $\sqrt p$. A one-sided miss thus has unconditional probability at least
$$
q^n\left[1-\left(\frac{3D+\sqrt{D^2-8}}{D^2+1}\right)^2\right].
$$
When $s=0$ the conditional miss is certain. Exhaustive checks on three finite laws with 4, 6 and 8 draws gave lower bounds .0081, .88445 and .72138 versus probabilities .2025, .88584 and .90174. On E04’s fitted Toxic mixed first-hour law, at the outer negative tilt, the bounds exceed 25.65%, 13.32% and 5.63% for 16, 64 and 256 paths respectively. These are bounds under that fitted law. Record the original result, follow the fixed retry rule and diagnose any second miss. [T §11.2] [T §20.5]

### Accuracy of a numerical profile

**Small higher cumulants.** The eigenpair calculation takes the zero-order eigenvalue as one. In a long cycle even a tiny loss of transition mass can matter. For example, let a centered one-state cycle have variance $v$ and fourth central moment $m_4$. If rounding multiplies every coefficient by $1+\delta$ but the recurrence takes the constant term as one, the computed fourth cumulant is $(1+\delta)m_4-3(1+\delta)^2v^2$. Its error is $\delta(m_4-6v^2)-3\delta^2v^2$. Near $m_4=3v^2$ the relative error can be large. Check that each zero-order row mass is within $10^{-10}$ of one. Divide that row of **every** cycle coefficient by the same zero-order mass before differentiating. This removes the common scale error. It cannot restore a missing transition. [Cumulant recurrence](#numerical-verification-and-interpretation)

As a check let each of 900 independent one-second payments equal $+1,-1,0$ with probabilities $p/2,p/2,1-p$, splitting zero into 86 identical outcomes. Then $c_4=p-3p^2$. For $p=.333334,.333335,.333336$ the largest relative error fell from $9.0\times10^{-5}$ to below $1.34\times10^{-7}$. On the 32 pooled Common histories in [E04](../easy/E04-recycling-inventory-through-size-at-fixed-ticks.md#8-derivations), the 4 s mixed fit initially missed by $1.25\times10^{-5}$ in $c_4$. The normalized result was $-7.3921765\times10^{-17}$. These precision checks concern aggregation of the same trades.

For that fit and the 2 s taker fit, extracting the fourth or third harmonic directly from the log eigenvalue lost precision. Instead let $A$ be the tilted cycle matrix, $Av=rv$, fixing one nonzero coordinate of $v$ at one. Differentiating once and twice gives
$$
(rI-A)v'+vr'=A'v,\qquad
(rI-A)v''+vr''=A''v+2(A'-r'I)v'.
$$
Set both derivatives of the fixed coordinate to zero. With cycle length $H$, apply the same contour calculation to $(r''/r-(r'/r)^2)/H$ to recover $c_2,c_3,c_4$ from harmonics 0, 1 and 2. This reduces amplification of absolute numerical error at small arguments. Independently differentiate $\log\operatorname{tr}(A^n)/(nH)$ using 35-digit arithmetic. The trace sums eigenvalue powers, so near a simple, strictly dominant root the other terms decay geometrically, including after finitely many derivatives. At $n=1,2,4$ the two fitted laws agreed with their normalized recurrences within $10^{-9}$ relative error. The 64-point curvature checks at both radii agreed within $2\times10^{-9}$. [T §11.2] [arXiv:2301.00224 pp. 19–25]

**Rare paths and attainable inventory.** A cycle row can sum to one at machine precision even if the product has lost the sole route to a different inventory. For a segment let $P_{ij}$ indicate a possible endpoint $j$ from $i$ and let $V_{ij}$ indicate a visit to $j$ at any step start. For one step, $P$ is the positive support of the transition matrix and $V=I$. Compose segments in chronological order over Boolean arithmetic.
$$
(P_1,V_1)(P_2,V_2)=(P_1P_2,\ V_1\lor P_1V_2).
$$
A visit occurs in the first segment or follows some possible first endpoint into the second segment. Compare both arrays with the positive entries of the numerical transition and occupation blocks. Checking rows reached numerically from the declared start suffices. The first missing edge of any lost path must leave a row still reached numerically. If either comparison fails, withhold the operating statistics. The log-space finite transform can still measure the missing probability. [Periodic phase calculations](#from-executions-to-a-law-of-wealth)

For example, enter state 1 from 0. At each of $n$ steps, remain in 1 with probability $1/2$, otherwise fall to 0 and stay there for the remaining steps. Only a survivor enters state 2 at settlement. Its log probability is $-n\log 2$. If state 2 persists, this rare path changes the eventual class. If all states reset to 0 one step later, it still changes the maximum inventory from one to two. At $n=1100$ the ordinary product lost the transition in both examples. The check caught both losses. At $n=900$ the calculator identified the competing transient cycle in the first case and recovered the two-lot bound in the second.

A finite grid can contain states the declared start can never reach. Restrict both the cash kernel and its inventory coordinates to the accessible support. If a block chain has an acyclic transient prefix, it spends at most one block per transient vertex before entering a closed class. Each such step has finite exponential moments in the finite-mark/Gaussian model. For a single irreducible closed class the finite sum of prefix transforms changes the log moment by a bounded term at fixed tilt as time grows. Its long-run cumulants therefore come from that class, while the fixed-start ROI calculation still includes every prefix gain. The position bound includes the prefix. A one-time loss followed by zero recurrent gains can persist at every terminal horizon. In such a case the recurrent class alone cannot establish an infinite strict loss exponent. A transient cycle can also support unusually long survival under a tilt. The calculator reports this case for separate analysis. [arXiv:1501.00676 pp. 6–9, 19–22] [arXiv:2301.00224 pp. 5–6, 19–24]

For a finite atomic distribution whose direct support is expensive to enumerate, split a path at a middle phase. Conditional on its phase there, sum the right-half CDF below each remaining cash threshold against the probability of its left-half path. The same sums of probabilities and cash first moments give strict loss, generalized-inverse quantiles and fractional-atom ES. Use exact comparisons of the declared binary cash amounts at the threshold. The one-visit batch example with one prior lot, two dislocation signs, one tick subdivision and one-lot index reservations on both sides gives strict loss 0.3193674545 and signed ES −0.00033716765 in cash at four seconds under the dimensional Common inputs, starting at the positive dislocation. This checks that numerical reduction under its own published-index and replenishment assumptions. [Environment and batch contract](environment.md#illustrative-verification-contracts) · [T §20.5]

For longer incommensurate atomic sums the calculator bounds the effect of quadrature on the distribution. Let $Y$ be terminal gain and smear the numerical inversion with an independent $U$ supported on $[-\epsilon,\epsilon]$. Then $Y-\epsilon\le Y+U\le Y+\epsilon$ under this coupling. Quantiles and worst-fraction means shift by at most $\epsilon$, and CDFs at $-\epsilon$ and $+\epsilon$ of the continuous smoothed law enclose the strict loss probability. The smoothing kernel is the sum of eight independent uniforms and has a Fourier transform given by the product of their sinc transforms. Cell width, the omitted Fourier tail and the possible cash and mass outside the inversion interval enlarge the bounds. At a rare endpoint, tilt the *finite* distribution to concentrate samples or Fourier mass near the threshold, undo the likelihood in log units, and respect strict loss versus inclusive nonloss at zero. Write $\exp(\log p)$ when a probability underflows, and $1-\exp(\log(1-p))$ for nearly certain loss. Even accurate quantiles of a central distribution can coexist with a wide interval for log-loss probability. [T §20.5] [arXiv:2106.06982 pp. 10–13]

**Finite distributions on a repeating calendar.** `periodic_roi` uses the ordered block transforms from the stated start to each ROI horizon. It computes moments from their centered coefficients. For a small atomic law, composing two rows joins the cash increments by addition and their probabilities by multiplication. Repeated squaring over the actual schedule preserves the state at the join and the phase at each endpoint. Binary-rational cash coordinates distinguish an exact zero from a small loss, and log masses retain underflow-scale events. A deterministic upper support endpoint of zero makes nonloss the probability of attaining every run’s maximum. Removing nonmaximal transitions and composing the remaining substochastic rows in log space gives that atom, including its terminal partial-step requirement.

For a larger law, the ordered characteristic matrices supply the coefficients in the bounded-jitter inversion above. Retain its finite-grid, wrap and transport bounds in the strict loss, quantile and signed ES rows. An extreme terminal tail also admits a finite-transform interval in log probability. Orient the gain as $Z=Y$ for loss or $Z=-Y$ for nonloss and put $g(t)=\log E e^{-tZ}$. For $t\ge0$, $\log\Pr(Z\le0)\le g(t)$. Under the finite-horizon tilt with density $e^{-tZ-g(t)}$, Markov’s inequality gives $\Pr_t(Z\ge0)\le e^{g(t-h)-g(t)}$ and $\Pr_t(Z<-L)\le e^{g(t+h)-g(t)-hL}$ for $h>0$. If the sum of the bounds is less than one, subtract it from one to obtain $v>0$. On $-L\le Z<0$ the inverse likelihood is at least $e^{g(t)-tL}$. Hence $g(t)-tL+\log v$ bounds the log probability from below. This lower bound uses a strictly negative subevent for either orientation and retains validity when nonloss includes an atom at zero. Minimize evaluated upper bounds and maximize evaluated lower bounds over candidate tilts. The procedure gives an interval even when exponentiating both endpoints would underflow. For a signed binomial verification the exact one-day log-loss was −373.394 in [−473.599, −367.794], and the exact thirty-day value was −11,041.129 in [−11,591.854, −11,033.833]. The interval concerns the finite fitted law. Check its physical projection separately. [T §20.5] [arXiv:1501.00676 pp. 3–8] [arXiv:2301.00224 pp. 5–6, 19–21]

**When a Fourier term rounds to zero.** At frequency $u$, a step matrix has absolute row sums at most one by the triangle inequality. A holding transform for a fractional step also has modulus at most one. For deterministic gains $x,y$ of masses $p,q$ in the same entry, factor out $e^{iu(x+y)/2}$ to obtain
$$
|pe^{iux}+qe^{iuy}|=\sqrt{(p-q)^2+4pq\cos^2(u(x-y)/2)}.
$$
Sum $p+q$ minus this magnitude over disjoint pairs in a row. By the triangle inequality this gives a lower bound on the row's loss of absolute mass. Pairing across destinations would be invalid because the continuation factors can differ.

After one full step only destination states can occur. Choose a phase occurring $l$ times per $P$-step cycle. Among $n$ whole steps at least $N=l\lfloor n/P\rfloor-1$ occurrences follow the first step, even with a shifted start. If $N>0$ and every possible row in that phase loses at least $1-e^{-760/N}$, successive maximum row-sum bounds put the final modulus below $e^{-760}$ or equal to it. This is smaller than half the least positive binary64 number. Use zero for these terms in ordinary Fourier inversion only. Evaluate every other frequency directly. The real log-transform tail calculation keeps its original precision.

The calculator requires a further $10^{-7}$ deficit, checks row masses through $1+10^{-12}$ and uses at most $10^8$ steps here, limiting the excess log mass at that tolerance to $10^{-4}$. The tested phase has no diffusion or drift and $|u|\max |x|\le5\times10^5$. These guards leave room for rounding in the sum and the cosine. Test a single opening transition of zero gain into a state paying $-1,+1$ with probabilities $p,1-p$ in four of every five steps and $1/7$ in the fifth. For $p=0,.05,.2,.35,.5$ and all five start phases, after 4,007 steps use $u=\pi j/2048$ for $j=0,\ldots,4096$. The direct calculation gave zero on all 32,250 omitted terms. Across 102,425 values the maximum modulus error against the scalar product was below $6.76\times10^{-13}$. The original and accelerated inversions also reproduced the same ten high-resolution return cells for the distinct Toxic, Jump-prone and Slow block cases of E10.

**A second check on a rare terminal loss.** Set $X=-Z$ in the preceding calculation, so $g(r)=\log E e^{rX}$ is available from the same fixed-start transform. Use $r>0$ and $h>0$ with finite transforms at all three arguments $r-h,r,r+h$. Under the tilt with density $e^{rX-g(r)}$ the mean is $g'(r)$. By convexity and $2(\cosh u-1)\ge u^2$,
$$
a=\frac{g(r)-g(r-h)}{h}\le E_r X,\qquad
b=\frac{e^{g(r+h)-g(r)}+e^{g(r-h)-g(r)}-2}{h^2}\ge E_r X^2 .
$$
Suppose $a>0$. Give the tilted law the further weight $X_+/m$ where $X_+=\max(X,0)$ and $m=E_r X_+\ge a$. Its new mean is $E_r X_+^2/m\le b/a$. On the positive half-line $f(x)=e^{-rx}/x$ is decreasing and convex since $f''(x)=e^{-rx}[(rx)^2+2rx+2]/x^3$. Integrate its tangent at $b/a$ under the new law. Undoing both weights gives
$$
\Pr(X>0)=e^{g(r)}m E_{\rm new} f(X)
\ \ge\ e^{g(r)-rb/a}\,a^2/b .
$$
This also lower-bounds inclusive nonloss in the reversed orientation. An atom at zero contributes nothing to the lower bound. For an upper bound use $e^{g(t)}$ at any admissible $t\ge0$. As with the preceding interval method, the choice of tilt affects tightness. The calculation concerns only the fitted finite law. [Terminal strict loss](#edge-risk-and-tails) · [T §11.2] [T §20.5]

To check [E04](../easy/E04-recycling-inventory-through-size-at-fixed-ticks.md), take $r_0$ giving the smallest real transform evaluated by the calculator’s periodic tail search. With $d=.25/\mathrm{SD}(X)$ use $u=d/\sqrt{g(r_0+d)-2g(r_0)+g(r_0-d)}$, $r=r_0+u$ and $h=.02u,.01u,.005u$. Keep the largest lower bound with $a>0$. Intersect it with the reported interval, including any tighter upper bound from Fourier inversion. Compute in logs, using the sum of the two exponential differences from one in the numerator of $b$.

Across 38 rare-loss and five rare-nonloss cases the resulting log intervals had 52.69% to 58.59% of the original widths. For Common maker at one day the lower log bound rose from $-1490.253$ to $-1410.684$ with upper bound $-1300.899$, rounding outwards. The original intervals remain the common table convention. The same inequalities enclosed the exact tails of three normal laws and three enumerated sums with atoms at zero. For a tilted law with mass $p$ at $x>0$ and the rest at zero, the exact moments $a=px,b=px^2$ attain the lower bound. Three direct checks agreed within relative error $10^{-13}$.

For the physical event-book simulator the evaluation clock records a pre-decision snapshot at each chosen boundary. It includes earlier orders effective at that boundary, just-posted funding and due external events. The new decision and its payment belong to the following interval. Take the difference of the same account ledger at the two boundaries. The evaluator may retain actual inventory, latent shocks and pending instructions for verification. The order policy receives only its delayed observation. Supply the same reference move for the joint convexity regression. [T §2.6] [T §11.3] [T §20.3]

A large conditional state can be projected onto a declared phase grid. For each pair of phases, count observed equal-duration transitions in independent synthetic runs, keeping cash components and the simultaneous price move together. Group nearby gain/price marks only at the named resolution. Row frequencies estimate transition probabilities, and conditional channel averages inside each group preserve sampled channel means. A new law fitted on these samples is a numerical approximation. Include the actual starting state as its own row if its tick boundary, live-order history or clock phase gives it a different transition law. Pooling that start with interior states can bias the finite transform even as mark bins shrink. Retain all phases that affect the requested metrics, then refine and verify out of sample. [T §6.7] [T §7.7] [arXiv:1312.0563 pp. 4–8, 15–18]

For a given visited sequence of transition groups, sum each group's smallest and largest observed cash to obtain paths $Y^-\le Y\le Y^+$. Consequently $P(Y^+<0)\le P(Y<0)\le P(Y^-<0)$ on the fitted phase law, with corresponding monotone bounds for quantiles and signed ES. This accounts for averaging observed cash *within* a group. It leaves sampling error, unobserved rare shocks and bias in the phase projection to be checked separately. A sampled path with only nonnegative increments cannot establish that true losses are impossible. A sampled endpoint grid also has no law for a partial block. For a relaxation horizon between grid points use an actual reference/wealth path recorded at that horizon or provide a justified subinterval law. [T §11.2] [T §20.5]

**Error from replacing cash by a bin mean.** Fix the histories, positive weights, states, destinations and step duration $B$. Let $G$ be cash within a group of width $h$ and $\bar G$ its weighted mean. The conditional log transform of $G-\bar G$ and its first derivative vanish at zero. Its second derivative at any real tilt is the tilted variance. This lies in $[0,h^2/4]$ since the mean minimizes squared error and every point is within $h/2$ of the midpoint. Integrating twice bounds the log transform between zero and $\theta^2h^2/8$. This remains true if $G$ consists of means on nested finer cells. [T §11.2] [T §20.5]

Thus the finer tilted matrix lies entrywise between the grouped matrix and $e^{\theta^2h^2/8}$ times that matrix. Nonnegative chronological products preserve both bounds, accumulating the factor once per step. Take log growth per second, with subscripts $f$ for the finer law and $b$ for the grouped one. Then
$$
0\le\Lambda_f(\theta)-\Lambda_b(\theta)\le D\theta^2,\qquad D=h^2/(8B).
$$
At a regular origin the edge is unchanged and $0\le c_{2,f}-c_{2,b}\le2D$. Conditioning on the whole sequence of groups also gives the exact variance difference. The independent within-group residuals have zero conditional mean, so their expected conditional variances add. Divide this sum by elapsed time for its rate.

For positive drift and regular downside exponents let $R_b$ denote the grouped buffer root, $-m$ its minimizing tilt and $d=DR_b^2/\iota_b<1$. The finer loss and buffer exponents can only decrease. Evaluating at $-m$ gives $\iota_f\ge(1-d)\iota_b$. By convexity the grouped log rate at $-[(1-d)R_b+dm]$ is at most $-d\iota_b$. The finer rate there is at most zero, so $R_f\ge(1-d)R_b$. These bounds also cover the ungrouped empirical marks on the same transitions. They require the same state and clock throughout. [Long-run growth and exponents](#edge-risk-and-tails)

As a numerical check, pool the 9,600 twelve-decision gains of each E04 Common mode into a separate one-state test law. At cash and price widths $(wz_0/4,w/4)$ and half those widths, direct exponential sums and independent bisection matched the calculator’s edge, variance and two exponents to relative error below $10^{-7}$. All six comparisons with the ungrouped gains satisfied the bounds. The strategy’s actual profile retains its state and calendar.

**Calibrating a sampled row to a known exposure.** Suppose the spot reference has independent centered increments of constant variance rate $v$. Across one observation interval let $G=\int q_{s-}\,dS_s$ be revaluation of the shares held just before each spot move. For predictable step holdings, conditioning on each step gives zero expected gain and conditional variance $v q_{s-}^2 ds$. Earlier increments are uncorrelated with the next gain by the same conditioning. Approximation in mean square extends the argument to bounded predictable holdings. Thus both $G$ and $G^2-v\int q_{s-}^2ds$ have zero conditional mean given the starting phase. A simultaneous fill's mark on newly acquired shares remains a separate cash flow. For a perpetual, subtract the actual dated revaluations $q_{s-}\Delta b_s$ due to basis moves from the old-position mark channel to recover $G$. [T §5.2] [T §11.2] [T §11.3] [T §14.1]

For one starting phase index its raw samples by $k$. Let $f_k$ contain the two centered quantities above and let $n_j$ count visits to destination $j$. One fitted law assigns each sample weight $w_k=n_j\exp(\eta^\top f_k)/\sum_{l:\,j(l)=j}\exp(\eta^\top f_l)$ within its destination. Choose $\eta$ so $\sum_k w_k f_k=0$. Differentiating $\sum_j n_j\log\sum_{l:\,j(l)=j}\exp(\eta^\top f_l)$ gives this residual and a positive semidefinite Hessian made of within-destination covariances. A positive solution preserves every destination count while matching the two moments at the **start**. A particular fill or destination can have nonzero conditional mean. Apply the same sample weights to cash, price change and holding seconds, before binning. Report support, effective sample size $(\sum w)^2/\sum w^2$, residuals and independent finite-horizon tests. An infeasible row needs more support or a different projection. [T §11.2] [T §11.3] [T §20.5]

Matching these moments leaves residual uncertainty in the wealth law. With two equal-frequency destinations and scalar controls $(-3,1)$ and $(1,5)$, weights $(1.5,.5,1.5,.5)$ give destination means $-2$ and $2$. The alternative $(1.8,.2,1.2,.8)$ preserves both destination masses and the zero starting mean. An attached reward $(0,.5,0,.1)$ has mean $.075$ under the first and $.045$ under the second. Both the selection of weights and the subsequent out-of-sample transform check therefore matter. [T §11.2] [T §20.5]

**Checking a wealth transform with spot exposure.** In one continuous isolated book the driftless spot has diffusion volatility $\sigma$ and independent symmetric signed jumps of magnitudes $d_k$ at total rates $\lambda_k$. The two sources are news and informed order opportunities. For the latter, multiply the sum of both opportunity rates by the size-weighted informed probability, including opportunities that miss the dealer. Apply the generator to $e^{uS}$ and divide by $e^{uS}$. The diffusion contributes $\sigma^2u^2/2$. Averaging the two signed jump multipliers gives $\cosh(ud_k)$. The calculator returns the spot variance rate $\psi''(0)$ and the log transform per second
$$
\psi(u)=\tfrac12\sigma^2u^2+\sum_k\lambda_k[\cosh(ud_k)-1].
$$
[CA pp. 298–302] [T §11.3] · [Reduced flow and mark accounting](environment.md#illustrative-test-environments)

Let $G=\int_0^T q_{s-}\,dS_s^{\rm spot}$ and $Z_\theta=\exp\{\theta G-\int_0^T\psi(\theta q_{s-})\,ds\}$. Conditioning at the left endpoint of each predictable step gives a mean-one factor. The same identity holds for bounded predictable holdings. The compensated exponential is a local martingale by the jump-diffusion generator. Its square up to any localizing stop is the exponential at $2\theta$ times a factor bounded by $\exp(T\max_{|q|\le q_{\max}}[\psi(2\theta q)-2\psi(\theta q)])$. The nonnegative exponential at $2\theta$ has expectation at most one. The uniform second-moment bound permits passage to the unstopped expectation. For one lot or flat, the compensating integral reduces to occupied seconds times $\psi(\theta z_0)$. A simultaneous informed fill uses the inventory just before execution in $G$. The new shares' mark belongs to total paid gain $Y$. [CA pp. 298–302] [T §11.3] [T §14.1]

Consequently $e^{\theta Y}-(Z_\theta-1)$ has the same mean as the raw wealth transform. Compute the standard error of each estimator across whole independent paths. On 1,024 Toxic taker hours the adjusted standard errors were 0.18–0.37 times their raw counterparts at the four verification tilts. Retain the raw comparisons as well. A separate three-inventory calculation let an informed trade change the position at the instant of its signed price jump. At nine preset/tilt combinations the mean compensated exponential agreed with one to $1.5\times10^{-14}$ from every starting inventory. Using the post-fill position produced errors above .004 in at least one start per combination. [T §11.3] [T §20.5]

On a direct simulation use independent fixed-start paths for each reported horizon. The terminal sample gives strict loss with a binomial interval, rank intervals for quantiles, the fractional-atom worst-tail mean and uncertainty for the moments. A sample's scaled fourth cumulant can be noisy even when the variance is precise. To study long-run rates, collect cumulative cash at $T,2T,4T$ on each independent path and compare successive differences of cumulants divided by their elapsed times. Under spectral separation $\log G_T=T\Lambda+b+o(1)$, so differencing removes the fixed endpoint term $b$. The same argument for the first four derivatives requires local analytic convergence. Retain within-path covariance when estimating errors of differences. Test several negative tilts for the loss exponent and adjustment root, with adequate effective sample size under any likelihood used. A finite-horizon slope and a fit at a few tilts do not give an exact asymptotic exponent. Compare fixed-start transforms, repeat with longer horizons and finer grids, and report remaining resolution limits with the numerical value. [T §11.2] [T §20.5] [arXiv:1501.00676 pp. 6–9] [arXiv:2301.00224 pp. 19–25]

**When inventory alone loses the forecast.** In a Common verification run a one-lot maker resubmitted at the delivered touch. A one-second projection pooling all states with equal inventory missed its four-second physical mean/transform check by as much as 9.44 standard errors on 256 paths, then 16.66 on 1,024 fresh paths. Retaining a distinct fresh-start state in a four-second fit passed at both four and sixteen seconds. Yet on a three-hour physical path the account had reached three held lots with six committed lots at second 600. From the first to the third hour its cumulative fees and rewards stayed constant while funding changed. The constraint was real: live orders could still execute and consumed the right to send another order. For a longer-horizon inference match the conditional law of commitments, effective cancellation or expiry, and settlement cash across the ages reached by the policy. A short-horizon fit can be checked and used on its stated horizon. [T §2.5] [T §11.3] [T §20.1]

**When a mark reverses.** Let $Y$ be the gain marked at the contractual price and $Z$ the gain marked at another reference on the same trades. If the position has mark difference $F(i)$ in state $i$, then $Y-Z=F(J_T)-F(J_0)$. For $D_{ii}(\theta)=\exp(\theta F(i))$, their one-step kernels satisfy $M_Y=D^{-1}M_ZD$. Adjacent factors cancel in the chronological product, including time-dependent factors when the state includes a calendar. Bounded $F$ leaves long-run log growth and its derivatives invariant. The two endpoint factors still enter the finite return. For a perpetual whose mark includes a basis $b$, the difference is $F=qb$. A projection that forgets $b$ can repeatedly sample a basis gain after it has already been earned. [T §5.1] [T §11.3] [T §14.1]

For example, hold $q$ shares and isolate the basis mark $b_j\in\{-d,d\}$ at intervals $B$. Let a symmetric sign have persistence $\rho=E[b_{j+1}/b_j]$ with $0<\rho<1$. From its stationary sign, $E[b_nb_0]=d^2\rho^n$, so the variance of the full basis gain $q(b_n-b_0)$ is $2q^2d^2(1-\rho^n)$. Its long-run variance rate is zero. A one-state fit that samples each observed increment from its correct marginal law charges $2q^2d^2(1-\rho)/B$ per second indefinitely. Both models agree over one step. Comparing the longer-horizon variance, or retaining the current mark component in the phase, exposes the difference. [T §5.1] [T §7.4] [Reference basis law](environment.md)

**Comparing loss probabilities on paired paths.** For a fixed horizon and equal committed capital, simulate each policy on the same independent sequence of market seeds, with its own real effects on its book. In the strict-loss comparison write $p_+$ for the chance that only the alternative loses and $p_-$ for the chance that only the candidate loses. Then the alternative's loss probability minus the candidate's is $p_+-p_-$, since a loss under both cancels. Its estimate is the difference of the two discordant counts divided by the number of paths. For $m$ prespecified alternatives, enclose each of the $2m$ marginal probabilities using the calculator's binomial interval with error probability $\alpha/(2m)$. The union bound gives simultaneous coverage at least $1-\alpha$ without an independence assumption across policies. Subtract the upper adverse endpoint from the lower favourable endpoint, and conversely for the upper difference. A positive lower endpoint supports preference under the stated strict-loss criterion at that horizon and parameter point. `paired_loss_comparisons` returns both counts, the difference and this interval. Establish the economic region and its exposure assumptions separately. [T §20.5]

### Higher cumulants when a held lot faces a large price move

In [E05’s one-second comparison](../easy/E05-inventory-release-at-two-distinct-thresholds.md#6-modes), increasing the size $J$ of an independent signed move leaves orders unchanged. Use its [four-state reduction](../easy/E05-inventory-release-at-two-distinct-thresholds.md#8-derivations) with mean gain $\mu=3a/4$ and variance rate $V$. Over $N$ visits write $Z$ for gain excluding fair shocks and $Q$ for summed squared post-fill lots. Conditional on fills, the shock log transform is
$$
\sum_j\log\cosh(\theta Ji_j)=\theta^2J^2Q/2-\theta^4J^4\sum_j i_j^4/12+O(N(\theta J)^6).
$$
In the outer log expectation the $J^2$ coefficient in $c_3$ is therefore $3\lim\operatorname{Cov}(Z,Q)/N$. The $J^4$ coefficient in $c_4$ is $3\lim\operatorname{Var}(Q)/N-2E i^4$, with $E i^4=4.5$.

Shift $Q$ to pre-fill lots, changing only endpoints. For $u=(-9,3,23,-17)/(8F)$, $E[\Delta u\mid i,B]=3/2-i^2$. Average $(i^2-3/2+\Delta u)$ times respectively $Y-\mu+\Delta v$ and itself over the four rows. The two limits are $-(5a+4Fd)/(8F)$ and $3(13-6F)/(8F)$. Division by powers of $V$ gives the signed skew and kurtosis times in [the profile](../easy/E05-inventory-release-at-two-distinct-thresholds.md#7-profile).

**When $F=13/14$.** The $J^4$ coefficient vanishes. Put $m=\sum_j w_j e^{\theta z_j}$, $A=(1-F)e^{-2d\theta}$, $B=(1-F/2)e^{-d\theta}$, $U=me^{-2d\theta}$, $V_1=me^{-d\theta}$ and $C_j=\cosh(j\theta J)$. Weighting each destination by its shock transform gives the four-state characteristic determinant
$$
D=[(x-A)(x-AC_1)-U^2C_1/2](x-BC_2)(x-BC_1)-U^2V_1^2C_1^2C_2/8.
$$
At $C_1=C_2=1$ take the largest root $x=1+\mu\theta+(V|_{J=0}+\mu^2)\theta^2/2+O(\theta^3)$. Implicit differentiation gives $[J^2]\log x(\theta,J)=\theta^2R/2$ with $R=-(D_{C_1}+4D_{C_2})/(xD_x)$ evaluated at this root. Substitution yields
$$
[J^2]c_4=6R''(0)=\tfrac{21}{1352}(497m_1^2-88dm_1-260m_2-252d^2).
$$
For $0\le d<m_1/2$ the bracket exceeds $110m_1^2-260(m_2-m_1^2/F)$. The parenthesis vanishes for taker. For maker it is at most $F/4$ since captures differ by one, and $m_1\ge1.875F$. Mixed has $F=1$. Thus at equality and positive edge, $T_4=+\Theta(J^{-2})$. Six FIFO checks using $(c_4(3)-c_4(1))/8$ agreed within $3\times10^{-15}$ relative error.

For fixed positive $\mu,F$, expanding the simple eigenvalue with the same centered shocks gives $J^2\Lambda(-x/J^2)=-\mu x+3x^2/4+O(J^{-2})$ locally uniformly. Repeated adverse cap self-transitions permit losses. Convexity brackets the minimum and nonzero root near the quadratic’s, giving $J^2\iota\to\mu^2/3$ and $J^2R^*\to4\mu/3$. Checks use divided differences at $J=1,2,3$ and cancel the leading inverse-square error with $(4g(256)-g(128))/3$ for each scaled exponent $g$. All 36 comparisons agreed within $10^{-8}$ relative error. [Growth and tails](#edge-risk-and-tails)

### The cost of keeping one side closed

When does a second reducing fill justify the wait? Compare [E05](../easy/E05-inventory-release-at-two-distinct-thresholds.md#4-policy) with the same one-lot quotes reopened immediately inside the two-lot cap. Use the [persistent three-lot sweep](environment.md#illustrative-verification-contracts) with zero basis, one second per visit and maker orders. The sweep repeats its direction with probability $0<r<1$. It moves the mark $J$ whole ticks in the customer’s direction after execution, including on a miss. Set $z=1-r$, fee $f_M$ in ticks, ticket cost $c$ in tick-lots, and capture $g=\lceil w/2+f_M\rceil-f_M$ with $0<\lceil w/2+f_M\rceil<w$. Use a whole-tick mark and integral half-spread $w$. The dealer’s order has price priority. [B17 pp. 323–326] [T §2.5] [T §14.1]

Orient inventory by the last requested **dealer** side. The states after the sweep are flat (0), open one (1), cap (2), returning one against the last request (3) and returning one aligned with it (4). State 4 requires a missed outward request after reducing from the cap. Immediate reopening eliminates that state. In order, the oriented holdings are $q=(0,1,2,-1,1)$. Each row below gives the destinations on repeat and reversal, the number of paid tickets and the unnormalized stationary masses.

| State | Wait for two fills | Reopen immediately | Tickets, wait / immediate | Mass, wait / immediate |
|---|---|---|---|---|
| 0 | 1, 1 | 1, 1 | 2 / 2 | $z,\ z$ |
| 1 | 2, 0 | 2, 0 | 2 / 2 | $z,\ z$ |
| 2 | 2, 3 | 2, 3 | 1 / 1 | $r,\ 1$ |
| 3 | 0, 4 | 0, 2 | 1 / 2 | $rz,\ z$ |
| 4 | 4, 0 | — | 1 / — | $rz,\ 0$ |

For instance, a reversal in state 3 requests an outward lot. Waiting leaves the previous fill unchanged but reverses the orientation. Multiplying each mass row vector by its transition matrix returns that vector. The sums are $A=2+r-2r^2$ and $B=4-3r$. Every transition fills except $2\to2$, $3\to4$ and $4\to4$. Thus a transition from $i$ to $j$ pays $Y_{ij}=g\mathbf1_{\rm fill}-Jq_j-cN_i$ with $N_i$ paid tickets. Summing each reward against the stationary flows, with $K=2gz-J$, gives
$$
\mu_W=(1+r)K/A-c(1+2z/A),\qquad
\mu_I=2K/B-c(1+3z/B).
$$
All possible fills occur at the same fraction of a visit, so time averages of holdings equal stationary endpoint averages. Subtraction gives $E_W q^2-E_I q^2=-z(2r^2-7r+8)/(AB)<0$ and cap probability difference $-z(2-r)/(AB)$. At zero ticket cost, waiting gives up $rzK/(AB)$ of income wherever $K>0$.

**Sharpe can change order twice.** Let $a_i,b_i$ denote the repeat and reversal destinations. Set $v_0=0$ and solve
$$
v_i=r(Y_{i a_i}+v_{a_i})+z(Y_{i b_i}+v_{b_i})-\mu.
$$
Then $Y_{ij}+v_j-v_i$ has the same conditional mean at every start. Its centered increments are uncorrelated, and the bounded endpoint correction leaves the long-run variance rate unchanged. Averaging the two-outcome conditional variances gives $V=rz\sum_i\pi_i(Y_{i a_i}+v_{a_i}-Y_{i b_i}-v_{b_i})^2$. [T §11.3]

Take $f_M=.125,c=0$. For positive edge the Sharpe comparison has the sign of $\mu_W^2V_I-\mu_I^2V_W$. Divide by $2rK^2/(AB)^3$. Substituting the displayed transitions and clearing positive constants gives these coefficients in ascending powers of $r$.

| $w,J$ in ticks | Coefficients | Where waiting has higher Sharpe |
|---|---|---|
| $3,0$ or $5,0$ | $-2,5,-22,40,-14,-17,10$ | Nowhere |
| $3,1$ | $1486,-995,-8646,14104,-702,-10201,4890$ | $0<r<11/15$ |
| $5,1$ | $1518,-307,-16230,27928,-4062,-17993,9082$ | $0<r<.670955$ or $.727292<r<19/23$, rounded |

For any interval $(l,h)$ substitute $r=(l+ht)/(1+t)$ and multiply by $(1+t)^6$. On the profitable ranges the first two rows give only negative or only positive nonzero coefficients respectively. For the last row split at $.7$. The signs are $(+,+,+,+,+,-,-)$ and $(-,-,+,+,+,+,+)$. Dividing by the power of $t$ at the first sign change gives a strictly monotone function crossing zero once in each interval. At $.7$ the two Sharpe rates are .232374 and .232406 per square-root second. Greater persistence alone does not select the policy.

Across 23 market settings including paid tickets, 532 signed FIFO histories reconstructed the states and checked both possible next fills from distinct prefixes. The 46 calculator kernels reproduced edge, variance, Sharpe, mean squared lots and cap probability within $7.1\times10^{-15}$ relative error. Two 96-node contours checked four derivatives within $1.62\times10^{-7}$. Additional FIFO runs confirmed both rounded crossings and the order at offsets of $10^{-5}$ on either side of the unrounded roots.

#### What the last fill tells the dealer

On [E05’s five-session market](../easy/E05-inventory-release-at-two-distinct-thresholds.md#11-neighbours-and-when-to-choose-it), let $R=r+s+u$ denote its expected exponential loss and $G>0$ the gap to the best policy using current inventory and dated equity. Two changes to the market have different effects. [T §14.1] [GLF pp. 4–6]

**Error in the terminal mark.** Allow a change of at most $\eta g$ to the terminal price, after all orders expire, with no earlier change to the information available. The change can depend on the customer sequence and terminal sign. E05 holds at most two lots, so its new risk is at most $Re^{2\lambda\eta}$. A rival holds at most three, so its risk is at least $(R+G)e^{-3\lambda\eta}$. Even reoptimizing the rival cannot defeat this uniform bound. E05 still earns positive mean gain and wins whenever
$$
0\le\eta<\min\{(4-p_A)/2,\ \log(1+G/R)/(5\lambda)\}.
$$
The first bound subtracts the largest possible mark loss from E05’s mean. At the reference parameters the second bound binds at .02796627. Shift the terminal price in either direction relative to the opening request by 99% of this allowance. Across five parameter sets, maker and mixed, 2,160 FIFO paths including unshifted controls verified the payoff change for E05, E04 and the four rival policies. The largest relative error in the exponential payoff was below $1.8\times10^{-14}$.

**A charge that reveals the path.** Instead charge $0<c\le .25$ per placement, paid before the next decision. Retain the original terminal move. A policy in the enlarged rival class can submit one lot at full concession on both sides in sessions one through three, omitting the outward side at two lots. Skip the empty fourth session. On A and B it has paid for five tickets. On C it has paid for six. All three prefixes earned $3g$ gross. With exact equity, quote only inward above $500+3g-5.5c$ at decision five, otherwise only outward. This reproduces E05’s fills with fewer tickets. Its risk and E05’s respectively are
$$
(r+s)e^{6\lambda c/g}+ue^{7\lambda c/g}
\quad<\quad
(r+s)e^{7\lambda c/g}+ue^{10\lambda c/g}.
$$
At $c=.125$ the reference values are .241753 and .254135. Across the same five settings and two modes, 960 FIFO paths with $c=2^{-20},1/64,1/8,1/4$ verified both risks within $10^{-14}$ relative error. The preference proof requires that the account cannot reveal the earlier quote count in this way. The counterexample concerns the expanded comparison class. It does not establish that any named neighbour uses that information. [T §2.2] [T §20.3]

#### Time at the inventory limit

On Common use 24 matched two-hour histories for [E05](../easy/E05-inventory-release-at-two-distinct-thresholds.md#4-policy) from flat (835001–835024), a two-lot cap and .4 capital per policy. Compare with exactly the same policy reopened at one lot and with [E04](../easy/E04-recycling-inventory-through-size-at-fixed-ticks.md#4-policy) run at this cap. The table shows time at either bound, plus E05’s cash difference from immediate reopening in settlement currency. Each standard error (SE) deletes one matched history.

| Mode | E05 | Reopen at one | E04 | E05 minus reopening, gain ± SE |
|---|---:|---:|---:|---:|
| Maker | 27.87% | 39.93% | 53.40% | −.00255 ± .00416 |
| Taker | 53.87% | 63.39% | 79.31% | −.02640 ± .00115 |
| Mixed | 38.34% | 47.05% | 66.96% | +.00845 ± .00263 |

For mixed, waiting sacrificed .02054 in spread and gained .02659 from the mark relative to the midpoint. E05 spent less time at the cap in all six comparisons by over 27 SE. Every paired Sharpe gap was within 1.38 SE of zero.

### Testing the state and time step

Does the state remember enough to price the next fill? In [E05](../easy/E05-inventory-release-at-two-distinct-thresholds.md#4-policy), one lot after a purchase and one lot after a sale can permit different orders. Measure how much of the next 12 decisions the dealer actually spends at either inventory bound. A position recorded only at the last instant can miss a long exposure that just ended. Use the physical residence clock. [T §11.3] [T §20.3]

**Comparing two histories at the same position.** Group observations by the signs of inventory, basis and dislocation and by whether a Common reward is due. For a binary indicator with counts $n_1,n_0$ in one group, give its difference of means weight $n_1n_0/(n_1+n_0)$. This is the slope from least squares with separate group intercepts. Subtracting each group mean gives a sum of squared indicator residuals $n_1(n_0/n)^2+n_0(n_1/n)^2=n_1n_0/n$, where $n=n_0+n_1$. The cross product with the outcome equals that weight times the group difference. Sum both quantities across groups before dividing. Delete entire paths and recompute counts and weights for the [standard error](#comparing-paid-edge-on-matched-paths). This measures a conditional association wherever both histories occur. [T §20.5] [T §20.6]

Take all 12-decision boundaries at one signed lot in each of two sets of 24 two-hour histories (first seeds 805001 and 835001). The evaluator includes fills still in transit. The dealer acts only on delivered reports. In the second set, opening the outward side was associated with 10.97 to 34.57 percentage points more time at the cap across the 24 mode and market pairs. For Common mixed the two fractions were 38.76% and 15.65%, a difference of $23.11\pm.71$ points. For Toxic mixed the difference was 10.97 points, while the probability of **ending** at the cap differed by only .03 point.

Even with the outward side open, the number of orders still on the dealer’s private record matters. In Calm mixed, two such orders versus one predicted $3.97\pm.34$ points less cap time and $.209\pm.033$ fewer half-spread lots of gain before funding in the second set. Splitting just the open one-lot states by that count expands the grid from 29 states to 37. In the 48 refits the smallest occupied row had five observations. The largest relative changes in edge, variance and Sharpe were .154%, .319% and .210%. All mode leaders were unchanged. Yet Large-tick taker kurtosis time changed from $.0242$ to $-.141$ seconds in the first set and was $.862$ seconds on the expanded grid in the second. The fitted grids leave its sign unresolved. [Direct integration](environment.md#checking-taker-profiles-without-fitting-transition-counts) gives $-.03531$ seconds on this market. Splitting every state this way left empty Common rows.

Repeating the split on all 152 [Common mixed training histories](#a-direct-one-day-check) leaves at least 266 ordinary and 77 reward or funding observations per operating state. Relative to the 29-state fit, edge rises .00195%, variance falls .01248% and Sharpe rises .00820%. Mean daily ROI moves from 13.25847 to 13.25872. Signed skew time moves from −.53016 to −.53747 seconds and kurtosis time from 2.98524 to 2.94283 seconds. Two 32-point contours at each resolution reproduce all four derivatives within relative error $1.48\times10^{-9}$. The change in state detail is small compared with the effect of expanding the training sample on the daily mean.

#### Does the volume tier matter?

The Common simulation pays the actual fee on each fill. The 12-second E05 projection pools starting discounts within a state. To isolate this approximation, split every operating state by its current discount, earned with at least 16 maker lots in the preceding minute. The maker and mixed grids grow from 29 to 57 states. Taker never earns the maker discount. On the [training paths](#validating-the-inventory-release-profile), maker enters 468 of 2,880 minutes with a discount and mixed enters 440 of 18,240. The eligibility flag stays fixed inside a minute. Some rows at settlement have a single observation. [Fee rules](environment.md#illustrative-test-environments)

Next fit one step per full minute on the same two-hour paths, using their first minute from flat without extra opening draws. This avoids four interior splits. At the minute boundary the venue pays the reward and resets the tier before the outside book refresh. A resting order can therefore earn volume for the new minute before its first decision. The fitted state pools that volume. Inventory, working orders and price history can also carry across minutes.

Check the clock by inverting the reward $U$ paid on $a$ maker lots. From $U=4z_0wa/(32+a)$ obtain $a=32U/(4z_0w-U)$. Only a passive order can fill on that refresh, and it can fill on at most one side. Hence the boundary volume $b$ in lots is the absolute change from the pre-refresh position divided by $z_0$. There were 72 such starts in maker and 362 in mixed. Assigning the boundary fill to the earlier minute would replace $a$ by $a-b_{\rm start}+b_{\rm end}$ and misclassify 13 and 20 tier updates respectively. The actual reward and next discount agreed on all 24,000 minutes across the three modes. Compare Sharpe rates per square-root second and the scale $1/(CR^*)$ in basis points of capital.

| Common | Published Sharpe | 12 s with tier | 60 s with tier | Published buffer | 12 s with tier | 60 s with tier |
|---|---:|---:|---:|---:|---:|---:|
| Maker | .17792 | .17780 | .16940 | 18.98 | 19.03 | 22.23 |
| Taker | .19281 | .19281 | .18891 | 20.10 | 20.10 | 41.09 |
| Mixed | .24412 | .24407 | .24034 | 15.61 | 15.64 | 16.02 |

At each resolution the four derivatives agreed with both 32-point contours to relative error below $10^{-8}$. The mean and four transforms on the independent 24 hours and eight days per mode agreed within 1.89 standard errors. Use the [fresh mixed days](#a-direct-one-day-check) here. These tests do little to constrain a transform near the buffer root.

**Why did the taker buffer double?** In seconds 2,100–2,160 of seed 805004 the dealer remained short two lots. The mark rose .00467571 and messages cost .000001477. The loss was .009352895. Both endpoint phases have positive basis and displacement. In the 60-second fit this one return to the same state has probability $1/308$ in its row. If used at settlement it also earns .00341 funding. The fitted law permits repetition every minute.

In general, a possible hourly loop of probability $p$ and loss $L>0$ in the operating class contributes at least $(pe^{RL})^n$ to the transform at $-R$ over $n$ hours starting in that state. A finite entry path contributes a constant factor. Thus $\Lambda(-R)\ge(\log p+RL)/3600$ and $R^*\le-\log(p)/L$. Here $p=308^{-60}$ and $L=.55776369$. This one loop forces the buffer above 40.55 basis points, close to the computed 41.09. The repeated loop is a consequence of fitting transition frequencies. The physical market has no requirement to repeat the same move. [Growth and buffer definitions](#edge-risk-and-tails)

Omitting just that two-hour history gives 19.89 basis points on the 60-second grid. The 24 single-history deletions at 12 seconds give 19.84–20.27 points, rounded outwards. On the independent set starting at 835001 the full 60-second estimate is 16.86 and the 12-second estimate 20.69. Across both samples and both grids, restricting the transform to a chosen loop and discarding all other paths recovered its one-hour log contribution at five tilts within $2\times10^{-13}$ in units of $\max(1,|\log p+RL|)$. All 100 full and deletion fits passed both contour checks within $3.22\times10^{-7}$ relative error and bracketed the root at relative offsets $10^{-6}$.

#### Validating the inventory release profile

For [E05’s three modes](../easy/E05-inventory-release-at-two-distinct-thresholds.md#7-profile) use the [periodic method](#accuracy-of-a-numerical-profile) on the full wealth ledger. Operating credit leaves orders invariant to the timing of funding cash, allowing every matching phase to supply its actual pre-settlement exposure. Pay only at contractual times. A sample cannot determine unseen tail probabilities.

| Check | Evidence |
|---|---|
| Projection | At 12-decision intervals retain a fresh account or seven signed inventory and release states crossed with basis and dislocation signs. Use 24 two-hour histories from 805001 plus 512 independent opening steps from 9250000. Common mixed adds the 128 two-hour histories below on both clocks. Keep Common’s reward and tier clock. All 28 operating states have at least 15 departures per applicable clock. [Splitting open one-lot states by outstanding order count](#testing-the-state-and-time-step) on the original samples moved Sharpe by at most .210% and changed Large-tick taker’s kurtosis sign. |
| Fixed start | From empty P1 compare mean and four transforms at $\theta z_0\max(w,\sqrt{v\Delta})\sqrt{T/\Delta}=\pm.075,\pm.15$, using one isolated book’s spot variance rate $v$ to set units. At $12\Delta$ use 128 paths from 9350000, at one hour 24 from 835001. Jump-prone maker’s short test missed by 3.145 standard errors (SE), then passed within .493 on 512 fresh paths. All 24 one-hour tests passed within 2.961 SE. Backward conditioning one step at a time reproduced the finite mean and four transform targets on both grids within $1.27\times10^{-13}$ relative error. Each of the 4,736 path evaluations, including the retry, reconciled cash and residence time. |
| Hourly comparison | Fit independent first and continuing hours in $wz_0/20,w/20$ bins. Test the first hour on 24 paths from 9450000. Common mixed missed by 3.008 SE and 4.005 on 96 fresh paths. Training mean .21411 versus retry .22003 included a −.00664 difference in holding marks. Raw training transforms matched their kernel within $2\times10^{-12}$ absolute. Add 128 two-hour histories from 10055000. SD rose from .01112 to .01523. All five checks passed within .211 SE on 24 new paths from 9650000. |
| Resolution | Both fits now use the same matched hours for each mode. Day and month cumulant differences used at most 31.4% of the [six-SE thresholds](#comparing-paid-edge-on-matched-paths). At each horizon the hourly model reverses 11 skew and 12 excess signs. SD ratios span .817–1.215. Treat disputed signs as unresolved. |
| Numerical accuracy | Two 32-point contours at radii $.55,.77$ divided by $\sqrt{c_2H_F}$ agree on four derivatives within $6.69\times10^{-7}$ relative error. Halving bins $wz_0/4,w/4$ changes the four rates by at most $(1.4\times10^{-15},.000489,.002,.0212)$ relatively. On the same transitions, ungrouping cash can raise variance by at most .165% and reduce either positive exponent by at most .989% of its reported value. |
| Distribution | Invert the fresh-start law with up to 131,072 Fourier cells for one-day Jump-prone and Slow maker, 2,048 otherwise. Bounds cover numerical inversion on the fitted law. Analytic cycle growth at standardized tilt gives a normal limit with bounded second moments, hence E05’s long-horizon quantile and shortfall orders. |
| Regressions | Measure residence over all second hours. Use the 24 histories sampled every decision for the short regression. Sample fractional relaxation windows from seed 9550000, cycling through reward phases and averaging eligible funding contributions. Residualizing each price power gives E05’s regression orders. Common decision curvature stays positive on fresh hours. On 240 further Common paths per mode (69705000–69705239, phase seed 69705900), every relaxation curvature lies within 1.75 deletion SE of zero. |
| Interventions | Use eight matched paths in three windows of at least 48 times the longer decision interval. Refine with 24 fresh paths and twice the duration. On isolated continuous refinements remove predictable spot revaluation of mean zero. Compare the final two windows with [funding and paired ratio corrections](#comparing-paid-edge-on-matched-paths). Report opposite signs beyond three SE subject to stability between windows and cohorts. A bracket can contain a discontinuity. |
| Mode selection | All leaders agree with the original 24-history fits at 6, 12 and 20 decisions and with 24 independent two-hour paths (seeds 835001–835024). Common taker’s fitted $c_3$ changes sign on fresh histories. |

#### Variance when a payment occurs once per cycle

A periodic payment can be small in mean and large in variance. Consider a homogeneous Markov chain $J_n$ of decision states with transition $P$ and invariant row $\pi$. Let $A_n$ be the ordinary step gain and $B_n$ a potential payment on that step. The joint step law includes the destination. Pay $B_n$ only every $N$ steps. Assume these payments leave future states and orders unchanged, with geometric mixing and finite second moments. Write $A,B$ below for the two separately centered amounts and $E$ for stationary expectation. [Periodic phase calculations](#from-executions-to-a-law-of-wealth) · [T §11.3] [T §14.4]

Put $m_X(i)=E[X_0\mid J_0=i]$, $v_X=\sum_{k\ge0}P^km_X$ and $w=\sum_{k\ge0}P^{kN}m_B$. Each sum solves a linear equation on vectors of zero stationary mean. For $k\ge1$, conditioning gives $E[X_0Y_k]=E[X_0(P^{k-1}m_Y)(J_1)]$. Sum these covariances. Two payments occur together only at lags divisible by $N$. Ordinary gains pair with a payment at every lag, once per cycle in each direction. Writing a prime for evaluation at $J_1$, the variance rate per step is
$$
E[A^2+2A v_A']+
\frac{E[B^2+2B(P^{N-1}w)']+2E[AB+A v_B'+B v_A']}{N}.
$$

For [the isolated taker](environment.md#checking-taker-profiles-without-fitting-transition-counts), the funding sign is observed halfway between source and effect. With the one-mesh sign transition $P_m$, condition payment sign $r$ between signs $i,j$ with probabilities $P_m(i,r)P_m(r,j)/P_{2m}(i,j)$. Integrate the square of the payment as well as its mean. Substituting its conditional mean throughout would remove the mean conditional variance divided by $N$, since the intervening sign has no other effect given those endpoints. [T §14.1] [T §14.4]

A separate fixed-spot calculation used the seven signed inventory states, both signs of basis and dislocation and the executed one-lot decisions. On each of six grids it enumerated both payment signs at $N=1,2,5,31$ and the contractual interval. Across these 30 tests the calculator’s full periodic cumulants and the linear equations agreed on mean and variance within $4.62\times10^{-14}$ relative error. The conditional-mean substitution removed up to .923% of variance. The formula for the missing amount agreed to relative error below $2\times10^{-9}$.

#### A direct one-day check

Start E05 flat on Common with .4 committed and operating credit. On each of eight independent market histories (seeds 25705100–25705107), run each mode through 24 consecutive settlements. Compare terminal gain and its four transforms with the **original** 12-second fit from 24 histories. Divide the one-hour tilts by $\sqrt{24}$ and keep the three-standard-error test. Each observation covers a full day. Values below are fractions of committed capital.

| Mode | Fitted mean ROI | Simulated mean ROI ± SE | Largest absolute discrepancy in SE across five checks |
|---|---:|---:|---:|
| Maker | 8.56776 | 8.54919 ± .06930 | .319 |
| Taker | 12.21114 | 12.30686 ± .07299 | 1.495 |
| Mixed | 12.96733 | 13.18040 ± .05109 | 4.866 |

Mixed missed on all five statistics, including 4.171 SE on the mean. Deleting whole training histories and refitting gives a separate .11200 SE on the fitted daily ROI mean, conditional on the 512 opening steps. This uncertainty does not enter the simulation test. All eight days were profitable in each mode. With only eight independent draws per mode, even zero losses give an upper 95% bound of .3124 after rounding up. [Strict loss and sampling](#finite-horizon-distribution-inventory-and-convexity)

The prescribed retry used 32 fresh mixed days (25705108–25705139). Mean ROI was $13.22609\pm.03190$. The original fit missed all five comparisons again, by 8.112 SE on the mean and up to 8.931 SE on the transforms. In settlement currency, the daily mean gap was .103503. The mark on inventory already held accounted for .102531 of it. Using the ungrouped training cash instead of bin averages changed each discrepancy by less than .000003 SE. The original fit fails the one-day check.

To locate the discrepancy, compare the original two-hour training sample with the 128 histories added in the hourly check. Average hourly cash rose from .216570 to .221688. Revaluation of inventory held just before each spot move accounted for .005061 of this .005118 change. The basis component is recorded separately, as is the simultaneous mark on new shares. Common has a directional drift. A dealer whose inventory depends on past moves can have $E[q_{t-}Y_b(t)]\ne0$ for the directional sign $Y_b$. Dropping this cash as if the spot were driftless could bias the fitted mean. [Price factors](environment.md#illustrative-test-environments) · [T §11.3] [T §14.1]

Pool the original and additional training paths at 12-second resolution. Each additional history reproduces its three stored hourly endpoints exactly. The least populated operating row now has 580 ordinary and 161 reward observations. The settlement law uses those same 161 or more reward observations with the dated funding rule. Daily fitted ROI rises to 13.25847 with training SE .05145. Against the initial independent short and one-hour tests, all five statistics agree within 1.213 and .309 SE respectively.

For independent validation, fix the revised targets and the same four tilts before drawing eight new full days (34705100–34705107). No validation path enters either fit. The simulated mean ROI was $13.13657\pm.07224$. In order of mean, then transforms at $-2.55155,-1.27578,1.27578,2.55155$ per unit of cash, the signed differences in SE were $-1.688,1.536,1.611,-1.763,-1.837$. All five pass on the first draw. Reconciliation at every hourly boundary verified the sum of cash channels and total holding time on all 48 mixed days. Eight fresh observations cannot resolve a rare loss probability.

#### Comparing modes on independent histories

**How clear is the mode choice?** Subtract the fitted runner-up’s Sharpe rate from the leader’s in $\mathrm{s}^{-1/2}$. The last column measures the same pair from flat over two hours. Estimate standard errors (SE) by [deleting whole histories](#comparing-paid-edge-on-matched-paths), refitting for the third column. For Common mixed versus taker, 24 paired and 128 additional histories contribute .002387 and .001180 SE in quadrature. Only Toxic flow separates the leader from both rivals by three SE on independent paths.

| Illustrative market | Fitted first minus second | Fitted gap ± SE | Independent two-hour gap ± SE |
|---|---|---:|---:|
| Common | Mixed − taker | 0.05131 ± 0.00266 | 0.02072 ± 0.03271 |
| Calm small-tick | Mixed − maker | 0.09377 ± 0.00262 | 0.14561 ± 0.19583 |
| Large-tick | Mixed − maker | 0.05928 ± 0.00454 | 0.02031 ± 0.06445 |
| Toxic flow | Taker − mixed | 0.10275 ± 0.00319 | 0.11431 ± 0.01724 |
| Jump-prone | Taker − mixed | 0.01731 ± 0.00255 | 0.01104 ± 0.00726 |
| Slow block | Taker − mixed | 0.00783 ± 0.00257 | 0.00199 ± 0.00704 |
| Rebate venue | Maker − mixed | 0.01677 ± 0.00168 | 0.02172 ± 0.04270 |
| Funding carry | Mixed − taker | 0.01491 ± 0.00111 | 0.02638 ± 0.01270 |

#### How message prices change the mode

A dealer paying more per ticket can switch modes before its present one loses money. In [E05](../easy/E05-inventory-release-at-two-distinct-thresholds.md#6-modes), hold each market fixed except for the multiplier $x=u_c/u_{c,0}\ge0$ on both [message prices](environment.md#regime-numbers). With operating credit, the policy and matcher ignore accumulated gains. Neither the flow law nor the fee tier depends on the ticket price. The dealer sends no cancels. Count placements admitted by the quota, including orders that subsequently miss, expire or reject. Up to each pre-decision time $T$, let $N_T$ count those tickets, $B_T=c_{\rm new,0}N_T$ and $A_T$ denote gain gross of their cost. The next book, intents and fills then agree across $x$ by induction on events. Consequently $Y_T(x)=A_T-xB_T$. A collateral stop or a shared cash constraint can invalidate this identity. [T §2.2] [T §20.1]

In each mode $i$, take the limiting per-second means $a_i,b_i$ of $A,B$, variances $v_i,d_i$ and covariance $k_i$. Their existence follows from the same [cycle transform](#from-executions-to-a-law-of-wealth) applied to each cash combination. Expanding before division by $T$ gives
$$
\mu_i(x)=a_i-xb_i,\qquad V_i(x)=v_i-2xk_i+x^2d_i.
$$
Keep modes with $\mu_i>0$. Here all $b_i>0$ and all quadratics are strictly positive. Choose $i$ if $\mu_i^2 V_j\ge\mu_j^2 V_i$ against every remaining $j$. A top equality gives a tie. Beyond the last positive region abstain.

Use the same 12-decision states, histories and dated payments as in the [inventory release profile](#validating-the-inventory-release-profile), retaining **individual** cash and message amounts on every operating transition. This avoids grouping trades by net gain anew at each price. At $x=1$ ungrouping moved variance by less than .056% and left every mode leader unchanged. Recover the coefficients from the shared calculator at $x=0,1,2$. Repricing at $.25,3.25,10$ and $.94|a_i/b_i|$ checked both rates to relative error below $2.73\times10^{-10}$ across 48 fits. Isolate the real roots of each pairwise quartic, split also at the edge zeros, then check the sign and the leader in each interval. Repeating on the separate 24 histories from 835001 gives the second estimate in each pair.

| Illustrative market | Leader from zero | Switch to taker, primary / second | Last positive edge ends, primary / second |
|---|---|---:|---:|
| Common | Mixed | 15.168 / 13.640 | 175.524 / 182.784 |
| Calm small-tick | Mixed | 72.636 / 72.903 | 584.714 / 585.499 |
| Large-tick | Mixed | 33.396 / 33.228 | 140.711 / 137.850 |
| Toxic flow | Taker | — | 106.598 / 105.793 |
| Jump-prone | Taker | — | 186.470 / 196.703 |
| Slow block | Taker | — | 13.825 / 15.947 |
| Rebate venue | Maker | 11.994 / 11.963 | 40.843 / 39.733 |
| Funding carry | Mixed | 17.902 / 19.114 | 214.975 / 209.103 |

On Common the primary mixed and taker fits pay for .7983 and .2194 tickets/s respectively. Their **edges** cross at $x=6.673$. At $x=10$ mixed earns less per second ($.00005077$ versus $.00005362$) but has the higher fitted Sharpe (.20469 versus .18570 per square-root second). On the original eight paired days the mixed minus taker ROI difference at that price is $-.7902\pm.0459$. Their daily Sharpe rate difference of $.0668\pm.0496$ does not settle the ranking. These switch points describe the fitted markets, with estimates rounded to three decimals.

To check the cash identity, use $240\Delta$ from seed $73505000+3i+j$ in zero-based market and mode order. Compare the base price with $x=0,.5,3.25,10,64$. On Common also use 3,612 seconds from $73505024+j$ at $x=0,1,10$ to include settlement. The 27 baseline paths had 10,189 paid tickets. All 126 alternate paths matched order and fill histories. The largest cash residual over 50,598 boundary comparisons was below $4.38\times10^{-16}$ currency.

**Where the comparison stops applying.** With a finite wallet $C$, write $R_t$ for the [admission or maintenance requirement](environment.md#can-the-dealer-afford-to-reduce-inventory) at each check. Include the fee for the current placement before testing admission. Substituting $Y_t(1)-(x-1)B_t$ into the wallet constraint gives a pathwise ceiling
$$
x_{\max}=\min_{t:B_t>0}\left[1+\frac{C+Y_t(1)-R_t}{B_t}\right].
$$
Checks before the first paid ticket must pass separately. This retrospective test uses the original orders through the first divergence. At $C=.4$ on the 24 short paths, 13 failed even at $x=0$. On the remaining 11, replay at $x_{\max}(1-10^{-7})$ preserved the trace and at $x_{\max}(1+10^{-7})$ changed it. Admission set all 24 limits. The three Common ceilings were 2.413, 9.713 and 21.132 for maker, taker and mixed on their respective seeds. Thus even at $x=10$ the taker comparison above requires more credit on one observed path.

#### Testing break-even intervals

Divide each [E05 sign-change interval](../easy/E05-inventory-release-at-two-distinct-thresholds.md#7-profile) into quarters. Use 32 matched paths with windows of at least 192 decisions, starting at seed $30050000+10000i$ for zero-based market index $i$ in E05’s tables. Retry each of 15 uncertain points once on the next 128 paths. Of 64 distinct points, seven remain unresolved. All 13 endpoint pairs retained opposite signs. Entries below give tested multipliers in order of increasing scale. A dash means no original bracket. Only Jump-prone maker flow changes from negative to positive.

| Illustrative case | Volatility | Toxicity | Flow | Fee |
|---|---|---|---|---|
| Jump-prone maker | 1.75–3.25 | 1–1.75 | 0–.4375 | 1.25–5.125 |
| Jump-prone mixed | — | 1.25–2.625 | — | 3.1875–5.125 |
| Toxic flow maker | — | .375–.5 | 0–.1875 | — |
| Toxic flow mixed | — | .375–.5625 | .125–.375 | — |
| Rebate venue maker | — | 2.5–3 | — | — |
| Rebate venue mixed | — | 2.625–3.3125 | — | — |
| Slow block mixed | — | — | — | 1–4.5 |

At zero ordinary arrivals, [outside book refreshes](environment.md#illustrative-test-environments) can still cross standing quotes. In the final two windows they produced 1,850 passive fills for Toxic maker and 1,877 for Jump-prone maker. The gap between fair and midpoint contributed $+1.84\times10^{-5}$ and $-2.57\times10^{-5}$ currency/s respectively. On Jump-prone it outweighed spread and basis gains.

#### Distributions on the two clocks

**Distribution error has several sources.** Compare E05’s 12-decision fit with independent resampling of whole first and continuing hours on the [same histories](#validating-the-inventory-release-profile). Invert the hourly kernel with 16,384 Fourier cells. At one day and thirty days, respectively, 17 and 22 of the 24 pairs of worst-5% mean intervals were disjoint. For the median the counts were 16 and 22. Those intervals cover inversion error conditional on each fit. They exclude uncertainty about the fitted probabilities.

Indeed, the hourly law has strictly positive terminal support in 17 cases and strictly negative support in two at both horizons. If the first and continuing hours have extrema $l_i,u_i$, the $N$-hour gain lies between $l_1+(N-1)l_2$ and $u_1+(N-1)u_2$. The absence of a rare loss from training can make the entire fitted support positive even where the [physical law admits losses](#fixed-horizon-tails-with-a-held-lot).

Check the mean gap by deleting each matched two-hour history from both fits and recomputing finite means, keeping the separate opening sample fixed. For Common mixed the hourly estimate minus the short-step estimate was −.03973 ± .05520 ROI at one day and −1.280 ± 1.795 at thirty days. The largest absolute gaps in standard errors were 1.885 and 1.888 respectively, both on Funding carry mixed. The thirty-day difference on Funding carry mixed was 11.19 in ROI with a standard error of 5.92. The mean difference accumulates almost linearly in time while the return standard deviation grows as its square root. High numerical precision in a monthly quantile does little to resolve this uncertainty. [T §11.2] [T §20.5]

#### Sensitivity of an estimated loss probability

Keep the same policy, price law and capital. Fit a fresh account plus the 28 operating states on each of the two sets above. Use 512 additional empty-account paths of the specified step length from seeds 9250000 and 29500000 respectively. On Jump-prone, changing the estimation sample moves the maker’s one-day strict loss probability much more than changing the time step. Intervals below bound Fourier inversion error on each model using 131,072 cells. They are rounded outwards. [E05’s profile](../easy/E05-inventory-release-at-two-distinct-thresholds.md#7-profile)

| Illustrative maker | 6 decisions | 12 decisions | 20 decisions | 12 decisions, second sample |
|---|---:|---:|---:|---:|
| Jump-prone | .0020306–.0020682 | .0020702–.0021086 | .0022409–.0022820 | .000001893–.000002014 |
| Slow block | .0001609–.0001647 | .0001527–.0001562 | .0001187–.0001216 | .0001634–.0001672 |

On Jump-prone let $G$ be the [spot revaluation of pre-existing inventory](#accuracy-of-a-numerical-profile). Under the isolated continuous price law $EG=0$. The two-hour mean of total gain $Y$ changed from .039305 to .063741 in settlement currency. The sample mean of $G$ changed from −.019835 to .008494. Removing $G$ **only in the mean estimator** gives $.059140\pm.003643$ and $.055246\pm.002984$. A separate 96-path calculation from seed 30505100 gave $.058283\pm.001770$. The spot term belongs in realized wealth and contributes materially to variance. [T §11.3] [T §14.1]

As a sensitivity check, rerun the two 12-decision fits with the two conditional exposure moments above, preserving each destination count. On the fresh row also impose the four mean-one exposure transforms at $\theta wz_0\sqrt{12}=\pm.075,\pm.15$. The smallest effective sample was 85.4, the smallest effective fraction .894 and all standardized residuals were below $10^{-10}$. Two contour checks agreed on the first four rates within $4.7\times10^{-11}$ relative error. On the 96 fresh two-hour paths, each fit’s mean and four wealth transforms at $\theta=\pm1.90210451,\pm3.80420901$ agreed within 1.37 standard errors. The resulting one-day loss intervals were $[1.4149,1.4580]\times10^{-5}$ and $[1.3829,1.4252]\times10^{-5}$. This explains much of the sensitivity. The two-hour tests cannot certify a one-day tail that rare. The main table uses the original unweighted fit throughout.

**Which mode needs the smaller buffer?** At equal capital compare $1/(CR^*)$ for the [current drawdown](#edge-risk-and-tails) sampled every 12 decisions. On Calm small-tick the Gaussian shortcut $R^*=2\mu/c_2$ would select maker. The tilted kernel selects mixed. The same reversal occurs on another fit using only the 24 independent two-hour paths per mode from seed 835001. Both fits monitor the same endpoints. The units below are basis points of committed capital per unit of log-tail decay.

| Calm small-tick | Gaussian, published inputs | Kernel, published fit | Gaussian, second sample | Kernel, second sample |
|---|---:|---:|---:|---:|
| Maker | 1.5765 | 1.0646 | 1.5773 | 1.0720 |
| Mixed | 1.6401 | .9950 | 1.6429 | .9940 |

Across all 24 second-sample fits, each operating row had at least 18 departures per applicable clock. Two 32-point contours checked derivatives within $8.33\times10^{-8}$ relative error. For all 22 positive-edge cases the log growth rates at $-(1\pm10^{-6})R^*$ had opposite signs. Both exponents retained the same mode order within each market, including the zero tie on Toxic flow. The levels can still vary substantially. On Jump-prone maker the loss rate rose from .00004742 to .00012321 per second and the buffer scale fell from 7.23% to 4.64% of capital. These scales describe asymptotic decay on each fitted law. They do not specify a safe deposit or a maximum drawdown over a month.

### When the last covered lot changes the trade

The [exit-depth service](environment.md#losing-one-displayed-exit-price) starts a visit with signed inventory $i$. Let $e=\pm1$ denote the requested dealer side, $k$ the size left in the two-price withdrawal test, and $p,r$ the probabilities of displacement and of a subsequent customer conditional on displacement. A *success branch* is an opportunity for the requested side before counting headroom. In [E06](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#6-modes), the probability of that branch is $F$ and its conditional net concession per lot before tickets has mean $g$ and variance $S_g$. On success execute $\ell=\min(2,(k-ei)_+)$, otherwise zero. Write $i'=i+e\ell$. The concession draw on success is independent of $k,e,i$. Let $Z$ be concession times filled lots minus $c$ per submitted ticket. The one-second gain is $Z+i'\xi J$ with $\xi$ a fresh fair sign. [T §2.3] [T §14.1]

For $P(k=1)=h$, average over $e$ and $k$. On success, absolute holdings $0,1,2$ have transition matrix
$$
P=\begin{pmatrix}0&h&1-h\\0&(1+h)/2&(1-h)/2\\1/2&0&1/2\end{pmatrix},
\qquad \pi=\frac{(1-h,2h,2(1-h))}{3-h}.
$$
For example, at one lot an inward request always takes the position to the opposite one. An outward request reaches two only if $k=2$. Direct multiplication gives $\pi P=\pi$, hence the same law for $P_F=(1-F)I+FP$. By symmetry each nonzero mass splits equally between signs. Conditioning on whether the visit has a taker fill opportunity, a passive opportunity or neither preserves that law because each uses the same distribution of $k,e$. Thus the time-weighted holding law agrees even though fills occur at two different offsets.

The even eigenvalues of the signed success matrix are those of $P$, namely $1,1/2,(h-1)/2$ by expansion. On odd functions specified at $1,2$, the rows are $((h-1)/2,(1-h)/2)$ and $(0,1/2)$. Replacing each eigenvalue $x$ by $1-F+Fx$ gives subdominant modulus $1-F/2$, so relaxation is $-1/\log(1-F/2)$. The conditional expected filled lots and probabilities of positive size in success branches are $(2-h,(3-h)/2,1)$ and $(1,1-h/2,1/2)$. Multiplying by $\pi$ gives
$$
L=\frac{4-2h}{3-h},\quad B=\frac{2-h^2}{3-h},\quad Q=E[i^2]=\frac{8-6h}{3-h}.
$$
Maker and mixed pay for $1+\mathbf1_{\{|i|<k\}}$ sides. Taker pays only on execution. Thus $\mu=LFg-Bdc$ with $d=2$ for maker and mixed, $p$ for taker. The exact cost break is $c_*=LFg/(Bd)$.

#### How much of the clip can execute?

Set $h=.5$ and $A=Fg$. When the base clip is one, the success rows become $(0,1,0),(.5,.25,.25),(0,.5,.5)$, giving masses $(1,2,1)/4$. With a clip of three or four, only a displaced immediate order from $ei=-2,k=1$ can fill more than two. It buys three at 98 or sells three at 102. The next tick violates its limit. At $k=2$ only two lots sit at that touch. A passive customer has just two lots.

For a clip of at least two let $\lambda$ be zero at two or in maker, $p$ above two in mixed, one above two in taker. Only the final success row changes, to $(1/2-\lambda/4,\lambda/4,1/2)$. Multiplying verifies stationary masses $(2-\lambda,4+2\lambda,4)/(10+\lambda)$. Mean executed sizes on a successful opportunity before this extra lot are $3/2,5/4,1$. At the cap, add the extra lot's **unconditional** concession $pU/4$ for mixed and taker above two, $U=1.93$. The mean ticket counts at each holding are $d(1,3/4,1/2)$. For the unit clip use these same probabilities of positive size in place of mean executed size. Subtraction after averaging gives cash increments, $\mu_0=0$.

| Mode | $\mu_1$ | $\mu_2-\mu_1$ | $\mu_3-\mu_2$ | $\mu_4-\mu_3$ |
|---|---|---|---|---|
| Maker | $.75A-1.5c$ | $.45A+.1c$ | 0 | 0 |
| Taker | $.75p(U-c)$ | $p(.45U+.05c)$ | $p(4U+c)/55$ | 0 |
| Mixed | $.75A-1.5c$ | $.45A+.1c$ | $p(U-.2A+.4c)/(10+p)$ | 0 |

The first visit from flat cannot detect the third lot’s advantage. The first fill reaches a cap with probability $F/2$ from zero or $F/4$ from one. Thus the two-visit difference for mixed and taker is $FpU/8$ or $FpU/16$ respectively. For five settings of $(p,r)$, 60 signed FIFO kernels verified the stationary cash rates to relative error below $1.4\times10^{-14}$. A further 130 finite comparisons verified positive differences within $1.6\times10^{-13}$ relative error and checked identical executed rows for zero differences. [Finite-horizon law](#finite-horizon-distribution-inventory-and-convexity)

#### Variance and the choice of mode

Use $h=.5,n=2$, so $Q=2$ and $\pi=(1,2,2)/5$. At state $j=|i|$ average $Z$ using the three rows above. Write $v=(6,1,-4)a/25$ with $a=g-c$ for taker and $a=g-2c/F$ otherwise. Substitution gives
$$
(I-P_F)v=Fg(3/2,5/4,1)^\top-cd(1,3/4,1/2)^\top-\mu\mathbf1,\qquad \pi v=0.
$$
Thus $Z-\mu+v_{|i'|}-v_{|i|}$ has zero conditional mean. Successive corrected gains are uncorrelated. Their cumulative difference from centered cash before shocks is bounded, so dividing variance by elapsed time removes the endpoint terms. Conditional independence of $\xi$ adds $QJ^2$. Writing $\Delta v=v_{|i'|}-v_{|i|}$ gives $V=2J^2+E[(Z-\mu+\Delta v)^2]$. [T §11.3]

For each initial $j$ give each pair $(k,e)$ weight $\pi_j/4$. Multiply by $F$ for a successful branch, $1-F$ otherwise. Replace the conditional square by $(\ell g-cN-\mu+\Delta v)^2+\ell^2 S_g$, where $N$ counts tickets. In maker $S_g=t(1-t)$ for $t=pr/F$. In mixed $S_g=.04^2p(1-p)$, and in taker it is zero. Collecting powers of $g,c$ gives
$$
\begin{aligned}
V_T-2J^2 &=F(1168g^2-1296cg+378c^2)/500-\mu^2,\\
V_{M,X}-2J^2&=\{F[(292-180F)g^2+275S_g-10cg]-48cg+(28/F-10)c^2\}/125 .
\end{aligned}
$$
Use each mode’s own $F,g,\mu$. In the second line the $\ell^2 S_g$ term is $2.2F S_g$ because the conditional squared sizes average $(2.5,2.25,2)$ before weighting by $\pi$.

**The two switches.** Fix $c=.03,J=3$ and write $M,T,X$ for maker, taker, mixed. For two positive edges compare $D_{ij}=\mu_i^2 V_j-\mu_j^2 V_i$. Only maker can have nonpositive edge. This requires $p\ge387/394$ and $|\mu_M|\le.042$. The other two means then exceed 2, their variances are below 22 by the displayed formulas, and $V_M\ge18$. Squaring cannot give a false winner here.

The sign of $D_{TX}$ depends on $p$ alone. For $u=p/(1-p)$ multiply by $(1+u)^4$ to obtain coefficient signs $(-,-,-,-,+)$ in ascending order. A polynomial with negative lower coefficients and positive higher ones crosses once on the positive axis. Divide by the first power with positive coefficient to see strict increase. Hence taker overtakes mixed at a unique $p_*=.990823465859$ (rounded).

For the other comparisons multiply $F_M D_{MX}/p$ and $F_M D_{MT}$ by $(1+u)^4(1+v)^3$ after substituting $p=u/(1+u), r=v/(1+v)$. Here $v$ is a scalar odds ratio. The table gives the signs within each row in increasing powers of $v$ and the unique $r$ where that row changes sign. The roots can be reproduced by bisection on $[0,1]$ after dividing each row by $(1+v)^3$.

| Power of $u$ | M versus X | Row zero in $r$ | M versus T | Row zero in $r$ |
|---|---|---:|---|---:|
| 0 | $---+$ | .723615676 | $++++$ | — |
| 1 | $---+$ | .722276801 | $++++$ | — |
| 2 | $---+$ | .721123562 | $-+++$ | .213537981 |
| 3 | $---+$ | .720158014 | $---+$ | .505146085 |
| 4 | $---+$ | .719392561 | $---+$ | .726578915 |

For fixed $p$, M against X has one crossing in $r$. For M against T the first three columns change from positive to negative at $p=.497401851,.573156328,.703689717$, by the same sign test. The last stays positive. Hence for $p\ge p_*$ maker overtakes taker exactly once in $r$. The ordered row zeros give, at fixed $r$, at most one switch as $p$ rises in each comparison, toward maker against mixed and away from maker against taker. Thus the leading maker threshold falls to $.719422816115$ at $p_*$ and then rises. All three tie there at Sharpe $.492676387872$ per square-root second. At $r=.72$ the two changes of leader occur at $p=.824530651475$ and $.991558126521$. The calculator checked 174 FIFO kernels with maximal relative discrepancy below $5\times10^{-14}$ in edge, variance and Sharpe. The 18 tested pairwise ties matched within $4\times10^{-16}$ in absolute Sharpe and switched as predicted at offsets of $10^{-6}$.

#### Large moves after the quote expires

Keep $h=.5,n=2$ and the probability law of opportunities fixed. For the sum of squared inventories take $u=(-8,-8,12)/(5F)$. Multiplication gives $(I-P_F)u=(-2,-1,2)^\top$. Put $B_i=i^2-2+\Delta u$. Shifting a sum of squared positions from after the fill to before it changes only bounded endpoint terms. Apply the [conditional shock expansion](#higher-cumulants-when-a-held-lot-faces-a-large-price-move) with $E i^4=34/5$. Averaging with the same branch weights as for $V$ gives
$$
\begin{aligned}
[J^2]c_3&=3E[B_i(Z-\mu+\Delta v)]=-12(\mu+DFc)/(5F),\\
[J^4]c_4&=3E[B_i^2]-2E i^4=6(16-7F)/(5F)-68/5=2(48-55F)/(5F).
\end{aligned}
$$
Here $D=0$ for taker, 1 otherwise. These are polynomial coefficients. Divide by the corresponding powers of $V$ for signed skew and kurtosis times.

At $F=48/55$ the last coefficient vanishes. Write $A_j$ for the matrix with entries $E_i[Z^j\mathbf1_{\{|i'|=k\}}]/j!$ at destination $k$. Set $D_q=\operatorname{diag}(0,1,4)$. Each destination’s shock multiplies its column by $\cosh(kJ\theta)$. For the term of order $\theta^4J^2$ the [eigenpair recurrence](#numerical-verification-and-interpretation) therefore needs only
$$
A_0,\quad A_1,\quad A_2+J^2A_0D_q/2,\quad J^2A_1D_q/2,\quad
J^2A_2D_q/2+J^4A_0D_q^2/24.
$$
A pure cash term of degree three or more could first combine with a shock at degree five. Substituting the three rows and collecting terms at the cancellation gives
$$
[J^2]c_{4,M}=(87552g^2-100560cg+7475c^2-79200 S_g)/7500,\qquad
[J^2]c_{4,T}=12(608g^2-776cg+243c^2)/625 .
$$
Both are positive at $c=.03$ since maker has $1.97\le g\le2.97$ and $S_g\le1/4$, and taker has $g=1.93$. Thus $T_4$ is positive of order $J^{-2}$ at equality. Mixed has $F=1$. The checks use divided differences in $J^2$ at $J=1,2,3$ with six additional tests at the cancellation.

For fixed $\mu>0$ the simple eigenvalue of the success mixture is analytic near zero tilt and zero shock argument. Reflecting the independent price sign gives even powers of that argument. With $Q=2$, uniformly on bounded $x$,
$$
J^2\Lambda(-x/J^2)=-\mu x+x^2+O(J^{-2}).
$$
On successive adverse moves there is positive probability of staying at the cap without a reducing trade. Thus losses are attainable. Convexity and the expansion bracket the minimum and the nonzero root near those of the quadratic, giving $J^2\iota\to\mu^2/4$ and $J^2R^*\to\mu$. Both scaled quantities have expansions in $J^{-2}$ by simplicity of the derivative zero and the nonzero root. The checks combine the scaled values at 256 and 128 with weights $4/3,-1/3$ to cancel the first correction. [Tail conventions](#edge-risk-and-tails)

#### How reliable must the displayed split be?

In the [single visit](environment.md#losing-one-displayed-exit-price) let $t$ be the conditional probability of the $b=4$ shock law. Use [E06’s loss criterion](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#8-derivations) with $\lambda=.6$. Before tickets, a customer filling $n$ lots at full concession gives conditional risk
$$
L_t(n)=(1-t)L(1,n)+tL(4,n).
$$
At the two endpoints the advantage of a second lot, $L_t(1)-L_t(2)$, is $a=.105238129$ and $-d=-.721023623$ respectively. Linear interpolation makes two lots preferable for $t<t_*=a/(a+d)=.127366575$, and one for $t>t_*$. At equality either size on each side minimizes risk.

To check that the ticket cost cannot reverse this choice, put $l=\min(L_t(1),L_t(2))\le L_t(1)\le.705119$. Serving both signs at the best size and full concession costs $e^{2\lambda c/g}l$ in expected exponential loss. Missing one sign gives at least $(1+l)/2$, even with free tickets. The increase $(1-l)/2\ge.147440$ exceeds the ticket effect $(e^{2\lambda c/g}-1)l<.000431$. Serving both signs needs at least two tickets. Each executed lot earns at most $g$, and any outside crossing gives risk at least one by the [single-visit cash bound](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#8-derivations).

Thus at $0<h<1$ and $t_2<t_*<t_1$, E06 minimizes this risk even among randomized decisions that can see the split. Any policy with positive probability of different **executed** prices or quantities loses strictly, as does one paying extra tickets for the same fills. The conditions matter. With $t_2=.2$ on balanced depth, E06’s conditional risk is .721955 while one lot gives .661904. Either shock mixture has the same conditional variance.

At each split and in each of maker and mixed, compare no order or one or two lots per side at every integral concession from −4 to 3 ticks before fees. These include crossing, passive improvement, full concession and missed demand. The FIFO calculator replayed both customer signs and all five possible terminal moves for these $17^2$ pairs and E06. Reweighting the 11,600 histories checked 132 comparisons at $\lambda=.5,.6,.65$, including the tie and offsets of $10^{-6}$ in $t$ at each risk coefficient. The other two switch points were .307759127 and .083426203. The largest relative error in achieved and minimum risk was below $4.4\times10^{-15}$. [T §11.1] [G8 p. 150]

#### What does the withdrawal test cost?

On Common start flat and replay 24 matched two-hour histories per mode from seed 836001 with .4 committed and operating credit. Compare [E06](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#4-policy) with [C006](design-space.md), counting **both** eligible levels under the same price bound. Keep both the two-lot position cap and two-lot ticket. In the second column, apply E06 to C006’s observations and count decisions where it would submit less size among those with any order. For the remaining columns run each rule on its own resulting books and inventory. Differences are E06 minus C006 with [matched deletion standard errors](#comparing-paid-edge-on-matched-paths).

| Mode | Smaller submissions / decisions with orders | Time at the cap, E06 / C006 | Two-hour gain difference | Sharpe difference per √s |
|---|---:|---:|---:|---:|
| Maker | 2,572 / 92,759 | 61.93% / 63.17% | −.00217 ± .00123 | +.00165 ± .00577 |
| Taker | 346 / 26,461 | 82.94% / 83.44% | −.00224 ± .00068 | +.00847 ± .00360 |
| Mixed | 2,470 / 95,033 | 72.48% / 73.49% | −.00426 ± .00115 | −.00125 ± .00653 |

The stress reduces time at the cap by more than eight standard errors in each mode. In mixed it saves .00190 on spread paid but gives up .00357 on the gap between mark and midpoint and .00232 on held inventory. No Sharpe difference clears three standard errors. The Common law imposes no loss of exactly one queue at the next decision.

#### Validating the exit-depth profile

In [E06](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#7-profile) a change in the distribution of depth can change size while best prices and total displayed lots stay fixed. At oracle 100 put four bid lots at 96 and 95 in the [one-visit market](environment.md#losing-one-displayed-exit-price). Change the split from two plus two to three plus one. With three asks at 98 the flat taker and mixed policies request two lots immediately in the first case and one in the second. Maker changes its bid by the same quantity and retreats to 97. At 104 on the ask, maker and mixed instead post at 98. Both examples use the fee-inclusive limits.

**Operating law.** Each mode starts from a fresh flat P1 account. Fit [periodic steps](#accuracy-of-a-numerical-profile) of 12 decisions to 24 two-hour histories (806001–806024) plus 512 independent opening steps from 9260000. Index the next step by inventory, basis sign and dislocation sign. Keep Common’s reward and fee dates, pooling the current discount within the step rows. Use actual paid fees. On operating credit, a funding debit cannot affect subsequent orders. For each applicable phase use the eligible balance just before its endpoint to estimate the joint settlement law, and apply it only at the contractual date. Mark all active commitments on the physical path. The fitted state pools their different remaining lifetimes.

Maker and mixed retain all five signed lot counts. Taker groups one and two lots of the same sign only for selecting a transition row. Actual balances enter cash, funding and time spent at each position. Each occupied operating row has at least ten departures per applicable clock. Splitting observed taker positions into exact counts leaves some rows with just one departure. It changes Sharpe by at most .0146%, yet raises Toxic flow’s relaxation estimate by 39.85% and Common’s third cumulant by 18.21%. The small change in Sharpe does not settle either quantity.

**How can a two-lot IOC leave one lot?** In a continuous isolated book start with negative depth, basis and dislocation signs. Keep spot near the closest opening tick less .27 tick. At $.75\Delta$ the image shows four lots at the bid and twelve at the ask. Call the dealer’s buy limit tick $L$. Let two outside buyers take four lots each, switch depth positive and move the projected bid to $L$ at decision one. Its twelve incoming lots leave four or eight after crossing. Sell into it until three remain. Move the projected ask to $L$ at effect. Three of its four incoming lots meet that bid. The dealer buys one and cannot pay for the next tick.

On Common use outside buyers to take seven of eight at $L$ before effect. On Slow use positive basis, spot near the opening tick plus .27 tick and outside buys clearing eleven of twelve before the dealer. Mirror the paths for sales. Noncrossing images then keep the inventory. All 48 signed paths at .26, .27 and .28 tick offsets held one lot at decision 12. The required signs, counts and open price intervals have positive probability. An unobserved row in a training sample can therefore be reachable. [First protected execution](environment.md#execution-of-the-first-protected-ioc)

**Fixed-start checks.** For each horizon $T$ check the mean and four transforms at $\theta z_0\max(w,\sqrt{v\Delta})\sqrt{T/\Delta}=\pm.075,\pm.15$. One isolated book’s spot variance rate $v$ sets the test scale. From seed 9360000 use 128 paths at $12\Delta$. From 836001 use 24 first hours. The largest discrepancies were 2.253 and 2.745 standard errors (SE), rounded up. Backward conditioning on individual cash transitions reproduced the targets of the 73 final comparisons including the Rebate retry within $3.43\times10^{-13}$ relative error. All 4,320 path evaluations reconciled gain and holding seconds.

Fit a second law to the first and continuing hours on the same 24 histories, grouping cash and price moves in units $wz_0/20,w/20$. Test from flat on 24 separate paths from 9460000. Rebate maker missed by 4.540 SE and passed within 2.113 on 96 fresh paths from 9460024. Toxic mixed missed by 4.498 and then 4.149 SE. Its original training mean was −1.920048 versus −2.085898 and −2.025258 in settlement currency. The training excess over the retry was .105210, of which .131129 came from spot revaluation of inventory already held.

On this isolated book that revaluation has mean zero. For the Toxic mixed hourly comparison only, [balance the two predictable exposure moments](#accuracy-of-a-numerical-profile) separately for the first and continuing hours. Keep the physical gains intact. Effective sample sizes are 12.85 and 22.31 out of 24, with standardized residuals below $3\times10^{-11}$. Refitting gives first-hour mean −2.009738. All five statistics passed within 1.289 SE on 24 new hours from 9660000. The primary 12-decision estimator uses the original weights throughout.

**Numerical resolution.** On the primary grid use cash and price widths $wz_0/4,w/4$. The two 32-point derivative checks at radii $.55,.77$ divided by $\sqrt{c_2H_F}$ agreed within $5.244\times10^{-8}$ relatively. Halving both widths changes the four rates by at most $(1.92\times10^{-15},.000268,.00213,.00202)$ in relative terms. Applying the [bin bounds](#accuracy-of-a-numerical-profile) from that finer width to ungrouped marks on the same transitions allows at most .082% higher variance and .905% lower positive exponents relative to the original grid.

At both dates the differences in four finite cumulants used at most 66.75% of the [six-SE refinement thresholds](#comparing-paid-edge-on-matched-paths). The hourly law still reverses one mean, nine skew signs and thirteen excess signs at each horizon. Hourly to short-step SD ratios span .665–1.203. Use 131,072 Fourier cells for Jump-prone and Slow maker at both dates and Slow mixed at one day, otherwise 2,048. The hourly comparison uses 16,384. The inversion bounds hold conditional on each estimated law.

**One-day checks.** Run maker from flat through all 24 settlements on 24 new full days per market (42606000–42606023). At each hour reconcile paid cash and time held. The mean and four transforms agree with the short-step calculation within .281 SE on Jump-prone and 1.800 SE on Slow. The last column gives the simulated number of losing days and a 95% binomial interval for their probability. Endpoints are rounded outwards.

| Market | Mean daily ROI, short step / hourly | Simulated mean ROI ± SE | Short-step loss probability | Hourly loss probability | Physical losses and interval |
|---|---:|---:|---:|---:|---:|
| Jump-prone | .23757 / −.15575 | .21124 ± .11642 | .32593–.32804 | .61794–.64719 | 6/24 · .0711–.5220 |
| Slow block | .35576 / .06742 | .45253 ± .07126 | .21012–.21181 | .40660–.44127 | 1/24 · .0003–.2441 |

Both hourly loss intervals lie above the respective simulation intervals. On Slow, refitting the short-step law on 24 independent two-hour histories from 836001 also changes maker edge from $+1.65$ to $-1.00$ in millionths of currency per second. Treat its sign as unresolved. Slow mixed gives one-day loss .0019423–.0019784 on the short clock versus .0000269–.0000468 on the hourly clock. The maker checks cannot resolve that mixed tail.

**Curvature and mode choice.** Use the second hour for inventory residence and for the decision-horizon regression. At the actual phase relaxation horizon use fresh simulations from 9560000, rotating through Common’s reward phases and averaging eligible funding cash over its orbit. On the second set of Common histories decision curvature is positive by 3.03, 32.85 and 14.83 deletion SE for maker, taker and mixed. At relaxation all three estimates are within 2.56 SE of zero on 240 further paths per mode from 69706000 with phase seed 69706900.

All eight fitted mode leaders persist at six and twenty decisions and on the second set of 24 histories at twelve decisions. The second fit shares the independent opening sample with the primary fit. On Common the taker skew sign reverses at six decisions and in the second fit, and mixed excess changes sign at twenty decisions. Comparing two-hour Sharpe rates on the matched independent paths, only Toxic flow and Slow block separate the leader from **both** rivals by three [deletion SE](#comparing-paid-edge-on-matched-paths). On Common, mixed exceeds taker by $.02185\pm.02186$ per square-root second.

**Interventions.** For market index $j$ from zero in table order, start eight matched paths at $34060000+10000j$. Take three complete windows each at least 48 times the longer decision interval. Refine with 24 paths starting 1,000 seeds later and twice that minimum duration. Use the final two windows, the [funding correction and paired ratios](#comparing-paid-edge-on-matched-paths), and remove the mean-zero spot revaluation only for refined continuous isolated edge estimates. The 1,924 settings include 832 refinements. In units $g_0=wz_0/\Delta$ the printed differences show estimates ± three SE. A supported sign excludes zero and passes checks for variation across windows and, where repeated, cohorts. Opposite signs need not imply a continuous crossing.

### How a timed withdrawal changes inventory risk

Use the [sweep service](environment.md#a-sweep-followed-by-another-customer) for [E07](../easy/E07-pausing-the-exposed-side-after-a-sweep.md#6-modes). Write $I$ for the indicator that the dealer enters a visit holding a lot. Use tick-lots of cash per visit here. A normal passive fill earns $g=1.875$ after fees and before joint mark and tickets. A displaced fill earns $G=2.875$ in maker and $U=1.93$ otherwise. Put $u=1$ for maker and mixed, 0 for taker. The displacement opportunity has probability $w_D=y$ in maker and 1 otherwise.

From flat, a recent normal sweep excludes the exposed opening. Only a reversal or a forced order against the opening sign fills the other side, with probability $l=1-p-r/2$. At the cap the eligible side reduces and always stays open in a passive mode. The customer hits that side with probability one half by symmetry. Thus with $F=(1-x)u+xw_D$, the probabilities of opening and exiting are
$$
b=F-u(1-x)h(1-l),\qquad d=F/2.
$$
Set $D=b+d$ and $P=b/D$. Assume $b,d>0$. The stationary masses at signed positions $-1,0,1$ are $P/2,1-P,P/2$ by balance. The two-state transition has eigenvalues $1,1-D$. The odd signed direction has eigenvalue $1-d$ since only an exit changes a held position. Hence boundary RMS is $\sqrt P$ lots and relaxation is $-16/\log\max(1-d,|1-D|)$ seconds. As $F$ decreases to zero, $d\le D\le3F/2$ gives order $16/F$.

**Cash.** Let $Z$ be gain before the final independent mark. The following conditional rows give all outcomes. Each entry shows probability followed by gain. A customer repeat can hurt a carried lot on a miss. At an exit the net position is zero at the price change. [T §14.1] [C10 pp. 248–250]

| Book and starting position | Changes between flat and held | Stays flat or stays held |
|---|---|---|
| Normal, $u=1$, flat | $1-h$ at $g-2c$, $hl$ at $g-c$ | $h(1-l)$ at $-c$ |
| Normal, $u=1$, held | $1/2$ at $g-c$ | $hp/2$ at $-3-c$, $(1-hp)/2$ at $-c$ |
| Normal, taker, flat | — | 1 at 0 |
| Normal, taker, held | — | $hp/2$ at each of $\pm3$, $1-hp$ at 0 |
| Displaced, flat | $w_D$ at $G-(1+u)c$ | $1-w_D$ at $-(1+u)c$ |
| Displaced, held | $w_D/2$ at $G-c$ | $1-w_D/2$ at $-uc$ |

Weight the normal rows by $1-x$ and displaced rows by $x$. Summing gives the means
$$
\begin{aligned}
a_0&=(b-xw_D)g+xw_DG-c[u(1-x)(2-h)+x(1+u)],\\
a_1&=[(1-x)u(g-3hp)+xw_DG]/2-c[u+x(1-u)/2],\\
m&=(1-P)a_0+Pa_1.
\end{aligned}
$$
With $N$ the number of tickets, $E N$ is the same weighted average of the two bracketed ticket counts. Its independence from $c$ under operating credit makes the edge affine in $c$. Thus the exact break is $c_*=m|_{c=0}/E N$ when $E N>0$. There are $2Pd$ filled lots per visit since the two stationary transition flows balance.

**Variance and higher moments.** Put $v=(a_1-a_0)/D$ and $\Delta I=I'-I$. Then $E[Z+v\Delta I\mid I]=m$ by substitution. Corrected increments have no serial covariance. The bounded endpoint change cannot affect variance per visit in the limit. Let $K=E[Z\Delta I]$, obtained by subtracting the held row’s exit contribution from the flat row’s entry contribution at their stationary weights. In the table, sum the squares of the cash amounts with those same probabilities to get $E Z^2$. Since $E(\Delta I)^2=2Pd$ and the final shock has independent fair sign,
$$
V=E Z^2-m^2+2v(K+Pdv)+PJ^2.
$$
The variance rate is $V/16$. Calendar holdings can differ from boundary holdings because an IOC precedes the outside customer. Use the actual residence clock on the physical presets. [T §11.3]

For cumulative squared holdings use $B=I-P+\Delta I/D$. This also has zero conditional mean. Summing pre-fill instead of post-fill indicators changes only endpoints. Since $\operatorname{Cov}(I_0,I_j)=P(1-P)(1-D)^j$, the summed variance per visit is $P(1-P)(2-D)/D$. In the covariance with corrected cash the $I-P$ term vanishes by conditioning. The [independent-shock expansion](#higher-cumulants-when-a-held-lot-faces-a-large-price-move) with $I^2=I$ therefore gives
$$
A_3=[J^2](16c_3)=3(K+2Pdv)/D,\qquad
A_4=[J^4](16c_4)=3P(1-P)(2-D)/D-2P.
$$
The $J$-dependent terms in the third and fourth cumulants have degrees at most two and four respectively. The leading orders in the table exclude vanishing coefficients. At a cancellation use the full derivatives.

For $m>0$ the analytic visit log growth satisfies
$$
16J^2\Lambda(-s/J^2)=-ms+Ps^2/2+O(J^{-2})
$$
uniformly on bounded $s$. Indeed the independent mark inserts $\cosh(J\theta)$ on held destinations, so its leading term at this tilt is $s^2/(2J^2)$ times the held indicator. Differentiate the simple root at zero with stationary weights. An adverse final shock can repeat while held. Convexity puts the minimum near $s=m/P$ and the nonzero root near $2m/P$. Thus $J^2\iota\to m^2/(32P)$ and $J^2R^*\to2m/P$. Simplicity of the derivative zero and the adjustment root gives expansions in $J^{-2}$. Use $J=1,2,3$ for the polynomial coefficients and combine each scaled exponent at $J=256,128$ with weights $4/3,-1/3$ to remove its first correction. All 36 comparisons agreed within $3.50\times10^{-8}$ relative error. [Loss and buffer conventions](#edge-risk-and-tails)

#### Can a second lot pay with a one-lot cap?

Increasing E07’s requested clip from one to two changes only an inward trade from a held position. A passive customer can take just one. On a displaced visit a qualifying immediate order can cross from one bound to the other by trading two. This event has probability $s=x/2$ conditional on holding for taker and mixed. Set $s=0$ for maker. More than two cannot be admitted at any position.

The exit probability falls to $d-s$, the held row’s gain increases by $sU$, and the new stationary holding probability is $P_{\infty,2}=b/(D-s)$. Substituting into the stationary mean shows that the increase **per visit** is
$$
m_2-m=P_{\infty,2}s(U+v).
$$
For taker this reduces to $x(2U+c)/6$. For mixed, multiplying $U+v$ by $D$ gives the following expression.
$$
b(U-g)+gx+(1-x)\left[(U+g)/2-3hp/2\right]+c[1-(1-x)h].
$$
This is positive even at $hp=1$ since $U>g$ and $U+g>3$. Maker gains nothing from the second lot on this market. These conclusions concern the specified one-lot customer law. On a full order book the passive quantity can affect exposure too.

After $t$ visits from flat the holding probability satisfies $P_{t+1}=b+(1-D+s)P_t$. Thus $P_t=P_{\infty,2}[1-(1-D+s)^t]$. For $n$ visits, summing the expected gains gives
$$
n m_2+(a_0-m_2)\frac{1-(1-D+s)^n}{D-s}.
$$
For the original clip take $s=0$. The formula covers taker at two lots where flat is transient. The first visit gives no advantage and through two visits the gain difference is $bsU$. At $h=.5,x=.3,y=.7$, increasing the clip raises mean taker gain per visit from .38000 to .57450 and mixed gain from .89646 to 1.02827. Maker stays at .92020. All 135 comparisons at one, two, 63, 5,400 and 162,000 visits agreed with the fixed-start FIFO calculator within $2.61\times10^{-11}$ relative error.

#### Which reversal earns the second lot?

In the physical presets an outside order can take two passive lots. Compare $n=2$ with $n=1$ from flat at the same one-lot position limit and .2 capital. In mixed mode also allow the second lot only on a passive order or only on an immediate order. Keep the original pause in all cases. The table gives differences in two-hour marked gain in settlement currency, with [paired standard errors](#comparing-paid-edge-on-matched-paths) over seeds 837001–837024. The two rightmost columns give the extra fraction of time holding either signed lot, in percentage points. [E07 sizing](../easy/E07-pausing-the-exposed-side-after-a-sweep.md#4-policy)

| Mode and eligible reversal | Common gain | Jump-prone gain | Common exposure | Jump-prone exposure |
|---|---:|---:|---:|---:|
| Maker | +.04434 ± .00227 | −.06241 ± .00651 | +23.42 | +23.60 |
| Taker | +.04706 ± .00128 | +.03827 ± .00311 | +14.82 | +15.47 |
| Mixed, passive only | +.00266 ± .00237 | −.09661 ± .00416 | +14.59 | +13.13 |
| Mixed, immediate only | +.01314 ± .00086 | +.01697 ± .00213 | +1.94 | +3.00 |
| Mixed, either | +.02350 ± .00214 | −.08339 ± .00494 | +18.67 | +20.76 |

On Jump-prone, passive reversals alone added .08138 of spread in mixed mode but lost .16059 on the difference between the mark and midpoint at execution. Immediate reversals alone paid .01257 more spread and earned .02542 more on that difference. With both enabled, 10,488 of 26,420 two-lot posts and 3,201 of 4,390 two-lot immediate orders completed the reversal. Mean gain fell from .06140 to −.02199. On Common both together raised mean gain from .29221 to .31571. Earlier reversals change the inventory available for later orders, so the two separate effects need not add. These comparisons include all price moves on held lots.

#### What is the timestamp worth?

Start flat in the same [sweep service](environment.md#a-sweep-followed-by-another-customer), set $J=0$ and compare maker decisions at equal capital for one visit. Minimize $E\exp(-\lambda Y/g)$ with $\lambda>0$. First condition on a normal book and on $z=\mathbf1_{\{S_f=A\}}$. Allow an alternative to observe both signs, but neither the sweep age nor any proxy for it. Let $p$ denote the repeat probability on a recent normal visit, $r$ the forced fraction, $q_c=1-p-r$, and $l_0=(1-r)/2$ in this calculation. [G8 p. 150] [T §11.1] [T §14.1]

A one-lot customer can reach an inside quote without sweeping the six outside lots. The most favourable executed prices for the dealer are 98 and 102. A worse queue position at the outside price gives no execution. A more aggressive inside quote earns less on the same event. Paying for an unfilled order cannot improve the risk. Thus the best possible decision after observing the signs uses at most one order per side at these two prices. Randomization gives an average of the corresponding risks.

The **safe** side sells to a reversal after a sell sweep or buys from a reversal after a buy sweep. Its fill probability is $b_z=l_0(1-h)+hq_c+r(1-z)$. The exposed side has probability $d_z=l_0(1-h)+rz$ of a harmless fill and $hp$ of a fill followed by a three-tick loss. Write
$$
C_\lambda=1-e^{-\lambda},\quad B_\lambda=e^{\lambda(3/g-1)}-1,\quad t=e^{\lambda c/g}.
$$
With neither side active risk equals one. With the safe side alone, the exposed side alone and both respectively it equals
$$
U_z=t(1-C_\lambda b_z),\quad
D_z=t(1-C_\lambda d_z+B_\lambda hp),\quad
V=t^2[e^{-\lambda}+hp(B_\lambda+C_\lambda)].
$$
Suppose $C_\lambda\min(l_0,q_c)>(1-1/t)(1+pB_\lambda)$. Then $U_z<1$, and $V-D_z=(t-1)D_z-t^2 C_\lambda b_z<0$ by bounding $D_z\le t(1+pB_\lambda)$. Only $U_z$ and $V$ can minimize risk.

Put
$$
\alpha=C_\lambda l_0+pB_\lambda+(t-1)p(B_\lambda+C_\lambda),\qquad
\beta_z=C_\lambda(l_0+rz)-(t-1)e^{-\lambda}.
$$
Subtraction gives $V-U_z=t(\alpha h-\beta_z)$. At $0<\beta_0\le\beta_1<\alpha$ the best decision without the age uses both sides below $\beta_z/\alpha$, only the safe side above, and either at equality. E07 sees age and obtains $R_z=(1-h)V(0)+hU_z(1)$. Subtracting from each alternative gives the best rival’s excess risk
$$
G_z=t\min\{h(\alpha-\beta_z),(1-h)\beta_z\}>0\qquad (0<h<1).
$$
In particular, skipping the visit also loses to E07. A channel that disclosed the sweep’s age through another state variable could erase this advantage.

Average over $z$ to get $R$ and $G_{\rm age}$. On a displaced visit E07 pays two tickets, earning 2.875 if the customer comes. Its conditional risk is $R_D=t^2(1-y+ye^{-2.875\lambda/g})$. Even assigning the rival zero risk on every displaced visit gives E07 strict preference whenever
$$
x<\frac{G_{\rm age}}{G_{\rm age}+R_D}.
$$
Indeed $(1-x)R+xR_D<(1-x)(R+G_{\rm age})\le1$. Convexity of the exponential implies positive expected gain from flat. Check the separate operating condition $m>0$ for repeated visits.

At $\lambda=.5$ with the baseline probabilities and cost, the two thresholds in $h$ are .421671 and .518027. At $h=.5$ the normal risks are .752678 for E07 and .845670 for the best rival without age. At $x=.05,y=.7$ the calculator gives .746808 versus a lower bound of .803386 on rival risk. E07 earns 1.212688 tick-lots in expectation from flat. The 108 comparisons of strategy risk and the rival bound used actual FIFO submissions under each stress relation and agreed within $5\times10^{-15}$ relatively.

#### How often can the book be displaced?

Give the rival access to both passive and immediate orders. Compare one visit from flat, with the same equity and one-lot position limit. The dealer decides once, before learning whether a customer will arrive. At this decision outstanding orders reserve both extremes of inventory separately. A buy and a sale can coexist. Two buys cannot use the same unit of headroom even if one would execute first. [Order admission](environment.md) · [T §2.2] [T §2.5]

On the normal book a crossing costs at least 3.07 ticks against the mark, more than even the most favourable mark change. A simultaneous passive offset earns at most 1.875 before tickets and the pair ends flat. Two immediate trades lose 6.14. Removing any such crossing leaves the previous minimum $R+G_{\rm age}$ attainable.

On a displaced book take $A=1$. Buying immediately at 98 earns $U=1.93$ after fees. Alternatively bid 94, one tick above 93. This earns $L=5.875$ if a seller comes. Joining 93 leaves six lots ahead, while bidding higher sacrifices cash without improving reach. An ask cannot fill against that seller. Selling immediately loses 7.07, more than either purchase can earn. Reflection covers $A=-1$. Expiry before the customer can only remove a fill. Skipping the order avoids its fee. Thus the best conditional risk is
$$
D_*=\min\{1,\ te^{-\lambda U/g},\ t(1-y+ye^{-\lambda L/g})\}.
$$
For $c<U$, taking gives way to posting at $y_*=(1-e^{-\lambda U/g})/(1-e^{-\lambda L/g})$. A maker-only competitor omits the immediate term.

E07 mixed has the same normal risk as maker. Its displaced risk is $R_{D,X}=t^2e^{-\lambda U/g}$, since the other post costs a ticket. Use $R_{D,M}=R_D$ above. Subtracting the rival's risk gives $x(R_{D,i}-D_*)-(1-x)G_{\rm age}$. The exact upper threshold against this larger class is
$$
x_i^*=\frac{G_{\rm age}}{G_{\rm age}+R_{D,i}-D_*},\qquad i\in\{M,X\}.
$$
Below it E07 wins, at equality it ties, and above it the best alternative wins. At the preceding inputs $y_*=.508430$. With $y=.7$, the thresholds are .333824 for maker and .371031 for mixed. At $x=.05$ the competing minimum is .825872 against .746808 and .745411 respectively. A displaced book can therefore be frequent enough for the rival's price improvement to outweigh the missing timestamp.

The FIFO calculation enumerated abstention or one order per side at every tick between the two touches inclusive, in both submission orders for pairs. Deeper passive orders cannot fill and more aggressive immediate limits pay the same touch. Across 1,470 distinct execution histories, 12 normal and 48 displaced minima agreed with the formulas. Three sets of $(h,p,r,\lambda)$ were $(.5,.65,.10,.5),(.2,.50,.15,.4),(.8,.45,.15,.7)$ at $c=.03$. For each, test $y=0,.2,y_*,y_*\pm10^{-6},.7,.95,1$. All 144 comparisons at $x_i^*$ and offsets of $\pm10^{-6}$ reproduced the stated order, with 48 ties and maximum relative risk error below $1.11\times10^{-14}$.

The common cap matters. In 4,760 replays with up to four submissions, 4,592 included duplicate tickets on the same side. Removing the duplicates saved just their message charges, with cash residual below $10^{-12}$. All 56 oversized single orders failed admission. Keep the opening equity of 500 but raise the limit to two. On a displaced book with $A=1$, a dealer can now buy immediately at 98 and bid 94. With a later seller it earns $1.93+5.875-2c=7.745$ instead of $1.93-2c=1.87$ on the same attempted orders.

#### How accurate must a rival’s timing signal be?

Keep the one-visit comparison from flat with $J=0$. E07 knows the exact age. Give the rival a report of “recent” or “old” on normal visits, independently flipped with probability $0\le\epsilon\le1/2$, and no other age information. The [two remaining actions](#what-is-the-timestamp-worth) suffice at every posterior probability of a recent sweep. For stress relation $z$, quoting only the safe side on an old visit costs $A_z=t(1-h)\beta_z$ in excess risk weighted by the old-visit probability. Quoting both sides on a recent visit costs $B_z=th(\alpha-\beta_z)$ on the same basis.

Minimize separately for each report, then sum. The rival’s excess risk on normal visits with this $z$ is
$$
\min\{(1-\epsilon)A_z,\epsilon B_z\}+\min\{\epsilon A_z,(1-\epsilon)B_z\}
=\min\{A_z,B_z,\epsilon(A_z+B_z)\}.
$$
The last form follows by expanding the four choices and dropping $(1-\epsilon)(A_z+B_z)$. Let $G(\epsilon)$ average the result over the two equally likely stress relations. E07 mode $i$ wins precisely when $(1-x)G(\epsilon)>x(R_{D,i}-D_*)$. A perfect report gives $G(0)=0$ and a fair coin gives $G(1/2)=G_{\rm age}$.

At $h=.5,p=.65,r=.10,\lambda=.5,c=.03,x=.05,y=.7$, $G$ starts with slope .20581507. One term stops growing at .42167111 and the other at .48197304. Both ties occur on the first segment, at flip probabilities .04745540 for maker and .04031181 for mixed. Below each tie the rival wins. These thresholds require equal error rates for old and recent sweeps.

Using the same 1,470 FIFO histories and three parameter sets as above, price every action conditional on each report for $y=.25,.7,.95$. Test $x=.05$ and a second $x$ chosen to put the tie halfway up the second increasing segment of $G$. The 252 comparisons include both endpoints, both slope changes, 36 ties and offsets of $10^{-6}$ on either side of each tie. Relative risk errors were below $1.07\times10^{-14}$.

#### Does the advantage last when the dealer carries inventory?

Take $h=.5,x=.05,y=.7,\lambda=.5$, the same costs and customer probabilities, and independent final moves of $\pm J$ ticks each visit. Start flat. Compare $E\exp(-\lambda Y/g)$ on **cumulative** marked gain, including any remaining lot. Let the rival use all earlier history, remaining horizon, the present book and both signs. Exclude any additional clue to the current sweep age, including the opening trade's execution and receipt times. Keep both the single decision and one-lot position bound. [Sweep service](environment.md#a-sweep-followed-by-another-customer) · [G8 p. 150]

| $J$ | Visits where maker beats the best such rival | Visits where mixed beats it | Long-run risk factor per visit, maker / mixed / rival |
|---:|---|---|---|
| 0 | All positive horizons | All positive horizons | .912773 / .911989 / .914458 |
| 1 | 1–23 | 1–32 | .936569 / .935717 / .934226 |
| 2 | 1–3 | 1–2 | 1.010115 / 1.008973 / .978894 |

Outside the indicated ranges the rival wins strictly. For example, at $J=1$ maker risk on visit 24 is .161668 versus .161610. At $J=2$ the rival can give up ordinary openings and still profit from displacement. With a held position it can trade through flat. A frequent opening on an old sweep now leaves inventory exposed to a larger independent move.

**Reproducing the comparison.** By reflection the two continuation values correspond to flat and held. For each signed starting position $i$, observe book type, $A$ and $z$. Before taking their average, minimize over these actions.

* From flat allow no order, a passive lot or an immediate lot independently per side. Put any immediate order first. A passive order that blocks a later immediate trade has the same fills as deleting that immediate order, with an extra charge.
* From a bound only the inward side is admissible. Skip, post one, cross one, cross two, or cross one and post another. Two resting lots can fill only one. A single immediate order for two spends one ticket and both lots fill at the same touch. An extra cancellation or earlier expiry cannot create a different customer.

For each executed passive lot take the most favourable improving price. All inside prices attract the same one-lot demand on that side. Use the [execution cash identity](#from-executions-to-a-law-of-wealth). For a customer outcome with signed position $i'$ after execution, denote by $Z$ net cash including the joint mark, before the independent move. At $\theta=-\lambda/g$ define the two entries of an action row by
$$
M_j=E[e^{\theta Z}\mathbf1_{\{|i'|=j\}}\mid i,\text{book},A,z,\text{action}]\cosh(\theta jJ),\qquad j=0,1.
$$
For example, while long on a displaced book with $A=-1$, selling one immediately and posting another at 106 gives row
$$
\left((1-y)e^{\theta(U-2c)},\ y e^{\theta(U+L-2c)}\cosh(\theta J)\right).
$$
For a continuation vector $v$ let $(Tv)_{|i|}$ average the minimum of $M v$ over observations. Fresh visits are independent conditional on the position. Past cash multiplies current risk by a positive factor, so induction gives the optimal rival risk from flat as $(T^n\mathbf1)_0$ after $n$ visits. Randomization cannot improve the minimum. For E07 use the linear operator formed from its [cash rows](#how-a-timed-withdrawal-changes-inventory-risk).

**Checking every horizon.** For $J=0,1$, from flat post only on side $A$ at the most favourable improving price. For $J=2$ do this on displaced books only. When holding, post inward on normal visits. On displacement cross one and post a second when $A=-i$, otherwise skip. Write the resulting averaged rival matrix as $\left(\begin{smallmatrix}a&b\\d&f\end{smallmatrix}\right)$. Its positive eigenpair has
$$
s=\tfrac12(a+f+\sqrt{(a-f)^2+4bd}),\qquad v=(1,(s-a)/b).
$$
The second entries are 1.354871, 1.387710 and 1.632527 respectively. Substituting into every conditional action row verifies $Tv=sv$. The next best distinct action in the displayed menus costs at least .00403 more in these units. The finite-horizon minimizing action can differ.

Both operators preserve order and scale by positive constants. Apply either operator $n$ times to $v/\max v\le\mathbf1\le v/\min v$. Its flat risk lies in $[s^n/\max v,s^n/\min v]$ using its own eigenpair. The bounds separate permanently from visits 165 and 113 for maker and mixed at $J=0$, 143 and 218 at $J=1$, and 12 for both at $J=2$. Direct backward induction through those cutoffs gives the ranges above. The closest relative gap exceeded .00015.

Across the three shock sizes the FIFO calculator checked all 456 conditional action rows against a separate 42-digit evaluation of prices, ticket counts and position changes. Relative discrepancies were below $1.49\times10^{-14}$ with exact zero entries preserved. All 663 fixed-start E07 transforms through the cutoffs agreed within $1.14\times10^{-13}$ relative error. On 3,142 FIFO histories, expanding to all ticks from bid through ask, both submission orders and split tickets gave the same minima at every step within $6.67\times10^{-16}$ relatively. The rival is a comparison class. A specific neighbour need not attain its best risk.

#### Does a recent sweep change the next inventory?

Replay the 24 two-hour Common training histories per mode and the 512 separate openings. At each twelve-second boundary take the most recent depletion delivered through that instant. Include ties. Store the aggressor’s sign if the report’s source time is less than seven seconds old and zero otherwise. This assigns a state even to the last boundary where the dealer makes no further decision. Reconstructing this flag from the last report and any due messages agreed with the decision input at all 43,128 interior boundaries. Cash, positions and residence times reproduced exactly.

Splitting the operating states by that flag increases the grid from 13 states to 37, including the fresh account. Each row shows the minimum departure counts on each clock and the relative changes in the fitted statistics. Reward and funding rows have the same counts. Cumulant changes compare magnitudes when signs agree.

| Mode | Ordinary | Reward | Edge | Variance | Third | Fourth | Sharpe | Relaxation | Loss rate | Buffer exponent |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Maker | 22 | 6 | +.0174% | +.1306% | sign changed | −9.3935% | −.0478% | +2.6757% | −.2054% | +.3136% |
| Taker | 61 | 10 | −.0258% | −.2149% | +35.6437% | −6.9138% | +.0818% | −2.9474% | −.0170% | +.0787% |
| Mixed | 13 | 2 | −.0081% | +.0404% | +4.0796% | −4.7104% | −.0284% | +20.7682% | −.1141% | +.1252% |

Maker signed skew time went from $+.0001933$ s to $-.0002177$ s. Keeping just a binary indicator of a current pause gives $+.0000060$ s on 25 states. Retaining distinct cash marks on the 13- and 37-state fits preserves the reversal. Across all five fits per mode the largest relative discrepancy on two 32-point derivative contours was below $3.122\times10^{-8}$. The mean and four transforms on 128 short and 24 one-hour holdouts differed by at most 2.649 standard errors. The 37-state mixed relaxation estimate rises from 3.630 to 4.384 seconds, with only two observations for one reward row.

When flat, match histories with and without a pause by basis, dislocation and reward phase as in [the inventory comparison](#testing-the-state-and-time-step). The final columns show differences in percentage points with whole-history deletion standard errors. The largest effects appear during the next twelve seconds. The final position alone would miss them.

| Mode | No pause / pause observations | Change in fraction of next 12 s holding a lot | Change in probability of ending with a lot |
|---|---:|---:|---:|
| Maker | 3,869 / 1,315 | −7.94 ± 1.00 | −.76 ± 1.73 |
| Taker | 1,952 / 828 | −12.63 ± 1.18 | −1.29 ± 1.85 |
| Mixed | 3,109 / 1,205 | −9.10 ± .77 | +1.46 ± 1.41 |

These are conditional associations. Earlier orders and the customer sequence can affect both the pause signal and the later inventory.

**Why did maker skew change sign?** Center each twelve-second reward by $12\mu$. In the third power of a sum, the terms with all three indices equal contribute the mean one-step cube per second. The other terms depend on the sequence of steps. On the 13- and 37-state grids the first contribution was $-1.535$ and $-1.569$ in units of $10^{-13}$ currency cubed per second. The remainder fell from $+2.000$ to $+1.074$. The reversal comes mainly from the dependence across steps. Applying the [eigenpair recurrence](#numerical-verification-and-interpretation) to the chain with 300 explicit calendar positions reproduced the first three rates within $1.44\times10^{-11}$ relative error across all 15 fits.

Delete one two-hour history at a time from each grid, keeping the 512 separate openings. Maker $c_3$ is positive on 18 of 24 smaller fits and four of 24 larger fits. Taker's estimates are both within 1.09 [deletion standard errors](#comparing-paid-edge-on-matched-paths) of zero. Mixed stays negative by over 3.30 standard errors. Including the signed signal adds $.754\pm.272$ s to mixed relaxation. Each Sharpe change is within .58 paired standard errors of zero.

#### Validating the sweep pause profile

For [E07](../easy/E07-pausing-the-exposed-side-after-a-sweep.md#7-profile) start with an empty P1 account and no delivered image. Start each fit with 24 two-hour histories (807001–807024) plus 512 separate opening steps from 9270000. Use 12 decisions per transition. Calm mixed and Jump-prone maker add the histories specified below. The fresh state leads into twelve operating states indexed by signed position, basis sign and displacement sign. Each applicable operating row has at least 41 observations. Orders, remaining exposure, sweep age, current fee tier and queue positions control the physical executions. Histories differing in those coordinates share a fitted row. Common has a separate reward step at the end of every minute. Keep the actual fee and contractual funding calendar, using the eligible position and basis immediately before settlement. Under operating credit the dealer ignores accumulated gains, so each matching clock phase can also supply its hypothetical funding payment. [Periodic calculations](#from-executions-to-a-law-of-wealth)

**Two independent tests of the first hour.** Use $v$ from the isolated spot variance law to set test units. Check cash and four transforms at $\theta z_0\max(w,\sqrt{v\Delta})\sqrt{T/\Delta}=\pm.075,\pm.15$. Except for the revised Jump-prone maker tests below, test the primary fit at $12\Delta$ on 128 paths from 9370000 and one hour on 24 from 837001. Funding carry mixed missed the latter by 3.244 standard errors (SE), then passed within .831 on 96 fresh paths from 837025.

A second fit draws the entire first hour from one empirical law and subsequent hours independently from another, with cash and price widths $wz_0/20,w/20$. On 24 fresh hours from 9470000 Calm small-tick mixed missed by 3.320 SE, then by 3.813 on 96 new paths from 9470024. Its fitted mean was .247481 against .249259 on the retry. Of the .001778 difference only .000409 came from spot revaluation of pre-existing holdings. [Balancing two exposure moments](#accuracy-of-a-numerical-profile) still left a 3.599 SE discrepancy.

For this case enlarge the training sample on **both** clocks with 96 new two-hour histories from 10075000, retaining endpoints every twelve decisions. Keep equal weights. First-hour means are now .248851 on the primary grid and .248542 on the hourly grid. The latter passed within .033 SE on 24 new hours from 9670000 with mean .248527. The primary comparisons passed within .195 and .321 SE.

**Why the first Jump-prone maker estimate failed.** The first maker fit gave one-day mean ROI .52217 with SD .51304 and strict loss probability .15370–.15509. Keep the same tilts scaled to one day and run through all 24 settlements. In the next table SE measures simulation uncertainty across independent days. The last column gives the largest discrepancy in SE over mean gain and four transforms.

| Maker test | First seed | Days | Fitted mean ROI | Simulated mean ROI ± SE | Losing days | Largest gap |
|---|---:|---:|---:|---:|---:|---:|
| Jump-prone, initial | 42607000 | 24 | .52217 | .06871 ± .09006 | 10 | 5.331 |
| Jump-prone, retry | 42607024 | 96 | .52217 | .02925 ± .05429 | 44 | 9.668 |
| Jump-prone, revised | 43607000 | 24 | −.01334 | −.25993 ± .11230 | 15 | 2.337 |
| Slow block, original | 42607000 | 24 | 1.20010 | 1.34320 ± .08300 | 0 | 1.861 |

All five statistics missed twice on the initial Jump-prone fit. The mean missed by 5.035 and 9.080 SE. The 95% binomial interval on the retry was [.3248, .5960], excluding the fitted loss probability. The hourly gains and paid cash channels sum to terminal wealth change on each of the 168 days. Inventory residence times sum to 86,400 seconds per day.

The cause is visible in the original two-hour histories. In units of $12/C$ times mean two-hour cash, total gain was .53901 and spot revaluation of existing holdings was .73132. The latter has zero expectation on this isolated continuous book. The estimator had carried a favourable sample of spot moves into every later hour. On the same histories, [balancing the exposure moments](#accuracy-of-a-numerical-profile) moved the projected daily ROI to −.10116. No realized cash was removed. Both the basis mark and the simultaneous mark on new shares remain in wealth. [T §11.3] [T §14.1]

Add 360 independent two-hour histories from 10077000 on the 12-decision grid to both fits. The equal-weight daily estimates are now −.00161 from short steps and +.03596 from whole hours. At each starting state balance $G$ and $G^2-v\int q_{s-}^2 ds$ with positive weights preserving destination counts. In the fresh short-step row also match the four compensated exposure transforms at $\theta wz_0\sqrt{12}=\pm.075,\pm.15$. These are constraints on old holdings. The test tilts above apply to **total** wealth.

The 115,712 transitions include 896 opening steps. Each operating state has at least 4,153 departures. The smallest effective fraction is .9498 and the largest standardized residual is below $4.07\times10^{-11}$. The two hourly rows have effective counts 383.72 and 382.99 out of 384. Their one-day estimate is −.01572. The short-step estimate is −.01334 with training SE .05754, [deleting whole two-hour histories](#comparing-paid-edge-on-matched-paths) and holding the independent openings fixed. For comparison, training SE was .24781 on the original 24 balanced histories. Direct multiplication of augmented transition and cash matrices reproduced the one-hour, one-day and thirty-day means at 24, 96 and 384 histories within $3\times10^{-11}$ relative error.

On fresh paths starting at 11078000, 11079000 and 11077000 respectively, the revised short, primary hourly and alternative hourly comparisons passed within .554, .302 and .925 SE. The independent day test also passed. Its 95% loss interval is [.3520, .8513]. Treat the edge sign as unresolved. The fitted negative drift gives zero exponents on this estimated law. The exposure constraints require the continuous isolated price law. Slow block uses its original weights, and even zero losses in 24 days leaves a 95% interval up to .1425.

Across all 24 final cases the largest passing discrepancies were 1.771, 2.649 and 2.975 SE on the three shorter tests. Backward conditioning reproduced the targets of all 73 comparisons including the Funding carry retry within $4.414\times10^{-13}$ relative error. The 4,320 path evaluations reconciled cash and time held.

**Resolution.** Use cash and price widths $wz_0/4,w/4$. Two 32-point contours at radii $.55,.77$ divided by $\sqrt{c_2H_F}$ agreed on all four derivatives within $1.187\times10^{-8}$ relative error. Halving both widths changed the rates by at most $(5.83\times10^{-15},.001847,.01106,.004948)$ in relative terms. The [bin bounds](#accuracy-of-a-numerical-profile) allow at most .392% higher variance and 3.936% lower positive exponents after ungrouping on the same transitions.

Invert the day-one Jump-prone and Slow maker and mixed fits and the thirty-day Jump-prone maker fit with up to 131,072 Fourier cells. Use 2,048 otherwise. The revised Jump-prone maker’s strict loss intervals are .50855–.51089 at one day and .55410–.55642 at thirty days, rounded outwards. They bound inversion error conditional on the fit. The hourly fit used at most 47.66% of the [six-SE refinement allowance](#comparing-paid-edge-on-matched-paths) for the four finite cumulants at either date. Yet at each date it reversed ten skew and seventeen excess signs, with no mean sign change. Ratios of hourly to primary SD ranged from .7609 to 1.1872, rounded outwards.

**Risk and ranking.** Use unweighted second-hour residence times across all training histories for inventory. Only the 24 histories recorded every decision supply short-horizon curvature. At relaxation simulate the actual fractional horizon from seed 9570000 after 120 decisions plus the offset within Common’s reward cycle. Rotate through phases and average eligible funding contributions over the orbit. On 24 independent second hours Common decision curvature was positive by 4.47, 25.56 and 15.84 deletion SE in maker, taker and mixed. At relaxation all three signs remain unresolved within 1.655 SE on 240 more Common paths per mode (69707000–69707239, phase seed 69707900).

All eight mode leaders persisted at six and twenty decisions on the original histories, at twelve after splitting by whether any ticket was outstanding and at twelve on 24 separate histories from 837001. On Common the maker skew sign reverses at twenty decisions and on the separate histories, taker skew reverses at six and mixed excess reverses at twenty. Comparing two-hour Sharpe rates on the separate histories, only Toxic flow and Jump-prone separated the leader from both rivals by three paired SE. On Common the mixed lead over taker was $.0721\pm.0505$ per square-root second.

**Interventions.** For market index $j$ from zero in table order, use eight matched paths starting at $34070000+10000j$ in three windows of at least 48 times the longer decision interval. Refine on 24 fresh paths starting 1,000 seeds later with twice this duration. There are 1,831 settings including 787 refinements. A proven absence of entry gives zero cash directly. Otherwise compare the last two windows using [paired rates and funding corrections](#comparing-paid-edge-on-matched-paths). Remove mean-zero spot revaluation only from refined edge estimates on isolated continuous books. The tables show differences in units of $g_0=wz_0/\Delta$ with three SE on either side. Require stable signs across windows and cohorts for a reported bracket. A discontinuous change of orders can skip zero.

#### Do outstanding orders change the Jump-prone estimate?

In the 384 Jump-prone maker histories, inspect each 24-second endpoint after matching and before the dealer processes the reports due then. At **all** 115,200 endpoints the dealer’s private ledger still lists one or two orders. At 54,319 of those endpoints the venue reserves no lots on either side. A private ticket can remain on the ledger after a fill or expiry. Counting tickets therefore gives different information from counting reserved lots. The totals include 384 final snapshots, 210 with no reservation, and exclude the separate opening sample. [Order and report timing](environment.md#recognizing-an-exhausted-outside-queue)

Refit the same weighted projection, splitting each operating row by the private ticket count, the two separate buy and sell reservations, or all three quantities. The venue’s reservations are available only to the evaluator. The final column is the largest absolute error in standard errors on the independent mean and four transforms at 24 seconds, one hour and one day.

| Extra information | States including start | Fewest departures per operating row | One-day mean ROI | Thirty-day mean ROI | Largest error |
|---|---:|---:|---:|---:|---:|
| None | 13 | 4,153 | −.01334 | −.39763 | 2.337 |
| Private ticket count | 25 | 419 | −.01462 | −.43638 | 2.324 |
| Reserved lots by side | 33 | 618 | −.01289 | −.38408 | 2.341 |
| Both | 61 | 94 | −.01458 | −.43514 | 2.324 |

Every observed destination has an operating row. The smallest effective fraction exceeds .9128 and both derivative contours agree with all four rates within $3.72\times10^{-10}$ relatively. The largest daily mean change, .00129, is small beside the original .05754 training SE. The exercise tests these particular splits on the same histories. None resolves the sign of the edge.

#### How much can this maker pay per message?

On Jump-prone multiply both placement and cancellation costs by $x\ge0$, keeping the quota fixed. Let $B_T$ denote the total positive debit at $x=1$ through time $T$. Under operating credit the policy ignores accumulated gains. Inductively every admitted placement, rejected post, pending cancellation, execution and expiry is identical at each price. A cancellation costs cash even when the lot has already filled. Thus $Y_T(x)=Y_T(1)+(1-x)B_T$. The spot controls depend only on holdings and mark moves, so all projection weights are unchanged. Regrouping cash in bins leaves the weighted mean unchanged. [Message accounting](environment.md#regime-numbers) · [Cash-only price changes](#how-message-prices-change-the-mode)

The revised fit gives one-day mean ROI $.236386-.249722x$ and operating edge $(.547382-.578056x)\times10^{-6}$ currency per second. The respective breaks are .946596 and .946935. Repricing the 384 histories at zero, half and twice the charge verified the linear relation for both quantities and thirty-day mean ROI within $1.42\times10^{-12}$ relative error. At these prices and the original charge, twelve independent one-hour runs from 55107000 reproduced the same 12,740 placements and 102 cancellations per price. The maximum cash residual over 5,436 comparisons was below $2.2\times10^{-16}$ currency.

A small price change can therefore reverse the fitted sign. How well do the direct days locate that break? On the 96 retry days the [paired ratio](#comparing-paid-edge-on-matched-paths) of gross gain to debit gives 1.117 with a three-SE interval [.4648, 1.7689]. Removing the mean-zero spot term **only in estimating mean gain** gives .850 with interval [.4617, 1.2375]. On the separate 24 revised days the latter estimate is .751 with interval [.0753, 1.4262]. Both include the current charge. On the 96 days, moving from zero to twice the charge increases the number of actual strict losses from 26 to 63. Neither number uses the adjusted gains.

#### What did the pause cost?

Hold the [E07 policy](../easy/E07-pausing-the-exposed-side-after-a-sweep.md#4-policy), expiry, one-lot cap and capital fixed. In the second run hide only the depletion report. Start flat on the same 24 two-hour market seeds 837001–837024 per row. Each rule changes its own orders, subsequent fills and available inventory. The table shows time holding either signed lot and the difference in total marked gain, with the pause minus without, in settlement currency. Delete whole paired histories for each standard error.

| Market and mode | Time holding with / without pause | Gain with / without pause | Gain difference ± SE |
|---|---:|---:|---:|
| Common maker | 64.57% / 67.33% | .24075 / .25187 | −.01112 ± .00136 |
| Common taker | 80.45% / 83.63% | .27568 / .28568 | −.00999 ± .00088 |
| Common mixed | 70.76% / 73.82% | .29221 / .30620 | −.01399 ± .00156 |
| Toxic flow maker | 50.13% / 53.91% | −1.83295 / −2.28037 | +.44742 ± .03881 |
| Toxic flow taker | 61.39% / 80.61% | .71113 / .92069 | −.20956 ± .02909 |
| Toxic flow mixed | 51.24% / 58.99% | −1.57509 / −1.88078 | +.30569 ± .03784 |

On Toxic flow the maker gave up .32508 of spread and gained .62431 from the gap between mark and midpoint and .11765 on the simultaneous fill mark. This reduced its loss. The taker gave up .27848 on the gap between mark and midpoint. All six changes in two-hour Sharpe rate were within 1.20 paired standard errors of zero. A seven-second pause can suppress profitable opportunities even when the signal reduces exposure.

#### Did cancellation protect the resting lot?

Separate two decisions. First withhold new openings on the exposed side. Then try to withdraw an existing opening order. On the same seeds compare the full rule with a dealer who applies the same pause to new orders but never cancels. Keep expiry, valuation, capital and the maximum number of outstanding lots fixed. Each policy must await its own terminal notices. Count a withdrawal only when the matcher actually removes the order. [Report timing](environment.md#recognizing-an-exhausted-outside-queue)

| Market and mode | Removed / paid requests | Already filled | Filled in transit | Filled at effect | Post rejected | Extra two-hour gain from canceling ± SE |
|---|---:|---:|---:|---:|---:|---:|
| Common maker | 449 / 524 | 40 | 19 | 16 | 0 | −.001015 ± .000499 |
| Common mixed | 291 / 339 | 27 | 5 | 16 | 0 | −.000151 ± .000464 |
| Toxic flow maker | 3,171 / 3,909 | 439 | 135 | 164 | 0 | +.000264 ± .011520 |
| Toxic flow mixed | 2,663 / 3,292 | 384 | 105 | 140 | 0 | +.002832 ± .007115 |
| Slow block maker | 548 / 912 | 131 | 0 | 62 | 171 | −.004975 ± .003015 |
| Slow block mixed | 303 / 579 | 92 | 0 | 48 | 136 | −.000330 ± .002218 |

Of 9,555 charged requests, 7,425 removed a live order. The other requests targeted an order that had already traded without a delivered report, filled before the request took effect, or failed post-only admission. At equal timestamps the refresh can fill a quote before the cancellation acts. All 144 full runs reproduced the original hourly observations. Total message debits reconciled to admitted posts, immediate orders and cancels on both paths of every pair.

On Toxic flow the restriction on new openings alone improved two-hour gain by $.44716\pm.03598$ for maker and $.30286\pm.03519$ for mixed against ignoring the report. No incremental cancellation effect in the table clears three paired SE. Removing an order reveals neither whether it would have filled nor the subsequent cash on the inventory the dealer would have carried.

### When to sell the second lot at the same price

In the [marginal-lot experiment](environment.md#does-the-next-lot-carry-a-different-mark), [E08](../easy/E08-capping-the-marginal-toxic-lot.md#4-policy) earns the same expected amount on the first ordinary lot under either public law. At a concession of two ticks the net receipt is $g=1.97$. Subtracting the mean mark on a second executed lot gives $1.22$ under the low law and $-1.03$ under the high law. Only the low law earns the second lot. An informed order moves the price even if the dealer is at the cap. [T §14.1] [arXiv:2405.18594 pp. 7–11]

Use seconds, lots and tick-lots here. Write $x$ for displacement probability, $y$ for the chance of a follow-up there, $r$ for the forced probability on a normal visit and $h$ for the low-law probability there. Put $p=(1-r)/4$ and $t=hp$. On a normal book the chance of an informed customer is $p$. A normal customer can take a second lot with probability $t$ before checking headroom. Define the mode inputs as follows.

| Mode | Serves normal book $u$ | Opportunity on displacement $v$ | Net displaced price concession $G$ | Ticket factor $d$ |
|---|---:|---:|---:|---:|
| Maker | 1 | $y$ | 2.97 | 2 |
| Taker | 0 | 1 | 1.93 | $x$ |
| Mixed | 1 | 1 | 1.93 | 2 |

For a ticket of at least two lots put
$$
F=(1-x)u+xv,\qquad b=\frac{(1-x)ut+xv/2}{F},\qquad D=5+2b-4b^2.
$$
Assume $F>0$. An opportunity occurs with probability $F$. Conditional on it, demand eligible for both lots has probability $b\in[0,1/2]$. With a one-lot ticket use $b=t=0$ and remove the second lot on displacement. The dealer's requested side $e=\pm1$ is fair, since the public stress sign is fair and E08 ignores it. Starting at signed lots $i$, a demand for $k$ fills $\ell=\min(k,2-ei)$ and leaves $j=i+e\ell$.

#### Which inventory clock?

By reflection it suffices to start at $i=0,1,2$ and use destination $|j|$. Averaging over the side and size on an opportunity gives
$$
P_b=\begin{pmatrix}
0&1-b&b\\
(1-b)/2&b/2&1/2\\
b/2&(1-b)/2&1/2
\end{pmatrix},\quad P_F=(1-F)I+FP_b,\quad
\pi=\frac{(1,2(1-b^2),2(1+b-b^2))}{D}.
$$
For example, an inward two-lot order starting from one ends at the opposite one. Direct multiplication gives $\pi P_b=\pi$. Split each nonzero mass equally across signs. The boundary mean squared holding is $Q=\pi_1+4\pi_2$.

For odd functions specified at positive one and two the opportunity rows are $(-b/2,1/2)$ and $((1-b)/2,1/2)$. Their roots are $[1-b\pm\sqrt{(1-b)^2+4}]/4$. Dividing the cubic for $P_b$ by its stationary factor gives the other two roots $[-(1-b)\pm\sqrt{(1-b)^2+4(1-2b)^2}]/4$. The larger odd root $\rho$ dominates in modulus since $0\le1-2b\le1$. Replacing each root $z$ by $1-F+Fz$ preserves this bound with dominant nonstationary modulus $1-F+F\rho$. Thus $\tau=-1/\log(1-F+F\rho)$, of order $1/F$ as $F$ falls to zero. At $F=0$ there is no mixing.

All maker fills occur at $9/16$ and all taker fills at $1/2$, so each mode's mean calendar law equals its boundary law. In mixed mode with two lots only immediate trades have occurred during the intervening sixteenth of a second. Their conditional opportunity matrix is $P_{1/2}$. Hence
$$
\pi_{\rm cal}=\pi+\frac{x}{16}\pi(P_{1/2}-I)
=\pi+\frac{x(1-2b)}{32D}(b,-1-b,1).
$$
In particular the calendar mean square exceeds $Q$ by $x(1-2b)(3-b)/(32D)$ for $0<x<1$. With a one-lot ticket both kinds of opportunity use $P_0$, so there is no adjustment. The final shock is paid on the **boundary** holding. [Inventory conventions](#finite-horizon-distribution-inventory-and-convexity)

For example, take mixed with $r=.1$ and $(h,x)=(20/27,1/4),(5/9,1/3),(10/27,2/5)$. Each gives $b=1/4$ and $Q=13/6$ but calendar mean square $13/6+11x/1344$. Across 108 laws the FIFO calculator recorded 8,640 fills in 14,760 branches, each at the stated time. The eight laws with $F=0$ had identity transitions. On the others both position laws and relaxation agreed within $3.38\times10^{-14}$ relatively. All five eigenvalues agreed within $1.34\times10^{-15}$ in absolute value.

#### Expected cash and capacity

Put
$$
A=(1-x)u(g-3p)+xvG-cd,\qquad B=(1-x)ut(1.22)+xvG/2 .
$$
Here $c$ is the cost of one ticket. Use $B=0$ for a one-lot clip. On a normal visit, an extra executed lot requires the low law and a two-lot ordinary order. Its chance of an informed mark is $1/4$. The mark on the starting position averages to zero by reflection of the customer sign. Headroom for the first unit has probability $(1,1,1/2)$ across the absolute states, for the second $(1,1/2,1/2)$. Maker and mixed submit on every feasible side, taker just on the eligible displaced side. Thus conditional mean cash is $A(1,1,1/2)+B(1,1/2,1/2)$. Weighting by $\pi$ gives
$$
\mu_2=(1-\pi_2/2)A+(1+\pi_0)B/2,\qquad
c_*=\frac{\mu_2|_{c=0}}{(1-\pi_2/2)d}.
$$
The slope in $c$ is the negative expected ticket count. Mean cash is positive exactly below $c_*$.

With a unit clip $\mu_1=4A/5$. Subtraction gives
$$
\mu_2-\mu_1=\frac{(D+1)B}{2D}-\frac{b(3-b)A}{5D}.
$$
This separates the extra income from the change in availability of the first lot. For $b>0$ the gain is strictly positive since $D\ge5$, $B\ge1.22Fb$ and $A\le2.97F$. At positive edge $c\,d$ is bounded by a constant times $F$ and the gain is $\Theta(Fb)$. For $b=0$ the policies earn the same. No normal customer takes more than two. On displacement the next worse tick fails the IOC limit. Even if the posted quantity exceeds two, a follow-up requests at most two. Thus all larger clips have identical execution laws here. The physical presets instead allow further lots on reversals up to the full distance between caps.

#### Variance and the frontier for a capped quote

To compute gain $Z$ before the independent move, use the rows below for either sign $e$. The informed column is a submass of the row probability. It includes informed customers missing a taker or an unavailable quote. For a one-lot ticket use $t=0$ and replace the last size by one.

| Event | Probability | Informed mass | Desired dealer lots $k$ | Concession $g_k$ |
|---|---:|---:|---:|---:|
| Normal, single eligible lot | $(1-x)(1-t)$ | $(1-x)(p-t/4)$ | $u$ | $g$ |
| Normal, both eligible | $(1-x)t$ | $(1-x)t/4$ | $2u$ | $g$ |
| Displaced, no opportunity | $x(1-v)$ | 0 | 0 | $G$ |
| Displaced, one lot | $xv/2$ | 0 | 1 | $G$ |
| Displaced, two lots | $xv/2$ | 0 | 2 | $G$ |

With $N=2-\mathbf1_{i=2}$ for passive-capable modes and $N=\mathbf1_{\ell>0}$ for taker, the gain is $Z=g_k\ell-cN-3ej\mathbf1_{\rm informed}$. Use signed $j=i+e\ell$ even when it crosses zero. Each row takes initial weight $\pi_i/2$ for each sign. Set
$$
w=\frac{(0,(2b-1)A-2B,(3b-4)A+(2b-3)B)}{FD},\qquad
a=\frac{(0,2(5-6b),2(15-11b))}{FD}.
$$
These local vectors correct for the dependence of later cash and exposure on the destination. Multiplying the columns by $I-P_F$ gives the conditional mean gain less $\mu$ and $(0,1,4)^\top-Q\mathbf1$ respectively. With $\Delta w=w_{|j|}-w_i$ and similarly for $a$, the two quantities
$$
H=Z-\mu+\Delta w,\qquad L=i^2-Q+\Delta a
$$
have conditional mean zero. Products at distinct times therefore have expectation zero. The corrections sum to bounded endpoint differences. Their contribution to variance divided by elapsed time vanishes by the covariance inequality. A further independent fair move pays $\pm jJ$ at the end, giving **variance per second** $V=E H^2+QJ^2$. The 288 comparisons of mean, variance, boundary RMS and relaxation for clips one through four agreed within $5.25\times10^{-14}$ relatively. [T §11.3] [T §14.1]

Among positive means with positive variance, the highest Sharpe rate minimizes $E H^2/\mu^2+(Q/\mu^2)J^2$. This is a line in squared shock size for each mode. Intersect two lines by dividing the difference of intercepts by the negative difference of slopes. Parallel lines retain their order. At $x=h=.5,r=.1,c=.03$ the switch from mixed to maker occurs at the following values. Though the intersection need not be a feasible squared tick count, the neighbouring integral shocks are feasible.

| Follow-up $y$ | Intersection in $J^2$ | Last mixed winner $J$ | First maker winner $J$ |
|---|---:|---:|---:|
| .65 | 44.082705 | 6 | 7 |
| .70 | 5.298643 | 2 | 3 |
| .75 | 2.016720 | 1 | 2 |

At $J=2,h=.5,r=.1,c=.03$, write $D_{ij}=\mu_i^2V_j-\mu_j^2V_i$. Substitute the five cash rows. For the varying probability $z$ use odds $s=z/(1-z)$. The table gives the coefficient signs from the constant term up after cancelling common factors. Each denominator has strictly positive coefficients.

| $i$ versus $j$ | Fixed input | Variable $z$ | Numerator signs | Tie in $z$ |
|---|---|---|---|---:|
| Maker versus mixed | $x=.5$ | $y$ | $-------++$ | .713153286090 |
| Maker versus taker | $x=.99$ | $y$ | $--------+$ | .751960291721 |
| Taker versus mixed | $y=.1$ | $x$ | $---------+$ | .981072529723 |

Divide by the first power of $s$ with positive coefficient. The expression increases strictly from a negative value and crosses once. Check the means before squaring. For instance maker can lose money at $x=.99$ and small $y$. At the quoted ties both means are positive. The three intersections in $J^2$ and 18 FIFO Sharpe values at each probability tie and offsets of $\pm10^{-6}$ agreed within $1.38\times10^{-14}$ relatively.

#### Terminal shocks on a two-lot position

Apply the [independent-shock expansion](#higher-cumulants-when-a-held-lot-faces-a-large-price-move) to the signed destination $j$. The sum of squared destinations differs from the sum of squared starting positions only at the endpoints. Using the zero conditional means above gives
$$
A_3=[J^2]c_3=3E[HL],\qquad
A_4=[J^4]c_4=3E[L^2]-2(\pi_1+16\pi_2).
$$
For taker $b=1/2,F=x,\pi=(.2,.3,.5)$. Summing over the two possible displaced sizes, either sign and a normal miss gives $A_4=4377/(250x)-2563/100$. At $x=8754/12815$ the leading kurtosis term vanishes.

To get the next term put $K_m(i,l)=E_i[Z^m\mathbf1_{|j|=l}]/m!$, $D_q=\operatorname{diag}(0,1,4)$ and $z=J^2$. In a normal taker visit only $K_0$ and $K_2$ are needed, with diagonal contributions $1-x$ and $9p(1-x)i^2/2$. On displacement add $x(G\ell-c\mathbf1_{\ell>0})^m/(4m!)$ for each side and size. Multiply the destination columns by $\cosh(\theta Jl)$. For the coefficient of $z$ through degree four in $\theta$, the required matrix terms are
$$
K_0,\quad K_1,\quad K_2+zK_0D_q/2,\quad zK_1D_q/2,\quad zK_2D_q/2 .
$$
A pure third or fourth cash power cannot multiply a shock before degree five. For eigenvalue coefficients $r_j$ from the [normalized recurrence](#numerical-verification-and-interpretation), take the linear term in $z$ of $6(r_3-r_1r_2)$ and $24(r_4-r_1r_3-r_2^2/2+r_1^2r_2)$. At this $x$ substitution gives
$$
A_3=63(20c-27G)/500,\qquad
[J^2]c_4=9(13843G^2-20360Gc+7075c^2+203050p)/12500.
$$
At $c=.03$ the second expression is positive, so $T_4=+\Theta(J^{-2})$. Six comparisons using differences at $J=3,1$ agreed within $2\times10^{-15}$ relatively.

For fixed positive $\mu,F$, the simple eigenvalue is analytic near zero in cash tilt and shock argument, even in the latter. At $\theta=-s/J^2$ the destination multiplier is $1+s^2j^2/(2J^2)+O(J^{-4})$. Multiplying its first correction by stationary weights yields
$$
J^2\Lambda(-s/J^2)=-\mu s+Qs^2/2+O(J^{-2})
$$
uniformly for bounded $s$. At the cap, adverse independent moves with no reducing execution can repeat. Convexity brackets the minimum near $s=\mu/Q$ and the nonzero root near $2\mu/Q$. Thus $J^2\iota\to\mu^2/(2Q)$ and $J^2R^*\to2\mu/Q$. Both the derivative zero and nonzero root are simple in this scaled limit. The tests cancel the first correction in $J^{-2}$ using weights $4/3,-1/3$ at $J=256,128$. Divided differences at $1,2,3$ isolate the cumulant coefficients. All 36 comparisons agreed within $2.74\times10^{-8}$ relatively. [Exponents and monitoring](#edge-risk-and-tails)

#### Can a different price recover the sizing advantage?

Compare one visit from flat with the same 500 tick-lots of equity and a two-lot venue limit. Set the independent shock $J=0$. Keep the customer's joint mark. Minimize $E e^{-\gamma Y}$ for $\gamma>0$ per tick-lot. Use $Y$ including any unsold inventory. Put $b_0=e^{-\gamma g}$ and $d_0=e^{-\gamma(g-3)}$. Conditional on an ordinary customer, the risks before tickets for a single lot under either law, two under low and two under high respectively are
$$
a=.75b_0+.25d_0,\quad
L=.75a+.25(.75b_0^2+.25d_0^2),\quad
U=.75b_0+.25d_0^2.
$$
Both lots experience the **same** move. In high, every two-lot acceptance brings the adverse move. A forced order takes only one and contributes $b_0$. With $K=e^{2\gamma c}$, E08 maker and mixed have normal risk $R=KF_0$ and displaced risk $D_i$ given by
$$
F_0=(1-r)[hL+(1-h)a]+rb_0,\qquad D_i=K[1-v+v(e^{-\gamma G}+e^{-2\gamma G})/2].
$$
Normal mean cash is $(1-r)1.22(1+h/4)+rg-2c$ and displaced mean is $1.5vG-2c$. [G8 p. 150] [T §11.1] [T §14.1]

Suppose $L<a<U<1$, $e^\gamma L>a$ and $0<h,r<1$. Give a rival free messages, one ticket per side, a clip chosen by side and public stress **before** observing the information law, and any choice of price or abstention after observing it. A passive order fills at the customer limit or a more generous price in exactly the same sizes. A worse price gets nothing. At the full concession, serving each side beats abstention under either law since $a,L,U,b_0<1$. An immediate execution loses at least 4.07 ticks against the opening mark. Without a move even two passive lots could only earn 3.94. With an informed move each passive lot loses at least 1.03 and each immediate lot loses at least 1.07. A rejected order makes no gain. The choice to cross therefore cannot improve the optimum on a normal book.

The forced term is independent of the clip and ordinary sides are fair even conditional on stress. Minimizing separately on each side gives a normal risk floor
$$
B_*=(1-r)\min\{a,hL+(1-h)U\}+rb_0,\qquad
G_*=B_*-R=(1-r)\min\{h(a-L),(1-h)(U-a)\}-(K-1)F_0 .
$$
Randomization averages conditional risks. For [E06](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#4-policy) the exit test sees six lots at both levels regardless of label. For [E01](../easy/E01-two-tranche-quotes-for-sweeping-demand.md#4-policy), a first tranche of two exhausts headroom. With unit tranches either only the first price fills or reaching both distinct prices costs at least one tick on the first share. The ordinary loss with both reached when possible is therefore at least $e^\gamma L$ or $e^\gamma U$, exceeding $a$ on either label. Its forced loss cannot be below $b_0$. The same floor applies.

Even assigning zero risk on displacement to either rival, E08 wins for
$$
G_*>0,\qquad 0<x<\frac{G_*}{G_*+D_i}.
$$
Indeed $(1-x)R+xD_i<(1-x)B_*<1$, which by convexity gives strictly positive expected cash as well. Impose $c<c_*$ separately for recurring profitability.

From flat with no earlier depletion, [E07](../easy/E07-pausing-the-exposed-side-after-a-sweep.md#4-policy) offers one lot at the same normal price. Its internal position limit is one lot even at the same opening equity. Both rules spend the same number of tickets. The risk of E07 minus that of E08 is
$$
e^{(1+u)\gamma c}\left[u(1-x)(1-r)h(a-L)
+\frac{xv}{2}(e^{-\gamma G}-e^{-2\gamma G})\right].
$$
The first term prices the extra low-law lot and the second the extra displaced lot. The difference is positive for each mode at interior probabilities and $a>L$.

At $(h,r,y,c,\gamma,x)=(.5,.1,.5,.001,.1,.001)$, $G_*=.00883159$ and $(1-x)B_*=.88494747$. The sufficient upper bounds on $x$ are .010605 for maker and .011604 for mixed, rounded. The table uses actual orders, charges and fills from each policy in the same experiment.

| Mode | E08 mean gain | E08 risk | E01 risk | E06 risk | E07 risk |
|---|---:|---:|---:|---:|---:|
| Maker | 1.43104525 | .87694867 | .88617340 | .89046730 | .88599618 |
| Mixed | 1.43171275 | .87687699 | .88602037 | .89039562 | .88594913 |
| Taker | .00289400 | .99975220 | .99982456 | .99975220 | .99982456 |

The checks also use $(.3,.07,.25,.002,.08,.002)$ and $(.8,.15,.8,.003,.12,.003)$. Across 1,140 FIFO histories the normal and displaced cash and the two free clips reproduced their formulas. Separately, enumerate two clips and ten actions per side, in both submission orders. Actions cover abstaining, crossing, seven inside prices and joining behind six outside lots. Weight each pair's eight physical outcomes by each conditional law and stress sign. All 800 ordered alternatives together give free normal minima .88583331, .90806134 and .85362305 at the three inputs.

**Limits of the comparison.** A fixed total submitted size alone does not imply $B_*$. Offer two at full concession in low, then one at full concession and one tick farther out in high. This recovers E08's fills with two extra charges in high. At the first input its maker risk is .87703719, below the bound for a single fixed ticket per side. A dealer allowed to change the single-ticket size by label can copy E08, then skip the unused opposing ticket on displacement, improving risk by $xD_i(1-e^{-\gamma c})$. The pricing comparison covers the planned M02 only if its effective clip is fixed before the label. Check that restriction when implementing it. No claim here requires that restriction on E01, E06 or E07 beyond their own stated rules.

#### How long does the sizing advantage last?

Start flat with the same equity of 500 tick-lots in the [one-second service](environment.md#does-the-next-lot-carry-a-different-mark). Carry the actual inventory and cash between visits. Evaluate $E\exp(-\gamma Y_n)$ on total marked gain through visit $n$, including the last independent price move. Use the published clips and limits. The following entries give the **last consecutive winning horizon from one** against E01, E06 and E07, each in the same mode as E08. All later horizons lose to at least one of the three. Fix $h=y=.5$, $r=.1$ and $x=c=.001$ in the service units.

| Risk aversion $\gamma$ per tick-lot | $J=0$, maker / mixed | $J=1$, maker / mixed | $J=2$, maker / mixed |
|---:|---:|---:|---:|
| .05 | All / all | All / all | 17 / 17 |
| .08 | All / all | 25 / 26 | 3 / 3 |
| .10 | 35 / 36 | 6 / 6 | 1 / 1 |

At $\gamma=.10,J=0$ the extra lot still earns a positive mean. E07's one-lot cap limits the cost of later adverse moves on inventory. It overtakes E08 at visits 36 and 37 respectively. At $J=2$ the first reversal comes from E01, which wins only on visits 2–4. E07 wins from visit 3 onward.

**How to check all horizons.** Whole-tick translations preserve orders on the signed grid with operating credit. The purge releases all tickets before the next decision. Customers cannot reach the outside touch and an IOC by the dealer cannot start E07's outside-sweep timer. Thus signed inventory suffices across visits. Reflecting both signs preserves cash, so combine opposite destinations by absolute position. For each policy form the [marked transition matrix](#from-executions-to-a-law-of-wealth)
$$
M_{ij}=E_i\!\left[e^{-\gamma Z}\mathbf1_{\{|q'|=j\}}\right]\cosh(\gamma jJ)
$$
with $Z$ the actual visit gain before the independent move. Use states $0,1,2$ except for E07's $0,1$. Start with $v_0=\mathbf1$ and iterate $v_{n+1}=Mv_n$. Risk from flat is $v_n(0)$. If $Mv_n\le b v_n$ componentwise then $v_{n+k}\le b^k v_n$ by positivity. Reverse the inequalities for a lower bound. Thus once the winning policy's largest component ratio is below its rival's smallest, the strict order at that horizon persists.

At visit 160 the ratios separate for all 54 pairwise comparisons. Direct calculation through 160 gives the table. Across 11,520 fixed-start transforms the FIFO calculator agreed with a second calculation using rational branch probabilities, integer thousandths of a tick-lot and 40-digit outward rounding to relative error below $2.12\times10^{-13}$. The closest relative risk gap exceeded $.0000796$.

**A region with no reversal.** With $\gamma=.05$ and $J=0$ or $1$, E08 maker and mixed each beat **every fixed mode** of all three neighbours at every positive integer horizon throughout
$$
.48\le h\le.52,\quad .08\le r\le.12,\quad .35\le y\le.65,\quad
.0005\le x\le.0015,\quad .0005\le c\le.0015.
$$
To reproduce the bound, combine the conditional matrices for low ordinary, high ordinary, forced, displaced with follow-up and displaced without. Their weights are $(1-x)(1-r)h,(1-x)(1-r)(1-h),(1-x)r,xy,x(1-y)$. The forced lot is identical under both labels. The result is affine separately in each probability. Only the ticket debit changes with $c$, so each entry is nondecreasing in $c$.

For each E08 mode start $U_0=\mathbf1$ and set $U_{n+1}$ to the componentwise maximum of $MU_n$ over the 16 probability corners with the highest cost. For each rival mode start $L_0=\mathbf1$ and take the corresponding minimum at the lowest cost. Positivity gives upper and lower bounds, respectively. Through visit 16 every $U_n(0)$ is below .937, and $1-U_n(0)/L_n(0)>.000699$ for every pairing. For $J=0,1$ the largest ratios $U_{17}/U_{16}$ are at most .955777 and .958490, and the smallest ratios $L_{17}/L_{16}$ are at least .956633 and .959267. The same induction now applies to each fixed matrix. Risk below one implies positive expected gain by convexity. The test used outward rounding and checked the five-component mixture against 66 direct FIFO matrices within $1.78\times10^{-15}$ relative error, preserving zeros. It assumes the stated parameters and fixed modes throughout.

#### What did capping the second lot save?

In Toxic flow start [E08](../easy/E08-capping-the-marginal-toxic-lot.md#4-policy) flat with .4 committed and operating credit. Compare with always posting the full feasible quantity at the same tick. Keep immediate sizing, admission, lifetime and the two-lot position limit unchanged. Each policy follows its own fills and subsequent opportunities. On the unrestricted dealer’s snapshots, E08 would shorten 200,962 of 286,180 eligible two-lot posts in maker and 225,888 of 241,152 in mixed. Use 24 matched two-hour paths per mode, seeds 838001–838024. The differences are E08 minus unrestricted with [paired deletion standard errors](#comparing-paid-edge-on-matched-paths).

| Mode | Gain in settlement currency, E08 / unrestricted | Gain difference | Time at either bound, E08 / unrestricted | Sharpe difference per √s |
|---|---:|---:|---:|---:|
| Maker | −2.44511 / −4.59981 | +2.15470 ± .04680 | 33.49% / 51.81% | +.04103 ± .01319 |
| Mixed | −1.09207 / −3.48119 | +2.38912 ± .06078 | 44.93% / 58.43% | +.08100 ± .01372 |

Both policies lost money on every history. E08 lost less on each pair. Maker gave up 1.02583 of spread and gained 2.83089 from the difference between mark and midpoint at execution. The simultaneous move on new shares cost .26466 less. The corresponding mixed changes were −1.05443, +3.01682 and +.29926. Earlier fills change which later quotes the dealer can afford to make. A comparison of the simultaneous move alone misses most of the reduction in losses. [T §14.1]

The fraction of passive lots filled by informed trades actually rose. In maker the count fell from 21,403 of 180,408 to 16,591 of 124,169. In mixed it fell from 16,375 of 151,512 to 10,934 of 89,054. Here every informed customer moves the price by the same amount. Divide the debit on new shares by that move and the lot size to recover informed lots. To separate passive and immediate executions in this preset, divide the fee debit per interval by the maker fee per lot. The result is passive lots plus six times immediate lots. At most four lots can fill between successive decisions, so quotient and remainder on division by six identify both counts. This calculation requires these particular tariffs and order limits.

#### Validating the marginal-lot profile

For [E08](../easy/E08-capping-the-marginal-toxic-lot.md#7-profile), start flat on P1 before the first image, with no outstanding orders. The primary fit uses steps of twelve decisions. A second fit draws the first hour and each later hour from two separate empirical distributions. Both use the same 24 two-hour market histories per case (808001–808024), extended for Jump-prone maker below. The primary fit adds 512 independent opening steps from 9280000. The physical simulator carries the full book and all commitments across steps.

After the opening, index each row by position and the signs of basis and dislocation. Keep the five signed balances in maker and mixed. For taker pool one and two lots of the same sign when selecting the row, retaining actual positions for paid cash, funding and residence. Common separates the minute reward from ordinary transitions and pays the actual fee tier, pooling current discounts within each row. Under operating credit the funding payment does not change orders. Every eligible phase supplies a potential payment on the pre-settlement balance. Apply it on the contractual calendar. Each operating row has at least four observations per applicable clock. [Periodic calculation](#from-executions-to-a-law-of-wealth)

**The first Jump-prone maker fit failed twice.** Check the mean gain and four transforms on fresh physical paths through all 24 settlements. With $v$ the isolated spot variance rate used for test units, take $\theta z_0\max(w,\sqrt{v\Delta})\sqrt{T/\Delta}=\pm.075,\pm.15$ at $T=86{,}400$ s. The last column measures the largest absolute discrepancy in simulation standard errors (SE). Returns are fractions of the .4 capital commitment under operating credit.

| Maker check | First seed | Fitted mean ROI | Simulated mean ROI ± SE | Losing days | Largest gap in SE |
|---|---:|---:|---:|---:|---:|
| Jump-prone, original | 42608000 | .76132 | .12105 ± .11503 | 10/24 | 6.344 |
| Jump-prone, fourfold retry | 42608024 | .76132 | .17118 ± .06042 | 37/96 | 10.156 |
| Jump-prone, revised | 43608000 | .26266 | .19230 ± .09930 | 9/24 | .806 |
| Slow block, original | 42608000 | 1.38268 | 1.58791 ± .08360 | 0/24 | 2.935 |

All five statistics missed on each of the first two runs. The mean missed by 5.566 and 9.767 SE. The original fitted one-day loss probability of .07255–.07337 lay below the 95% binomial intervals on both runs. Across all 168 days in the table, the hourly gains and the separate cash channels reconciled to the terminal gain, and holding times summed to 86,400 seconds per day.

**Separating two sources of error.** In the first 24 training histories, express each two-hour cash mean in daily units by multiplying by $12/C$. Total gain was .76756, of which .34344 came from spot revaluation of pre-existing holdings. On 360 additional histories (10087000–10087359) the corresponding quantities were .17733 and −.07932. The residual gain also fell, from .42412 to .25665. The initial sample overstated both contributions. The spot term has mean zero on this isolated continuous market. Its realized values still enter wealth. [Exposure identities](#accuracy-of-a-numerical-profile) · [T §11.3] [T §14.1]

Retain both hours of every added path at 24-second boundaries. At each source balance the first two predictable spot exposure moments, preserving destination counts. At the opening also match the four compensated exposure transforms at $\theta wz_0\sqrt{12}=\pm.075,\pm.15$. These constraints use the holdings immediately before each move. The validation tests use total wealth. With the original 24 histories, balancing alone reduced the daily estimate to .41272. With all 384, the short-step and hourly estimates were .21275 and .17023 before balancing, .26266 and .26180 after. The revised tables use the balanced laws for this case alone.

Of 115,712 short steps, 896 begin at the fresh account. Every operating row has at least 1,510 departures. The minimum effective fraction exceeds .9761. The two hourly rows have effective counts 383.22 and 383.17 out of 384. All standardized residuals are below $3.61\times10^{-11}$. [Deleting whole training paths](#comparing-paid-edge-on-matched-paths) and keeping the separate openings fixed gives .04552 SE on the revised daily mean, down from .17684 on the first balanced sample. At 24, 96 and 384 histories a separate multiplication of transition and cash matrices reproduced the balanced one-hour, one-day and thirty-day means within $1.16\times10^{-11}$ relatively.

**What the new days establish.** At the same four tilts the revised estimate passed on fresh days, with signed errors of −.709 SE for the mean and +.589, +.652, −.759 and −.806 SE for the transforms in increasing tilt order. The nine losing days give a 95% binomial interval of **.1487–.6480**. The narrower **.30865–.31072** interval bounds only the numerical inversion of the fitted law. Even zero losses on Slow block leave a 95% interval up to .1425. These bounds use outward rounding. [Finite distributions](#finite-horizon-distribution-inventory-and-convexity)

**Shorter checks.** Scale the same four tilts to each horizon. For the primary fit use 128 paths from 9380000 at $12\Delta$ and 24 first hours from 838001. Check the alternative hourly fit on 24 separate first hours from 9480000. For the revised Jump-prone maker use seeds starting at 11088000, 11089000 and 11087000 respectively. Its three checks passed within .721, .810 and .686 SE. Rebate venue taker missed the primary one-hour test by 3.253 SE, then passed within 2.449 on 96 fresh hours from 838025. Across all final cases the respective largest passing discrepancies were 1.822, 2.449 and 2.440 SE. Backward conditioning reproduced the targets for 73 comparisons including the retry within $2.49\times10^{-13}$ relative error. All 4,320 path evaluations reconciled cash and holding times.

**Resolution.** Bin cash and price moves at $wz_0/4,w/4$ on the short grid and $wz_0/20,w/20$ on the hourly grid. Two 32-point contours at radii $.55,.77$ divided by $\sqrt{c_2 H_F}$ checked four derivatives within $1.442\times10^{-7}$ relative error. Halving both short-grid widths moved the four rates by at most $(3.49\times10^{-15},.000265,.00171,.00424)$ relatively. On those same transitions the [bin bounds](#accuracy-of-a-numerical-profile) allow at most .082% higher variance and .895% lower positive exponents after ungrouping, relative to the published fit.

Use up to 131,072 Fourier cells on Jump-prone and Slow block for maker at both dates and mixed at one day, 2,048 otherwise. The hourly comparison used at most 83.00% of the [six-SE refinement allowance](#comparing-paid-edge-on-matched-paths). Both fits agree on every mean sign, but the hourly fit reverses five skew signs at one day, six at thirty days and sixteen excess signs at each date. Hourly to short-step SD ratios span .6464–1.2116. Treat disputed signs as unresolved.

**State and risk.** Splitting by whether the dealer still has an order on its private record moves Sharpe by at most .253%, yet changes Common taker relaxation by 10.32%. Separating the taker's one- and two-lot positions moves Sharpe by at most .169% and Slow block relaxation by 13.21%, leaving a single observation in some rows. On the original 24 histories, fitting steps of six and twenty decisions reverses Common taker skew at both resolutions. Maker and mixed skew stay negative.

Measure actual residence in the second hour of each training history. Use the 24 histories observed at every decision for the short regression. At relaxation simulate the fractional horizon from 9580000 after 120 decisions plus the Common reward phase, averaging eligible funding over its orbit. On 24 independent Common second hours, decision curvature is positive by 3.50, 35.59 and 19.70 deletion SE in maker, taker and mixed. On 240 fresh Common paths per mode (69708000–69708239, phase seed 69708900), relaxation curvature is −.76, +4.95 and +2.95 SE from zero respectively.

**Mode choice.** All eight fitted leaders persist on the six- and twenty-decision grids, after the outstanding-order split and on 24 independent histories from 838001. On the latter two-hour paths, only Toxic flow separates the leader from both rivals by three paired SE. On Common the mixed Sharpe rate minus taker's is $.00467\pm.01929$ per square-root second. Against maker it is $-.00136\pm.02448$. The leading fitted mode is uncertain on this market.

**Interventions.** For market index $j$ from zero in table order, use eight matched paths starting at $34080000+10000j$ and three complete windows of at least 48 times the longer decision interval. Refine with 24 paths starting 1,000 seeds later and twice the minimum duration. Of 1,917 settings, 825 are refinements. Use the last two windows with the [funding and paired ratio corrections](#comparing-paid-edge-on-matched-paths). Remove mean-zero spot revaluation only in refined edge estimates on continuous isolated markets. Above the [fee ceiling](environment.md#fee-ceiling-for-the-marginal-lot-taker) on those books, taker remains flat. Report differences in units $g_0=wz_0/\Delta$ with three SE on either side. A sign bracket requires stable endpoint signs across windows and cohorts. A tick change can skip zero.

### What does the sign of the last customer cost?

Use the [scheduled sign market](environment.md#a-signed-trade-at-a-scheduled-visit) and [E09](../easy/E09-pricing-the-surprise-in-a-trade-sign.md#4-policy). Count inventory in lots, prices in ticks and cash in tick-lots $U$. The sign convention here gives $+1$ to a purchase. Work in units of the previous **outside** sign $s$. Put $i=qs$, $d=s\,\operatorname{sgn}D$ and $n=es$, with $n=0$ on silence. Then $d$ is fair and independent of $n$, whose masses at $1,-1,0$ are $3a/4,a/4,1-a$. Given a sweep the price innovation in this orientation is $2n-1$. It averages to zero. [B10 pp. 193–194] [B16 pp. 309–310]

Let $h_N,h_D,t$ be the probabilities of serving the small displacement passively, serving the far displacement passively and taking immediately, before checking the inventory cap. The remaining mass is idle for executions. With the initial tariffs these triples are $(1-x,x,0)$ in maker, $(1-x,0,x)$ in mixed and $(0,0,x)$ in taker.

**From prices to cash.** The initial passive offsets from $S-s$ are $\pm3$. For example with $D=1$ the outside ask is $S-s+4$, so the dealer's sale improves it. The bid joins or trails outside orders. At $D=D_0$ the dealer moves the sale back to one tick above the outside bid if it would cross. This gives offset $D_0-2$. The immediate sale receives $D_0-3$. Reflecting these prices covers negative $D$. Consequently only dealer side $-sd$ can fill. Starting at $i=-d$ it is unavailable. Otherwise the fill indicator $k$ equals $\mathbf1_{n=d}$ for a passive opportunity, one for an immediate opportunity and zero for an idle visit.

Write $B=3,D_0-2,D_0-3$ for these three respective offsets, with fee $f$ for the actual role. Use $kB=kf=0$ on idle outcomes. Taker pays for $N=k$ tickets. Maker and mixed pay for $N=2-|i|$, including tickets that cannot fill. With $j=n$ on a trade and $j=1$ on silence,
$$
i'=(i-kd)j,\qquad
Z=k(B-d-f)+(i-kd)(2n-1)\mathbf1_{n\ne0}-cN .
$$
Closing news adds $(q-ksd)J\xi$ with $\xi$ a fresh fair sign. The gain $Z$ already includes the mark on the new lot. Relative to the opening midpoint the dealer earns $k(B-|D|)$ in execution spread and $k(|D|-d)$ on the midpoint discrepancy. On a passive fill the new share pays $2-d$ to the joint move, leaving $B-2-f$ before tickets. An IOC takes place before this move, so its joint fill charge is zero. All exposure held before the sweep earns mean zero, including on a miss. [Wealth ledger](environment.md#wealth-observability-and-admissibility) · [T §14.1] [C10 pp. 248–250]

#### Holdings and prices across visits

Put $A=a(h_N+h_D)$, $G=t+A/2$, $\eta=1-a/2$ and $b'=\eta(1-t/2)$. Given $i$, the passive fill probability is $A(1/2-i^2/4+i/8)$ and the IOC probability is $t(1-i^2/2)$. Indeed at $i=1$ only $d=1$ can execute, which needs a repeat to fill passively. At $i=-1$ it needs a reversal. Each passive execution subtracts one from $ij$. A filled IOC subtracts $dj$, with $E j=\eta$. Any fill toggles between flat and held. Substituting the three starts gives
$$
E_i i'=-A/2+(b'-A/8)i+Ai^2/4,\qquad
E_i (i')^2=G-Ai/8+(1-3G/2)i^2 .
$$
For $G>0$ solve the two stationary equations for $I_s=E i$ and $F=E i^2$.
$$
I_s=-\frac{2A/3}{2(1-b')+A/4+A^2/(24G)},\qquad
F=2/3-AI_s/(12G),\qquad
\pi=((F-I_s)/2,\ 1-F,\ (F+I_s)/2).
$$
Reflection splits either nonzero **physical** holding equally. Immediately after IOC matching the second moment changes by $t(1-3F/2)$. It stays there for $L/4$ until the sweep. At the other times it is $F$ by stationarity. Thus $F_c=F+t(1-3F/2)/4$ gives the calendar second moment. Only $F$ enters the variance from closing news.

A fresh $D$ is independent at each boundary. Factoring the one-step transition into a map to $(q',s')$ and a new $D$ draw shows that only the six-state matrix can have nonzero eigenvalues. In fact, for a product $AB$ and nonzero eigenvalue, $B$ maps its eigenvector to a nonzero eigenvector of $BA$ and conversely. The six states communicate on the three active presets. A silence permits keeping the current sign, a missed reversal can change it and either inventory direction can be served when feasible. The taker can skip at small $D$. No-trade loops remove periodicity.

The even functions under joint reflection have basis $1,i,i^2$. On the last two coefficients ignoring the constant the matrix is $P_e$ below. On odd functions use $s,si,si^2$. Since $s'=sj$, the first eigenvalue is $\eta$. To get the remaining two columns average $s(i-kd)$ and $sj(i-kd)^2$ over $d,n$ and drop the multiple of $s$. This yields
$$
P_e=\begin{pmatrix}b'-A/8&-A/8\\ A/4&1-3G/2\end{pmatrix},\qquad
P_o=\begin{pmatrix}1-t/2-A/4&-A/4\\ A/8&\eta(1-3t/2)-3A/8\end{pmatrix}.
$$
Use the largest modulus among $\eta$ and these four roots in the [relaxation formula](#finite-horizon-distribution-inventory-and-convexity). As this modulus approaches one, $-\log r_2$ is asymptotic to $1-r_2$ with $r_2$ denoting the modulus. The oriented chain alone would drop the odd modes.

#### Choosing the order type

Set $R_a=a[(1-f_M)h_N+(D_0-4-f_M)h_D]$, $B_T=D_0-3-f_T$ and $b_N=t$ in taker or $2$ otherwise. From the conditional fill probabilities, $E_iN=b_N(1-i^2/2)$. In an immediate trade the conditional mean of $kd$ is $ti/2$. Therefore
$$
g_0=R_a/2+tB_T-cb_N,\quad g_1=R_a/8-t/2,\quad
E_i Z=g_0(1-i^2/2)+g_1 i .
$$
The mean cash per visit, ticket count and traded lots are
$$
m=g_0(1-F/2)+g_1 I_s,\quad \bar N=b_N(1-F/2),\quad
\ell=G(1-F/2)+AI_s/8.
$$
The cost break is $c_*=m|_{c=0}/\bar N$. The one-lot rule ignores accumulated gains on operating credit, so the distance to that break gives the exact mean $m=\bar N(c_*-c)$.

For $v(i)=v_1i+v_2i^2$ solve $(\mathrm{Id}-P_e)(v_1,v_2)^\top=(g_1,-g_0/2)^\top$. This cancels both nonconstant terms in $E_i[Z+v(i')-v(i)]$. The remaining constant is $m$ by averaging. Hence the corrected, centered gains are uncorrelated across visits. The sum of the corrections is bounded and contributes zero to limiting variance per visit by the covariance inequality. Average the following square over $\pi$, the two displacement signs, the four opportunity types and the three outcomes for $n$ above.
$$
V_0=E[(Z-m+v(i')-v(i))^2],\qquad V=V_0+FJ^2 .
$$
The last term follows from independence and centering, since news cannot affect later translated decisions. At positive mean choose the lowest line $V_0/m^2+(F/m^2)J^2$. A crossing divides the difference in intercepts by the opposite difference in slopes. Equal slopes preserve order. The [profile](../easy/E09-pricing-the-surprise-in-a-trade-sign.md#7-profile) shows all three possible leaders.

#### Fees, flow and the second lot

For a common nonnegative fee shift $\delta$ in ticks write $\tilde f_j=f_j+\delta$ and $b_f=\lceil 2.5+\tilde f_M\rceil$. The small order improves its touch exactly for $b_f\le3$. A far IOC qualifies for $\tilde f_T\le D_0-5.5$. If posting instead, the far quote has offset $\max(b_f,D_0-2)$ and improves only through $b_f\le D_0+2$. The other side never improves. Retain the corresponding masses in $h_N,h_D,t$, setting each lost opportunity to zero. Use the new fees, $b_f$ and $\max(b_f,D_0-2)$ for $3$ and $D_0-2$ in the passive cash terms. Continue paying for each submitted passive order even behind the outside touch. If $G=0$ the flat account pays $2c$ in passive modes and zero in taker per visit.

All ties belong to the cheaper cell. Inside a cell the chain is unchanged and the slope of $m$ is $-\ell$. For a right endpoint $b$ and left endpoint $l$, retain exactly the part of $(l,b]$ where $m(b)+(b-\delta)\ell>0$. Test zero separately against $m(0)>0$. Join adjacent positive pieces only if they contain the shared endpoint. Above the last cut no trade is possible. A loss of priority can remove all executions without passing through zero. At a jump or change of slope report the right limit and both cell slopes. The multiplier elasticity there is undefined for $f_T>0$. If $f_T=0$, the multiplier makes no change and its elasticity is zero for $m\ne0$. The additive experiment still changes both fees.

**At the initial cutoff.** On Sign persistence set $f_T=2.5$. A taker earns $79/960$ per visit at zero and nothing at any positive shift. Instead set $c=1/16$ and $f_M=.5$. Maker then earns $.0640625$ at zero. Mixed with both fee changes and this ticket price earns $.11850118$. Both lose money for all positive shifts. Their respective profitable sets, like taker's, consist of the point zero alone.

A change of priority can also restore profit. After the normal quote loses priority, a maker still improving on far books has $A=ax$, $G=A/2$ and $t=0$. Substitution gives
$$
I_s=-2x/(3+x),\quad F=(2+x)/(3+x),\quad
m=\frac{ax[\max(b_f,D_0-2)-2-\tilde f_M]-(4+x)c}{3+x}.
$$
Dropping the normal fills lowers $F$ and makes $I_s$ less negative. This increases the chance of filling on a far visit, even as it increases the number of tickets paid for. For example take $D_0=16,x=.5,a=.75,c=15/16,J=1,f_T=1/16$. At $f_M=.5$ the mean jumps from $-.046875$ to a right limit of $3/112$, and profit holds on $(0,.25)$. Starting at $f_M=0$ instead gives $[0,.25)\cup(.5,.75)$. At $c=1/16$ with that same zero maker fee there are five intervals. Once the far order moves beyond its passive backstop, each increase in $b_f$ raises its execution concession by a tick until it too loses priority. In 141 FIFO tests on and around these boundaries and the mixed-mode switch, the largest relative discrepancy at nonzero means was below $2.94\times10^{-13}$. At 22 exact zeros the absolute error was below $10^{-13}$ tick-lots. The interval test uses exact rational cash.

**How many separate profitable ranges can occur?** A taker has at most one. For maker and mixed, set $r_f=D_0-4.5-f_M$. Both the normal priority cutoff and the IOC cutoff precede $r_f$. Through $r_f$ there are at most three pieces with a nonincreasing mean on each, counting a possible singleton at zero. Above $r_f$ the far quote can improve on four further cells, each one tick wide. On each, its concession $b_f-2-\tilde f_M$ decreases from just below $3/2$ to $1/2$. Thus if $c\ge 3ax/[2(4+x)]$ none of these four cells pays.

Below this cost threshold the earlier cells with normal and far passive service satisfy $4m\ge a(.5+3x)-5c>0$. While mixed still takes, $x(D_0-3-\tilde f_T)\ge 2.5x>2c$, $I_s\le0$ and passive income is nonnegative. Thus only the final far-only piece before $r_f$ can lose money. There is at most one profitable prefix, followed by at most four further ranges. The five-range example above attains the bound in maker and mixed. A separate enumeration at 572 shifts over 13 cases built each cash reward from execution principal and terminal holdings and solved the three position balances with rational arithmetic. It reproduced every interval membership and both the mean and the fee slope on each tested cell.

In maker $I_s=-1/2,F=3/4$ for $a>0$. Thus $4m=a[1-f_M+x(D_0-5)]-5c$. With no flow maker can only pay. In taker $m=2x(B_T-c)/3$. In mixed the immediate and ticket terms alone at each start give $x[B_T(1-i^2/2)-i/2]-c(2-i^2)$. At the three presets its minimum over starts and presets is positive. The passive contribution is nonnegative for all $a$. This proves the full flow ranges including $a=0$ where the old sign is fixed. Estimate $\partial_a m$ by symmetric differences at $.0001$ and $.00005$. The change in the estimate is second order on a smooth cell by expanding the displayed rational function.

News changes no admission, so $m$ is constant in $J$. For a physical innovation multiplier $y$ keep the quoted law, opening shift and all matching inputs fixed. Draw the two neighbouring nonnegative integers with mean $y$ independently at each sweep. The carried exposure still has zero expected innovation. On a passive fill the incremental cost is $(y-1)(2-d)$. Thus $m(y)=m(1)+(y-1)m_{\rm fill}$ where $m_{\rm fill}$ is the signed joint fill channel at one. Its magnitude lies between one and three times the passive lot count. There is a unique break $1-m/m_{\rm fill}$ when the channel is negative. Across 364 fee, 45 impact, 45 news and 81 arrival calculations the FIFO means agreed with the formulas to relative error below $6.55\times10^{-13}$ for nonzero targets, with exact zeros preserved.

**Two lots on one ticket.** The cap remains one in each direction. Only an inward IOC from a bound can execute two lots. On far visits the new size is $1+di$ and inventory after execution in the original orientation is $-d$, including a blocked order. Mean sale or purchase gain before tickets is now $B_T-i$. In taker the first displacement puts the dealer at a bound permanently, with either physical sign equally likely and independent of the last customer. Thus $m_2=x(B_T-c/2)$ and $m_2-m=x(2B_T+c)/6$.

For mixed set $A=a(1-x)$ and denote the new stationary moments by $I_2,F_2$. Passive executions per visit average $K=A(1/2-F_2/4+I_2/8)$. Each subtracts one from the new orientation and toggles the held state. An IOC always leaves a held lot with mean orientation zero averaging over $d$. Consequently
$$
I_2=(1-x)\eta I_2-K,\qquad
0=x(1-F_2)+A/2-3AF_2/4-AI_2/8 .
$$
With $H=8x^2+11Ax+4A^2$, solve to obtain
$$
F_2=(8x^2+9Ax+3A^2)/H,\quad I_2=-2A(x+A)/H,\quad
m_2=(1-f_M)K+x(B_T-I_2)-c(2-F_2).
$$
**Sign of the mixed increment.** Write $\sigma_j=-I_j$ with $I_1=I_s$, $\delta_F=F_2-F$ and $F_1=F$. The sign balances give $\sigma_j=A(2-F_j)/(4d_j)$ with $d_2=5A/8+x$ and $d_1=5A/8+x(1/2+a/4)$. Subtracting the second-moment equations and inserting the difference of sign balances gives
$
(x+3A/4+A^2/(32d_2))\delta_F
=xF/2-A\sigma_1(d_2-d_1)/(8d_2)\ge 2xF/5.
$
This uses $\sigma_1\le F$, $A/d_2\le8/5$ and $d_2-d_1\le x/2$. Thus $\sigma_1\ge\sigma_2$ and $A\delta_F/4\le xF/6$. At most $A\delta_F/4$ passive lots are lost. The added immediate income is $x(B_T F/2-\sigma_1/2+\sigma_2)$ and the ticket saving is $c\delta_F$. Therefore
$
m_2-m\ge xF[(B_T-1)/2-(1-f_M)/6]>0
$
for $x>0$, $B_T\ge 5/2$ and $0\le f_M\le1/2$ in this price cell. With $a>0$ fixed and bounded costs, $\delta_F=O(x)$, so the increment is $\Theta(x)$.

The mixed lower bound held in 57 exact rational checks, with FIFO increments agreeing within $3.78\times10^{-15}$ relatively. The mixed increments in preset order are .099706, 1.723110 and .481096 tick-lots per visit. In Costly tickets the two-lot Sharpe nevertheless falls from .11233 to .10679 in mixed and .13321 to .11810 in taker. Maker is unchanged. Further increases cannot get through admission. Across seven settings, three modes and three clips the 63 FIFO means agreed within $8.79\times10^{-15}$ relatively.

#### Attending a fraction of the visits

Keep the renewal and effect clocks fixed. Put $\Delta/L=p/q$ in lowest terms with the timer starting at zero. In $p$ visits the $q$ timer phases are the residues of $kp$ modulo $q$, each occurring once. At most the last timer in the first quarter of each visit can send. There are $\lfloor q/4\rfloor+1$ timers in these closed intervals. If the spacing is at most a quarter every visit qualifies. Otherwise each such timer marks a different visit. The attendance fraction is
$$
f=\min(1,(\lfloor q/4\rfloor+1)/p).
$$
Use the exact configured clock units. For example $\Delta=120/7$ seconds would give $f=1$, while $17.142857$ seconds gives $f=15000001/17142857$.

On a skip, $E_i Z=0$, $E_i i'=\eta i$ and the held status is unchanged. For an attended visit use the earlier $E_i Z$ and moment recursions unchanged, since the book remains fixed through the cutoff. Starting flat in taker, $E i=0$ always. Across attended visits the held law converges to $F=2/3$ independently of the skips. Its edge is exactly $fmU/L$. For mixed each attended conditional mean is positive by the flow bound. For maker even the least favourable start need not pay. But $E i\le0$ is preserved, since $-A/2+AF/4\le0$ and $b'-A/8\ge0$. In the three maker cases $v_1$ equals .270759, .788021 and 1.609296. On skips $E[\Delta v]=-v_1(1-\eta)E i\ge0$. Summing corrected increments therefore gives maker at least $fmU/L$. These signs cover arbitrarily long rational intervals on the idealized clock.

To compute the mean exactly for any schedule, compose the affine recursions for $(E i,E i^2)$ in chronological order and sum conditional cash over their periodic law. Uniformly in starting inventory the expected gain over a run of $k$ consecutive attended visits differs from $km$ by at most $\max v-\min v$, since only the endpoints survive. For $p/q\to1$ with $p\ne q$, the residue sequence advances by $p-q$ modulo $q$. It makes at most $|p-q|+1$ monotone runs between wraps, each with at most one contiguous qualifying stretch. Adjacent eligible timers then fall in consecutive visits since their phase difference is $(p-q)/q$. Thus the error per visit vanishes and $f\to1/4$ from either side. At equality $f=1$. No derivative exists there.

The test covered 180 periodic schedules across modes and markets. Of these, 144 also had direct forward moment checks within $8.00\times10^{-14}$ relatively. Testing the actual decision clock on 17,496 timer inputs included 1,296 instructions effective at the cutoff. A separate 2,592 settlements with original report dates reconciled cash, exposure, mark changes and expiry against the translated state.

#### Risk of the signed inventory

At a held position with no execution, silence and either news sign can recur, with cash $\pm J-c$ in passive modes or $\pm J$ in taker. At the illustrative inputs $J>c$. Entry has positive probability, and there are no unbounded per-visit payments. This proves both linear support orders. The negative cycle also forces growth at large negative tilt, since its weight times the exponential of its loss is a lower bound on the spectral radius. By the [strict-loss and drawdown results](#edge-risk-and-tails) the interior minimizing tilt and nonzero adjustment root give the reported exponents. An excursion within one visit is bounded by the sum of two charges, the largest absolute execution concession plus fee, three ticks of innovation and $J$ of news. Extending monitoring can thus shift either end of a drop by only a fixed amount, preserving the logarithmic rate.

Write $\theta$ here in inverse tick-lots. Near $c_*$ the log Perron root is $m\theta+V\theta^2/2+O(\theta^3)$ uniformly by analyticity of the finite irreducible kernel. Since $V\ge FJ^2>0$, substitution of $\theta=ms$ and division by $m^2$ gives a quadratic limit with simple derivative zero and simple nonzero root. Thus as $m\downarrow0$, $2LV\iota/m^2\to1$ and $UVR^*/(2m)\to1$. The actual exponents use the full transform. Numerically set $m=\sqrt{V(c_*)}/(80\cdot2^j)$ for $j=0,\ldots,4$ by lowering $c$. For either scaled ratio eliminate four successive Taylor terms by applying $(2^k r_{j+1}-r_j)/(2^k-1)$ at stage $k=1,\ldots,4$. The 18 extrapolated limits agreed within $1.93\times10^{-8}$.

A direct check uses $m=\sqrt{V(c_*)}/2^j$ for $j=24,25,26$. For the three oriented positions form $D(\theta,l)=\det(e^l\mathrm{Id}-M(\theta))$ from FIFO cash, replacing the ticket debit at each new cost. Solve $D(\theta,0)=0$ for the negative nonzero root and $D=D_\theta=0$ for the negative minimum, checking a positive right eigenvector in each case. At 60 and 75 decimal digits the 54 scaled ratios differed from one by less than $4.38\times10^{-8}$ without extrapolation. The two precisions agreed within $1.66\times10^{-44}$ in absolute value.

For each finite return use the initial **positive** displacement and sign, even though subsequent displacements are fair. Invert the fixed-start characteristic matrix product on its cash lattice. Averaging the complex exponentials over $b$ equally spaced angles leaves one if the difference in lattice indices is divisible by $b$, zero otherwise by the geometric sum. This places each mass in its residue class. Use full support or the [finite-transform bounds](#accuracy-of-a-numerical-profile) on mass outside the chosen interval. For rare strict losses tilt the endpoint toward the last negative lattice point and undo the exponential factor on the negative side only. The 18 inversions used at most 2,097,152 cells. The outside-mass bound was below $4.85\times10^{-16}$ in the original law and $9.36\times10^{-16}$ in the 14 tilted inversions. Negative numerical mass removed was below $1.79\times10^{-12}$. These diagnostics leave the relative rounding error on rare probabilities unbounded.

At fixed positive edge, expansion of the log transform at $iu/\sqrt{nV}$ after centering gives $-u^2/2+O(n^{-1/2})$. The bounded analytic endpoint factor contributes only $O(n^{-1/2})$. The normal limit and bounded second moments give the quantile and integrated lower-tail orders, with median displacement $o(\sqrt n)$ in tick-lots. Finite skew and excess use the actual derivatives at each horizon. For long-run higher cumulants away from zeros, holding the dimensionless law fixed makes the log-root derivatives constant per visit. The standardized time scales each retain one factor of $L$.

At stationarity reflect every sign, holding and displacement. Cash stays unchanged and the price increment changes sign. Hence $\beta_h=0$ and $\Gamma_h=2\operatorname{Cov}(Y_h,(\Delta S_h)^2)/\operatorname{Var}((\Delta S_h)^2)$ whenever the design has full rank. For taker the trading side and inventory depend only on the displacement path and starting position, independent of customer and news signs. Condition on the latter signs and reflect only displacements and inventory. This cancels the signed terms in expected cash, leaving the same average unsigned concessions and tickets for every price path. Thus $\Gamma_h=0$ as well. For a fractional final visit include tickets on submission, immediate fills from $L/4$, and all remaining changes from $L/2$. Use the stationary law at the starting decision. Scaling cash by $U$ and price by a tick gives the stated curvature units.

An independent six-state calculation priced the actual buy and sell limits and their fills. Across 648 kernels it recovered position masses, gap, mean and variance to relative error below $8.69\times10^{-14}$ away from zero. It also reproduced the four cumulants within $1.5\times10^{-12}$ and curvature within $1.38\times10^{-12}$ for nonzero outputs. The checks included 1,944 traces at opening marks 100, −7 and 12,345.

For a separate finite-horizon check, fold to $i=qs$ and assign each branch of gain $y$ and probability $p$ the coefficients $p y^j/j!$ through $j=4$. Keep the opening $d=+1$ in the first matrix and average the independent displacement draws in the remaining matrix. Multiply the first by the $(n-1)$st power of the second, truncating after degree four at each product. Sum the flat row and take the log series as in the [cumulant recurrence](#numerical-verification-and-interpretation). At 58 decimal digits, all 108 cumulants over the nine active cases and $n=8,1440,43200$ visits matched the calculator within $2.982\times10^{-10}$ relative error.

#### When does the previous sign change the best price?

For the [E09 comparison](../easy/E09-pricing-the-surprise-in-a-trade-sign.md#11-neighbours-and-when-to-choose-it) price a single scheduled visit from flat with capital 20 and one-lot cap, $a=1,J=0,D_0=8,c=1/256,f_M=1/32,f_T=1/16$. Draw $s$ fairly and $D$ independently with far probability $x$. Compare $E\exp(-\gamma Y)$ with $\gamma>0$ per tick-lot. Include both message payments and the terminal holding at the common mark. The dealer decides once, before receiving any new information. [G8 p. 150] [T §11.1] [T §14.1]

**Information.** Give competitors the current mark $S$, outside midpoint $M$, both six-lot touches, any independent public flags and their forecast variables. For the ordered tape, use a pre-entry interval with two regular trades before the scheduled experiment starts. Set the initial sign to $s$, take signs $-s,s$ and offsets $s,-s$, respectively. Against fresh outside touches and starting from 100 the marks are $100-3s$ then 100. The last price is 100. At entry the signed interval volume is zero, gross volume two, and the boundary marks coincide. Use identical dates on both histories. There is no drift or forced flow. The next sweep cannot exhaust a six-lot touch, even after an IOC. The outside-only executable exit before the next refresh thus has zero incremental response to the completed volume. In the ambiguous book $M=S$ the prior over $s$ stays fair given only these boundary marks, final trade price, signed and gross volume, current book, independent flags and forecast outputs. Even the unordered pair of previous prices would disclose the sign, since the first price is $100-3s$. Individual sides, intermediate marks, earlier quotes and other print prices are excluded from the rival's decision inputs. Conditional on a hit of either side, the pooled ordinary mark charge is $3/4+3/4=1.5$. A controller retaining the last individual side as a separate pricing input can distinguish these paths.

**Executable alternatives.** At either outside touch six lots precede a new post. A one-tick improvement gives the best price that can fill. A deeper quote misses and a more generous one improves no fill probability. Only a single lot per side is admissible from flat. An IOC executes at the touch. On ordinary books it loses after fees even at the most favourable mark, and pairing it with an opposite post earns at most two ticks before paying three in spread. On the far book the wrong direction always loses. A two-sided round trip involving an immediate trade loses at least one tick before fees. Adding an opposing post to the profitable immediate direction would replace a gain by such a loss if it filled. A self-match rejection or redundant message cannot improve these alternatives. Thus it suffices to compare abstention, an improving post on either or both sides and the favourable IOC. Randomization averages risks. [T §2.5]

Put $p=3/4$, $q_r=1/4$, $t_c=e^{\gamma c}$, $z=e^{-\gamma(1-f_M)}$ and $d_c=e^{\gamma(1+f_M)}$. There are two equally probable ordinary cases.

* At $M=S$ the two improving posts receive $+1-f_M$ on a repeat and $-1-f_M$ on a reversal. Put $h=pz+q_r d_c$. One post gives $t_c(1+h)/2\ge t_c\sqrt h$, which is at least $\min(1,t_c^2h)$. Thus the minimum is $H=\min(1,t_c^2h)$. E09 sees the previous sign and improves only on the repeat side.
* At $M=S-2s$ the book reveals $s$. Only the reversal side can pay. Its risk is $t_c(p+q_r z)$, assumed below one. E09 improves that same side, paying also for an unreachable opposite order.

Consequently the competing normal minimum is $N_*=[H+t_c(p+q_r z)]/2$. E09 maker and mixed have risk $R_N=t_c^2(1+z)/2$. On the far books the last sign is revealed. The probability $P$ of an improving fill takes values $p,q_r$ equally often. Taking earns three ticks when that customer comes and seven otherwise, before fees. Define
$$
I(P)=P e^{-\gamma(3-f_T)}+(1-P)e^{-\gamma(7-f_T)},\qquad
D_*=E_P\min\{1,\ t_c(1-P+P e^{-\gamma(8-f_M)}),\ t_c I(P)\}.
$$
The best improving post earns eight ticks before fees. E09's backed-off maker price gives up four of them, whereas mixed takes and pays a second ticket. Hence
$$
D_M=t_c^2(1+e^{-\gamma(4-f_M)})/2,\qquad D_X=t_c^2E_P I(P).
$$
For $G_*=N_*-R_N>0$, subtracting the two unconditional risks gives strict preference for E09 mode $j$ precisely for
$$
x<x_j^*=\frac{G_*}{G_*+D_j-D_*}.
$$
At equality the best competitor ties. The competitor can always abstain, so strict preference implies positive expected gain by convexity. Check recurring profitability separately with $m>0$.

These are risk minima over the stated information and action sets. A neighbour need not attain them. At $x=.05$ the following figures use the shared FIFO matcher. A separate calculation using cash principal and the final inventory reconciled 5,088 visits, including both ticket orders, duplicate sides and invalid sizes. Checks at all six ties and $10^{-6}$ to either side gave the predicted rankings with maximum relative risk error below $5.34\times10^{-15}$.

| $\gamma$ | $x_M^*$ | $x_X^*$ | E09 maker | E09 mixed | Competitor minimum | With ordered signs |
|---|---:|---:|---:|---:|---:|---:|
| .1 | .048644 | .217346 | .948694 | .938005 | .948321 | .935238 |
| .2 | .072399 | .422011 | .904050 | .887857 | .912807 | .885241 |
| .3 | .101947 | .789906 | .864828 | .845659 | .887696 | .844087 |

**How little information can overturn the ranking?** Allow the competitor to observe a copy of the previous sign in the ambiguous case, independently reversed with probability $\epsilon\le1/2$. Posting on the reported repeat side now costs
$$
A+B\epsilon=t_c[1-p(1-z)]+t_c\epsilon[p(1-z)+q_r(d_c-1)].
$$
The opposite post alone fares no better by symmetry. Posting both or skipping costs $H$ at best. Thus replace $H$ by $\min(H,A+B\epsilon)$ in $N_*$. At $\gamma=.2$ the minimum stops increasing at $\epsilon=.306221$. E09 maker wins only above .208948 and mixed above .029059, rounded, at $x=.05$. A competitor who knows the actual last sign can save one ticket and improve both results. Enumerating the full mixed menu for each report at 154 settings including ties agreed within $3.34\times10^{-16}$ relatively.

### When does one tick of price priority pay?

Use the [one-second FIFO service](environment.md#price-priority-against-an-occupied-best) with $\zeta=0$ and the [one-tick rule](../easy/E10-improving-one-tick-against-a-same-side-backstop.md#4-policy). Count price in ticks, quantity in lots and cash in tick-lots. On a seven-lot ordinary side the dealer can lead at 98 or 102. On the four-lot side the withdrawal test leaves nothing. On displacement E10's protected immediate prices are 98 and 102. In maker, backing off from these prices leaves 97 and 103. A one-lot follow-up reaches them. The other side fails the oracle test. [H11 pp. 248–250] [arXiv:1106.5040 pp. 3–6] [T §14.1]

Assume $h,x,y\in(0,1)$, integer $J\ge0$ and $c\ge0$. Write $g=63/32$, $U=31/16$ and $r=(1-x)(1-h)$. The one-lot results use

| Mode | Ordinary fill probability $b$ from flat | Displaced fill probability $d$ from flat | Displaced gain $G$ per fill before message |
|---|---:|---:|---:|
| Maker | $(1-x)h$ | $xy$ | $95/32$ |
| Mixed | $(1-x)h$ | $x$ | $U$ |
| Taker | $0$ | $x$ | $U$ |

Let $F=b+d$, $a=b(g-2c)+dG-xc$. By reflection, both signs have the same joint law of cash and absolute destination. The flat-to-held probability is $F$, the return probability $F/2$. The dealer can serve both directions from flat, one from held. The three-tick move on an unprotected side averages to zero on a carried lot by sign symmetry. Conditional mean gains are $(a,a/2)$ and stationary weights $(1,2)/3$, so $\mu=2a/3$. The edge is positive precisely when $c<(bg+dG)/(2b+x)$.

The signed transition matrix has a holding contrast with eigenvalue $1-F/2$ and a flat versus held contrast with eigenvalue $1-3F/2$. Indeed only a return to flat changes a held sign, and the probability of being held one step later is $F+(1-3F/2)\mathbf1_{\rm held}$. For $0<F\le1$ the larger subunit modulus is $1-F/2$. The relaxation time is $-1/\log(1-F/2)$ seconds. A new immediate or passive opportunity with fair side separately preserves the uniform signed-position law. Consequently the timing difference between an IOC and a passive fill does not change stationary residence. RMS is $\sqrt{2/3}$ lots.

Let $Y$ denote gain including the independent last move. To check the second moment on an ordinary visit in maker or mixed, let $D,O$ be the strong indicators on the requested and opposite sides. From flat the gain before terminal noise is $D(g-c)-Oc$. When a lot is held, a customer that can flatten the position gives $D(g-c)+3(1-D)$, and the other gives $-Oc-3(1-D)$. The negative three and the message on the opposite side can coincide. Taker pays no ordinary messages and has only the carried mark. Displaced tickets cost $c$ even if a passive order misses. The new signed position has stationary second moment $2/3$. Squaring and averaging gives

$$
E[Y^2]=\frac23\big[b\{g^2-(2+h)c(g-c)+3(1-h)c\}+dG(G-2c)+xc^2+9r+J^2\big].
$$

For the transition matrix $P$ of flat and held, $u=(2,-1)a/(9F)$ solves $(I-P)u=(a,a/2)-\mu$ with zero stationary mean. The gain $Y$ times the indicator of a flat destination has expectation $-b(1-h)c-(x-d)c$ from flat, and $[b(g-c)+d(G-c)]/2$ from held. Their stationary average is $(a+bhc)/3$. The centered increment $Y-\mu+u_{\rm next}-u_{\rm old}$ has zero conditional mean and its sum differs from centered wealth only by a bounded endpoint term. Expanding its stationary square cancels the old-state terms by the displayed equation for $u$ and gives

$$
V=E[Y^2]-\mu^2+2E[Y u_{\rm next}]
=E[Y^2]+\frac{2abhc}{9F}+\frac{a^2(2-12F)}{27F}.
$$

Compare each pair using $\mu_i\sqrt{V_j}\ge\mu_j\sqrt{V_i}$ on the positive-variance region. Restrict to positive-edge choices when requiring a profitable deployment. For $h=x=1/2,y=3/4,J=1$, the mixed, maker and taker break-even message costs are $187/128,411/256,31/16$. Within each pair's positive region put $c=c_0z/(1+z)$ for the smaller break-even $c_0$. The ascending coefficients of $(1+z)^4(\mu_i^2V_j-\mu_j^2V_i)$ have signs $+----$ for mixed versus maker, $++---$ for mixed versus taker and $++---$ for maker versus taker. After division by the highest positive term's power of $z$, each falls strictly from positive to negative on $z>0$. The crossings in $c$ are $.27773809708,.89110645594,1.06845227572$ respectively. Thus mixed leads up to the first, maker from the first to the third and taker from there to its break-even. Adjacent leaders tie at switches. No mode has positive edge beyond the last break-even.

| Message cost | Maker Sharpe | Mixed Sharpe | Taker Sharpe |
|---|---:|---:|---:|
| 1/256 | .522715 | .532855 | .363963 |
| 1/2 | .377940 | .368695 | .291482 |
| 5/4 | .124932 | .082539 | .151464 |

#### What can execute on a bigger ticket?

A second lot can execute only on a displaced IOC reversing a held position. Put $s=0$ in maker and $s=x/2$ in the other modes at clip two or above. A third lot always violates the cap. From flat the entry probability stays $F$. From held the exit probability falls to $F/2-s$ and mean gain rises to $a/2+sU$. Thus the held probability satisfies $P_{i+1}=F+(1-D)P_i$ with $D=3F/2-s$. Starting flat, $P_i=F[1-(1-D)^i]/D$. For taker at two lots the initial flat state is transient.

Substitute this probability into $a+(sU-a/2)P_i$. The operating gain, increment over a single lot and mean gain through $N$ visits are
$$
\mu_2=a+(sU-a/2)F/D,\qquad
\mu_2-\mu=Fs[U-a/(3F)]/D,\qquad
E Y_N=N\mu_2+(a-\mu_2)[1-(1-D)^N]/D .
$$
The increment is zero in maker and positive in both immediate modes since $a\le F\max(g,U)<3FU$ there. At positive edge the bracket is bounded above and below by positive constants and $F\le D\le3F/2$, giving order $x$. On the first visit $P_0=0$, so increasing the clip cannot help. The calculator checked 135 finite means for clips one through three at 1, 2, 63, 86,400 and 2,592,000 visits. Relative errors were below $4.29\times10^{-10}$.

**Replacing a visit by a cancellation.** With probability $\zeta<1$ both old depths are four and E10 sits out, receiving only the terminal shock on any carried position. The stationary weights and $u$ stay fixed because $I-P$ and the centered conditional gain both scale by $1-\zeta$. On a one-lot ticket, conditioning the corrected gain on this draw gives
$$
\mu_\zeta=(1-\zeta)\mu,\qquad V_\zeta=(1-\zeta)(V+\zeta\mu^2)+2\zeta J^2/3 .
$$
The term $\zeta(1-\zeta)\mu^2$ is the variance between conditional means. Replace $F$ by $(1-\zeta)F$ in relaxation. Both clip means scale by $1-\zeta$.

For each mode the FIFO checks used the displayed slice at costs $1/256,.25,.28,.5,.89,.9,1,1.06,1.07,1.25,1.6,2$ and six further combinations of $(h,x,y,c,J)$. With $\zeta=0,.01,.30,.85$ the largest absolute discrepancy for base mean, variance rate, two-lot mean or two-lot flat probability was below $7.2\times10^{-15}$, relative discrepancy below $5.5\times10^{-14}$ at nonzeros. The stationary check retains the transient flat state in the balance equations.

**Does waiting longer protect the capital buffer?** Put $\epsilon=1-\zeta$. At $J=0$ deleting cancellation visits leaves the same sequence of gains on a slower clock. If $M(\theta)$ is the tilted matrix with no cancellations, the new one is $(1-\epsilon)I+\epsilon M(\theta)$. Its positive eigenvector has eigenvalue $1-\epsilon+\epsilon e^{\Lambda(\theta)}$. At positive edge, with regular loss and buffer roots, this gives
$$
R_\zeta^*=R^*,\qquad \iota_\zeta=-\log[1-\epsilon(1-e^{-\iota})].
$$
At $h=x=.5,y=.75,c=1/256$ the maker's buffer exponent stays at .461911 per tick-lot as $\zeta$ rises from zero to .875. The terminal loss rate falls from .137134 to .016148 per second. All three modes at three input sets and four cancellation probabilities reproduced both identities within $5.60\times10^{-13}$ relatively.

With fixed $J>0$ the held lot keeps moving during a cancellation. In flat and held order, use $\theta=-s\epsilon$ and write $P=M(0)$. The tilted matrix is now
$$
I+\epsilon(P-I)+\epsilon^2[-sM'(0)+\operatorname{diag}(0,s^2J^2/2)]+O(\epsilon^3).
$$
Subtract $I$ and divide by $\epsilon$. The zero eigenvalue of $P-I$ is simple. Its first correction is the stationary mean of the row sums in brackets, $-s\mu+s^2J^2/3$, using the no-cancellation mean $\mu$. Thus $\Lambda_\zeta(-s\epsilon)/\epsilon^2$ tends to this quadratic. The expansion is analytic locally at bounded $s$ by the simple root. Minimization and the nonzero crossing give $\iota_\zeta\sim3\epsilon^2\mu^2/(4J^2)$ and $R_\zeta^*\sim3\epsilon\mu/J^2$. The same reduction in trading opportunities now lowers both exponents. [Loss and buffer definitions](#edge-risk-and-tails)

**Precision near zero.** On this two-state calculation let $b,c$ be off-diagonal tilted entries and $f,h$ the row sums less one. Accumulate the latter as sums of $p\,\operatorname{expm1}(\theta Y)$ over outcomes of mass $p$. Subtracting the identity gives diagonal entries $f-b,h-c$, trace $t=f+h-b-c$ and determinant $d=fh-fc-hb$. When $t<0$ take the larger eigenvalue as $2d/(t-\sqrt{(f-b-h+c)^2+4bc})$, then apply $\operatorname{log1p}$. This avoids subtracting two numbers close to one.

Use $(h,x,y,c)=(.5,.5,.75,1/256),(.75,.125,.5,1/16),(.25,.625,.375,1/8)$ in the service notation. For $J=1,2,3$ and $\epsilon=2^{-7},\ldots,2^{-14}$ compare against 70-digit direct roots. In the finest four steps taking the log of the full scaled eigenvalue missed $10^{-6}$ relative accuracy on 19 loss rates and three buffer roots. The shifted calculation above with the same FIFO gains and root search agreed within $1.18\times10^{-11}$ on all 216 pairs. For each scaled limit combine successive coarse and fine estimates as $(2^k\,\mathrm{fine}-\mathrm{coarse})/(2^k-1)$ for $k=1,2,3$, canceling the first three powers of $\epsilon$. The coarsest four steps still erred by $2.80\times10^{-6}$ on the first maker buffer limit. The finest four gave all 54 limits within $6.23\times10^{-11}$. This precision test concerns the auxiliary service. The eight published profiles use the physical markets.

#### Is four lots the right withdrawal assumption?

On the [one-second service](environment.md#price-priority-against-an-occupied-best) keep the clip and position limit at one lot. The default $r_b=4$ accepts seven displayed lots and declines four, as do 5 and 6. Values 0 through 3 also accept the four-lot levels. A threshold of seven or more prevents every order. The comparison depends on what caused the thin book.

Let $a$ and $F$ denote expected gain and fill probability from flat **including** the cancellation visits. For the default rule multiply the [ordinary and displaced calculation](#when-does-one-tick-of-price-priority-pay) by $1-\zeta$. Reducing $r_b$ to zero lets maker and mixed earn $A=63/32-2c$ on cancellation visits. Both sides now quote, the restored inside price takes the first of the five customer lots and the mark stays fixed. An additional ordinary fill instead faces a three-tick adverse move. An extra ticket also costs $c$ if only the other side is requested. Summing the two symmetric ticket charges gives
$$
\Delta F=\zeta+(1-\zeta)(1-x)(1-h),\qquad
\Delta a=\zeta A-(1-\zeta)(1-x)(1-h)(3-A).
$$
Taker is unchanged for $0\le r_b\le6$ because its only crossing is on displacement, against seven lots.

For either rule, the existing holding has zero expected revaluation by reflection. From a bound only the inward side can trade, giving gain $a/2$ in expectation and return probability $F/2$. At $F>0$ the operating gain is $2a/3$. With $F=0$ the flat account earns $a$ per visit, which can be negative. For example, at $h=y=0,x=.5,\zeta=1/8,c=1/16$ the default maker pays for unfilled displaced orders and earns $-7/256$.

For $F>0$, iterate $P_{n+1}=F+(1-3F/2)P_n$ for the probability of holding a lot from $P_0=0$. Summing $a(1-P_n/2)$ gives expected cumulative gain
$$
E Y_N=a\left[\frac{2N}{3}+\frac{2\{1-(1-3F/2)^N\}}{9F}\right].
$$
At $h=x=.5,y=.75,c=1/256,J=1$ the operating means tie at $\zeta=133/1137$. With $\zeta=.1$ the default earns .02513021 more per second in maker and mixed. At $\zeta=1/8$ removing the test earns $73/6144$ more per second, yet the new orders use up capacity earlier. The table compares expected cumulative gains from flat at this latter probability.

| Mode | $(a,F)$ at $r_b=0$ | $(a,F)$ at $r_b=4$ | Horizons favouring $r_b=4$ | Horizons favouring $r_b=0$ |
|---|---|---|---|---|
| Maker | $(5813/4096,57/64)$ | $(1435/1024,35/64)$ | 2–18 | 1 and 19 onward |
| Mixed | $(5295/4096,1)$ | $(2611/2048,21/32)$ | 2–12 | 1 and 13 onward |

Indeed the next expected gain after $N$ visits differs from $2a/3$ by $a(1-3F/2)^N/3$. Here $0<a<1.5$ and $|1-3F/2|\le1/2$. The error in the next gain difference is at most $2^{-N}<73/6144$ for $N\ge7$. Checking through visit 19 therefore establishes the full ranges. Across 159 FIFO kernels, the calculator checked 120 active rates, 39 rates without fills and 795 finite means at 1, 2, 3, 20 and 64 visits. All 128 differences through visit 64 in the table's two cases also agreed. Maximum relative error was below $5.45\times10^{-13}$, with exact zeros preserved.

**Paying for the additional fills.** At $\zeta=1/8$ removing the test raises the operating mean. Does it raise Sharpe? Use the same inputs and vary only the independent terminal move. The default wins at $J=1$, whereas accepting four displayed lots wins at $J=2$.

For the latter rule in maker or mixed, write $u=(1-\zeta)x$, $b=1-u$, $w_0=(1-\zeta)(1-x)(1-h)$, and use $d=uy$ or $u$ respectively. Thus $F=b+d$ and $a=b(g-2c)-3w_0+dG-uc$. Before terminal noise, the $b$ visits pay $g-2c$ from flat, less three on the weak ordinary hits of mass $w_0$. From a bound the inward fill pays $g-c$, while a blocked demand pays $-c$ and loses three more on a weak ordinary hit. Each direction has probability one half. Squaring, adding displaced outcomes and averaging over the stationary holdings gives
$$
E Y^2=\tfrac23[b(g^2-3gc+3c^2)+w_0(9-3g+9c)+dG(G-2c)+uc^2+J^2].
$$
The flat destination gets a missed displaced order from flat, or an inward execution from a bound. Hence $E[Y\mathbf1_{\rm next\ flat}]=[-(u-d)c+b(g-c)+d(G-c)]/3=(a+bc+3w_0)/3$. Using the [same holding correction](#when-does-one-tick-of-price-priority-pay) gives
$$
V=E Y^2+\frac{2a(bc+3w_0)}{9F}+\frac{a^2(2-12F)}{27F}.
$$

In the table each entry is the cancellation probability at which the two withdrawal rules tie on Sharpe. Below the entry keep the four-lot test. Above it accept the thinner book. Both means are positive for $0\le\zeta<1$ here.

| Mode | $J=0$ | $J=1$ | $J=2$ | $J=3$ | $J=10$ |
|---|---:|---:|---:|---:|---:|
| Maker | .130591 | .128191 | .124324 | .121647 | .117588 |
| Mixed | .133195 | .129533 | .124478 | .121470 | .117517 |

To reproduce the cutoffs, substitute $\zeta=t/(1+t)$ into $\mu_0^2V_4-\mu_4^2V_0$, indexing by $r_b$. With the [cancellation adjustment](#what-can-execute-on-a-bigger-ticket) for $r_b=4$, clearing the positive denominator gives ascending coefficient signs $-,+,+,+,+$ in $t$ for each mode. The final coefficient vanishes at $J=0$. The numerator increases strictly through zero. At the mean tie $133/1137$, $V_0-V_4$ is .13460 in maker and .12928 in mixed. Adding $2J^2/3$ to both variances makes the Sharpe cutoff fall toward the mean tie as $J$ rises. Indeed above that tie the coefficient of $J^2$ in the comparison is strictly positive. Across 208 FIFO kernels the second moment, flat-destination gain, mean, variance and Sharpe agreed within $1.12\times10^{-15}$ relatively. Each of ten unrounded ties switched order at offsets of $\pm10^{-6}$.

#### Should the withdrawal test also block an exit?

Keep the [same service and one-lot cap](#is-four-lots-the-right-withdrawal-assumption). As a diagnostic, apply $r_b=i$ from flat and $r_b=j$ when holding, with $i,j\in\{0,4\}$. Write $a_i,F_i$ for the flat gain and fill probability of rule $i$, including cancellation visits. From either bound only the inward side can trade. The old lot's expected mark change vanishes by symmetry, leaving conditional gain $a_j/2$ and exit probability $F_j/2$. Suppose both fill probabilities are positive. Put $D=2F_i+F_j$. The signed stationary probabilities in order $-1,0,1$ are $(F_i,F_j,F_i)/D$, by balancing each sign with flat. Thus
$$
\mu_{ij}=\frac{F_j a_i+F_i a_j}{D},\qquad
E_0 Y_N=N\mu_{ij}+(a_i-\mu_{ij})\frac{1-(1-D/2)^N}{D/2}.
$$
The second expression sums the transient gain. Each step multiplies the deviation of the held probability from $2F_i/D$ by $1-D/2$.

In maker, all executions occur at $9/16$ so the calendar fraction held equals $2F_i/D$. In mixed, the displaced IOC occurs $1/16$ second earlier. Relative to a common execution time it adds $1/16$ on an opening and removes $1/16$ on an exit. From flat it executes with probability $(1-\zeta)x$, from either bound with half that probability. Weighting by the signed stationary law gives the calendar fraction
$$
\frac{2F_i}{D}+\frac{(1-\zeta)x(F_j-F_i)}{16D}.
$$

Set $F=F_4$, $a=a_4$, $d=F_0-F>0$ and $\delta=a_0-a$. The rule that tests **only on entry** has the largest mean of all four exactly when
$$
-\frac{ad}{3F}<\delta<\frac{ad}{3F+2d}.
$$
Indeed comparing $\mu_{40}$ with $2a/3$ gives the lower bound and comparing it with $2(a+\delta)/3$ gives the upper. Together they imply $a>0$. Swapping the two tests preserves the positive numerator and increases the denominator by $d$. This rule copies E10's ordinary improvements from flat, so it falls outside the [restricted comparison](#how-far-does-the-advantage-from-flat-extend).

At $h=x=.5,y=.75,c=1/256$, substitution gives the following open intervals in $\zeta$. At the lower endpoint the uniform four-lot rule ties, at the upper endpoint the uniform zero rule ties. At $\zeta=133/1137$ the two uniform rules have equal mean. Earnings in the last two columns are tick-lots per visit at this tie.

| Mode | Entry test alone leads | Either uniform test | Entry test alone |
|---|---:|---:|---:|
| Maker | (.016155, .218717) | .942814 | 1.022681 |
| Mixed | (.036164, .197545) | .857731 | .920040 |

The FIFO calculator checked 176 kernels, including both sides of each endpoint at offsets of $10^{-6}$. Relative errors in mean rates, signed probabilities, conditional gains and calendar fractions measured from execution times were below $9\times10^{-16}$. Across 1,232 means from flat at 1, 2, 3, 19, 64, 480 and 86,400 visits the maximum was below $2.44\times10^{-11}$.

**What if the picker maximizes Sharpe?** Allow all four assignments within maker and mixed. Taker has the same orders under every assignment. On the [original mode comparison](#when-does-one-tick-of-price-priority-pay) with $h=x=.5,y=.75,\zeta=0,J=1$, low message charges favour relaxing the exit test. As $c$ increases the best choice returns to E10's published test on both sides.

| Placement charge $c$ in tick-lots | Highest positive Sharpe | Entry and exit tests $(i,j)$ |
|---|---|---|
| 0 to .09561827 | Mixed | (4,0) |
| .09561827 to .12872760 | Maker | (4,0) |
| .12872760 to .27773810 | Mixed | (4,4) |
| .27773810 to 1.06845228 | Maker | (4,4) |
| 1.06845228 to 31/16 | Taker | All equivalent |

Adjacent choices tie at unrounded switches. Abstain at or above $31/16$. To reproduce the comparison, take the flat outcomes under $i$ and the held outcomes under $j$ from the [two withdrawal rules](#is-four-lots-the-right-withdrawal-assumption). Weight these rows by $p=F_j/D$ and $1-p$ respectively. If $Y$ denotes one visit's gain, the correction between the two states is $u_0-u_1=(2a_i-a_j)/D$ because $F_i(u_0-u_1)=a_i-\mu_{ij}$. Center it by setting $u_1=-p(u_0-u_1)$. Expanding the corrected square as before gives
$$
V_{ij}=E[Y^2]-\mu_{ij}^2+
2(u_0-u_1)\big(E[Y\mathbf1_{\rm next\ flat}]-p\mu_{ij}\big).
$$
The final independent move contributes $(1-p)J^2$ to the second moment. Each gain is affine in $c$ at fixed orders. Each variance is a positive quadratic here, with positive constant and negative discriminant. For each pair $r,s$ isolate the roots of $\mu_r^2V_s-\mu_s^2V_r$ where both means are positive. At a break-even a vanishing Sharpe cannot beat the remaining positive choices. The 36 pairs give 19 interior crossings, only four of which change the leader. The shared calculator tested all nine choices at $10^{-6}$ on either side of each crossing. Mean and variance errors were below $1.60\times10^{-10}$ relatively.

#### Terminal moves when the old best can vanish

Use the one-lot service without cancellation visits. Write $F=b+d$, $p=bhc$, $w=(b+x-d)c$ in this calculation only, $m=a+w$, and $M=b(g-c)^2+d(G-c)^2$. Let $A,B,C,D$ be the row-major entries of the flat/held cash transform matrix at tilt $\theta$ before the terminal shock. Their derivatives at zero are

| Degree | $A$ | $B$ | $C$ | $D$ |
|---|---|---|---|---|
| 0 | $1-F$ | $F$ | $F/2$ | $1-F/2$ |
| 1 | $p-w$ | $m-p$ | $m/2$ | $-w/2$ |
| 2 | $c(w-p)$ | $M-p(2g-3c)$ | $M/2$ | $9r+3b(1-h)c+cw/2$ |

The last cell includes the blocked weak-side loss times the opposite message cost. In a held row the blocked direction occurs half the time. Squaring $-3-c$ instead of adding the separate squares gives the term $3b(1-h)c$ after weighting.

Multiply the held column by $e^z$ and let $L$ be the log of the larger eigenvalue. At $z=0$, differentiating the quadratic formula yields
$$
R(\theta)=L_z(\theta,0)=\frac12\left(1+\frac{D-A}{\sqrt{(D-A)^2+4BC}}\right).
$$
For the actual shock use $z=\log\cosh(J\theta)=J^2\theta^2/2-J^4\theta^4/12+O(\theta^6)$. The [conditional shock expansion](#higher-cumulants-when-a-held-lot-faces-a-large-price-move) gives
$$
[J^2]c_3=3R'(0),\quad [J^2]c_4=6R''(0),\quad [J^4]c_4=3L_{zz}(0,0)-2R(0).
$$
The stationary held indicator has mean $2/3$, variance $2/9$ and autocorrelation $(1-3F/2)^k$ at lag $k$ by the two transition probabilities. Summing lag covariances gives $L_{zz}(0,0)=8/(27F)-2/9$.

Set $\ell=\log(D-A)-\frac12\log(BC)$ near zero. Then $R'=4\ell'/27$ and $R''=4(\ell''+2(\ell')^2/3)/27$ at zero. Substituting the rows gives $\ell'=-(a+3p/2)/F$. Use $FM=m^2+bd(g-G)^2$ in the second derivative to obtain
$$
\begin{aligned}
[J^2]c_3&=-(4a+6p)/(9F), & [J^4]c_4&=8/(9F)-2,\\
[J^2]c_4&=8Q/(9F^2),\\
Q&=F[18r+6b(1-h)c+p(g+c/2)-cw]\\
 &\quad+2a^2/3-w^2+ap+3wp-2p^2-bd(g-G)^2 .
\end{aligned}
$$

At $F=4/9$ the quartic term cancels. Take positive edge. Taker has $Q=18Fr+2a^2/3>0$. Mixed has $r=1-F$, $w=bc\le Fc$ and $c<g$. Since $0\le p\le w$, this gives $Q\ge18F(1-F)-2F^2g^2-F^2(g-G)^2/4>0$. Maker has $w\le c$, $2b+x\le1+F$, and hence, for $c\le1/4$,
$$
Q\ge 2[Fg-(1+F)/4]^2/3-(1+F)/16-F^2/4>0 .
$$
At larger costs the profitable maker can have either sign. At $h=1/2,x=7/8,y=55/126$,
$$
\mu=181/216-2c/3,\qquad
[J^2]c_4=(17037c^2-189855c+190282)/27648.
$$
The coefficient falls from $2183/3456$ at $c=1$ to $-326663/442368$ at $5/4$. Mean gain stays at least $1/216$. At the intervening zero $c\simeq1.11351534686$ only the constant $c_4(0)$ remains. Using the [eigenpair recurrence](#numerical-verification-and-interpretation) on the same branches through degree four gives $c_4(0)\simeq-.40365002013$. For a sign check, substitute $c=(1+5z/4)/(1+z)$ in $-(1+z)^4c_4(0)$. The ascending coefficients are approximately $.379962,1.594021,2.452941,1.644879,.407646$, all positive.

As $J$ grows at fixed positive edge, $c_2\sim2J^2/3$. Thus signed skew time is negative of order $J^{-2}$. Kurtosis time approaches $2/F-9/2$, has the sign of $Q$ and order $J^{-2}$ at the first cancellation when $Q\ne0$, and is negative of order $J^{-4}$ at the double cancellation above. In general when both terms cancel, use $c_4(0)/c_2^2$.

FIFO divided differences in $J^2$ at $J=1,2,3$ checked all three coefficients on the 54 uncancelled mode cases from the base frontier and another 38 at $F=4/9$. Largest absolute discrepancy $2.56\times10^{-13}$, relative discrepancy below $2.93\times10^{-14}$ for nonzeros. At the double cancellation, the three direct $c_4$ values for $J=0,1,3$ agreed with the symbolic constant to within $6\times10^{-15}$ absolutely.

For fixed positive edge the simple eigenvalue is analytic in cash tilt and shock argument near the origin. By symmetry only even powers of the latter occur. Put $\theta=-s/J^2$. The first change in the held-column multiplier is $s^2/(2J^2)$ times the held indicator. Its stationary expectation gives, uniformly for bounded $s$,
$$
J^2\Lambda(-s/J^2)=-\mu s+s^2/3+O(J^{-2}).
$$
A weak-side miss while holding can repeat with an adverse signed move. By convexity and the two simple zeros of the derivative and the nontrivial root equation, the minimizing $s$ tends to $3\mu/2$ and the positive buffer solution to $3\mu$. Thus $J^2\iota\to3\mu^2/4$ and $J^2R^*\to3\mu$. Both scaled quantities admit expansions in $J^{-2}$ there. Combining their values at 256 and 128 with weights $4/3,-1/3$ cancels the first correction. Across three laws and three modes the scaled limits and three shock coefficients agreed within $2.81\times10^{-8}$ relatively. [Exponents and monitoring](#edge-risk-and-tails)

#### How often can the old quote disappear?

Compare a single decision from flat on the [price-priority service](environment.md#price-priority-against-an-occupied-best) with $J=x=0$, 500 tick-lots of equity, a one-lot cap and two message slots. Minimize $E e^{-\gamma Y}$ on actual marked gain, where $\gamma>0$ is per tick-lot. Supply the full outside book and the last cancellation, if any, to everyone. There is no earlier owner order or earned rank. Fix $S=100,w=3$ ticks and old prices $97,103$. Let $0<f=f_M\le f_T\le 5/4$ in ticks and charge $c>0$ tick-lots per ticket. Publish at zero, decide at $1/4$, admit for trading at $1/2$, match the customer at $9/16$ and purge residual orders at $11/16$ seconds. Keep all fills, fees and wealth marks through this visit. [arXiv:1106.5040 p. 16] [T §2.5] [T §14.1]

* With probability $1-\zeta$ there was no cancellation. Draw each old depth independently, seven lots with probability $h$ and four otherwise. The next ticks have six lots. A fair one-lot customer sweeps up to the old price on its side. Then withdraw up to four outside lots at that old price. Even a dealer IOC followed by the customer removes at most two before the withdrawal. Exactly the four-lot level disappears if requested. In that event the mark moves three ticks in the customer’s direction, even on a dealer miss. Otherwise it stays put.
* With probability $\zeta$ both old depths are four and the next outside prices are 95 and 105. Reveal a cancellation of the last bid at 98 or ask at 102, equally likely. A five-lot sweep consumes that side through 96 or 104 respectively. Keep the mark fixed.

In an ordinary book each protected side lets E10 lead by one tick. No other side qualifies. Write
$$
t=e^{\gamma c},\quad b=e^{-\gamma(2-f)},\quad d=e^{\gamma(1+f)},
\qquad A_0=1,\quad A_1=t(1+b)/2,\quad A_2=t^2 b.
$$
Assume $0<h<1$, $2-f\ge w/4$ and $t<2/(1+b)$. The last inequality implies $2c<2-f$ because $(1+b)/2\ge\sqrt b$. Then $A_2<A_1<A_0$. With $n$ protected sides, $A_n$ is E10’s conditional risk in maker and mixed. It is also the minimum with all ordinary actions available. A one-lot customer cannot reach a fresh join. Improving more than one tick loses cash on the same execution. Every weak-side fill loses at least $1+f$. An immediate order alone loses at least $f_T$ even on the most favourable mark. A pair including an immediate order loses at least one tick before fees if both fill.

**What if the dealer changes any ordinary execution?** For $n=0$, the least costly change is one weak-side improvement. An isolated IOC instead loses $f_T$ or $6+f_T$ with equal weights. An opposing post can offset it only on the favourable branch, worsening the result. For $n>0$ dropping a protected fill costs at least $A_{n-1}-A_n$ in risk. Serving all protected sides but giving up another tick on one costs at least $t^n b(e^\gamma-1)/2$. Adding a weak-side fill in a one-protected-side book costs $t^2(b+d)/2-A_1\ge tb(e^\gamma-1)/2$. The cheapest conditional departures therefore cost exactly
$$
\delta_0=t(1+d)/2-1,\qquad
\delta_n=\min\{A_{n-1}-A_n,\ t^n b(e^\gamma-1)/2\},\quad n=1,2.
$$
Each is attainable. Changes to ticket order that preserve every fill do not count. A duplicate, expired or rejected order can waste a ticket but cannot buy an earlier rank. Before matching, the cap reserves both sides separately. There is no second decision to recycle released capacity. Reduce-only orders fail admission from flat even behind a pending IOC. Early expiry before the sweep cannot beat omitting the ticket. A deeper passive tick misses. A more aggressive IOC limit pays the same touch.

Writing $R=(1-h)^2+2h(1-h)A_1+h^2A_2$, the best ordinary risk of a deterministic rule changing at least one execution on at least one book is $R+G$ with
$$
G=\min\{(1-h)^2\delta_0,\ h(1-h)\delta_1,\ h^2\delta_2\}.
$$
A mixture of these rules cannot improve it. On cancellation E10 abstains. A competitor can earn four ticks before costs on the fifth swept lot. An IOC pays away at least three in that round trip. Let $D_k=e^{-\gamma(k-f-c)}$. Thus E10 beats the larger class precisely for
$$
(1-\zeta)R+\zeta<(1-\zeta)(R+G)+\zeta D_4,
\qquad \zeta<\frac{G}{G+1-D_4}.
$$
The actual E10 mean is $(1-\zeta)h(2-f-2c)$. A dealer copying every ordinary improvement and then entering the gap can beat E10 at every positive $\zeta$. A rule free to randomize between that copy and a different policy can approach the copy arbitrarily closely.

If a rival can only restore a deleted level, join the existing queue or place behind the touch on these fresh books, it can do no better than abstain on ordinary visits. On cancellation give it the best respective prices, with risks $D_2,D_3,D_4$. These are lower bounds on risk for the planned E11, M03 and M04 under those respective controls, before implementing their actual policies. In particular M03 must join or abstain when starting without rank on an ordinary book, apart from an unprofitable IOC. Its signature alone leaves the fresh order open. Recheck these restrictions when the controls are fixed. The corresponding thresholds use $1-R$ in place of $G$ and the relevant $D_k$. At $f=1/32,f_T=1/16,c=1/256,h=.5,\gamma=.2,\zeta=.01$ the risks are .99675050, .99552684 and .99452499. E10’s risk is .83947369, compared with .85249409 for the best different ordinary execution. E10 earns .97066406 tick-lots in expectation. At $\gamma=.1,.2,.3$ the larger class ties at $\zeta=.03194495,.03299683,.03369411$ respectively, rounded.

The shared FIFO calculation used both orderings of all one-ticket-per-side pairs at every tick from two ticks behind the touch through the immediate price, covering the five improving ticks, the join, two deeper ticks and the IOC. This gives $1+18+2\cdot9^2=181$ menus including abstention. Each of the ten outcomes also used the three E10 modes, 162 duplicate pairs and 18 oversized tickets. Across three tariffs the 10,920 visits matched a separate principal, fee and terminal inventory calculation exactly. Tariffs $(f,f_T,c)$ were the preceding triple, twice it and four times it. Test $(\gamma,h)$ at $(.1,.5),(.2,.5),(.3,.5),(.05,.35),(.35,.65)$ on the first, $(.12,.25),(.25,.75)$ on the second and $(.08,.8),(.4,.15)$ on the third. The conditional risk gaps and nine thresholds agreed to relative error below $6.0\times10^{-15}$. Each threshold reversed the ordering at offsets $\pm10^{-6}$.

#### Does the price advantage survive a carried position?

Repeat those visits independently at translated whole-tick prices. Keep actual cash and inventory, operating credit and a one-lot cap. The opening book renews after the purge, so there is no earned rank. From flat compare expected exponential loss on total marked gain after any positive integer number $N$ of visits. Give competitors all the same information and any admissible orders **except** fresh ordinary improvements from flat. At either inventory bound allow every price and both one- and two-lot reductions, including a reversal. On cancellation allow every order from every position. This includes any history-dependent switching among the stated rival controls.

Count a cancellation as an opportunity to restore a quote only until the outside book renews. Otherwise a stale cancellation could authorize a fresh improvement on an ordinary visit. The comparison requires this restriction for E11 and the fresh-order restriction for M03 above.

Let $g=2-f$, $D=D_4$ and $0<c<g/2$. From flat the competitor can earn at most zero on an ordinary visit. Now suppose it starts long. An ordinary sell customer cannot reach a dealer sale. With a seven-lot bid the best gain is zero. With a four-lot bid it is $-3$. Selling immediately loses three before fees and selling two loses six before any gain on the short position. A two-lot reversal, the customer and the withdrawal can together exhaust even seven lots. The [mark rule](environment.md#price-priority-against-an-occupied-best) still uses the opening depth. Against a buy customer, a seven-lot ask permits at best $g-c$ on one improved sale. With a four-lot ask holding the position earns three. Reflection covers an initial short. Thus the conditional exponential loss from either bound is at least
$$
B=[h(1+tb)+2(1-h)\cosh(3\gamma)]/2 .
$$
These are bounds for each realized side, even if the competitor could guess the customer. On cancellation the cap blocks the requested side half the time from either bound. Otherwise even a reversal cannot beat four ticks before fees. Two lots ahead of the old quote earn at most four, and only a single residual lot can execute at or behind it. Consequently after conditioning on all earlier visits but before the new book draw, exponential loss for this visit has mean at least
$$
L=\min\{1-\zeta+\zeta D,\ (1-\zeta)B+\zeta(1+D)/2\}.
$$
Multiplying by the positive accumulated loss factor and conditioning successively gives the lower bound $L^N$.

For E10 maker and mixed fold opposite signs into flat and held. The ordinary tilted row from flat separates misses and fills in $R$. From long, one ask ticket is paid exactly when the ask is strong. A buyer then exits the lot. On a weak ask a buyer marks the old position up. A seller may mark it down independently of the ask ticket. Thus the ordinary matrix and the combined matrix are
$$
P=\begin{pmatrix}
(1-h)^2+h(1-h)t & h(1-h)tb+h^2t^2b\\
htb/2 & [(1-h)e^{-3\gamma}+(1-h+ht)(h+(1-h)e^{3\gamma})]/2
\end{pmatrix},\qquad K=(1-\zeta)P+\zeta I .
$$
Write $r=(P_{00}+P_{11}+\sqrt{(P_{00}-P_{11})^2+4P_{01}P_{10}})/2$. If $v=(r-P_{00})/P_{01}\ge1$, the vector $(1,v)$ dominates the terminal unit vector and is an eigenvector of $K$ at $u=\zeta+(1-\zeta)r$. Positivity bounds E10’s risk from flat by $u^N$. It therefore beats all these competitors at every positive horizon whenever $u<L$. This is a sufficient condition. It also implies positive expected gain.

In fact $v>1$ under the one-visit hypotheses. The held row sum minus the flat row sum equals
$$
h(1-h)(1-A_1)+h^2(A_1-A_2)+(1-h)(\cosh(3\gamma)-1)+h(1-h)(t-1)(e^{3\gamma}-1)/2>0 .
$$
The eigenvalue is a strictly positive left-eigenvector weighted average of the two row sums. Thus $r>P_{00}+P_{01}$. The row difference agreed on 840 settings including 140 FIFO calculations to absolute error below $1.45\times10^{-15}$ times the larger of one and the absolute target.

At the preceding fees, $h=.5,\gamma=.2$, the values are $B=1.01149507,r=.96547933,v=1.37797880$. The two required inequalities reduce to $\zeta<(1-r)/(2-r-D)$ and $\zeta<(B-r)/(B-r+(1-D)/2)$ because here $r<\min(1,B)$. The smaller cutoff is .05931170618, rounded. Across three tariffs the FIFO calculator checked 8,070 visits against the individual payoff bounds, attaining each of the 90 conditional maxima. For $h=.47,.5,.53$ and $\gamma=.19,.20,.21$ at the first tariff, use zero, .01, equality and offsets of $10^{-6}$ in $\zeta$. Check both modes at horizons 1 through 16, 64, 480 and 2,000. With $s=\operatorname{tr}(K)-u$, the two-by-two characteristic equation gives flat risk $a u^N+(1-a)s^N$, where $a=(K_{00}+K_{01}-s)/(u-s)$ matches the first visit. All 180 folded matrices and 1,710 fixed-start transforms agreed within $1.08\times10^{-12}$ relatively. [Marked growth](#from-executions-to-a-law-of-wealth)

**Starting inventory matters.** From a bound, the sufficient comparison becomes $vu^N<L^N$. At $h=.5,\gamma=.2,\zeta=.01$ a rival allowed to copy E10 when holding and post at offset four on an eligible cancellation lowers one-visit risk from 1.01165307 to 1.00891556 for either initial sign. From flat a rival free to copy ordinary improvements and enter on cancellation lowers risk from .83947369 to .83399868. Neither comparison gives the rival a second decision.

**When does the held dealer catch up?** Starting at a bound, the first visit gives the rival a stronger lower bound $H=(1-\zeta)B+\zeta(1+D)/2$. Its cumulative risk is at least $HL^{N-1}$. Write $Y_n$ here for E10's risk from that same bound after $n$ visits. The two eigenvalues $s<u$ give
$$
Y_n=a u^n+(1-a)s^n,\qquad a=(Y_1-s)/(u-s)>1 ,
$$
since the held row sum $Y_1$ exceeds $u$. If $s>0$, then $Y_n^2-Y_{n-1}Y_{n+1}=a(a-1)(us)^{n-1}(u-s)^2>0$, so consecutive ratios fall. The first held action belongs to the rival menu, giving $Y_1\ge H$. Therefore $Y_2<HL$ implies $Y_2/Y_1<L$ and E10 wins for every $N\ge2$. In the example $s=.38394713$ and $Y_2=.99467509<1.00312029=HL$.

For $h=.49,.50,.51$, $\gamma=.19,.20,.21$ and $\zeta=.005,.010,.015$, 24 of 27 triples satisfy this sufficient condition. From either bound in maker and mixed at visits 1 through 12, 25, 64, 480 and 2,000, all 1,728 FIFO transforms agreed to relative error below $8.99\times10^{-13}$. Separately start with terminal risk one for each signed position. On each book minimize the action's expected exponential loss times the continuation at its actual destination before averaging over books. On cancellation the signal reveals the side. Across 12,070 histories this calculation gives rival minima of 1.00891556 and 1.01547376 for the first two horizons at the example inputs.

A further 17,030 visits included 6,200 alternatives with early expiry and 6,200 with reduce-only instructions. At 168 combinations of fees, costs and risk aversion, including $f=f_T=5/4$, the 672 conditional gaps and 5,040 pathwise maxima agreed within $9.32\times10^{-16}$ in units of the larger of one and absolute target. In this service an order good through $9/16$ can meet the customer at that instant. An earlier expiry removes the order first. Across 1,188 two-visit histories with one-, four- and sixteen-second clocks, including partially filled reversals, all 624 expiry reports used the relevant expiry or purge time.

**Two other ways to use the inside.** With an ordinary bid at 97 and a seven-lot first level, moving the six lots at 96 to 84 removes [E06’s](../easy/E06-underwriting-size-against-a-vanishing-exit-level.md#4-policy) bid. E10 still bids 98. Moving the original seven lots to 96 with six at 95 instead puts E10 at 97 and leaves E06 at 98. On the one-visit market above with the same capital, the E06 rule subject to the one-lot venue bound gives risk .95050286 at the stated inputs. The calculation used 90 FIFO histories across three tariffs. Conversely, on a four-by-four book at 97 and 103 [E03](../easy/E03-competing-quotes-when-the-inside-midpoint-selects-order-side.md#4-policy) can bid 98 under its own midpoint-sensitive customer law. E10 declines both sides. The difference there is the customer's response to a change in the pair of prices.

#### How far does the advantage from flat extend?

At the example inputs $h=.5,\gamma=.2,f=1/32,f_T=1/16,c=1/256$, E10 maker and mixed beat every rival in the [preceding comparison](#does-the-price-advantage-survive-a-carried-position) from flat at **every positive finite horizon** precisely through $\zeta_* \simeq .06806466$, including equality. The sufficient bound .05931 treats each visit separately. Earning four ticks on a cancellation leaves the dealer holding a lot on the next visit.

Write $P$ for E10's ordinary matrix, $p,q$ for its first row, $a,d$ for its second, and $s_0<r$ for its roots. Put $k=\zeta/(1-\zeta)$ for $\zeta<1$. Divide each visit's risk by $1-\zeta$. E10 then has matrix $P+kI$. Consider a rival that skips ordinary visits from flat and uses E10's ordinary rule at a bound. On a cancellation it posts four ticks from the mark on the disclosed side if permitted. Its matrix is
$$
A=\begin{pmatrix}1&kD\\a+kD/2&d+k/2\end{pmatrix}.
$$

**Optimal rival for $0\le k\le .1$.** Normalize flat and held continuation losses to $(1,y)$, $1\le y\le1.2$. Skipping an ordinary visit from flat attains the lowest possible risk of one. Start long instead. Against a seller the untraded position costs $Ey$ with $E=1$ or $e^{.6}$ for a strong or weak bid. Against a buyer at a strong ask, a one-tick improvement justifies the ticket, since $tb+(t-1)Ey<.677<y$. A weak ask instead gives $ye^{-.6}<.659<tb$ by declining the fill. The resulting conditional risk is at most $(1.2te^{.6}+tb)/2<1.432$. Any executed IOC loses at least three ticks against a seller even after reversal. Against a buyer the second sale can recover at most two of the three ticks. The IOC therefore costs at least $(e^{.6}+e^{.2})/2>1.521$. Reflect for shorts.

On cancellation the best entry costs $Dy$ from flat. Even a round trip earns at most one tick, with risk at least $e^{-.2}>1.2D$. An eligible exit at a bound earns the largest concession with risk $D$. On the blocked side skipping costs $y<e^{.6}$. Across 12,070 FIFO histories the minimizing rows agreed with these decisions. At both endpoints of the continuation interval the smallest gap over different rows exceeded .000353. Each row is affine in $y$.

The next ratio $(a+kD/2+(d+k/2)y)/(1+kDy)$ increases with $y$ since $\det A>.834$. At one it exceeds one since $a+d>1$. At 1.2 the numerator less 1.2 times the denominator is $a+1.2(d-1)+k(.6-.94D)<-.00216$. The ratio stays in the interval. Starting at terminal ratio one proves optimality by induction. A fixed point gives an eigenvector $(1,y)$ at the largest root $\lambda$.

**Boundary and reversal.** Put $u=r+k$. Direct expansion gives
$$
\det(uI-A)=\tfrac12(1-D^2)k^2+[r-d-(1-r)/2-Da]k-(r-d)(1-r).
$$
The unique positive zero $k_*\simeq .073035818$ gives $\zeta_*=k_* /(1+k_*)$. Through that zero $\lambda\ge u$, so the rival's scaled loss from flat is at least $u^N/1.2$ by its eigenvector bound. E10's scaled loss divided by $u^N$ equals
$$
w+(1-w)[(s_0+k)/(r+k)]^N,\qquad w=(p+q-s_0)/(r-s_0)\simeq .782857.
$$
Since $0<s_0<r$, for $N\ge2$ this is at most the value at $N=2,k=.1$, below .82651. At one visit $p+q+k<1+kD$. This proves strict preference at every such horizon.

Above the zero $u$ exceeds both diagonal entries and the determinant is positive. Thus $\lambda<u$ and the same feasible policy eventually wins. At $\zeta=1$ it wins immediately. For $k_*<k\le .1$ the reversal is unique. The smaller root $l$ of $A$ exceeds $s_0+k$ since $l=\det A/\lambda>.834/1.066$. Its first row sum is strictly between $l$ and $\lambda$, so its flat risk is a positive mixture of their powers. Subtract E10's loss and divide by $u^N$. The forward difference of this sequence divided by $[(s_0+k)/u]^N$ is a positive constant minus two positive multiples of $[l/(s_0+k)]^N$ and $[\lambda/(s_0+k)]^N$. It decreases strictly. The sequence starts at zero, is positive at one and tends to $-w$, giving a single switch.

At $\zeta=.07$ the rival/E10 risk ratios at visits 228 and 229 are 1.000658 and .999714. At .0681 the rival first wins at 12,568. Across 18 cancellation probabilities, aggregating the signed positions in the shared [marked kernel](#from-executions-to-a-law-of-wealth) reproduced both matrices in 72 tests to absolute error below $4.45\times10^{-16}$. All 525 fixed-start transforms through 12,568 visits agreed with a separate 65-digit calculation within $4.73\times10^{-12}$ relatively.

**Why the restriction on ordinary improvements matters.** Even at $\zeta=0$ a rival can lose the first visit and win all visits from the twentieth onward on cumulative risk. Keep the same inputs. From flat, improve both sides when both are strong, improve only the ask when only the ask is strong and abstain otherwise. From a bound, improve the inward side even at four lots. This uses the same information, equity, message limit and exposure cap. The first comparison above for a different ordinary execution still applies for one visit.

The rival skips half the flat books, sends one ticket on a quarter and two on a quarter. When holding, it closes on either strong or weak inward demand. Even on a weak-side close the new position is zero before revaluation. Otherwise it pays for a missed ticket and faces a three-tick loss if the opposite side is weak. These held outcomes are identical up to reflection. In flat and held order the rival's tilted matrix is therefore
$$
M=\begin{pmatrix}1/2+t/8 & b(t+2t^2)/8\\ tb/2 & t(1+e^{.6})/4\end{pmatrix}.
$$
For either matrix let $u>s$ be the two roots and $r_1$ the flat row sum. The flat risk is $r_n=\alpha u^n+(1-\alpha)s^n$ with $\alpha=(r_1-s)/(u-s)$. Here $0<s<u$ and $0<\alpha<1$ in both cases. Since $r_{n+1}r_{n-1}-r_n^2=\alpha(1-\alpha)(us)^{n-1}(u-s)^2$, successive ratios rise toward $u$. Direct substitution through visit 19 gives the rival higher risk, ending at 1.001419 times E10's risk. At 20 the ratio is .996526. E10's growth factor from 20 to 21 is .96547933, above the rival's limiting .96076122. Hence the rival stays ahead.

The exit rule matters. Requiring seven lots also on the rival's exits replaces its second row by E10's, raising its limiting factor to .96775082, above E10's limit. Check both rival rules and E10, including the reflected entry preference, in maker and mixed at $(h,\gamma,c)=(.5,.2,1/256),(.49,.18,1/128),(.52,.21,1/64)$. Away from $h=.5$ the skip, single and double probabilities become $1-h,h(1-h),h^2$, and the opposite side is weak with probability $1-h$. The 36 FIFO calculations reproduced the folded entries within $1.12\times10^{-16}$ in absolute value. The 864 fixed-start transforms at visits 1–21, 64, 480 and 2,000 agreed within $6.59\times10^{-13}$ relatively.

#### What did the withdrawal test cost on the eight markets?

**Could the old price still take the lot?** For each actual opening fill, keep its side $e$ and the outside price $B_e$ on the image used to submit it. At a later time $t$ there is a buyer for an acquired lot, or a seller to cover a short, at that price or better exactly when $e(B_e(t)-B_e)\ge0$. Use the [outside touch](environment.md#when-can-the-one-tick-dealer-cross), excluding dealer orders. This test allows replacement liquidity. It says nothing about the identity of the original order.

Run 1,800 decision intervals at seed 63421000 on each of the 13 distinct active policies. Every opening qualified with at least five displayed lots. Among 722 openings the price was already unavailable on 201 at order effect, just before matching, and on 303 at the end of the timestamp containing the opening fill. For each open position find the first subsequent decision with a delivered image, no unconfirmed ticket and no visible dealer order. Inspect the outside book at the end of the timestamp when an instruction from that decision would take effect. One Calm opening lacked this observation before the horizon.

| Outside price at the end of the opening timestamp | Available at the later check | Unavailable at the later check |
|---|---:|---:|
| Available | 313 | 105 |
| Unavailable | 116 | 187 |

On Common maker the price was unavailable at the later check for 29 of 57 openings. On Toxic flow maker the count fell from 37 of 49 at the opening timestamp to 23 of 49 at the later check. These counts condition on execution and weight frequent openings more heavily. No hypothetical offset enters wealth. Replaying the policy with the extra observations preserved event counts and every paid cash channel.

**What is the change in earnings?** Use the same preset, mode and seed twice, starting flat. Change only the assumed withdrawal $r_b$ from four lots to zero. Keep the one-lot cap, concession floor, renewal schedule and real fills on each path. A dealer accepting thinner books can also get out sooner. The old depth test applies to reducing orders as well as openings.

The table shows **four minus zero** over 7,200 seconds on seeds 840001–840024, with one [paired standard error](#comparing-paid-edge-on-matched-paths). Gain is in settlement currency. Sharpe divides the sample mean by the sample SD and by $\sqrt{7200}$, with uncertainty from deleting one seed pair at a time. Exposure is the change in the percentage of time holding either sign. The 312 pairs cover 13 distinct active policies. In the five wider books mixed follows maker and taker stays flat. On Large-tick mixed follows taker. These identities hold at both withdrawal levels.

| Preset and mode | Gain difference | Sharpe difference per √s | Exposure difference in percentage points |
|---|---:|---:|---:|
| Common maker | −.00851 ± .00167 | −.00483 ± .00968 | −.362 ± .288 |
| Calm small-tick maker | −.21972 ± .00202 | −.12435 ± .07851 | 4.640 ± .180 |
| Large-tick maker | −.16683 ± .00398 | −.04307 ± .03335 | .095 ± .386 |
| Large-tick taker | −.17079 ± .00261 | −.09982 ± .04111 | −.997 ± .294 |
| Toxic flow maker | −.00862 ± .03817 | −.00073 ± .00188 | .866 ± .298 |
| Jump-prone maker | −.05586 ± .00703 | −.01587 ± .00951 | .358 ± .636 |
| Slow block maker | −.02233 ± .00633 | −.00022 ± .00533 | 1.496 ± 1.048 |
| Slow block taker | −.03110 ± .00437 | −.01671 ± .00512 | −1.305 ± .835 |
| Slow block mixed | −.02678 ± .00683 | −.01439 ± .00592 | .480 ± 1.071 |
| Rebate venue maker | −.22490 ± .00522 | −.05978 ± .03431 | .476 ± .349 |
| Rebate venue taker | −.11330 ± .00363 | −.06786 ± .03397 | −2.257 ± .346 |
| Rebate venue mixed | −.17785 ± .00435 | −.07447 ± .03871 | −.243 ± .246 |
| Funding carry maker | −.03776 ± .00255 | −.01458 ± .00537 | 1.325 ± .922 |

Only Toxic flow has a gain difference within three SE of zero. Here the test gives up .19455 on execution relative to the common mark, saves .17215 on the joint fill move and .02312 on fees, messages and funding, and loses .00934 on old inventory. Removing the zero-mean spot revaluation of earlier holdings gives a difference of $.00102\pm.00878$. In contrast, on Calm the test gives up .13305 on execution and .09759 on old inventory, of which .09801 is a loss on basis alone. A stricter exit test can increase time at risk even when it reduces entries.

Only Slow block taker separates the two finite-horizon Sharpe estimates by more than three SE. These are individual comparisons on matched paths. The one-second service illustrates when removing the test can instead expose a lot to a predictable mark loss. Its conditional withdrawal and mark law is an additional economic assumption.

**Separate opening and reducing orders.** On the same 24 seeds per market in maker, run the [two asymmetric tests](#should-the-withdrawal-test-also-block-an-exit) as well. Both used the same decision-time marks, basis and dislocations as the published policy. First turn on the entry test alone, then add the exit test. Each difference below holds the other decision rule fixed. Time holding either sign uses physical residence.

| Market | Change | Gain difference ± SE | Exposure difference in percentage points ± SE |
|---|---|---:|---:|
| Calm small-tick | Test entries alone versus neither | −.11178 ± .00169 | −12.474 ± .215 |
| Calm small-tick | Add the exit test | −.10794 ± .00110 | 17.114 ± .191 |
| Toxic flow | Test entries alone versus neither | .00700 ± .03048 | −18.045 ± .265 |
| Toxic flow | Add the exit test | −.01561 ± .02657 | 18.911 ± .251 |

On Calm the exit test more than reverses the reduction in exposure at entry. The cost depends on which orders already face the test. Applying it to exits first costs $.15836\pm.00216$ on Calm because more entries are eligible. On Toxic flow the two large changes in exposure nearly cancel. Neither step resolves a gain difference there.

#### Validating the one-tick profile

Start [E10](../easy/E10-improving-one-tick-against-a-same-side-backstop.md#7-profile) flat on P1 with .2 committed and operating credit. The [width test](environment.md#when-can-the-one-tick-dealer-cross) leaves five inactive takers and 19 active cases with 13 distinct order laws. Maker and mixed coincide on the two markets requiring revised estimates below. A simulated day for one member of each identical pair supplies only **one** draw.

**Is the opening margin enough?** Use the [finite-wallet test](environment.md#can-the-dealer-afford-to-reduce-inventory) on 96 decisions from flat, seeds 66310000–66310015 per market and mode. Until a rejection or stop, E10 ignores equity. The least starting cash that preserves its orders is therefore $C_{\rm path}$. Count each distinct active policy once per seed. Across 208 histories the ledger checked 8,006 possible fill allocations at 3,994 admissions and tested maintenance 539,038 times. Admission set every maximum. Starting $2\times10^{-8}$ above each threshold preserved the venue trace and gain. Starting that much below changed every trace.

At .2 cash, 1,276 rejections changed 123 of those histories, including nine of the 16 on Common. None liquidated. On 84 of the 123 the binding requirement came from a reducing ticket that might leave the full lot on the books. The other 39 maxima came from flat. The largest requirement was .23415810 on Toxic flow maker, seed 66310006. The dealer needed .20406328 for a possible sale after already losing .03009482. Across all 384 mode histories, 80 were idle and six pairs of modes produced identical results on all 16 seeds. These retrospective thresholds give no guarantee on a new path. [T §14.4]

**Fitting the calendar.** Use 24 two-hour paths from seed 810001 and take steps of twelve decisions. Add 512 independent opening steps from 9300000. The fresh state enters twelve operating states indexed by the signed lot and signs of basis and dislocation. Keep Common's minute reward and tier clock, pooling the current discount within each row and charging actual fees. The policy ignores accumulated gains. Each eligible endpoint therefore supplies a potential payment on its pre-settlement holdings without affecting the next order. Apply payments only at settlement. The primary fits have at least 165 observations per operating row on each applicable clock. A second fit uses separate first and continuing hours from those same two-hour histories. [Calendar calculations](#from-executions-to-a-law-of-wealth)

**Why the two estimates changed.** Let $G$ be the [spot revaluation of earlier holdings](#accuracy-of-a-numerical-profile), excluding basis changes and the joint mark on newly filled lots. Both isolated continuous markets have $E G=0$ even when the filled position depends on earlier prices. The original training histories contained favourable moves while holding a lot. The table separates their contribution to the fitted mean one-day ROI. It uses the actual finite transform from flat. The column for the rest includes every other cash channel. All returns are fractions of committed capital.

| Market | Histories | Unweighted mean | Earlier holdings on spot | Rest | Mean with exposure moments matched |
|---|---:|---:|---:|---:|---:|
| Toxic flow | 24 | 3.72834 | 3.44251 | .28583 | .33756 |
| Toxic flow | 96 | .09189 | .03848 | .05342 | .06061 |
| Jump-prone | 24 | 5.82107 | .95330 | 4.86778 | 4.88963 |
| Jump-prone | 96 | 4.89829 | −.17297 | 5.07126 | 5.06505 |

For these two markets add 72 histories each from 10104000 and 10107000 respectively. At each starting state balance the first two predictable exposure moments, preserving destination counts and realized gains on both clocks. Each fitted transition uses the same weights on revaluation and integrated exposure. The separate calendar inventory estimate gives every physical second hour equal weight. On the fresh short step also match the four compensated exposure transforms at $\theta wz_0\sqrt{12}=\pm.075,\pm.15$. These constraints apply to $G$. The tests below use the entire wealth change, with the tilt scaled to each horizon.

The smallest effective sample fraction exceeds .9902 on the short grid. The hourly rows retain at least 94.09 effective observations of 96. Standardized residuals are below $8.61\times10^{-11}$. Deleting whole training histories with the separate openings fixed gives daily mean training standard errors of .22806 and .06393 respectively. At 24, 48 and 96 histories a separate multiplication of transition and reward matrices verified the balanced hour, day and month means within $1.37\times10^{-10}$ relatively. [Paired errors](#comparing-paid-edge-on-matched-paths)

**Tests from flat.** At horizon $T$ compare mean gain and four transforms using $\theta z_0\max(w,\sqrt{v\Delta})\sqrt{T/\Delta}=\pm.075,\pm.15$, with the isolated spot variance rate $v$ for units. Use 128 paths from 9400000 at $12\Delta$ and 24 from 840001 at one hour. Check the second fit on 24 separate hours from 9500000. Funding carry maker missed the primary hour by 3.137 simulation standard errors (SE) and passed within .332 on 96 new hours from 840025. The initial Toxic flow hourly fit missed by 3.683 and passed within 2.822 on 96 new hours from 9500024. For the two revised markets start the three checks at 11108000, 11109000 and 11107000. Across the final active cases the largest passing discrepancies on the three tests were 2.845, 2.228 and 1.289 SE respectively.

Use the same tilt convention at 86,400 seconds across 24 settlements. The last column takes the largest absolute discrepancy in SE over all five checks. The original 24 days start at seed 42610000, the 96-day retry at 42610024 and the 24 new days for the revised law at 43610000. None of the validation days enters training.

| Maker market and fit | Fitted mean ROI | Simulated mean ROI ± SE | Losing days | Largest gap in SE |
|---|---:|---:|---:|---:|
| Toxic flow, original | 3.72834 | .91960 ± .59482 | 9/24 | 5.161 |
| Toxic flow, fourfold retry | 3.72834 | .16318 ± .39195 | 46/96 | 9.717 |
| Toxic flow, revised | .06061 | −.36678 ± .72681 | 14/24 | .651 |
| Jump-prone, original | 5.82107 | 5.07328 ± .11976 | 0/24 | 6.729 |
| Jump-prone, fourfold retry | 5.82107 | 5.15631 ± .06786 | 0/96 | 10.487 |
| Jump-prone, revised | 5.06505 | 5.27515 ± .14350 | 0/24 | 1.529 |
| Slow block, original | 2.81265 | 2.50434 ± .11408 | 0/24 | 2.786 |

**Jump-prone.** The first law missed all five comparisons twice, including the mean by 6.244 and 9.796 SE. Repeating the calculation without grouping cash still gives a maximum discrepancy of 10.487 SE on the retry. The revised law passes on the fresh days. As a diagnostic, its discrepancies on the earlier 24 and 96 days are at most .109 and 1.448 SE, respectively.

An additional check shows how much uncertainty remains in the point estimate. Across the 144 Jump-prone days, $(Y-G)/C$ averages $5.15305\pm.01508$ since removing the zero-mean spot exposure reduces sampling noise. Its gap to the revised estimate is .08800, or 5.84 day-sample SE. Including the independent training variance gives $.08800/\sqrt{.01508^2+.06393^2}=1.34$ combined SE, conditional on the extra openings. This diagnostic leaves the three-SE test on realized wealth unchanged. [Exposure identities](#accuracy-of-a-numerical-profile)

**Toxic flow.** All five comparisons missed twice on the original fit. The mean missed by 4.722 and 9.096 SE. Removing cash grouping still leaves a maximum discrepancy of 9.717 SE on the retry. The exposure correction and additional training described above were already in progress during the retry. The revised fit passes on fresh days. Its largest discrepancies on the original and retry days are 1.661 and .285 SE respectively, rounded up.

The two revised clocks give means of .06061 and −.25381 at one day. The sign is unresolved. Fourteen losses in the fresh sample give a 95% binomial interval of [.3138, .8217], rounded outwards. The much smaller [.49255, .49489] bounds only numerical inversion on the short grid. Even zero losses in 24 days leaves a 95% interval up to .1425.

**Precision of the small fitted exponents.** For Toxic flow maker and mixed the short grid gives $\iota=1.3828045\times10^{-9}$ per second and $R^*=.0395975$ per unit of cash. Check the 12 operating states independently with 599 ordinary steps followed by one funding step. For each step matrix at tilt $-r$ expand each branch through degree ten. Here $|rY|<.002$ for $0\le r\le.04$, so each exponential remainder is at most $e^{.002}.002^{11}/11!<5.15\times10^{-38}$. Form the cycle product $A$ at 45-digit precision. For a positive vector $v$, the minimum and maximum of $(Av)_i/v_i$ bound the leading eigenvalue because multiplying by the positive left eigenvector gives a weighted average. Iterate $v\gets Av$ from ones until the two log bounds divided by 3,600 differ by less than $10^{-26}$.

The log rate changes sign within relative distance $10^{-7}$ of the unrounded buffer root. At five equally spaced $r$ centered on .01979875 with spacing .000002, the middle rate is the lowest. Convexity places the minimizer between the two adjacent points. Extending each outer secant to the center bounds the minimum on its own half from below. With the original weights and again after normalizing each row, the resulting bounds on $\iota$ agree within $1.21\times10^{-7}$ relatively with the unrounded profile. The largest original mass discrepancy was $8.63\times10^{-15}$. These checks concern the fitted arithmetic and leave the edge sign uncertain.

**Can the dealer afford the message charge?** Multiply the placement price by $s\ge0$, holding the quota, matching fees and all other inputs fixed. The dealer sends no cancels. Its policy never reads the price of a message or accumulated gains. With operating credit, induction over events gives the same orders and holdings at every price. For a positive baseline debit $B_T$ summed over actual submissions, the path gain is $Y_T(s)=Y_T(1)+(1-s)B_T$. The fitted state counts and exposure weights also stay unchanged. Even if grouping changes, each group preserves its weighted mean. Thus the fitted mean breaks at one plus the ratio of net mean gain to mean debit. This identity concerns the mean only.

On Toxic flow the fitted operating edge is $1.314834\times10^{-6}-s\,1.175148\times10^{-6}$ per second. The fitted one-day mean ROI is $.568286-.507673s$. The respective breaks are 1.11887 and 1.11939. Four one-hour paths from seed 75110000 used 5,363 placements. Replaying them with $s=0,.5,2,4$ verified the identity at 115,216 observation times to absolute error below $4.45\times10^{-16}$. Rebuilding the fit at $0,.5,1,2$ verified the two interpolated or extrapolated means at .5 and 2 within $3.27\times10^{-11}$ relatively, including at one hour and thirty days.

Across all 144 simulated days, 58, 69 and 80 days lost money at $s=0,1,2$. Removing $G$ only for mean estimation reduces the one-day ROI standard error at $s=1$ from .30441 to .04675. The resulting mean is .12200. The [paired three-SE interval](#comparing-paid-edge-on-matched-paths) for the break from these days is [.96407, 1.51621], rounded outwards, including the baseline. Treating the 512 additional openings as fixed, deletion of whole training histories gives a separate SE of .44924 for the fitted one-day break. Neither calculation establishes positive edge at the current price.

**Independent arithmetic.** On the 13 distinct active laws, three tests per law plus the three day tests give 42 sets of targets. Including the Funding carry retry gives 43 attempts, 215 scalar comparisons and 2,456 path evaluations on the selected fits. Starting at the horizon with terminal values zero for gain and one for each transform, condition backward through every scheduled transition. For gain add its conditional cash to expected continuation. For each transform multiply continuation by the exponential of the gain before averaging. This reproduced the five targets of each attempt to relative error below $1.92\times10^{-11}$. The largest discrepancy on a passing attempt was below 2.845 SE.

**Numerical error.** Bin short-step gains and price changes at $wz_0/4,w/4$ and hourly increments at $wz_0/20,w/20$. Two 32-point contours at radii $.55,.77$ divided by $\sqrt{c_2 H_F}$ reproduced all four short-grid derivatives within $3.45\times10^{-9}$ relatively. Halving both widths changed the four rates by at most $(6.48\times10^{-13},.001129,.001612,.000601)$ in relative terms. The [bin bounds](#accuracy-of-a-numerical-profile) on the same transitions allow at most .279% more variance and 4.387% smaller positive exponents after ungrouping.

At both dates all four finite cumulant differences used at most 81% of the [six-SE refinement allowance](#comparing-paid-edge-on-matched-paths). Across 19 active cases the hourly clock reverses two mean signs at each date, six skew signs at one day, nine at thirty days and nine excess signs at each date. Ratios of hourly to short-grid SD range from .6406 to 1.2066. Use 131,072 Fourier cells at both dates. Doubling from 65,536 moved point quantiles by at most .000001131 SD and signed shortfalls by .000000993 SD. On the fitted law the numerical enclosures extend at most .002924 and .002941 SD from the respective printed centers. Neither precision check covers missing physical states or sampling variation.

**State and mode selection.** Separating rows by the presence of an unresolved ticket increases the grid from 13 to 25 states, with at least six departures per operating row. Sharpe changes by at most 6.115% on Toxic flow and relaxation by at most 2.251% on Funding carry. Splitting additionally by the exact number of outstanding orders leaves two Common reward rows without observations. Measure calendar inventory on all second hours and decision curvature on the 24 histories sampled every decision. At relaxation use fractional windows from seed 9600000 with the actual clocks. On independent Common second hours and 240 additional relaxation windows (69710000–69710239, phase seed 69710900) the two curvature estimates lie within 1.59 SE of zero.

The same modes lead after the ticket split and on six- and twenty-decision grids. The latter two checks use the original 24 unweighted histories on Toxic flow and Jump-prone. Refitting on the 24 separate two-hour paths from 840001 with the same extra opening sample changes the Slow block leader from maker to mixed. The following differences use the actual two-hour returns from flat on those paths and [paired deletion errors](#comparing-paid-edge-on-matched-paths), in units per square-root second. Each includes zero within three SE.

| Illustrative market | Modes in order of subtraction | Two-hour Sharpe difference ± SE |
|---|---|---:|
| Large-tick | Taker or mixed minus maker | .05568 ± .02501 |
| Slow block | Maker minus mixed | .00480 ± .00476 |
| Slow block | Maker minus taker | .00406 ± .00494 |
| Rebate venue | Maker minus mixed | .01671 ± .03104 |
| Rebate venue | Maker minus taker | .06620 ± .03063 |

**Can a longer step measure short inventory persistence?** Compare twelve and sixty decisions on the same histories. In the two exposure-balanced markets keep all 96 histories. The longer Jump-prone step first lacked support for balancing the opening. Extend the 512 separate openings in both markets through sixty decisions, checking their twelve-decision prefixes, then rebalance. Elsewhere use only the 24 training histories on both grids. Dropping the extra openings from the shorter fit there changed no finite cumulant sign. The opening state never recurs and cannot affect operating rates.

At sixty decisions each operating row has at least 33 departures. The two derivative contours agree within $9.61\times10^{-10}$ relatively. The fitted Sharpe rankings persist. Among 19 active mode rows the skew sign reverses in Large-tick taker and mixed and all three Rebate modes. The excess sign reverses in all three Large-tick modes and Rebate mixed. These changes hold for the rates and at both ROI horizons. The fitted buffer exponent falls 33.62% in Large-tick taker and mixed. Treat the changing signs as unresolved.

For Rebate mixed, relaxation rises from 7.323 s to 22.839 s. The twelve-second transition matrix raised to the fifth power gives a second eigenvalue modulus of .0002764, while fitting sixty seconds directly gives .0722922. Counting transitions from the raw signed positions, basis and dislocation reproduced relaxation across all 26 fits within $8.06\times10^{-14}$ relatively. Omitting one training history at a time leaves the respective Rebate mixed estimates in [7.2368, 7.4069] and [22.4402, 23.7322] seconds.

Finite transition counts alone can produce this difference. Hold the twelve-second phase law fixed, summing over cash marks. Funding leaves its state probabilities unchanged. With seed 71010000, draw 4,096 sets of 24 two-hour histories from its fresh state in batches of 128 sets, advancing all paths in a batch one step at a time. Omit the initial transition at each resolution and refit from the same simulated states every step and every fifth step. The true relaxation is identical since $-60/\log(r^5)=-12/\log r$. Yet the median estimates are 7.330 and 21.942 seconds. The sixty-second fit gives the larger estimate in every set and reaches the observed 22.8394 seconds in 953 sets. Small sampling errors can dominate the tiny residual dependence at sixty seconds. This experiment tests the estimator under the fitted law. It leaves the physical holding time uncertain. [Inventory and relaxation](#finite-horizon-distribution-inventory-and-convexity)

**Interventions and timing.** For market index $j$ from zero in table order use eight matched paths from $34100000+10000j$, in three complete windows each covering at least 48 times the longer decision interval. Refine with 24 paths starting 1,000 seeds later and twice the duration. Compare the final two windows with the [funding and paired ratio corrections](#comparing-paid-edge-on-matched-paths). Remove the zero-mean spot term only in refined edge estimates on the continuous isolated books. Differences are in units $g_0=wz_0/\Delta$ with three SE on either side. Sign brackets require stable signs across windows and cohorts. An order can change discontinuously.

On Darwin arm64 with Python 3.9.6 the independent check timed 5,280 decisions per mode. Maximum maker, taker and mixed times were 2.794, 4.915 and 2.808 ms respectively, rounded up. Preparation took .640 s including verification inputs. Process high-water memory was 100,286,464 bytes. Those are observed costs on this machine. The live rule needs no fitted transition data.

### Restoring the last canceled lot

[E11](../easy/E11-restoring-a-canceled-inside-quote.md#4-policy) distinguishes removal of the entire best by cancellation from removal by a trade. The [renewal market](environment.md#when-the-last-outside-lot-disappears) specifies the next customer and the subsequent price changes. Classifying the removal alone supplies no estimate of either. [B14 pp. 277–278] [B3 p. 50]

Count prices in ticks, positions $q$ in lots and gains in tick-lots $U$. A visit lasts $L$ seconds. The removed side $e$ is a fair sign, positive for a bid. Cancellation has probability $h$. Conditional on cancellation the opposite side comes near with probability $x$. Before the inventory check let $b,t$ be the probabilities of posting and taking. At the illustrative fees they are $(h,0)$ for maker, $(0,hx)$ for taker and $(h(1-x),hx)$ for mixed. A customer comes with probability $a$. Write $B$ for the event indicator of an adverse move. Given a customer, its probability is $p$ after a cancellation and one after a trade. For adverse size $j$ and independent news size $J$, the total mark change is
$$
Z=-ejB+J\xi,\qquad \omega=E B=a(1-h+hp),\qquad v=E Z^2=j^2\omega+J^2,
$$
with an independent fair closing sign $\xi$ even on silence.

#### Which fills pay?

Suppress the order at $q=e$. Let $N$ indicate submission and $\ell_b,\ell_t$ indicate the passive and immediate fills respectively. A passive fill requires a customer. An IOC executes before any customer. With fees per share $f_M,f_T$ in ticks and ticket cost $c$ in tick-lots, define
$$
P=2-f_M,\quad I=1-f_T,\quad D=P\ell_b+I\ell_t-cN,\quad
q'=q+e(\ell_b+\ell_t),\qquad Y=D+q'Z .
$$
The post-execution position earns the full price change, including on a visit with no dealer fill. The outside midpoint is displaced by $-e$ ticks on a far report and $-5e/2$ on a near one. The pairs (spread, mark minus midpoint), signed per executed lot, are $(1,1)$ on a far post, $(-1/2,5/2)$ on a near post and $(-3/2,5/2)$ on an IOC. [Cash identity](#from-executions-to-a-law-of-wealth)

Put $f=ab+t$, $K=ap(b+t)$ and $k=b(aP-c)+t(I-c)-jK$. Averaging over $e$ gives $E[Y\mid q]=k(1-q^2/2)$ since $E[qZ\mid q]=0$. For $f>0$ the transition in order $-1,0,1$ is
$$
\begin{pmatrix}1-f/2&f/2&0\\ f/2&1-f&f/2\\0&f/2&1-f/2\end{pmatrix}.
$$
It preserves the uniform law. Replacing $f$ by $t$ gives the same conclusion immediately after IOC matching. Thus calendar RMS is $\sqrt{2/3}$ lots and the bound is one. The mean per visit is $m=2k/3$. The passive joint mark costs $2japb/3$ and revaluation after the IOC costs $2japt/3$. Expected ticket cost is $2c(b+t)/3$.

The 18-state transition first draws the new inventory given the current report, then draws a fresh report. Interchanging those two rectangular factors gives the displayed matrix and preserves every nonzero eigenvalue by mapping eigenvectors through the second factor. Each inventory has mass $1/3$, split over each sign by $h(1-x)/2,hx/2,(1-h)/2$ for far cancellation, near cancellation and trade. The functions $q,q^2-2/3$ have eigenvalues $1-f/2,1-3f/2$. The former has modulus at least as large as the latter. Thus $\tau=-L/\log(1-f/2)\sim2L/f$ as $f\downarrow0$. At $f=0$ from flat, gain is just $-cN$ with mean $-bc$ and variance $b(1-b)c^2$ per visit.

**Variance.** For $f>0$ put $A=q'^2-q^2$, $d=-k/(3f)$. Since $E[A\mid q]=f(1-3q^2/2)$, $Y+dA$ has constant conditional mean $m$ before the new report. The centered corrected gains are uncorrelated and their sum differs from centered total gain by a bounded endpoint term. This preserves the variance rate. Define
$$
D_2=b[a(P-c)^2+(1-a)c^2]+t(I-c)^2,\qquad H=ap[b(P-c)+t(I-c)] .
$$
For each feasible fill direction the three equally weighted starts are flat, inward and blocked. The first two pay identical tickets and have $A=1,-1$ on a fill. Of these two, only the flat start then has $q'\ne0$. Hence
$$
E D^2=2D_2/3,\quad E[DA]=0,\quad E A^2=2f/3,\quad
E[Dq'Z]=-jH/3,\quad E[Aq'Z]=-jK/3.
$$
For fixed outside draws exactly two starts finish holding, so $E[q'^2Z^2]=2v/3$. Expanding gives
$$
V=E[(Y+dA)^2]-m^2=\tfrac23(D_2-jH+v+d^2f-jdK)-m^2.
$$
The rates are $\mu=mU/L$ and $c_2=VU^2/L$. Independent news contributes $2J^2/3$ to $V$ and keeps variance positive at the ticket break. With $c_*=[abP+tI-jK]/(b+t)$, $m=2(b+t)(c_*-c)/3$. This gives the signed edge and Sharpe orders at fixed positive near share within each active price cell.

#### When to take instead of restoring

For positive means compare modes $i,r$ by the sign of $m_i^2V_r-m_r^2V_i$ at equal capital. Nonpositive means lose to positive ones. Abstain if none earns positive edge. Hold all illustrative inputs except $a$ fixed. Maker, mixed and taker have means $(13a-1)/16,(37a+2)/64,(5-2a)/64$ for $a>0$. For each pair clear the positive denominator of the comparison and put $a=(a_0+u)/(1+u)$. Multiplying the numerator by $(1+u)^5$ gives these signs in ascending powers.

| Pair | $a_0$ | Signs | Tie in $a$, rounded |
|---|---:|---|---:|
| Mixed against taker | 0 | $--++++$ | .083619144794 |
| Maker against taker | $1/13$ | $--++++$ | .176008828019 |
| Maker against mixed | $1/13$ | $----++$ | .448176692133 |

Dividing by the first power with a positive coefficient gives a strictly increasing function from negative to positive on $u>0$. Below the first tie taker wins. Mixed then wins until the last tie, above which maker wins. Only adjacent leaders tie at the two switches. Across 27 FIFO calculations at the three unrounded crossings and offsets $\pm10^{-7}$, the mean and variance agreed within $1.25\times10^{-14}$ relatively. Every comparison changed sign as predicted and the absolute Sharpe gaps at equality were below $7\times10^{-18}$ per square-root second.

#### Higher cumulants and downside

Reflection of $q,e,\xi$ preserves $Y$. Before drawing the report, form the two-by-two matrix $F_{rs}(z)=E[e^{zY}\mathbf1_{\{|q'|=s\}}\mid |q|=r]$. Averaging over the independent report interchanges the same factors as above, now weighted by the gain transform. Reflection preserves the positive eigenvector by uniqueness, so the largest eigenvalue $\rho$ of $F$ gives $\Lambda(\theta)=\log\rho(U\theta)/L$. Retain the actual first report for fixed-start calculations.

For an independent check, expand $\rho^2-\operatorname{tr}(F)\rho+\det F=0$ about $\rho(0)=1$. At each positive degree the new coefficient has multiplier $2-\operatorname{tr}F(0)=3f/2$. Use $Y^r/r!$ for each degree $r$ in the entries, then expand the logarithm. On the nine active cases exact rational arithmetic gave $-3.205<Lc_3/U^3<-.006$ and $2.91<Lc_4/U^4<21.53$. Thus signed skew and kurtosis times are respectively $-\Theta(L)$ and $+\Theta(L)$ locally by continuity and positive variance. The four rates agreed with the 18-state calculator within $3.34\times10^{-15}$ relatively.

On the three active markets a held lot can see repeated trade removals with no follow-up and either sign of news. This permits repeated gains or losses of $J$ and gives both fixed-horizon support endpoints order $nU$ in magnitude over $n$ visits. A negative loop forces $\rho(z)$ to grow as $z\to-\infty$. For $m>0$ the [strict loss and stationary current drawdown](#edge-risk-and-tails) exponents therefore use the interior minimum and negative zero of $\log\rho$. Monitoring within visits shifts each endpoint by at most $U(c+\max(|P|,|I|)+j+J)$, preserving the logarithmic rate. Near the ticket break at fixed $f,J>0$,
$$
\log\rho(z)=mz+Vz^2/2+O(z^3),\quad
\iota\sim m^2/(2LV),\qquad R^*\sim2m/(UV).
$$
Indeed the derivative zero is $-m/V+O(m^2)$ and dividing by $z$ gives the second zero $-2m/V+O(m^2)$. Bisection of the exact two-state eigenvalue formula and its derivative at 56-digit precision checked both exponents within $1.22\times10^{-9}$ relatively on all nine cases.

#### Curvature between decisions

Start just before submission in stationarity. Write $X,W$ for cumulative price change and gain in ticks and tick-lots. Reflection negates $X$ and preserves $W$, so $\beta=0$. To evaluate $\Gamma$ keep
$$
u=E[qX],\qquad z=E[(q^2-2/3)X^2],\qquad C_2=\operatorname{Cov}(W,X^2),
$$
initially zero. Define
$$
r=v+(jH-fJ^2-j^2K)/2,\quad
A_0=\tfrac23[J^2(k+jK)+j^2 H-j(j^2+3J^2)K-vk].
$$
Averaging the same three starts gives $E[q'Z]=-2jK/3$ and $E[(q'^2-2/3)Z^2]=0$. From a bound only the inward direction can change the holding. Substitution gives $E[q'^2Z\mid q]=-jKq/2$ and $E[YZ\mid q]=rq$. Expanding $E[DZ^2]+E[q'Z^3]-mv$ gives $A_0=\operatorname{Cov}(Y,Z^2)$. Since $Z$ is independent of prior visits, expanding $(X+Z)^2$ yields the simultaneous updates
$$
u'=(1-f/2)u-2jK/3,\qquad
z'=(1-3f/2)z-jKu,\qquad
C_2'=C_2+A_0+2ru-kz/2 .
$$

Use one visit for the decision horizon. For relaxation write $\tau/L=n+s$, $0\le s<1$. After $n$ updates count another close if $s\ge1/2$, including news. For $0<s<1/2$ only the submission and possibly the IOC have occurred. Their conditional mean is $k_s(1-q^2/2)$ with $k_s=-(b+t)c+tI\mathbf1_{s\ge1/4}$. Subtract $k_sz/2$ from $C_2$. At $s=0$ include no new ticket. With $n$ now the number of closes and $v_4=J^4+\omega(j^4+6J^2j^2)$, independence of the centered moves gives
$$
\Gamma=\frac{\text{lot}}{\text{tick}}\,
\frac{2C_2}{n(v_4-v^2)+2n(n-1)v^2}.
$$
The denominator is $\operatorname{Var}(X^2)>0$ on these cases. Here $A_0<0$, $k>0$ and $2r>(b+t)cjK/2$. The sequence $u_i$ decreases from zero. Consequently $0\le z_n\le jK\sum_{i<n}|u_i|$, pairing successive decreasing terms in the alternating sum if $1-3f/2<0$. Even the largest positive prefix correction leaves $C_2\le nA_0$. Both recursions for $u,z$ are bounded, giving $C_2=-\Theta(n)$ and negative curvature of order $\text{lot}/(n\,\text{tick})$ at fixed inputs.

A separate integer calculation tracked probability and cumulative gain mass by holding and total price move. The recurrence matched exactly for 1–35 visits at four residual phases on all nine cases, 1,260 checks. For the two profile horizons and seven extra timing checks per case, the shared joint-moment regression agreed within $3.61\times10^{-16}$ absolutely in both coefficients. Phase probabilities and relaxation times agreed within $1.81\times10^{-16}$ and $4.69\times10^{-11}$ seconds respectively.

#### From the first removal to the last mark

A decision starts the profile clock. The first report is a **far bid cancellation**. In the first row replace the random report in $F$ by this fixed one, obtaining a row vector $v_0(z)$ from flat. Then the transform of cash in tick-lots over $n$ visits is $v_0(z)F(z)^{n-1}\mathbf1$. Equivalently take the first row sum of the $n$th power of the full tilted matrix $M$. Use $n=720$ and $21600$ for the two ROI horizons. The log derivatives of the initial factor contribute bounded terms because the positive simple root dominates locally. Thus, at fixed active inputs, mean and variance are $nm+O(1)$ and $nV+O(1)$ before cash conversion. Standardization gives the displayed large-$n$ skew and excess orders. The [finite-return normal limit](#risk-of-the-signed-inventory) gives the quantile and shortfall orders with the same bounded endpoint correction. For Rare follow-up maker, skew is still positive at a day although its asymptotic sign is negative.

All increments are whole eighths of a tick-lot at the three illustrative settings. The calculator inverts the exact lattice characteristic function with a bound on omitted mass. Of 18 inversions, ten use an additional endpoint tilt toward the last strictly negative lattice point. There were at most 65,536 bins per inversion, outside probability below $2.01\times10^{-15}$, outside absolute cash moment below $7.66\times10^{-12}$ on the original grids and outside mass below $6.63\times10^{-16}$ on the tilted grids. Negative roundoff mass removed was below $1.41\times10^{-12}$. A much wider grid can make shortfall *less* accurate by accumulating small positive errors on remote losses after clipping negative residues. [Numerical accuracy](#accuracy-of-a-numerical-profile)

**Independent inversion.** With $P_b,T_i$ indicating accepted post and IOC instructions, $A$ indicating customer arrival, use integer gain
$$
D_8=15AP_b+6T_i-P_b-T_i+8q'(\xi-2eB).
$$
Fold the two signs only after pricing the first report. For cumulative integer gain $X$ define $G(z)=v_0(8z)F(8z)^{n-1}\mathbf1$. Compute cumulants by multiplying series through degree four. For loss or shortfall use a negative tilt $z$ and width $W$ equal to 16,384 or 65,536 respectively for day and month. For $u_j=z+2\pi i j/W$ sum
$$
\frac1W\sum_{j=0}^{W-1}G(u_j)e^{-u_j q_*}
\sum_{k=1}^{W/2} k^r e^{u_j k}.
$$
The roots of unity select $X=q_*-k$ modulo $W$. Use $r=0,q_*=0$ for strict loss. At the integer fifth percentile $q_*$ take $r=1$ to recover $E[(q_*-X)_+]$ and subtract it divided by $8$ from $q_*/160$ for signed ROI shortfall. This includes the exact fraction of the cutoff atom. Check both sides of each quantile by summing cumulative probabilities at zero tilt about the mean.

For the independent check, bound the tilted mass outside the window about $q_*$ using the two transform ratios $G(z\pm7/\mathrm{SD}(X))/G(z)$ with their exponential endpoint factors. Diagonalization of the two-by-two transform or repeated squaring gives each frequency. Bounding absolute matrix products entrywise permits omitting normalized frequencies below $10^{-32}$. At 55 decimal places the resulting quantile brackets had margins above $2.41\times10^{-7}$. All 198 reported moment, loss, quantile and shortfall fields agreed at display precision. Repeating the two underflowing log losses and both Intermittent taker shortfalls at 80 decimal places with 3% larger tilt magnitude changed the reference values by less than $4.4\times10^{-37}$ in absolute terms. These are numerical checks. The two-state reduction does not preserve the odd inventory relaxation mode.

#### Cost, capacity and the opportunity clock

**Charges.** Add $\delta=(s-1)f_T\ge0$ ticks to both fees. On the initial price cell the visit mean becomes $m-2f\delta/3$. The slope counts actual executions. The IOC remains eligible through $\delta=1/2-f_T$ and the passive order through $\delta=3/2-f_M$. Above its cutoff taker stops. Mixed switches to the maker rule, with all cancellation reports eligible until the passive cutoff. Intersect each cell with the strict positive-mean inequality, assigning ties in price to the lower cell. On the all-passive cell that inequality is $\delta<2-f_M-jp-c/a$ for $a>0$. Above both cutoffs gain is zero. This explains how a discontinuous withdrawal can occur with no break-even trade.

**Arrival and price shocks.** With the price decisions frozen, $\partial_a k=bP-jp(b+t)$. In taker more follow-up flow can only add adverse exposure. Test the affine zero in the probability interval. If $a=t=0$, a flat maker can still pay random placement charges and never leaves flat. The active limit as $a$ decreases to zero need not equal this boundary value. Multiplying the adverse size by $y\ge0$ changes $m$ by $-2jK(y-1)/3$. To preserve the grid, independently mix adjacent whole tick sizes around $yj$ in proportions giving that mean. The separate centered news size $J$ affects variance and leaves the admission and mean unchanged. These interventions revalue old lots as well as fresh fills.

**Doubling a ticket.** From flat the hard limit remains one lot. From either bound, one inward resting order can meet only one customer lot. An inward IOC can reverse the whole holding and pays the ticket cost only once. Flat becomes held with probability $f$ while held becomes flat only with probability $ab/2$. The stationary held mass and mean are
$$
H_2=\frac{2f}{2f+ab},\qquad
m_2=(1-H_2/2)k+H_2t(I-jap)/2 .
$$
The second term is the gain on the extra immediate lot in the permitted direction. In taker the first eligible IOC occurs almost surely, so the initial wait disappears from the mean rate and $H_2=1$. For $f=0$ both sizes have the same gain. No larger clip can add volume. Hence the marginal edge $(m_2-m)U/L$ vanishes for maker and is positive for the other two modes at all three examples. Its order holds locally by continuity.

**Attending fewer reports.** Start a rational timer at the first delivery, with spacing $\Delta/L=r/s$ in lowest terms. The first call after each delivery, including equality, has residual delay $kL/s$ for $k=0,\ldots,r-1$, once each per $r$ visits. The residues permute because $r,s$ are coprime. With effect delay $d_e$ the remaining allowance is $L/2-d_e$. For $0\le d_e\le L/2$ the fraction served is
$$
A_\Delta=\min\{1,(1+\lfloor s(1/2-d_e/L)\rfloor)/r\}.
$$
Later effect gives zero. Above one period of spacing, only the latest report at a call can be timely. No other customer can precede a qualifying effect. At a skip the position stays fixed and old holdings earn zero in expectation by reflection. The attended chain therefore retains its stationary law and earns $A_\Delta mU/L$ per second. With $d_e=L/4$ the two rational limits at $\Delta=L$ both serve one quarter because the reduced denominators diverge. Equality serves every visit. Thus interval elasticity there is undefined. Aligned rational timers through the 300-second comparison ceiling all serve a positive fraction. These results depend on the assumed clock origin and exact tie order.

A check of 324 combinations covered 44,388 dated policy calls and 24,732 FIFO settlements. On 126 combinations an effect landed exactly at the customer time. Maximum relative edge error was below $3.11\times10^{-16}$ for nonzero rates and zero rates matched exactly. For a 90-second timer increasing the delay from 30 to 30.001 seconds cuts attendance from two thirds to one third. On the aligned 120-second timer, 60 seconds of delay still serves every customer window and 60.001 misses every window.

#### Which dealers can earn the canceled tick?

Start flat with $20U$ and operating credit. Draw **every** opening independently, including the first. Carry marked wealth and inventory for $N$ visits of $L=120$ seconds. Minimize $R_N=E\exp(-gY_{NL}/U)$ with $g=.1$ and tick-lot $U$. Fix $j=2,J=1$, maker and taker fees $1/8,1/4$ ticks and ticket cost $c=1/8$ in units of $U$. [arXiv:1106.5040 p. 16] [T §13.2] [Carried inventory comparison](#does-the-price-advantage-survive-a-carried-position)

**Who can reach the customer?** After a cancellation the surviving best is two ticks behind the old price. From flat E10 improves by one tick, M04 posts behind the best and E18 enters only after a trade. Enlarge their joint menu. From flat after cancellation, exclude only passive orders on the removed side at the old tick or better for the customer. Allow any IOC, any order after trade, any legal reversal from either bound and switching based on history. This covers E10 and enlarges the planned E18 and M04 controls. Recheck those entry restrictions on implementation.

Write $e$ for the removed side and $d=0$ or $j$ for the adverse move magnitude. Before independent news the opening lot earns $-qed$. A fill on side $e$ adds at most $2-d-1/8$ passively or $r-d-1/4$ immediately, with $r=1$ on a near cancellation and $-2$ otherwise. Opposite orders can only fill immediately, adding $d-4-1/4$. Each ticket also costs $c$. Six outside lots prevent walking the book.

For a lower bound on rival risk grant advance knowledge of the customer but keep the final news hidden. Within this comparison only, put $m=1.75$, $u=.625$ and $w=1.375$ for a clean passive receipt and one or two clean near IOC lots on one ticket. From flat at most $u$ is available on a near cancellation with $d=0$, zero elsewhere. For $qe=1$ the ceiling is $-d$. For $qe=-1$ abstaining earns the maximum $j$ on adverse moves. On a clean arrival the best is one passive fill for $m$ plus a prior IOC for $u$ if near. In silence only a near IOC can pay, up to $w$. Averaging over news multiplies exponential loss by at least one. With $Q=a(1-h+hp)$ and $z=e^{gj}$, conditional risk before each opening is therefore at least
$$
\begin{aligned}
F&=1-hx(1-ap)(1-e^{-gu}) &&\text{from flat},\\
H&=\big[1-Q+Qz+Q/z+ha(1-p)e^{-gm}(1-x+xe^{-gu})\\
&\qquad +(1-a)(1-hx+hxe^{-gw})\big]/2 &&\text{from either bound}.
\end{aligned}
$$
Successive conditioning against the positive accumulated factor gives $R_N^{\rm rival}\ge\ell^N$ for $\ell=\min(F,H)$.

**E11 maker.** Pay on each eligible cancellation. An inward hit closes the old position, leaving $m$ even on an informed arrival. Using local matrix symbols $C=\cosh(gJ)$ and $t=e^{gc}$, the flat and held rows of the tilted matrix are
$$
K=\begin{pmatrix}
1-h+h(1-a)t & haCe^{-gm}(1-p+pz)\\
hae^{-gm}/2 & C[1-Q+Qz+h(1-a)t+(1-h)(1-a+a/z)]/2
\end{pmatrix}.
$$
For $v=1.06$ let $s=\max(K_{00}+vK_{01},K_{11}+K_{10}/v)$. Since $(1,v)^\top$ dominates ones and its image under $K$ is bounded by $s$ times itself, $R_N^{\rm maker}\le s^N$. Subtract either candidate for $s$ from either $F$ or $H$. All four differences are affine separately in $h,x,a,p$. Evaluating all 16 corners with 45-digit interval arithmetic gives $\ell-s>.00140545$ and $s<.957354$ throughout
$$
.70\le h\le.80,\qquad .15\le x\le.35,\qquad .85\le a\le.90,\qquad .10\le p\le.15 .
$$
Thus E11 wins at every positive integer horizon. Even the rival taking one near lot whenever permitted earns positive stationary gain $2hx(u-jap)/3$ per visit in tick-lots. E11 earns $2h[a(m+c-jp)-c]/3$.

**FIFO check.** At $(h,x,a,p)=(.75,.25,.875,.125)$ the two stationary gains are .05078125 and .6484375 respectively. E11 maker earns .97265625 from flat with risk .91390213. With expiry shortened from 180 to 90 seconds to meet the service cutoff, E10 maker and mixed pay for misses and have risk 1.02292700. Its taker abstains. The best enlarged one-visit menu takes only on near cancellations, with risk .99380812.

To reproduce, submit at 30 seconds, apply at 60 and match before expiry at 90. Enumerate both orderings, zero to two tickets, each admissible size, the IOC and every passive tick from one behind the best through the last passive price. Deeper quotes miss. For each delivered opening and signed position minimize the customer and news average of the loss factor times the remaining risk at the resulting position. Start at terminal ones and average over openings **after** minimization. At 120 visits E11 gives .00176487 against .05694056 for the enlarged menu. The checks covered 53,608 dated histories including early expiry, reduce-only and translated prices. At the example and corners, 8,160 comparisons covered horizons 1–120 for the joint menu and three narrower menus. From flat these require respectively one-tick improvements on passive orders, behind-best passive orders or entry only after trade. The 18-state and signed-position transforms agreed within $8.40\times10^{-14}$ relatively across 2,880 checks.

### Pricing a dated direction

On [directional FIFO visits](environment.md#directional-fifo-visits), keep the [E12 notation](../easy/E12-quoting-a-persistent-public-directional-signal.md#6-modes). The decision sees a dated flag carrying a price forecast $D$ ticks. The mark change applies to the actual position after matching. All gains below use tick-lots per visit. The shared calculator divides each cumulant by four seconds.

**When the order can trade.** Reflect a negative sign to positive. For $4.125<D<5.125$, the fee-inclusive aligned buy at $100+D-1$ can pay the narrow ask plus $.25$ but falls short of the wide ask plus $.25$. Its passive bound is tick 103. A narrow post backs off to 100 and a wide post stands alone at 103. The least acceptable passive sale is above either existing best ask. The inequalities use the computed shift. At an exact tick boundary even a one-unit change in the last place of the binary64 exponential can change the tick. In particular, reconstructing the drift from $D=4.125$ can give a shift just below that boundary. No rounding tolerance is added. Thus a market seller fills the improved bid. A buyer reaches six older outside lots before any sale of ours. Reflected sells obey the same arithmetic. The three gain rows in E12 §8 count all tickets, including an ineffective order on the opposite side.

Let $I$ denote a held lot, $B$ the eligible aligned execution indicator, $A$ net trade cash against the old mark, $Z$ the terminal move in flag coordinates and $I'$ occupancy after the visit. Because the sign resets independently at each visit, a held position aligns with probability one half for either previous sign. For $F>0$ the stationary masses at $-1,0,1$ are equal. From flat, each side opens with probability $F/2$. Each signed lot closes with probability $F/2$. Applying this matrix to the signed lot and centered occupancy gives respective decay factors $1-F/2$ and $\rho=1-3F/2$. The first has at least as large a modulus. The relaxation time is $-4/\log(1-F/2)$, asymptotic to $8/F$ seconds at small $F$.

**Cash and risk.** Write $j=n-h$ for the number of tickets when opposed. At each width, average $(Y,\Delta I)$ over the three equally weighted rows. The means conditional on flat and held give the correction $v=-k/(3F)$, since $k+vF=k/2-vF/2=2k/3=m$. Put $R=Y-m+v\Delta I$. Its conditional mean given all previous visits vanishes, so cross terms in the variance of the sum vanish. The endpoint correction is bounded. Expanding the three squares with $EZ=D$ and $EZ^2=J^2$ gives
$$
\begin{aligned}
3E[Y^2]&=2J^2+E_b\left[c^2(n^2+h^2+j^2)+2cD(j-h)+2f(A+D)(A-c(n+j))\right],\\
3E[Y\Delta I]&=E_b[f(D-cn+cj)]=F(D-ch),\qquad 3E[(\Delta I)^2]=2F,\\
V=E[R^2]&=E[Y^2]-m^2-2k(D-ch)/9+2k^2/(27F).
\end{aligned}
$$
Here $h$ is constant within mode. The mean gain decomposes into $2FD/3$ from marking actual holdings, $2E_b[fA]/3$ from executions net of fees and $-2cE_b n/3$ for instructions. A proposed larger clip changes only an opposed immediate order. Write $a=x$ for taker and mixed and zero for maker. With clip two the stationary held fraction becomes $2F/(3F-a)$, even at $a=F$ where the geometric wait for the first fill is transient. Multiply it by the new held mean $[k+a(D-1.25)]/2$ and add the flat fraction times $k$. Subtract $m$ and divide by four to obtain the right marginal in E12. Two orders on a common side cannot create further capacity at the signed limit.

**Switches.** For each mode $i$ put $W_i=F_i V_i$. Compare positive means by the sign of $P_{ij}=F_i k_i^2W_j-F_j k_j^2 W_i$. At $x=.75,D=4.65,J=5,c=.01$ only maker can have a negative mean. Its $k=3.775p-.02$ changes sign at $4/755$. Substitute the displayed variance and $p=t/(1+t)$, then multiply $P_{ij}$ by $(1+t)^{\deg P_{ij}}$. The table gives the exact coefficient signs in increasing degree. Dividing by the power of $t$ at the first positive coefficient leaves a strictly increasing function on $t>0$, with opposite signs at the ends. This proves uniqueness.

| First versus second | Signs | Crossing $p$ |
|---|---|---:|
| Mixed versus taker | $-+++$ | .0191811204 |
| Maker versus taker | $---+$ | .7126274492 |
| Maker versus mixed | $-----+$ | .8171836513 |

Mixed has already overtaken taker at the middle crossing. Direct FIFO checks at all three ties and $10^{-6}$ to either side also covered $(x,D,c)=(.6,4.25,.05),(.4,4.8,.1)$. The respective triples were $(.11879133,.65170627,.76979252)$ and $(.13378595,.54405095,.80591213)$. All 54 Sharpe comparisons agreed within $7\times10^{-15}$ relative error. At exactly $p=0$ maker never opens, spending two messages every visit from flat. With zero fill probability no nontrivial stationary-inventory formula is needed for that start.

**Shock size and serial dependence.** Increase the terminal tick magnitude $J$ at fixed $D$, so the favorable sign becomes less likely. The executed orders and $F$ stay fixed. Use a signed next position $i'$ and set $s'=i'y$, so $(s')^2=I'$. Write $Z=D+W$. Then $E W=0$, $E W^2=J^2-D^2$ and $E W^3=-2D(J^2-D^2)$ by direct expansion on the two atoms. Conditional on all nonterminal choices this step, $R=r+s'W$ with $r$ the corrected gain evaluated at $Z=D$. Stationary averaging gives $E s'=2F/3$ by the three gain rows. The coefficient of $J^2$ in $E R^3$ is $3E[RI']-4FD/3$.

To pass to long-run cumulants, adding the coboundary $v(I'-I)$ conjugates the tilted matrix by a diagonal exponential and leaves its eigenvalues unchanged. Centering removes only the mean. Expand the third moment of a sum of the centered increments. Any product whose last factor occurs once has zero expectation, by conditioning on its past. The remaining cross terms are $3E[R_0 R_l^2]$ at lags $l\ge 1$. The $J^2$ coefficient of the future square conditional on occupancy after visit zero is $2/3+\rho^l(I'_0-2/3)$. Summing the geometric series gives
$$
[J^2]c_3^{\rm visit}=\frac{3E[RI']}{1-\rho}-\frac{4FD}{3}
=\frac{2E[RI']}{F}-\frac{4FD}{3}.
$$
No higher power enters the third rate. Indeed, at each order $j$ the entries of the differentiated transition matrix are polynomials in $J^2$ of degree at most $\lfloor j/2\rfloor$. This follows from $E Z^{2l}=J^{2l}$ and $E Z^{2l+1}=DJ^{2l}$. In the eigenvector recurrence each product uses total order at most the order sought, and the solve at zero is independent of $J$. The same degree bound holds after taking the logarithm.

For the fourth-order leading term take the limit of gain divided by $J$. Conditional on positions the limiting gains are independent fair signs on the occupied endpoints and zero elsewhere. For $Q=\sum I'$ the conditional second and fourth moments are $Q$ and $3Q^2-2Q$, by counting equal pairs. Thus the fourth cumulant is $3\operatorname{Var}Q-2E Q$. The occupancy covariance at lag $l$ equals $(2/9)\rho^l$. Dividing by the visit count and taking the limit gives
$$
[J^4]c_4^{\rm visit}=\tfrac23(1+\rho)/(1-\rho)-\tfrac43=8/(9F)-2 .
$$
Together with $V=2J^2/3+O(1)$ and the four-second clock these yield the profile orders. At $F=4/9$ the fourth-order term cancels. The remaining $J^2$ coefficient is obtained by differencing the per-visit fourth rates at any two distinct squared sizes. At $D=4.65,c=.01$ the respective coefficients are $22.25624,26.63942,30.94739$ for maker at $(x,p)=(.8,4/9)$, taker at $(4/9,.8)$ and mixed at $(1/4,7/27)$. They are positive even though skew can be negative.

For $m>0$ take the tilt $-z/J^2$. The scaled gain has bounded support and the unperturbed transition has an isolated dominant root. Expanding in $1/J$ at bounded $z$ gives $4J^2\Lambda(-z/J^2)=-mz+z^2/3+O(J^{-2})$. The odd inverse powers vanish by simultaneous reflection of $J$ and the two point masses. Convexity brackets the minimizer and positive crossing near $3m/2$ and $3m$ respectively. Substitution gives $J^2\iota\to3m^2/16$ and $J^2R^*\to3m$. Holding through a run of unfavorable shocks permits losses. These are limits for the discrete service, separate from the numerical Common exponents. [Growth and tails](#edge-risk-and-tails)

**Cross-checks.** In each mode use the three switch configurations above with $p=.5,.3,.8$ respectively and the three mode-specific cancellations. Use $J=5,9$ for the lower polynomial coefficients and predict $J=13,17,23$. All 72 third and fourth cumulants matched the FIFO kernel within $2\times10^{-12}$ relatively. At $J=64,128,256$ combine the scaled exponents with weights $(1,-20,64)/45$ to cancel both the inverse-square and inverse-fourth contributions. All 24 limits agreed within $4\times10^{-10}$ relatively. The double-clip mean at each point agreed within $2\times10^{-15}$ relatively.

#### When does the dated flag beat trading without it?

Use [the same directional service](environment.md#directional-fifo-visits) for every dealer and compare total marked gain at every positive integer visit horizon from flat. Minimize the expected exponential loss factor at $g=.1$ per tick-lot, $J=5$, $c=.01$. Cash shifts cancel at equal capital under operating credit. A competing dealer sees the entire past and current outside prices and depth. Conditional on width and history, its observations are independent of the joint draw of the **fresh** direction, customer coin, subsequent flips, $U$ and $\epsilon$. Let it choose either execution role and all admissible prices, signed sizes and orderings on each visit. The one signed lot bound still applies, with both tickets reserved before receipts. Neither a market customer's sign nor a response to its order is available at submission. [T §11.1] [arXiv:1106.5040 pp. 15–17]

Put $t=e^{gc}$, $C_0=\cosh(gJ)$, $S_D=(D/J)\sinh(gJ)$, $C_+=C_0-S_D$, $C_-=C_0+S_D$, $C=C_0-(2p-1)S_D$. For outside half-width $b$ let $P=e^{-g(b-1-.125)}$ and $T=e^{g(b+.25)}$. These are the best execution factors from improving by one tick and crossing one lot. The risk bound follows from two observations.

1. A newly posted bid one tick above the outside bid, when filled, has bought on a sell. The conditional mean mark in its favor is $(2p-1)D$ because the sign was fair before the customer and the customer sells with probability $p$ on a positive sign. The corresponding conditional exponential factor is $C$. The reflected ask has the same factor. A more aggressive passive limit earns less against the same one-lot demand. A join misses.
2. From flat the minimum one-visit factor at width $b$ is the minimum of $1$, $t(1+PC)/2$ and, only on the wide book, $t^2 PC$. These cover abstaining, improving one side, and improving both. On the narrow book two improvements would collide. A lone IOC pays spread with zero unconditional forecast, and two crossings lock in a loss. Crossing one side and posting the other loses more than just improving the original side. For example, crossing to buy then posting the best improved ask has factor $t^2T(P+C)/2$. Compare a bid improvement alone. On a customer buy, both finish flat and $TP=e^{1.375g}>1$. On a sell both finish long but $T>P$. In the reverse order an IOC that would trade with its own improvement is subject to self-trade prevention. A passive order too far away to fill only adds cost to the IOC. Self-cancellation can only waste an extra ticket.

From a held lot only the inward side is available, with capacity for two. The conditional minimum is
$$
\min\{C_0,\ tT,\ tT^2C_0,\ t(P+C)/2,\ t^2T(1+PC)/2\}.
$$
The first three choices hold, close immediately, or reverse immediately in one ticket. The passive close either earns the improvement concession and leaves zero exposure or retains a lot on the opposite customer, giving $C$ on that miss. Crossing one then posting one begins a new passive exposure after paying for the close. Splitting the same immediate quantity cannot save a fee. A second passive order receives no additional customer. This exhausts the menu, including ties and missed orders. Prices through a touch cannot improve a protected immediate execution against six available lots.

**Carrying risk across visits.** Give continuation after a flat outcome weight one and after a held outcome weight $z\ge1$. Let $B(z)$ be the two minima averaged over widths **after** choosing the action for each width. Use the same flat menu with $C$ replaced by $Cz$. Use the held menu
$$
C_0z,\quad tT,\quad tT^2C_0z,\quad t(P+Cz)/2,\quad t^2T(1+PCz)/2.
$$
These replacements follow by attaching the weight only when the final position is nonzero. The dominated lone opening IOC remains worse than abstention. The comparisons of crossed pairs preserve the endpoint on each customer side.

For E12, weight each gain row by its exponential factor and group endpoints as flat and held. The resulting tilted matrix is
$$
K=E_b\begin{pmatrix}
t^n(1-f)& t^nf e^{-gA}C_+\\
t^jf e^{-gA}/2 & [t^h C_+ + t^j(1-f)C_-]/2
\end{pmatrix}.
$$
Use columns $r=(1,w_r)^\top$, $v=(1,w_v)^\top$. Set
$$
L_0=\min_i B(1)_i/r_i,\quad L=\min_i B(w_r)_i/r_i,\qquad
U_0=\max_i (K\mathbf1)_i/v_i,\quad U=\max_i (Kv)_i/v_i.
$$
The final visit has continuation one, giving a rival factor at least $L_0r$ and E12 at most $U_0v$. Conditional on every earlier history, applying the positive next-step factors preserves these inequalities. Each additional visit contributes at least $L$ to the rival bound and at most $U$ to ours. From flat, $U_0U^{N-1}<L_0L^{N-1}$ therefore proves strict preference at **every** positive integer horizon. The argument permits randomized, history-dependent rivals.

| Opposite customer probability | $w_r$ | Maker $w_v$ | Taker $w_v$ | Mixed $w_v$ |
|---|---:|---:|---:|---:|
| $.45\le p\le.55$ | 1.11 | 1.20 | 1.13 | 1.10 |
| $.55\le p\le.65$ | 1.08 | 1.16 | 1.13 | 1.10 |

These weights certify inequalities and impose no additional control. For each holding subtract each E12 row ratio from every rival alternative, choosing one action per width. Each difference is affine separately in $x,p,D$ within the tick cell. Repeated linear interpolation bounds it below by its smallest corner value. Use $.75\le x\le1$, the two $p$ intervals and the algebraic endpoints $4.125,5$ for the fixed-cell formulas. At 50-digit interval precision all 5,952 differences gave $L_0-U_0>.03443179$ and $L-U>.00752391$. Apply the result only in the stated open tick cell intersected with the physical domain. At $r_Y=.003$ the support constraint $2d_0\le J=5$ gives
$$
4.125<D\le 5e^{-.012}(1-e^{-.012})/.012\approx4.91083463.
$$
The upper interpolation endpoint 5 requires no simulated law there. At the lower endpoint rounding can change the passive quote, so it is excluded.

**Independent check.** At each starting position and width enumerate both instruction orderings and legal one- or two-lot choices at each tick between the outside quotes. Include abstention. Deeper passive prices cannot fill. The shared FIFO matcher priced 438 menus under both customer sides and both terminal moves. At $D=4.125000001,4.65,4.910834626$, $p=.45,.55,.65$, the 162 conditional minima using $z=1,1.08,1.11$ agreed within $1.89\times10^{-15}$ relatively. For $x=.75,.875,1$ the weighted three-state kernels matched both upper ratios in 162 comparisons within $6.67\times10^{-16}$ relatively.

Starting at terminal ones, minimize the expected next factor times the previous horizon's continuation at the resulting holding, then average over widths. Compare the resulting optimal rival risk from flat with repeated multiplication of the E12 matrix and both bounds. All 9,720 comparisons over modes, parameter triples and horizons 1 through 120 passed to $10^{-13}$ absolute error. The following values use $x=.75,p=.5,D=4.65$.

| Visits | Maker | Taker | Mixed | Best without the flag |
|---:|---:|---:|---:|---:|
| 1 | .855731 | .797014 | .782892 | .961892 |
| 10 | .492942 | .276728 | .236200 | .843686 |
| 120 | .00101258 | .000000573082 | .0000000708895 | .193284 |

The physical E09 policy stays flat without the required sign-innovation feed. The enlarged action sets also cover a dealer allowed to ignore an uninformative tape or leader. A rival receiving an informative proxy for the new flag falls outside this proof.

#### Checking the public signal profile

[E12](../easy/E12-quoting-a-persistent-public-directional-signal.md) uses two different experiments. The four-second service above gives an exact mode comparison. The profile values use the [illustrative physical presets](environment.md#illustrative-test-environments). Only Common supplies the dated flag. With no flag the flat policy submits nothing, the gain is zero on every path and the finite transform equals one. The price alone can still move.

**Forecast and information.** The two-state process flips with rate $r_Y$. Over $dt$ a flip subtracts twice the current sign with probability $r_Ydt+o(dt)$. Hence the conditional mean starting at $y$ solves $m'=-2r_Ym$ with $m(0)=y$. Its value at lag $h$ also equals $y(1-2a_h)$ for opposite-sign probability $a_h$. Integrating $d_0m$ from the source to $h$ and multiplying by $y$ gives the signed clean move in E12 §9. This identification requires zero residual conditional mean after the price corrections. Discounting that integral by $e^{-2r_Yu}$ prices the corresponding interval starting at age $u$. [T §7.7] [Price law](environment.md#price-signals-and-the-book)

The companion compared eight integrated moves with differences of finite-horizon conditional means from the two-state generator. A separate check summed odd Poisson counts to recover $a_h$ and integrated the resulting sign probabilities with 32 quadrature nodes. At three flip rates, three ages and three horizons, the two recovered inputs and the discounted gain agreed within $7\times10^{-16}$ relative error. At each setting, for either side and sign, perturbing the optimal net concession by $\pm.001/\kappa$ reduced the benchmark reward. Its maximum per unit arrival intercept is $\exp(\kappa(eyD-f_M)-1)/\kappa$.

The evaluator samples before the next policy call. Include the last image **due** at that time even if the call has yet to consume it. Use the A1 sign as relayed on P1 with publication age .25 s. At consecutive seeds from 12652000, one per mode, all 660 nonempty sampled images per mode on 1, 12 and 60 s grids through 600 s agreed with the dated source, including at the terminal boundary. Over 1,800 positive integer dates, the current latent sign differed 104 times and the P1 depth sign differed 942 times. At time zero no image has arrived. With the direction option disabled the earlier inventory traces matched byte for byte in 144 comparisons covering E04–E08 and E10 on all presets and modes.

**Physical fit.** Keep all four books running. Only P1 is funded and observed. At each of 24 seeds starting at 812001 use two full hours of observations per mode. Record true signed lots, basis sign, dislocation sign and the eligible flag every 12 s. Keep one separate fresh state and add 512 independent first steps from seed 9320000. For each transition retain the joint destination, price change and paid channels including the full mark on inventory. Bin gains at $.25wz_0$ and moves at $.25w$. Estimate direct frequencies without adjusting the drift. These 24 operating states drop order status, queue details, intraperiod activity and earlier history. The resulting kernel is an approximation.

Write $O$ for an ordinary step, $R$ for the last step of a reward minute and $F$ for one also ending the funding hour. One hour uses $(O^4R)^{59}O^4F$. Reward cash stays on its own date. Compute each possible funding payment from the eligible pre-settlement holding and basis. Under operating credit it changes neither later orders nor the market, so the reward cutoffs also supply observations of the funded transition. Only the ordinary law needs a reachable fresh row. The minimum samples per operating row for $O,R,F$ were $203,54,54$ for maker, $325,78,78$ for taker and $210,52,52$ for mixed. The empirical marks have finite support. Compute long-run rates on the operating class, and day and month distributions starting flat before delivery.

**Fixed-start checks.** The second fit uses the same 24 first and continuing hours in bins one twentieth of the corresponding units. Compare the two fits with the [six-error refinement thresholds](#comparing-paid-edge-on-matched-paths) using the unweighted hourly influence calculation, adding the first-hour error once and the continuing error 23 or 719 times. Across the four ROI cumulants at both horizons the largest discrepancy used 36.1% of its threshold. On the 12 s kernel check all four long-run derivatives by 32-point contours of radii $.55/\sqrt{3600c_2}$ and $1.4$ times that radius. Maximum relative discrepancy was $2.52\times10^{-8}$.

For independent physical holdouts compare the gain mean and transforms at $\theta=\{\pm.075,\pm.15\}/(wz_0\sqrt{T/\Delta})$, starting in the fresh state. In each mode the hourly fit used 24 new hours from seed 9520000. The periodic fit used 128 new openings through 12 s from 9420000 and 24 full hours from 842001. All 45 comparisons were within 1.162 standard errors. This tests the physical start at two horizons. It leaves uncertainty about conditional accuracy after long runs of one flag or an unusual loss.

**Distribution checks.** Use the [finite transform](#finite-horizon-distribution-inventory-and-convexity) with the actual 24 or 720 funding cycles. The central inversion uses 131,072 bins over the mean plus or minus 11.25 standard deviations, with bounded jitter of 16 cells. Holding that range fixed and halving the number of bins moved all five reported quantiles and signed ES by at most .00000151 in ROI. Holding the number fixed and widening the range by 45% moved them by at most .000000558. The corresponding outside mass bounds were below $4.66\times10^{-16}$ and $1.31\times10^{-26}$. An independent binomial expansion of the conditional centered cash powers through order four reproduced all finite cumulants within $2.64\times10^{-8}$ relatively.

The table rounds up the largest observed absolute changes across modes in quantiles or ES, in units of return on the $.2$ capital. Use 65,536 bins for each alternative. The second row separates every observed mark. The last two fits use only their own 24 opening histories, so their differences also include opening uncertainty.

| Change from printed Common fit | One day | Thirty days |
|---|---:|---:|
| Halve both mark widths | .0000314 | .000172 |
| Keep observed marks separate | .0000364 | .000199 |
| Sample every 6 s on the training paths | .008501 | .235111 |
| Refit at 12 s on 24 new two-hour paths from 11421000 | .245933 | 7.295135 |

The extreme loss probabilities require a separate calculation. Evaluating the finite transform at a negative tilt gives an upper bound, and a change of measure supplies a lower bound as in [numerical accuracy](#accuracy-of-a-numerical-profile). A second calculation using the size-weighted lower bound in that section reduced the log-probability interval widths to 57.51–58.36% of their printed widths. The two evaluations of the real log transforms differed by less than $9.5\times10^{-11}$. All numerical enclosures condition on the fitted law. They omit training and projection error. All error comparisons use unrounded calculator values. To recover conservative limits from the printed eight significant digits, allow one unit of the last displayed place for each rounded endpoint, center and radius.

**Which mode leads?** In maker, taker, mixed order the fitted Sharpe rates per square-root second are $.193477,.088345,.196252$ and the independent estimates are $.189003,.086775,.191448$. Delete one matched two-hour seed at a time and refit, retaining the independent openings where present. All 144 deletions keep the operating states. Mixed minus maker gives $.002775\pm.002051$ on the original sample and $.002445\pm.001542$ on the new sample, with **one** [deletion error](#comparing-paid-edge-on-matched-paths). On actual second-hour gains divided by their sample SD and $\sqrt{3600}$ the differences are $-.02472\pm.02628$ and $.02122\pm.02608$. The fitted advantage remains unresolved. Taker's third and maker's fourth cumulants change sign on refitting. Varying the projection step over 4, 6, 12, 20, 30 and 60 s also changes mixed skew and excess signs. Among third and fourth rates only taker's positive fourth rate clears three deletion errors on both 12 s fits.

**Holdings and curvature.** Measure inventory by actual residence seconds in each second hour, including intrastep changes. Pair every one-second gain with its simultaneous P1 move. For the relaxation regression sample the actual right endpoint at the fitted horizon, starting at $120+(i\bmod 60)$ seconds on path $i$, with 120 paths from 9620000. Average the linear contribution to the normal equations from each eligible minute settlement with weight $1/60$ under operating credit. This averages over all 60 minute offsets of the funding hour while leaving orders unchanged. Regression errors condition on the fitted horizons. Use 240 new paths from 69712000 at the original horizons and 120 from 69712300 at the independently fitted horizons. Weight each starting phase equally, delete a path within its phase and restore that phase's total weight. Add deletion variances across independent phases.

| Mode | Initial one-second $\Gamma$ | Refit one-second $\Gamma$ | Initial $\tau$ in s | Refit $\tau$ in s |
|---|---:|---:|---:|---:|
| Maker | $-201.68\pm21.26$ | $-175.98\pm36.82$ | 5.272 | 5.523 |
| Taker | $70.76\pm34.72$ | $62.94\pm31.41$ | 18.685 | 19.509 |
| Mixed | $-155.26\pm22.08$ | $-171.83\pm35.43$ | 4.805 | 4.898 |

Errors here are one standard error, by complete history for the one-second regression. Only the negative maker and mixed one-second curvatures clear three errors throughout. None of the relaxation curvatures or slopes does. The estimated gap depends on what the phase grid can remember. At 60 s the three fitted relaxation times are above 25 s. At 4 and 6 s the maker and mixed times are under 5.5 s and taker's under 19.2 s.

**What does the shift buy?** For a taker, write $L=e(S^{\rm per}_s-P_{\rm contra})$. The required discount is $L\ge1/\kappa+f_T-eyD$. At source-to-effect age .5 s on Common the shift is $.24614799w$, or .49229599 ticks. The aligned side requires 1.987704 ticks of discount and the opposed side 2.972296. For exactly two ticks and an aligned order the latest eligible age is
$$
u_*=\frac{1}{2r_Y}\log\left(\frac{d_0(1-e^{-2r_Y H})}{2r_Y(1/\kappa+f_T-2\Delta_{\rm tick})}\right)
=.55058806\ {\rm s},
$$
using the fixed tick of Common. At three grid-centered marks and both signs the immediate policy agreed at five ages including $u_*\pm10^{-6}$ s. This is an admission test at the observed price. The actual order can still miss.

On the 24 independent refit seeds repeat the second-hour comparison with only the price shift set to zero. Retain the public drift, information requirements, expiry and reservation of inventory. Count the difference of the executed gains, allowing actions and later holdings to change. Entries after $\pm$ in this and the next table are three paired or marginal standard errors as applicable.

| Mode | Gain with shift | Gain at zero shift | Gain difference | Finite Sharpe difference |
|---|---:|---:|---:|---:|
| Maker | .114048 | .109342 | $+.004706\pm.005875$ | $-.026047\pm.089839$ |
| Taker | .043230 | .003512 | $+.039717\pm.008395$ | $+.063172\pm.040234$ |
| Mixed | .114729 | .109267 | $+.005462\pm.004974$ | $-.014767\pm.060076$ |

Taker gained on all 24 paired paths. Mean executed lots rose from 19.21 to 185.54. The shift can change many orders when an observed discount clusters near two ticks. Maker and mixed obtain most of their mean gain even with the center frozen, and neither shows a resolved Sharpe improvement. These comparisons concern the baseline illustrative market. They do not isolate a forecast from selection at other fees or on another grid.

**A fee ceiling for any taker entry.** Use ticks at the original Common decision clock. Let $\ell=\pm1$ denote the sign of the four-tick local displacement. At each source the outside anchors refresh before publication. The projected opposite price equals the mark plus $4\ell+2e+\xi$ with a common tick-rounding error $\xi\in[-.5,.5)$. If the best projected level was consumed, the actual opposite price retreats a further $e\,k$ for some integer $k\ge0$. The taker has no resting interest. Each decision uses the image .25 s earlier and no previous IOC arrives on that source date. Thus the signed discount is $-4e\ell-2-e\xi-k$. [Grid and feed](environment.md#coordinates-and-units)

Only $e\ell=-1$ can qualify. Write $d$ for the positive shift in ticks and $s$ for the fee multiplier. The taker pays $.48s$ ticks. Substituting the discount into the previous test gives $e\xi\le ey d-.48s-k$. Across one tick of source marks the **fraction of the price interval** allowing an entry at given $k$ is
$$
\max(0,\min(1,\ .5+ey d-.48s-k)).
$$
This measures a length, without assuming uniform observed marks. At $s=1,k=0$ the fraction is .512296 in the aligned direction, zero in the opposed direction and .02 if the center stays fixed. The largest admission range is aligned with no level missing. Consequently at and above
$$
s_*=(.5+d)/.48=2.06728330\ldots
$$
the flat taker stays idle almost surely. Equality can require an exact rounding tie, a null event at the countably many positive source dates with continuous diffusion. Below the ceiling an open interval of source marks permits an order. Choose a favorable initial displacement and sign, no interfering events, and a small enough move by effect to preserve the quote. These events have positive probability. The ceiling establishes when paid edge must be zero. The first change from gain to loss can occur earlier.

For a check, split each tick at changes in the protected order limit and the projected price. Run the actual policy inside each resulting interval. Across four ages, both signs of direction and displacement, zero, one or three missing ticks and nine fee settings per case, all 432 lengths agreed within $5.3\times10^{-10}$ relatively, with all 362 zeros exact. The four-book matcher also tested six fees for each initial sign pair on the original clock, including $10^{-6}$ on each side of that pair's threshold. All 24 first-visit positions and gains reconciled.

**Execution delay and decision spacing.** Use the [paired windows](#comparing-paid-edge-on-matched-paths) for the capacity and intervention rows. Start eight paths at 34120000 and 24 longer paths at 34121000. Use three windows of at least 48 or 96 times the larger of the original and perturbed decision intervals, rounding up to complete clock periods. Use the first to warm up. Rerun both local widths, endpoint and bracket checks and the second clip on the longer paths. The positive right increments at two lots measure a finite change at the same position cap. Three or more requested lots give exactly the two-lot instructions. No measured sensitivity bracket establishes a global break. In particular the maker flow slopes disagree across windows or cohorts.

Separately hold $\Delta=1$ s and feed delay .25 s. Change only the effect delay. The two cohorts use 60 and 120 s windows. In units of $wz_0$ per second the longer-window results are

| Effect delay (s) | Maker | Taker | Mixed |
|---:|---:|---:|---:|
| .125 | $.1590\pm.0300$ | $.0649\pm.0223$ | $.1716\pm.0330$ |
| .25 | $.1350\pm.0348$ | $.0719\pm.0250$ | $.1489\pm.0334$ |
| .5 | $.1343\pm.0313$ | $.0531\pm.0293$ | $.1260\pm.0346$ |
| 1 | $.0736\pm.0367$ | $.0334\pm.0243$ | $.0806\pm.0358$ |
| 2 | $.0531\pm.0310$ | $.0151\pm.0297$ | $.0416\pm.0261$ |
| 4 | $.0266\pm.0231$ | $.0011\pm.0222$ | $.0127\pm.0203$ |

Increasing effect delay from .25 to 4 s reduced edge by $.10832\pm.03990,.07083\pm.02947,.13619\pm.03802$ respectively. At four seconds the shift is only $.03775w$ and unresolved orders block an average of 296.3, 42.1 and 296.1 of 359 positive decision dates. Neither taker nor mixed has a resolved positive edge at that delay. The narrow and wide perturbations of .25 s do not establish a signed derivative. A slightly earlier effect can precede a mesh refresh. Off-mesh effects can also split Brownian intervals, so paired seeds need not imply identical price paths. As a check on the mean funding calculation, at ten delays in each mode paying every 60 s and weighting those payments by $1/60$ reproduced all 90 rate windows at seed 34121000 to $3.4\times10^{-17}$ in the table units. Use actual hourly payments in the distribution.

**Physical tails.** Apply [the bounded-holding envelope](#fixed-horizon-tails-with-a-held-lot). To show the reverse bound on Common, take either terminal date $T$ and use ticks. Hold the initial basis at $-2$, the dislocation at $+4$ and the underlying within .005 tick of 10000 at relevant dates until the changes below. The outside starts at 10000/10004 with eight lots per side. Keep all other events quiet.

- Taker with a negative flag sells at 10000 on the first eligible decision. The net sale reservation plus fee is about 9999.987704. A later buy cannot qualify while these prices persist.
- Maker and mixed with a positive flag post at 9996 and 10001 from the first image. One uninformed one-lot buy between seconds 1.25 and 1.5 fills the sale. The other order expires. Subsequent reducing bids placed on odd seconds expire without a fill. Both terminal dates are even and the penultimate expiry is $T-1.75$.
- For these two modes flip dislocation to $-4$ between $T-1.75$ and $T-1.5$. Raise the underlying about 7.9 ticks by $T-1.5$. The $T-1.25$ source shows the same outside prices but mark about 10005.9. At $T-1$ the buy reservation near 10004.392296 falls below 10004.48, the immediate cost. Retreat the passive bid to 10003. Lower the underlying by a tick before the $T-.75$ refresh. The outside ask becomes 10003, rejecting the post before any hit. No later decision occurs before the horizon.

Thus all three modes can carry a short lot without an executable order in the last quarter second. Each specified set of initial signs has positive probability. The finitely many open conditions on price increments and event times do too. Place any number of equal-sign exogenous news jumps there. The remaining bounded funding and reward terms do not depend on their count. This gives both tail orders even though the fitted step marks are bounded. The full four-book matcher at 12, 60, 120 and 3,600 s reproduced the incremental gain $-nJ_{\rm news}$ for $n=\pm1,\pm3,\pm9$ in every mode, all 72 relative errors below $1.11\times10^{-13}$.

### Gains when the mark itself reverts

Use [the anchored perpetual](environment.md#a-fixed-anchor-for-the-perpetual-mark) and the notation of [E13](../easy/E13-providing-liquidity-against-reversion-of-the-marked-asset.md#8-derivations). In the quoted cell let $z=qy$ in lots, $\ell$ the indicator of an aligned execution, $w'=z+\ell$ and $z'=(1-2I)w'$ for independent switch $I$ of probability $u$. Let $X=\ell K_b-cN$ use proceeds relative to the anchor. The identity $Y=X+B(z-z')$ for the actual gain follows by adding the signed exposure times the subsequent mark move to execution proceeds against the opening mark. For example a narrow purchase at 101 with taker fee .25 against mark 100 earns $-1.25$ before messages on a miss of the recovery. Its gain against the anchor is $3.75$. The missing five units are still at risk. In a later visit with no trade and an unchanged position a switch alone changes wealth by ten. [Mark reversal and finite distributions](#accuracy-of-a-numerical-profile) · [T §14.1] [arXiv:2501.03658 pp. 5–9]

**Timing and variance.** The full state includes the outside width before submission. Widths are independent anew, so work before the draw to compute long-run moments. The first profiled draw remains fixed for finite distributions. In stationarity $P(z=-1)=P(z=0)=h$ by flow balance at zero. Writing $\rho=1-2u$, the mean obeys $1-3h=\rho(1-3h+2hF)$, hence $D=3u+\rho F$ and $h=u/D$. Reflection gives equal positive and negative holdings. The immediate fills alone change zero to held and held to zero with equal stationary probabilities $hxj$ in the two eligible modes. Thus the same marginal position law holds after effect and after the customer. Quota and pending orders have resolved at the next decision. The public mark always records the final position.

Use $r_z=E[X\mid z]$, $H=(m-r_0)/F$, $d=(r_1-m)/u$ and the three values
$$
v_{-1}=H-(1-u)d,\qquad v_0=0,\qquad v_1=H+ud.
$$
When aligned, the expected change in $v$ is $-ud$. From flat it is $FH$. These equal $m-r_z$ in the two rows. The remaining equality follows by averaging against the strictly positive stationary law. The corrected centered increments therefore have zero mean conditional on the past and no covariance across steps. A bounded endpoint difference changes the variance by at most a constant plus a constant times the standard deviation, which is sublinear in the number of visits. Expand the square, conditioning first on $w'$ before the switch. Since $P(w'\ne0)=1-h$,
$$
V=E[(X-m+(1-u)v_{w'}+uv_{-w'}-v_z)^2]+u(1-u)d^2(1-h).
$$
This retains covariance of standard ticket charges with actual fill outcomes. A rejected cohort can pay even on an unchanged mark. At $c=c_*>0$ the variance stays positive because a failed order with no switch can repeat on a negative self-transition. Repeated successful trades with switches give positive cycles in the active cases. This also proves both linear support orders in the profile. The bounded intravisit difference extends the endpoint log buffer rate to continuous account monitoring. [Edge, risk and tails](#edge-risk-and-tails)

**Inventory and maturity.** For the signed chain, before the outside draw,
$$
E[z'\mid z]=\rho(F+(1-F/2)z-Fz^2/2),\qquad
E[(z')^2\mid z]=F+Fz/2+(1-3F/2)z^2.
$$
The other three basis functions are $y$ times $1,z,z^2$. Their images acquire factors $\rho,1,\rho$ respectively on the conditional pre-switch polynomials since $y'$ and $z'$ flip together. The independent width adds only zero eigenvalues. Set $a_1=1-F/2,d_1=1-3F/2$. The constant and $y$ yield eigenvalues one and $\rho$. The two remaining pairs have characteristic polynomials $\lambda^2-t\lambda+\rho(1-F)^2$ with $t=\rho a_1+d_1$ and $t=a_1+\rho d_1$. The latter trace dominates the other's absolute value since the difference is $F(1-\rho)$ and sum $2(1+\rho)(1-F)$. Substitution at $\rho$ gives $\rho F(F-3u)<0$ here. Hence its larger real root sets the gap. Substitution at one gives $F[(1-\rho)/2+\rho F]$, so the gap is asymptotic to $F/2$ at fixed $u$ as $F$ decreases to zero. Discarding the odd sector can give a different horizon.

Reflection kills the stationary linear slope. Over a visit the reference increment in ticks is zero or $\pm2B$. The difference in mean cash between a switch and no switch is $2B E w'$ since the executions are independent of the switch. Dividing twice this difference by $4B^2$ gives the curvature in lots per tick. Here $E w'=1-3h+2hF=F/D$. For a remainder before the customer, add the submission charge and, from effect onwards, the conditional mean immediate cash including the admission probability. There is no reference change in that part. The conditional mean suffices for the normal equations since the other regressors use only the earlier price move. At and after the customer use the full next visit. This supplies the joint moments at the actual relaxation time. Signs and orders at the three active points extend locally by continuity away from event boundaries and zero coefficients. [Convexity](#finite-horizon-distribution-inventory-and-convexity)

**Reversing two lots.** Write $t=x_T j/F$ for the fraction of successful executions that are immediate, with $x_T=x$ in taker and mixed and zero in maker. Only a fill from $z=-1$ can acquire a second lot. It then goes directly to $+1$ before the mark switch, bypassing flat. If $s$ is the new negative mass, balance gives flat mass $s(1-t)$. The mean recursion becomes $1-(3-t)s=\rho[1-(3-t)s+2sF]$. Thus $s=h/(1-ht)$. Replace the removed fraction $ht$ of flat rows by the extra proceeds $htF K_T$ per original step, dividing by $1-ht$ to normalize. This gives the increment in E13. When $t=1$, the first successful trade ends the initial flat period forever. The finite mean waiting time has no effect on the limiting average. At larger clip requests the actual size cap is unchanged.

**Profitability and response.** Keep the quote forecast fixed when testing physical misspecification. Let $c_+=0$ for taker and $c$ otherwise. Put $N_0=2u(G-cx)$ in taker and $2uG-c(4u+\rho F)$ otherwise. Then $m=N_0/D$. Vary the RMS move $2B\sqrt u$ through the true switch probability at fixed amplitude. Differentiating $h$ gives $F/D^2$. Hence the elasticity is $2F(m+c_+)/(Dm)$ and the switch break is zero for the profitable taker, $cF/(2G-4c+2cF)$ otherwise. At zero physical switching with a frozen positive forecast the aligned position becomes absorbing. A correctly updated zero forecast is a separate policy boundary, retaining no anchor correction. No unique stationary sign is claimed at zero.

Write $v=a(1-\xi)$ for an opposed customer, and $F_p,G_p$ for passive contributions to $F,G$. These are proportional to $v$. Incoming informed trades move with the expected correction, so the passive lot misses their demand. The derivative of $N_0$ with respect to log $v$ is $J=2uG_p-\rho F_p c_+$. Thus
$$
E_a=\frac{J-\rho F_p m}{Dm},\qquad
E_\xi=-\frac{\xi}{1-\xi}E_a.
$$
If $J>0$, the break is $v(1-Dm/J)$ when inside the attainable interval. Check $a$ and $\xi$ separately. At no passive demand from flat and no IOC, two submissions still cost $2c$ per visit. Taker's result does not depend on arrivals after effect.

Raise both per-share fees by the same $s\ge0$ ticks. Immediate admission in the narrow book ends above $2.25$. A passive aligned order attains improvement offset $k_b=\min(b-1,\lfloor3.375-s\rfloor)$ from the mark in direction $y$. It fills only for $k_b>-b$. Its anchor gain is $B-k_b-1/8-s$. The opposite post cannot reach the one-lot customer. Between transitions $m$ falls at slope $-2hF$. Test each interval at its right endpoint through $s=6.375$, excluding its left endpoint except at zero, with changes at $2.25$ and $.375+i$ for integers $0\le i\le6$. Beyond that no improvement or IOC succeeds. This calculation allows profit to reappear when the paid price retreats a tick.

#### Mode switches under reversion

Keep $u=.45$ and vary $v=a(1-\xi)$ from zero to one at each illustrative $x,j,c$. In the following table M, T and X denote maker, taker and mixed. The first numeric column gives the minimum opposing probability for positive maker edge, with equality excluded. The other two means are positive throughout, since the numerators are affine with positive endpoint values. For each comparison form $m_i^2 V_k-m_k^2 V_i$ using the finite sums above. Substitute $v=(v_0+t)/(1+t)$, where $v_0$ is the maker cutoff if it participates and zero otherwise. Cancel common factors and expand in increasing powers of $t$. All denominator coefficients are positive. Each entry gives numerator signs and any tie in $v$.

| Market | Maker cutoff | M versus T | M versus X | T versus X |
|---|---:|---|---|---|
| Wide quotes | 144/1127 | `---++` .333569121874 | `---------` | `++---` .196374293870 |
| Costly submissions | 64/187 | `-----` | `--------+` .896335678907 | `+++++` |
| Urgent sales and buys | 400/3943 | `----+` .981084236063 | `--------+` .980213580475 | `++++-` .987127813230 |

For an expansion with one sign change divide by $t$ to the power at the start of the second sign group. The resulting function is strictly monotone from one sign to the other on $t>0$. This certifies all six ties. The full matcher evaluated all three modes at each unrounded crossing and $10^{-7}$ on either side with $a=1$. All 54 Sharpe rates agreed to within $8.1\times10^{-15}$ relatively, the sign switched at each pair and the largest absolute gap at equality was below $4.86\times10^{-17}$ per square-root second. The leader changes only twice across these three experiments. In particular the maker lead requires exceptionally frequent opposing interest on the third slice.

#### Changing the timer while the mark keeps moving

Keep publication at $jL$, receipt at $jL+L/4$, effect delay $L/4$ and effect cutoff $jL+3L/4$ inclusive. Set the first tick at $L/4$ and test only the first tick at or after each receipt. For $\Delta/L=A/B$ in lowest terms the lag after receipt $j$ is $L((-jB)\bmod A)/B$. The residues permute $0,\ldots,A-1$. Hence $K=\min(A,1+\lfloor B/4\rfloor)$ of the $A$ visits are attended in each cycle. Other visits still change the mark.

At attended visit $i$, before orders let $f_i=P(z=0)$, $d_i=E z$, $w_i=P(z\le0)=(1+f_i-d_i)/2$ and $g_i$ be the number of visits until the next attendance. Write $\rho=1-2u$. A fill takes $-1$ to zero or zero to one. The post-order sign then persists in expectation by $\rho^{g_i}$. Consequently
$$
f_{i+1}=(1-F)f_i+F(1-f_i-d_i)/2,\qquad
d_{i+1}=\rho^{g_i}(d_i+Fw_i).
$$
For $0<F<1$ and $0<u<1/2$ this periodic law is unique. In two attended steps any initial orientation can reach flat and any signed holding with positive probability, by choosing fills, misses and sign changes. Repeated products therefore contract differences in probability rows. Iterating the second relation gives $d_i\ge0$.

Average over attendance phases. Flat inflow equals outflow, so $h=\overline f=\overline{P(z=-1)}$, $\overline d=1-3h$ and $\overline w=2h$. Put $D=3u+\rho F$. Summing the second recurrence yields
$$
h=\frac{u}{D}+\frac{\sum_i(\rho-\rho^{g_i})(d_i+Fw_i)}{2DK}.
$$
Each post-order expectation $d_i+Fw_i$ is between zero and one. In particular $h\ge u/D$, with equality when every visit is attended. A bounded endpoint correction separates anchor cash from marked gain. Thus edge per second is $K/(AL)$ times $(2G-c)h-c$ in maker or mixed and $2h(G-cx)$ in taker. Positive edge at $\Delta=L$ gives positive slope in $h$, so $\mu(\Delta)\ge (K/A)\mu(L)>0$ for every rational timer. With $L=120$ s, $K/A\ge\min(1,L/(4\Delta))\ge1/10$ through 300 s. At 300 s one of five visits is attended. Replace $\rho$ by $\rho^5$ and $u$ by $(1-\rho^5)/2$ in $u/D$.

As $A/B$ approaches one from either side through other reduced fractions, $A,B$ diverge and $K/A\to1/4$. The next residue advances by $A-B$ modulo $A$. Only the last or first $|A-B|$ residues in the eligible interval can leave it, according to direction. So $0\le h-u/D\le\rho|A-B|/(2DK)\to0$. Both limits are $\mu(L)/4$. A small fixed timer mismatch eventually skips about three visits in four. The relative change approaches $-75\%$ on either side. The elasticity at $L$ is undefined, with normalized secants tending to $+\infty$ from the left and $-\infty$ from the right.

Independent checks advanced six physical $(q,y)$ states through all visits, enumerating book width, customer arrival and side, admission and mark switch. Integer timer replay included both endpoint ties. Against the two-moment recurrence the largest relative edge discrepancy was below $7.30\times10^{-13}$ over nine mode–market pairs and 214 spacings each. These used $A,B\le20$ with $A/B\le5/2$, 1 ms and $120\pm\{1,.1,.01,.001\}$ s. At the closest pair, $\mu/\mu(L)$ lay in $[.2500063,.2500115]$.

The three settings $(x,a,p,j,c)$ in this check are $(1/8,7/8,3/8,7/8,1/8)$, $(11/16,7/8,7/16,9/16,3/8)$ and $(.84,.995,.995,.5625,1/8)$. All use $u=.45$ and $L=120$ s. The first three numerical columns give tick-lots per second. The final three divide by the synchronized rate.

| Setting | Mode | At 120 s | Both limits | At 300 s | Ratio at 119.999 s | Ratio at 120.001 s | Ratio at 300 s |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | maker | 0.00213247272985 | 0.000533118182462 | 0.00043999441877 | 0.250010703763 | 0.250006536953 | 0.206330619197 |
| 1 | taker | 0.0021742250287 | 0.000543556257176 | 0.000438367735909 | 0.250010491168 | 0.250006324361 | 0.201620223354 |
| 1 | mixed | 0.00338831105161 | 0.000847077762904 | 0.000701325666917 | 0.2500107317 | 0.250006564889 | 0.206983850135 |
| 2 | maker | 0.000486122236463 | 0.000121530559116 | 0.000108743250052 | 0.250011496642 | 0.250007329818 | 0.223695280519 |
| 2 | taker | 0.00643987341772 | 0.00160996835443 | 0.00132486637596 | 0.250010674608 | 0.250006507799 | 0.205728636267 |
| 2 | mixed | 0.00433987796477 | 0.00108496949119 | 0.000918180245336 | 0.250010934946 | 0.250006768132 | 0.211568217538 |
| 3 | maker | 0.0116835569892 | 0.00292088924731 | 0.00244168730555 | 0.250010816284 | 0.250006649472 | 0.20898492709 |
| 3 | taker | 0.00894726247987 | 0.00223681561997 | 0.00185207749923 | 0.250010729871 | 0.25000656306 | 0.206999347946 |
| 3 | mixed | 0.00896666143167 | 0.00224166535792 | 0.00187659410364 | 0.25001082952 | 0.250006662708 | 0.209285709954 |

#### What can a dealer learn about the anchor?

Compare the same [P1 book](environment.md#a-fixed-anchor-for-the-perpetual-mark) starting at 100 under fixed $A=95$ or 105 with equal weights. Opening width is drawn independently even on the first visit. The anchor is an observable contract field for E13. A local price-and-flow policy cannot distinguish the two initial histories. This restriction concerns its permitted inputs. The comparison fails if a rival can use a contract identifier or collateral term that reveals the anchor. Give every dealer the same operating credit, one-lot cap, quota, fees and actual price process, even allowing the spot filter to trade this perpetual directly. Set $j=a=1,c=.01$, $g=.08$ per tick-lot. Minimize $E\exp(-g\sum Y)$ from flat. Equal starting capital cancels by [T §11.1] [G3 p. 47].

First grant every rival the anchor **after one visit**. At each subsequent step define $I_n(z)$ as its least remaining exponential factor over $n$ visits, with $I_0=1$. At a given width an admissible menu produces two pairs $(d_s,k_s)$ of gain before the switch and ending lots in direction $y$. Index $s=1$ for a customer opposing $y$, $s=-1$ otherwise. For any continuation vector $V$, its conditional cost is
$$
\sum_{s=\pm1}p_s e^{-gd_s}[(1-u)V(k_s)+u e^{-2gBk_s}V(-k_s)],
\qquad (p_1,p_{-1})=(p,1-p).
$$
Minimize separately at each width with $V=I_{n-1}$, then average at weights $x,1-x$. For the first visit average each menu and its price-and-side reflection **before** minimizing. This enforces the common decision at the two possible anchors. For E13 insert its own orders in the same recursion, retaining its own continuation. Randomization cannot improve a finite minimum.

**Exhausting the orders.** From flat allow no ticket, either side, or both sides in either order. For a held lot allow only the inward side, one or two in a single ticket or two successive singles. All lots are committed before an execution is reported. At half-width $b$, include every passive tick from the same-side best to one tick before the opposite, plus a protected immediate execution there. More distant passive tickets cannot beat six prior lots. More generous immediate limits reach the same outside price. A passive order inside the spread that would self-match an opposing IOC invokes the common self-trade rule. A passive ticket beyond the best cannot affect the other order and only spends a message. Writing $l=2b+1$ gives $1+2l+2l^2$ choices from flat and $1+2l+l^2$ from each signed holding. In total the FIFO matcher checked 438 menus on both customer signs.

Each fixed menu's expected cost is affine separately in $x,p,u$ at fixed continuation. Start with ones. For E13 upper bounds take the componentwise maximum over the eight corners after evaluating the policy. For the informed continuation take the minimum over corners after optimizing menus. Positivity propagates the bounds. Use the same lower-bound procedure on reflected first decisions. On $.93\le x\le.97$, $.46\le p\le.50$, $.43\le u\le.46$, all execution prices remain in the same cell. Outward interval arithmetic at 45 decimal digits gives these bounds.

| Visits | Maker upper | Taker upper | Mixed upper | Rival lower |
|---:|---:|---:|---:|---:|
| 1 | .902783 | .855064 | .855159 | .993788 |
| 2 | .815584 | .733530 | .732239 | .817500 |

They also imply preference to staying flat at cost one. The actual gain transform of E13 at both anchors and all corners plus the central point agreed with these menu recursions within $1.89\times10^{-15}$ relatively in 270 comparisons over one through five visits. At $(x,u,p)=(.95,.45,.48)$ the informed-after-one rival overtakes maker on visit three and the other two on visit five.

**Learning from the tape.** Keep that central point. An enlarged rival with all order choices sees the actual signs but learns the true anchor only from the first mark switch. Before a switch let $d$ count sells minus buys. A sell has probability $p$ for $y=1$ and $1-p$ otherwise. Since switch probability is independent of direction, the posterior on $y=1$ is $p^d/(p^d+(1-p)^d)$. With $W_0=1$, enumerate both hidden signs and actual customers under this posterior. For actual sell indicator sign $s=1$ and buy $s=-1$, pre-switch cash $d_s$ and final signed physical lot $k_s$, average
$$
e^{-gd_s}[(1-u)W_{n-1}(k_s,d+s)+u e^{-2gByk_s}I_{n-1}(-yk_s)]
$$
before choosing the least cost at each observed width. The new observed mark after a switch determines the anchor as the average of the two marks. For identical destination pairs discard menus weakly worse in both cash outcomes, keeping 31 distinct choices across all widths and holdings.

The resulting optimal enlarged rival costs at visits 4, 5, 10 and 11 are .67829634, .56274678, .19678210 and .15803460. Its first win comes at five against maker and eleven against taker and mixed. For later horizons even waiting flat for a switch suffices. Append a fourth coordinate $Z_n=(1-u)Z_{n-1}+u I_{n-1}(0)$ with $Z_0=1$. At eleven $Z_{11}=.16004398$ is lower than each E13 cost. The largest coordinate ratio from ten to eleven on this augmented vector is below .803312. The smallest for E13 is above .849253. Positive homogeneous monotone recursions preserve those respective upper and lower ratio bounds. These comparisons quantify how quickly the informational premise can disappear. The enlarged competitor has more control choices than H04.

#### Checking the marked price profile

Across the active markets, compare the priced FIFO transitions with the event ledger above for clips one, two and three. The 27 kernels give 1,944 settlement paths and 3,888 closing outcomes before drawing the next width. The conditional transforms at $0,\pm.1$ agree within $10^{-11}$ absolutely. The largest relative error in nonzero stationary probabilities, single-clip mean and variance and two- and three-lot incremental means was below $9.11\times10^{-15}$. The flat start was transient in both larger taker cases. An independent timing check included 2,268 no-fill revaluations. Over 117 decision, fractional and relaxation horizons all regression coefficients agreed to $1.8\times10^{-14}$ absolutely. A further 429 checks evaluated precise quarter-period boundaries across 13 periods. Exact decimal expiry includes a customer at the deadline. Use twice the published flip probability directly in the forecast to preserve fee ties. A logarithm followed by an exponential can lose the equality at $u=1/8,B=9$ and a quarter-tick taker fee.

#### An independent check of both return laws

For 720 and 21,600 visits begin at $q=0,y=1$ with the first book narrow. In units of one eighth of a tick-lot, let $X$ accumulate anchor proceeds of 39 or 15 per passive fill and 30 per immediate fill, less one or three per ticket as specified by the setting. At the terminal state $z=qy$ the actual gain is $X-40z$. A change of zero is a nonloss. Propagate three rows of probabilities, one per $z$. For a branch $(i,j,v,p)$ from $i$ to $j$ with increment $v$ and probability $p$, add $p$ times row $i$ shifted by $v$ cells into the new row $j$. After the initial narrow book use both widths at their declared probabilities. At the end shift row $j$ by $-40j$ and sum over $j$. Divide gain by 160 for ROI. At the 5% cutoff use precisely the mass needed there to complete the lower 5%.

For a rare strict loss, apply the same positive shifts at a negative tilt $t$ chosen near the minimum growth rate for anchor cash. Write $r,h$ for the positive eigenvalue and right vector of $M_{ij}=\sum_{i\to j} p e^{tv}$. The ordinary branch probabilities become $p e^{tv} h_j/(rh_i)$. In the first narrow step use $p e^{tv} h_j/Z$ where $Z$ is the sum over this initial row. Multiplying the path weights cancels intermediate $h$ factors. Therefore from the tilted endpoint masses $D_j(k)$ the log probability of a strict loss over $n$ visits is
$$
\log Z+(n-1)\log r+\log\sum_{j=-1}^{1}\sum_{k<40j}D_j(k)e^{-tk}/h_j.
$$
Retain integer cells from the first to last with any state mass above $10^{-36}$ every 32 steps and at each requested horizon. In either pass the total discarded probability was below $2.16\times10^{-31}$. The omitted sum in the loss expression is bounded by the discarded probability times $\max_j e^{-t(40j-1)}/h_j$, since future transitions preserve mass. This gave less than $9.09\times10^{-30}$ of the retained sum before floating-point errors. The observed mass drift was below $2.50\times10^{-12}$.

Against the calculator across all 18 distributions, all 90 quantiles agreed exactly with the probability cutoffs more than $1.10\times10^{-7}$ from the adjacent cumulative probabilities. The largest relative discrepancy over mean, SD, skewness, excess kurtosis and worst-5% mean was below $8.20\times10^{-11}$. Absolute differences in strict log-loss probability stayed below $2.23\times10^{-11}$.

### Pricing continuing signed demand

Apply [E14](../easy/E14-quoting-ahead-of-continuing-child-order-flow.md) to [the two-window FIFO contract](environment.md#two-trading-windows-around-a-continuing-order). Measure gain in tick-lots $U$ and time in visits of length $L$. The earlier signed volume $V_{\rm tape}$ gives direction $y=\operatorname{sgn}V_{\rm tape}$ and strength $z=|V_{\rm tape}|/10$. In this derivation $V$ without a subscript denotes long-run variance per visit. The later child trades in direction $r$, with $E[ry\mid z]=\rho z$. This conditional **executable** move cannot be booked at entry. It pays only on a successful exit, possibly against a customer other than the original child. [T §7.8] [T §14.1] [arXiv:1102.5457 pp. 10–12]

The entry signal uses realized external volume. The first two signed groups are already settled, the renewed midpoint equals $S$, and the dealer had no live order. A raw match and its parent sweep are one observation for the volume sum. Forecast center $S+yd\rho z$ and common mark $S$ can differ even with constant standing depth. The early informed customer makes $E[ry\mid z,\text{passive fill}]$ smaller than the unconditional forecast. The calculation below weights the actual gain by that joint event. [T §7.5] [T §15.5] [arXiv:1409.2618 pp. 4–6, 22]

#### Mode switches under continuing signed demand

Use tick-lot units and take $c=\xi=1/8$, $d=8$, $j=\rho=7/8$. Use M, T, X for maker, taker, mixed and write $\langle\cdot\rangle$ for the mean over the two strengths $z=1,4/5$. Conditional on $z$, let $h_z=(1+\rho z)/2$, $f_z$ be opening probability and $g_z$ be the mean of $ry$ times the opening indicator from flat. Put $B_z$ equal to the submission bill and $e_z$ equal to the opening cost on a fill. Maker posts at both strengths. Taker crosses on strong and skips weak. Mixed crosses on strong and posts on weak.

| Action | $B_z$ | $e_z$ | $f_z$ | $g_z$ |
|---|---:|---:|---:|---:|
| Skip | 0 | 0 | 0 | 0 |
| Cross | $c$ | $5/4$ | 1 | $\rho z$ |
| Post | $c$ | $1/8$ | $a(1-\xi h_z)$ | $a(\rho z-\xi h_z)$ |

Indeed the two joint masses of a passive opening with $ry=\pm1$ are $ah_z(1-\xi)$ and $a(1-h_z)$. Each opening fill commits the account to an exit ticket in the next window of the same visit. Set $A_z=B_z+e_z+c$, exit execution cost $b=1/8$ for maker and $5/4$ otherwise. For a carried position the next child has mean zero against either sign. Let $I$ indicate a held lot at start, $I'$ at end. Conditional on $I=i$, write $u_i,s_i,L_i$ for the means of $Y,Y^2,Y(I'-I)$ respectively, where $Y$ is actual gain. A fresh fill gives $Y=-A_z+yW+J(dry-b)$, $J$ the exit indicator, with independent noise variance two. A miss gives $-B_z$. For a carried lot replace $A_z$ by $c$ and $y$ by the old lot sign. Thus
$$
\begin{aligned}
u_0&=\langle-B_z(1-f_z)-A_z f_z+j(dg_z-bf_z)\rangle,& u_1&=-c-jb,\\
s_0&=\langle B_z^2(1-f_z)+(A_z^2+2)f_z
+j[(d^2+b^2+2A_z b)f_z-2d(A_z+b)g_z]\rangle,&
s_1&=2+c^2+j(d^2+b^2+2cb),\\
L_0&=-(1-j)\langle A_zf_z\rangle,& L_1&=j(c+b).
\end{aligned}
$$
Flat changes to held with probability $(1-j)F$ where $F=\langle f_z\rangle$. Held changes to flat with probability $j$. Set $D=j+(1-j)F$, $\pi=(j,(1-j)F)/D$, $m=\pi u$ and $v=(u_1-u_0)/D$. In either row the conditional mean of $Y+v(I'-I)$ is $m$. The centered corrected increments have zero cross moments by successive conditioning. The cumulative correction is bounded, hence its contribution to variance per visit vanishes. Since $E[(I'-I)^2]=2j\pi_1$, the variance rate per visit is
$$
V=\pi s-m^2+2v\pi L+2v^2j\pi_1.
$$
Independent noise on occupied positions gives $V>0$ whenever $F>0$. At $a=0$ maker from flat loses the ticket cost deterministically.

For M, T, X respectively the means are $(157033a-4480)/(4(1137a+8960))$, $47/30$, $5(5017a+5792)/(8(143a+2400))$. Compare only profitable modes. With $P=Dm$ linear or constant and $Q=D^3 V$ at most cubic, the sign for $i$ against $k$ is that of $C=P_i^2D_iQ_k-P_k^2D_kQ_i$. Let $a_0=4480/157033$ when maker participates and zero otherwise. Expand $(1+t)^{\deg C}C((a_0+t)/(1+t))$. The coefficient signs in ascending order give a unique positive root in each case. Dividing by $t$ raised to the first power of the second sign group makes the expression strictly monotone, with opposite signs at the two ends.

| Pair | Signs | Tie in $a$ |
|---|---|---:|
| M vs T | --++ | .4339643173074727 |
| M vs X | ----+++ | .4911750183628299 |
| T vs X | +--- | .1678616301220042 |

Taker leads up to the T–X tie, mixed to the M–X tie and maker thereafter. At each switch the two leaders tie. Mixed is already ahead when maker overtakes taker.

**Independent check.** Enumerate all three signed positions, both signs of both outside prints, child side, pre-child fill, noise and exit acceptance. Write $K_n$ for the transition matrix weighted by $Y^n$, $w$ for the stationary row of $K_0$. Differentiating the eigenvalue equation at zero with $w$-normalized right vector gives $\lambda'=wK_1\mathbf1$, $h=(I-K_0+\mathbf1w)^{-1}(K_1\mathbf1-\lambda'\mathbf1)$, $\lambda''=w(K_2\mathbf1+2K_1h)$. Compare $\lambda'$, $\lambda''-(\lambda')^2$ and the resulting Sharpe per square root of a visit with the formulas. Test $a=i/32$ for $i=1,\ldots,32$, the three roots and $10^{-7}$ on each side. In 123 cases per statistic maximum relative discrepancies were below $4.56,6.44,7.67$ times $10^{-15}$ respectively. Each pair changed sign as predicted and the largest absolute tie discrepancy was below $7.22\times10^{-16}$.

#### How the volume signal reacts to higher costs

Start flat before the print signs are drawn. Count visits up to the next flat opening. Let $F$ be entry probability, $G$ the unconditional expected product of the entry indicator, side and child sign, $B$ the expected entry cost against the old mark including execution fees, and $N$ the expected number of entry tickets. Let $b$ be the cost of one successful exit against the repriced center and $j$ its admission probability. An entry buys one exit attempt immediately. Further attempts have fresh fair child signs, hence no expected displacement gain. The expected number of attempts including the first is $1/j$ per entry. The cash and duration of this return to flat therefore have means
$$
R=8jG-B-bF-c(N+F/j),\qquad H=1+F(1-j)/j.
$$
Here $8$ is the illustrative displacement in ticks. Each visit starting flat generates one such cycle, so flat probability is $1/H$ and edge per visit is $R/H$. This proof also works at $F=0$, when a missed ticket still costs $c$.

**Reconciling cash channels.** Let $I_0$ be immediate opening probability from flat and $b_T$ the indicator for an immediate reduction policy. Each such execution costs one tick of spread. The expected numbers of aggressive and passive executions per visit are $n_T=(I_0+b_T F)/H$ and $n_M=2F/H-n_T$. In tick-lots the spread channel gives $-n_T$, fees give $-f_T n_T-f_M n_M$ and messages give $-c(N+F/j)/H$. The only nonzero mean remaining is local execution relative to the common mark, $jdG/H$. Indeed the later displacement has mean zero on a previously rejected lot. Independent news reprices every occupied lot with zero conditional mean. Each other channel vanishes on every path. Comparing with stationary probability times each actual cash column gave maximum absolute discrepancy below $9.55\cdot10^{-15}$ tick-lots over all nine active profiles.

In a fixed price cell $R,H$ are affine in each of $a,\xi,c$ separately. For the arrival, informed probability or ticket price $x$, the elasticity is $[R-R(0)]/R-[H-H(0)]/H$. Check the zero of $R$ against the allowed input interval. For $c$ the zero is $c+R/(N+F/j)$ when the ticket count is positive. At the illustrative settings only maker has an arrival or incidence break. The arrival threshold is $4480/157033$. The informed thresholds in order of increasing arrival are $18456/26455,5848/7215,22296/26455$.

Raise both per-share fees by $\delta$ ticks. Successful returns pay two execution fees, giving slope $-2F/H$ per visit inside a price cell. Weak passive entries lose priority above $19/40$. Strong immediate entries end above $3/4$. Mixed then reverts to passive entry while still paying for an immediate exit. The strong passive entry loses priority above $15/8$. A join cannot reach the one-lot customer. Maker and mixed then lose one ticket each visit from flat. Taker is already inactive. Each equality keeps the action from the lower-fee cell.

| Early arrival | Maker profitable $\delta$ | Taker profitable $\delta$ | Mixed profitable $\delta$ |
|---|---|---|---|
| $1/8$ | $[0,10601/6328)$ | $[0,3/4]$ | $[0,14083/12656)$ |
| $3/8$ | $[0,15/8]$ | $[0,3/4]$ | $[0,70921/37968)$ |
| $7/8$ | $[0,15/8]$ | $[0,3/4]$ | $[0,15/8]$ |

A fee increase can raise edge at a switch. With arrival $7/8$, mixed earns .80833333 at $\delta=.75$ and .97634197 in the right limit. The change to a passive entry more than pays for the misses. On the other two markets the same switch cuts edge.

Across 381 distinct FIFO kernels, the return calculation using rational arithmetic reproduced mean gain per visit to absolute error below $3.96\times10^{-15}$ and relative error below $9.54\times10^{-8}$ for nonzero means. Test each of the nine profiles at the three fee cutoffs and at $59/40,23/8$ where a missed quote moves deeper. Also use offsets $\pm10^{-7}$ at each cutoff and each of 18 smooth zero checks, counting the same maker arrival threshold once per preset. Each smooth zero changed sign. For each of 36 elasticities use relative offsets $\pm h$ with $h=2^{-11}$. Writing $m$ for mean per visit and $p$ for stationary flat probability, the exact central identity is
$$
E_x=\frac{m_+-m_-}{2hm}\,\frac{p^2}{p_+p_-}.
$$
Indeed the difference of two affine ratios has denominator $H_+H_-$ instead of $H^2$. All nonzero elasticities agreed within $1.48\times10^{-11}$ relatively. The two zero taker sensitivities follow directly from the absence of passive entry. The largest measured absolute residual there was below $2\times10^{-12}$.

#### Inventory and decision spacing for continuing flow

At the entry decision the signed holding is independent of the renewed sign pair. From flat the two directions each receive probability $(1-j)F/2$ of ending occupied. Each occupied direction holds with probability $1-j$, otherwise it returns to flat. Averaging over the four fresh pairs at the next visit eliminates all other nonzero eigenvalues. The signed contrast has eigenvalue $1-j$, the centered nonzero indicator has eigenvalue $(1-j)(1-F)$, so $\tau=-L/\log(1-j)$ when $0<j<1$ and all signs are reachable. The folded wealth calculation alone loses this slowest mode.

Set $H_q=\pi_1$, $I_0$ the immediate-entry probability from flat, $b_T=1$ in taker and mixed and zero otherwise. Over six slots starting at the decision, initial holdings contribute $6H_q$ slot-lots. Each new opening adds 5.25 slots, plus half a slot if immediate. Each reduction subtracts $3.25+.5b_T$ slots. In stationarity their counts agree. The mass at either nonzero sign is $O/2$, where
$$
O=H_q+\pi_0\,[I_0/2+(2-b_T/2)F]/6 .
$$
Balance also implies $2\pi_0 F$ expected executed lots. One additional requested lot changes no ticket at the funded cap.

For the regression start at a stationary entry decision. Both $\tau=57.70780164$ s and $L$ include one independent common news draw at +35 s. Conditional on that draw the signed position has zero mean by reflection. Every other gain uses only distances from the current mark, so its conditional mean is constant. The three distinct news values identify $\beta=\Gamma=0$ at both horizons. Before news the design is singular. From the *fixed* flat start after two buys instead, mean signed exposure to this news is $a(1-15\xi/16)$ in maker and one otherwise. This is the slope for that start. The curvature is still zero. These horizon statements use the illustrative clocks and admission probability.

**Physical checks.** Across nine active cases, twelve states and 36 physical outcomes, use reference levels 77, 100 and 137, and extra lags of 0 and 10 s at both submissions. In 23,328 visits all 5,184 maker and 9,396 taker fills matched the tape. The 10,044 rejected reductions all paid. Every ledger channel and total reconciled exactly. Carrying the account, notices, book and clock across 3,888 visits plus 2,250 visits establishing their initial positions also gave the same balances as the translated kernel. This stress test included nonpositive marks and 5,205 negative equity starts on operating credit. Accruing holding time to each fill gave maximum absolute occupancy error below $2.45\cdot10^{-15}$. The phase relaxation discrepancy was below $3.56\cdot10^{-14}$ s. Ninety stationary regressions from +35 to +120 s including both sides of the release decision and the effect boundaries gave absolute slope and curvature below $8.1\cdot10^{-15}$. All 18 fixed-start slope and curvature checks agreed exactly.

**Paired timers.** Hold the market fixed. Align the first timer with the entry receipt. For rational $\Delta/L=A/B$ in lowest terms, the first following timer at receipt $i$ has lag $L[(-iB)\bmod A]/B$. The residues are a permutation over $A$ visits. Admit both calls if this lag is at most $L/12$ and neither otherwise. The first eligible call can submit just before the customer, including an exact tie. Schedule the second call two slots after the first even when no new lot was opened. Empty entry instructions alone do not suppress the second call.

Thus $K=\min(A,1+\lfloor B/12\rfloor)$ visits are served, with mean served lag $\bar\ell=60(K-1)/B$ seconds. Put $f=K/A$. Deleting skips preserves the sequence law of attended visits. The held position is unchanged on a skip but it still earns independent news. Conditional on the attended path these omitted increments have zero mean and add variance two each time a lot is held. Attendance is deterministic. In tick-lots per visit, the resulting mean and variance rate are $fm$ and $fV+2(1-f)H_q$. The mean time advantage of a served IOC over a passive fill is $10-\bar\ell$ seconds. Hence the calendar occupied fraction is
$$
H_q+f\pi_0[I_0(10-\bar\ell)+F(40-b_T(10-\bar\ell))]/120 .
$$

Distinct rational spacings converging to $L$ have unbounded denominators, so $f\to1/12$ on either side, compared with one at $L$. For example at 119.999 and 120.001 s the ratios are $10001/119999$ and $10001/120001$. At 300 s the ratio is $1/5$. Since $f\ge\min(1,10/\Delta)\ge1/30$ through 300 s there is no break. Moving the timer origin can remove every opportunity.

For positive means rank modes by increasing $[V+2H_q r_f]/m^2$, $r_f=(1-f)/f$. Differences are affine in $r_f\in[0,29]$. The endpoint values in each row preserve their ordering throughout.

| Service | Descending Sharpe | Scores at 0 | Scores at 29 |
|---|---|---|---|
| Sparse | taker, mixed, maker | 7.05513, 7.20499, 37.82122 | 8.63050, 8.75475, 43.05224 |
| Occasional | mixed, taker, maker | 6.40219, 7.05513, 8.42178 | 7.72395, 8.63050, 9.67643 |
| Frequent | maker, mixed, taker | 3.11231, 5.22897, 7.05513 | 3.63248, 6.26014, 8.63050 |

The clock check uses 220 distinct spacings including every reduced $A,B\le20$ with $A/B\le5/2$, 1 ms and offsets around 10, 110, 120 and 130 seconds. Counting 601,901 visits found 62,538 attended and 17 timing ties. The separate 6,480 FIFO replays at lags 0, 5, 9.999, 10 seconds and skips included 810 fills at the exact cutoff. Multiplying chronological signed-position matrices and differentiating twice gave 1,980 comparisons across modes, arrival laws and spacings. Maximum relative discrepancies for mean, calendar mass and variance were below $7.90\cdot10^{-16},4.41\cdot10^{-15},7.49\cdot10^{-13}$ respectively.

#### Checking both return horizons for continuing demand

Begin flat after the nine-lot and one-lot buys. For 720 or 21,600 visits let $X$ accumulate actual gain in eighths of a tick-lot. Write $s,t$ for the two print signs, $r$ for the child sign and $W$ for the independent news move in eighths. After the fixed first pair average over four equally likely pairs at each visit. With $a$ the arrival probability, a passive entry fills with probability $a(1-\mathbf1_{r=s}/8)$ conditional on the signs. Immediate entry occurs on agreeing signs in taker and mixed. Taker otherwise skips. Maker posts throughout and mixed posts on disagreement, all subject to starting flat.

The integer contribution is $-11$ on immediate entry, $-2$ on a passive fill, $-1$ on a passive miss and zero with no entry ticket. For the resulting signed position $q\ne0$, including an old lot, add $qW-1$ for revaluation and the reduction ticket. If accepted add $64qr-b$ and clear the lot, where $b=1$ in maker and $10$ otherwise. The displacement affects only an executed exit. Flip all signs and news together to see why both carried signs give the same joint law of gain and next occupancy before drawing fresh prints. This reduction applies to wealth. It need not preserve the signed inventory decay.

Propagate two rows, flat and occupied. Each branch $(i,j,v,p)$ adds $p$ times row $i$ shifted by $v$ cells into new row $j$. Sum the endpoint rows and divide the integer coordinate by 160 for ROI. At the 5% quantile include only the mass required there to reach 5%. The three taker laws coincide because early arrivals cannot change either immediate entry or abstention. Both initial and subsequent branch lists agreed exactly across arrival settings.

For strict loss use the [same tilted recursion](#an-independent-check-of-both-return-laws). Let $\lambda,h$ be the positive eigenpair of the regular matrix with entries $\sum_{i\to j}p e^{uv}$ for $u<0$ near minimum growth. Shift with weights $p e^{uv}h_j/(\lambda h_i)$ and in the first step $p e^{uv}h_j/Z$ with $Z$ normalizing the fixed first row. Intermediate factors cancel. Writing $D_j(k)$ for the tilted endpoint probabilities gives
$$
\log P(X<0)=\log Z+(n-1)\log\lambda+\log\sum_j\sum_{k<0} D_j(k)e^{-uk}/h_j.
$$
Every 32 steps and at the two horizons retain the interval from the first to the last cell with either row above $10^{-36}$. Total discarded mass was below $2.70\times10^{-31}$ in either pass. Since $k\le-1$, multiplying discarded tilted mass by $\max_j e^u/h_j$ bounds the omitted sum before rounding. It was under $5.46\times10^{-29}$ of the retained sum. Observed mass drift was below $2.60\times10^{-12}$.

Across the 18 distributions the largest total variation and cumulative probability differences from the calculator's ordinary lattice inversions were below $5.13\times10^{-12}$ and $3.42\times10^{-12}$. All 90 quantiles agreed exactly with adjacent cumulative margins above $5.33\times10^{-8}$. Relative discrepancies across mean, SD, skewness, excess and signed shortfall stayed below $4.25\times10^{-10}$. The sparse one-day maker loss probability near $3.5651\times10^{-6}$ differed by less than $5.67\times10^{-14}$ absolutely, or $1.59\times10^{-8}$ in its log. The other 17 log losses, computed by the calculator with an endpoint tilt, differed by less than $1.41\times10^{-11}$ even for the frequent maker month near $-3126.10$. These are numerical comparisons on the stated service.

#### Numerical checks for continuing signed demand

The position and last two signs give twelve opening states. The physical matrix sums the actual $Y$ on each branch with factor $e^{\theta UY}$ and attaches four equally likely new pairs after settlement. The active chain can return to flat, remain flat, or finish with either sign. It is irreducible with self-loops. At each active market, from flat and two agreeing signs, repeating a successful entry and offset on favorable or unfavorable children gives both positive and negative linear-growth paths. The transform is finite on the whole real line. The nonconstant bounded news and these cycles give strictly positive asymptotic variance near zero and the two interior tail calculations at positive edge. Intermediate marked gains within a single cycle are bounded in absolute value by $10.5U$ in maker and $12.75U$ otherwise. Sampling on the finer clock can shift a drawdown by at most twice such a bound, preserving its exponent. [Loss and drawdown conventions](#conventions-that-affect-comparisons)

With positive variance and a smooth ticket perturbation through zero edge, expanding $\Lambda$ at zero gives minimizing tilt $-\mu/c_2+O(\mu^2)$ and negative root $-2\mu/c_2+O(\mu^2)$. The second follows by dividing the zero equation by its nonzero argument. This gives the stated small-edge orders. The actual calculations use the full transform. At fixed dimensionless inputs and clock scaled by $L$, each per-second cumulant of order $k$ is its per-visit coefficient times $U^k/L$. Nonzero higher cumulants therefore give signed times of order $L$. The finite-state eigenvalue expansion contributes only bounded endpoint terms to fixed-start cumulants. Normalizing by the resulting standard deviation gives the quantile orders from convergence to a standard normal, with uniform integrability for the lower tail from the bounded normalized second moment. The central median has zero limiting standardized displacement. [Accuracy of a numerical profile](#accuracy-of-a-numerical-profile)

For all nine active profiles, integrating the logarithm of the isolated eigenvalue on circles of radii .012 and .018 per tick-lot with 96 nodes agreed with the first four cumulants within $1.10\cdot10^{-9}$ relatively. Across all 33 cases the eight-visit means and eight transforms at $\theta U=\pm.01,\pm.02,\pm.03,\pm.04$ passed from the fixed start. The largest discrepancy was 2.117 standard errors or less with seed 140061 and 65,536 paths per active case. The idle laws are constant and used 64 paths each. The separate 117 checks of the mean and nine each of variance, larger requested clip, calendar occupancy and relaxation had maximum relative discrepancy below $9.49\cdot10^{-12}$.

For 23 slot lengths and both signs across modes, 828 valid views passed, 7,176 invalid views were withheld and 138 of 276 visits used last-instant submission at both calls. The cases include stale image dates, a private execution during the measurement window, duplicate groups and one floating-point step on either side of the admissible time. The two protected order decisions have separate timing checks. The second call took at most .105 ms across 6,912 tests on this machine. These are checks of the reference implementation under the illustrated delivery guarantee.

#### What is the earlier signed volume worth?

Start flat at equal capital. Compare one full service before either early sign is drawn at $g=.04$ per tick-lot, minimizing $E\exp(-gY)$ for actual marked gain $Y$. Each sign is independently fair, $(n_1,n_2)=(9,1)$, $d=8,c=.125$. Let competitors see the last sign, gross turnover in lots, the renewed outside book and all independent history. Require these entry statistics together to leave the first sign fair and to preserve the downstream law given both signs. Limit both accounts to one ticket per window, live at most through its cutoff. Neither can send a conditional instruction or trade before the first window. At entry allow abstention or a lot of either sign in either role. At exit give a rival full observation of the child, position and news before it decides whether or how to offset. The admission coin is still unknown. A rival can use the same price and quantity choices as E14. [T §11.1] [G3 p. 47]

For entry direction $e$ and child sign $r$ write $p=P(er=1)$. Conditional on equal early signs or opposite early signs, E14 has respectively $p_s=(1+\rho)/2$ and $p_w=(1+.8\rho)/2$. The two cases are equiprobable. A rival choosing the last sign or its reverse gets $p=(1\pm.1\rho)/2$ by averaging over the missing sign. The choices include any action based on the latest sign, an independent flag or unsigned turnover in lots. If a competitor also uses the earlier signed volume or any signal about the first sign, this comparison need not hold.

Use $b^{\rm exec}_M=.125,b^{\rm exec}_T=1.25$ for total execution cost against each window's center, including crossing. Let $t=e^{gc}$ and $Z=(1+\cosh(2g))/2$ be the independent news transform. Set $H=B=1$ initially. The exit factor in role $h$ and the complete risk of entry role $k$ are
$$
C_\sigma(h)=t[(1-j)H+j e^{-g(\sigma d-b^{\rm exec}_h)}],\qquad
R_k(p;L,B)=t\sum_{\sigma=\pm1}p_\sigma[(1-\alpha_{k\sigma})B+\alpha_{k\sigma}Ze^{gb^{\rm exec}_k} L_\sigma],
$$
where $p_+=p,p_-=1-p$, $\alpha_{T\pm}=1$, $\alpha_{M+}=a(1-\xi)$ and $\alpha_{M-}=a$. This conditions first on $er$ and then on actual execution. There is no child-induced gain without the exit. Rejection still costs a message and leaves the lot exposed to news.

Write $R_{kh}(p)=R_k(p;C(h),1)$. On both boxes below $d\rho\ge6.25$ and $5.125\le.8d\rho<6.25$, so the three E14 costs are
$$
R_{MM}((p_s+p_w)/2),\quad [R_{TT}(p_s)+1]/2,\quad [R_{TT}(p_s)+R_{MT}(p_w)]/2.
$$
A post one tick behind the midpoint cannot beat prior lots. A more aggressive passive tick would cross. All crossing orders reach the same outside level. From a held lot an admitted passive offset is cheapest and always executes. Therefore the rival uses $L_\sigma=\min(H,C_\sigma(M))$, taking the passive offset when $er=+1$ and holding otherwise. Its minimum is over $B$ and the four values $R_k((1\pm.1\rho)/2;L,B)$. Randomizing cannot improve this minimum.

| Box | $\rho$ | $a$ | $\xi$ | $j$ | Minimum rival cost less maker, taker, mixed cost, each rounded down |
|---|---|---|---|---|---|
| Frequent offsets | .875–.93 | .625–.75 | .05–.15 | .85–.90 | .0031859, −.0229559, .0054644 |
| Intermittent offsets | .90–.93 | .38–.42 | .10–.15 | .48–.52 | .0052471, .0014276, .0090165 |

Every fixed rival alternative minus a particular E14 cost is affine separately in $\rho,a,\xi,j$. Repeated linear interpolation thus bounds each difference below by its smallest value at the sixteen corners. All 240 comparisons per box used 50-digit outward interval arithmetic. At $(\rho,a,\xi,j)=(.9,.65,.1,.875)$ the four risks in maker, taker, mixed and best rival order are $.90577172,.93759077,.90875051,.92407885$. At $(.915,.4,.125,.5)$ they are $.97222429,.97658783,.96905538,.98222258$. The lower admission probability weakens the benefit of waiting to see which offsets pay.

**If a fresh late opening is allowed.** At the first example a rival waiting flat and trading against the shifted book at its midpoint earns a risk factor of .76739265. This beats all three. For a separate inventory-sensitive criterion, use $E\exp[-g(Y-7q_{end}^2)]$ in both accounts and allow one late lot of either sign from flat. The seven-tick stress allowance enters this comparison only. It changes no cash flow. [T §14.1] [T §11.1] [G3 p. 47]

Now $H=e^{7g}$ for residual inventory. A favorable late opening has value $B=t[1-j+j e^{-g(d-b^{\rm exec}_M-7)}]<1$ for the rival, including after a missed entry. E14 still leaves a flat account idle at the second window. From a held lot the rival keeps the previous rule because $C_+(M)<H<C_-(M)$. Repeating the corner calculation on the frequent-offset box gives lower bounds $.0264394,.0057078,.0146007$ on the three advantages. At its example the four risks are $.93004968,.95906954,.94242832,.97476641$.

**Physical check.** Enumerate both signs of each early order and child, three possible customer sequences, three independent news outcomes and both admissions. Run the E14 policy and the shared FIFO matcher at each distinct continuation parameter. For rivals submit each possible opening action in turn, match the two actual windows and minimize over late tickets after averaging admission. Reweight the branch ledgers independently using the two parent-selection probabilities and the fair fresh sign. Across both boxes and the additional inventory test, corners and examples, all 408 expected loss factors agreed to within $2.70\times10^{-16}$ relatively. This test concerns one round from flat. A rejected exit can leave inventory at the next round.

**Limits of the information comparison.** At entry require the first early sign to remain conditionally fair given all rival inputs jointly. The other observation fields on the six pairs at fixed final sign and market agree after removing raw and grouped trades. E09 keeps the final sign. E12 can have a flag independent of the pair. E19 has no lot yet from which to accumulate disposal volume. On this market the actual E09 and E12 abstained on all 36 flat opening observations across modes. Optimizing over the larger menu above gives each a stronger opponent's result. This comparison is between forecasts under their stated inputs. Both public prints are accessible.

In particular gross *lot* turnover is ten. Gross *cash* turnover is $N=10S+9s_1+s_2$, revealing $s_1$ even without aggressor labels. An immediate entry in direction $e=\operatorname{sgn}(N-10S)$ followed by a passive reduction only if $er=1$ gains
$$
Y=eW-1.375+\mathbf1_{er=1}(7.875J-.125).
$$
Over 720 actual FIFO branches at the two examples and three presets this formula matched every gain and residual holding. The first two unpenalized risks are .83546394 and .93205921. Each beats all three policies. A partial tape, an updated sign estimator or a volume-weighted average price can also reveal the missing trade. The test above grants none of those extra forecasts.

A small amount of information can be allowed explicitly. If $u$ is the conditional probability of a first buy given the rival's inputs including the final sign, each fixed entry and best subsequent reduction has risk affine in $u$. Assume the same downstream law conditional on both signs. The minimum over tickets is concave, hence above the chord on $[.5-\epsilon,.5+\epsilon]$. Since $E[u\mid s_2]=.5$, average the two endpoint minima for a lower bound. For each pair of endpoint actions this average is separately affine in the four box coordinates, so the same corner argument applies. A 40-digit check gave unchanged minimum gaps at $\epsilon=.025$. At $\epsilon=.1$ some signs reverse. For instance the intermittent box has taker advantage as low as $-.0019274$.

#### How long is the earlier volume useful?

Use the same late reduce-only window, allowing abstention. The cost labels $b^{\rm exec}_M,b^{\rm exec}_T$ in this comparison denote all-in execution costs relative to the current midpoint. Carry the actual lot after a rejection or a deliberate hold. Keep the opening book renewed, one signed lot of headroom in each direction from flat, one ticket per window, the same fees and news, and the same information restriction at each new entry. The competitor can use past history and the remaining horizon. Earlier marks translate the whole price grid. The operating credit and independent new signs leave no other state needed. [T §11.1] [T §14.1]

Let $v=(B,H)$ give continuation risks from flat and either held sign, before the next two signs. Reflection equates the two held values. Start with $(1,1)$. In the one-visit formulas multiply the admitted term in $C_\sigma(h)$ by $B$, use $H$ for a rejected or forgone exit and $B$ for any flat continuation. Set $L_\sigma=C_\sigma(h)$ with E14's exit role, or $L_\sigma=\min(H,C_\sigma(M))$ for the rival. Use the same flat-entry risks with those continuation values, replacing the taker's skipped weak entry by $B$. E14's held row equals $Z(L_++L_-)/2$. The old signed lot still earns news even if the dealer sends no new order.

For the rival holding $q=\pm1$, put $\sigma=qr$ for child sign $r$ and $b_\sigma=\alpha_{M,-\sigma}$. Given the last sign, the probability of $\sigma=+1$ is $(1\pm.1\rho)/2$, according to its agreement with $q$. Use this probability to average each of the following four costs before taking their minimum.

$$
ZL_\sigma,\quad
t[b_\sigma e^{gb^{\rm exec}_M}B+(1-b_\sigma)ZL_\sigma],\quad
te^{gb^{\rm exec}_T}B,\quad
te^{2gb^{\rm exec}_T}ZL_{-\sigma}.
$$

These are holding, posting inward, crossing to flat and crossing through flat to the opposite bound. A passive order can fill only one incoming lot on that side, even with size two. Average the two conditional minima with equal weight. The reversal can be omitted when only one lot per ticket is allowed. Including it gives a stronger competitor. Cash already earned multiplies every remaining risk by the same positive factor. Thus iterating the two-row operator $T$ computes minimum rival risk even with history dependence. [The cumulative-risk comparison](#does-the-advantage-last-when-the-dealer-carries-inventory)

**Preference at every positive horizon from flat.** Each operator preserves order and positive scaling. For E14 take $x=(1,h)$ with $h\ge1$ and $Tx\le b x$. For the rival take $x=(1,h)$ with $h\le1$ and $Tx\ge b x$. Induction bounds the respective flat risks after $n$ visits above and below by $b^n$. The following inequalities therefore suffice. The parameter columns give closed intervals in $(\rho,a,\xi,j)$ order. Each mode entry is $(h,b)$.

| Parameter ranges | Maker upper bound | Mixed upper bound | Rival lower bound |
|---|---|---|---|
| .92–.93, .74–.75, .05–.06, .895–.90 | (1.207, .89460) | — | (.957, .89656) |
| .95–.97, .85–.90, .05–.12, .98–.99 | (1.25, .85451) | (1.277, .87459) | (.979, .87692) |

In both boxes the strong reservation crosses and the weak one permits an improving post only. The original role restrictions still apply. Every fixed action plan including each contingent exit gives a row affine in each parameter separately. A lower bound on the minimum at all corners bounds every rival plan at every corner, hence throughout by interpolation. The E14 upper bounds extend the same way. Since its $b<1$, convexity also gives expected cumulative gain at least $-n\log(b)/g$.

**Where the ranking reverses.** At $(.9,.65,.1,.875)$ maker beats the best restricted rival on visits 1–2 and mixed only on visit 1. Taker loses immediately and at the next horizon. On visit 2 the maker and rival risks are .83176576 and .83233552. By visit 3 they are .76423943 and .74898550. At $(.915,.4,.125,.5)$ all three win only at the first horizon. By visit 2 their costs are .95657821, .97583513 and .97140544 in maker, taker and mixed order against .92969016. The rival can leave an unfavourable lot untraded and wait for a later offset.

For each of those last comparisons the rival's largest component ratio $v_n/v_{n-1}$ is below .89987 and .94652 respectively. E14's smallest across modes exceeds .91881 and .98390. Multiplying each inequality forward by its own order-preserving homogeneous operator proves every later horizon loses. These reversals already occur with one-lot entries only. Through the stated cutoffs the rival takes in the last direction from flat except on the final visit of the second example, where it posts in that direction. It holds any earlier lot at entry and posts the offset only when $qr=1$.

Checks used 50-digit outward rounding at all 16 corners of each box and at both examples. The shared FIFO calculator settled 5,184 E14 and 6,480 rival histories, including both starting signs and a genuine two-lot crossing. Independent parent-mixture weights and conditional minimization reproduced all 300 signed-state costs to relative error below $2.86\times10^{-16}$. A further 15 signed-state checks of the displayed single-lot rival through the separation horizons agreed with the stronger minimum within $1.36\times10^{-16}$ relatively.

### When the contract mark lies through the opposite quote

Use [independent local visits](environment.md#two-local-executions-against-a-moving-mark) with [E15](../easy/E15-trading-a-local-concession-against-the-published-contract-mark.md#4-policy). Profit comes from paid local orders. The mark can move in either direction over a position's life. Work in tick-lots per one-second visit. Write $I$ for starting occupancy, $I'$ for ending occupancy and $q'$ for the signed lot at the terminal mark move. A held lot can only close. Both signs have the same law of $(I',G)$ given $I$, with $G$ the net cash gain marked before the final independent move. [T §1.6] [T §2.5] [T §14.1]

**What a ticket buys.** Let $\omega_a$ be the probability of the contra gap $a=4,1,0$. From flat consider mass $w_{0a}=\omega_a\mathbf1_{a>0}$ because the entry test requires a full tick. From a held lot consider $w_{1a}=\omega_a/2$ since only the opposing sign is eligible. At gap four, taker and mixed can cross, earning $A=4-3/8=29/8$ with fill probability $f=1$. At one tick even a gross buy concession of one fails the $3/4+3/8$ test. Skip gaps zero and one entirely in taker. For every other admitted ticket, the passive price is one tick back from the contra. Even at zero gap this tick meets the $3/4$ net reserve after the $1/8$ maker fee. It leads all six old lots. An incoming order of the right sign executes at that price. Thus $A=a+7/8$ and $f=p$ on passive submissions. The official mark never supplies a counterparty. [G2 pp. 23–24] [arXiv:1806.05849 pp. 5–9]

In each row $i=0,1$, sum over submitted gaps only. The cash amount is $A-c$ on execution, $-c$ on a missed ticket and zero on abstention. Write
$$
(n_i,r_i,g_i,s_i,\ell_i)
 =\sum_a w_{ia}\big(1,f,fA-c,f(A-c)^2+(1-f)c^2,f(A-c)\big).
$$
These are expected tickets, probability of changing occupancy, mean cash, second raw moment and expected cash on filled branches alone. The opening and closing probabilities $u=r_0,v=r_1$ are

| Mode | $u$ | $v$ | $n_0,n_1$ |
|---|---:|---:|---:|
| maker | $(1-y)p$ | $p/2$ | $1-y,1/2$ |
| taker | $x$ | $x/2$ | $x,x/2$ |
| mixed | $x+(1-x-y)p$ | $(x+(1-x)p)/2$ | $1-y,1/2$ |

**When inventory changes.** Put $d=u+v$ and $h=u/d$. Balance gives entry and exit rates $(1-h)u=hv$, with symmetric opening signs. Thus endpoint probabilities at $-1,0,1$ are $h/2,1-h,h/2$. Occupancy deviations contract by $1-d$. The signed position contracts by $1-v$ because an exit goes to zero. Since $u\le2v\le1$ we have $|1-d|\le1-v$. Relaxation takes $-1/\log(1-v)$ seconds. As $v$ tends to zero this is asymptotic to $1/v$. The two-state reduction alone would miss that slow direction. [Inventory clocks](#which-inventory-clock)

In maker and taker all changes take place at one common offset within the visit, so the calendar mass held is also $h$. In mixed the early IOC adds $(1-h)x-hx/2$ to expected occupancy for the sixteenth of a second before the passive match. The calendar mass is
$$
 h+\frac{x(1-3h/2)}{16}=h+\frac{xyp}{32d}.
$$
At $(x,y,p)=(.5,.2,.5)$ these give .63414634 held at boundaries and .63567073 by time. Direct integration at the actual FIFO fill times across 648 branches at the six parameter triples in the companion gave all 18 calendar fractions within $6\times10^{-15}$ relative error. Only $I'$ matters for the terminal jump.

**Paid edge and risk.** Write $m=(1-h)g_0+hg_1$, $N=(1-h)n_0+hn_1$. As long as tickets do not alter admissibility, the exact break in message charge is $c_* = m|_{c=0}/N$. The net rate is $N(c_*-c)$. For example, taker pays for every submission and fills each one here, so $c_*=29/8$. The ceiling of one funded lot leaves the same feasible order for every strictly positive integer clip.

Set $z=(g_0-g_1)/d$ and $R=G-m-z(I'-I)$. From flat the mean adjustment is $-zu$ and from held it is $zv$. Both make the conditional mean zero, so all cross-date products of corrected gains have zero expectation. The correction telescopes to bounded endpoints. Because $E[(I'-I)^2]=2hv$ and the fair mark shock multiplies actual remaining shares, the variance per second is
$$
V=(1-h)s_0+hs_1-m^2+2hv z^2-2z[(1-h)\ell_0-h\ell_1]+hJ^2.
$$
In particular a missed exit can produce both the ticket loss and full inventory risk. The shock covariance with cash including the mark move, conditional on starting signed inventory $q$, is $J^2 E[q'|q]$. All 1,944 physical branches in 36 signed kernels charged the remaining lot correctly.

For accumulated occupancy, $I-h+(I'-I)/d$ is also conditionally centered. It differs from $I'-h$ by a telescoping term. Its product with $R$ has mean $E[RI']/d$, as terms known at departure disappear. The covariance of occupancies $k$ visits apart is $h(1-h)(1-d)^k$. Summing at both positive and negative lags gives long-run variance $h(1-h)(2-d)/d$. Substituting in the [conditional shock expansion](#higher-cumulants-when-a-held-lot-faces-a-large-price-move) gives
$$
\begin{aligned}
c_3(J)&=c_3(0)+B_3J^2,&
B_3&=3E[RI']/d=\frac{3[m(v-u)+c(vn_0-un_1)]}{d^2},\\
c_4(J)&=c_4(0)+B_2J^2+B_4J^4,&
B_4&=3h(1-h)(2-d)/d-2h .
\end{aligned}
$$
Indeed $dE[RI']=v\ell_0-u\ell_1-2uvz$ by counting openings and subtracting the held row's centered exit contribution. Insert $\ell_i=g_i+c(n_i-r_i)$. The ticket correction $vn_0-un_1$ vanishes for maker and taker but equals $-xy(1-p)/2$ for mixed. At $x=1/2,y=1/5$ every positive-edge mode has $B_3<0$. The simplified expression agrees with the row calculation within $2\times10^{-12}$ relative error on 3,000 positive-probability inputs.

To evaluate a cancellation, denote the two by two matrix of pre-shock cash transforms by $\left(\begin{smallmatrix}a&b\\e&f\end{smallmatrix}\right)$, flat first. Multiply the held column by $\exp(s)$ and take the derivative in $s$ of the log Perron root at zero. The [two-state calculation](#terminal-moves-when-the-old-best-can-vanish) gives
$$
H(\theta)=\tfrac12[1+(f-a)/\sqrt{(f-a)^2+4be}].
$$
Substitute $s=\log\cosh(\theta J)$ to obtain $B_3=3H'(0)$ and $B_2=6H''(0)$. Equal cash measures on the two no-change events imply $a=f$ for every tilt and both derivatives vanish exactly. This is why the calculator tests equality of the measures before differencing third cumulants.

On that same slice, the sign of $B_4$ is the sign of $3v(2-d)-2d^2$. Maker gives $3p-5.33p^2$, taker gives $-.1875$, mixed gives $-.1875-1.125p-1.0175p^2$. At the maker cancellation $p=300/533$ the entries before the final shock are
$$
 a=1/5+4(1-p)e^{-c\theta}/5,\quad
 f=1/2+(1-p)e^{-c\theta}/2,\quad
 b=p\sum_{j=1,4}\omega_j e^{(j+7/8-c)\theta},\quad
 e=(b+p\omega_0 e^{(7/8-c)\theta})/2 .
$$
Substitution gives $6H''(0)=6(6450899c^2-52412555c+38095125)/46411625$. At $c=1/8$ this is about $4.090917$. Nine divided differences across three charges and three positive jump sizes agree to $1.1\times10^{-14}$ relative error. Dividing the first surviving powers of $J$ by $V^2$ for excess time and using $c_3^2/V^3$ with its sign for skew gives the orders in the profile. At this equality the excess time decays like a positive constant times $J^{-2}$.

As $J$ increases at fixed probabilities, a surviving lot on repeated misses admits losses. On bounded $t$ sets the fair-shock factor at $-t/J^2$ is $1+t^2/(2J^2)+O(J^{-4})$. Expand the simple eigenvalue around the original transition. The stationary weighted row-sum correction gives
$$
J^2\Lambda(-t/J^2)=-tm+ht^2/2+O(J^{-2}).
$$
For positive $m$ the quadratic has minimum at $m/h$ and second root at $2m/h$. Strict inequalities on either side and convexity trap the corresponding optimizer and root. Consequently $J^2\iota\to m^2/(2h)$ and $J^2 R^*\to2m/h$. This concerns the large-shock limit. Profile exponents use the [tilted law](#edge-risk-and-tails) itself.

#### When does a local concession justify waiting?

At $x=.5,y=.2,c=.125,J=3$, the maker, taker and mixed means are respectively
$$
 (277p-10)/130,\qquad 7/6,\qquad (201p^2+805p+680)/(440p+600).
$$
First eliminate a negative maker mean when comparing with positive rates. For two positive rates compare $m_i^2V_j-m_j^2V_i$. Substituting the conditional rows gives the following numerators after clearing positive denominators. Each list is in **ascending** powers of $p$.

| $i$ versus $j$ | Coefficients | Positive switch |
|---|---|---:|
| Taker versus mixed | 469312875, −6377136425, −15884129525, −13258776425, −4524584430, −505739718 | .0631313382 |
| Maker versus taker | −33075, −353569120, −733177225, 2270257652 | .5878996220 |
| Maker versus mixed | −62424000, −667169141000, −3476206561135, −2001223833335, 3836323120688, 4480037941792, 1365490733903, 48420673647 | .8338833485 |

The first polynomial decreases strictly. Divide the next two by $p^3$ and $p^4$ respectively. Each quotient increases strictly for $p>0$. All three change sign between zero and one and the means are positive at the roots. The middle switch lies below mixed. The FIFO calculator confirmed the ordering $10^{-6}$ to either side of each root, isolated to width below $10^{-14}$ in the exact rational comparison. The outer switches separate a region favoring an immediate fill, one favoring selective resting and one favoring passive price improvement.

#### Why require a quarter of the displayed spread?

Keep the same $x,y,c,J$, band, lot and exit. Allow any fixed nonnegative opening fraction $\alpha$ of the outside spread. Only the opening weights change, to $w_{0a}=\omega_a\mathbf1_{a\ge4\alpha}$. There are just three active opening sets. At zero include all gaps, for $0<\alpha\le1/4$ keep one and four, and for $1/4<\alpha\le1$ keep only four. Larger cutoffs leave the account flat. Zero is a benchmark that can open exactly at the mark. All three active sets give identical taker orders.

For each alternative use the same conditional sums. In the table $P$ is the numerator of $m_X^2 V_i-m_i^2 V_X$ for mixed at the published cutoff ($X$) against alternative $i$. Signs run from the constant term upward after clearing positive denominators. Check the signs of the means before using $P$.

| Alternative | Mean | Signs of $P$ | Published mixed wins for | Sharpe at $p=.75$ |
|---|---:|---|---|---:|
| Maker, all gaps | $(127p-5)/60$ | ++++−−−− | $p<.8861656867$ | .466442 |
| Maker, four only | $(161p-5)/80$ | +++−−−− | $p<.8225383914$ | .491197 |
| Mixed, all gaps | $(59p+135)/120$ | ++++++−− | every $p$ | .503715 |
| Mixed, four only | $(199p+275)/(80(p+3))$ | −−−++++++ | $p>.6902446323$ | .519147 |

Dividing by the first power whose sign changes gives a strictly monotone quotient on $p>0$. For mixed at all gaps the quotient is decreasing but remains positive at one. For each other row, the signs at zero and one differ. The listed boundaries round the unique roots. Where a maker mean is nonpositive, mixed wins directly. The original three comparisons now give a region where the published mixed rule maximizes Sharpe **jointly over modes and opening fractions**, up to cutoffs producing identical orders. It lies between the exact mixed and maker four-only switches, with ties at the endpoints. Near $.75$ the one-tick offers pay for the extra time exposed, while allowing flat entry at zero gap lowers Sharpe. At $.50$ the stricter mixed cutoff wins .475389 to .471121. At $.875$ maker with only four wins .568389 to .546509 against published mixed. None of these comparisons optimizes the reservation band or allows a history-dependent entry threshold.

Direct calls to the shared FIFO law with the three cutoffs at $p=.5,.75,.875$ matched the means and variances within $10^{-6}$ relatively. The zero benchmark admits a flat order when the contract mark just meets the touch. All other orders use the unmodified policy with $\alpha=1/4$ or $1/2$. Separate evaluations at distance $10^{-6}$ on either side of each in-range root verified every change of rank.

#### Does the contract mark change the completed trade?

Compare two opportunities with equal capital $C=500$ tick-lots. Minimize $E\exp(-Y/8)$ with $Y$ the change in marked wealth from before the first publication to the end of the second window. Use one tick and one share as units. P1 starts flat with 500 collateral and initial and maintenance fractions .2 and .1. H04 starts with one A1 share and 400 cash. M05 starts with one share and 150 cash **at each** of A1 and A2. All marks start at 100. Allow a one-lot net deviation from each initial portfolio. Each spot wallet can have zero to two shares. No credit extension, transfers, rewards or funding. [T §11.1] [G3 p. 47] [T §2.1] [arXiv:2310.11771 pp. 6–8]

Run each strategy separately on identical outside ladders and demand. In each 16-second window publish at zero, decide at four and admit at eight. At nine, a customer purchases one lot then another sells one lot. At eleven purge all remaining tickets regardless of requested expiry. Deliver reports with four seconds of delay. Each book allows two tickets in a window. The outside midpoint is $L_i$ with six lots at each touch $L_i\pm1$. Both customer orders use FIFO. A passive lot needs to improve to the midpoint to fill. An immediate order pays the opposing touch. Charge .125 per ticket, .125 per passive lot and .25 per aggressive lot. [T §2.6] [arXiv:1806.05849 pp. 5–9]

Draw a fair sign $y$ and independently draw $b=1$ with probability $p$, zero otherwise. For $D\in\{6,7,8\}$ ticks take
$$
 L_1=100,\quad S_1=100+Dy,\qquad L_2=100+2Dyb,\quad S_2=L_2-Dy .
$$
The wealth mark $S_i$ is common. Only P1 publishes the oracle and contract mark, both equal to $S_i$. H04 sees its local spot history. M05 sees both spot ladders, fees, balances and receipts. The two spot feeds jointly disclose neither the latent mark nor equity valued at that mark. Initial histories are independent of $(y,b)$. Admission uses actual cash and shares. The permitted trading cannot exhaust six outside lots on either side, so the first executions and reports carry no additional information about the draw. After the first purge either the book moves through the same mark ($b=1$) or the mark reverses while the book stays fixed ($b=0$). [T §14.3]

**Locking in a historical margin.** E15 fills in direction $y$, then $-y$, because each opposing touch is $D-1$ ticks inside the mark. Maker gains $2Db-.5$. Taker and mixed gain $2Db-2.75$. [E02](../easy/E02-quoting-to-a-round-trip-margin-until-an-inventory-deadline.md#4-policy) has the same opening information. At $D=6,y=1$ the passive opening costs 100.125, the aggressive one 101.25. Its corresponding target net proceeds are 101.125 and 102.25. After reversal the best bid is 99. A target post needs at least 102 or 103, and the long stays open at a mark of 94. Reflection gives the short case.

Even allowing any admissible E02 band, positive target and integer service age, an opening can only fill in direction $y$. The risk deadline is at least 24 after an IOC and 25 after a post. Decision 20 is too early to invoke it. E02 skips an order whose effect reaches the deadline. A post through 25 could still meet that customer at the target. On reversal no passive offset at 100 recovers the opening price, fees and a positive margin. A deeper post misses. The first fill then earns at most $-D-.25$ even allowing a free second ticket. After normal repricing two midpoint fills earn at most $2D-.5$, and a surviving position earns at most $D-.25$. The first-fill indicator is independent of $b$. Conditional on no first fill, even a favorable second-window entry earns at most $D$. Use the smaller of the two conditional lower bounds on expected exponential loss below.

**The funded spot alternatives.** Give both planned dealers full knowledge of $y,b$ after the first window. Allow any second-window terminal balance respecting the net cap, including delayed or partial replacement or simultaneous rebalancing. Write $N,q,Q$ for total shares initially, after first service and at the horizon. Executions at either midpoint would weakly improve dealer proceeds. Including the initial endowment,
$$
\begin{aligned}
Y &\le -(q-N)100-(Q-q)L_2+QS_2-100N\\
  &= q(L_2-100)+Q(S_2-L_2)\le D+Dy(2bq-N),
\end{aligned}
$$
using $|Q-N|\le1$. Since $q$ is jointly independent of $(y,b)$, expected gain is at most $D$. The exponential lies above its tangent at the mean, giving risk at least $e^{-D/8}$.

**Preferred region.** Define $R(u,v)=pe^{-u/8}+(1-p)e^{-v/8}$ for normal and reversal gains. All three E15 modes beat all three rivals when
$$
 R(2D-2.75,-2.75)<\min\{e^{-D/8},R(2D-.5,-D-.25)\}.
$$
The two affine inequalities in $p$ hold for $.87\le p\le.90$ at each $D$. They also give strictly positive mean, since expected exponential loss is below one. For example at $D=6$ the interval is $.85605326<p<.90936257$ to eight decimals. At $p=.88$ the maker, taker and mixed risks are .336758, .446131 and .446131. Published E02 gives .482734, .578584 and .592521. The conservative lower bounds are .471122 for E02 and .472367 for spot. This is a finite comparison. It gives no free inventory reset to E02.

The calculator replayed each implemented policy on 36 cases. Another 1,512 runs varied E02 width, target and age. All 468 first fills followed by a mark reversal remained held. The spot comparison checked 3,336 portfolio outcomes from 504 distinct funded leg paths, plus 96 actual remote replacements following confirmed primary fills. Both risk inequalities were checked with 50-digit outward rounding at the endpoints and interior example. Recheck the feed and position restrictions when M05 and H04 are implemented.

The information restriction matters. Disclose $y$ before the first spot order. A dealer with one share and 400 cash can post one at 100 in direction $y$, then take two in direction $-y$. Holdings become $1+y$ and $1-y$. The first cost against midpoint is .25, the second $2(1+.25)+.125$. The wealth identity now gives $4Db-2.875$ for $y=1$ and $2D-2.875$ for $y=-1$. All twelve funded FIFO paths agree. At $p=.88$ risks .277135, .229438 and .194419 for the three displacements beat even E15 maker.

#### How much of the initial sign can the spot feed reveal?

At $D=6,p=.88$ two feeds with the same 75% sign accuracy lead to opposite choices against E15 taker. Suppose the one-wallet dealer learns the sign perfectly half the time and receives no clue on the rest. A fair guess then gives 75% accuracy. Its best expected exponential loss is .437774, below E15's .446131. If instead the feed is wrong one time in four for each sign, the dealer's best loss is .474085. Check whether the feed identifies some trades with high confidence before relying on average accuracy. [Previous sign comparison](#when-does-the-previous-sign-change-the-best-price)

Keep the [two-window comparison](#does-the-contract-mark-change-the-completed-trade), granting the spot dealer the values of both $y$ and $b$ before its second decision. Write $Z$ for all information available before its first decision. Require $b$ independent of $(y,Z)$. Allow either role on each ticket. With $N=1,2$ wallets, write $x=q-N\in\{-1,0,1\}$. The best gain given $x,y,b$ is
$$
G_N=D+Dy[(2b-1)N+2bx]-|x|/4-C_N(|x+y|),
\qquad C_N(0)=0,\quad C_N(1)=1/4,\quad C_1(2)=13/8,\quad C_2(2)=1/2.
$$
Indeed the best terminal position before costs is $Q=N-y$ by the wealth identity. Moving away loses at least $D$, more than the entire cost shown. One midpoint post changes either wallet by one share for a quarter tick-lot. A two-share change on one book requires at least one aggressive lot because only one customer lot reaches the midpoint. One post and one IOC cost $1/4+1+1/4+1/8=13/8$, beating the single two-lot IOC by one tick. With two wallets the same change takes one post on each. From a first change of one share on one book these choices stay funded and respect the total cap. Extra trades at unchanged net holdings only add costs. [T §2.5] [T §11.1] [G3 p. 47]

Write $L_y(x)=E_b\exp(-G_N/8)$ and $H(r)=\min_x[rL_+(x)+(1-r)L_-(x)]$ at posterior $r=\Pr(y=1\mid Z)$. Let $A=H(1/2)$ and $B=[H(0)+H(1)]/2$. For total variation $\delta$ between the two conditional laws of $Z$, the best possible spot loss across feeds at that distance is
$$
 (1-\delta)A+\delta B .
$$
For any report event $B_0$, the difference of conditional probabilities is $2\mathbb E[(2r-1)\mathbf1_{B_0}]$. Its supremum over events occurs at $B_0=\{r\ge1/2\}$, giving $\delta=\mathbb E|2r-1|$ since $\mathbb E r=1/2$. A minimum of affine functions is concave, so $H$ lies above the chords on each half of the unit interval. Their expected endpoint weights are $\delta/2,1-\delta,\delta/2$. Revealing the sign with probability $\delta$ independently and sending no information otherwise attains these weights. Independent sign errors of probability $(1-\delta)/2$ instead give $[H((1-\delta)/2)+H((1+\delta)/2)]/2$.

With $R$ the E15 taker or mixed loss, $\delta<(A-R)/(A-B)$ guarantees preference for all three E15 modes. At $D=6,p=.88$ the cutoffs are .478373 and .691464 respectively for one and two wallets. Across the entire box the minima are .45712536 and .67891804, rounded, both at $D=6,p=.87$. To check the box, the minimizing opening is $x=1-N$ without information and $x=y$ with full disclosure. Each comparison is affine in $p$ and holds strictly at both endpoints. The ratio of two affine functions with positive denominator has extrema at endpoints or is constant. This guarantee covers the enlarged paid menu. A planned rival may have fewer controls or learn less at the second decision.

Static enumeration with the shared order, FIFO and matching rules reproduced the six previous no-information minima at $p=.88$ from 3,336 paid choices. Including split orders gave 3,384 outcomes and all 72 conditional maxima exactly. Across $p=.87,.88,.90$, all three displacements and both wallet counts, 4,473 deterministic report policies checked five signal strengths for both feeds and each feasible erasure threshold with offsets $\pm10^{-6}$. Risk comparisons used 50-digit interval arithmetic.

#### When does a fee change only the cash?

In E15 maker on the six continuous isolated books, raise both per-share fees by $(s-1)f_T$, $s\ge0$. Write $a=\max(0,|d_D|-w-\Delta_{\rm tick}/2)$. Each eligible gap is at least $a$. Indeed the outside image comes from the rounded projection, and even a reducing order requires the mark to reach the opposing touch. All six books have strictly positive refreshed depth after a one-lot fill. No order is submitted against an image containing own size. [Activation test](environment.md#two-local-executions-against-a-moving-mark) [T §2.2] [G2 pp. 23–24]

While $bw+f_M+(s-1)f_T<a+\Delta_{\rm tick}$ the tick immediately behind the contra satisfies the net limit. It is the best passive tick. The strategy checks exactly the same gap, position and capacity, and the matcher receives the same instruction. Induct over events from the empty account. The passive fills, rejections, outstanding orders and inventory are identical at each scale. Operating credit is essential because a changed fee could otherwise stop trading. No tier applies. The respective upper endpoints for Calm, Large-tick, Toxic, Jump-prone, Rebate and Funding are 1.84375, $355/36$, $65/12$, 4.825, 4.2625 and 5.175. These sufficient ranges exclude their upper endpoints.

Write $V_f$ for filled shares per second. The fee contribution in the baseline ledger is $-V_ff_M$, including a positive credit on Rebate. On this interval the pathwise change summed over fills gives
$$
\mu(s)=\mu(1)-(s-1)f_T V_f,\qquad E_s(1)=-f_T V_f/\mu(1),\qquad
s_*=1+\mu(1)/(f_T V_f).
$$
Require positive volume and nonzero baseline edge for the elasticity. Use the root only inside the stated interval. Regrouping cash preserves the edge because the state and exposure weights are unchanged and each bin preserves its weighted first moment. Consequently the formula is exact also on the fitted law conditional on the sample. A new tick beyond this interval can change the continuation position. [Matched interventions](#comparing-paid-edge-on-matched-paths)

Replaying 96 decisions per seed on each book at $s=0,.75$, 90% of its endpoint and $10^{-5}$ below it, seeds 70015001–70015003, reproduced all 72 histories after the fee and total gain adjustment. The maximum absolute discrepancy was below $2.2\cdot10^{-16}$. The matched windows in §7 retain their own sampling uncertainty. In particular an imprecise short-window estimate of edge makes the ratio there unreliable even when a fixed-price slope is well determined.

**Which publication governs the fee calculation?** Put $h=\Delta/4$. A ticket sent at $t$ uses the publication at $t-h$. It can be rejected at $t+h$ or rest through $t+5h$ inclusive. A rejection reaches the dealer at $t+2h$. The next decision at $t+4h$ knows fills only through $t+3h$. A later fill can affect funding at $t+4h$ while the outstanding instruction still blocks a new order. Even an expiry report arrives by $t+6h$, before the next decision at $t+8h$. [T §2.5] [arXiv:1806.05849 pp. 5–9]

At the decision source no placement or expiry separates repair of the spread from publication. A surviving owner blocks submission. Otherwise, for projected prices $B,A$ separated by $d$ ticks, incoming levels can be depleted, leaving bests $B'\le B$, $A'\ge A$. Repair can still choose $B$ in $[B',A'-d]$ and restore both projected prices. This argument uses the [snapshot book](environment.md) and these particular clocks.

For example, a buy can join behind twelve lots if the outside book rises $d-1$ ticks before admission. At inclusive expiry let the arriving ask reach that bid with four lots. The old queue absorbs the four. Repair avoids crossing the still-live bid. Expiry removes it before publication, leaving both bests one tick above projection without any owner size. That publication falls between the decision sources. The next refresh restores the projection. Interchanging four and twelve instead fills the buy on the expiry refresh. Rejection, an unreported fill at settlement, execution at expiry and a displaced publication after expiry were each checked at three fee settings on six books and both sides, 144 cases.

**First change of price.** Write $\tau=\Delta_{\rm tick}$, $U=|d_D|-w+\tau/2$. The smallest eligible gaps for reducing and opening are $a_R=a$ and $a_O=\max(w/2,a)$. For a gap $g$ the first tick satisfies the reservation exactly when $bw+f_M+(s-1)f_T\le g+\tau$. Thus the corresponding upper scales are
$$
s_j=1+(a_j+\tau-bw-f_M)/f_T,\qquad j\in\{R,O\}.
$$
Equality retains the tick in exact arithmetic. Use the strict range above to avoid rounding at the boundary. Only Calm and Large-tick have room to increase fees further for openings alone, to $69/32$ and $455/36$ respectively.

To see why the common range ends at $s_R$, choose $0<\eta f_T<\min((U-a_O)/2,\tau)$ and $g=a_R+\eta f_T/2$. At $s_R-\eta$ the reduction posts one tick behind the contra, at $s_R+\eta$ two ticks. Keep the opposing touch through effect. An uninformed one-lot customer arriving near $t+.4\Delta$ with reach strictly between $\tau-w$ and $2\tau-w$ takes only the first order.

Start the preceding decision flat. Open in direction $e$ at gap $(a_O+U)/2$ with the same reach. Both fees allow the same fill. Before the second source reverse the dislocation, shifting the contra by $4ew$ from the original contra. Funding at the second decision uses the same lot. Hold the mark through the next decision. The missing offset leaves a lot and costs $z_0(g+\tau-f_M-(s_R+\eta-1)f_T)=z_0(bw-\eta f_T/2)$ relative to extrapolating the old two-fill line. The opening boundary follows by starting flat at $g=a_O+\eta f_T/2$ and accounting for any payment lost with that fill. Earlier calls can stay flat on post-only rejections. The required finite price and arrival neighborhoods have positive probability. A price change need not coincide with the zero of expected edge.

The calculator checked $\eta=.01,.025,.05$ at the baseline and on each side of both boundaries for six markets and both directions. All 216 cash discrepancies including the funding adjustment were below $1.51\times10^{-12}$ half-spread lots.

#### What does the other side of the book tell the dealer?

Consider the [Common P1 book](environment.md#illustrative-test-environments) from flat, with contract basis and dislocation fixed at −2 and −4 ticks. Take no external events other than the ordinary refresh and change of mark. Use $m=10004+r$, $r\in\{9/16,10/16,11/16\}$, holding the last price through effect at 1.25 s. At decision one the dealer sees the following images with eight lots at each touch. [T §2.5] [T §2.6]

| Marks at 0, .25, .5 and .75 s, in ticks | Bid and ask at .75 s | E01, E04, E15 taker purchases |
|---|---|---|
| 9998, 10000, 10002, $m$ | 9999 and 10003 | 1, 2, 1 |
| 9998, 9998, 10000, $m$ | 9997 and 10003 | 1, 2, 1 |
| 9998, 9998, 9998, $m$ | 9995 and 10003 | 1, 2, 0 |

In the last row, incoming bids at 9996 through 9999 consume earlier asks. That volume cannot also rest. The mark exceeds the ask by $1+r$ ticks in each row. The opening thresholds are one, one and a half and two ticks. Open neighborhoods of the mesh increments preserve the tick and trade decisions. Diffusion assigns them positive probability, as does the absence of other arrivals on this finite interval. The calculator verified all 27 taker outcomes.

At fixed settings of [E01](../easy/E01-two-tranche-quotes-for-sweeping-demand.md#4-policy) or [E04](../easy/E04-recycling-inventory-through-size-at-fixed-ticks.md#4-policy), the first and last rows have identical aggressive buy size. The ask, fee, mark, available shares and headroom agree. Any pointwise limit preserves that equality. With equal weights the absolute error in matching E15 averages at least half a lot. Conversely E15 always allows at most one side, one ticket and one lot. In the first row E01 maker submitted two tranches on each side and E04 maker two lots on each side.

**When waiting pays.** Test the information in the width on a separate two-visit FIFO law. Use the one-second [local visit clock](environment.md#two-local-executions-against-a-moving-mark) with no arriving customer after admission, no funding, basis or rewards, a three-lot venue cap, four tickets per visit and 500 tick-lots of equity. Charge $1/8$ per ticket and $1/8,3/8$ per maker and taker unit. From flat draw the narrow book with probability $0<r_N\le1/3$. Take $25/16\le g\le27/16$. The second mark is terminal. Reflect all prices about 100.5 for the sale case.

| Path | First bid, ask and mark | Second bid, ask and mark |
|---|---|---|
| Narrow | 95, 99, $99+g$ | 102, 106, $102-g$ |
| Wide | 91, 99, $99+g$ | 94, 98, 96 |

E15 taker and mixed earn $3-2(3/8+1/8)=2$ on narrow and zero on wide. Maker spends two unfilled tickets on narrow. For E01 and E04 the first executed purchase $n$ is the same on both paths. Six outside lots cover the cap. If $n=0$ the next narrow opportunity repeats the original test with sides exchanged, so gain is nonpositive. Otherwise at most $n+3$ shares sell on narrow and none on wide. Even charging only one ticket,
$$
Y_N\le(21/8-g)n+(g-3/8)(n+3)-1/8,\qquad Y_W\le-27n/8-1/8.
$$
Averaging gives $E[Y]\le(45r_N-27)n/8+3r_N(g-3/8)-1/8\le-5/16$, maximized at $n=1,r_N=1/3,g=27/16$. Therefore either rival has $E\exp(-Y/8)\ge1-E[Y]/8\ge1$. The two crossing E15 modes attain $1-r_N(1-e^{-1/4})<1$. The calculator checked 540 FIFO outcomes and 810 weighted comparisons over both signs, three gaps, three modes and fifteen policy settings. At $g=13/8$ the published taker gains on narrow and wide were $2,-3.5$ for E01 and $5.5,-6.875$ for E04. This conditional continuation is an assumption of the two-visit law. The Common calculation establishes reachability only. [G3 p. 47]

#### Checking the local concession profile

**Decision boundaries.** On Calm small-tick, Large-tick and Funding carry, compare the submitted tick with a direct search over fee-inclusive prices. Check both directions, all three starting positions, negative, zero and positive bid ticks, spreads of one, two and four ticks and all three modes. For each, place the mark at the zero gap, the quarter-spread cutoff and the IOC threshold, then move it $10^{-8}$ tick to either side. The 4,374 comparisons gave 2,790 abstentions, 1,080 post-only orders and 504 immediate orders. They agreed on role, side, tick, quantity, reduction flag and expiry. Another 720 checks covered missing or inconsistent observations, pending commitments, lot and notional limits, account status, exact quota reset and both sides of the observation window. The unit test's maximum decision time was .12225 ms. A separate run of 13,728 calls reached 2.361417 ms. Both are measurements on the test machine.

**Two clocks.** Each of the 24 mode and preset pairs starts empty, with no order and no delivered image. Use the actual P1 account on operating credit. Common runs the four books with only P1 funded and observed. For each mode and market run seeds 815001–815024 for two hours, recording every decision. For Toxic flow maker include 208 further histories with six-second observations in both fits and calendar residence. The [one-day test](#a-daily-check-on-the-toxic-maker) explains the change. The coarse grid retains the joint cash and price change in each hour, with separate fresh and continuing rows, price width $w/20$ and cash width $wz_0/20$. A second estimate uses $B=12\Delta$, widths $w/4,wz_0/4$, a fresh row and all twelve triples of signed lots and signs of basis and local displacement. Add 512 first steps from seeds 9350000–9350511. None returns to the fresh state. All operating phases have support. Minimum ordinary, reward and funding source counts are 150, 111 and 111 respectively. A source row that cannot occur at a settlement from inception receives no mass in the chronological calculation. [Numerical profile](#accuracy-of-a-numerical-profile)

Use the ordinary law between settlements. On Common retain the separate minute transition with its actual reward and fee effects. On each applicable date use $-q_{-}P_0F$ on the signed eligible position and basis just before processing the boundary. Verify this against actual payments. To estimate the hour boundary, use minute endings on Common and ordinary endings elsewhere with that hypothetical payment. No action, margin test or future transition depends on the wallet's running cash in this experiment. Thus moving this payment changes only cash. The chronological product pays it once per hour. Neither the training nor the independent second cohort reached the 16-lot maker fee tier on Common in any mode over 24 two-hour paths each. The minute rewards still contributed to maker and mixed cash. These samples give no estimate of the discount on paths that reach the tier. The short-step grid discards queue, tick residue, precise report history and accrued score as conditioning variables. They still affect each realized step. This loss of memory, sampling variation and possible start effects in the first hour distinguish the projection from the physical path law. [Funding dates](#comparing-paid-edge-on-matched-paths) [T §14.1]

**Exposure.** On Toxic flow and Jump-prone, match the two predictable old-spot moments at each source before binning. Remove old-lot basis changes from the old mark channel. Leave the new shares' simultaneous mark in the fill channel. The fine fresh row also matches the four compensated spot exponentials at $\theta w z_0\sqrt{12}=\pm.075,\pm.15$ using the time actually held at each position. The 78 fine rows had at least 317 observations, effective counts above 313 and effective fractions above .973. Of the twelve hour rows, ten have 24 observations each and effective counts above 19.61. Both Toxic maker rows have 232, with effective counts 230.06 and 231.02. All effective fractions exceed .817. Maximum absolute normalized residuals were below $9.0\times10^{-11}$ and $1.9\times10^{-13}$ respectively. On the original histories the Toxic maker Sharpe estimate changes from .0032334 without calibration to .0008810 with it.

For Calm, Large-tick, Rebate and Funding carry, attempts to balance the fresh row were numerically unstable. Normalize each control by its RMS and subtract its mean within each destination. At zero tilt the Hessian is the resulting Gram matrix divided by count. At a relative cutoff of $10^{-12}$ the numbers of resolved directions out of six are 3, 4, 5 and 4 respectively in all modes. Jump-prone and Toxic retain all six. Keep equal weights on the four unresolved markets and on Common and Slow block, which lack the continuous isolated spot law. A poorly conditioned fit says little about the physical moment restrictions themselves.

**Fixed-start tests.** Set
$$
 v=\sigma^2+\lambda_J j_J^2+
 2A e^{\kappa w}\left(\sum_k p_k\Pr(\text{informed}\mid k)\right)j_I^2,
 \qquad L_T=z_0\max(w,\sqrt{v\Delta})\sqrt{T/\Delta}.
$$
Here $\lambda_J,j_J$ are news intensity and magnitude, $A$ is the hit intercept, $p_k$ the lot-size mass and $j_I$ the informed move. Use this expression only as a scale on Common and Slow block. At each horizon check the actual gain and four exponentials at $\theta L_T\in\{-.15,-.075,.075,.15\}$. Initial law and physical cash are fixed before the first decision. These tests compare the finite product, including its initial row, against newly generated physical histories. [T §11.2] [T §11.3]

| Model | Physical horizon | First seeds | Paths per case | Largest final discrepancy in standard errors |
|---|---|---:|---:|---:|
| Coarse | One hour | 9550000–9550023 | 24 | 2.182 |
| Periodic | $12\Delta$ | 9450000–9450127 | 128 | 2.539 |
| Periodic | One hour | 845001–845024 | 24 | 1.856 |

Use the listed seeds except for the revised Toxic flow maker. Its coarse hour, periodic short and periodic hour tests start at 11157000, 11158000 and 11159000 respectively, with the same counts. Their maximum discrepancies are .748, .253 and .579 standard errors. The last column includes these changes.

All 72 tests passed after two required retries. Large-tick maker on the coarse clock missed at 5.1243 standard errors and passed at 2.1815 on 9550024–9550119. Funding carry maker on the periodic hour missed at 3.3341 and passed at .3833 on 845025–845120. These independent 96-path trials use the original three-standard-error rule. The first cohorts remain in the diagnostics below. Unchanged fitted orders make taker and mixed identical on Toxic, Jump-prone and Funding carry. Within each of 144 pairs of two-hour paths, every field matched across modes, including commitments and cash channels. Each of the three markets contributed 24 training pairs and 24 independent pairs. [Fee geometry](environment.md#two-local-executions-against-a-moving-mark)

**Backward check.** Rebuild each transition directly from the observations, retaining the same exposure constraints. Start the terminal transform at one and the expected remaining gain at zero. For a row with normalized weights $p_i$, destination $d_i$ and paid gain $Y_i$, step backwards with
$$
 F_j=\sum_i p_i e^{\theta Y_i}F'_{d_i},\qquad
 M_j=\sum_i p_i(Y_i+M'_{d_i}).
$$
The primes denote the next date. Select the actual reward and funding rows before each step. This is conditional expectation in the [finite-horizon law](#accuracy-of-a-numerical-profile). Across 4,416 verification paths in 74 groups including the two initial misses, all five targets agreed with the calculator to relative error below $1.256\times10^{-11}$. Using each individual gain instead of its price and cash bin mean shifted the comparisons by less than .000368 standard errors. Both original misses and all 72 passes were unchanged.

**Numerical resolution.** Differentiate the cycle product centered at its stationary mean. The 32-node Cauchy calculations with radii $.55/\sqrt{3600c_2}$ and 1.4 times that radius agreed within $9.91\times10^{-8}$ relatively for the four rates. Day and month cumulants differed between clocks by at most .478 of the [refinement threshold of six estimated errors](#comparing-paid-edge-on-matched-paths). The coarse empirical errors use the centered moment influences with finite-sample remainder, adding the first-hour error to one continuing-hour error per remaining hour. In calibrated markets delete one complete two-hour history and refit both rows for each replicate. This tests clock sensitivity at the precision of the hour sample. It does not certify distribution tails.

Halving cash and price widths changed the four operating rates relatively by at most $1.35\times10^{-14}$, .003711, .002075 and .011625. At both horizons, use 8,192 Fourier bins except 131,072 on Toxic maker. Check half as many bins with wrap tolerance $10^{-9}$ and the original count with $10^{-14}$ in place of $10^{-9}$. All strict-loss, quantile and ES intervals intersect their primary counterparts. Quantile and ES point changes were below .000292 and .000255 horizon SD. Interval widths still reached .09339 and .09342 SD. For the 46 remote losses the log bounds agreed across inversions. Toxic maker's strict-loss intervals were [.304370,.306416] at one day and [.002643,.002692] at thirty days, rounded outward. Before expanding the training set the corresponding intervals were [.396596,.398848] and [.077625,.078477]. The change from additional training is much larger than the numerical inversion error. The reported points lie near the lower endpoints. All inversion statements condition on the fitted law.

**Sampling and the order of the modes.** Refit with histories 845001–845024. The 512 extra openings are shared. They cannot affect long-run cumulants because the operating class never reaches the initial state. The operating estimates are independent between cohorts. The finite estimates share openings and the refit shares paths with the earlier check. Large-tick taker changes fourth-cumulant sign, and Jump-prone taker and mixed change skew sign. For a separate finite comparison use paid gains in each new second hour. Maximum absolute cash reconciliation error across both cohorts was below $4.6\times10^{-15}$ settlement units. Divide the sample mean by sample SD and by 60, then [delete whole matched paths](#comparing-paid-edge-on-matched-paths) to estimate the standard error of a difference. The table uses the baseline fitted leader minus its strongest distinct second-hour rival. The units are $1/\sqrt{\rm s}$.

| Market | Fitted leader | Sharpe | Same mode on refit | Second-hour rival | Paired difference | SE |
|---|---|---:|---:|---|---:|---:|
| Common | mixed | .168780 | .170775 | maker | −.039385 | .036018 |
| Calm small-tick | maker | .355367 | .358280 | mixed | .151750 | .059625 |
| Large-tick | maker | .290337 | .288853 | mixed | −.036567 | .065755 |
| Toxic flow | taker and mixed | .048767 | .049582 | maker | .050600 | .012586 |
| Jump-prone | taker and mixed | .062620 | .063188 | maker | .018396 | .009064 |
| Slow block | taker | .035169 | .033544 | mixed | −.003950 | .003957 |
| Rebate venue | maker | .225563 | .222778 | mixed | .079464 | .028756 |
| Funding carry | maker | .059581 | .057229 | taker and mixed | −.013672 | .011019 |

Only Toxic flow separates the leader from the indicated rival by three standard errors. There the maker's estimated edge on second hours is $.000010039$ with SE $.000009951$ currency per second. Its sign is unresolved. In Common, mixed minus taker is $.004495\pm.007731$ on second hours. In Funding carry taker and mixed reach .060695 on the refit and overtake maker. No precise choice between near ties follows from the printed digits.

Horizon matters even on the same market. Combine the two original groups of first hours from seeds 845001–845024 and 9550000–9550023. Separately use both hours together on the first 24 of these paths. Keep each market seed together across modes and divide the gain ratio by the square root of elapsed seconds. Both comparisons use the same underlying market within a seed. Their samples overlap.

| Mode difference | First hour, 48 paths | Two hours, 24 paths |
|---|---:|---:|
| Common, mixed minus taker | $.001703\pm.006864$ | $-.000810\pm.011429$ |
| Rebate, maker minus mixed | $.098530\pm.017168$ | $.088234\pm.029500$ |
| Toxic, taker minus maker | $.043913\pm.004801$ | $.049481\pm.007864$ |

Toxic retains a clear lead on both horizons. Rebate clears three errors at one hour but reaches only 2.991 at two hours. Common changes sign well within the uncertainty of either comparison. These are finite-horizon Sharpe estimates. The operating comparison above uses the full period and the long-run covariance of account gains.

**Matched price, size and clock changes.** For market index $j$ starting at zero in preset order, use eight paths starting at seed $34150000+10000j$. Each has three complete windows of at least 48 times the longer of the baseline and changed decision intervals. Repeat selected comparisons with 24 new paths beginning 1,000 seeds later, doubling the minimum duration. The 1,773 settings comprise 1,020 initial tests and 753 refinements. If the taker cannot open, enter zero directly. Otherwise use the last two windows with [paired rates and funding corrections](#comparing-paid-edge-on-matched-paths). Remove the old lot’s mean-zero spot change only for refined estimates on isolated continuous books. Report increments and slopes in units of $g_0=wz_0/\Delta$ per second at the original interval, with three standard errors on each side. A bracket needs stable endpoint signs across windows and cohorts. A change of tick can skip zero. The Toxic maker's short windows leave all five elasticity denominators unresolved. The longer [fee test](#a-daily-check-on-the-toxic-maker) retains the order price through the stated range.

**Common inventory and curvature.** Use residence seconds in each second hour for the calendar law. Relaxation uses the magnitude of the largest nonstationary eigenvalue on the periodic clock. Refit Common with steps of 6 and 20 decisions using just the original 24 histories, and separately with the original step and an indicator of a reported outstanding ticket, giving 25 states. Common mixed leads at all three settings, but its relaxation times at 6, 12 and 20 decisions are 2.431, 3.604 and 6.789 seconds. The extra order indicator gives 4.076 seconds. Fitted mode ordering is more stable here than the time over which inventory risk persists.

At one decision regress joint cash and contract-mark differences on $1,X,X^2$ on the second-hour decision intervals of the 24 histories sampled at every decision. At fitted relaxation $\tau$ use physical starts after 120 decisions, with a further offset ranging over the 60 decision phases of the Common minute. Use two paths per phase on Common and 96 starts on each isolated market from seeds beginning at 9650000. A phase under operating credit can stand for every hour position of that phase. Add the average eligible payment over those possible funding dates. Conditional linearity in the gain makes this valid for the two regression coefficients. Do not use averaged funding in the return law.

On Common the decision curvatures in maker, taker and mixed were −104.88, −84.42, −89.81 with deletion SE 35.12, 41.04, 42.02. The second cohort gave −65.99, −68.23, −57.86 with SE 21.42, 40.31, 40.43. All point estimates were negative. Only the second maker result cleared three SE. For 240 more paths per mode from seeds 69790000–69790239, choose the offset uniformly from 0 through 59 with seed 69790900. At the three fitted relaxation horizons the curvatures were 89.83, 96.57 and 11.12 with SE 435.87, 452.16 and 467.23. Both slopes and curvatures at relaxation are unresolved even before allowing for uncertainty in $\tau$. Separate normal equations using $X/w$ agreed with the shared regression throughout the deletion calculations. [T §11.2] [T §11.3]

**What does the choice of mark earn?** Keep every order, trade, contractual payment and group of fitted outcomes fixed. Let $b_j$ be the contract basis in phase $j$ and $F_j=q_j b_j$, with $F_0=0$ at inception. Marking those same trades at spot changes each representative gain $Y$ on transition $i\to j$ to $Y+F_i-F_j$. The [diagonal transformation](#accuracy-of-a-numerical-profile) preserves all four long-run cumulants. At finite time multiply the original transform's terminal vector by $\exp(-\theta F_j)$. Since $|F_j|\le z_0w$, the two finite log transforms differ by at most $|\theta|z_0w$. The new valuation is an accounting test only. It supplies no spot feed to the strategy and never changes the legal settlement basis.

Across 24 projections the four rate differences were below $3.74\times10^{-11}$ relatively. Recomputing all transitions versus changing only the terminal weight gave relative transform differences below $5.2\times10^{-9}$ on 384 comparisons, with $T=12\Delta,3600,86400,2592000$ seconds and $\theta\sqrt{c_2T}=\pm.075,\pm.15$. The largest observed log change was below .094 of the bound. On Common even maker has a negative fitted spread contribution against the execution-time outside midpoint. The positive contribution from the gap to fair value includes the actual concession at the trade. Adding a second profit for convergence of the mark would count it twice. [T §1.6] [T §14.1]

#### A daily check on the toxic maker

On Toxic flow, the spread gain of the passive dealer and the loss on informed fills nearly cancel. The spot move on old inventory adds considerable noise. Start empty and simulate full days with the contractual funding dates. For each realized gain $Y$ and prior-position spot revaluation $G$ use both the original observations and the [compensated tests](#accuracy-of-a-numerical-profile). In the latter, compare $Y-G$ to the same mean, and $e^{\theta Y}-Z_\theta+1$ to the same four transforms, using $L_T$ above. Subtract basis revaluation from the old-position channel before forming $G$. Use whole paths for standard errors. Never subtract the informed move paid on shares just acquired.

The initial 24 two-hour training histories produced a fitted one-day gain of .201949 currency. The first 24 independent days gave .254682 with SE .148452. After removing the prior position’s spot gain they gave .399887 with SE .028081. The raw mean and all four transforms passed, but the compensated mean missed by 7.049 standard errors. The four compensated transforms missed by 6.38 to 6.97 standard errors. Repeat with four times as many days, starting at 55615024. The raw mean was .438989 with SE .079269. Both negative raw tilts missed, by 3.128 and 3.057 standard errors. The compensated mean of .387649 with SE .015276 missed by 12.156 and all four compensated transforms missed by more than eleven. Reject the original fit.

The rejected model also put the fifth percentile of one-day ROI in $[-5.41262,-5.38986]$, allowing for inversion error. On those 96 independent full days the fifth percentile was −4.10021, with pointwise 95% [rank interval](#accuracy-of-a-numerical-profile) $[-4.71333,-2.51876]$. Even the worst realization lay above the model interval. This comparison uses actual terminal gains without subtracting the old exposure.

The problem is visible before propagating a single transition. Take the sample mean of $Y-G$ for each two-hour cohort and multiply it and its standard error by twelve to express the rate in currency per day. This scaling compares rates only. It leaves opening transients and cannot supply a day distribution. The original training sample gives $.197283\pm.114485$, close to its own fitted daily mean. The independent two-hour cohort starting at seed 845001 gives $.653213\pm.125150$. Both cohorts have much more uncertainty than the longer validation sample. Enforcing the first two moments of old spot exposure still leaves sampling error in the price paid at execution.

**Which fills pay?** Replay both cohorts, recording the matching event on every passive fill. For a signed execution $z$ at price $P$, count $z(S_{-}-P)-|z|f_M$ and the simultaneous move on the new shares. Only a direct external sweep draws a fresh informed flag. A refresh can execute against a stale quote after the mark has already moved. Spread repair can also cause a fill. The table gives counts and net contributions in currency per day, with one standard error across whole paths. The last cash row includes old-position basis changes, funding and messages. [Book and flow](environment.md#price-signals-and-the-book) [T §1.6] [T §14.1]

| Event | Original fills | Original rate | Second fills | Second rate |
|---|---:|---:|---:|---:|
| Direct sweep | 27,830 | $4.3721\pm.0924$ | 28,325 | $4.6086\pm.0764$ |
| Outside book refresh | 15,476 | $-4.0465\pm.0606$ | 15,457 | $-3.9002\pm.0755$ |
| Spread repair | 10 | $.0121\pm.0038$ | 16 | $.0040\pm.0027$ |
| Other cash | — | $-.1404\pm.0249$ | — | $-.0592\pm.0396$ |

In the first cohort the refresh executions earned 4.67955 against the outside midpoint but lost 3.93039 against the contract mark before fees. The direct sweeps paid 4.55664 in informed moves. Of the direct fills, 6,904 and 7,066 were informed in the two cohorts. Applying the one-quarter flag probability to the other fills as well would overcharge the dealer by 2.55519 and 2.55305 per day on these paths. On a direct reducing fill the informed move on the old lot offsets the move on the new shares exactly. After removing the old spot revaluation the new-share charge must remain. Switching only the flag in 72 paired executions across six markets verified both the opening and closing identities. All 48 replays recovered every recorded cash channel.

Retain the original histories and add 208 independent two-hour training paths, seeds 10155000–10155207, on the six-second grid. Both clock fits and calendar residence use all 232 paths. The one-decision regression still uses the 24 fully sampled histories. The extension changes neither the trading rule nor the conditional calibration equations. Every validation set excludes all training seeds.

After the change the two-hour compensated rate is $.398444\pm.035522$ per day. The projected day mean from the empty account is .396317. At the original charges the long-run fitted edge is $4.585438\times10^{-6}$ currency per second and Sharpe is .00173058 per square-root second. The average daily charge increases by $86400f_TV_f$ per unit fee scale. Thus the [fixed-price calculation](#when-does-a-fee-change-only-the-cash) gives a break at 1.201041. Estimate its finite-path counterpart with $1+\overline{Y-G}/(f_T\bar V)$ for filled volume $V$ over that same path. Invert the three-standard-error test of $Y-G-(s-1)f_TV$ to retain covariance between paid gain and volume. [Paired ratios](#comparing-paid-edge-on-matched-paths)

**Training uncertainty.** To measure the effect of the two-hour sample, hold the 512 extra openings fixed. Delete one entire history at a time and recompute row probabilities and calibrated mean gains. For transition matrix $P$ and column of expected cash $g$, append $g$ to $P$ and append a bottom row of zeros ending in one. Multiplying in date order puts the expected cumulative cash in the last column, since the first two steps contribute $g_1+P_1g_2$. Use the paid matrix only at the end of each hour. The hour, day and month means agreed with the calculator within $2.824\times10^{-10}$ relatively at all three sample sizes. The [deletion errors](#comparing-paid-edge-on-matched-paths) below measure uncertainty of the fitted mean conditional on the extra openings. They are separate from uncertainty in the validation days.

| Two-hour histories in order of inclusion | Fitted day gain | Training SE | Range after deleting one history |
|---:|---:|---:|---:|
| 24 | .201949 | .111569 | .162918–.250552 |
| 96 | .365591 | .056127 | .350960–.378923 |
| 232 | .396317 | .035480 | .390413–.401958 |

**How sensitive is the monthly loss?** Allocate the 232 histories cyclically in seed order within each training set to four groups of 58. Refit each separately, keeping the same 512 openings. Group 1 starts at 815001 and 10155000. The cash variance rates agree to within 1% but the lower bound for monthly loss in group 1 is more than 36 times the upper bound in group 2. These intervals bound inversion error within each fit. The spread across groups illustrates uncertainty about the fitted law. The buffer scale $1/(CR^*)$ is in multiples of committed margin.

| Group | $10^6\mu$ | $10^6 c_2$ | Strict loss in a day | Strict loss in 30 days | Buffer scale |
|---:|---:|---:|---:|---:|---:|
| 1 | 3.60065 | 6.99005 | [0.343296, 0.345446] | [0.014065, 0.014277] | 4.8544 |
| 2 | 5.54705 | 7.04828 | [0.268520, 0.270449] | [0.000380, 0.000389] | 3.1774 |
| 3 | 5.23277 | 7.01881 | [0.279701, 0.281669] | [0.000729, 0.000745] | 3.3543 |
| 4 | 3.98909 | 7.02457 | [0.327945, 0.330057] | [0.007632, 0.007757] | 4.4032 |

The two operating contours agreed to within $3.04\times10^{-9}$ relatively. Log growth had opposite signs at $-(1\pm10^{-6})R^*$ on every fit. The two inversions used 65,536 and 131,072 bins with wrap tolerances $10^{-9}$ and $10^{-14}$ respectively. Their strict loss, quantile and ES intervals overlapped in all eight comparisons. The table rounds the finer intervals outwards. [Finite distributions](#accuracy-of-a-numerical-profile) [T §20.5]

The first independent 24-day sample started at 55615000, with a break estimate of 1.20272 and range [1.15996,1.24551]. On the original 96-day retry the estimate was 1.19675 with range [1.17346,1.22005]. Both are diagnostics for the rejected fit. Use fresh days to test the revised fit.

At seeds 56150000–56150023 six days lost money. Raw gain averaged .275026 with SE .128395 and the largest raw discrepancy was 1.138 standard errors. Compensated gain averaged .330965 with SE .024648. Its mean was 2.651 standard errors below target. The positive outer transform missed by 3.010665 standard errors. The fourfold retry used 96 independent days at seeds 56150024–56150119.

**The revised fit passed the retry.** Raw gain averaged $.463073\pm.078797$ and compensated gain $.379080\pm.016670$ in currency, with one standard error. Across the mean and four transforms, the largest discrepancies were .848 and 1.043 standard errors respectively, rounded up. Reversing the chronological product on the unbinned gains shifted the tests by less than .00000461 standard errors. The fee break estimate was 1.19226, with paired three-error range [1.16688, 1.21764]. This covers the fitted 1.201041.

There were 23 losing days out of 96. The 95% binomial interval [.13614, .36907] covers the entire fitted one-day loss interval. All five fitted quantiles fell within their pointwise 95% rank intervals. The 1% and 99% intervals each have an unbounded end at this sample size. The raw worst 5% averaged −6.07384 in units of margin, compared with −6.05251 in the projection. These checks leave substantial uncertainty in the tails, especially over thirty days. [Finite returns](#finite-horizon-distribution-inventory-and-convexity)

#### Why a higher fill fraction can cost the maker money

On Toxic flow, changing E15's decision interval $H$ also changes how long each quote can trade. Let $A(H,L)$ be the expected gain per second over the first hour when a quote expires $L$ seconds after effect. Keep the observation delay, effect delay and refresh mesh at .125 seconds each. Use the original rule for every decision, including the outstanding ticket check. Set $L=H$ for E15. For comparison, change only expiry to $L=.5$ for $H\ge.5$. A change in expiry can change the next eligible submission and the entire subsequent position path. [Order timing](environment.md#two-local-executions-against-a-moving-mark) [arXiv:1806.05849 pp. 5–9]

Estimate $A$ by averaging $(Y-G)/3600$ over seeds 845001–845024, starting flat. Use the [old spot correction](#a-daily-check-on-the-toxic-maker) separately for each path, retaining actual funding, basis changes, informed moves on new shares and costs. The last column is the mean of within-path differences, with one standard error across seeds. Rates are in millionths of a currency unit per second. The fill fraction averages the ratio of executions to submissions within each history.

| Decision interval (s) | Fill fraction at $L=H$ | $A(H,H)$ | $A(H,.5)$ | Change from extending expiry |
|---:|---:|---:|---:|---:|
| .25 | .2383 | $23.694\pm2.002$ | — | — |
| .5 | .3065 | $6.641\pm1.647$ | $6.641\pm1.647$ | 0 |
| .75 | .3460 | $-2.077\pm1.510$ | $5.246\pm1.952$ | $-7.323\pm1.678$ |
| 1 | .3745 | $-3.776\pm1.382$ | $2.286\pm1.596$ | $-6.063\pm1.266$ |
| 2 | .4329 | $-11.587\pm1.033$ | $1.348\pm1.019$ | $-12.935\pm.976$ |
| 4 | .4826 | $-9.271\pm1.024$ | $.749\pm.757$ | $-10.020\pm.813$ |
| 16 | .5400 | $-4.307\pm.445$ | $.157\pm.391$ | $-4.464\pm.314$ |

At two seconds, spacing alone changes the mean by $-5.292\pm1.457$ relative to the half-second policy. Extending expiry then raises the fill fraction from .3040 to .4329. It adds .02498 executions per second, but the concession against the mark just before each fill falls by 9.805 per second in the table's units. Informed moves on new shares cost another 3.147. Fees, submissions and old basis changes contribute −.375, +.121 and +.271, with zero net change in funding on these paths. The increased fill probability accompanies worse execution prices. The first-hour estimates at .75 and one second lie within three standard errors of zero. They cannot locate a stationary break-even interval.

All 312 histories reconciled to the paid channels in each of three consecutive 1,200-second windows. The two half-second runs agreed path by path. At every larger spacing the paired expiry and spacing changes summed to the total change on each path. Deleting whole seeds recovered the reported standard errors. [Matched interventions](#comparing-paid-edge-on-matched-paths)

#### Direct integration of immediate trades against the mark

Use the [isolated taker integral](environment.md#checking-taker-profiles-without-fitting-transition-counts) with signed lots $q=-1,0,1$. Every previous IOC is resolved before the next source image. A refreshed book has at least one lot at the [first executable price](environment.md#execution-of-the-first-protected-ioc). Condition on both local signs and spot modulo one tick at source and effect. Split the source integral at rounded touch changes and where the mark minus or plus $H$ is on the tick grid, for $H=0,w/2,3w/8+f_T$. These capture the [reduction, opening and protection thresholds](environment.md#two-local-executions-against-a-moving-mark). Obtain the actual order for each $q$, charge each submission, match its limit at effect and integrate the funding sign on the previous position at each payment. Marking at spot changes the gain by a [bounded endpoint term](#accuracy-of-a-numerical-profile) and leaves operating cumulants unchanged. This calculation uses no fitted transition counts. [T §2.5] [T §11.3] [arXiv:1806.05849 pp. 5–9]

Edge and variance below are per second in currency and currency squared. Sharpe is per square-root second. Shape times are in seconds. Held is the calendar fraction with either sign of one lot. The [equivalence of taker and mixed](environment.md#two-local-executions-against-a-moving-mark) extends these results to mixed on Toxic flow, Jump-prone and Funding carry.

| Isolated taker | Edge | Variance | Sharpe | Signed skew time | Kurtosis time | Held |
|---|---:|---:|---:|---:|---:|---:|
| Calm small-tick | 7.644117e-6 | 2.546447e-9 | .1514816 | 2.733505 | 3.563219 | .6949683 |
| Large-tick | 4.263494e-5 | 2.827288e-8 | .2535600 | 1.049560 | −.142634 | .8111099 |
| Toxic flow | 1.396053e-4 | 8.061423e-6 | .04916953 | −.022254 | .787037 | .8078690 |
| Jump-prone | 2.839783e-5 | 1.977281e-7 | .06386324 | −.095027 | 7.875824 | .8175222 |
| Rebate venue | 2.396362e-5 | 6.489765e-8 | .09406715 | −.024854 | 1.403128 | .7854269 |
| Funding carry | 1.528473e-5 | 6.265181e-8 | .06106480 | −.075383 | −2867.258 | .8257325 |

Going from 16 to 20 Gauss–Legendre nodes on each source and effect interval changed the four cumulants by less than $2.77\times10^{-11}$ relatively. At 12 nodes the [full exponential](#numerical-verification-and-interpretation) on two 24-point contours at $.65,.9$ divided by cycle SD reproduced them within $1.12\times10^{-7}$ relatively. The [calendar covariance sum](#variance-when-a-payment-occurs-once-per-cycle) matched edge and variance within $3.48\times10^{-13}$ relatively at 16 and 20 nodes.

Relative to direct integration, the largest absolute percentage discrepancies in edge, variance and Sharpe were 3.148%, 1.387% and 2.815% or less in the [baseline fits](#checking-the-local-concession-profile) and 1.315%, 1.477% and 1.634% or less on refit. Each measured holding fraction differed from the integral by less than 2.275 estimated standard errors across 24 independent second hours per cohort. Large-tick kurtosis time and Jump-prone skew time are negative, as in the baseline fit. Funding carry skew time is negative despite two positive fitted estimates. On Funding carry the taker and mixed mean funding contribution is a small credit of $1.844\times10^{-10}$ per second here. Scaling funding by $s$ gives $10^8V(s)\simeq2.0849203-.0000417895s+4.1803028s^2$.

Replacing each applicable fitted immediate-trade Sharpe by this integral changes the baseline leader only on Funding carry. Taker and mixed exceed the original maker estimate .059581 and its refit .057229. Maker still uses a fitted model. The second-hour advantage over maker was $.013672$ with SE $.011019$, so the mode ranking there remains uncertain.

#### Finite returns from actual execution ticks

For the six continuous isolated takers, use the following direct calculation in preference to the fitted return law in E15's profile. It also applies to mixed on Toxic flow, Jump-prone and Funding carry. The integral uses the order and settlement law at the published parameters. The fit estimates the same returns from a limited number of trading histories and pools different order states. All returns are fractions of initial margin at illustrative inputs under operating credit. A difference of a few percent in estimated edge can move a monthly return distribution by several of its own standard deviations.

**Clock and cash.** Keep the original mesh $m$ and decision interval $4m$. Use the [same execution integral](#direct-integration-of-immediate-trades-against-the-mark) for the ordinary effect-to-effect matrix $U$ and the matrix $P$ with funding on the old lot. Let $N$ be decisions per hour. Starting flat, the first actionable publication is at $3m$. Advance from the initial spot to that time, average the two independent fair signs, then integrate the first instruction through effect at $5m$ to obtain the tilted row $a$. For $d$ hours the terminal transform is
$$
 a U^{N-2}(P U^{N-1})^{d-1} z.
$$
The first hour has $N-1$ decisions before its endpoint. The last funding date falls at the terminal time, before any further order. The final effect leaves $3m$ of price exposure. Given signed lots $q$ and effect basis sign $b$, the terminal factor at cash tilt $t$ is
$$
 z_{q,b}=e^{3m\psi(tqz_0)}
 \sum_{j=\pm1}\frac{1+bj e^{-3mr_D}}{2}
 \exp\{t[qz_0wj-qz_0P_0F(jw)]\}.
$$
Here $\psi$ is the [isolated spot exponent](#accuracy-of-a-numerical-profile). The first cash term restores the terminal basis since the calculation marked fills at spot. The payment uses the same final sign. Omitting either term changes the fixed-start law. [T §11.2] [T §14.1] [T §14.4]

**Checks.** Expand all matrices through degree four after centering each decision at the operating mean and scaling by the operating standard deviation over an hour. Restore the shift for $dN-1$ decisions. The first four finite cumulants at 16 and 20 nodes per interval agreed within $6.13\times10^{-8}$ relatively. Independently differentiate the unexpanded product on two 24-point complex contours with radii .65 and .9 divided by the same scale. At both 12 and 16 nodes the largest relative difference from the 20-node series was below $2.37\times10^{-7}$ over the twelve returns.

| Isolated taker | Days | Mean | SD | Skew | Excess | Mean error (SD) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Calm small-tick | 1 | 3.302293 | 0.07416486 | 0.005624429 | 4.123804e−05 | −0.3110 |
| Calm small-tick | 30 | 99.06779 | 0.406214 | 0.001026932 | 1.374695e−06 | −1.7041 |
| Large-tick | 1 | 18.41846 | 0.2471209 | 0.003485259 | −1.649829e−06 | +0.1809 |
| Large-tick | 30 | 552.549 | 1.353544 | 0.0006363348 | −5.50273e−08 | +0.9910 |
| Toxic flow | 1 | 60.30974 | 4.172832 | −0.0005075064 | 9.109316e−06 | −0.1233 |
| Toxic flow | 30 | 1809.285 | 22.85563 | −9.265803e−05 | 3.036409e−07 | −0.6753 |
| Jump-prone | 1 | 12.26807 | 0.6535131 | −0.001048705 | 9.11587e−05 | −0.3777 |
| Jump-prone | 30 | 368.0361 | 3.579493 | −0.0001914722 | 3.038516e−06 | −2.0693 |
| Rebate venue | 1 | 10.35237 | 0.3744013 | −0.0005363125 | 1.624071e−05 | +0.1860 |
| Rebate venue | 30 | 310.5686 | 2.050699 | −9.792241e−05 | 5.413312e−07 | +1.0215 |
| Funding carry | 1 | 6.603232 | 0.3678665 | −0.0009091968 | −0.0331865 | −0.5648 |
| Funding carry | 30 | 198.0903 | 2.014903 | −0.0001703858 | −0.001106196 | −3.0941 |

**Test against actual executions.** Repeat the [finite-start tests](#checking-the-local-concession-profile) with the integrated law in place of the fitted law. Hold no lot before delivery. For an endpoint after $N$ decision intervals, propagate the opening image through its first order and $N-2$ ordinary steps. Include the spot increment from the last effect to the endpoint and the final contract basis on the surviving lot. Include one terminal funding payment at an hour and none at $12\Delta$. Never submit at the endpoint. Compute the mean by adjoining expected gain to the transition, and each transform at its actual tilt.

For the six isolated continuous takers, check the raw mean and four transforms at the original tilts. The largest absolute gaps in simulation standard errors are 1.312 on the 128 short paths per market from seed 9450000, 2.059 on the 24 first hours from 845001 and 1.249 on the 24 separate first hours from 9550000. The largest is on Funding carry at the positive outer tilt. On Toxic flow, Jump-prone and Funding carry the corresponding 528 taker and mixed opening and closing records matched exactly. Count each pair once. Across 1,056 path evaluations all 90 comparisons passed on their first attempt. Changing from 16 to 20 integration nodes per interval moved the targets by less than $3.613\times10^{-12}$ relatively and the gaps by less than $9.865\times10^{-10}$ standard errors. These checks reuse the original physical samples and provide no independent evidence on longer horizons.

The mean error column above gives fitted minus direct mean in units of direct horizon SD. The largest absolute relative discrepancies in mean and SD were below 3.148% and .697% respectively. On Funding carry the fitted skew was +.001061 at one day and +.000191 at thirty days. The second fit also gave positive skew at both horizons. Its largest mean discrepancy was on Large-tick at thirty days, +3.7212 SD. The return shape and the location of the distribution are separate sources of uncertainty.

**Quantiles and downside.** Invert the [finite transform](#accuracy-of-a-numerical-profile) on 4,096 cells over the mean plus or minus eight standard deviations with 12 nodes per price interval. Use the eight-uniform smoothing law with total radius 16 cells. For standardized gain $Z=(Y-EY)/s$ with $s$ its horizon SD, set $B=E[e^{5Z}+e^{-5Z}]$. After allowing for smoothing, let $a$ be the remaining half-width in SD. Applying the positive exponential on each tail bounds outside mass by $B e^{-5a}$. Integrating this bound from $a$ to infinity and adding the amount up to $a$ bounds the outside absolute cash moment by
$$
 (|EY|+s(a+1/5)) B e^{-5a}.
$$
Use these in the common numerical bounds. The terminal gains include the final mark and funding even on a day with no closing trade.

| Isolated taker | Days | Q01 | Q05 | Q50 | Q95 | Q99 | ES05 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Calm small-tick | 1 | 3.130053 | 3.180412 | 3.302224 | 3.424412 | 3.475147 | 3.149536 |
| Calm small-tick | 30 | 98.12302 | 98.39969 | 99.06772 | 99.73612 | 100.0132 | 98.23005 |
| Large-tick | 1 | 17.84415 | 18.01219 | 18.41831 | 18.82521 | 18.99402 | 17.90916 |
| Large-tick | 30 | 549.4006 | 550.3227 | 552.5489 | 554.7758 | 555.6987 | 549.7573 |
| Toxic flow | 1 | 50.59991 | 53.44488 | 60.31009 | 67.1734 | 70.01646 | 51.70047 |
| Toxic flow | 30 | 1756.109 | 1771.687 | 1809.285 | 1846.882 | 1862.458 | 1762.135 |
| Jump-prone | 1 | 10.74713 | 11.19285 | 12.26818 | 13.34289 | 13.788 | 10.91955 |
| Jump-prone | 30 | 359.7077 | 362.1477 | 368.0362 | 373.9241 | 376.3634 | 360.6516 |
| Rebate venue | 1 | 9.481162 | 9.736428 | 10.3524 | 10.9682 | 11.22328 | 9.57991 |
| Rebate venue | 30 | 305.7974 | 307.1952 | 310.5687 | 313.9419 | 315.3395 | 306.3382 |
| Funding carry | 1 | 5.750031 | 5.997753 | 6.603289 | 7.208513 | 7.455937 | 5.845996 |
| Funding carry | 30 | 193.4028 | 194.7757 | 198.0904 | 201.4048 | 202.7773 | 193.9339 |

The outside mass bound was below $3.2\times10^{-12}$. Each printed quantile and lower 5% average has numerical radius below .067 horizon SD on this grid, including display rounding. Halving the number of cells moved the estimates by less than .0006 SD. Intervals from 512 and 1,024 cells also intersected their 4,096-cell counterparts, as did a separate 16-node calculation with 512 cells over ten SD on each side. These checks include inversion error conditional on the integrated transition law. Quadrature accuracy is assessed separately.

At full resolution all 60 quantile intervals and all 12 shortfall intervals are disjoint from the corresponding fitted intervals. A shift of the center can move all six statistics together. For example, on Funding carry the one-day direct median is about 6.6033 against a fitted 6.3954. The thirty-day fitted mean is 3.0941 direct SD below the integrated mean. The error grows because a persistent rate difference accumulates in proportion to elapsed time while the SD grows as its square root. Multiplying an inversion interval by a safety factor would leave that rate difference in place.

**Strict loss.** Use the finite transform before smoothing. Divide each nonnegative product by its largest row sum, carrying the logarithm of that divisor separately. Apply the [two finite loss bounds](#accuracy-of-a-numerical-profile) to each law with its own minimizing trial tilt and horizon SD. The first pair of bounds overlaps in all twelve comparisons. Adding the size-weighted lower bound separates three monthly cases. The columns below enclose the natural logarithm of the strict loss probability for each numerical law. “Higher” and “Lower” compare the fitted probability with the direct one. Overlap leaves the order unresolved.

| Isolated taker | Days | Direct log loss | Fitted log loss | Fitted probability |
| --- | ---: | ---: | ---: | ---: |
| Calm small-tick | 1 | [−1174.555, −1083.254] | [−1169.477, −1078.295] | Overlap |
| Calm small-tick | 30 | [−32989.028, −32497.711] | [−32839.375, −32348.741] | Overlap |
| Large-tick | 1 | [−3226.561, −3076.385] | [−3240.867, −3090.340] | Overlap |
| Large-tick | 30 | [−93103.440, −92289.238] | [−93524.242, −92708.103] | Overlap |
| Toxic flow | 1 | [−135.370, −104.173] | [−133.410, −102.449] | Overlap |
| Toxic flow | 30 | [−3286.117, −3125.158] | [−3233.093, −3073.429] | Overlap |
| Jump-prone | 1 | [−214.600, −174.611] | [−206.249, −167.019] | Overlap |
| Jump-prone | 30 | [−5446.925, −5238.008] | [−5214.997, −5010.275] | Higher |
| Rebate venue | 1 | [−437.749, −380.028] | [−450.001, −391.538] | Overlap |
| Rebate venue | 30 | [−11706.625, −11400.466] | [−12056.336, −11746.067] | Lower |
| Funding carry | 1 | [−350.806, −301.668] | [−336.865, −288.993] | Overlap |
| Funding carry | 30 | [−9308.204, −9048.642] | [−8921.210, −8668.410] | Higher |

These probabilities are very small on both calculations. Use the 16-node values above. Moving from 12 to 16 nodes changed original log endpoints by less than .000103 and the stronger lower estimates by less than .00523. The smallest gap between disjoint intervals exceeded 23 in log units. For another check, widen the Gaussian range from 12 to 16 conditional SD, keep up to 40 arrivals per jump type and sign, and lower the joint net mass cutoff from $10^{-21}$ to $10^{-32}$. Across 505 fixed arguments including six zeros, log transforms moved by less than $3.60\times10^{-10}$. With the same trial minimum the stronger lower bound moved by less than .00162.

For the [shock truncation check](environment.md#checking-taker-profiles-without-fitting-transition-counts), shift the Gaussian and Poisson means by the actual tilt. Bound the remaining count tail by its first omitted mass divided by one minus the next probability ratio. On retained counts below the joint cutoff, pair opposite jump sums to weight the discarded mass by the hyperbolic cosine of the tilted jump. Include the diffusion transform. At the tested arguments the unnormalized omitted exponential moment per two meshes was below $7.42\times10^{-20}$ on the original grid and $1.28\times10^{-29}$ on the wider grid. Including the worst allowed fill relative to spot, message cost and funding gives upper estimates of $1.52\times10^{-13}$ and $1.33\times10^{-23}$ respectively. These estimates concern individual steps. They give no certified error for the logarithm after many payments.

**Operating losses and drawdowns.** Use the same effect grid and settlement order with real cash tilts. For $N$ decisions per hour form $M=U^{N-1}P$, with funding only on the last step. The growth rate is $\log\rho(M)/3600$. The hourly endpoint differs from the last effect by a fixed clock phase. A cyclic rotation of the product has the same nonzero eigenvalues, and marking the inventory at the contract basis instead of spot is a diagonal conjugation. The [loss rate and drawdown root](#edge-risk-and-tails) therefore apply at the hourly boundaries. Drawdown here is the stationary current drawdown. A maximum over all intervening execution times requires a separate path calculation.

The signed lot is bounded. On each step spot has finite exponential moments at every real tilt. A protected execution is at most the bounded basis, displacement, half-spread and rounding distance from effect spot, plus the bounded charges. The payment is also bounded. Thus all real tilts are finite. From either holding sign there is positive probability of a run without an eligible offset and with repeated adverse price changes. On the quadrature grid the full cycle connects every state with positive mass. The table gives $\iota$ per second and $R^*$ per currency unit.

| Isolated E15 taker | Direct $\iota$ | Fitted $\iota$ | Direct $R^*$ | Fitted $R^*$ |
|---|---:|---:|---:|---:|
| Calm small-tick | 0.012537698 | 0.012480223 | 7165.5021 | 7169.4474 |
| Large-tick | 0.035605385 | 0.035766987 | 3755.4047 | 3758.873 |
| Toxic flow | 0.0012056934 | 0.0011857361 | 34.446303 | 34.156816 |
| Jump-prone | 0.0020208324 | 0.0019329725 | 280.71855 | 273.12054 |
| Rebate venue | 0.004398323 | 0.0045316606 | 728.58316 | 747.90368 |
| Funding carry | 0.0034909699 | 0.0033442755 | 1172.2898 | 1178.3194 |

The largest differences were on Jump-prone, where the fit understated the two exponents by 4.35% and 2.71% respectively. At 16 and 20 nodes use the [positive vector bounds](environment.md#checking-taker-profiles-without-fitting-transition-counts) on each of 1,286 growth evaluations. Changing resolution moved the two answers by less than $1.08\times10^{-12}$ relatively. At relative offsets of $10^{-4}$ on either side of each minimizing tilt both values were higher. At $-R^*(1\pm10^{-6})$ growth changed sign with absolute values above $4.83\times10^{-9}$ per second. Root residuals were below $1.71\times10^{-14}$ per second.

Independently shift the Gaussian and both Poisson means before cutting the tails. Use 48 counts per sign, joint mass cutoff $10^{-25}$ and 14 Gaussian SD. At each minimum, root, both root offsets and most negative argument used in the search, the 60 comparisons agreed within $9.40\times10^{-15}$ per decision. Restoring the terminal basis by conjugation and [reversing the loss process](#edge-risk-and-tails), including the order of payments, changed growth by less than $4.93\times10^{-16}$ per second.

#### Taker sensitivity to a fee change

In the [immediate-trade integral](#direct-integration-of-immediate-trades-against-the-mark), vary both fees by $(s-1)f_T$. Recompute the IOC at every source. Let $P$ be the effect-to-effect transition, $a$ its expected gain column in half-spread lots including the expected payment divided by the number of decisions per hour, and $\pi P=\pi$. This averaging works for the mean because settlement changes no order. Write $m=\pi a$ and solve $(I-P)h=a-m\mathbf1$, $\pi h=0$. From $\pi'(I-P)=\pi P'$ and $\pi'\mathbf1=0$,
$$
m'=\pi a'+\pi P'h.
$$
At $s=1$ the protection threshold exceeds the opening gap on all six books. Inside a price cell the fee contribution is $-u_{fT}$ times expected fills. For side $e$ and source basis sign $b$, the protected tick changes at spot fraction $[e(3w/8+s f_T)-bw]/\Delta_{\rm tick}$ modulo one. Moving that integration limit adds its speed $ef_T/\Delta_{\rm tick}$ times the stationary source density there times the **left minus right** expected cash, including charges on misses. Apply the same difference to expected next $h$ for the continuation term. [Tick and admission rule](environment.md#two-local-executions-against-a-moving-mark) [T §2.5] [T §11.3] [arXiv:1806.05849 pp. 5–9]

The first three columns divide the derivative contributions by $m$. Their sum is the baseline elasticity. The last column is operating edge in currency per second just below the [activation ceiling](environment.md#two-local-executions-against-a-moving-mark) $s_i$.

| Isolated taker | Fixed fills | Order changes | Continuation | Elasticity | $s_i$ | Edge at $s_i-10^{-5}$ |
|---|---:|---:|---:|---:|---:|---:|
| Calm small-tick | −.362566 | −11.145861 | 1.092785 | −10.415642 | 35/32 | 8.327303e-10 |
| Large-tick | −.175042 | −.078775 | .052216 | −.201601 | 325/36 | 5.319179e-12 |
| Toxic flow | −.301579 | −.002089 | .009516 | −.294153 | 55/12 | 1.473631e-11 |
| Jump-prone | −.244470 | −.071328 | .036682 | −.279115 | 33/8 | 5.657903e-11 |
| Rebate venue | −.602172 | −.595322 | .244648 | −.952845 | 45/16 | −2.880986e-12 |
| Funding carry | −.237011 | −.097445 | .053301 | −.281155 | 35/8 | 2.297128e-11 |

On Calm, the wide fee perturbations already cross into inactivity. On Rebate, edge changes from positive to negative between $2.781039$ and $2.781040$ while the IOC can still trade. Bisection gave $2.78103953343<s_*<2.78103953354$ at both resolutions. At $2.782,2.79,2.8,2.81,2.8115,2.81249$ the edges were negative. At or above $s_i$ the flat account earns zero because the single boundary at equality has zero probability at each positive source time. In the other five markets $s_i-10^{-5}$ is the highest positive scale tested. These tests leave open other crossings and mixed-mode sensitivity. The next calculation locates the supremum of profitable fees in five markets.

**Checks.** Use $0,1$, offsets $\pm1/4,\pm1/8,\pm1/64,\pm1/128,\pm1/256$ from one, the seven interior eighths from one to $s_i$, and offsets $-.001,-.00001,0,.00001$ from $s_i$. Across these 138 evaluations, increasing the quadrature order from 16 to 20 changed nonzero edge by less than $2.69\times10^{-11}$ relatively and baseline elasticity by less than $4.15\times10^{-11}$. The other evaluations gave zero exactly. Combine the last three centered differences with weights $(1,-20,64)/45$ to cancel the quadratic and quartic errors. Relative discrepancy from the moving-boundary derivative was below $1.03\times10^{-12}$. A separate calculation summed actual tick crossings, paired opposite signs and inventories and used the one-mesh conditional mean funding sign. All 45 rate comparisons agreed in sign and within $5.59\times10^{-18}$ currency per second absolutely, including both sides of the Rebate bracket.

#### How changing the price law affects the immediate order

When a local taker has no resting orders, an increase in external flow can still change its edge. The spot also moves on informed opportunities that miss. More arrivals change the distribution of the executable quote by the time the order reaches the book. On the six continuous isolated books, the protected limit is fixed at a given publication. Depth at the first executable level suffices for one lot. The following elasticities use the [integrated orders](#direct-integration-of-immediate-trades-against-the-mark). They apply to the identical mixed cases too, since changing these inputs preserves the price tests.

Vary one of spot volatility, informed move or arrival intensity by a factor $s$ near one. Across a half step let $K$ be the total informed count with mean $a$, let $J$ be its signed contribution to the spot move, and let $Z$ be the residual move in units of the diffusion SD $v$ after subtracting both informed and news jumps. At fixed total move, differentiating the Gaussian density and the Poisson weights at $s=1$ multiplies each joint weight by
$$
 Z^2-1,\qquad ZJ/v,\qquad K-a,
$$
respectively. The first derivative includes the density normalizer, the second moves the conditional mean by $J$ and the third differentiates $e^{-sa}s^K$. Here both signs of the count are retained before grouping equal jumps. The conditional mean spot increment on an old lot stays zero. All three absolute derivative integrals are finite by the Gaussian moments and finite moments of the counts. On a compact positive scale interval the integrated second derivatives are bounded by moments of polynomials in the counts and standardized residuals, so the integrated first-order remainder is quadratic. [Spot increment law](environment.md#checking-taker-profiles-without-fitting-transition-counts) [T §11.3]

Apply the multipliers from effect to source and from source to the next effect. For each normalized quadrature row subtract the row average multiplier. Differentiate both the expected cash and the transition probabilities by the product rule and use the [same stationary equation](#taker-sensitivity-to-a-fee-change) as for fees. Divide by the baseline mean. The final two columns instead recompute the entire law at the two indicated offsets and divide the centered slope by that same mean.

| Isolated taker | Volatility | Informed move | Flow | Informed move, ±⅛ | Informed move, ±¼ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Calm small-tick | −0.0443827 | −0.0121131 | −0.0080509 | −0.0120657 | −0.0119219 |
| Large-tick | −0.0123476 | −0.0277614 | −0.0193515 | −0.0270543 | −0.0248848 |
| Toxic flow | −0.0308203 | −0.3873697 | −0.1811275 | −0.3303044 | −0.2369377 |
| Jump-prone | −0.0629198 | −0.0248532 | −0.0645226 | −0.0250421 | −0.0281486 |
| Rebate venue | −0.0338358 | −0.0937219 | −0.1054597 | −0.0940446 | −0.1026977 |
| Funding carry | −0.0420453 | −0.0549446 | −0.0364912 | −0.0546202 | −0.0536722 |

In Toxic flow, a quarter-width difference recovers only about 61% of the local sensitivity to the informed move. A change in the size of a jump can move the executable order across several ticks. In Large-tick the effect of that move in the publication-to-execution segment contributes −.06736 to elasticity, partially offset by +.03960 from the segment leading up to publication. Holding the distribution of source states fixed would miss this offset.

**Checks.** For the derivatives retain 32 counts per sign, joint net masses at least $10^{-26}$ and 14 Gaussian SD. On all 18 derivatives, 16 and 20 nodes agreed within $2.47\times10^{-10}$ relatively. Independently recompute cash rates at offsets $\pm1/64,\pm1/128,\pm1/256$. The [three-width combination](#taker-sensitivity-to-a-fee-change) agreed with the derivatives within $1.92\times10^{-10}$ relatively at both resolutions. Include the baseline, offsets $\pm1/8,\pm1/4$, scales $.5,2,4$ and also zero for flow and informed move. All 252 settings paid positive edge, with no detected break. The two resolutions agreed within $4.62\times10^{-7}$ relatively. For the largest discrepancy, half volatility on Large-tick, 24 and 28 nodes agreed within $4.16\times10^{-11}$. These are pointwise tests. The signs of the baseline derivatives leave open whether edge ever crosses zero.

**Is there a last profitable volatility?** On these six continuous books the answer for E15 taker is no. A protected order still executes at the current outside price. The model retains the predictive link between the two dislocation signs however far spot travels. Increasing spot volatility alone can therefore leave the mean positive at arbitrarily high risk. This conclusion needs operating credit and a market that supports signed prices. It gives no guarantee that all intermediate volatilities are profitable. [Order protection](environment.md#two-local-executions-against-a-moving-mark) [T §2.5] [T §14.1]

Use half-spread lots per decision. Put $D=|d_D|/w$, $\tau=\Delta_{\rm tick}/w$, $f=f_T/w$, $c=c_{\rm new}/(wz_0)$, $r=e^{-r_D\Delta/2}$ and $\lambda=r^2$. Let $d$ be the current source dislocation sign. For $3/8+f>1/2$ a taker can only submit in direction $-d$. A flat dealer and a dealer with signed position $q=d$ have the same [eligible fraction](environment.md#two-local-executions-against-a-moving-mark) $\rho$. Other holdings forbid this ticket.

Let $v=\sigma\sqrt{\Delta/2}/w$ increase. Conditional on the previous effect and the signs, the next source tick fraction approaches uniform by the [wrapped Gaussian bound](environment.md#when-fees-prevent-an-immediate-trade). Conditional on an admitted ticket and both effect signs the probability of execution tends to one half. Indeed, write $X$ for the spot move in trade direction to effect, divided by $w$. With $A=D+3+3/8+f+3\tau/2$, the fill and the event $X<0$ can only differ if $|X|\le A$. This follows by allowing two units for the change of basis, $D+1$ for the unrounded touch, half a tick for its projection and one tick for protection. The symmetric density is bounded by $K=1/(v\sqrt{2\pi})$, so this event costs at most $2AK$ in probability.

For any effect signs the tick rounding error is periodic in $X$, bounded by $\tau/2$ with mean zero per tick. Its integral over $X<0$ against the spot density is bounded by $\tau^2K$. To see this, take a primitive vanishing at zero, bounded by $\tau^2/2$ by cancellation over full ticks. Integrate by parts using total variation at most $2K$ for the Gaussian mixture, since each translated Gaussian rises and falls by $K$. Thus on the limiting fill the expected receipt against effect spot, given effect basis and displacement signs $b',d'$, is $d(b'+Dd')-1-f$.

These uniform errors pass to stationary means. At successive source times retain $(q,d,b)$ with $b$ the basis sign. Even after conditioning on earlier effects and the current signs, the unobserved source fraction has the same uniform error bound. Integrating it out gives the limiting transition on twelve states up to a vanishing error. Its cube is strictly positive. The dealer can keep its inventory for one step while the source signs change to any desired pair. Two further steps permit any change of inventory via flat, with either final sign pair. A holder unable to close on the first step needs all three steps to reverse. Any limit of the stationary marginal vectors solves these limiting balance equations and hence is unique. Equivalently, the finite mean correction from the [stationary equation](#taker-sensitivity-to-a-fee-change) turns uniform row errors into a vanishing error in mean reward. The basis sign becomes independent of inventory and displacement. Reflection gives mean position zero, so mean funding vanishes even with a nonzero base rate.

Write $p=\Pr(q=0)$, $z=E[qd]$ at the source. Balance of openings and reductions gives $p=\Pr(q=d)=(1-p+z)/2$. The fill probability is $p\rho$. On a fill the position changes by $-d$, independently of subsequent sign transitions in this limit. Thus $z=\lambda(z-p\rho)$. With $E[dd']=r$, the result is
$$
 p=\frac1{3+\lambda\rho/(1-\lambda)},\qquad
 \lim_{v\to\infty}\frac{\mu\Delta}{wz_0}
 =2p\rho\left(\frac{Dr-1-f}{2}-c\right).
$$
At the baseline fees the limits in table order are 0.0002124175, 0.06314897, 0.1378173, 0.07588747, 0.01805367 and 0.07581858. Each is strictly positive. On Toxic flow, Jump-prone and Funding carry the same holds for mixed.

**Verification.** Partition both the source and effect ticks at every quoted price or order threshold. Integrate affine receipts on each piece and solve the source balance with a half chance of filling an admitted order. Use $L=1/(8u_{fT})$ and activation ceiling $H$. At $s=1,(1+L)/2,(1+H)/2,(1+7H)/8$ in each of the six isolated continuous markets, the 1,344 policy calls and 384 execution price segments reproduced the submission widths and conditional receipts within $1.51\times10^{-15}$ absolutely. All 24 chains agreed with the stated flat probability and operating gain per decision within $1.30\times10^{-14}$ and $1.92\times10^{-13}$ relatively. Mean funding per settlement had absolute value below $8.54\times10^{-14}$ half-spread lots. Multiplying the augmented transition matrices for a whole hour with a single payment at the last decision reproduced the operating gain per decision within $2.42\times10^{-12}$ relatively.

#### Why a near-idle taker can still carry risk

Raise the taker fee toward the [last active price](environment.md#two-local-executions-against-a-moving-mark) on an isolated continuous P1 book. Take the long-run limit **before** approaching the ceiling. The dealer spends about two thirds of its time exposed even as trade frequency tends to zero. Once the last opening disappears an account started flat stays flat. On Funding carry the increasingly long holding times have an additional cost in variance.

Measure prices in $w$ and cash in $M=wz_0$. Put $\tau=\Delta_{\rm tick}/w$, $D=|d_D|/w$, $N=H_F/\Delta$, and write
$$
\epsilon=(s_i-s)u_{fT}/\tau,\qquad P_0 F(Bw)/w=k_0+k_1 B,\quad B=\pm1 .
$$
Keep the original mesh $m=\Delta/4$. Near the ceiling the protection test implies the entry test. For fixed source signs the only possible side has one source interval of length $\epsilon$ as a fraction of a tick. The protected order there is at the opposing touch. At its limiting endpoint, the mark lies $D-1+\tau/2$ through that touch. [First protected IOC](environment.md#execution-of-the-first-protected-ioc) [T §2.5]

**Cash per submission.** Orient signs by the dealer side $e$. Write $b,b'$ for oriented basis at source and effect, and $d'$ for oriented displacement sign at effect. The source displacement sign is $-1$. Each sign independently persists with probability $(1+e^{-2r_Dm})/2$. Let $X$ be the oriented spot increment on those two meshes, with CDF $F_X$ and $M_X(v)=E[X\mathbf1_{X\le v}]$. Write $a=b'-b+D(1+d')$. Relative to the source touch, the unrounded opposing price at effect is $\tau/2+a+X$. Improvement by at least $j$ ticks including execution at $j=0$ requires $X\le-a-j\tau$. At the limit price, a fill against spot nets $3/8-b+X$. Add actual improvement. Allocate the mean funding change $-Lb'$ per fill using the [inventory recurrence](environment.md#when-a-fee-removes-profit-before-the-last-trade), where $L=k_1 e^{-r_D(\Delta-m)}/[N(1-e^{-r_D\Delta})]$. The constant part cancels by [reflection](environment.md#when-a-fee-removes-profit-before-the-last-trade) in the mean only.

Average over fair $b$ and both sign transitions. The limiting fill probability $p$ and mean gain $g$ per submission, including failed tickets, are
$$
 p=E F_X(-a),\qquad
 g=-\frac{c_{\rm new}}M+
 E\!\left[(3/8-b-Lb')F_X(-a)+M_X(-a)+\tau\sum_{j\ge1} F_X(-a-j\tau)\right].
$$
For example, on Rebate the conditional gains at $b=-1,+1$ are .347217 and −.358024. A positive gap to the contractual mark need not cover the cost of trading when the contract itself has a basis. [T §14.1] [T §14.4]

**Position balance.** At scheduled effects track signed lots $i=-1,0,1$, both signs and spot modulo one tick. With no order the last three coordinates have a transition density bounded below by a positive constant against their product uniform law. This follows from the positive sign probabilities and [wrapped Gaussian component](environment.md#when-fees-prevent-an-immediate-trade). Splitting off that common mass at every step gives geometric convergence. At a fixed small $\epsilon>0$ a held lot can close from either sign, and a flat dealer can miss, both with positive probabilities bounded below over starting phases. Follow this by a common source image and a miss with positive density over the next effect phase. The same coupling gives a unique stationary law.

To see why the source basis is asymptotically fair even given a ticket, average functions over the two signs and spot phase at each fixed position. Denote this projection by $J$. With no order the transition commutes with $J$ and is the identity on its range. For a bounded test function, changing from no orders changes its one-step expectation by $O(\epsilon)$ uniformly, since each source density is bounded and the action intervals shrink. The same bound holds for the first two cash moments with bounded terminal weights. Conditional on the source phase the translated spot increments have uniformly bounded moments by the Gaussian and Poisson tails. For the expansion, integrate first over the effect spot phase for each integer tick change. The eligibility endpoint moves linearly. Its integrand has bounded derivative on the eligible side because the two diffusion densities are smooth and summable over tick translations, including their derivatives with the first two cash powers. The Poisson counts have all these moments. Thus the first-order expansion has an $O(\epsilon^2)$ remainder. Summing the no-order powers on the centered space $(I-J)$ gives a bounded inverse for identity minus that transition. Stationary balance there makes the centered part of the stationary measure $O(\epsilon)$. Propagating to the next source through a bounded density gives the same error in density, so conditioning on an interval of width $\epsilon$ preserves the uniform leading weights within each position.

From flat, each side can trade with probability $\epsilon p/2+O(\epsilon^2)$ per decision. From a held position only the exit has that probability. Thus the first-order change on the three averaged rows is
$$
 A=\frac p2\begin{pmatrix}-1&1&0\\1&-2&1\\0&1&-1\end{pmatrix}.
$$
Balancing flows gives probabilities $1/3+O(\epsilon)$ for each of the three positions, hence submission probability $2\epsilon/3+O(\epsilon^2)$. The signed and centered occupancy columns have eigenvalues $-p/2,-3p/2$ under $A$. For a one-step eigenvalue near one, solve the centered row equation using the bounded inverse above. The off-diagonal blocks between the two spaces are each $O(\epsilon)$, so substituting back changes the three-row equation only by $O(\epsilon^2)$. Geometric contraction bounds the centered inverse near the unit circle, so a competing root must have $\lambda=1+\epsilon z$ for bounded $z$. Divide the reduced equation by $\epsilon$. Its matrix is $A-zI+O(\epsilon)$ with derivative $-I+O(\epsilon)$, by differentiating the bounded inverse. The determinant changes sign near each of the three simple real roots of $\det(A-zI)$ and stays away from zero outside small disks about them. Within each disk the derivative differs from the nonzero derivative at the limiting root by less than half its magnitude for sufficiently small disks and $\epsilon$. Integrating along a segment between two proposed zeros then excludes a second zero. Consequently
$$
 \mu/\epsilon\longrightarrow 2Mg/(3\Delta),\qquad
 \epsilon\,\tau_{\rm rel}\longrightarrow 2\Delta/p .
$$

**Variance.** Work on whole funding cycles and mark at spot, which changes only bounded endpoint terms. Write $Y$ for cycle gain, $P$ for its transition and $u-Pu=E[Y\mid J_0]-EY$ with stationary mean zero. Here $J_0,J_N$ denote states at the two cycle boundaries. Summing the [conditional covariance series](#variance-when-a-payment-occurs-once-per-cycle) gives $H_F c_2=\operatorname{Var}Y+2E[(Y-EY)u(J_N)]$. The same block elimination for $P$ gives $I+N\epsilon A+O(\epsilon^2)$ on the averaged coordinates. At zero width the average conditional cash for each signed lot is $-Mk_0 i$.

If $k_0=0$, the averaged right side after elimination is $O(\epsilon)$. Hence $u$ stays bounded, and its centered component converges to the no-trade solution. Its position-only component contributes zero in the limit since each frozen position has zero mean cash. At fixed position the spot increments are independent of the basis. The funding sign covariance decays by $\rho=e^{-r_DH_F}$ per payment. Summing both lag directions and averaging $i^2$ gives, for spot variance rate $v$,
$$
 c_2\longrightarrow \frac23\left[z_0^2v+\frac{(Mk_1)^2}{H_F}\frac{1+\rho}{1-\rho}\right].
$$
If $k_0\ne0$, the signed column instead gives $u=-2Mk_0 i/(N\epsilon p)+O(1)$. With probability tending to one the lot survives a whole cycle. The leading product in the covariance series yields
$$
 \epsilon c_2\longrightarrow \frac{8(Mk_0)^2}{3H_FNp}.
$$
For $g\ne0$ the Sharpe magnitude decays as $\Theta(\epsilon)$ in the first case and $\Theta(\epsilon^{3/2})$ in the second. [T §11.3] [T §14.4]

| Isolated taker | $p$ | $g$ | Limit of $\mu/\epsilon$ | Limit of $c_2$, or $\epsilon c_2$ for Funding |
|---|---:|---:|---:|---:|
| Calm small-tick | .44470020 | .19517154 | 5.204574e-5 | 3.928022e-10 |
| Large-tick | .44470023 | .04432570 | 5.910093e-6 | 7.343897e-9 |
| Toxic flow | .45800383 | .00613883 | 2.455530e-6 | 6.497646e-6 |
| Jump-prone | .44748660 | .11315746 | 1.131575e-5 | 1.439563e-7 |
| Rebate venue | .44482634 | −.00540356 | −7.204752e-7 | 4.432531e-8 |
| Funding carry | .44471882 | .11485576 | 5.742788e-6 | 3.372918e-10 |

For the five positive limits the supremum of profitable fees is exactly the activation ceiling. On Rebate there is a losing interval before inactivity. At $\epsilon=2^{-21}$, Funding carry has signed position correlation .999905 after one hour. Its actual variance rate there is .00070736 currency squared per second.

**Verification.** Sum the [signed jump mixture](environment.md#when-a-fee-removes-profit-before-the-last-trade) through 40 counts per sign, retaining masses above $10^{-24}$ and at least 14 diffusion standard deviations for improvements. The stated count and normal tail bounds apply since execution differs from effect spot only by bounded signs and rounding after choosing the actual tick. A separate calculation used 48 counts, a $10^{-26}$ cutoff, disjoint execution ticks and the actual order and fill rules. The 288 policy calls and 52,544 execution cells reproduced all 36 conditional and averaged $p,g$ values within $3.26\times10^{-13}$ relatively. Compare $\epsilon=2^{-j}$ for $j=6,9,12,15,18,21$ with 16 and 20 nodes per interval. Cycle derivatives reproduced the covariance calculation to relative error below $1.46\times10^{-11}$. For each scaled quantity use $(8f(\epsilon)-f(8\epsilon))/7$ to cancel linear error. Combining $2^{-21}$ and $2^{-18}$, the extrapolations of holding probability, flat-to-held probability divided by $\epsilon$, scaled edge, scaled relaxation time and the tabulated variance quantity agreed with their limits to within $4.11\times10^{-7}$ relatively at both resolutions.

At the finest scale, rounding interval endpoints to twelve decimals changed variance by up to $3.32\times10^{-7}$ relatively. Recompute the source intervals as exact fractions at widths $2^{-21}$ and $2^{-25}$ before placing the quadrature nodes. Using $(16f(2^{-25})-f(2^{-21}))/15$, the five finite variance estimates agreed with their limits within $8.24\times10^{-14}$ relatively and the scaled Funding carry limit within $6.54\times10^{-11}$. At the narrower width each position probability differed from a third by less than $7.39\times10^{-9}$.

#### Taking on a slower clock

In the [immediate-trade integral](#direct-integration-of-immediate-trades-against-the-mark), change only the spacing $H=4rm$ of decisions, keeping the original mesh $m$, observation and effect delays $m$ each, and hourly settlement. On the six continuous isolated books the order still uses the image at $jH-m$ and matches at $jH+m$. The prior IOC has resolved, the message window has reset and the same price tests apply. Let $V,W$ propagate the [two signs and spot phase](environment.md#checking-taker-profiles-without-fitting-transition-counts) for $2m$ without orders, respectively from effect to source and source to effect, accruing the held lot's spot change. Propagate from effect to the next source with $(VW)^{r-1}V$. Follow this by the usual execution integral to obtain an ordinary step $U$ or paid step $P$. Use $U^{N-1}P$ for $N=3600/H$. The [intermediate sign](#variance-when-a-payment-occurs-once-per-cycle) at $jH$ determines funding on the **old** position before the IOC. This chronological product retains dependence across consecutive payments even at $N=6$. [T §2.5] [T §11.3] [T §14.1] [arXiv:1806.05849 pp. 5–9]

For a separate one-day mean, start flat with independent fair signs and evolve spot from $P_0$ to the first usable image at $H-m$. After the first execution use $U^{N-2}(PU^{N-1})^{23}$. Hold from the last effect to day end for $H-m$, adding the final funding payment and the terminal basis mark. There is no order at inception or at day end. The four edge columns are currency per second. The last two columns give operating Sharpe per square-root second and fixed-start day gain in currency at $H=600$ seconds.

| Isolated taker | 60 s | 120 s | 300 s | 600 s | Sharpe | Day mean |
|---|---:|---:|---:|---:|---:|---:|
| Calm small-tick | 3.525129e-8 | 1.762565e-8 | 7.050259e-9 | 3.525129e-9 | .0001776480 | .0003123890 |
| Large-tick | 1.293651e-6 | 6.468253e-7 | 2.587301e-7 | 1.293651e-7 | .001504525 | .01114650 |
| Toxic flow | 2.042279e-6 | 1.021139e-6 | 4.084557e-7 | 2.042279e-7 | .00008011704 | .01758987 |
| Jump-prone | 1.782591e-6 | 8.912954e-7 | 3.565182e-7 | 1.782591e-7 | .0004696090 | .01535092 |
| Rebate venue | 6.409735e-7 | 3.204868e-7 | 1.281947e-7 | 6.409735e-8 | .0003043325 | .005530079 |
| Funding carry | 2.011895e-6 | 1.006293e-6 | 4.025172e-7 | 2.012586e-7 | .0009168892 | .01732615 |

Including the original clocks, increasing the quadrature order from 16 to 20 changed edge, variance and day mean by less than $9.3\times10^{-14},9.44\times10^{-13},2.97\times10^{-12}$ respectively in relative terms. All 24 slower day means were positive. The [mixed equivalence](environment.md#two-local-executions-against-a-moving-mark) still applies on Toxic flow, Jump-prone and Funding carry. These cases establish class `min` with a lower bound of 600 seconds on the largest profitable decision spacing. They do not identify a break-even interval or apply to slower delivery of the mark.

#### When a protected order arrives late

A five-minute decision interval can be profitable even where one second in transit would exhaust the advantage. Set $H=300$ seconds between E15 taker decisions. Keep the original publication delay of one mesh $m$. Vary only the delay $l$ from submission to effect, in whole meshes from $m$ through $150-m$ seconds. Gains below are in half-spread lots $M=wz_0$ per decision. Each displayed pair differs by one mesh. The [identical mixed orders](environment.md#two-local-executions-against-a-moving-mark) on Toxic flow, Jump-prone and Funding carry give the same results. [T §2.5] [arXiv:1806.05849 pp. 5–9]

| Isolated taker | Last positive delay (s) | Next delay (s) | Gain at last positive | Gain at next delay |
|---|---:|---:|---:|---:|
| Calm small-tick | 103.375 | 103.4375 | .00000634825 | −.00000244346 |
| Large-tick | 52.5 | 52.75 | .000421567 | −.0000503333 |
| Toxic flow | .875 | 1 | .0294989 | −.00772625 |
| Jump-prone | 8 | 8.5 | .0106427 | −.00180803 |
| Rebate venue | 5.75 | 6 | .00197826 | −.00294433 |
| Funding carry | 96 | 97 | .00101585 | −.000353386 |

Use the [delayed IOC calculation](environment.md#decision-interval-and-time-to-effect) with a different price anchor and position rule. The previous IOC has resolved before the next publication. In units of $w$, write $\tau=\Delta_{\rm tick}/w$, $f=f_T/w$, $D=|d_D|/w$, $\beta=3/8+f$. Measure prices in the trade direction so a purchase has positive sign. At the original fees $\beta>1/2$ on all six books. A protected cross therefore satisfies even the opening test. Relative to the protected limit the source mark is $\beta+u$, where $u$ is the outward rounding distance. The dislocation points against the trade. Rounding the source contra quote gives eligibility for $0\le u<z$, up to endpoints, where
$$
 \delta=D-1+\tau/2-\beta,\qquad z=\min(\delta,\tau).
$$

Let $b,b'$ be the oriented basis signs at source and effect, $d'$ the effect dislocation sign, and $X$ the oriented spot change over $h=m+l$ seconds. Put $d=\delta-(b'-b)-D(1+d')$. A fill improved by at least $j$ ticks requires $X\le d-u-j\tau$, including $j=0$ for a fill at the limit or better. At the limit a fill earns $3/8+u-b+X-Lb'$ against spot after allocating [mean funding](environment.md#when-a-fee-removes-profit-before-the-last-trade), where $L=k_1e^{-r_D(H-l)}/[12(1-e^{-r_DH})]$ with $k_1$ as in the [rare-order limit](#why-a-near-idle-taker-can-still-carry-risk). The constant part cancels by reflection. The order law, including missed executions, is independent of funding.

First use independent fair source signs and uniform tick phase. Set $p_k(t)=E[(t-X)_+^k]$ and $D_k(t)=p_k(t)-p_k(t-z)$. Conditional on the signs, integration over $u$ gives
$$
 F_b=D_1(d)/\tau,\qquad
 G_b=-\frac{c_{\rm new}z}{M\tau}+(3/8-b-Lb'+d)F_b
      -\frac{D_2(d)}{2\tau}+\sum_{j\ge1}D_1(d-j\tau).
$$
The second moment term subtracts the integrated distance $d-u-X$ on fills. The sum credits each executable tick of improvement once. Average over the fair source basis and the two sign transitions over $h$ to obtain $F,G$ from flat. On a held lot only the opposite direction is eligible, giving $F/2,G/2$. Subtract $G/(3F)$ times the change in occupancy from each gain. Its conditional mean becomes $2G/3$ in both rows and the correction telescopes. The [relative density error](environment.md#decision-interval-and-time-to-effect) $\eta$ after $H-h$ seconds bounds the error in this mean by
$$
 \eta\left(D+2+\tau/2+f+L+c_{\rm new}/M+|G|/(3F)\right).
$$
Indeed, after pricing the actual tick, the trade gain against effect spot is bounded by the basis, displacement, half-spread, rounding and charges. The bound also applies conditional on the previous effect, so it requires no approximation to the stationary inventory weights.

Across 5,244 settings, 2,006 gave positive edge. Each market changed sign once on the grid. The smallest absolute mean exceeded .000002443 and the largest bound on source error was below .000000066. Use the same [Poisson and normal cutoffs](environment.md#decision-interval-and-time-to-effect) as for the delayed IOC. With the baseline effect delays the six results agreed with the [chronological calculation](#taking-on-a-slower-clock) within $3.48\times10^{-13}$ relatively.

At the twelve displayed settings a second calculation conditioned on total jump counts, convolved the fair signs and integrated over individual execution ticks. It used 12 and 20 quadrature nodes on each source interval, 23,040 policy calls and 621,504 one-lot matcher checks. The three-position balance reproduced the uniform-source gains and flat fill probabilities within $2.25\times10^{-11}$ and $8.89\times10^{-15}$ relatively. Retaining the previous effect signs as well, then settling on the old position every twelfth decision, changed gain by less than $1.78\times10^{-14}$ in absolute units. These numerical checks leave delays between mesh times and beyond the tested range open.

#### A small average funding debit can still dominate variance

On Funding carry, multiply the base, basis slope and absolute cap of the funding rate by the same nonnegative scalar $s$. The capped cash at the actual eligibility date is multiplied by $s$. E15 reads neither the rate nor running wealth. Operating credit leaves the entire order and position path unchanged by induction on event times. Write the actual gain over a horizon as $A+sF$, with $F$ the original signed payments and $A$ all other cash. Conditional on the same groups of histories, the mean rate is therefore affine. The variance rate is
$$
 V(s)=V(0)+2s\lim_{T\to\infty}\operatorname{Cov}(A,F)/T+
 s^2\lim_{T\to\infty}\operatorname{Var}(F)/T .
$$
The limits follow by applying the same finite-state cumulant calculation at three distinct scales and solving for the three coefficients. To make this comparison use the original grouping of observed gains, even when their new sums would belong to different bins. [T §11.2] [T §14.1]

| Mode | $10^8V(s)$ | Sharpe at $s=0$ | Sharpe at $s=1$ | Excess time at $s=0$ | Excess time at $s=1$ |
|---|---|---:|---:|---:|---:|
| Maker | $1.852183+.052903s+3.774975s^2$ | .104892 | .059581 | 8.684 s | −2708.179 s |
| Taker and mixed | $2.016416+.022196s+4.183803s^2$ | .104516 | .059346 | .443 s | −2944.133 s |

The maker's mean debit of $7.5311\times10^{-8}$ per second takes about half a percent of its edge before funding. Yet variance more than triples. The signed, bounded payment at a fixed time is a material source of the negative excess time. It is possible for a large negative rate coefficient to coexist with a modest daily excess, here about −.03134 for maker.

Fit $V$ at $0,1/2,1$. On all three modes the affine mean and quadratic variance matched the calculator within $10^{-8}$ relatively also at $1/4,3/4$. At $0,1/2,3/4$ replay seeds 815001, 815010 and 815024 through the physical book in each mode. The 27 complete two-hour histories matched the original records with only the stated cash changes to absolute plus relative tolerance $10^{-12}$. Reassigning the paid steps to new bins gave a maximum relative variance change of $2.64020\times10^{-7}$ at zero funding for maker. This decomposition would fail if the funding debit could force liquidation or induce a different order.

#### A terminal lot in the local concession strategy

Take negative dislocation of magnitude $D$ at the initial P1 bid $B_0$ in price units. From the first positive mesh time keep the mark close to $B_0+D+w+\phi\,\text{tick}$ for $.42\le\phi\le.48$. The outside price cells stay unchanged. On Calm the mark is at least $.542w$ through the ask against the $.535w$ immediate threshold. On all eight books the dealer submits one buy at $\Delta$. In maker require a single uninformed sale at about $1.4\Delta$. On Common the dealer improves the old bid. On the other books take a reach near three half-spreads. The [reduced flow law](environment.md) includes outside priority in the reach test. One lot therefore suffices even on Large-tick, where the dealer joins the old bid. On Slow block the sale enters the clearing at $2\Delta$. In taker and mixed the IOC can buy at the outside ask. Keep that bid below the mark through the remaining observations so no offset qualifies. These are open price and timing conditions on a finite path. [T §2.5] [T §14.1]

In the final quarter-decision allow $n$ same-sign news shocks, on A1 in Common, on P1 in isolated books with news. On Calm and Large-tick use informed opportunities with reach in $(-w,0)$, which miss but still move the mark. There is no outstanding owner order. The [held-lot bound](#fixed-horizon-tails-with-a-held-lot) applies on either side before numerical caps. Across all 24 cases, at $\phi=.42,.45,.48$ and one, three or nine such shocks of either sign, 432 paths at $60\Delta$ matched the signed gain change $q n J$ in magnitude to $1.1\times10^{-12}$ relatively. Another 24 hour-long paths with $\phi=.45$ and signed counts $-3,1,9$ in maker, taker and mixed respectively had absolute gain errors below $8\times10^{-16}$, including settlement.

### Sizing at an unchanged reservation price

The two experiments in [Risk from the two latest mark changes](environment.md#risk-from-the-two-latest-mark-changes) use the same [variance allowance](../easy/E16-sizing-exposure-from-realized-mark-variance.md). At the three delivered marks $M,M+\eta a,M$, the latest two increments have zero sum and mean square $a^2$. The cap is two when $a\le1.5$, one for $1.5<a\le3$ and zero beyond three. The experiment ties this signal to demand or to the terminal shock. The ordinary physical presets impose neither tie. A pair of noisy increments alone cannot identify a conditional variance. [T §5.2] [T §5.3] [B2 pp. 24–33] [C3 pp. 52–54] [arXiv:1207.6325 pp. 10, 14–16]

#### Paid gains over two visits

First take the one-second visits in `variance_service`. Write $b=15/8$ tick-lots, $r=c/b$ and $y=1-x(1-p)$. Conditional on a pair type, $k$ is equally likely to be one or two. In the ordinary pair the buy and sale at distances two earn $2k(2-1/8)=2bk$. In the displaced pair the mark moves two ticks against each held lot. A passive fill one tick back from the contra best earns three ticks before fees. On two actual fills, $k[2(3-1/8)-2]=2bk$. Two immediate fills earn $k[2(2-3/8)-2]=2bk/3$. Interim moves out and back cancel on carried shares. A passive miss on the first displaced visit predicts a second miss under this particular law. The maker sends two orders in each visit on a miss. A fill instead consumes the allowance on its side and leaves only the opposite ticket on the second visit. The immediate-only dealer sends at most one order per visit. At $k=1$ an offset can request two lots, but the second customer or protected best supplies just one. Every pair therefore ends flat through actual matching. [T §2.5] [T §10.1]

| Branch | Probability | Maker gain | Taker gain | Mixed gain |
|---|---:|---:|---:|---:|
| Ordinary | $1-x$ | $2bk-3c$ | $0$ | $2bk-3c$ |
| Displaced, customers arrive | $xp$ | $2bk-3c$ | $2bk/3-2c$ | $2bk/3-3c$ |
| Displaced, absent | $x(1-p)$ | $-4c$ | $2bk/3-2c$ | $2bk/3-3c$ |

If a pair trades, the two executions are a second apart. At a uniformly chosen time within an independent pair, each nonzero position $-2,-1,1,2$ has mass $A/8$ with $A=y,x,1$ respectively for maker, taker and mixed. The flat mass is $1-A/2$ and the mean square in lots is $5A/4$. An endpoint-only position law would put all mass at zero.

For each mode represent the normalized pair gain as $m_I+s_I Z$, where $I$ is Bernoulli of parameter $u$, $Z$ is an independent fair sign and the values are

| Mode | $u$ | $m_0$ | $s_0$ | $m_1$ | $s_1$ |
|---|---:|---:|---:|---:|---:|
| Maker | $1-y$ | $3-3r$ | $1$ | $-4r$ | $0$ |
| Taker | $x$ | $0$ | $0$ | $1-2r$ | $1/3$ |
| Mixed | $x$ | $3-3r$ | $1$ | $1-3r$ | $1/3$ |

Put $D=m_1-m_0$, $L=s_1^2-s_0^2$ and $U=u(1-u)$. Conditioning on $I$ gives $M=m_0+uD$ and centered gain $(I-u)D+s_I Z$. The second through fourth moments of $I-u$ are $U,U(1-2u),U(1-3U)$. In the third power the cross term has expectation $3DUL$. In the fourth, use $E[(I-u)^2s_I^2]=U[s_0^2+(1-u)L]$, retain $E[s_I^4]$ and subtract three times squared variance. Hence

$$
\begin{aligned}
 V&=s_0^2+uL+UD^2,\\
 K_3&=UD[(1-2u)D^2+3L],\\
 K_4&=U[(1-6U)D^4+6(1-2u)D^2L+3L^2]
       -2[(1-u)s_0^4+u s_1^4].
\end{aligned}
$$

The four rates are $b^n/2$ times $M,V,K_3,K_4$ in order. The two seconds in a pair matter for the units of all four rates and both shape times. Direct rational enumeration over 11 ticket charges and 12 values each of $x,p$ gave the same four cumulants in all 4,752 mode and parameter combinations. The companion separately checks 72 rates by replay through the shared FIFO matcher. A further check of all 72 branches over mode, pair type, size and the two signs verified delivery, execution role, tick, size, fill time and cash.

**Comparing modes.** Choose the largest signed $M/\sqrt{2V}$ on positive-variance modes. Require a positive mean to prefer trading to abstention. With both means positive the sign of $M_i^2 V_j-M_j^2 V_i$ suffices. At $c=1/8,p=3/5$ all active means are positive. For $0<x<1$, substituting $t=x/(1-x)$ and removing positive factors gives the following comparisons.

| Difference | Polynomial with the same sign |
|---|---|
| Maker minus mixed | $748440-331221t-491531t^2$ |
| Taker minus mixed | $-342216+140589t+625t^2$ |
| Maker minus taker | $8555400+1211115t-2367899t^2$ |

Each has one positive root. In $x$ they are $.48512238,.70660493,.68490757$ in table order. The third crossing is below mixed. At $x=0$ maker and mixed tie, taker stays flat. At $x=1$ taker leads. If $x=1,p=0$ at a positive charge, maker pays a constant $4c$ without trading and has undefined Sharpe. The ordering is fee dependent. At $c=3/8,p=.597$, mixed leads at very small positive $x$, maker passes it, mixed regains first place and taker eventually overtakes both. The three switches occur at $x=.26675522,.48055340,.63385044$.

#### Infrequent displacements

Fix $0<c\le3/8$, $0<p<1$ and let $x$ decrease to zero. Maker and mixed have limiting $M=3-3r,V=1,K_4=-2$. Their third cumulants before rescaling are asymptotic to $-x(1-p)(3+r)[(3+r)^2-3]$ and $-8x/3$ respectively. Taker has a positive nonzero gain only with probability $x$. In each positive order through four its leading cumulant is $x$ times the corresponding raw moment of $1-2r+Z/3$, since products of two raw moments cost another factor of $x$. Substitution gives the shape times and Sharpe orders of the profile. All taker and mixed pair gains are nonnegative in this range. The strict pair-end loss probability and pair-end drawdown are zero, even though intrapair losses remain possible. [T §11.2]

Maker alone can lose at pair boundaries. Put $H=-\log[x(1-p)]$, $d=4c$, $a=2b-3c>0$. Its negative-tilt transform per pair at $z\ge0$ is

$$
 F(z)=e^{-H+dz}+\tfrac12(1-e^{-H})e^{-az}(1+e^{-2bz}).
$$

At $z=H/d$ the first term equals one. At $z=H/d-\epsilon$ for fixed $\epsilon>0$ it tends to $e^{-d\epsilon}$ while the remaining terms vanish. Strict convexity gives $R^*=H/d+o(1)$. To minimize, put $z=H/(a+d)+v$ and factor out $e^{-aH/(a+d)}$. The remaining expression and its derivative converge on bounded intervals to $e^{dv}+\tfrac12e^{-av}$ and its derivative. The derivative changes sign strictly at $v_0=\log(a/(2d))/(a+d)$, so the unique minimizing offset tends to $v_0$. Consequently

$$
 \iota=\tfrac12\{aH/(a+d)-\log(e^{dv_0}+\tfrac12 e^{-av_0})\}+o(1).
$$

At $x=10^{-8}$ and the nine combinations of $c=1/8,1/4,3/8$ with $p=.3,.6,.9$, the largest relative error across these exponents and all three modes' leading means, variances, Sharpe and shape times was below $3\times10^{-7}$. The finite tilted kernel uses each paid ticket even on a miss. The rare-event calculation concerns this pair law only.

#### The cost of a fixed clip

On the [single customer](environment.md#risk-from-the-two-latest-mark-changes) use exponential loss $E\exp(-\gamma Y)$ at the common deadline, with $Y$ the gain in tick-lots. Starting from the same capital 500 cancels a common positive multiplier. Holding an unclosed position incurs the entire terminal move. With $s$ the customer's sign and $n$ lots executed, the dealer receives cash $sn(100+2s)-nf_M-2c$ above opening cash and holds $-sn$. At the final mark $100\pm J_a$ its gain is $n(2-f_M\mp sJ_a)-2c$. A quiet history produces two lots and an active history of amplitude three produces one. Write $g=2-f_M$. Average over independent signs to get [T §10.1] [T §11.1] [G3 pp. 47–49] [C10 pp. 234–235, 246]

$$
 L_n(J)=e^{-\gamma ng}\cosh(\gamma n J),\quad F=e^{2\gamma c},
 \qquad A=F[\pi L_2(J_1)+(1-\pi)L_1(J_3)].
$$

Maker and mixed have risk $A$ and mean $g(1+\pi)-2c$. Taker does nothing and has risk one. To compare, let a rival quote the best customer limit for free or withdraw on either side after learning $a$. The quantity on each side is fixed **before** seeing the signal. A better sale price or lower purchase price misses, and any worse price for the dealer weakly increases its risk. More than two lots can serve at most two. Crossing the outside spread costs at least ten per lot with nonnegative taker fees. Even one crossed lot gives total gain at most $-10+2g+2\max J_a\le0$ in the box below, including any passive and terminal gain. Such an action cannot beat free abstention. Under each customer sign an optimal menu therefore has risk at least

$$
 B=\min_{n=1,2}\{\pi\min(1,L_n(J_1))+(1-\pi)\min(1,L_n(J_3))\}.
$$

The average over signs and any independent private randomization keeps that lower bound. E04 sees the same flat position, delivered mark and book after both histories. Even its best fixed flat size qualifies for the bound. M16 may defer its fixed ticket and hence forgo the sole customer. H01 has identical equity, peak, breach history, clock and legal position in the two flat histories. Waive its service constraint. This argument is specific to those information sets and controls. It does not cover conditional splitting across tickets, a second chance to trade or a drawdown policy given a separate realized-variance control.

At $\gamma=3/8$, $f_M=1/8$, $c=1/64$, $J_a=a$, write $l=L_1(J_1)$, $d=L_2(J_1)$, $h=L_1(J_3)$. Here $l,d,h<1<L_2(J_3)$. Require $A<\pi l+(1-\pi)h$ and $A<\pi d+1-\pi$. Solving both affine inequalities gives

$$
 \frac{(F-1)h}{l-Fd+(F-1)h}<\pi<
 \frac{1-Fh}{1-Fh+(F-1)d}.
$$

The endpoints are about $.04532644$ and $.97523861$. Outside, the free-submission bound can cease to distinguish the policies. With paid prices and the waived-cost comparison, the shared matcher gives

| Quiet probability | Maker and mixed risk | Best relaxed rival risk | Expected gain |
|---:|---:|---:|---:|
| .25 | .71977933 | .76463793 | 2.3125 |
| .50 | .58685813 | .65863789 | 2.78125 |
| .75 | .45393693 | .48795684 | 3.25 |

There is also a uniform margin on $1/4\le\pi\le3/4$, $11/32\le\gamma\le13/32$, $1/16\le f_M\le3/16$, $0\le c\le1/32$ and $|J_a-a|\le1/16$. The perturbation of $J_a$ changes the terminal shock. Keep observed $a$ fixed, particularly at the inclusive high threshold. Equivalently measure prices and costs in units of $w$ and $wz_0$ and risk aversion in reciprocal $wz_0$. Each $L_n$ increases with $J$ and decreases with $g$. Its log derivative in $\gamma$ is $n[J\tanh(\gamma nJ)-g]$, negative in the quiet case since $17/16<29/16$, positive in the volatile case since $(47/16)\tanh((11/32)(47/16))>31/16$. The corners give $.488<l<1$, $d<.368$, $h<.900$, $L_2(J_3)>1$ and $F<1.026$. Substitution bounds each fixed clip’s excess loss over $A$ from below by

$$
 \frac{.488-1.026\cdot.368-3\cdot.026\cdot.900}{4}=.010058,
 \qquad
 \frac{1-1.026\cdot.900-3\cdot.026\cdot.368}{4}=.011974.
$$

Both differences are rival loss minus E16 loss. Mean gain is at least $(29/16)(5/4)-1/16=141/64$. Direct execution checks cover nine combinations of probability, fees and risk aversion in all three comparisons. A separate enumeration checked the 64 pairs of fixed side menus with withdrawal choices over the two signals.

#### When the last move misleads the dealer

Keep the [single customer](environment.md#risk-from-the-two-latest-mark-changes), default costs and risk aversion above. Let the observed amplitude $a$ and terminal magnitude $J$ each be one with probability $\pi$, three otherwise. Put mass $u$ on each mismatch $(1,3)$ and $(3,1)$, leaving $\pi-u$ and $1-\pi-u$ on the matching pairs. Thus $0\le u\le\min(\pi,1-\pi)$ and the error probability is $2u$. Neither side observes the terminal magnitude at order time. Keep the three signs independent of both magnitudes.

The mean stays $g(1+\pi)-2c$ because the terminal sign remains fair. Set $v=L_2(3)$. Swapping one unit of probability out of each matching pair replaces $d+h$ with $v+l$, so the exponential loss becomes
$$
 A(u)=A+F u(v+l-d-h)=A+0.55209237\,u
$$
with the coefficient rounded. The two-lot exposure before an unexpectedly large move costs more than the one-lot exposure before a small move saves. [G3 pp. 47–49]

Grant the fixed-size rival free messages and a choice to withdraw on either observed amplitude. One lot always improves on withdrawal since $l,h<1$. With two lots it can serve both signals, only the quiet one, only the volatile one, or neither. Summing over the four pairs, the least achievable loss under these concessions is
$$
 B_a(u)=\min\{\pi l+(1-\pi)h,\ \pi d+(1-\pi)v,\
 \pi d+1-\pi+u(v-d),\ \pi+(1-\pi)v-u(v-d),\ 1\}.
$$
The third term, for example, pays loss $d$ on mass $\pi-u$, $v$ on mass $u$ and one on withdrawal. The same comparison applies separately to each side. Giving the rival advance knowledge of $J$ for withdrawal would instead keep its best loss at $B$ throughout.

Require $A(u)<B_a(u)$. At $u=0$ all five differences are positive for the three probabilities below. For each term with slope smaller than $F(v+l-d-h)$ divide its initial margin by the slope difference and take the smallest result. Double this value for the error probability. For the paid comparison run [E04](../easy/E04-recycling-inventory-through-size-at-fixed-ticks.md) with position cap two, feedback $1/2$, band $3/8$ and base size one or two. Its actual loss is $F$ times the first or second term. The thresholds are strict, rounded, and specific to this one visit.

| $\pi$ | Maximum error at equality with the free menu | Error at equality with the better paid E04 size | Better paid size | E16 loss at independence | Better paid E04 loss |
|---:|---:|---:|---:|---:|---:|
| .25 | .162504 | .195155 | 1 | .823297 | .773651 |
| .50 | .360996 | .390311 | 1 | .724881 | .694602 |
| .75 | .282135 | .304845 | 2 | .557454 | .538088 |

At independence, $u=\pi(1-\pi)$. E16 then mixes the two paid fixed-size losses with weights $1-\pi,\pi$ and cannot improve on the better one. This conclusion requires equal prices, costs and customer access. Replaying all four magnitude pairs, eight sign combinations, three modes and three sizing rules gave 288 paths. Maker and mixed quantities, marked gains and the two paid comparisons agreed within $10^{-12}$ relatively. The taker had no execution or charge. Enumerating the free withdrawal choices reproduced each boundary above.

**Sensitivity to the risk budget.** At the default prices the allowance admits lot $j$ if $\rho\ge ja/4$. For maker and mixed the sizes at amplitudes one and three therefore move through $(0,0),(1,0),(2,0),(2,1),(2,2)$ as $\rho$ crosses $1/4,1/2,3/4,3/2$. Equality takes the new size. The default $3/4$ is exactly where service begins on the larger excursion. Reducing it by any amount less than $1/4$ now skips that customer and saves both ticket charges on that branch.

At $\pi=.5$ with no mismatches, this small cut raises loss from $.586858$ to $(Fd+1)/2=.660508$. The dealer then loses the strict advantage over the free menu at $.658638$, while retaining it over the paid one-lot alternative at $.694602$. For any error rate the skipped branch costs one in the loss criterion. Serving it with one lot would cost either $Fl=.536503$ or $Fh=.852701$ in conditional expectation given the magnitude. Both are smaller. A lower allowance can thus reduce inventory while worsening this risk measure. Across thirteen budgets, including each exact threshold and the adjacent lower floating-point value, 1,248 executions of the shared experiment reproduced the prescribed holdings, charges and marked gains in all three modes.

#### Which lot sizes can the mark history admit?

For the six isolated continuous presets, the two observed squared mark changes have a tractable law. This calculation measures the **allowance at a scheduled decision**, before any suppression for old orders, side, price or capacity. It is useful when a fitted inventory grid is missing a physically attainable lot. Use the [symmetric spot process](environment.md#price-signals-and-the-book) and the two-state basis, with publication spacing $h$, spot diffusion SD $s=\sigma\sqrt h$, and basis amplitude $w$. Common has shared activity and volatility. Slow block can group the order shocks at a clearing. Neither uses the following increment law. [T §5.2] [T §5.3] [T §7.2]

The basis flips at rate $r_D/2$, so its probability of an odd count in one publication is $(1-e^{-r_D h})/2$, by subtracting the odd from the even terms of the exponential series. Let $I$ indicate odd parity. Independently, for each of news and informed opportunities, draw a Poisson count of mean $\lambda h$ with $\lambda=\lambda_J$ or $2A_e e^{\kappa w}\sum_k p_k p_{\rm inf}(k)$. Given count $n$, the signed excess $D=2j-n$ has probability $\binom{n}{j}2^{-n}$. One absolute mark change has the law

$$
 |sZ+j_J D_J+j_{\rm inf}D_I+2wI|,
$$

with $Z$ standard normal. Conditional on the earlier basis sign an odd flip can also subtract $2w$. Symmetry of all other terms makes either direction equivalent for the absolute value, conditional on all the past. The two parities and the spot increments use disjoint intervals. Thus the two absolute changes are independent even though consecutive signed basis changes need not be.

Let $a$ be half the squared length of the two non-Gaussian shifts divided by $s^2$. Write $t$ for half the squared length of the full change vector divided by $s^2$. Conditional on the shifts, rotate them onto the first axis. In polar coordinates the joint standard normal density integrates to

$$
 f(t\mid a)=e^{-a-t}\frac{1}{2\pi}\int_0^{2\pi}
    e^{2\sqrt{at}\cos u}\,du
 = e^{-a-t}\sum_{n\ge0}\frac{(at)^n}{(n!)^2}.
$$

Indeed the angular average of the product of the two exponentials with arguments $\sqrt{at}\,e^{\pm iu}$ retains only equal powers. Their series converge absolutely at fixed $a,t$. Integration of each nonnegative term up to $z$ uses $\int_0^z e^{-t}t^n/n!\,dt=1-e^{-z}\sum_{j=0}^n z^j/j!$, by integration by parts. Hence the probability of admitting at least $k=1,2$ is the average of $\Pr(N_a<N_{z_k})$ for independent Poisson variables with the indicated means, where $z_k=(3w/(4ks))^2$. In pure diffusion the three masses from zero to two are $e^{-z_1},e^{-z_2}-e^{-z_1},1-e^{-z_2}$. The numerical integration agrees at $s/w=1/4,1/2,3/4,1$ for all three choices.

The calculator's `variance_window_law` truncates each physical count after 20 and the common radial index after 500. For each of the four physical counts the first neglected probability at mean $\lambda h\le1$ is bounded by $1/21!$, and the remaining ratios by $1/22$. The radial error is bounded by the upper tail of $N_{225}$ beyond 500 because $z_1\le225$. Bound that series the same way, using successive ratios at most $225/502$. Discarding products below $10^{-23}$ costs at most $10^{-23}[(2\cdot41^2)^2+4\cdot41^2]$ by counting signed shift pairs and single shifts. These are truncation bounds before floating-point error. Sum the annulus probability for **each** radial index using the smaller-tail subtraction, since subtracting two near-equal totals can lose the one-lot mass. Increasing both truncations to 26 and 620 changed no reported digits. Independent integration of the Gaussian density along disk chords, substituting $x=R\sin u$ with radius $R$, agreed to $4.3\times10^{-14}$ in absolute probability.

| Illustrative preset | No new exposure | One lot | Two lots |
|---|---:|---:|---:|
| Calm small-tick | .11405135 | $1.6849511\times10^{-9}$ | .88594865 |
| Large-tick | .11666339 | .11589586 | .76744075 |
| Toxic flow | .72409912 | .07192082 | .20398005 |
| Jump-prone | .42917610 | .10218938 | .46863451 |
| Rebate venue | .30215138 | .40524173 | .29260689 |
| Funding carry | .14640283 | .22374150 | .62985567 |

For Calm, direct integration **over the annulus** at 48, 64 and 96 angular nodes agreed with the calculator within $9\times10^{-14}$ relatively. At the default decision interval the windows do not overlap. The 24 two-hour histories supply $24(28,800-1)=691,176$ windows after the initial missing image. Thus the chance of even one single-lot allowance is about $.001164$. Other ways to hold an odd lot include partial execution. A policy that can buy two on its next ticket need not be able to buy both at effect.

The signal has a second limitation. In this model, conditional on any preceding absolute changes, the **next** squared change still has its unconditional law. Sizing in response to history changes the distribution of exposure but cannot predict the next squared innovation on these six presets. A variance forecast needs dependence such as the common volatility state or the single-customer shock in the preceding comparison. Even without such predictability, the two changes enter the current mark. The [first IOC calculation](environment.md#the-first-two-lot-ioc-under-a-variance-limit) keeps their contribution to the position of the price within a tick. [T §5.3] [LA pp. 316–318]

#### Inventory as the last E16 entry disappears

On the six continuous isolated books, taking fewer trades need not mean less inventory risk. An inward trade can become as rare as the opening fill. Keep the original mesh $h=\Delta/4$ and operating credit. Write $\epsilon=(s_i-s)u_{fT}/\tau$ for the eligible fraction of a tick at fee multiplier $s$, with [ceiling $s_i$](../easy/E16-sizing-exposure-from-realized-mark-variance.md#2-environment-and-assumptions) and $\tau=\Delta_{\rm tick}/w$. Take the operating limit first, then $\epsilon\downarrow0$. At the ceiling itself the qualifying phase has measure zero and the initially flat taker never enters. [T §2.5] [T §11.3] [arXiv:1207.6325 pp. 14–16]

Let $a=\Pr(k\ge1)$ and $d=\Pr(k=2)$ from the [allowance distribution](#which-lot-sizes-can-the-mark-history-admit). Use signed holdings $i$ in lots, oriented side $e$ and a price that qualifies. For $ei=-2,-1,0,1,2$ the requested sizes at $k=0,1,2$ are respectively
$$
(2,2,2),\quad(1,2,2),\quad(0,1,2),\quad(0,0,1),\quad(0,0,0).
$$
With one lot held and $k=0$, only a single reducing lot is legal. With $k>0$ a two-lot inward trade can reverse the position. Thus two lots requested need not mean two lots of exposure.

**Operating state.** At scheduled effects keep position, translated outside ladder, depth sign, basis and dislocation signs, and spot modulo the tick. The next three observed marks start at this effect, so previous mark history drops out. A prior IOC is confirmed and message capacity restored by the next decision. For fixed $0<\epsilon<1/4$ use the [two-refresh reset](environment.md#can-the-second-lot-erase-the-taker-margin). Suppress opportunities and news over two decisions. At the first source, two meshes after effect, put the price in the middle half of the eligible interval for a reducing side. Choose either side if flat. The preceding mark can be more than $3\sqrt2/4$ half-spreads away, forcing $k=0$. Hold signs and keep the same projected ticks at the two following refreshes. The second restores at least four lots and any inward order closes in full. At the next source fix common signs and an interior ineligible phase. Keep that projected pair for another two refreshes. Every starting book now reaches the same flat state with density bounded below on a common interval of final phases. Choosing nearby whole-tick translates keeps the needed increments bounded. Each sign prescription has positive probability and Gaussian density is positive on these compact ranges. Splitting off the common probability contracts two-step differences, giving a unique operating law for each fixed width.

**What a rare ticket sees.** Write $Z$ for the two price signs and spot phase, $P$ for their autonomous effect transition and $U$ for their product uniform law. Positive sign probabilities and the wrapped Gaussian give $P\ge\beta U$ for some $\beta>0$ independent of the fee. For the stationary subprobability $\nu_i(E)=\Pr(i,Z\in E)$ of mass $\pi_i$, transporting $Z$ while freezing inventory changes the result only on a fill. The unconditional source phase is uniform, so $\|\nu_i-\nu_iP\|_{\rm TV}\le\epsilon$. Contracting on the zero-mass difference from $\pi_i U$ gives $\|\nu_i-\pi_i U\|_{\rm TV}\le\epsilon/\beta$.

Conditional on any starting $Z$, the next source phase density is bounded by the two-mesh wrapped density. Each qualifying event therefore has probability at most $C\epsilon$. Replacing $\nu_i$ by $\pi_iU$ in a price and allowance test costs $O(\epsilon^2)$. Under $U$ the source phase remains uniform independently of the intervening increments. Reversing the basis signs and spot increments preserves $k$, so the source basis is fair even given the allowance. For each enabled side and allowance, the joint submission mass is consequently $\pi_i\Pr(k)\epsilon/2+O(\epsilon^2)$. Multiply the leading term by the [first-fill probability $p$](#why-a-near-idle-taker-can-still-carry-risk) for the mass with a fill. The CDF over the last two meshes has bounded density, giving only $O(\epsilon^2)$ additional error across the narrowing interval. This replacement uses events determined by $Z$ and subsequent independent draws. The full ladder still matters for the second lot.

**A lower bound for completing two.** Orient a buy and translate the source ask to zero. Its unrounded price tends to $\tau/2$ in half-spreads. At the next two meshes $j=1,2$ use basis signs $b_j$ and dislocation signs $d_j$ from $b_0$ fair and $d_0=-1$. Let $a_j=b_j-b_0+D(1+d_j)$ for $D=|d_D|/w$, with independent spot increments $X_1,X_2$ in the same units. At the limit the intermediate bid $M$ and effect ask $A$ satisfy
$$
 M/\tau=\lceil(X_1+a_1-2)/\tau\rceil,\qquad
 A/\tau=\lceil(X_1+X_2+a_2)/\tau\rceil .
$$
Here $p=\Pr(A\le0)$. Put $P_c=\Pr(A\le0,A\le M)$. If $A>M$, the [last-lot condition](environment.md#when-can-the-second-lot-trade-at-a-worse-price) requires at least five outside sell lots and a buyer reaching in the last mesh for just one lot to remain. Their joint probability is $p_5(1-e^{-z})$ there. Charge this entire event, without imposing independence from price. A lower bound on the limiting fraction completing two, among two-lot requests with a first fill, is
$$
 f=\max\left(0,1-\frac{P_c+p_5(1-e^{-z})}{p}\right).
$$
It applies separately for each initial position and allowance with positive limiting flow. The sufficient event uses no starting depth. A worse second price still counts as completion.

**Inventory balance.** Take any subsequential limit of the absolute position probabilities $Q_0,Q_1,Q_2$. Divide flows by $\epsilon p/2$ and let $u,v,r$ be the limiting fractions completing two from absolute positions zero, one and two, respectively. Use any value in $[f,1]$ for an absent flow. From zero the total exit rate in these units is $2a$ and the rate to two is $2du$. From one the rate to two is $d$. An inward fill goes to zero except on a completed reversal, giving rate $1-av$ to zero. From two every first fill leaves the cap, ending flat with fraction $r$. Thus
$$
 2aQ_0=(1-av)Q_1+rQ_2,\qquad Q_2=2duQ_0+dQ_1.
$$
The first equation forces $Q_0>0$ since $a<1$ and the six bounds are positive. Normalize $(1,t,z_2)$ to unit mass, where
$$
 t=\frac{2(a-dur)}{1-av+dr},\qquad z_2=d(t+2u).
$$
For fixed $u$, $t$ increases in $v$ and decreases in $r$. A linear statistic of the probabilities is a ratio of affine functions of $t$, hence monotone or constant. At either endpoint it is also a ratio of affine functions of $u$. Evaluate just $u=f,1$ crossed with $(v,r)=(f,1),(1,f)$. Apply this to the held fraction $1-Q_0$, the mean square $Q_1+4Q_2$ and the leading submission coefficient $aQ_0+[(1+d)Q_1+Q_2]/2$. Multiplying the last by $p$ gives the coefficient for tickets with a fill. Positions change only at effects one decision apart, so these exposure fractions are also calendar fractions.

The last four columns bound all accumulation points, rounded out. Rates are probabilities per decision divided by $\epsilon$. The displayed $f$ is rounded down from a conservative price integration.

| Isolated taker | $p$ | $P_c$ | $f$ used | Fraction holding | RMS lots | Submission rate / $\epsilon$ | First-fill rate / $\epsilon$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| Calm small-tick | 0.4447002 | 0.0215210 | 0.9515 | [0.639, 0.669] | [1.581, 1.600] | [0.639, 0.654] | [0.284, 0.291] |
| Large-tick | 0.4447002 | 0.1251048 | 0.7160 | [0.654, 0.788] | [1.470, 1.552] | [0.659, 0.702] | [0.293, 0.313] |
| Toxic flow | 0.4580038 | 0.1898885 | 0.5827 | [0.364, 0.462] | [0.967, 1.116] | [0.366, 0.405] | [0.167, 0.186] |
| Jump-prone | 0.4474866 | 0.0396053 | 0.9112 | [0.556, 0.597] | [1.365, 1.393] | [0.553, 0.569] | [0.247, 0.255] |
| Rebate venue | 0.4448263 | 0.0393841 | 0.9081 | [0.685, 0.723] | [1.241, 1.261] | [0.618, 0.621] | [0.275, 0.277] |
| Funding carry | 0.4447188 | 0.0232808 | 0.9475 | [0.682, 0.711] | [1.473, 1.487] | [0.666, 0.673] | [0.296, 0.300] |

For example, define a holding episode from leaving flat through the next return to flat, including any reversal without a flat interval. Dividing the stationary occupied fraction by the frequency of departures from flat gives its mean duration in decisions. This follows by partitioning occupied steps by the time since the most recent departure, then summing the conditional survival probabilities. The reset ensures finite duration at each fixed width. Multiplying the duration by $\epsilon$ gives limiting bounds from $(1-Q_0)/(a p Q_0)$. They are [4.497, 5.119] on Calm and [7.007, 8.408] on Rebate. The widening time between openings is largely offset by the time to close. These are inventory bounds. Neither a first fill nor a completed pair of lots establishes a profit.

**Numerical checks.** Write $F$ for the [one-mesh spot CDF](#which-lot-sizes-can-the-mark-history-admit). For fixed signs, integrate
$$
 F\big(\min(0,M)-a_2-x\big)\,dF(x),\qquad M=\tau\lceil(x+a_1-2)/\tau\rceil ,
$$
and average over the signs to obtain $P_c$. The discontinuities lie on the tick grid for all six presets. Use 64, 256 and 1,024 equal cells per tick. Multiply the exact CDF difference across a cell by the right and left limiting values of the integrand within it to bracket the integral. Use the upper sum at the finest resolution for $P_c$, adding $10^{-8}$ and subtracting the same amount from $p$ before computing the floor. The [signed jump calculation](environment.md#when-a-fee-removes-profit-before-the-last-trade) uses total counts through 40 of each type, omitting count products below $10^{-24}$ and combined shift masses below $10^{-21}$. There are at most $81^2$ signed combinations and the Gaussian truncation is at twelve standard deviations per shift. These omissions are below the allowance. The endpoint sums measure integration uncertainty separately.

Direct quadrature at 64 and 96 nodes per tick agreed within $1.70\times10^{-14}$ relatively with a second calculation conditioning on $X_2$. For the latter, put $l=a_1-a_2-2$. If $X_2=x\le l$, the conditional probability is $F(-x-a_2)$. Above $l+\tau$ it is zero. Between those points sum $F(n\tau-x-a_2)-F((n-1)\tau+2-a_1)$ over integers $n\le0$, imposing $A=n\tau$ and $M\ge n\tau$. The resulting probabilities lie between both endpoint sums at every resolution.

A total of 4,320 policy calls at widths $2^{-6},2^{-10},2^{-14}$ tested the five balances, three allowances, both signs and the two sides of the price cutoff. The 5,832 matching checks included 1,296 partial fills. A further 720 prescribed histories and 144 resets at widths $1/8,2^{-16}$ verified delivery, reductions and restored depth from disturbed ladders. Intersecting the balance constraints directly reproduced the four vertices for each displayed floor. Solving the five signed position equations on seven points per completion fraction in $[f,1]$ gave 2,058 comparisons, with absolute mass differences below $3.34\times10^{-16}$.

#### When the fee ceiling is the supremum of profitable fees

On all six continuous isolated E16 taker markets, **the fee at which trading ceases is the supremum of profitable fees**. The first bound below covers Calm small-tick, Large-tick, Jump-prone and Funding carry. [Conditioning on outside volume](#the-last-two-profitable-fee-limits) resolves Toxic flow and Rebate venue. This statement concerns the operating mean on the original isolated clocks. The mean is positive sufficiently close to the ceiling from below and zero at and above it from flat. It does not imply monotonicity at smaller fees.

Use the [narrow phase calculation](#inventory-as-the-last-e16-entry-disappears) and extend $Z$ by the independent depth sign. Its positive transition probabilities preserve the contraction. All bounds below are on limiting contributions per submitted order, separately by requested size. Average over the price signs under the product uniform law. The first-lot terms have bounded absolute expectation uniformly over starting phases, since the gains against spot on a fill differ from a bounded concession by at most a tick. The phase replacement therefore still costs $O(\epsilon^2)$ on unnormalized first-lot gains. For second-lot bounds use events involving only these signs, price moves and future opportunities, valid for every compatible source ladder. [T §2.5] [T §14.1]

**A conservative charge for a second lot.** Let $g$ be the [one-lot gain including a missed ticket](#why-a-near-idle-taker-can-still-carry-risk), $c=c_{\rm new}/(wz_0)$ and $L$ the [funding coefficient](environment.md#when-a-fee-removes-profit-before-the-last-trade). These apply because spot revaluation on old shares has mean zero, the endpoint basis contribution is bounded and the funding recurrence is linear in filled size. Reflection exchanges the two sides of the unique operating law, cancelling the constant funding part in expectation. Keep all paid cash in the finite distributions.

For two lots filled together the mean would be $2g+c$ since only one ticket is paid. Write $X=X_1+X_2$, $R=-X-a_2$. At $R\ge0$ the first fill improves by $n=\lfloor R/\tau\rfloor$ ticks. Its gain before the ticket and including the allocated mean funding is
$$
 3/8-b_0+X+n\tau-Lb_2
 =3/8-(1+L)b_2-D(1+d_2)-(R-n\tau).
$$
Thus missing a second lot sacrifices at most $1.375+|L|<1.376$. A worse execution costs at most $n\tau\le-X-(b_2-b_0)$ relative to the first. Either debit requires a first fill with only one lot at that tick. Bound the probability of this event per two-lot request by $B$. For $T\ge1.376$ the mean debit is at most
$$
 TB+J(T),\qquad J(T)=E[(-X-b_2+b_0-T)_+].
$$
Indeed the first $T$ units can be charged on the event and the excess on every path. This avoids assuming that the price and the event are independent. Use $B=P_c+p_5(1-e^{-z})$ from the inventory calculation except for the following refinement.

**Large-tick.** Denote one-mesh depth sign persistence by $r_d$ and the value of $P_c$ conditional on no outside sales reaching the touch in either mesh by $P_s$. Within $A\le0,A\le M$ remove two disjoint sufficient events for execution together.

* If the intermediate bid target is four and the effect ask target twelve, each bid before effect has at most eight lots. The [depth recurrence](environment.md#when-can-the-second-lot-trade-at-a-worse-price) then never reaches eleven, so at least four asks remain.
* Require a target ask of four at source, intermediate and effect and no reaching sales. Purchases cannot lower the source ask. At $A<0$ the bid at that price at the intermediate refresh either renews at eight or twelve or enters without crossing. At $A=0$ an entering bid spends at most four lots against the remaining source ask. In either case at least four bids stand there. Subsequent purchases cannot decrease them. The four-lot effect ask is consumed and the refresh restores four there.

The depth sign is fair to leading order, independently of price and subsequent reaches. No sales has probability $e^{-2z}$ and reduces the negative informed jump rate by the factor $1-e^{-2\kappa w}$, leaving positive and news rates unchanged. Therefore use
$$
 B=(1-r_d/2)P_c-\tfrac12 r_d^2 e^{-2z}P_s+p_5(1-e^{-z}).
$$
Here $r_d=.94124845$, $z=.15$, $P_s=.12093893$. Take the upper sum for $P_c$ and the lower sum for $P_s$ at 1,024 cells per tick. Use $10^{-8}$ of additional probability allowance in all four $B$ values.

| Isolated taker | Fee multiplier at inactivity | $g$ | $B$ upper | $J(2.5)$ upper | Two-lot net lower |
|---|---:|---:|---:|---:|---:|
| Calm small-tick | $35/32$ | .195172 | .021554 | $5.37\times10^{-10}$ | .33827 |
| Large-tick | $325/36$ | .044326 | .027629 | .000923 | .02768 |
| Jump-prone | $33/8$ | .113157 | .039698 | .086990 | .04656 |
| Funding carry | $35/8$ | .114856 | .023338 | .002929 | .17507 |

The last column rounds $2g+c-2.5B-J(2.5)$ down using unrounded inputs. With the positive submission coefficients above this gives $\mu=+\Theta(wz_0\epsilon/\Delta)$ in these four cases. Toxic flow and Rebate venue need a sharper bound. On Rebate, $g<0$ but $2g+c>0$. The size mix and actual second fills matter.

**Checks.** Given a jump and basis shift with $\mu$ the conditional mean of $-X-b_2+b_0$ and $s$ its diffusion SD, integrating from $T$ upward gives $(\mu-T)\Phi((\mu-T)/s)+s\phi((\mu-T)/s)$ for standard normal CDF and density $\Phi,\phi$. Use the signed mixture above and basis changes $\pm2$ each with probability $(1-e^{-2r_Dh})/4$, otherwise zero. At $T=1.376,2,2.5$ direct Gaussian quadrature after independent positive and negative Poisson summation reproduced the twelve expectations to relative error below $2.22\times10^{-14}$. At most $81^2$ signed combinations through 40 counts of either type and conditional absolute means below 251 bound the discarded shift contribution by $1.7\times10^{-15}$. The Poisson ratios past 40 are at most $1.5/41$. The omitted contribution including the first count moment is below $10^{-38}$. On Large-tick the conditional $P_s$ calculation agreed within $3\times10^{-16}$ absolutely at 48, 72 and 96 nodes conditioning on $X_2$. Its value lay inside all three endpoint brackets. Over 121,440 prescribed Large-tick matcher cases with unchanged depth sign and no reaching sales, both lots filled at the first price with depth at least four, including 45,264 cases with depleted source depth and 16,510 with $A=0\le M$.

#### The last two profitable fee limits

**Toxic flow and Rebate venue.** A large favorable price move can coincide with a nearly empty ask. Charging the full improvement whenever the book crosses the intermediate bid overstates the cost. Count the sales and purchases required to leave exactly one lot there. This gives positive mean edge immediately below $s_i=55/12$ on Toxic flow and $45/16$ on Rebate. The latter requires a lower bound on how often two lots are requested. The estimates apply to the [operating limit](#inventory-as-the-last-e16-entry-disappears) and the original clocks. [T §2.5] [T §14.1]

**Necessary conditions.** Orient a buy and express $A,M$ in **ticks** here, taking the source ask and IOC limit as zero. Use the [remaining-depth recurrence](environment.md#when-can-the-second-lot-trade-at-a-worse-price). Write $q_0,q_1,q_2$ locally for depth signs at source, intermediate and effect images. A positive sign targets twelve bids and four asks, a negative sign the reverse. Let $s_j,y_j$ be total requested lots of reaching outside sellers and buyers in mesh $j$. Put $E=\{s_1>0,\ y_1\ge3\}$. Only $A\le0$ can give a first fill. With exactly one lot available there, the residual bid count $R_A$ in the recurrence must be three for $q_2=+$ and eleven for $q_2=-$. Each entry below is a necessary event. A comma between tests in an event requires both.

| Effect and intermediate prices | $q_2=+$ | $q_2=-$ |
|---|---|---|
| $M<A\le0$ | $s_2\ge5,\ y_2>0$ | Impossible |
| $A=0\le M$ | $q_0=-$ or $q_1=-$ or $s_1>0$ or $s_2\ge5$ | $q_1=+$ |
| $A<0\le M$ | $s_1>0$ or $s_2\ge5$ | $q_1=+$ |
| $A=M<0$ | $E$ or $s_2>0$ | $q_1=+$ and $H$ |
| $A<M<0$ | $s_2\ge9$ or $E$ or $\{s_1>0,\ s_2\ge5\}$ | $q_1=+$ and $H$ |

Here $H$ means $E$ when $s_2=0$. For $s_2>0$ it means at least one of $s_1>0,\ s_2=1,\ s_2\ge9,\ y_2>0$.

Above $M$ only new bids of eight can enter, requiring a purchase followed by at least five lots of sales to leave three. Elsewhere eleven requires the only possible excess over eight, from a thick bid at $M$. With no first-mesh sales all negative ticks strictly below $M$ have eight bids after that refresh. If also $A=0\le M$ and $q_0=q_1=+$, at most four asks at zero can consume the incoming bid there. A bid at $M=0$ then has at least eight. For $M>0$ the bid at zero has at least four and the twelve at $M$ must leave at least four, since each deeper ask has at most eight and every earlier ask has been cleared. Four sales cannot reach the protected four at zero. A bid reintroduced on a rise starts with eight.

For $M<0$ let $O$ be the best ask just before the intermediate refresh. Every negative ask from $O$ through $-1$ entered with eight lots on a fall. Its deficit from eight can only come from purchases, with the sum of those deficits at most $y_1$. Each incoming eight below $M$ can clear its own ask. Therefore if $O>M$ all bids below $M$ start with eight and $M$ has its full target. If $O\le M$ and $E$ fails, each affected ask has at least six. The bid at $M$ then has four to six if its target is twelve, or four after replenishment if the entire four was spent. A lower bid at or above $O$ has at most two.

* With no second sales, $R_M$ cannot be three. To transmit eleven down to $A$ requires a deficit at the top or below. With $O>M$ the twelve and deeper eights transmit twelve unchanged. With $O\le M$ and $E$ false no bid exceeds eight. When $s_1=y_2=0$ and $1\le s_2\le8$, a twelve at $M$ is reduced by exactly $s_2$, so eleven requires $s_2=1$. An intervening purchase could instead expose another bid to the later sales.
* For $A<M<0$ and $s_1=0$, leaving three requires clearing at least four at $M$ and selling at least five at $A$. For $s_1>0$, suppose $E$ fails and $s_2\le4$. A full or reintroduced eight at $A$ leaves at least four. In the other case $O\le A$. The bid at $A$ has at most two and $A+1$ has at most six if it is the top, otherwise at most two plus carry of at most four. No excess can reach $A$. If a rise replaces $A+1$, every higher bid is also new and at most eight. Thus three is again impossible.

**Expected debit.** For each row multiply the event indicator by
$$
 \max\{-A\tau,\ 1.376\,\mathbf1_{\{b_2=d_2=-1\}}\}.
$$
The first argument covers any worse execution within protection. The second bounds the foregone gain on a miss using the [first-lot identity](#when-the-fee-ceiling-is-the-supremum-of-profitable-fees). For these two markets $D\ge2$, so any other closing signs give nonpositive foregone gain. The joint charge has uniformly bounded expectation conditional on the preceding price state by the finite first moments of the two price moves. The same bounded source density argument therefore permits the product uniform law to leading order. No distribution of the initial ladder is required.

Retain price and volume dependence. Per side and mesh draw a Poisson number of reaching orders with mean $z=hA_e e^{-\kappa w}$, independently marking each by requested size and information. Add independent nonreaching informed counts of mean $hA_e(e^{\kappa w}-e^{-\kappa w})\bar p$ per side, news and diffusion. Both presets have constant information probability $\bar p=1/4$. Every informed order contributes its signed jump. For each volume group form the subprobability CDF of the spot increment in ticks by mixing the resulting translated Gaussian laws. The groups in mesh one are no sales, $E$, and the rest. In mesh two distinguish zero sales, one, two to four, five to eight and nine or more. Split each of the last three groups by whether $y_2>0$. [Price and flow laws](environment.md#price-signals-and-the-book)

Write $X_1/\tau=m-u$ with integer $m$ and $0\le u<1$. If $r-1+u<X_2/\tau\le r+u$, then $M=m+(a_1-2)/\tau$ and $A=m+r+a_2/\tau$. Both shifts in ticks are integers. For each interval $[l,h']$ of $u$ multiply the exact first-group mass there by the second-group mass on $(r-1+l,r+h']$ for an upper bound. Use the intersection $(r-1+h',r+l]$ for the lower bound. Average the price and depth sign paths using their separate transition probabilities. The resulting upper charges per two-lot request at 1,024 cells per tick, in $wz_0$, round upward as follows.

| Market | Above $M$ | Zero at or below $M$ | Negative below nonnegative $M$ | Equal negative ticks | Below negative $M$ | Total upper | $2g+c$ less total, lower |
|---|---:|---:|---:|---:|---:|---:|---:|
| Toxic flow | .000295 | .001109 | .005778 | .002183 | .011424 | .02079 | .00204 |
| Rebate venue | .000275 | .000495 | .000196 | .006923 | .000195 | .00809 | .00863 |

The totals use unrounded charges plus $10^{-7}$ for truncation and arithmetic. Sum through 20 of each independent count. Each mean is below .32, so the remaining probability is bounded by the first omitted mass divided by $1-.32/22$ and the first count moment by .32 times the analogous tail starting at 20. Group by signed count and capped sizes before adding nonreaching jumps and then news. Dropping individual products below $10^{-23}$ or smaller in those convolutions discards at most $3\cdot10^5$ such terms per mesh. With capped counts the total absolute jump displacement is below 440 half-spreads. Truncate each translated diffusion at twelve standard deviations, bounding the omitted first moment by integrating the Gaussian density as above. Omitting tick rows below $10^{-20}$ mass among fewer than 500 per mesh also fits the allowance.

**Ticket mix.** On Toxic flow both request sizes pay since $g>.00613$. On Rebate $g>-.005404$. Divide the rate of requests for two by the [total submission rate](#inventory-as-the-last-e16-entry-disappears). With the same balance variables, the limiting share is
$$
 \frac{2d+at+z_2}{2a+(1+d)t+z_2}.
$$
From flat both directions need the high allowance. At one lot only the inward trade can request two and needs at least the low allowance. From the cap an inward trade always requests two. The same four vertices bound the ratio, giving at least .60298 on Rebate. Hence average net gain per request exceeds $.60298(.00863)-.39702(.005404)>.00305$. Multiplying by the positive submission coefficients proves $\mu=+\Theta(wz_0\epsilon/\Delta)$ on both markets. The fee sensitivity rows report where matched finite windows resolve a sign change. The operating result locates the **supremum** even if an earlier crossing remains unresolved.

**Independent checks.** At 128, 512 and 1,024 cells per tick all five charges bracketed the integrals computed by conditioning on the second increment instead. In that calculation split the total informed count by sign and then reach. For $X_2/\tau=n-1+v$, split the first increment's tick at $m-v$ to obtain the two possible total ticks. On Rebate, 16 nodes in the first-increment calculation missed the $10^{-12}$ check of $P_c$ by giving an absolute error of $4.96\times10^{-12}$. With 32, 64 and 96 nodes per tick, the ten charges agreed with the independent 96-node calculation within $8.67\times10^{-15}$ relatively. The integrated totals were .02076644 and .00807356. Solving the absolute position balances at seven points per completion fraction gave the same share extrema in 343 checks per market. Across 38,400 prescribed matcher histories covering all five price groups, both orientations and every depth and volume group, all 858 single residuals satisfied the necessary conditions. There were 548 worse fills and 310 missed second lots.

#### Funding risk while waiting for an offset

On Funding carry the E16 taker approaches its last executable price with a **diverging variance rate**. On the other five continuous isolated markets the variance rate stays positive and finite. Take operating limits before narrowing the price window. The width $\epsilon$ is in ticks as in the [inventory calculation](#inventory-as-the-last-e16-entry-disappears). Use $M=wz_0$ in cash, $N=H_F/\Delta$ decisions per funding cycle, and the [constant and signed funding coefficients](#why-a-near-idle-taker-can-still-carry-risk) $k_0,k_1$. The sum of spot variance rates from diffusion and jumps is $v_S$. [T §11.3] [T §14.4]

**Why a five-position calculation works here.** At an effect time freeze the inventory and run the outside book without dealer orders. Denote this one-decision transition by $K$ and averaging over its invariant market law at each fixed position by $\mathcal J$. Retain the full translated ladder. With no outside opportunities or news, prescribe common signs and the same projected pair for consecutive refreshes, ending in a fixed interior range of tick phases. The second refresh restores all depleted rows. Bounded translations and positive Gaussian density give a common probability independent of the starting ladder and fee width. Thus $K$ contracts geometrically on the centered space and $(I-K^N)^{-1}$ is bounded there by summing powers. This argument averages over genuine past depth.

Write $P_\epsilon$ for the actual transition. The bounded source density gives $P_\epsilon-K=O(\epsilon)$ on bounded tests by coupling until the first ticket. The same order holds with one or two powers of cycle cash multiplying a bounded test. Conditional on hitting a narrow source interval, summing Gaussian translates with any two powers of the price move gives a bounded density, also after the jump mixture. Requested size is bounded and both executions lie between the effect touch and the protective limit. Use a union over the fixed $N$ possible decisions. Working at spot changes wealth by a bounded endpoint term.

In the split into $\mathcal J$ and centered functions the two off-diagonal blocks are $O(\epsilon)$. The averaged cycle block is $\mathcal J+N\mathcal J(P_\epsilon-K)\mathcal J+O(\epsilon^2)$ by expanding the product. Take any sequence along which the three completion fractions from this frozen market converge to $u,v,r$. These fractions obey the same bounds as before since the events used there hold for every starting ladder. In units of $\epsilon p/2$, first-fill transitions of $\mathcal J(P_\epsilon-K)\mathcal J$ tend to a matrix $T$ with these rates.

| Starting lots | Destination and rate |
|---:|---|
| 0 | Each of $\pm1$ at $a-du$, each of $\pm2$ at $du$ |
| 1 | 0 at $1-av$, $-1$ at $av$, 2 at $d$ |
| 2 | 0 at $r$, 1 at $1-r$ |

Reflect for negative holdings and set row sums to zero. A completed inward reversal contributes **two** lots of signed change. The chain communicates since $0<d<a<1$ and $u,v,r\ge f>0$. The centered component of stationary mass is $O(\epsilon)$ by the bounded inverse. Its return to the averaged equation costs $O(\epsilon^2)$. Hence the limiting absolute probabilities are exactly the earlier $Q_0,Q_1,Q_2$ for this triple. This reduction does not require signed inventory alone to be Markov at a positive width.

**Variance calculation.** In the [cycle covariance equation](#why-a-near-idle-taker-can-still-carry-risk) eliminate centered functions with the same bounded inverse. This changes the averaged operator by $O(\epsilon^2)$ and the cash right side by $O(\epsilon)$. On position functions modulo constants the remaining operator divided by $\epsilon$ tends to $-NpT/2$, invertible by communication. Frozen average cash is $-Mk_0 i$ for $i$ signed lots.

When $k_0=0$ the solution stays bounded. Its position-only part has vanishing covariance with frozen cash by conditioning on position. Its centered part tends to the no-order solution. With $\rho_F=e^{-r_DH_F}$, sum the basis sign covariances in both directions and use independence of spot changes to get
$$
 c_2\ \longrightarrow\ (Q_1+4Q_2)
 \left[z_0^2v_S+\frac{(Mk_1)^2}{H_F}\frac{1+\rho_F}{1-\rho_F}\right].
$$

For nonzero $k_0$, solve $-Th=i$ with $h$ odd. The rows give $(1+d+av)h_1-dh_2=1$ and $h_2-(1-r)h_1=2$. Therefore
$$
 h_1=\frac{1+2d}{1+av+dr},\qquad h_2=2+(1-r)h_1.
$$
The cycle Poisson solution times $\epsilon$ tends to $-2Mk_0 h/(Np)$. The probability of an inventory change in a cycle vanishes. The bounded cycle variance drops out after multiplication by $\epsilon$, leaving twice the product of the frozen mean and scaled solution divided by cycle duration. Consequently
$$
 \epsilon c_2\ \longrightarrow\ \frac{4(Mk_0)^2}{H_FNp}C_h,
 \qquad C_h=Q_1h_1+2Q_2h_2 .
$$
All displayed limits are along the selected sequence. Positive bounds uniform over the triples and the fee results give Sharpe $+\Theta(\epsilon^{3/2})$ on Funding carry and $+\Theta(\epsilon)$ on the other five. At the ceiling itself wealth from flat stays constant and Sharpe is undefined.

**Size of the effect.** For the first five rows use the four balance vertices to bound $Q_1+4Q_2$. On Toxic flow and Rebate, repeat the five price-group sums above with the debit weight replaced by one. The upper sums plus $10^{-7}$ give probabilities below .005900 and .005266 per two-lot request. Thus the lower bounds $f$ on joint completion conditional on a first fill improve to .9871 and .9881. The table bounds all accumulation points, rounded outward.

| Isolated taker | Quantity | Range in settlement currency squared per second |
|---|---|---:|
| Calm small-tick | $c_2$ | $[1.4728,1.5066]\,10^{-9}$ |
| Large-tick | $c_2$ | $[2.3830,2.6517]\,10^{-8}$ |
| Toxic flow | $c_2$ | $[1.1616,1.1709]\,10^{-5}$ |
| Jump-prone | $c_2$ | $[4.0266,4.1886]\,10^{-7}$ |
| Rebate venue | $c_2$ | $[1.0491,1.0532]\,10^{-7}$ |
| Funding carry | $\epsilon c_2$ | $[1.08909,1.13584]\,10^{-9}$ |

For the last row put $G=1+t+z_2$ with $z_2=d(t+2u)$ from the balance. Hold $h_1,h_2$ fixed when differentiating the weights. Then
$$
 \partial_t C_h=\frac{(1+2du)h_1-2d(2u-1)h_2}{G^2},
 \qquad \partial_u C_h\big|_t=2d(2h_2-C_h)/G>0.
$$
At $a=.853597169,d=.629855671,p=.444718818$ allow $10^{-8}$ either way. Substitution of the interval endpoints in the expressions over $[.9475,1]^3$ gives $.909<h_1<.940$, $2\le h_2<2.050$, $.544<t<.776$, $1.536<z_2<1.749$, $Q_2>.436$ and $-.062<\partial_t C_h<-.010$. Since $t$ decreases in $u$ and increases in $v$ and neither $h$ increases in $v$, $C_h$ increases in $u$ and decreases in $v$. Also $\partial_r t=-z_2/(1-av+dr)>-2.36$ and $\partial_r h_2\le-h_1$. Thus $dC_h/dr<.062(2.36)-2(.436)(.909)<0$. Evaluate $(u,v,r)=(f,1,1)$ and $(1,f,f)$ with $Mk_0=.0135$, $N=900$. The coefficient is between 3.2289 and 3.3676 times the one-lot E15 coefficient at the same normalized fee distance.

**Verification.** Enumerate each position, allowance and side, splitting one and two filled lots before solving the five stationary and Poisson equations. At seven values per fraction on each market, 2,058 comparisons against 50-digit solves agreed within $2.67\times10^{-15}$ relatively for nonzero masses, odd solutions and covariance factors. In double precision, direct balance elimination lost relative accuracy on the rare Calm one-lot mass (up to $5.23\times10^{-8}$). Evaluate $a-dur=(a-d)+d[(1-u)+u(1-r)]$ and retain high precision for the independent solve. For the two Funding endpoints, $(1,1,1)$ and $(.97375,.965,.986875)$, compute the cycle transition $(I+\epsilon pT/2)^{900}$ at $\epsilon=2^{-j}$ for $j=14,19,24,29$. Charging $-Mk_0 i$ once per cycle and summing both lag directions, the scaled variance at the last width agreed within $2.09\times10^{-10}$ relatively. This last check tests the limiting transition calculation alone.

#### Terminal exposure with a changing allowance

The [held-lot proof](#fixed-horizon-tails-with-a-held-lot) requires an attainable state near the horizon without an executable exit. Bounded orders and positions give the upper bound on both sides immediately. To get a lower bound for E16, fix one day or thirty days, write $N=T/\Delta$ and measure time in decision intervals. Take initial negative dislocation of magnitude $D$ and initial outside bid $B$ in price units. Hold the basis fixed and take $F=B+w+D+.45\Delta_{\rm tick}$. From the first positive publication keep the mark near $F$ when dislocation is negative and near $F-2D$ when positive. Both events preserve the projected price cells. Suppress all other random arrivals except those specified below. The diffusion admits any finite sequence of sufficiently small open neighborhoods of these levels. The times of the required sign flips can vary in open subintervals between publications. [T §5.2] [T §14.1]

Choose $t=N-2$ on continuous books and $t=N-3$ on Slow. For each earlier decision at $n=1,\ldots,t-1$ set dislocation signs at $n-.75,n-.5,n-.25$ to negative, positive, negative. Both changes have magnitude near $2D$ so the allowance is zero. From $t-.75$ on choose negative dislocation and obtain a two-lot allowance at $t$. At that decision the delivered ask is $B+2w$. The gap $D-w+.45\Delta_{\rm tick}$ exceeds $3w/8+f_T$ on every preset, including Calm at $.545w$ versus $.535w$. The taker and mixed buy two at the next effect on undisturbed depth. The maker rests a tick below the ask. Require one uninformed two-lot sale just after effect, with reach near $3w$ on a reduced book. On Common the dealer improves. On Large-tick it joins, with outside priority included in the [reduced hit law](environment.md#regime-numbers). [T §2.5]

On continuous books the IOC acts at $t+.25$, the sale can occur near $t+.375$ and any sibling expires at $t+1.25$. On Slow the IOC acts at $t+1$ and an outside sale queued just after that time can fill the maker at $t+2$ before inclusive expiry. Maintain the same book cells. The taker is at its cap and cannot sell at the bid. A surviving sibling or pending notice prevents posting another pair before the horizon. No executable order remains in the last quarter. On Calm the same construction for taker with $t=N-1$ and final triple near $(F-.6w,F,F)$ gives $V=.18w^2$, hence a genuine one-lot fill.

In the last quarter choose arbitrarily many signed news jumps on A1 in Common or P1 where isolated news is active. Use informed opportunities of reach between $-w$ and zero on Calm and Large-tick. Even an unexecuted opportunity moves the reference under this law. Capped funding and rewards remain bounded. This proves $-\log\Pr(\pm Y_T>u w z_0)=\Theta_T(u\log u)$ for both signs as $u$ grows, before numerical caps. The proof separates the physical tail from a fitted finite kernel. At $12\Delta$ the 24 two-lot cases plus the one-lot Calm case, each with no added shock and with one, three and nine of either sign, gave 175 deterministic replays. All 150 gain differences matched signed $q n J$ to relative error below $1.1\times10^{-12}$, with maximum channel discrepancy below $2.6\times10^{-16}$.

#### Validating size, cash and time

**Order decisions.** A separate decimal calculation enumerated all whole-lot choices and both possible fill directions at the observed tick. A total of 42,840 valid views agreed on side, quantity, fee protection, role, reduction flag and expiry, including negative ticks, exact budget boundaries, adjacent representable prices, time limits, restricted quota and 8,092 reduce-only orders. All 126,190 partial-fill prefixes respected the attainable interval. The policy withheld orders on 282 invalid views and rejected 11 invalid parameter combinations. In 99 physical paths, 1,965 of 6,237 delivered decisions had an unresolved order. Of those, 420 had already resolved at the venue without a delivered report. The 3,182 new tickets yielded 971 passive and 1,025 immediate lots across modes. None failed the venue inventory check. The path comparison used 64 decisions at seeds 6401600–6401602 in all eight markets and additional lag and capacity changes at seed 6401610 on Common, Toxic flow and Slow block.

**Settlement and state.** Use [the two fitted clocks](#checking-the-local-concession-profile) with the **E16** order policy and the following observations. Each of the eight presets and three modes starts with an empty P1 account immediately after settlement. Two-hour histories from seeds 816001–816024 include every actual fill and both funding dates. Add 512 independent opening steps at 9360000–9360511. The first estimate uses separate fresh and continuing hours with bin widths $w/20$ for price and $wz_0/20$ for gain. The second uses steps of $12\Delta$ with widths $w/4,wz_0/4$. The first step includes the warm-up, even when it costs no cash. The recurrent grid retains signed lots, basis sign and book-dislocation sign. Typical size is 21 states including the start. On Calm taker the training sample reached only $-2,0,2$ lots, giving 13 states. The [mark calculation](#which-lot-sizes-can-the-mark-history-admit) and [terminal path](#terminal-exposure-with-a-changing-allowance) explain why the missing holdings cannot be assigned structural probability zero. Discarded phase information includes the latest pair of squared changes, exact tick residue, queue, accrued volume and outstanding execution reports. The full path used to estimate each transition keeps all these variables.

For Toxic flow and Jump-prone apply the [exposure controls](#accuracy-of-a-numerical-profile) separately at each source with destination mass preserved. Let $G$ be the gain on previous inventory from spot moves alone. The constraints use $G$ and $G^2-v\int q^2dt$. Keep the basis part and the new shares' adverse move in the actual gain. Use the full signed occupation times at all five positions when matching the four compensated exponentials on the fresh fine step, at $\theta w z_0\sqrt{12}=\pm.075,\pm.15$. With Jump-prone taker, one source at $+1$ lot, negative basis and positive dislocation had only 29 observations. To see why calibration was impossible, set $X=G^2-v\int q^2dt+ .004G$, with the coefficient in settlement currency. For each of the 13 destinations $d$ take its count $n_d$ and the largest $X$ there, $x_d$. Every nonnegative weighting preserving these counts has mean $X$ at most $\sum_d n_dx_d/29=-1.03176\times10^{-6}$ in squared currency, strictly below the required zero. Pool the two basis signs there and throughout this taker fit, retaining the actual funding and basis cash. This yields 11 states. The minimum source count rises from 26 to 55. At the same 24 histories, unweighted Sharpe per square-root second was .062462 on the full split, .062001 with basis signs pooled, and .060784 after calibration on the pooled grid. All other markets use equal weights. In particular the calibration law assumes an isolated continuous book and cannot be carried directly to Common or Slow block.

**Sensitivity to the missing basis sign.** At each endpoint let $B$ be the signed basis in price units and $U=qB$. On a physical path with gains $Y_j$, replacing $Y_j$ by $Y_j-U_j+U_{j-1}$ changes cumulative gain only by $U_0-U_T$. The latter is bounded by $4wz_0$ regardless of horizon. Restoring it on 48 two-hour paths recovered cumulative gain within $2.78\times10^{-16}$ currency. With the sign retained, each tilted matrix changes by diagonal similarity with entries $\exp(\theta U)$ on the left and their reciprocals on the right. Adjacent factors cancel, so the operating cumulants are unchanged. In the pooled model the signs of two records joined at one state can disagree. The cancellation can fail. [Basis reversals and projection error](#accuracy-of-a-numerical-profile) · [T §1.5]

For each sample of 24 histories, use the 7,176 recurrent 24-second transitions after the opening step. Keep funding on the original clock and keep the calibrated weight of each observation. Compare subtracting the endpoint change before pooling with splitting by basis and normalizing these same weights within each refined source. The latter retains twenty operating states but cannot impose the two moment constraints separately in every refined row. On the independent histories starting at 846001 the analogous infeasible row had 28 observations at one long lot, positive basis and positive dislocation. For both samples, use $X$ above with $.004$ replaced by $16wz_0$ and divide by $(wz_0)^2$. The weighted mean cannot exceed $-9.027$ on the original row or $-5.095$ on the independent one.

| Histories | Treatment of basis | Variance rate in currency squared per second | Sharpe per square-root second |
|---|---|---:|---:|
| Training | Pooled | $6.6006012\times10^{-7}$ | .060784 |
| Training | Subtract endpoint change, then pool | $6.5035244\times10^{-7}$ | .061275 |
| Training | Split signs | $6.5092277\times10^{-7}$ | .061240 |
| Independent | Pooled | $6.6327754\times10^{-7}$ | .059883 |
| Independent | Subtract endpoint change, then pool | $6.5374219\times10^{-7}$ | .060292 |
| Independent | Split signs | $6.5409809\times10^{-7}$ | .060259 |

On the split grid, all four cumulants before and after the subtraction agreed to relative error below $2.34\times10^{-13}$ with and without binning. Across the two alternatives and samples the mean moved by less than .071%, the variance fell by 1.38–1.48%, and the third cumulant changed by up to 12.09% in magnitude. These are sensitivities to the projection. They do not bound physical error. The profile keeps the original contract-mark gains, including the terminal position, for all finite horizons.

**Paid fees and funding.** Common requires a separate transition at every completed minute. Retain actual tier charges and rewards. At funding pay the eligible left-limit position once, using the signed pre-settlement basis. Reassign this payment to an otherwise comparable ending only because running wealth does not affect the policy, margin test or other future state under operating credit. The chronological product still applies funding only on the hour. [T §2.6] [T §14.1] [T §18.4]

On the 24 two-hour Common paths per mode, 2,329 maker minutes and 916 mixed minutes reached the 16-lot tier out of 2,880 each. Taker never qualified. One can recover paid discounted lots from the signed fee channel alone. In units $.005wz_0$ its change in $(n\Delta,(n+1)\Delta]$ is $f=9d-16m-48t$ for discounted passive, ordinary passive and immediate lots respectively. At most one order pair can execute in this interval since the dealer requires prior resolution before submitting. Thus $0\le d\le4$ and $d=9f\bmod16$. The maximum distance from integer cash units was below $2.1\times10^{-11}$. This gives 46,976 discounted maker lots and 12,263 discounted mixed lots. A discounted sale or buy can both change paid cash and move the chosen tick if expiry protects the fee. Fitting a permanently ordinary tariff would omit a material part of this strategy's actual execution law.

**Fixed-start test.** Let $v=\sigma^2+\lambda_J j_J^2+2A_e e^{\kappa w} j_I^2\sum_k p_k p_{\rm inf}(k)$. Set $L_T=2z_0\max(w,\sqrt{v\Delta})\sqrt{T/\Delta}$. Treat this as a scale only on Common and Slow block. Check the terminal gain and the four transforms with $\theta L_T=\pm.075,\pm.15$, from a flat position before any publication. For the original fits compare 24 independent hours at seed 9560000 to the full-cycle model, then 128 first steps at 9460000 and 24 independent hours at 846001 to the periodic model. All three sets exclude training. Any first miss uses the immediately following disjoint range of four times the path count.

**Slow block taker.** With 24 training paths the estimated first-hour gain was .05903052. The first 24 verification paths averaged .08979399 and the next 96 averaged .07809763. The largest discrepancies were 3.497 and 4.672 standard errors. All 24 original first-hour gains lay in distinct cash bins, so no within-bin averaging contributed. The old spot gains averaged $-.01518755,+.01585018,-.00008801$ respectively. Thus $G$ alone accounts for 79.19% of the second mean gap. Taking the log of each transform and subtracting $\theta$ times the mean centers its distribution exactly. Changes of the centered part account for at most 2.09% of the absolute log gap over the four tilts.

For this taker, holdings change only at the IOC part of the batch, after outside price shocks. Over a five-second block the old mark gain is precisely the initial signed holding times the change of mark. Subtract $q_-w$ times the change of basis sign to obtain $G$ on the block. The equal-side spot process has zero conditional mean and variance $v\Delta$ over a complete block. Thus the physical revaluation remains a real source of risk even though the model gives it zero mean. On 34,560 training blocks these two cash identities had absolute residuals below $2.3\times10^{-16}$. The observed mean integrated squared inventory of 7,483.96 share-squared seconds per hour implies a spot standard error near .00736 at 24 paths and .00260 at 192. [T §5.2] [T §10.1]

Refit **both** clocks on 192 complete two-hour histories, seeds 816001–816192. Keep the same policy, physical cash, widths and test tolerances. With 24, 48, 96 and 192 training histories the fresh-hour means were .059031, .065765, .076737 and .073785. Replace all three verification cohorts. The fresh 128-path opening test at seed 11461000, 24 full-cycle trials at 11462000 and 24 periodic hour trials at 11463000 passed, with maximum discrepancies of 1.404, 2.488 and .053 standard errors respectively, rounded up. The first sample consists of 128 separate paths each lasting twelve decisions.

#### What the passive dealer pays on Jump-prone

The original full-cycle model missed on the first 24 hourly paths by up to 5.310 standard errors. It passed on the next 96, with a maximum of 2.118. The periodic model also passed its shorter tests. To examine accumulation of small pricing errors, simulate $T=86400$ seconds from the empty account, including 24 actual funding dates. Test the same five quantities as above with the new $L_T$. Also apply the [compensated test](#accuracy-of-a-numerical-profile) to each whole day. For the old spot component $G$ and its exponential martingale $Z_\theta$, use $Y-G$ and $e^{\theta Y}-Z_\theta+1$. Subtract only that spot component. The new shares bear their own adverse price change, and existing shares bear the change in basis. The target, standard error of the simulated mean and three-error threshold use the same conventions as for the short tests.

The original projection gave a mean of $-.431511$ currency per day. On 24 independent days at seed 55616000, every day lost. The original and compensated means were $-.571378\pm.029138$ and $-.531137\pm.011772$. Here and below the uncertainty after $\pm$ is one standard error across whole histories. All ten comparisons missed. The largest discrepancies were 5.106 and 9.179 standard errors respectively.

The retry used fresh seeds 55616024–55616119. All 96 days lost. Mean gain was $-.525907\pm.018845$ and compensated gain $-.517078\pm.009564$. The worst discrepancies were 5.181 and 9.012 standard errors, rounded up. Even the largest discrepancy of the control alone from its expected value was below .547. Reject the 24-history fit. Its median and 95th percentile of ROI, −1.07825 and −.33125, both lie above the corresponding pointwise 95% [rank intervals](#accuracy-of-a-numerical-profile) $[-1.49593,-1.15153]$ and $[-.73282,-.39021]$. The empirical worst 5% averaged −2.33396 compared with a fitted −2.01918. These distribution checks use the whole gain on the original paths without compensation.

**Which trades contributed?** Replay the training and independent two-hour histories with the original policy. On each execution for $n$ lots at tick price $P$ record signed shares $z=en z_0$, where $e=1$ for a buy. At the mark immediately before execution the contribution is $z(S_--P)-|z|f_M$. On a direct informed sweep also charge $|z|j_I$ once, regardless of how many shares offset old stock. On an outside book refresh the mark change has already occurred. There is no additional informed flag. Use actual executed quantity at each event, including a partial or a trade through flat. All 48 replays reproduced all terminal cash channels. Reconciliation of the components against the paid gain after removing old spot exposure was within $1.4\times10^{-14}$ currency. [T §1.5] [T §2.5] [T §14.1]

| Source | Training fills / lots | Training rate | Independent fills / lots | Independent rate |
|---|---:|---:|---:|---:|
| Direct sweep | 10,947 / 14,800 | $1.51956\pm.04471$ | 11,159 / 15,081 | $1.46770\pm.03998$ |
| Outside refresh | 9,196 / 15,429 | $-2.26560\pm.05070$ | 9,251 / 15,503 | $-2.36167\pm.05221$ |
| Old basis, funding and orders | — | $.30198\pm.03075$ | — | $.33456\pm.02942$ |
| Total after removing old spot | — | $-.44406\pm.05554$ | — | $-.55941\pm.05950$ |

The table multiplies two-hour means and standard errors by twelve to compare **rates** per day. These include the opening transient. The full-day tests use actual days. Neither sample had a spread-repair execution. In training, apparent spread income of 2.14113 on refreshes was offset by −4.26787 from valuing new shares at the contract mark instead of the outside midpoint, before .13886 in fees. The 3,607 informed lots in direct sweeps cost .64926 in adverse moves. Counting executions as single lots would miss 3,853 direct lots and 6,233 refresh lots. In 3,813 direct executions the order still had size outstanding immediately after the fill.

**Precision of the refit.** Using the two observed whole-path errors above, the number of two-hour histories that would match the first daily cohort's compensated standard error is $24(s/.011772)^2$, about 534 or 613 depending on whether $s$ is .05554 or .05950. This follows from independence of complete histories, assuming the estimated variance holds. Choose 768, or 32 groups of 24, to exceed both estimates. Keep the first 24 and add 744 histories from 10165000–10165743. Sample the extension at 24 seconds for both fitted clocks and calendar residence, still executing every decision and measuring actual holding times. Only the original 24 enter the one-decision regression. The opening supplement, order policy, exposure equations and tolerances stay fixed. Exclude the previous tests from refitting and from validation.

| Two-hour histories | Compensated rate per day | Fitted first day | Fewest observations in a recurrent row |
|---:|---:|---:|---:|
| 24 | $-.44406\pm.05554$ | −.43151 | 113 |
| 96 | $-.49305\pm.03484$ | −.49580 | 470 |
| 192 | $-.51067\pm.02307$ | −.50563 | 946 |
| 384 | $-.53359\pm.01682$ | −.53424 | 1,919 |
| 768 | $-.55351\pm.01191$ | −.55208 | 3,882 |

The revised maker passed fresh opening, complete-cycle and periodic hour tests at seeds 11661000, 11662000 and 11663000. Their largest discrepancies were .864, .287 and .967 standard errors, rounded up. The fitted mean loss per day grew by .12057 in settlement currency. On the fitted operating clock, removing the exposure constraints moves Sharpe from −.010223 to −.009988 per square-root second.

**Independent day test.** At seeds 56160000–56160023 raw gain averaged $-.591532\pm.032285$ and compensated gain $-.538862\pm.024781$. The worst discrepancies over the mean and four transforms were 1.320 and 1.140 standard errors respectively, rounded up. All 24 days lost. The 95% interval [.85752,1] contains the entire projected loss interval [.998691,.998742]. The median ROI was −1.48674 with pointwise 95% rank interval [−1.75434,−1.22898] against −1.37960 projected. The model's other four quantiles also lie in their rank intervals, each with one unbounded end at this sample size. The worst 5% averaged −2.25625 versus −2.32971 fitted. Losses greater than initial margin are possible under the operating credit convention.

#### Precision and choice of mode for E16

The 24 final market and mode combinations passed 72 fixed-start checks, each on a mean and four transforms. They use 3,072 short paths and 1,152 one-hour comparisons. The maximum discrepancies were 1.550, 2.999 and 2.493 standard errors for opening, complete-cycle and periodic hour respectively, rounded up. Training included 5,400,000 decision intervals and 223,200 additional 24-second observations of joint cash changes. The independent continuing cohorts contained 5,158,080 decision intervals. In these training and continuing records, actual and committed positions respected the two signed limits. Cash channels added to wealth within $1.88\times10^{-14}$, funding payments matched eligible balances within $3.5\times10^{-18}$ and residence sums missed elapsed time by less than $1.82\times10^{-12}$ seconds. Across 116 calibrated fine-grid source rows, effective sample sizes were at least 85.30% of their counts. The maximum residual in the scaled constraints was below $7.36\times10^{-11}$.

**Backward check.** Reconstruct the [conditional expectation recursion](#checking-the-local-concession-profile) from the raw destination and cash observations, using the same weight constraints. Across 2,976 complete hours and 685,488 shorter transitions including the opening supplement, the backwards calculation reproduced the five targets in each of the 72 tests within $1.21\times10^{-11}$ relatively. Keeping individual gains in place of their bin means moved the tests by at most .000103 standard errors. On the independent Jump-prone maker days the analogous maximum changes were below .00000078 raw and .00000102 compensated. All pass decisions were unchanged.

**Resolution.** For the [derivative check](#accuracy-of-a-numerical-profile) use 32 nodes at radii $r/\sqrt{3600c_2}$ and $1.4r/\sqrt{3600c_2}$. Use $r=.55$ except on Calm, where $r=1$ resolves a small fourth cumulant. The worst relative discrepancy in the four rates was below $1.60\times10^{-7}$. Halving both bin widths changed the rates relatively by at most $2.56\times10^{-15}$, .000922, .000542 and .03996 in order. No sign changed. Across both ROI horizons, all four coarse and fine cumulant differences stayed below .401 of the [six-error refinement threshold](#checking-the-local-concession-profile).

Use 8,192 Fourier bins except for the first day of Jump-prone and Slow block maker and mixed, which use 65,536. Repeat with half as many bins and separately tighten the wrap tolerance from $10^{-9}$ to $10^{-14}$. All five quantile intervals, the strict-loss interval and the lower shortfall interval intersected their original counterparts in each comparison. Changes in quantile and shortfall points stayed below .000291 and .000255 horizon SD. The widest original intervals still spanned .09339 and .09342 SD respectively. Strict-loss intervals were at most .000050 wide. For the 44 horizons with remote losses or gains, the bounds on log probability agreed across inversions. These numerical bounds condition on the estimated market law. The shift in the Jump-prone estimate after adding histories is outside that error accounting.

**Sampling.** Refit with 24 continuing histories beginning at 846001, using 11463000 for Slow block taker and 11663000 for Jump-prone maker. The 512 extra opening observations do not affect recurrent cumulants. Refitting changed the sign of skew for Common mixed and Funding carry taker and the sign of the fourth cumulant for Calm maker and Large-tick taker. In separate Common checks use steps of six and twenty decisions without the extra opening records, or add a flag for unresolved reported orders at the original stride. Mixed leads the fitted Sharpe on each. Its relaxation time changes from 3.96 seconds to 2.84, 7.68 and 4.07 respectively. A coarser observation interval can hide faster inventory adjustment.

Compare the fitted leader with its strongest other mode on independent second hours. Divide each sample mean gain by sample SD and $\sqrt{3600}$. Use matching seeds 846001–846024 for all modes, including the two markets with revised fits. These observations are independent of training and overlap the verification samples. Estimate uncertainty of a difference by [deleting one complete matched path](#comparing-paid-edge-on-matched-paths) at a time. Units are per square-root second.

| Market | Fitted leader | Sharpe | Same mode on refit | Second-hour rival | Paired difference | SE |
|---|---|---:|---:|---|---:|---:|
| Common | mixed | .166482 | .171627 | taker | −.026093 | .020536 |
| Calm small-tick | maker | .355455 | .353615 | mixed | .024129 | .074516 |
| Large-tick | mixed | .346095 | .342382 | maker | −.049675 | .087253 |
| Toxic flow | taker | .039723 | .040449 | mixed | .072451 | .012055 |
| Jump-prone | taker | .060784 | .059883 | mixed | .035751 | .005922 |
| Slow block | taker | .033085 | .031871 | mixed | .024405 | .006428 |
| Rebate venue | maker | .216851 | .211410 | mixed | .111123 | .040270 |
| Funding carry | taker | .062575 | .057240 | mixed | .000431 | .005088 |

Only Toxic flow, Jump-prone and Slow block have a lead over **both** rivals above three paired standard errors on these hours. On Common the taker has higher fitted mean than mixed, but also higher variance. Choosing by mean return alone would change the order.

**Curvature.** At one decision on Common, delete whole histories of the physical second hour. In maker, taker and mixed order, the training curvature estimates with one deletion error were $-500.84\pm57.30$, $-222.43\pm74.32$ and $-549.40\pm56.11$. Independent estimates were $-386.18\pm55.25$, $-208.98\pm55.44$ and $-489.46\pm53.41$. The taker estimate is within three errors of zero in training. For the longer regression start after 120 decisions, stratify the 60 reward phases and average funding over the eligible hourly phases, with paths from seed 9660000. As a check, draw 240 independent paths beginning at 69800000 and randomize the minute phase with seed 69800900. Use the actual fitted relaxation horizon. The estimates $-1582.51\pm713.86$, $-200.08\pm743.15$ and $-11.87\pm692.94$ leave all three signs unresolved. Solving the normal equations in spread units reproduced the regressions to relative tolerance $10^{-8}$ with absolute allowance $10^{-10}$ near zero.

**Size and sensitivity.** Use the [paired cash windows](#comparing-paid-edge-on-matched-paths) with seed $34160000+10000j$ for zero-based preset index $j$, adding 1,000 for refinement. Use three windows of 48 and then 96 times the longer of the two decision intervals, with eight and then 24 histories. Across 1,092 initial and 833 refined points, the independent check recovered all intervention cells. Of 120 narrow sensitivities, 15 had a base interval containing zero. On Common the fitted window fee elasticities of maker, taker and mixed are −.104, −.476 and −.362 respectively. Only the latter two intervals exclude zero. At the two-lot base the next lot only matters on reversals. The three Common estimates of the extra edge in units of $g_0=wz_0/\Delta$ are $.0144\pm.040$, $.0234\pm.015$ and $.00696\pm.029$, here with **three** errors.

**Timing.** On Python 3.9.6, macOS arm64, the policy check after removing the concurrent simulation jobs used 428 views per mode, repeated 16 times. Worst elapsed times in milliseconds were .223, .223 and .247 rounded up. Constructing the cases took .793 s with peak process memory below 93 MB. Under competing numerical work one mixed decision took 10.3555 ms. A longer stress test had one wall time above 10 ms in 82,176 calls. That call took 15.584084 ms elapsed but .182584 ms of thread CPU. No thread CPU measurement exceeded .461 ms.

The first external strategy check also stopped on a taker decision above 10 ms. It recorded neither the exact duration nor the cause. A diagnostic using the same import path and four times the calls measured maxima of 1.474 ms elapsed and .419 ms of thread CPU across 82,176 decisions, rounded up. With the policy and limit unchanged, the repeated external timing check measured maxima of .146375, .135625 and .727 ms for maker, taker and mixed respectively. Its setup took .811912 s and peak process memory was 106,627,072 bytes. Keep simulation work off the live decision processor. These measurements give no hard scheduling guarantee.

### Timing the second customer

Use the [four-slot service](environment.md#opposite-customers-and-a-moving-outside-book). All formulas in this section are deductions for that law. E17 updates even if it did not open. For the previous public score $B$, current orientation $H$ and dealer side $d$ that would meet the opening customer, write
$$
\xi=dH,\quad Z=dH(2I-1),\quad R=BH,\quad t=2a-1,\quad z=2r-1,
$$
where $I$ denotes a timely opposite arrival. The three signs $\xi,Z,R$ are independent within a stationary visit. Indeed $\xi$ is fair conditional on the past and $H$. Both values give $\Pr(Z=1)=a$. Furthermore $R=Z_{\rm prev}\eta$ with $\eta=H H_{\rm prev}$ an independent retention sign of mean $z$. This gives $E R=zt$. The update is $B'=HZ$. Conditional on $d=B$, timeliness is equivalent to $RZ=1$. Its probability is
$$
K=(1+zt^2)/2.
$$
Reversing the selected side gives $1-K$. This difference exists even though the conditional mark drift is zero before the trade. A record of order signs in event time alone discards the distinction. [B10 pp. 187–191] [T §7.4] [T §10.2]

#### From two received prices to cash

Use visit length $A$, tick-lot $U$, paid ticket cost $c$ in $U$, and numerical prices in ticks. The letters $p,q_s,b$ below are *unconditional probabilities* of an ordinary passive round trip, shifted passive round trip and immediate round trip. Put $P=p+q_s$, $F=P+b$. For $D-3-f_T\ge2-f_M$, the favorable shift crosses. With $D\ge6$ the reverse direction cannot reach the outside queue front. The ladder at a favorable shift makes the nearest passive price one tick behind the opposing touch, $D-2$ ticks from the mark. At zero shift a passive lot earns two ticks per leg before fees. Immediate execution instead earns $D-3$ gross per leg on the favorable shift. Later immediate reductions remain available after a change in the common mark because the refreshed outside ladder moves with it. [H13 pp. 280–283] [C10 pp. 234–235] [T §14.1]

| Mode | $p$ | $q_s$ | $b$ | Gain on no fill |
|---|---:|---:|---:|---:|
| Maker | $(1-x)/2$ | $x/4$ | 0 | $-c$ |
| Taker | 0 | 0 | $x/2$ | 0 |
| Mixed | $(1-x)/2$ | 0 | $x/2$ | $-c$ |

A passive fill requires $d=B$. A favorable shift also requires $j=B$, independently with probability $x/2$. The unconditional occurrence of each category is independent of $R,Z$ by symmetry. On an ordinary or shifted passive fill, respectively, define
$$
g_0=4-2f_M-2c,\quad g_1=g_0+2(D-4),\qquad
l_0=L+c,\quad l_1=l_0+D-4.
$$
The gain is $g_i+BN-l_i(1-RZ)/2$. A miss loses the mark jump, pays for one more attempt and forgoes the shifted exit if offered. An immediate pair earns $g_T+BN$ with $g_T=2(D-3-f_T-c)$, irrespective of who trades next. Independent news has variance $v_N=J^2/2$. For no-fill cash $e$, put $S_l=p l_0+q_s l_1$. Then
$$
m=(1-F)e+p g_0+q_sg_1+b g_T-(1-K)S_l,
$$
$$
m_2=(1-F)e^2+Fv_N+b g_T^2+
\sum_{i=0,1}p_i\{K g_i^2+(1-K)(g_i-l_i)^2\},\qquad (p_0,p_1)=(p,q_s).
$$
The same mean splits in the order used by the ledger. On a shifted passive fill a dealer conceding two ticks on entry relative to the local outside midpoint earns $D-2$ relative to the mark. The local spread contribution is $-2$ ticks on that leg, since the dealer improved a three-tick half-spread by five ticks. On a timely shifted close the same split holds. On a late close the final ladder is centered. This gives the following eight expected channels before multiplication by $U/A$.

| Channel | Expected amount per pair in $U$ |
|---|---:|
| Spread | $4p-4K q_s-6b$ |
| Basis | $D[(1+K)q_s+2b]$ |
| Fees | $-2(f_M P+f_T b)$ |
| Fill mark | $-PL(1-K)$ |
| Inventory mark | 0 |
| Messages | $-cN_c$ with $N_c=2F+(1-K)P+(1-F)\mathbf1_{\rm mode\ne taker}$ |
| Funding and rewards | Both 0 |

At the second cutoff the prior position earns the full move. Conditional on $H,d$, the mean is zero. If the offset executes, its opposite share cancels that gain. The mean cancellation per open passive lot is $-E[kL(1-k)/k\mid d=B]=-L(1-K)$. News after entry is a separate event of zero conditional mean. Directly adding the eight amounts gives $m$. A realized late loss belongs in this total only once. [T §1.5] [T §20.3] [B17 pp. 319–322]

#### Persistence, inventory and both regression horizons

Once signs are expressed relative to $B$, conditional expected cash given $R,Z$ equals a constant plus $S_l RZ/2$. The other independent inputs are fresh each visit. The consecutive products $R_iZ_i$ and $R_{i+1}Z_{i+1}$ share $Z_i$ and have product mean $z^2t^2$. Each product has mean $zt^2$. Products two or more visits apart use disjoint innovations. Thus the long-run variance per pair is
$$
V=m_2-m^2+\tfrac12 S_l^2 z^2 t^2(1-t^2).
$$
The last term is twice the lag-one covariance. For $n$ active visits, multiply the one-visit variance by $n$ and the correction by $n-1$. Reflection interchanges the signs of held lots. A passive lot stays for one slot if timely and two if late. An immediate lot stays for one slot between effects. Therefore calendar occupation outside zero is $O=[F+P(1-K)]/4$ split equally across signs.

The transition from $(H,B,j)$ at a completed cycle depends only on $H$. After one application to a function, the result is a function of $H$ alone. The nonzero eigenvalues are those of the two-state orientation chain, $1,z$, with $z\in(0,1)$. The cold row adds a zero eigenvalue. The phase relaxation time is $-A/\log z$. The holding duration and this relaxation time measure different things. [T §13.1] [T §20.1]

Let $X$ denote a one-visit common mark change, $Y$ the corresponding gain in tick-lots and $V_0=H(X-N)$. Put $h_0=1/[2a(1-a)]$. Given the full sequence of orientations, the pairs $(\xi,Z)$ and news remain independent across visits. With $p_+=a,p_-=1-a$,
$$
V_0=L\xi\left(\frac{\mathbf1_{\xi=Z}}{p_\xi}-1\right).
$$
For fixed $\xi$, the bracket is $(1-p_\xi)/p_\xi$ with probability $p_\xi$ and $-1$ otherwise. Consequently $E V_0=E[\xi V_0]=0$, $E[ZV_0]=L$. Summing over the two equiprobable values of $\xi$ gives
$$
E[(1,\xi,Z,\xi Z)V_0^2]/L^2
=(h_0-1,-th_0,-t(h_0-1),h_0-2).
$$
Averaging $Y$ over only the fresh ladder shift, and dropping a constant, gives
$$
(1+R\xi)\big[W-S_l/2+S_l\xi Z/2\big]+(F+P R\xi)BN,\qquad
W=p(g_0+c)+q_s(g_1+c).
$$
Insert the four moments into the covariance with $X^2=(HV_0+N)^2$. The news terms vanish by centering, symmetry and $E[\xi V_0]=0$. The surviving terms give
$$
C_0=(h_0-2)L^2[(1-K)S_l-zW].
$$
For a preceding move $X_-$ only the $R$ term of $E[Y\mid R]$ matters. It has coefficient $S_l t/2$. Since $R=Z_-\eta$, the preceding-square covariance is $-S_lzt^2(h_0-1)L^2$. For $E[Y X_- X]$ the $RZ$ term contributes $S_lL^2/2$ by $E[ZV_0]=L$ twice. The news exposure contributes $Fv_N L$ because $E[B X_-]=L$. All other lags vanish after conditioning on the orientations. Each visit's conditional price increment is centered with the same variance. Combining adjacent terms gives
$$
C_1=S_lL^2[1-zt^2(h_0-1)]+2Fv_NL.
$$
With $v_0=L^2(h_0-1)$, $v_X=v_0+v_N$ and
$$
m_{4X}=\tfrac12 L^4\sum_{k\in\{a,1-a\}}
\left[1-k+(1-k)^4/k^3\right]+6v_0v_N+J^4/2,
$$
the fourth moment of $n$ moves is $n m_{4X}+3n(n-1)v_X^2$. Joint reflection preserves cash and negates the common move. It forces $\beta=0$, with $X$ orthogonal to $X^2$ in the regression. Subtract the squared second moment to obtain
$$
\Gamma_n=\frac{2[n C_0+(n-1) C_1]}{n(m_{4X}-v_X^2)+2n(n-1)v_X^2}
$$
in lots per tick. In particular taker has $S_l=W=0$ but a positive adjacent news term. For the three presets $\tau=938.7220143$ s. From first delivery the last possible trade of pair eight is at $7A+2.75h=922.5$ s, before $\tau$ and after the mark shocks. Consequently $\Gamma_8$ applies. The calculator retains the paid prefix at the specified real horizon, also when a residual interval ends earlier. A rational recurrence on the four signed states checked $n=1$ through 16 and the actual $\tau$. Across 153 comparisons, nonzero curvature agreed within $1.9\times10^{-13}$ relatively and the three one-pair taker curvatures vanished analytically.

#### Finite gains and directional information

Let $P_y$ be the transition submatrix for each distinct settled gain $y$ on the full thirteen states, including the initial observation. For finite ROI only, group the cold state by itself and the others by $R=\pm1$. Form a matrix $Q$ whose rows place unit mass on the cold state, or split the group between the two signs of $H$ equally and the three shifts with their independent probabilities. Conditional on a gain, reflection still pairs the signs and the next ladder is fresh. If $G$ is the state-to-group indicator, $A_y=Q P_y G$ satisfies $Q P_y=A_y Q$. Thus the reward at every step restores the conditional distribution within each successor group. By induction this holds for any sequence of observed cash increments. The shortcut needs $p_0=p_0GQ$. The calculator checks both identities entry by entry with zero absolute tolerance at a structural zero. It refuses a partition that fails. For the tilted matrix $M(\theta)=\sum_y P_y e^{\theta y}$ this preserves $p_0 M(\theta)^n\mathbf1$ exactly for eligible starts. Keep all signed states for channel checks, relaxation and joint price moments.

The first service costs nothing. From its end the joint law of $H,B,j$ is stationary because the initial orientation was fair. Use $719$ active services in one day and $21599$ in thirty days. Independent verification conditioned instead on the old sign $Z_-$. For $\alpha,\beta\in\{-1,1\}$ write
$$
A_s(\theta)=E[e^{\theta Y}\mid RZ=s],\qquad
K_{\alpha\beta}(\theta)=\Pr(Z=\beta)\{r A_{\alpha\beta}(\theta)+(1-r)A_{-\alpha\beta}(\theta)\}.
$$
The two signed atoms fix timeliness whenever a passive opening occurs. The other outcomes use the same independent shift and news law. The first active start is $(a,1-a)$. Expanding powers of this two-state matrix in rational coefficients gives the first four cumulants without solving the original eigenproblem. A joint cumulant involving two sets with an intervening empty visit vanishes because the exponential transform factors and its logarithm adds. Thus a contributing term of order $j$ spans at most $j$ consecutive visits. Its number of possible locations grows by one for every extra visit once $n\ge j$. Difference the finite cumulants at $j$ and $j-1$ to get the per-visit rates. [T §20.1]

All 36 rates agreed with the signed kernel within $4\times10^{-14}$ relatively. For the three markets and modes, ten nonzero tilts spanning both signs at seven horizons from one to 21,600 visits gave 630 log-transform differences below $1.5\times10^{-11}$ in absolute value. In the Rare displacement taker case every completed gain is zero or strictly positive. Even though the zero atom preserves a finite rate for **nonpositive** terminal cash, the strict loss probability is identically zero. Both reported exponents are infinite. A placement charge before execution can leave the dealer down during a visit. Bounded intravisit fluctuations then give a finite drawdown bound. For the other eight cases either sign can repeat. A bounded excursion before the next renewal shifts a large drawdown threshold by at most a constant and leaves its exponential rate unchanged. [T §20.3]

The [units and scaling rules](#expression-scaling-value-and-later-estimation) apply with cash unit $U$ and clock $A$. With bounded payoffs and positive fixed news variance, $Fv_N$ bounds $V$ below. Relative to no-fill cash the squared difference is bounded times the fill indicator, and the covariance correction is $O(F^2)$. Hence $V=\Theta(F)$. Near a two-sided edge break with positive limiting variance, expand
$$
A\Lambda(\theta)=mU\theta+VU^2\theta^2/2+O(\theta^3).
$$
The minimizer is asymptotic to $-m/(VU)$ and the second zero to twice that value, giving $\iota\sim m^2/(2AV)$ and $R^*\sim2m/(VU)$. At fixed active inputs the same expansion at $\theta=s/(U\sqrt{nV})$ after centering leaves $s^2/2$ in the log transform. The initial factor converges to one. The standardized quantiles therefore tend to normal quantiles and bounded second moments give convergence of the corresponding lower-tail means. This yields the orders in the ROI rows. The median has zero limiting standardized displacement.

#### Which service windows can trade?

Take the first timer at or after opening delivery, with lag $\ell$ from that delivery. Reserve callbacks at the same lag from the next two reports. Reject the entire visit when $\ell>h/2$, because the first ticket would miss the opening. Each qualifying callback has the same slack. A separate increase of the effect delay to $d_e$ leaves $3h/4-d_e$ for lag. Equality qualifies, including for an IOC. With no overlap between customer windows, later effect within that slack cannot change the executed price. Above $3h/4$ even an aligned opening misses.

For $\Delta/A=u/v$ in lowest terms, start the opening timer at a delivery. Across $u$ visits, lags are the residues of $-iv$ modulo $u$ in units of $A/v$. At most one call can start a visit. Thus the long-run fraction served at default latency is $f_\Delta=\min(u,1+\lfloor v/8\rfloor)/u$. The score updates after skipped pairs. The exogenous stationary law is identical on each scheduled date, so the edge multiplier is exactly $f_\Delta$, irrespective of dependence between neighbouring gains. Both rational limits at $\Delta=A$ are $1/8$ while equality serves every visit. There is no local elasticity there. Through the 300 s comparison ceiling every rational timer is profitable if the underlying mean is positive, with $f_\Delta=\Theta(A/\Delta)$ for $\Delta\ge A$. A different clock origin changes this calculation. [arXiv:1806.05849 pp. 5–9]

A calendar check across 25 spacings per market and mode covered 4,851 operating visits. There were 864 eligible openings, including 117 exact ties. On 27,216 conditioned settlements, 1,008 paths tested a real order due exactly at the sweep. All 12,420 late opening calls withheld the ticket. Paid ticket counts and edge matched the multiplier within $6\times10^{-16}$ relatively. At 119.0625, 120, 120.9375 and 300 seconds the fractions were $17/127,1,17/129,1/5$ respectively.

#### Independent checks on the return tails

The daily and monthly tables invert the cold-start distribution on multiples of $U/64$ with a wrap target of $10^{-14}$. The cash reduction has three states. A direct thirteen-state inversion for Costly immediacy maker gave the same quantiles and log losses within $6\times10^{-12}$ of the reduced result. Independently invert the two-state $Z$ transform at periods $3\cdot2^k$ and $5\cdot2^k$, choosing $k$ separately from finite Chernoff bounds. For small loss probabilities, solve for the finite tilt centering cash at zero with 65 decimal digits and reweight the negative atoms. The largest calculated wrap bound was under $1.27\times10^{-24}$ for these independent inversions. Before clipping, numerical negative mass was below $3.4\times10^{-12}$. These are separate diagnostics for wrap and roundoff.

Across 18 active horizons all 90 quantiles matched at both resolutions. The smallest CDF margin from a target rank exceeded $2.12\times10^{-8}$. The four standardized return summaries (mean, SD, skew and excess) agreed within $3\times10^{-11}$ relatively and fractional ES within $1.2\times10^{-10}$. The 16 finite log losses differed by less than $4.4\times10^{-12}$ absolutely. For example Frequent displacement taker has thirty-day log loss about $-3527.41416$. A printed exponential preserves the scale after a direct floating-point probability underflows.

On Rare displacement taker the conditional probability of entry is $1/128$ regardless of history. Each such entry yields $175/32+BN$ with $N$ of magnitude zero or two. Thus for $n$ active pairs the count is binomial with parameters $n,1/128$. Conditional on count $i$, 32 times the sum of gains has law $111i+64\,\mathrm{Bin}(2i,1/2)$ by expanding the square of a fair Bernoulli generating polynomial. The zero atom is $(127/128)^n$. Since the minimum at count $i$ is $111i$, summing through counts 19 and 316 respectively suffices through the two 99th percentiles. At the day 5% quantile the CDF jumps from .04313988 to .06447791. Filling just the missing fraction gives signed ES .35433816 for a day and 38.77481749 for a month. A 60-digit sum agrees with both to $4\times10^{-12}$ relatively.

#### An opening choice with one ticket

Measure the expected positive gap below four tick-lots in a single service after a mandatory public observation. Give every dealer the same common news, ladder, one opening instruction, real late match and terminal mark. Permit any reduction price or leaving residual inventory to the terminal mark. A free dealer who sees the current orientation **after** entry has more exit information than the compared policies. For $D=6,J=2$, $a=.9$, $L=9$, $f_M=0$, $f_T=.25$, consider first the ordinary ladder. Removing message charges can only lower the loss.

* An immediate opening costs $3.25$ ticks relative to the mark. At most two ticks of exit concession are available. News is centered. The dealer can exit immediately before the timing shock independently of its realization. If it waits, only $q=d$ can close passively at the timely sweep, thereby forgoing a favorable common move. Otherwise the conditional expected exposure gain is zero. Hence an immediate opening has negative expected cash and expected gap at least four.
* No order, joining behind six lots or quoting farther back also costs four in gap. For any improving passive opening the best price earns two ticks on a hit. Its probability is $1/2$. A less favorable opening price cannot improve any subsequent attainable cash.
* On a hit write $w_N=dN$. With $k=.9$ a timely holding would earn just one tick of price improvement. A passive reduction can earn two. Its gap including the late fallback is $.9(-w_N)^++ .1(9-w_N)$, below the immediate reduction gap $5.25-w_N$ on every news atom. It averages 1.35. With $k=.1$, even granting zero gap on success, $.9(9-w_N)>5.25-w_N$ on all three atoms. Immediate reduction is best, with mean gap 5.25.

Consequently a direction chosen independently of $H$ before seeing this pair costs at least $2+(1.35+5.25)/4=3.65$. For a preselected side with an adaptive decision to wait, additionally grant the previous orientation **before** deciding release. Conditional on that orientation no earlier information helps predict the fresh retention sign. The dealer quotes only when the old orientation matches the proposed side for $.92\le r\le.98$. Its resulting free lower bound is $3+[1.35r+5.25(1-r)]/4$. The other half prefers to omit the service because $5.25r+1.35(1-r)>4$. Give either rival zero gap in the displaced case, multiplying these lower bounds by $1-x$. The comparison concerns the restricted information used for side selection. A dealer allowed to select either opening direction from previous signed timeliness would have E17's control.

To prevent an old absolute price from acting as a timing label, use grid-translation invariant decisions. An equivalent comparison starts the observation at a price uniform on $P_0$ minus the possible observed changes, then scores the service conditional on opening at $P_0$. The changes are $\pm\{1,3,7,9,11,79,81,83\}$. Every history has probability $1/16$ of satisfying the condition. The last public sign by itself is fair independently of the orientation. This construction leaves the complete previous tape available to a deferral rule.

A full menu check on 9,216 histories covered three ladder shifts, two opening directions, both current orientations, both aggressor directions, three news outcomes, both deadlines and eight actions at each of two decision dates. The actions comprised abstention, one IOC, joining, and the five improving ticks. A real late reduction took the best reachable price. The minimum free gaps were 3.65 on ordinary and .125 on displaced ladders for a dealer choosing its side without timing. The looser zero bound on displacement is sufficient. Independent execution of the actual E17 companion on 1,296 histories verified the three persistence comparisons in the entry.

### Pricing a displaced book after a sweep

In the [five-slot recovery market](environment.md#three-external-sweep-sizes-at-the-same-price), express prices in ticks and cash in tick-lots $U$. E18 receives the pre-sweep mark $S_0$ and the signed group at the same updated touch for three sizes. The value of a position through resolution depends on the group's conditional probability of further repricing. A local price movement only affects cash if an order trades. [T §4.5] [T §8.3] [H19 pp. 403–404] [C10 pp. 234–235]

#### Paid cash and decision thresholds

Let $e=-s$ be the proposed position sign, $w_i$ the three probabilities of size, and $d_i=(1,3,7)_i$. A paid opening buys or sells one share in lot units. Its tick price is $S_0+4s+e l_1$ and the actual closing price is $S_0+sJB-e l_2$. Each $l_j$ is $-1/2$ for posting, $+1/2$ for crossing. Multiply the price difference by $e$ and deduct charges. This gives
$$
Y=g_i-JB,\qquad g_i=4-l_1-l_2-f_1-f_2-2c.
$$
The four ticks are the opening execution's basis against the common mark. The $-l_j$ terms book spread, and the movement $-JB$ is on held inventory before the offset. No other gain accrues on restoration. To sell passively after buying from a seller, the dealer must wait behind the restored outside asks. After resolution the new best has four lots, and the five-lot opposite customer reaches the last lot. A dealer going with pressure has no such assurance. [T §1.6] [T §6.2] [B3 pp. 50–54]

At entry the forecast residual $D_i=4-\widehat J d_i\widehat a$ pays for both executions. Reserving the full immediate exit, two tickets and a cushion $b_0$ leaves $D_i-1/2-f_T-2c-b_0$ relative to the delivered midpoint. A same-side join requires at least $f_M-1/2$ and an immediate opening requires $1/2+f_T$. In the active presets $\widehat J=6$, $\widehat a=7/64$, $b_0=5/8$. These tests give a crossable first size, a postable second size and no third ticket. The passive opening reaches the dealer only with five follow lots because the single lot leaves three ahead. A miss costs $c$. It creates no exit order. The all-in cushion applies conditional on execution. On an unfilled post the message cost can still defeat the unconditional return.

For an admitted class put $t_i=1$ on an immediate entry and $t_i=r$ on a post. Let $F=\sum w_it_i$, $b=\sum w_it_i a_i$, $N=\sum w_i(1+t_i)$ with sums over admitted classes only. For $j=1,\ldots,4$ the raw moment follows by partitioning misses, recovery and news,
$$
M_j=\sum_i w_i\left[(1-t_i)(-c)^j+t_i\{(1-a_i)g_i^j+a_i(g_i-J)^j\}\right].
$$
Thus $m=M_1$, $V=M_2-m^2$, $\kappa_3=M_3-3mM_2+2m^3$ and $\kappa_4=M_4-4mM_3+6m^2M_2-3m^4-3V^2$. The cumulant rates multiply the corresponding cumulant by $U^j/A$. In particular basis is $4F$ and mark cost $Jb$ per visit. One more requested lot changes nothing with one lot funded.

#### Three modes and changes in charges

At the presets $128m$ is $216r-4,55,53+51r$ for maker, taker and mixed respectively. In the same order $1024M_2$ is $8766r+2,1654,2631r+1655$. For two positive means, cross multiplication cancels the common squared-means term from $m_i^2 V_j-m_j^2 V_i$. Dividing each result by its positive constant gives the following signs.

| First mode minus second | Polynomial in $r$ | Equality with both means positive |
|---|---|---:|
| Mixed minus taker | $4302054r^2+982749r-360289$ | .196898791928 |
| Maker minus taker | $38584512r^2-14687631r+10207$ | .379965101194 |
| Maker minus mixed | $5552865r^3+1404173r^2-1525125r+1159$ | .412205405157 |

The first polynomial increases. The others are strictly convex for $r\ge0$, negative at $1/54$ and positive at one. Any smaller root lies where maker already loses. The maker–taker equality is below mixed. At the outer two crossings the adjacent winners tie.

Adding $d\ge0$ ticks to **both** fees subtracts $d$ from the remaining concession and adds $d$ to each price test. Equality is executable. Hence size 17 loses passive eligibility just above $29/64$, size 16 loses immediate eligibility above $35/64$ and passive eligibility above $71/64$. Replace $g_i$ by the new roles' payoff after subtracting $2d$ from the old fee schedule for those roles. Summing gives

| Added ticks | $128m_M$ | $128m_T$ | $128m_X$ |
|---|---|---|---|
| $[0,29/64]$ | $(216-128d)r-4$ | $55-64d$ | $53-64d+(51-64d)r$ |
| $(29/64,35/64]$ | $(129-64d)r-2$ | $55-64d$ | $55-64d$ |
| $(35/64,71/64]$ | $(129-64d)r-2$ | $0$ | $(93-64d)r-2$ |
| Above $71/64$ | $0$ | $0$ | $0$ |

A local increase costs $2F$ per tick. Thin mixed reaches zero at $61/64$ and loses through $71/64$ before falling idle. For comparison, taker stays positive through the last executable immediate fee and then stops. Across 69 mode calculations varying reach and 189 varying fees, 6,120 physical gains matched independent price arithmetic within $5\cdot10^{-16}$ tick-lot. Tests included both sides of each ranking switch and exact price equalities.

Keep the forecast fixed when changing realized incidence $a$ or jump size $J$. Since $b$ is proportional to $a$, the mark term alone changes. Thus both elasticities are $-Jb/m$. At fixed incidence the unconditional RMS move $J\sqrt{9a/2}$ is proportional to $J$ because the sign is fair. There is no Brownian component to scale here. The RMS experiment also changes the conditional news loss. Interpolate the linear dependence between adjacent integer jumps only to report the root and exact grid slope. Increasing $a$ beyond $1/7$ leaves the model. The incidence root is outside this domain in all nine active cases.

#### Exposure and the return law

An IOC entry executes at $1.5h$ and an IOC exit at $3.5h$. Passive fills occur at $2h$ and $4h$. Conditional on a completed pair, both pure roles hold for $2h$. A mixed passive entry followed by an immediate offset holds for $1.5h$. Write $P$ for that pair's unconditional probability. Thus the occupied fraction is $(2F-P/2)/5$ and reflection gives equal positive and negative mass. No inventory, outstanding instruction, price-dependent restriction or predictive variable survives into a fresh visit. The state at renewal is a singleton with zero e-fold time. The holding times are strictly positive even though no second relaxation regression exists.

For $n$ visits let $X=\sum s_jJB_j$ in ticks. The sign cancels odd powers, even conditional on cash. The slope is zero. In $\operatorname{Cov}(\sum Y_j,X^2)$ only $nJ^2\operatorname{Cov}(Y,B)$ survives. The variance of $X^2$ is $nJ^4p(1-p)+2n(n-1)J^4p^2$ by counting equal and paired indices. Also
$$
E[YB]=\sum_i w_i a_i[t_i(g_i-J)-(1-t_i)c].
$$
Twice the covariance divided by that variance, times lot size over tick size, is the reported gamma. For one visit on the baseline the three dimensionless coefficients in order maker, taker, mixed are $(2-228r)/1053,-727/10530,-(721+927r)/10530$. Every profitable mode is negatively curved. Skips matter because they still move the mark. Exact joint convolutions on 54 horizons through six visits and calculator projections through eight confirmed this result.

Let $H(z)=E[z^{16Y}]$ on the specified charge grid. The visits are independent. The single-state tilt is $H(\exp(\theta U/16))$ and its log divided by $A$ gives the rate. Both extreme outcomes have positive mass on active presets. The adjustment and loss roots therefore use the two-sided finite law. A partial visit holds at most one lot across a bounded shock with at most two charges of each kind. Adding its bounded wealth excursion cannot change either asymptotic exponent. The table uses the general small-edge expansions from the profile standard, with $V$ bounded away from zero. Scaling time multiplies both higher-moment times by $A$. The standardized higher cumulants of $n$ visits divide by $\sqrt n$ and $n$. The central limit and the second-moment bound on normalized sums give the displayed central-quantile and shortfall scales. The ROI law starts flat and uses exactly $n=720$ or $21{,}600$ complete visits.

Varying the visit frequency dilates the whole aligned schedule. For a decision-only change leave the customer and report clocks fixed, starting the timer at the first delivery after the sweep. Accept only its first opportunity in each entry window. Reserve the same lag for the offset two slots later. With effect delay $d_e$ the slack is $3h/4-d_e$, including equality. For $\Delta/A=u/v$ reduced the lag residues are multiples of $A/v$ up to $(u-1)A/v$ in some order. Therefore the fraction reached is zero for negative slack and otherwise
$$
\min\{u,1+\lfloor v(3h/4-d_e)/A\rfloor\}/u.
$$
Every accepted visit has the original mean. At $d_e=h/4$ both rational limits at $\Delta=A$ are $1/10$, compared with one at equality. This is the [timer count](#which-service-windows-can-trade) with a five-slot visit. For $\Delta\ge A$ the fraction lies between $A/(10\Delta)$ and $1.1A/\Delta$. Later action through the deadline leaves the execution price unchanged. Increasing effect delay beyond $3h/4$ eliminates every aligned visit. [T §2.5]

#### Independent checks of recovery risk

At the nine active combinations the four derivatives from the shared perturbation calculation differed by less than $9.5\cdot10^{-13}$ relatively from 128-node contours of radii .085 and .125 in inverse currency. Comparisons with rational raw moments were within $6\cdot10^{-15}$ relatively. Independent high-precision solves of $E[Y\exp(tY)]=0$ and $E[\exp(-RUY)]=1$ reproduced the loss and drawdown rates within $4.1\cdot10^{-13}$ relatively. For the daily check, shift the smallest lattice index to zero, clear denominators and let $L(z)$ denote the resulting integer polynomial. Use the coarsest common lattice of the paid outcomes. With $D=L^n$, coefficient comparison in $LD'=nL'D$ gives
$$
D_0=L_0^n,\qquad kL_0D_k=\sum_{j=1}^k ((n+1)j-k)L_jD_{k-j}.
$$
Undo the shift and divide by $L(1)^n$. All 488,167 coefficients over seven distinct day laws were nonnegative integers, with exact total mass. The same taker law occurs three times.

For both horizons independently evaluate the generating polynomial of the **unshifted** integer total at equally spaced angles with two separate periods and radius below one. For a cutoff $k$, multiply by $z^{-k}$. Its constant coefficient is the atom at $k$. Including $z/(1-z)$ instead sums all strictly lower masses, and $z/(1-z)^2$ weights each such mass by its distance to $k$, by geometric expansion. Thus the signed lower average is $k-20E[(k-X_{\rm cash})^+]$ in integer units at the 5% cutoff. The two 77-digit evaluations used periods between 6,809 and 474,353. Log losses agreed within $6\cdot10^{-66}$, and the exact daily probabilities and lower averages agreed with the independent method within $10^{-40}$ relatively at saved precision. Against the published calculator the largest absolute log-loss difference was $4.25\cdot10^{-11}$ and relative errors in the four ROI summaries and shortfall were below $5.45\cdot10^{-11}$. All 90 quantiles matched. The closest cumulative probability to a requested rank was over $1.25\cdot10^{-7}$ away. A reported exponential below machine range still represents a positive probability.

Queue checks compared 7,200 isolated services and 3,840 consecutive visits using the actual policy. They included independently lagged entry and release calls, repeated exposure to one pressure sign, signed prices and negative operating equity. For 2,160 comparisons against the finite model, every paid channel, price move and inventory duration matched. The old opposite print can arrive in the observation bundle for another opening. The policy checks the dated suffix. In 4,752 additional exact-cutoff settlements on nine tick sizes, 22 slot lengths and two lots of different unit sizes, the largest relative cash difference was below $1.3\cdot10^{-10}$. All 396 first representable lags beyond the deadline were rejected.

#### Value of seeing the executed size

Consider the first visit, equal capital, one signed lot and at most one opening fill. Compare expected positive gap below $T_0=19/8$ tick-lots, $R=E[(T_0-Y)^+]$. Grant a rival any one pre-sweep ticket expiring inclusively at slot 1. If still flat grant another ticket after renewal, expiring at slot 2. A dealer working only from a cancellation, a marked-asset forecast or an earlier gap cannot select the new opening by the just-executed size. Allow the post-sweep choice to depend on sign, price, current renewed depth and own miss, excluding reconstructions of size from prints, refill quantities or intervening depth. This is a restriction on the compared rules. The tape is public. Grant both order roles, free messages and no fees. Hold through resolution or reduce against the permitted opposite customer. Even granting half a tick **better** than the common mark on any final reduction bounds gains from above. A missed exit keeps its true marked value. By symmetry consider an upward sweep.

* Abstention costs $T_0$. Selling into the new bid gives at most $4-6B$, hence risk at least $(T_0+2)p$. Buying at the new ask gives at most $-4+6B$, hence risk at least $T_0+4-6p$.
* A post-sweep ask joins behind four. On five lots its gain is at most $5-6B$. A one-lot order leaves it untouched. The bound is $(1-r)T_0+r(T_0+1)p$. A deeper ask cannot execute even in normalization because the new outside bid advances by at most one tick. A passive bid sees no seller.
* A pre-sweep ask at one of the first three prices intercepts every buy size. With a 16-lot order this can leave only 15 outside lots consumed and a three-tick shift. At the fourth level the dealer is seventeenth. With exactly 16 lots, the new outside bid crosses that older ask before inclusive expiry. Larger buys take it directly. Every such interception therefore earns at most $4-6B$ at final reduction. A still higher ask or a bid misses independently of size given the sign and cannot infer size from the miss. The renewed book then admits the preceding bounds.
* A pre-sweep IOC pays half a tick. Give it zero gap on the favorable pressure sign. On the adverse sign an early immediate close loses at least five ticks, and holding through news earns at most $-6B$. Even granting foresight to choose between those exits leaves risk at least $(T_0+5p)/2$ over the signs. A passive early offset cannot meet the continuing adverse customer.

Randomizing cannot lower the minimum of these five bounds. At the Thin point the best bound is $2205/1024$ versus paid taker risk $249/128$. For $0<r\le1/2$, the passive bound is smallest at $r=1/2$ on $19/194<a<1/7$. Subtracting the paid risk $3T_0/4+6a/4$ from the five bounds in order gives numerators $19-48a,582a-57,147-912a,195a-19,312a-19$ over 32, all positive there. The restriction to rules without post-sweep size selection matters. A rival with that same control can copy the IOC.

A separate FIFO replay used 17 pre-sweep actions, 11 post-miss actions and three reductions on all 24 sign, volume, follow and news branches. The 13,464 histories accounted for the rival's own consumption, outside normalization, cash and inventory. An additional 216 paid outcomes at three incidence values and three follow probabilities checked E18 against the same ledger one tick higher. [T §2.5] [T §4.5]

### Conventions that affect comparisons

The skew time carries its sign. The reported gamma is twice the fitted quadratic coefficient. The block relaxation time is its exponential e-fold time. Finite distributions use the fixed-horizon transform or paths from the declared start. ES averages exactly the worst 5%, including fractional mass at its cutoff. Loss is strict and uses negative tilts for a downside event. The adjustment root applies to a fixed buffer and, under the reversal conditions, stationary current drawdown. Every table uses the same event meanings, capital units and clock.

### Releasing inventory against cumulative turnover

In the [block service](environment.md#a-block-and-two-release-windows) use signed inventory in lots and cash in tick-lots $U=z_0\,\mathrm{tick}$, with $z_0$ shares per lot. A paid opening transfers $n=1$ or $2$ lots in direction $e$. The turnover mandate permits at most one reducing execution per four later outside lots. It limits both filled and still executable quantities. The mandate is a cumulative version of a participation constraint. It measures executions of other participants and has no cash value by itself. [C9 pp. 206, 217] [G5 pp. 94–96] [T §15.7]

#### Credit, settlement and the return polynomial

The first eligible observation excludes the whole acquisition window through slot 1, even on an early IOC. The intervening pair gives $V_o$ lots gross. With $i=0,1,2$ for $V_o=2,4,8$, release at most $x=\min(n,i)$ lots at the early window. Two older lots sit at the same price. Hence a passive release fills $l=\min(x,(L-2)^+)$, an immediate release fills $l=x$. A resting remainder dies at the inclusive cutoff before the next pair. For the late order the unspent balance is
$$
B_{\rm late}=V_o-4l+6+L-l\,1_{\{\text{passive release}\}}.
$$
The dealer's IOC has already been removed from public executions before counting $L$. On a passive fill exactly $l$ of those $L$ lots have this account as counterparty. In both cases $B_{\rm late}\ge8-4l\ge4(n-l)$. The customer at slot 5 can reach both lots behind two, or the new outside touch can take both immediately. Thus $Q=n-l$ is both the residual across the news and the size actually sold or bought back late. Debit its fills once and let surplus credit lapse. Without an acquisition there is nothing to release. This proof depends on the final customer, the available depth and the outside volume floor. An expired offer alone can never remove inventory. [T §2.5] [arXiv:1312.0563 p. 16]

Let $I$ denote acquisition, $F=E[I]$, and $N$ the number of messages. For an admitted distance $d$ let $t_d$ be the chance of acquisition, $r$ on a passive order and one on an immediate order. A miss gives $Y=-c$ and an omitted opening gives $Y=0$. Write $g_M=1/2-f_M$, $g_T=-1/2-f_T$ for net execution relative to the outside midpoint. On a fill the two roles are opening $j$ and release $k$, the latter identical across release windows. Then
$$
N=1+1_{\{x>0\}}+1_{\{Q>0\}},\qquad y=n(d+g_j+g_k)-cN,\qquad Y=y+QX.
$$
The basis contribution $nd$ is earned on entry only. Each later lot realizes $g_k$ relative to the mark prevailing at that execution. Only shares still held when the mark changes earn or lose $X$. This is a cash identity including all ticket costs. [C10 pp. 234–235] [T §20.1]

Let $p_i=(1/4,1/2,1/4)_i$ and $t_L=(1/4,1/4,1/2)_L$ on $L=0,3,4$. The visit generating function $H(z)=E[z^{16Y}]$ at the presets is the equal average over the two displacements. Each omitted distance contributes one. Each admitted distance contributes
$$
(1-t_d)z^{-16c}+t_d\sum_{i,L}p_i t_L z^{16y}
\frac{1+a_i z^{-16QJ}+(1-a_i)z^{16QJ}}2 .
$$
A common tick shift leaves the relative order prices, cash increments, customer probabilities and fees invariant. Once flat and reconciled, the opening ignores expired credit and previous prints. Hence the calendar visit gains are independent and the log transform rate is $\log H(\exp(\theta U/16))/A$. This does not reset the price or equity. Within a visit the position is bounded by two lots and there is one news move of size at most $J$. The three messages and four executed lots at bounded relative prices give a uniform cash excursion bound. Monitoring inside a visit changes a drawdown by at most twice that bound, preserving the exponent.

For real charges away from the grid, expand conditional powers directly. For $b=1,\ldots,4$ the contribution on a hit is
$$
E[Y^b\mid d,i,L,I=1]=y^b+\sum_{j'=1}^b {b\choose j'}y^{b-j'}(QJ)^{j'}
\begin{cases}
1/2-a_i & j'\ \text{odd},\\
1/2 & j'\ \text{even}.
\end{cases}
$$
Weight by the same probabilities, including misses, to get $M_b$. Use $m=M_1$, $V=M_2-m^2$ and the [central cumulants](#pricing-a-displaced-book-after-a-sweep) scaled by $U^b/A$. For $n=2$ the base results are

| Role | $m$ | $M_2$ | $F$ |
|---|---|---|---|
| Maker | $(427r-4)/64$ | $(8+147567r)/2048$ | $r$ |
| Taker | $29/16$ | $16051/1024$ | $1/2$ |
| Mixed | $(57+63r)/32$ | $(16053+17009r)/1024$ | $(1+r)/2$ |

For positive means, compare $m_i^2 M_{2,j}-m_j^2 M_{2,i}$, since the common product of squared means cancels. With positive constants divided out, mixed against taker gives $63706419r^2+58060006r-1852593$. Maker against taker gives $2926562779r^2-1047660992r+202992$, maker against mixed gives $1929847115r^3+749108801r^2-1013570182r+204864$. The first increases through zero on $(.03086,.03087)$. The last two first decrease then increase on $[0,1]$ by their derivatives. Both are negative at $4/427$, where maker first reaches zero mean, and turn positive in $(.35778,.35780)$ and $(.55603,.55604)$ respectively. This excludes spurious roots from squaring a negative mean. The middle crossing leaves mixed ahead of both.


#### Holding time and exposure to the mark

Given an opening, the early reduction is zero, one or two lots with probabilities $(7,7,2)/16$ on a post and $(1,2,1)/4$ on an IOC. For example, zero on a post requires either no credit for a whole lot or no reach, of probability $1/4+(3/4)(1/4)$. Measure time in slots. An immediate execution arrives at .5, 2.5 or 4.5 and a passive one at 1, 3 or 5. Count two lots from entry to the first possible release and $Q$ for the next two slots. This partition also accounts for the full duration when the first release is skipped. Divide by six and average over entry type. In maker, taker, mixed order the pairs of absolute calendar masses at one and two lots are
$$
(O_1,O_2)=(7r/48,23r/48),\quad(1/12,5/24),\quad((1+r)/12,5/24+r/6).
$$
For instance mixed has two slots initially on an immediate acquisition and only $3/2$ on a passive acquisition. Each nonzero mass splits equally by sign. The flat remainder includes all misses. The singleton renewal has zero relaxation time. This explains how an account can have no memory across visits while carrying material exposure between calls.

Let $Z=eX$ be the change in tick coordinates and $B=E[IQX]$ the signed inventory contribution, taking $Q=0$ on a miss. Reflection gives $E[Z]=E[YZ]=E[Z^3]=0$. The occurrence of a shock is independent of all earlier cash and sizes. Its sign is not. Since $X^3=J^2 X$, for shock probability $p=1/2$,
$$
\mathrm{Cov}(Y,Z^2)=J^2(1-p)B,\qquad \mathrm{Var}(Z^2)=J^4p(1-p).
$$
The regression slope is zero. Twice the quadratic coefficient is $4Bz_0/(J^2\,\mathrm{tick})$. Conditioning the residual on volume gives $E[Q\mid I=1,i]=(2,5/4,3/4)_i$ on passive disposal and $(2,1,0)_i$ otherwise. Thus
$$
B=FJ\sum_i p_i E[Q\mid I=1,i](1/2-a_i).
$$
At the presets $B/J$ equals $7r/128,5/64,5(1+r)/64$ respectively. The dealer can carry more inventory into favorable events even though the unconditional signed return of a block held without reduction is negative. For $k$ visits the covariance adds $k$ times. In the variance of the squared sum each distinct pair contributes $4(E[Z^2])^2$, so divide the single-visit curvature by $1+2(k-1)p/(1-p)=2k-1$. At $J=0$ the slope and curvature are unidentified.

#### Changes in volume, size, fees and time

When the opening clip falls to one, the formula for $Q$ takes $n=1$ but the message cost of a missed order is unchanged. The three resulting means are $(883r-16)/256,59/64,(57+65r)/64$. All are below the two-lot means on the three presets. In Small opening flow the maker's first lot alone loses money. The inactive zero, one-lot value, two-lot value and plateau for larger requests exhaust the legal alternatives. The size elasticity therefore has distinct backward and forward differences at two.

Holding the adverse probabilities fixed, scale the jump RMS by changing $J$. The mean is $m-B$ at zero and has slope $B/J$ by interpolation between integer marks. At the three presets even the zero-shock intercept is positive. Instead change $a$ at fixed $J$ to obtain $D=-\partial_a m=FJ\sum_i p_i E[Q\mid I=1,i](1-i/2)$, positive for every active case. Hence $a_*=a+m/D$ and $m=D(a_*-a)$. Values beyond one are outside this family. In both experiments the dated customer quantities stay fixed. Dilating all physical times together preserves visit wealth and multiplies the edge rate by the relative visit intensity. Stop this intervention before a latency falls below one millisecond.

For a surcharge $b=(s-1)f_T$ on both fees, $s\ge0$, opening a passive ticket requires $d-2\ge f_M+b-1/2$. Taking requires $d-2\ge f_T+b+1/2$. The first passive distance drops strictly after $3/8$ and the second after $11/8$. Only $d=3$ can cross, through $1/4$ inclusive. At larger charges mixed posts when eligible. The release concession tracks the current taker fee, keeping immediate exits exactly executable and passive exits at the touch. Every acquisition pays for four executed lots, so an unchanged admission and role cell has slope $-4F$. For each interval $(b_l,b_h]$ the profile reports the open left limit and the attained right value. Compute an interior zero as $b_h+m(b_h)/(4F)$ when it lies inside. In Small opening flow, mixed loses just above $1/4$, returns to profit just above $3/8$ when the worse passive opportunity disappears, and loses again above $31/64$. A single monotone search misses two of those transitions.

For a separate timer experiment keep all physical dates fixed. Take the first timer at or after the slot-0 delivery, reserve the two callbacks at that same lag and admit at most one visit per opening. Equal delays of $h/4$ leave $h/2=A/12$ of slack. For $\Delta/A=u/v$ in lowest terms, align the first timer to the first delivery. Lags over $u$ consecutive visits in units of $A/v$ are $(-jv)\bmod u$, a permutation of $0,\ldots,u-1$. Count the residues through $v/12$ inclusively. This gives $\min(u,1+\lfloor v/12\rfloor)/u$. Both rational limits at $A$ are $1/12$, while alignment at equality admits every visit. With effect delay $d_e$ alone changed, substitute $v(3h/4-d_e)/A$ for $v/12$ and admit none above $3h/4$. Within the deadline a lag can change residence but cannot displace another order or change cash in this service. The visit law and the timer ceiling are separate assumptions.


#### What a disposal rule can learn from turnover

Compare one visit on the same account, at $C=40U$, by the lower partial moment $\mathcal L=E[(17-Y)^+]$. This is a high service target, so an extra gain above it cannot pay for a miss elsewhere. It lies below the maximum but above every outcome with at most one residual lot. Include positions marked at the end even when a rival never disposes of them. The following bound gives competitors both roles at every appointment, a new opening after a miss, reversals within the cap, and a fresh decision at the final book even with zero inventory. Impose neither a participation limit nor a terminal flattening cost on them.

Orient quantities by $e$. Allow a rival to use the opening, execution history, age, the full renewed book and any signed volume aggregate over the paired timestamp. The two matched directions at 1½ cancel. The renewed outside quotes in the first two windows depend on neither gross paired volume nor news. In the first comparison no other input to the early decision separates $V_o$ classes. This holds for a signed lot sum completed at the pair boundary, an inventory schedule based on remaining time and executable prices, or a capacity decision based on the next customer size and current exposure. It would fail for a participant that kept print counts, price paths through the pair or gross turnover in its policy. Late decisions may use all earlier evidence.

Here is the finite minimization. Write $q$ for oriented lots just before an appointment. Try no order, any immediate signed size $b=\pm1,\pm2$ with $|q+b|\le2$, and an eligible passive order of either feasible size. Only positive passive orders can fill on entry, only negative ones at disposal. At the second price a fresh order sits behind four lots across the two prices, so it cannot improve on abstention. There is no tick inside. An IOC consumes only the first level. For each submitted action use signed fill $f=b$ if immediate and $f=\operatorname{sgn}(b)\min(|b|,(L-2)^+)$ if passive on the reached side, substituting opening size for $L$ initially. The gain relative to the local midpoint is $g=|f|g_j-c$ for a submitted order and zero otherwise. Add $fd$ on entry. This menu includes every effective instruction and the positive placement cost excludes any benefit from posting on the wrong side.

After news it is best for any nonincreasing loss to post $-\min(2,2+q)$, doing nothing at $-2$. For $q=-2,\ldots,2$ the certain extra gains are
$$
D(q)=(0,5,11,11,11)/16.
$$
Before news, given entry gain $z$, minimize
$$
\sum_{L,X} P(L)P(X)\,[17-z-g-(q+f)X-D(q+f)]^+
$$
over the early menu. Here $P(X=0,-5,5)=(1/2,9/32,7/32)$ in the blind calculation. To see which actions win, first drop the positive part and maximize continuation mean. For each $q$ the winning action is again $-\min(2,2+q)$ passive when nonzero. The values of $E[g+D(q+f)]$ are $(0,19,42,58,70)/64$ and those of $E[q+f]$ are $(-8,-7,-5,-1,3)/4$. Substitution of $E[X]=-5/16$ gives $(40,54,67,63,55)/64$. The runner-up gaps in the same order are $(52,14,12,10,22)/64$ by the menu. On reachable histories the winner can breach the target only for $d=3$, two passive entry fills, no early reach and favorable news. Its conditional overshoot is $(1/4)(7/32)(5/16)$, smaller than every gap. Thus truncation leaves the same decision optimal.

At the opening, insert these five values after each possible fill and subtract that overshoot conditional on a two-lot passive fill at $d=3$. For example, a positive passive size $b$ gives the mean
$$
-c+(1-r)67/64+r\{b(d+3/8)+V_b\},
\qquad (V_1,V_2)=(63,55)/64 .
$$
An IOC of signed size $b$ gives $-c+bd-3|b|/4+V_b$, with $V_b$ from the full five-value list. Abstaining gives $67/64$. After truncation a two-lot post wins by at least 1.90 tick-lots at both $r=.95$ and $1$ for both distances. All action differences are affine between these endpoints. Averaging over $d$, this best blind rival earns $(356r+63)/64$ with overshoot $70r/8192$. The turnover rule earns $(427r-4)/64$. Its overshoot requires $d=3$ and two residual lots. For $V_o=2$ the early ticket is avoided and the excess is $3/8$ on favorable news. For $V_o=4$ a reach miss leaves $5/16$ excess on favorable news. The two contributions are $168r/8192$ and $35r/8192$. Since $\mathcal L=17-E[Y]+E[(Y-17)^+]$, the risk advantage is
$$
\mathcal L_{\rm blind}-\mathcal L_{\rm turnover}=(8955r-8576)/8192.
$$
It changes sign at $8576/8955$. At $r=.95$ the rival wins. At $63/64$ the two risks are 10.54845047 and 10.51926613. The matcher reproduced 7,392 controlled paths grouped in 308 conditional action rows.

A check on the information restriction gives the rival one binary classification of $V_o$ after acquisition. Flip its answer independently with probability $\epsilon\in[0,1/2]$. For each history and early action compute the loss in the sum above separately under the three conditional $X$ laws. Split its weighted contributions into two sums $u,v$ by class. Minimize $(1-\epsilon)u+\epsilon v$ over actions for the first report and $\epsilon u+(1-\epsilon)v$ separately for the other, then add. Check each of the three singleton splits and a constant. Relabeling covers complements. Randomized encodings cannot improve the minimum because for fixed actions the cost is linear in encoding probabilities.

At $r=63/64$ the best split isolates $V_o=2$ near the tie. With a two-lot entry offer, skip the early post on a low report and offer two on the other. Taking the lower envelope of the affine costs on $[1/6,1083/4288]$ gives
$$
\mathcal L_{\rm bit}=5283957/524288+(3609/2048)\epsilon .
$$
This segment can be checked at its two ends against each fixed action pair and split. Each alternative is affine so it stays above that line throughout. An experiment with less noise can always add independent errors to reproduce one with more noise. Thus the crossing at $301/1203$ is unique. At zero noise the best rival has risk 10.06980324. The turnover mandate is then too restrictive to dominate.

#### Numerical evidence on the turnover service

All 1,728 supported paths across the nine active cases reproduced eight cash channels, holdings and price changes by direct summation. On nine continuous accounts the 192 outcomes were replayed per account at lags 0, 5 and 10 seconds. All 5,184 visits matched at every channel, order and residence time while carrying the actual price, old fill history and cash. Another 1,566 visits included 1,306 starts below zero equity using the stated operating credit. Only the unspent participation balance expires after the final account reconciliation. A stopping wallet requires a different return law.

Against rational moments the largest relative rate discrepancy for orders one through four was below $4.51\cdot10^{-13}$. Independent 128-node coefficient integrals on radii .015 and .022 reproduced the four rational cumulants within $10^{-65}$ relatively at 82 digits. High-precision root solves and bisection gave relative differences from the shared calculator below $1.08\cdot10^{-12}$ for the loss rate and $4\cdot10^{-13}$ for the adjustment exponent. The minimizing tilt itself differed by up to $6.63\cdot10^{-7}$ relatively.

For $k=720,21600$ visits the integer total from $H^k$ divided by 640 gives ROI. The [integer recurrence and independent inversions](#independent-checks-of-recovery-risk) checked 1,692,727 daily coefficients over seven different laws. The two contour periods per calculation ranged from 17,501 to 1,097,365. At the five quantiles the smallest distance to either cumulative rank boundary exceeded $1.47\cdot10^{-8}$. All 90 quantiles agreed. Against independent inversion the largest absolute error in log strict loss was below $3.09\cdot10^{-11}$, and signed ES05 differed by less than $3.17\cdot10^{-10}$ relatively. On Small opening flow the maker's daily mass at zero is .00046816, excluded from the .14253827 strict loss. Eight monthly losses are positive below ordinary floating point range. Keep the log values. The four standardized and unstandardized ROI summaries agreed within $5.85\cdot10^{-11}$ relatively.

### Reserving a whole order

Consider the [announced service](environment.md#an-announced-whole-order-between-two-ordinary-trades). It poses two different size questions. A dealer can limit its own posted amount [C10 pp. 244–245]. Here a **customer** also requires five immediately available lots [D:Orderly, Order Types]. Three older lots and one new lot fail. At the same price, three older lots and two new lots succeed. The dealer supplies and earns on two, never five. This discontinuity matters even if no mark depends on posted size. The following calculation is for the unit presets and their specified interventions.

#### The price of the second free lot

Use tick-lots $U=z_0\Delta_{\rm tick}$ for cash and ticks for prices. Write $j$ for the opening role, $k$ for disposal, $g_M=1/2-f_M$, $g_T=-1/2-f_T$ and $c$ for the cost of a placement. Require $0\le f_M\le f_T$. A passive disposal clipped to the same-side touch is feasible because the limit permits $1/2+f_T$ of gross concession. Behind three it executes against six. An immediate disposal executes against three at the contra touch. Hence both routes can close any feasible stock. A nonempty disposal costs exactly one message even if both acquisitions filled. Use the signed forecast $x$ for the expected news increment per lot in the entry direction. At the illustrative presets $x=J(1/2-a)=-5/32$. The forecast stays fixed for the risk interventions below. [T §2.5] [T §15.4] [C10 pp. 234–235]

The policy fixes early and later fee-inclusive concessions at $7/8$ and $3$. For a non-maker the early order crosses precisely at $d+g_T\ge7/8$. When posting is legal, the passive price can reach the early touch if $d+g_M\ge7/8$. The spread leaves no inside tick. Set $w=1$ on an IOC and $w=r$ on a post. For either opening role at most two lots are sought. The later order never crosses. Its post joins the three older lots exactly when $f_M\le1/2$, as the unrounded passive distance is $3+f_M$ at a half-integral mark. A deeper order would be outside the customer's limit. Let
$$
G=d+g_j+g_k+x,\qquad D=3+g_M+g_k+x.
$$
These are expected gains on one filled lot including disposal, before message charges. Work on the menu of the two fixed price bands and compulsory same-mode disposal of all acquired lots. There is no claim that the bands optimize price.

Suppose at least two lots can still be taken in. From flat the late opportunity is worth $F=[p(2D-c)-c]^+$. With one early lot already acquired the incremental value is $B=[2pD-c]^+$, since resale already needs a ticket. With two early lots the premium is unreachable. Set $F=B=0$ for taker, an intake clip below two, or a late post outside the price limit. Withhold a zero-gain order. The early actions and their net values are
$$
V_0=F,\quad V_1=F-c+w(G-c+B-F),\quad V_2=F-c+w(2G-c-F).
$$
Indeed a miss pays $c$ and still leaves the flat opportunity. A hit pays $c$ now and $c$ at disposal and gives $nG$ plus the appropriate incremental continuation. Remove unavailable actions, including those above the clip. Choose the smallest maximizing size. The last early lot is refused whenever $w>0$, $B\ge G$ and $V_1>F$. Its opportunity cost is a change in **whether anything executes later**. Prices, the three-lot physical cap and the disposal costs can all stay fixed. [T §16.1] [G8 pp. 147–150]

At the three preset pairs of probabilities the low/high early sizes are $(2,1),(2,2),(2,2)$ for maker in increasing $d$, always $(2,2)$ for taker and always $(2,1)$ for mixed. Maker and mixed quote later whenever they have room. As a check, at $d=2$ maker has $G=83/32$ and $D=115/32$. The one-versus-two boundary in $p$ is $(G+c)/(2D)=17/46$. A less frequent early hit also makes the opening ticket less attractive than skipping.

#### Wealth and exposure at the three appointments

For each equally likely class $p$ use its chosen $n$. Set $y=n$ with probability $w$, zero otherwise. If $n=0$ take $y=0$ surely. Let $I$ be the late send indicator, one precisely for a positive available $F$ at $y=0$ or $B$ at $y=1$. Conditional on these choices take $z=2$ with probability $Ip$, zero otherwise. Set
$$
Q=y+z,\quad L=E[Q],\quad N=1_{\{n>0\}}+I+1_{\{Q>0\}},\quad
Y_0=y(d+g_j)+z(3+g_M)+Qg_k-cN,\qquad Y=Y_0+QX.
$$
This gives the marked gain in $U$. The spread includes passive half-spread or its negative on the immediate leg, with $7/2$ on a late fill. Thus the three spread totals before fees are $y+4z,-y,3z-y$ for maker, taker, mixed. Basis contributes only $dy$. Every acquired share participates in the subsequent news. The customer cannot create gain on the three shares supplied by competitors. [T §20.1] [T §20.3]

The two-step sum over $y,z$ gives, for any $b=1,\ldots,4$,
$$
E[Y^b]=E\left[Y_0^b+\sum_{i=1}^b{b\choose i}Y_0^{b-i}(QJ)^i
\frac{1-a+(-1)^i a}{2}\right].
$$
Use $m=E[Y]$, $V=E[Y^2]-m^2$, and the central third and fourth moments with $3V^2$ removed from the fourth. A separate check maximizes the expected gain over the entire contingent menu of triples (early quantity, late offer if missed, late offer if one filled), averaging the true cash under the chosen triple only after maximizing under the forecast. This keeps forecast errors separate from execution.

The mutually independent visit draws and the flat, fully reported close give the same conditional transform at any reached renewal. The next index and cash need not equal their starting values. Translating all marks and orders by whole ticks leaves these gains unchanged. At the presets let
$$
H(s)=E\left[s^{16Y_0}\frac{1+a s^{-16QJ}+(1-a)s^{16QJ}}{2}\right].
$$
The tilted transition is the scalar $H(\exp(\theta U/16))$. Divide its log by $A$. Each visit has at most three orders, six filled lots and a single bounded mark change. A within-visit extremum therefore differs from the preceding renewal wealth by a bounded amount, so peak-to-trough monitoring inside the visit changes the maximum drawdown by at most twice that amount. Use the [standard loss and drawdown calculations](#edge-risk-and-tails) on the renewal law. Variance is positive, both signs of gain occur, and the first four cumulants are nonzero at every active preset. These strict inequalities persist on the local cells. In particular $m>0$ there. As $m$ decreases to zero at positive limiting variance the minimizing tilt in tick-lot units is $-m/V+O(m^2)$ and the second zero is $-2m/V+O(m^2)$ by expansion of the log transform. This proves the two small-edge orders.

For $l$ complete visits the coefficient at integer $b$ of $H^l$ assigns mass to $bU/(16C)$. Add only $b<0$ for a loss. Include the precise fraction of the lower 5% boundary atom required to reach .05 before dividing the truncated sum by .05. Additivity gives the first four cumulants, hence the powers of $l$ in the tables. At a fixed rank the centered quantile divided by the standard deviation converges to the normal quantile by the independent bounded increment limit used in this standard. That quantile vanishes at the median. Convergence for the standardized lower-tail integral follows by truncation because the standardized second moments equal one. The actual finite values use lattice inversion.

For the inventory calculation let $b=p_H$, $i=1_{\{d=2\}}$ and $t_0=(1-r)(b+1/16)/2$. At nominal delays hold $ey$ from slot 1 on a post, $1/2$ on an IOC, through slot 3. Hold $eQ$ from slot 3 through slot 5 for maker, $9/2$ for the others. Weight these durations by the class and fill probabilities and divide by six. This gives absolute calendar masses at one, two and three lots
$$
O_M=(ir(2-b)/6,\ ((2-i)r+t_0)/3,\ irb/6),\quad
O_T=(0,2/3,0),\quad O_X=(1/3-b/8,1/3,b/8).
$$
The residual probability is flat, with equal signs for each nonzero size. A three-lot limit requires full capital even when the largest realized position is two. For example, maker at $d=3$ holds two early lots for four slots on a hit, or two late lots for two slots after a miss and arrival. The only persistent renewal state is flat, with zero relaxation time. There is no positive second regression horizon.

Let $Z=eX$ be the mark increment in ticks. Reflection gives $\operatorname{Cov}(Y,Z)=0$. Since $Z^2=J^2$ with probability half and zero otherwise, $\operatorname{Var}(Z^2)=J^4/4$. Independence of $X$ from the acquisitions gives
$$
\operatorname{Cov}(Y,Z^2)=L(E[X^3]-E[X]E[X^2])=L(1-2a)J^3/4.
$$
Double the quadratic coefficient for curvature and restore units. Over $l$ visits covariance is $l$ times the last display. The squared sum has variance $lJ^4/4+4{l\choose2}(J^2/2)^2=l(2l-1)J^4/4$. Hence divide the one-visit curvature by $2l-1$. No forecast of the news sign enters the public class.

#### Order size, mark risk and eligibility

Let the acquisition clip grow in whole lots from one. At one, remove $V_2$, set $F=B=0$, and maximize between $0$ and $-c+w(G-c)$. At two the old choices are still available. On all nine active rows at least one class has a strict improvement, by the comparisons above. A third lot cannot improve either admission. The early mandate stops at two even on an IOC. At the urgent price the two eligible lots suffice and nothing beyond them can fill. Disposal follows the actual amount, the cap remains three. This gives $E_z^-=2(m-m_1)/m$ and zero right increment.

For the signed adverse incidence $a$ and jump amplitude $J$, write $m=m_0+JL(1/2-a)$. The orders do not change with these physical shocks because the forecast $x$ is fixed, all sizes precede the shock, and disposal uses a translated limit. Thus $a_*=a+m/(JL)$ and $J_*=J+m/[L(a-1/2)]$ for $a>1/2$. A formal root beyond $a=1$ is unreachable. Interpolate linearly between integer amplitudes for the volatility derivative, with RMS $J/\sqrt2$. Diffusion is zero throughout. For pure taker the mean at $d=2$ is $7/8+2J(1/2-a)$, exactly zero at $J=14$ for $a=17/32$. The first integer above the root loses money. A correctly re-estimated forecast would change the menu. In the flow experiment keep the six appointments and both delays in fixed proportions, moving the visit rate $1/A$ while keeping the order probabilities fixed. Gains per visit are unchanged and edge is linear until shutdown. Use representable quarter-slot dates with $h/4\ge1$ ms.

For a common fee surcharge $\xi$ in ticks per share, evaluate the price tests again. Within a fixed action cell exactly $2Q$ shares in lot units pay it, giving mean slope $-2L$. On $0\le\xi\le3/8$ the later offer remains admissible for maker and mixed and $F,B$ stay positive for both classes. The comparison $V_2-V_1=w(G-B)$ and the two differences against $F$ are affine in $\xi$. The opening sizes remain as above except in mixed mode at $d=2$. There $w=1$, $G=11/32-2\xi$, $D=79/32-2\xi$. The low class switches from two to one at $G=B$ and from one to zero at $G=(2-p)c$. The high class switches from one to zero at the same latter equation with $p=15/16$. In order, the three changes occur at $25/448,57/512,71/512$. The resulting low/high sizes are $(2,1),(1,1),(0,1),(0,0)$. The corresponding visit means are
$$
1369/512-39\xi/8,\quad 21/8-4\xi,\quad
1287/512-3\xi,\quad 19/8-2\xi .
$$
At an equality use the smaller quantity.

Above $3/8$ the late price no longer qualifies. Without that customer, two dominates one when entering, and $w(2G-c)>c$ is necessary and sufficient. Maker then stops at $\xi=d/2+(18-1/r)/64$. On an immediate opening and immediate disposal the zero occurs at $\xi=d/2-55/64$, before the crossing boundary $d-13/8$. This applies to pure taker even below $3/8$. For mixed switching to a post, the zero on that branch is $d/2-(18+1/r)/64$. For $d=3,4$ it lies below the crossing boundary, precluding reactivation. For $d=2$ a post becomes possible immediately above $3/8$, when the late premium disappears. The new mean is $1417/512-63\xi/16$. The tables give both sides of the discontinuity. All formulas use the actual paid fee on each leg.

Finally freeze the physical schedule. Align the first timer with the first delivered book and reserve both later callbacks at the same lag when admitting a visit. The [timer residue count](#changes-in-volume-size-fees-and-time) applies because the joint slack is again $A/12$. A missed opening skips the entire visit. Timely lags can move immediate holding dates but never affect execution prices or who receives news. For a rational timer $\Delta/A=u/v$ reduced, the profitable fraction at positive base edge is $\min(u,1+\lfloor v/12\rfloor)/u$. For $\Delta\ge A$ it lies between $A/(12\Delta)$ and $A/\Delta$, giving the latency order up to the 300 s mandate. Vary effect delay alone by replacing the slack by $3h/4-d_e$ and suppressing the service when negative.


#### Preserving two lots for an urgent sale

Under the Frequent early sweeps terms, vary the probability $r$ of the five-lot opening and the equiprobable arrival chances $p=u,1-u$, initially $1/16\le u\le 1/2$ and $0\le r\le1$. Keep three lots of capacity either way and the same funded capital. Minimize the one-visit lower partial moment $E[(23-Y)^+]$ with $Y$ in tick-lots. Rewards above the target cannot pay for another visit's shortfall. Orient the initial dealer side as a buy, by reflection. Give competitors both roles, one ticket per window, every signed size up to three respecting the cap, fresh entries after misses, reversals and full terminal marking. Only their opening action is independent of the announced class. They can use the class after entry. This tests the early sizing decision. A dealer using the class immediately could copy E20.

Charge one sixteenth of a tick-lot per ticket and two or four sixteenths per executed lot for posting or taking respectively. Apply the same protected price and expiry rules throughout. [T §2.2] [T §2.5] [T §4.2]

**Continuation.** At the last one-tick book the six-lot customer reaches all three new offers. For oriented holdings $q=-3,\ldots,3$ the optimal extra cash in sixteenths is $D(q)=(0,5,11,17,17,17,17)$. Sell $\min(3,3+q)$ passively when positive, even from flat. No IOC improves this. Let $y$ be the opening gain in sixteenths. An opening IOC of signed size $b$ gives $(q,y)=(b,32b-12|b|-1)$. At the bid a five-lot ordinary sale leaves $q=\min(n,2)$ for a bid of $n$, otherwise zero, with $y=38q-1$. A deeper or wrong-side passive order never fills. Abstention gives $(0,0)$.

For a middle-window fill $f$ in lots and gain $g$ in sixteenths take the expectation over the mark shock $X=0,-5,5$ with probabilities $(32,17,15)/64$,
$$
L(f,g)=E\big[(368-y-g-16(q+f)X-D(q+f))^+\big]/16.
$$
Write $B=L(0,0)$. With no middle trade even the largest immediate opening followed by favorable news gives $(59+240+17)/16<23$. Crossing in this window costs $60|f|+1$ in sixteenths. Changes in expected exposure and terminal value can recover at most $(5/2+6)|f|$, so even the untruncated loss is worse than $B$.

At the seven-tick spread only three older lots qualify inside the protection price. One extra bid lot cannot complete the five-lot order. With at least two, joining at the bid fills two on arrival. Improving by one tick with three fills all three ahead of the old queue. For each fill size less favorable prices cannot help. Thus compare only $(f,g)=(2,107),(3,113)$ when feasible. A miss pays one sixteenth. The loss on each post is $B+1/16-pA/1024$ with $A=1024[B+1/16-L(f,g)]$. The table gives both arrival comparisons and the optimum averaged over the class. [T §2.2] [T §2.5] [T §4.2]

| $(q,y)$ | $32B$ | $A_2$ | $A_3$ | $2048$ times average loss |
|---|---:|---:|---:|---:|
| $(-3,-133)$ | 987 | 7296 | 7904 | 55392 |
| $(-2,-89)$ | 894 | 7360 | 7584 | 49760 |
| $(-1,-45)$ | 799 | 6976 | 7200 | 44064 |
| $(0,-1)$ | 704 | 6592 | 6801 | 38383 |
| $(0,0)$ | 702 | 6592 | 6786 | 38270 |
| $(1,19)$ | 669 | 6367 | — | 36577 |
| $(1,37)$ | 633 | 6097 | — | 34543 |
| $(2,39)$ | 634 | — | — | 40576 |
| $(2,75)$ | 562 | — | — | 35968 |
| $(3,59)$ | 599 | — | — | 38336 |

For example, after a missed early ticket the inside fill of three earns $129/16+3X$ including the last sale. It exceeds 23 by $1/16$ on favorable news, reducing its $A_3$ by 15 to 6801. At both $p=1/16,15/16$ the larger available $A$ satisfies $pA>64$, so the indicated post beats skipping throughout. Without either post, abstain. The best early immediate order is one lot. The best early passive order bids for one lot, splitting between the fourth and seventh rows. Randomization averages these costs. Hence the minimum loss with class-independent entry is
$$
\mathcal L_{\rm blind} = \min(36577,38383-3840r)/2048.
$$
The two alternatives tie at $r=301/640$.

**Maker.** One early lot earns $83/32$ in expectation after resale and expected news, before ticket charges. Each urgent lot earns $115/32$. The value from flat at the second window is $H=(114p-1)/16$. Relative to skipping the opening, expected gains from one and two early lots are $(r(81+2p)-2)/32$ and $(r(83-114p)-1)/16$. Choose two if $p<17/46$ and $r(83-114p)>1$. Choose one if $p\ge17/46$ and $r(81+2p)>2$. Otherwise skip. Equality takes the smaller size.

For $r\le2/81$, expected gain is at most $7/2+83r/16$ even allowing the opening lots in addition to the entire expected continuation. Subtracting this from 23 gives a loss above the immediate rival's. Above that range both classes submit. For $u\ge17/46$ both bid for one lot, which a rival can copy. Otherwise bid for two on low, one on high.

On an opening miss the loss is $23+1/16-H$. Two filled early lots give loss $287/16$. After one early fill the terminal cash is $41/16+X$ absent the urgent sale and $161/16+3X$ on arrival. The latter exceeds the target by $33/16$ on favorable news, giving conditional loss $659/32-6865p/1024$ after averaging over arrival and news. Thus for the two/one rule
$$
\mathcal L_M=[40064-(7473-6865u)r]/2048.
$$
It beats the early passive bound exactly when $(3633-6865u)r>1681$. This implies $u<17/46$ and $r>26896/51263>301/640$. Hence the passive bound is attained and this inequality is necessary and sufficient over the stated rectangle. At $u=1/16$ the tie occurs at $26896/51263$. At $r=1/2$ the rival wins by $2529/65536$. At $r=63/64$, maker loss is 16.17681837 against 16.89599609. At that same $r$, $u=1/3$ reverses the ranking. This is one service with the actual final mark. A rival's terminal stock need not permit another independent visit.

**Verification.** Independent FIFO wallet enumeration covered 179,328 terminal histories for target 23. All 76 conditional minima agreed exactly. Exact rational evaluation checked the table at $p=0,1/16,1/2,15/16,1$ and each in-range post threshold. The opening, conditional and preference tests included 388 parameter pairs at and around switches. Replay of E20 maker through the shared matcher on 1,080 visits over 25 settings, including one-class and two-class skips, reproduced all losses exactly.

**Allowing a signal.** At $u=1/16$ give the rival a report of the class before the opening, flipped independently with probability $\epsilon\in[0,1/2]$. It still learns the class perfectly later. For an opening action, let $l,h$ be its losses at the low and high probabilities using the continuation table. Minimize $(1-\epsilon)l+\epsilon h$ and $\epsilon l+(1-\epsilon)h$ separately and average the minima. For $63/64\le r\le1$ the high report selects one early lot. The low report selects two until $\epsilon=31279/85358$, then one. To verify, insert the table rows with the class-specific loss $B+1/16-pA/1024$ at each feasible post. Each difference is affine in $r$ at fixed $\epsilon$ and affine in $\epsilon$ at fixed $r$. Checking both $r$ endpoints at zero, the switch and one half therefore suffices. The resulting loss is
$$
[614128-92719r+85358r\min(\epsilon,31279/85358)]/32768.
$$
At $r=63/64$ the perfectly informed competitor achieves 15.95635176 and wins. Equating this display to maker's loss gives the tie at $\epsilon=231176/2688777$. Giving a competitor E20's input while allowing any action changes the comparison.

#### Numerical checks for the announced order

On each active law, the two signs, two classes, two ordinary sizes, two arrival outcomes and three possible mark moves give 48 paths. All 432 settlements matched separately calculated prices, signs, eight cash components and residence times. An independent wallet check on continuing accounts covered every ordered pair of outcomes and lags 0, 5, 10 s in each of nine cases, $9\cdot144^2=186624$ transitions. Including initialization this required 186,651 visits. In 184,632 of them the opening mark differed from 99.5. Every visit closed flat. Another 11,232 paths used 26 nonintegral lags. The receipt tests withheld all 117 corrupted inputs. An additional 285,552 boundary decisions and 51,840 visits with shifted clocks checked that legal fractional delays still permit closing. The 18 fee cells were checked by endpoint comparisons, with both sides of nonrepresentable breakpoints bracketed on the grid of charges. Across 11,088 paid visits at 231 fee settings the largest error in expected gain was below $3.56\cdot10^{-15}U$.

An 88-digit independent calculation evaluated the first four derivatives of the visit log transform by 128-node coefficient integration on each of two radii, .015 and .022. Both sets agreed with the rational cumulants within $10^{-65}$ relatively. The calculator's rates differed from the rational results by less than $8.45\cdot10^{-15}$ relatively. Direct high-precision root solutions checked by 245 bisections agreed with the calculator within $3.38\cdot10^{-13}$ for the adjustment coefficient and $2.51\cdot10^{-13}$ for the loss exponent in relative terms. For the minimizing tilt the corresponding bound is $5.06\cdot10^{-7}$.

The [integer recurrence and independent inversions](#independent-checks-of-recovery-risk) used 2,213,289 daily coefficients and two precisions of 316 and 336 bits with different inversion periods. All 90 quantiles at 720 and 21,600 visits agreed. The least distance to a rank boundary exceeded $9.76\cdot10^{-9}$. Maximum discrepancies against the calculator were below $1.31\cdot10^{-11}$ in log strict loss, $1.29\cdot10^{-9}$ in relative signed ES and $2.33\cdot10^{-11}$ in relative finite cumulants. In Frequent early sweeps pure taker loses on .01521391 of days and breaks even on .00214566. Counting the latter as losses would be material. Eight monthly strict losses are positive below machine probability range, so use the reported log values. All these probabilities describe the operating account. A finite wallet that suspends service after losses needs a stopping state.
