# Market-making strategies for central limit order book DEXs

This catalogue compares quoting policies by the profit and loss they produce in specified market models. A profile describes the distribution under its stated assumptions. It does not forecast trading returns.

The source inventory links each thesis rule to its derivation. The research bibliography lists completed papers first, followed by the remaining title-and-abstract screens. [Thesis rule inventory](framework/design-space.md) · [Research bibliography](research/README.md)

## Phase log

The start and end columns are readings of the cumulative goal counter. Each minimum applies to credited work in that phase. Count overlapping research, writing and verification once. Exclude pauses and intervals when work stopped. Each exclusion total covers all interruptions and clock adjustments for that phase. At a recovery, use the last work evidence and the first resumed counter reading to exclude any abandoned interval still charged by the counter.

Phase 1 continued in a replacement goal after the original goal stopped at 11,521 active seconds. From the transfer onward, cumulative goal seconds equal 11,521 plus the replacement goal’s `get_goal.timeUsedSeconds`, which began at zero. The original phase 1 start remains cumulative second 518. Of the original goal’s 11,003 research-counter seconds, 10,815 count toward the research minimum. The transfer calculation below accounts for the difference.

| Phase | Activity | Minimum seconds | Start, local time | Start, goal seconds | End, local time | End, goal seconds | Gate |
|---|---|---:|---|---:|---|---:|---|
| 0 | Set-up and source reading | 0 | 2026-12-11 12:05:41 IST | 0 | 2026-12-11 12:14:32 IST | 518 | Passed. Read 22 thesis chapters, its README, notation and concordance, and all 84 chapter notes. Mapped all 148 closing rules to their derivations. Credited work 518 s. |
| 1 | arXiv research | 21,600 | 2026-12-11 12:14:32 IST | 518 | 2026-12-11 18:54:30 IST | 22,399 | Passed. The research gate verified 499 screens, 51 full reads and all 13 topics. The native difference was 21,881 s. Credited work 21,624 s. |
| 2 | Framework and catalogue plan | 10,800 | 2026-12-11 18:54:30 IST | 22,399 | 2026-12-11 21:56:06 IST | 33,300 | Passed. The native difference was 10,901 s. The calculator reproduced the seven-state targets and the closed-form worked profile, including fixed-start simulation. The design review covered 164 candidates and 50 planned signatures across 11 classes. Credited work 10,818 s. |
| 3 | Write and audit 20 easy strategies | 21,600 | 2026-12-11 21:56:06 IST | 33,300 | — | — | Open |

**Excluded native time in phase 1 is 257 s.** On December 11, the first arXiv query went out at 12:15:18.375 IST, within 577 seconds of the original zero reading. Use native 577 as the conservative start of research credit. The original turn ended at 15:16:00.260, and its counter before the first failed retry was 11,418. The last paper-tool result at 15:15:34.395 preceded that interruption by just under 26 seconds. Withhold all 26 seconds and all 103 native seconds charged to the subsequent failed retries. Original research credit is 11,418 − 26 − 577 = 10,815 seconds.

The replacement’s Barucci audit was underway at its native reading of 57 at 15:54:07.543 IST. The successful research gate returned at 18:54:18.870, less than 12 seconds before the boundary reading of 10,878. Withhold all 57 initial seconds and all 12 final seconds. Replacement credit is 10,878 − 57 − 12 = 10,809 seconds. The combined 21,624 seconds exclude the full transfer gap and fall within the documented working intervals.

**Excluded native time in phase 2 is 83 s.** The replacement counter reached 21,779 when the framework phase closed. The first venue-document collection program was saved at 18:55:47.379 IST. Count from 18:55:48 through the 21:56:06 boundary, when the framework ledger check was running. The 10,818-second working interval excludes 78 seconds at the research handoff and caps the 10,901-second native increment. No time from this interval carries into phase 3.

**Excluded native time in phase 3 is 4,217 s.** The following intervals reconcile the native goal counter through second 63,156 to work on the easy tier. Times are local to Kolkata.

| Native counter interval (s) | Credited (s) | Excluded (s) | Work evidence |
|---|---:|---:|---|
| 21,779–35,398 | 13,515 | 104 | E01 source renders began at 21:57:24 on December 11, after the framework audit. The last saved E01 claim check before the long pause was at 01:43:07 on December 12. Subtract the interruption from 22:32:48 to 22:33:16. The resulting 13,515 working seconds cap the 13,619 native seconds. |
| 35,398–35,398 | 0 | 0 | The counter had the same reading at pause and resume. |
| 35,398–35,623 | 225 | 0 | From resume to the last confirmed in-work reading before the next interruption. |
| 35,623–36,066 | 0 | 443 | The intermediate pause reading is unavailable. The entire increase between confirmed work intervals is excluded. |
| 36,066–36,763 | 697 | 0 | E01 verification resumed and reached native 36,763 at 15:04:26 on December 12. |
| 36,763–38,210 | 1,323 | 124 | The E01 verification and catalogue-render work produced a checked preview at 15:26:30. Allow 124 seconds for the handoff through the first recovered clock check at 15:28:34, leaving 1,323 credited seconds within the observed work window. |
| 38,210–40,269 | 2,059 | 0 | The E01 unit continued through the 15:40:38 checkpoint and was checking its Common headline at the 16:03:29 reading. Count that run once, including the concurrent editorial checks. |
| 40,269–40,739 | 0 | 470 | The E01 unit finished, its commit was pushed and E02 source work began before the first recovered clock reading. The intervening records do not establish how much native time fell inside each working interval. Withhold the entire increase. |
| 40,739–43,201 | 2,402 | 60 | The first dated reset-file inspection was at 16:11:05. During E02 work the native/local checkpoints were 41,058 at 16:15:59, 41,665 at 16:26:15, 41,853 at 16:29:22, 42,681 at 16:43:39 and 43,201 at 16:51:48. Cap each native increase by the corresponding local working interval, subtracting a second from each local interval for timestamp resolution. This credits 293 + 607 + 186 + 828 + 488 seconds. |
| 43,201–44,074 | 826 | 47 | The E02 intervention run was producing dated market comparisons at the 16:51:48 reading and finished all 333 jobs at 16:58:29. Count 399 s from 16:51:49 through 16:58:28. Two workers then ran full Common days. The recorded starts and finishes of their first four paths cover 16:58:44 through 17:05:51, adding 427 s once. The 17:06:05 recovery reading includes the gap between runs, endpoint uncertainty and excess native time; all are withheld. |
| 44,074–44,689 | 613 | 2 | The full-day Common paths already executing at the 17:06:05 recovery overlapped the E02 unit started at 17:08. That unit was still running at the 17:16:20 native checkpoint. Count 17:06:06 through 17:16:19 once. The worked frontiers and source checks ran inside that interval. |
| 44,689–45,646 | 955 | 2 | From the 17:16:20 checkpoint to 17:32:17, E02's independent Common day simulations ran across both readings. Count 17:16:21 through 17:32:16 once. |
| 45,646–46,685 | 1,039 | 0 | From 17:32:17 through 17:49:51, the recorded execution intervals of successive Common day simulations overlap. The last taker path (seed 620007) ran from 17:46:54 through 17:50:41. This covers the 46,623 recovery reading and the 46,685 checkpoint. The native increment is smaller than the 1,054 covered wall seconds. |
| 46,685–47,256 | 571 | 0 | From 17:49:51 to 18:00:02, the Toxic flow taker fourfold retry continued to seed 834319 at 17:55:43. Its hourly path receipts overlap the independent E02 unit started at 17:53:36. The covered duration exceeds the native increment. |
| 47,256–47,877 | 579 | 42 | The unit continued across the 18:00:02 and 18:09:43 readings. The interval includes the 48-path comparisons and the oracle-domain calculation. Count 18:00:03 through 18:09:42 once. |
| 47,877–48,995 | 1,105 | 13 | The 1,024-path Toxic flow taker check was executing at the 18:09:43 and 18:28:11 readings. The actual simulation intervals for seeds 874079–874267 cover 1,105.785 s within 18:09:44–18:28:10 after removing gaps between paths. Round down and count this work once. |
| 48,995–50,581 | 1,559 | 27 | The same simulation cohort covered the native readings 49,556 at 18:37:56, 50,081 at 18:46:22 and 50,581 at 18:54:45. Its path intervals covered 582.885, 503.943 and 501.000 seconds of the successive 585, 506 and 503 wall seconds, with parallel runs counted once and endpoints trimmed. Cap native increments of 561, 525 and 500 at wall duration, then withhold all uncovered wall time rounded up. The credited increments are 558, 503 and 498 seconds. |
| 50,581–50,954 | 164 | 209 | Between the 18:54:45 and 19:00:56 readings, the Toxic taker run finished at 18:57:30.953726. Ordering all 1,024 physical path receipts by their actual timestamps identifies seed 874556 as the last to finish. From 18:54:46 to its finish, the union of running intervals covers 164.926892 s. Credit the 164 whole seconds and withhold the rest of the native increase. |
| 50,954–51,862 | 697 | 211 | Between 19:00:56 and 19:16:04 the first new two-hour training path began at 19:04:25.006068. The recorded path intervals cover 697.993932 s through 19:16:03, counting the six workers once. Withhold the time before that run and the fractional remainder. |
| 51,862–52,437 | 570 | 5 | Between 19:16:04 and 19:25:36 the same training run covered all 570 seconds from 19:16:05 to 19:25:35. Other work on E02 occurred inside those intervals. Withhold two endpoint seconds and the three native seconds in excess of wall time. |
| 52,437–52,850 | 403 | 10 | Between 19:25:36 and the 19:32:21 recovery, the execution receipts for training seeds 9200648–9200857 cover every second from 19:25:37 to 19:32:20. Count overlapping paths once and withhold the remaining ten native seconds. |
| 52,850–53,933 | 1,077 | 6 | Training ended at 19:37:50 and independent validation began at 19:37:51. Between 19:32:21 and 19:40:33 the combined execution intervals cover 488.914908 seconds out of the 492-second native increase. Between 19:40:33 and 19:50:24 the validation paths cover 589 whole seconds after endpoint trimming, out of 591 native. The Common profile also ran during validation and earns no additional time. |
| 53,933–55,328 | 1,385 | 10 | Validation paths cover 834 whole seconds from the 19:50:24 reading to 20:04:20 (836 native seconds). From 20:04:20 to 20:13:39 they cover another 459.829 s, ending at 20:12:00.829. After the verdict, matched verification threads add a conservative 91.850 s of CPU execution. Round their combined 551.679 s down to 551 of the 559 native seconds. |
| 55,328–55,595 | 122 | 145 | From 20:13:39 through 20:18:00 the checker recorded 122.8008 s of numerical worker execution across 25 disjoint sampling intervals. The last verified interval ended at 20:15:44.941. Count whole seconds once and withhold the rest of the native increment through recovery. |
| 55,595–57,787 | 1,276 | 916 | The recovery counter was stamped at 20:54:38. Using 20:18:40 as the conservative starting time, 261 disjoint samples established 1,276.185899 s of numerical worker CPU between 20:29:21.707 and 20:51:09.365. Each sample credits at most one worker. No physical path receipt added time. Withhold the fractional remainder and all other native time in this interval. |
| 57,787–59,226 | 1,221 | 218 | From 20:54:38 to 21:18:37, 250 disjoint numerical worker samples established 1,221.035169 s of execution. The 24 independent E02 cases finished and the full profile reproduction began. Count one worker per interval and withhold the remainder. |
| 59,226–60,392 | 934 | 232 | From 21:18:37 to 21:38:03, 190 disjoint samples recorded 934.617671 s of numerical E02 worker execution. Its normal profile command reproduced the independently checked tables and the unit passed at 21:34:33. Credit whole verified seconds only. |
| 60,392–60,714 | 0 | 322 | From the E02 check cutoff at 21:38:03 to the recovered reading at 21:43:25, publication and recovery records do not measure the active portions. Withhold the entire increase. |
| 60,714–61,084 | 149 | 221 | At 21:47:16.751 the E03 worker saved the first FIFO frontier calculation. Work on the four-context comparison, quote policy and source checks continued through the 21:49:47 native reading. Credit 21:47:17 through 21:49:46. Withhold the earlier interval, including the log push. |
| 61,084–62,235 | 1,151 | 0 | From 21:49:47 to 22:09:05 work continued on the selection proofs, shared renewal model, public FIFO implementation, replay, profile derivation and strategy text. The live-policy and frontier checks, 1,296 two-round replays, public path checks and decimal-tick correction ran during this work. Count the smaller native increment once across all workers. |
| 62,235–62,597 | 0 | 362 | Across the context handoff the unit verified E03 and catalogue regeneration began. Withhold the full increment because the records do not measure all intervening work and interruption boundaries. |
| 62,597–62,763 | 166 | 0 | At the first recovered counter reading the ongoing catalogue calculation was already executing. The dated reset-file review at 22:15:09 and the 22:18:03 goal check bound continuous work verifying E03, correcting the joint portfolio entry point and checking the neighbour comparison. Count the smaller native increase once. |
| 62,763–63,156 | 377 | 16 | Continuous E03 work ran from the 22:18:03 checkpoint through the 22:24:22 check. It covered seven physical clock pairs, the two-lot sweep comparison, the revised preference bound and the final 27-case reproduction. Credit 22:18:04 through 22:24:21 once and withhold the native excess. |

At native 44,689 the cumulative counter was 56,210. Phase 3 had 21,660 credited seconds (44,689 − 21,779 − 1,250). Its 21,600-second minimum was met during E02 verification. The phase remains open until all 20 easy entries pass their tier audit.

At native 46,685 the cumulative counter was 58,206. Phase 3 had 23,654 credited seconds (46,685 − 21,779 − 1,252).

At native 47,877 the cumulative counter was 59,398. Phase 3 had 24,804 credited seconds (47,877 − 21,779 − 1,294).

At native 48,995 the cumulative counter was 60,516. Phase 3 had 25,909 credited seconds (48,995 − 21,779 − 1,307).

At native 50,581 the cumulative counter was 62,102. Phase 3 had 27,468 credited seconds (50,581 − 21,779 − 1,334).

At native 50,954 the cumulative counter was 62,475. Phase 3 had 27,632 credited seconds (50,954 − 21,779 − 1,543).

At native 52,437 the cumulative counter was 63,958. Phase 3 had 28,899 credited seconds (52,437 − 21,779 − 1,759).

At native 52,850 the cumulative counter was 64,371. Phase 3 had 29,302 credited seconds (52,850 − 21,779 − 1,769).

At native 53,933 the cumulative counter was 65,454. Phase 3 had 30,379 credited seconds (53,933 − 21,779 − 1,775).

At native 55,328 the cumulative counter was 66,849. Phase 3 had 31,764 credited seconds (55,328 − 21,779 − 1,785).

At native 55,595 the cumulative counter was 67,116. Phase 3 had 31,886 credited seconds (55,595 − 21,779 − 1,930).

At native 57,787 the cumulative counter was 69,308. Phase 3 had 33,162 credited seconds (57,787 − 21,779 − 2,846).

At native 59,226 the cumulative counter was 70,747. Phase 3 had 34,383 credited seconds (59,226 − 21,779 − 3,064).

At native 60,392 the cumulative counter was 71,913. Phase 3 had 35,317 credited seconds (60,392 − 21,779 − 3,296).

At native 62,235 the cumulative counter was 73,756. Phase 3 had 36,617 credited seconds (62,235 − 21,779 − 3,839).

At native 62,763 the cumulative counter was 74,284. Phase 3 had 36,783 credited seconds (62,763 − 21,779 − 4,201).

At native 63,156 the cumulative counter was 74,677. Phase 3 had 37,160 credited seconds (63,156 − 21,779 − 4,217).

For the E02 numerical checker, thread CPU time provides a lower bound when individual path timestamps are unavailable. Within each short sampling interval, use the largest verified execution-time increase of any one numerical thread. Match thread and process identities at both endpoints, subtract sampling time and timing uncertainty, and withhold gaps. Add only work beyond already covered path intervals. Supervisors, the monitor and blocked workers earn no credit.

## Revision log

| Local time | Change |
|---|---|
| 2026-12-11 12:05:41 IST | Began the source reading and rule inventory on repository commit `8cc7219`. |
| 2026-12-12 16:26 IST | Revised E02 before drafting. Under its original rule an adverse move could leave the dealer waiting indefinitely for its opening cost plus a margin. E02 now targets that margin until a fixed inventory age. It then works a reducing order in its permitted mode and carries the lot until execution. The late exit can lose money. |
