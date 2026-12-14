# Market-making strategies for central limit order book DEXs

This catalogue compares quoting policies by the profit and loss they produce in specified market models. A profile describes the distribution under its stated assumptions. It does not forecast trading returns.

Start with the [catalogue](catalogue.md#strategies). A **planned** row describes the intended mechanism. A **drafted** row has passed its individual checks. A **done** row has also passed the tier audit, including comparisons with the other strategies. The [Common table](catalogue.md#comparison-on-common) compares all three modes on one illustrative market. Check the strategy's eligibility and uncertainty before interpreting a ranking.

The source inventory links each thesis rule to its derivation. The research bibliography lists completed papers first, followed by the remaining title-and-abstract screens. [Thesis rule inventory](framework/design-space.md) · [Research bibliography](research/README.md)

## Phase log

The start and end columns are readings of the cumulative goal counter. Each minimum applies to credited work in that phase. Count overlapping research, writing and verification once. Exclude pauses and intervals when work stopped. Each exclusion total covers all interruptions and clock adjustments for that phase. At a recovery, use the last work evidence and the first resumed counter reading to exclude any abandoned interval still charged by the counter.

Phase 1 continued in a replacement goal after the original goal stopped at 11,521 active seconds. From the transfer onward, cumulative goal seconds equal 11,521 plus the replacement goal’s `get_goal.timeUsedSeconds`, which began at zero. The original phase 1 start remains cumulative second 518. Of the original goal’s 11,003 research-counter seconds, 10,815 count toward the research minimum. The transfer calculation below accounts for the difference.

| Phase | Activity | Minimum seconds | Start, local time | Start, goal seconds | End, local time | End, goal seconds | Gate |
|---|---|---:|---|---:|---|---:|---|
| 0 | Set-up and source reading | 0 | 2026-12-11 12:05:41 IST | 0 | 2026-12-11 12:14:32 IST | 518 | Passed. Read 22 thesis chapters, its README, notation and concordance, and all 84 chapter notes. Mapped all 148 closing rules to their derivations. Credited work 518 s. |
| 1 | arXiv research | 21,600 | 2026-12-11 12:14:32 IST | 518 | 2026-12-11 18:54:30 IST | 22,399 | Passed. The research gate verified 499 screens, 51 full reads and all 13 topics. The native difference was 21,881 s. Credited work 21,624 s. |
| 2 | Framework and catalogue plan | 10,800 | 2026-12-11 18:54:30 IST | 22,399 | 2026-12-11 21:56:06 IST | 33,300 | Passed. The native difference was 10,901 s. The calculator reproduced the seven-state targets and the closed-form worked profile, including fixed-start simulation. The design review covered 164 candidates and 50 planned signatures across 11 classes. Credited work 10,818 s. |
| 3 | Write and audit 20 easy strategies | 21,600 | 2026-12-11 21:56:06 IST | 33,300 | — | — | Open. The time minimum was met during E02 verification. All 20 strategies must pass the easy tier audit before medium starts. |

**Excluded native time in phase 1 is 257 s.** On December 11, the first arXiv query went out at 12:15:18.375 IST, within 577 seconds of the original zero reading. Use native 577 as the conservative start of research credit. The original turn ended at 15:16:00.260, and its counter before the first failed retry was 11,418. The last paper-tool result at 15:15:34.395 preceded that interruption by just under 26 seconds. Withhold all 26 seconds and all 103 native seconds charged to the subsequent failed retries. Original research credit is 11,418 − 26 − 577 = 10,815 seconds.

The replacement’s Barucci audit was underway at its native reading of 57 at 15:54:07.543 IST. The successful research gate returned at 18:54:18.870, less than 12 seconds before the boundary reading of 10,878. Withhold all 57 initial seconds and all 12 final seconds. Replacement credit is 10,878 − 57 − 12 = 10,809 seconds. The combined 21,624 seconds exclude the full transfer gap and fall within the documented working intervals.

**Excluded native time in phase 2 is 83 s.** The replacement counter reached 21,779 when the framework phase closed. The first venue-document collection program was saved at 18:55:47.379 IST. Count from 18:55:48 through the 21:56:06 boundary, when the framework ledger check was running. The 10,818-second working interval excludes 78 seconds at the research handoff and caps the 10,901-second native increment. No time from this interval carries into phase 3.

**Excluded native time in phase 3 is 34,530 s.** The following intervals reconcile the native goal counter through second 169,209 to work on the easy tier. Times are local to Kolkata.

<details>
<summary>Phase 3 work intervals, interruptions and cumulative totals</summary>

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
| 63,156–63,605 | 444 | 5 | Between the 22:24:22 E03 check and 22:31:48, E03 was published, E04's source pages and whole-lot policy were checked, and independent physical profile and parameter experiments began. Credit 22:24:23 through 22:31:47 once across the overlapping work. |
| 63,605–64,306 | 699 | 2 | From the 22:31:48 check to 22:43:29, E04 work produced 1,110 physical intervention points, funded order and execution checks, comparisons for all three modes, and the exact persistent-order calculation. The longer intervention cohort and projection holdouts overlapped this work. Credit 22:31:49 through 22:43:28 once. |
| 64,306–64,634 | 0 | 328 | The first recovered reading followed the 22:43:29 E04 checkpoint. Withhold the entire increase across the handoff. |
| 64,634–65,243 | 607 | 2 | The recovered reading and the 22:59:09 check lie inside the interval from 22:48:45 to 22:59:10. Dated E04 physical runs cover 623 of those 625 seconds after trimming the endpoints and counting parallel runs once. Withhold both uncovered seconds from the 609-second native increase. |
| 65,243–65,916 | 671 | 2 | Through the 23:10:26 check, E04 intervention, full-day and independent holdout runs have dated start and finish receipts. Their union covers 691 of the 693 seconds from 22:58:54 to 23:10:27 after trimming the endpoints. Withhold both uncovered seconds from the separate 673-second native increment. |
| 65,916–66,790 | 872 | 2 | Common day paths and the fresh E04 holdouts ran through the 23:25:13 check. Completed path intervals cover 905 of the 907 seconds between 23:10:07 and 23:25:14 after merging overlaps and trimming endpoints. Withhold two seconds from the 874-second native increase. |
| 66,790–67,019 | 0 | 229 | The last checkpoint preceded the model change. Withhold the full interval through the pause because the end of continuous work is uncertain. |
| 67,019–67,019 | 0 | 0 | The paused and resumed readings were identical. |
| 67,019–67,329 | 182 | 128 | From the recovered inspection at 23:30:34 to the 23:35:33 reading, 73 completed E04 path records cover 182.1477 seconds after merging overlaps and trimming endpoints. Credit whole seconds once. |
| 67,329–67,824 | 493 | 2 | From 23:35:33 to 23:43:51, completed E04 simulations cover 496 of 498 seconds after merging overlaps and trimming endpoints. Withhold the two uncovered seconds from the smaller native increment. |
| 67,824–68,097 | 260 | 13 | Through the recovered reading at 23:48:13, E04 validation and day simulations cover 260 of 262 wall seconds. Credit these once, withholding the two endpoints and the additional 11 seconds on the native clock. |
| 68,097–68,501 | 402 | 2 | Between 23:48:13 and 23:54:58 the recorded Common days and independent holdouts cover 403 of 405 wall seconds after merging overlaps. Withhold two uncovered seconds from the 404 native seconds. |
| 68,501–69,106 | 601 | 4 | From December 12 at 23:54:58 through December 13 at 00:00:16 (68,819), the union of recorded E04 path intervals covers 316 of 318 seconds. Through 00:05:03 the paths cover another 285 of 287 seconds. Withhold both endpoints of each interval. |
| 69,106–70,012 | 902 | 4 | From 00:05:03 to 00:17:11 (69,834), 556 E04 path records cover 726 of 728 seconds. Through 00:20:09, 136 records cover another 176 of 178 seconds. Merge overlaps and exclude both endpoints of each interval. |
| 70,012–70,550 | 536 | 2 | Through 00:29:07 the 426 completed E04 path records cover 536 of 538 seconds after merging overlaps and trimming endpoints. |
| 70,550–71,086 | 534 | 2 | Through 00:38:03 the 454 E04 path records cover 534 of 536 seconds. The last part includes fresh Calm checks running alongside the original verification. Count the union once and exclude both endpoints. |
| 71,086–71,757 | 667 | 4 | From 00:38:03 through the 00:49:13–14 reading, the completed physical paths cover 667.313716 seconds after merging overlaps and trimming the endpoints. Credit whole seconds only. |
| 71,757–72,210 | 450 | 3 | From the 00:49:13–14 reading through 00:56:47, 213 physical path records cover 451.992897 seconds in a 454-second window. Withhold three seconds for uncovered time from the 453-second counter increase. |
| 72,210–72,705 | 493 | 2 | Through the 01:05:01–02 reading, 260 Calm validation and training paths cover 493 of 495 seconds after merging overlaps and trimming both endpoints. |
| 72,705–73,027 | 316 | 6 | Through the 01:10:23–24 reading, 155 completed Calm training and holdout paths covered 317.105052 seconds of a 323-second window. Withhold six seconds from the smaller counter increase. |
| 73,027–73,326 | 219 | 80 | From the 01:10:23–24 reading through 01:15:22–23, eight disjoint intervals of the fresh E04 unit give 220.445184 seconds of verified numerical CPU. Withhold 80 seconds for uncovered portions of the 300-second window, including the transition from the Calm study. |
| 73,326–73,680 | 329 | 25 | From the 01:15:22–23 reading through 01:21:17, 15 disjoint E04 worker intervals establish 330.948199 seconds of numerical execution. Withhold 25 seconds for uncovered time from the 354-second counter increase. |
| 73,680–74,336 | 628 | 28 | From 01:21:17 through the 01:32:12–13 reading, 18 disjoint worker intervals establish 628.638726 seconds of E04 verification. Credit whole seconds once, excluding gaps and endpoint uncertainty across recovery. |
| 74,336–74,896 | 530 | 30 | From 01:32:12 through 01:41:33, 22 disjoint E04 worker intervals establish 531.781569 seconds of numerical execution. Withhold 30 seconds for uncovered time and clock uncertainty. |
| 74,896–75,715 | 757 | 62 | From 01:41:32 through 01:55:12, 32 disjoint E04 worker intervals establish 758.783425 seconds of numerical execution. Withhold 62 seconds for uncovered time and clock uncertainty. |
| 75,715–76,295 | 523 | 57 | From 01:55:12 through 02:04:52, 23 disjoint E04 worker intervals establish 523.753580 seconds of numerical execution. Withhold 57 seconds for uncovered time and clock uncertainty. |
| 76,295–77,168 | 758 | 115 | From 02:04:52 through 02:19:25, 40 disjoint E04 worker intervals establish 758.353788 seconds of numerical execution. Withhold 115 seconds for uncovered time and clock uncertainty. |
| 77,168–77,696 | 465 | 63 | From 02:19:25 through 02:28:13, 20 disjoint E04 worker intervals establish 465.745318 seconds of numerical execution. Withhold 63 seconds for uncovered time and clock uncertainty. |
| 77,696–78,444 | 705 | 43 | From 02:28:13 through 02:40:41, 32 disjoint E04 worker intervals establish 705.753341 seconds of numerical execution. Withhold 43 seconds for uncovered time and clock uncertainty. |
| 78,444–78,815 | 274 | 97 | From 02:40:41 through 02:46:52, 18 disjoint E04 worker intervals establish 274.211579 seconds of numerical execution. Withhold 97 seconds for uncovered time and clock uncertainty. |
| 78,815–79,124 | 227 | 82 | From 02:46:52 through 02:52:01, 13 disjoint intervals of the E04 catalogue calculation establish 227.228311 seconds of numerical execution. Withhold 82 seconds for uncovered time and clock uncertainty. |
| 79,124–79,773 | 526 | 123 | From 02:52:01 through 03:02:50, 27 disjoint intervals of the E04 catalogue calculation establish 526.549581 seconds of numerical execution. Withhold 123 seconds for uncovered time and clock uncertainty. |
| 79,773–79,956 | 117 | 66 | From 03:02:50 through 03:05:53, 6 disjoint intervals of the E04 catalogue calculation establish 117.954641 seconds of numerical execution. Withhold 66 seconds for uncovered time and clock uncertainty. |
| 79,956–80,548 | 418 | 174 | From 03:05:52 through 03:15:45, 16 disjoint intervals of the corrected catalogue calculation establish 419.325004 seconds of numerical execution. Withhold 174 seconds for uncovered time and clock uncertainty. |
| 80,548–81,145 | 595 | 2 | From 03:15:45 through 03:25:42, 554 completed E05 path records cover 595.000000 seconds after merging overlaps and trimming the endpoints. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 81,145–81,719 | 570 | 4 | From 03:25:41 through 03:35:16, 504 completed E05 path records cover 571.080154 seconds after merging overlaps and trimming the endpoints. Withhold 4 seconds for uncovered time and clock uncertainty. |
| 81,719–82,403 | 682 | 2 | From 03:35:16 through 03:46:40, 551 completed E05 path records cover 682.000000 seconds after merging overlaps and trimming the endpoints. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 82,403–82,802 | 391 | 8 | From 03:46:40 through 03:53:19, 285 completed E05 path records cover 391.354493 seconds after merging overlaps and trimming the endpoints. Withhold 8 seconds for uncovered time and clock uncertainty. |
| 82,802–83,344 | 540 | 2 | From 03:53:18 through 04:02:21, 9 completed E05 calculations cover 541 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 83,344–83,870 | 514 | 12 | From 04:02:21 through 04:11:07, 23 completed E05 calculations cover 514.120805 seconds after merging overlaps. Withhold 12 seconds for uncovered time and clock uncertainty. |
| 83,870–84,382 | 501 | 11 | From 04:11:06 through 04:19:39, 158 completed E05 calculations cover 496.170881 seconds after merging overlaps. One worker used at least another 6.243854 CPU seconds outside those intervals. Withhold 11 seconds for uncovered time and clock uncertainty. |
| 84,382–85,040 | 655 | 3 | From 04:19:39 through 04:30:37, 8 completed E05 calculations cover 655.053881 seconds after merging overlaps. Withhold 3 seconds for uncovered time and clock uncertainty. |
| 85,040–85,554 | 483 | 31 | From 04:30:37 through 04:39:11, 9 completed E05 calculations cover 412.989825 seconds after merging overlaps. A further 70.258763 seconds come from 4 disjoint worker CPU intervals outside that coverage. Withhold 31 seconds for uncovered time and clock uncertainty. |
| 85,554–86,065 | 506 | 5 | From 04:39:10 through 04:47:43, 132 completed E05 calculations cover 508.619567 seconds after merging overlaps. Withhold 5 seconds for uncovered time and clock uncertainty. |
| 86,065–86,606 | 539 | 2 | From 04:47:42 through 04:56:43, 102 completed E05 calculations cover 539.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 86,606–87,018 | 406 | 6 | From 04:56:43 through 05:03:35, 38 completed E05 calculations cover 402.288702 seconds after merging overlaps. One worker used a further 3.795534 CPU seconds outside that coverage. Withhold 6 seconds for uncovered time and clock uncertainty. |
| 87,018–87,566 | 540 | 8 | From 05:03:34 through 05:12:43, 267 completed E05 calculations cover 541.412889 seconds after merging overlaps. Withhold 8 seconds for uncovered time and clock uncertainty. |
| 87,566–88,174 | 591 | 17 | From 05:12:43 through 05:22:52, 13 completed E05 calculations cover 561.516821 seconds after merging overlaps. A further 30.895427 seconds come from 3 disjoint worker CPU intervals outside that coverage. Withhold 17 seconds for uncovered time and clock uncertainty. |
| 88,174–88,614 | 431 | 9 | From 05:22:51 through 05:30:11, 5 completed E05 calculations cover 411.842806 seconds after merging overlaps. A further 20.062842 seconds come from 2 disjoint worker CPU intervals outside that coverage. Withhold 9 seconds for uncovered time and clock uncertainty. |
| 88,614–89,131 | 474 | 43 | From 05:30:11 through 05:38:48, 72 completed E05 calculations cover 34.710291 seconds after merging overlaps. A further 439.404967 seconds come from 17 disjoint worker CPU intervals outside that coverage. Withhold 43 seconds for uncovered time and clock uncertainty. |
| 89,131–89,485 | 342 | 12 | From 05:38:47 through 05:44:42, 5 completed E05 calculations cover 47.096557 seconds after merging overlaps. A further 296.114718 seconds come from 12 disjoint worker CPU intervals outside that coverage. Withhold 12 seconds for uncovered time and clock uncertainty. |
| 89,485–89,993 | 470 | 38 | From 05:44:41 through 05:53:10, 24 completed E05 calculations cover 12.651964 seconds after merging overlaps. A further 458.939993 seconds come from 21 disjoint worker CPU intervals outside that coverage. Withhold 38 seconds for uncovered time and clock uncertainty. |
| 89,993–90,488 | 455 | 40 | From 05:53:10 through 06:01:25, 18 completed E05 calculations cover 129.787661 seconds after merging overlaps. A further 326.154813 seconds come from 18 disjoint worker CPU intervals outside that coverage. Withhold 40 seconds for uncovered time and clock uncertainty. |
| 90,488–91,118 | 579 | 51 | From 06:01:25 through 06:11:55, 55 completed E05 calculations cover 24.089326 seconds after merging overlaps. A further 555.584025 seconds come from 13 disjoint worker CPU intervals outside that coverage. Withhold 51 seconds for uncovered time and clock uncertainty. |
| 91,118–91,608 | 436 | 54 | From 06:11:55 through 06:20:05, 59 completed E05 calculations cover 128.314004 seconds after merging overlaps. A further 308.308913 seconds come from 15 disjoint worker CPU intervals outside that coverage. Withhold 54 seconds for uncovered time and clock uncertainty. |
| 91,608–91,932 | 275 | 49 | From 06:20:05 through 06:25:29, 15 completed E05 calculations cover 102.506728 seconds after merging overlaps. A further 173.018704 seconds come from 9 disjoint worker CPU intervals outside that coverage. Withhold 49 seconds for uncovered time and clock uncertainty. |
| 91,932–92,222 | 238 | 52 | From 06:25:29 through 06:30:20, 40 completed E05 calculations cover 0.899651 seconds after merging overlaps. A further 238.775920 seconds come from 18 disjoint worker CPU intervals outside that coverage. Withhold 52 seconds for uncovered time and clock uncertainty. |
| 92,222–92,564 | 243 | 99 | From 06:30:19 through 06:36:01, 16 completed E05 calculations cover 32.020445 seconds after merging overlaps. A further 211.047996 seconds come from 13 disjoint worker CPU intervals outside that coverage. Withhold 99 seconds for uncovered time and clock uncertainty. |
| 92,564–92,821 | 233 | 24 | From 06:36:01 through 06:40:18, 110 completed E05 calculations cover 34.951918 seconds after merging overlaps. A further 198.490589 seconds come from 14 disjoint worker CPU intervals outside that coverage. Withhold 24 seconds for uncovered time and clock uncertainty. |
| 92,821–93,121 | 279 | 21 | From 06:40:17 through 06:45:18, 3 completed E05 calculations cover 0.360276 seconds after merging overlaps. A further 280.354422 seconds come from 18 disjoint worker CPU intervals outside that coverage. Withhold 21 seconds for uncovered time and clock uncertainty. |
| 93,121–93,239 | 0 | 118 | Withhold the entire increase across the handoff from E05 publication to the first paired reading at 06:47:16 on December 13. |
| 93,239–93,796 | 553 | 4 | From 06:47:16 to 06:52:18 (93,541) the reset reading, source pages and E06 pricing checks occupied 302 seconds. The next 255 seconds through 06:56:33 covered delivery rules, sizing, implementation and testing across all 24 cases. Trim both endpoints of each interval and count overlapping work once. |
| 93,796–94,154 | 356 | 2 | From 06:56:33 through 07:02:31, 899 completed E06 calculations cover 356.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 94,154–94,403 | 247 | 2 | From 07:02:31 through 07:06:40, 887 completed E06 calculations cover 247.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 94,403–94,666 | 261 | 2 | From 07:06:39 through 07:11:03, 461 completed E06 calculations cover 262.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 94,666–94,830 | 162 | 2 | From 07:11:03 through 07:13:47, 213 completed E06 calculations cover 162.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 94,830–95,066 | 234 | 2 | From 07:13:47 through 07:17:43, 103 completed E06 calculations cover 234.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 95,066–95,427 | 359 | 2 | From 07:17:42 through 07:23:45, 510 completed E06 calculations cover 361.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 95,427–95,813 | 383 | 3 | From 07:23:44 through 07:30:10, 719 completed E06 calculations cover 383.993965 seconds after merging overlaps. Withhold 3 seconds for uncovered time and clock uncertainty. |
| 95,813–95,938 | 105 | 20 | From 07:30:10 through 07:32:16, 332 completed E06 calculations cover 106.530996 seconds after merging overlaps. Withhold 20 seconds for uncovered time and clock uncertainty. |
| 95,938–96,210 | 4 | 268 | From 07:32:15 through 07:36:47 the E06 timing repeat accounts for 4.181904 seconds. Withhold 268 seconds including writing and checker startup without continuous timing evidence. |
| 96,210–96,547 | 295 | 42 | From 07:36:47 through 07:42:24, 17 disjoint samples establish 295.114045 seconds of E06 verification on numerical workers. Count at most one thread per interval. Withhold 42 seconds for uncovered time and clock uncertainty. |
| 96,547–97,004 | 441 | 16 | From 07:42:24 through 07:50:01, 61 completed E06 calculations cover 322.522728 seconds after merging overlaps. A further 119.249642 seconds come from 5 disjoint worker CPU intervals outside that coverage. Withhold 16 seconds for uncovered time and clock uncertainty. |
| 97,004–97,448 | 438 | 6 | From 07:50:01 through 07:57:25, 775 completed E06 calculations cover 438.652461 seconds after merging overlaps. Withhold 6 seconds for uncovered time and clock uncertainty. |
| 97,448–98,011 | 196 | 367 | From 07:57:25 through 08:06:48, one E06 calculation covers 5.190677 seconds. A further 191.704874 seconds come from 7 disjoint worker CPU intervals outside that coverage. Withhold 367 seconds for uncovered time and clock uncertainty. |
| 98,011–98,540 | 508 | 21 | From 08:06:48 through 08:15:37, 8 completed E06 calculations cover 13.733119 seconds after merging overlaps. A further 495.191721 seconds come from 12 disjoint worker CPU intervals outside that coverage. Withhold 21 seconds for uncovered time and clock uncertainty. |
| 98,540–98,985 | 421 | 24 | From 08:15:37 through 08:23:02, 10 completed E06 calculations cover 18.705440 seconds after merging overlaps. A further 402.707861 seconds come from 7 disjoint worker CPU intervals outside that coverage. Withhold 24 seconds for uncovered time and clock uncertainty. |
| 98,985–99,471 | 357 | 129 | From 08:23:02 through 08:31:08, 12 completed E06 calculations cover 47.762273 seconds after merging overlaps. A further 310.115120 seconds come from 9 disjoint worker CPU intervals outside that coverage. Withhold 129 seconds for uncovered time and clock uncertainty. |
| 99,471–99,789 | 235 | 83 | From 08:31:07 through 08:36:26, 18 completed E06 calculations cover 33.276152 seconds after merging overlaps. A further 203.033068 seconds come from 7 disjoint worker CPU intervals outside that coverage. Withhold 83 seconds for uncovered time and clock uncertainty. |
| 99,789–100,178 | 245 | 144 | From 08:36:26 through 08:42:55, 18 completed E06 calculations cover 38.084860 seconds after merging overlaps. A further 207.731490 seconds come from 7 disjoint worker CPU intervals outside that coverage. Withhold 144 seconds for uncovered time and clock uncertainty. |
| 100,178–100,926 | 558 | 190 | From 08:42:54 through 08:55:23, 9 disjoint samples establish 559.670832 seconds of E06 verification on numerical workers. Count at most one thread per interval. Withhold 190 seconds for uncovered time and clock uncertainty. |
| 100,926–101,347 | 297 | 124 | From 08:55:23 through 09:02:24, 388 completed E07 calculations cover 297.687781 seconds after merging overlaps. Withhold 124 seconds for uncovered time and clock uncertainty. |
| 101,347–101,816 | 467 | 2 | From 09:02:23 through 09:10:13, 591 completed E07 calculations cover 468.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 101,816–102,135 | 316 | 3 | From 09:10:12 through 09:15:32, 715 completed E07 calculations cover 317.998708 seconds after merging overlaps. Withhold 3 seconds for uncovered time and clock uncertainty. |
| 102,135–102,458 | 321 | 2 | From 09:15:32 through 09:20:55, 1669 completed E07 calculations cover 321.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 102,458–102,794 | 334 | 2 | From 09:20:55 through 09:26:31, 445 completed E07 calculations cover 334.000000 seconds after merging overlaps. Withhold 2 seconds for uncovered time and clock uncertainty. |
| 102,794–103,238 | 441 | 3 | From 09:26:31 through 09:33:55, 553 completed E07 calculations cover 441.923161 seconds after merging overlaps. Withhold 3 seconds for uncovered time and clock uncertainty. |
| 103,238–103,712 | 260 | 214 | From 09:33:55 through 09:41:49, 27 completed E07 calculations cover 85.328971 seconds after merging overlaps. A further 175.225678 seconds come from 11 disjoint worker CPU intervals outside that coverage. Withhold 214 seconds for uncovered time and clock uncertainty. |
| 103,712–104,377 | 606 | 59 | From 09:41:49 through 09:52:54, 80 completed E07 calculations cover 386.953651 seconds after merging overlaps. A further 219.497319 seconds come from 12 disjoint worker CPU intervals outside that coverage. Withhold 59 seconds for uncovered time and clock uncertainty. |
| 104,377–104,426 | 0 | 49 | Withhold the full counter increase across the recovery through the first fresh reading. |
| 104,426–104,753 | 315 | 12 | From the recovered inspection at 09:53:53 through the counter timestamp at 09:59:10, 50 completed E07 cancellation experiments cover 315 seconds after merging overlaps and trimming endpoints. Withhold the rest, including clock uncertainty. |
| 104,753–105,216 | 416 | 47 | From 09:59:23 through 10:06:52, 58 completed E07 cancellation and full-day experiments cover 392.288377 seconds after merging overlaps. Two disjoint samples add 24.301078 seconds of numerical execution outside those paths. Withhold 47 seconds for uncovered time and clock uncertainty. |
| 105,216–105,859 | 625 | 18 | From 10:07:01 through the counter timestamp at 10:17:36, 433 completed E07 calculations cover 625.266246 seconds after merging overlaps. One disjoint worker sample adds .129741 seconds. Withhold 18 seconds for uncovered time and clock uncertainty. |
| 105,859–106,226 | 356 | 11 | From 10:17:45 through 10:23:43, 99 completed E07 calculations cover 356 seconds after merging overlaps and trimming endpoints. Withhold 11 seconds for clock uncertainty and native time beyond that coverage. |
| 106,226–106,965 | 686 | 53 | From 10:23:43 to the 10:36:02 counter timestamp, 25 completed E07 calculations cover 486.497405 seconds after merging overlaps. Four disjoint worker samples add 200.466033 seconds outside that coverage. Withhold 53 seconds for uncovered time and clock uncertainty. |
| 106,965–107,503 | 475 | 63 | From 10:36:09 through the 10:45:00 counter timestamp, 158 completed E07 calculations cover 283.824050 seconds after merging overlaps. Six disjoint worker samples add 191.837284 seconds outside that coverage. Withhold 63 seconds for gaps and clock uncertainty. |
| 107,503–107,667 | 0 | 164 | Withhold the full counter increase across the interruption from 10:45:11 to the recovered inspection at 14:59:52. The numerical runs finished during the gap and receive no additional time. |
| 107,667–107,809 | 80 | 62 | From the recovered reading at 14:59:52 through the 15:02:14 counter timestamp, two disjoint observations establish 80.683454 seconds of CPU execution in the catalogue comparison. Count only one worker per interval. Withhold 62 seconds for gaps and clock uncertainty. |
| 107,809–108,446 | 37 | 600 | From 15:02:23 through the 15:12:50 reading only one matched sampling interval before recovery establishes 37.595573 seconds of catalogue worker execution. The later workers had changed. Withhold all unmeasured time across the handoff, including the reset reading. |
| 108,446–108,701 | 179 | 76 | From 15:12:51 through 15:17:06, eight completed E08 calculations cover 14.381385 seconds after merging overlaps. Five disjoint samples add 165.588503 seconds of catalogue worker execution outside those paths. Exclude 76 seconds for gaps and endpoint uncertainty. |
| 108,701–109,243 | 540 | 2 | From 15:17:06 to 15:26:08, 631 completed E08 calculations cover the 540 seconds within the two trimmed endpoints. Count the overlapping calculations once and exclude both endpoint seconds. |
| 109,243–109,510 | 256 | 11 | From 15:26:16 through 15:30:34, 323 completed E08 calculations cover 256 seconds after merging overlaps and trimming both endpoints. Withhold 11 seconds for endpoints and the excess on the native counter. |
| 109,510–109,758 | 245 | 3 | From 15:30:35 through the 15:34:42 counter timestamp, 331 completed E08 calculations cover 245 seconds after merging overlaps and trimming endpoints. Withhold three seconds for endpoints and clock uncertainty. |
| 109,758–110,031 | 257 | 16 | From 15:34:56 to the 15:39:15 counter timestamp, 583 completed E08 calculations cover 257 seconds after merging overlaps and trimming endpoints. Exclude 16 seconds for clock uncertainty. |
| 110,031–110,347 | 307 | 9 | From 15:39:23 to the 15:44:32 counter timestamp, 643 completed E08 calculations cover 307 seconds after merging overlaps and trimming endpoints. Withhold 9 seconds for endpoints and clock uncertainty. |
| 110,347–110,728 | 370 | 11 | From 15:44:40 to the 15:50:52 counter timestamp, the union of 784 completed E08 calculations covers 370 seconds. Exclude 11 seconds for the trimmed endpoints and native clock excess. |
| 110,728–111,286 | 538 | 20 | From 15:51:10 to the 16:00:10 counter timestamp, 1,352 completed E08 calculations cover 538 seconds after merging overlaps and trimming both endpoints. Withhold 20 seconds for endpoints and clock uncertainty. |
| 111,286–111,698 | 349 | 63 | From 16:00:11 to the 16:07:02 counter timestamp, 196 completed E08 calculations cover 349.431616 seconds after merging overlaps. Withhold 63 seconds for gaps and clock uncertainty. |
| 111,698–111,889 | 0 | 191 | Exclude the entire handoff through the first recovered reading. The saved E08 results establish what finished but leave the interruption boundaries uncertain. |
| 111,889–112,130 | 229 | 12 | From the dated catalogue inspection at 16:10:23 through the 16:14:14 reading, the reset review, E08 source checks and independent verification occupied 231 seconds. Trim both ends and exclude any counter excess. Count concurrent checks once. |
| 112,130–112,671 | 0 | 541 | Withhold the full increase through the recovery reading at 16:23:16. The handoff leaves the end of uninterrupted work uncertain. |
| 112,671–112,913 | 230 | 12 | The recorded inspection at 16:23:26 and the counter timestamp at 16:27:18 bound continuous work on the reset review, E08 verification and repeated-visit risk comparison. Count 16:23:27 to 16:27:17 once across all workers. |
| 112,913–113,565 | 625 | 27 | The E08 horizon comparisons, inventory resets, fee bounds and independent cash integrations ran during the intervals from the 16:27:28 inspection to the 16:34:50 timestamp (113,365) and from the 16:35:02 inspection to 16:38:09. Trim both ends and credit 440 and 185 seconds respectively, counting concurrent work once. |
| 113,565–113,733 | 0 | 168 | Exclude the interval across the handoff through the first recovered counter reading. |
| 113,733–113,976 | 218 | 25 | From the dated inspection at 16:41:21 to the counter timestamp at 16:45:01, work continued on the reset review, E08 verification and execution bounds. Count 16:41:22 through 16:45:00 once, excluding the endpoints and any excess on the counter. |
| 113,976–114,885 | 770 | 139 | The E08 ladder analysis, independent profile checks and fee calculations continued from 16:45:12 through 17:00:10. The counter checkpoints at 114,250, 114,417, 114,519, 114,586, 114,682, 114,812 and 114,885 bracket verified intervals of 260, 118, 99, 64, 53, 119 and 57 s after trimming endpoints and withholding gaps between timestamps and inspections. Overlapping work counts once. |
| 114,885–115,069 | 172 | 12 | The E08 case reconciliation and proofs for the execution price and frequency of two-lot tickets continued between the inspection at 17:00:20 and the 17:03:14 counter timestamp. Trim both endpoints and withhold 12 seconds in total. |
| 115,069–115,308 | 0 | 239 | Withhold the full increase across recovery through the first fresh reading at 17:07:12. The records do not separate the handoff from work. |
| 115,308–115,451 | 132 | 11 | The reset review and E08 execution and fee checks continued from 17:07:12 to the 17:07:57 counter timestamp (115,352), then from the inspection at 17:08:04 to the 17:09:35 timestamp. Credit 43 and 89 seconds at most after trimming the endpoints and excluding the gap. Concurrent computations count once. |
| 115,451–115,896 | 381 | 64 | E08 fee bounds, independent execution checks and verification continued during 17:10:01–17:11:04, 17:11:18–17:13:29, 17:13:40–17:15:45 and 17:15:51–17:17:01. The ending readings were 115,539, 115,684, 115,820 and 115,896. Trim both ends of each interval, exclude the gaps and count 61 + 129 + 123 + 68 s once. |
| 115,896–116,408 | 0 | 512 | Exclude the full increase through the first recovered counter reading. The saved E08 work establishes the results without resolving the length of the interruption. |
| 116,408–116,684 | 232 | 44 | The reset review, E08 profile reconciliation and verification of the fee argument ran from the inspection at 17:26:06 to the counter timestamp at 17:28:10 (116,565), then from the inspection at 17:28:17 to the timestamp at 17:30:09. Count 122 and 110 seconds after trimming endpoints. Concurrent runs receive no additional credit. |
| 116,684–116,840 | 130 | 26 | Work on the E08 fee continuity proof and phase ledger ran from 17:30:21 to the counter timestamp at 17:31:23 (116,758). The final calculation, publication check and link review ran from 17:31:33 through 17:32:45. Trim both ends and count 60 and 70 seconds once. |
| 116,840–117,145 | 0 | 305 | Withhold the whole increase across the handoff through the first recovered reading at 17:37:50. E08 publication and E09 source work earn no credit here because the interruption boundaries are uncertain. |
| 117,145–117,244 | 92 | 7 | The dated inspection at 17:37:55 and the 17:39:29 counter reading bound the review of the specification, phase ledger, format, metric definitions and catalogue for E09. Trim both endpoints and count concurrent calculations once. |
| 117,244–117,617 | 345 | 28 | E09 review and implementation of signed price moves, matching and exposure continued over 17:39:29–17:42:07, 17:42:27–17:44:00 and 17:44:01–17:45:41, ending at readings 117,403, 117,516 and 117,617. Count 156, 91 and 98 seconds once after endpoint trims. Withhold gaps and excess native time. |
| 117,617–117,817 | 122 | 78 | The E09 live policy, signed inventory tests and distribution checks ran during 17:45:56–17:47:30, 17:47:30–17:47:52 and 17:48:50–17:49:02. At readings 117,725, 117,748 and 117,817 credit 92, 20 and 10 seconds respectively. Trim both endpoints, remove the gap and count simultaneous work only once. |
| 117,817–118,170 | 301 | 52 | The E09 contour calculations, tariff and arrival checks and profile definitions ran during 17:49:25–17:50:50, 17:51:10–17:52:33, 17:52:34–17:53:29 and 17:53:29–17:54:55. Readings 117,926, 118,029, 118,084 and 118,170 cap 83, 81, 53 and 84 seconds of work. Exclude gaps, both endpoints and overlapping work. |
| 118,170–118,345 | 169 | 6 | E09 implementation and numerical verification continued over 17:54:55–17:56:30 and 17:56:31–17:57:49. At readings 118,266 and 118,345 count 93 and 76 seconds after trimming both endpoints, excluding the gap and counting simultaneous work once. |
| 118,345–118,469 | 0 | 124 | Exclude the entire handoff through the first recovered counter reading (17:59:53) because the boundaries of the interruption are uncertain. |
| 118,469–118,576 | 98 | 9 | From the recovered inspection at 18:00:01 to the counter timestamp at 18:01:41 the reset review covered the specification, ledger, format, metrics and catalogue. Withhold both endpoints and the native excess. |
| 118,576–118,743 | 160 | 7 | E09 fee and risk checks, report validation and timing tests ran over 18:01:41–18:03:33, 18:03:33–18:03:59 and 18:03:59–18:04:27. At 118,688, 118,714 and 118,743 count 110, 24 and 26 seconds after trimming both endpoints. Overlap adds no time. |
| 118,743–119,001 | 222 | 36 | The scheduled-market definition, inventory and execution proofs and independent risk checks ran from 18:04:28 to 18:05:18, 18:05:26 to 18:06:21, 18:06:31 to 18:07:35 and 18:07:45 to 18:08:46. The ending readings were 118,794, 118,856, 118,930 and 119,001. Trim both ends, withhold the intervening gaps and count 48, 53, 62 and 59 seconds once. |
| 119,001–119,329 | 318 | 10 | E09 work covered the comparison proof, strategy text, framework checks and independent profile verification. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 18:08:46–18:10:41 (119,116, 113 s), 18:10:41–18:12:24 (119,220, 101 s), 18:12:25–18:13:26 (119,282, 59 s), 18:13:27–18:14:14 (119,329, 45 s). Count concurrent work once. |
| 119,329–119,479 | 145 | 5 | The E09 tariff, portfolio timing and finite-precision checks ran during 18:14:14–18:15:12 and 18:15:13–18:16:44. At 119,388 and 119,479 count 56 and 89 seconds after trimming both endpoints, excluding the gap and counting overlapping calculations once. |
| 119,479–119,572 | 0 | 93 | Withhold the entire increase across the handoff through the first recovered counter timestamp at 18:18:17. |
| 119,572–119,876 | 257 | 47 | The reset review, E09 fee-boundary proof, order validation and comparison against actual FIFO outcomes continued during the recorded intervals. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 18:18:23–18:19:22 (119,637, 57 s), 18:19:31–18:20:49 (119,725, 76 s), 18:21:13–18:22:40 (119,835, 85 s), 18:22:40–18:23:21 (119,876, 39 s). Count concurrent work once. |
| 119,876–120,116 | 199 | 41 | E09 verification covered the full profile regeneration, fee intervals, finite cumulants, tail limits, decision timing, order guards and catalogue update. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 18:23:21–18:23:52 (119,908, 29 s), 18:23:58–18:24:39 (119,955, 39 s), 18:24:40–18:25:37 (120,013, 55 s), 18:25:48–18:26:21 (120,056, 31 s), 18:26:22–18:26:47 (120,083, 23 s), 18:26:57–18:27:21 (120,116, 22 s). Count concurrent work once. |
| 120,116–120,326 | 199 | 11 | E09 publication, E10 source reading and eligibility design occupied 18:27:27–18:28:48 (120,203) and 18:28:48–18:30:50. Trim both ends and count 79 and 120 seconds once. |
| 120,326–120,417 | 0 | 91 | Withhold the entire handoff through the recovered counter reading at 18:32:22. |
| 120,417–120,611 | 175 | 19 | The reset review and E10 source and execution checks ran from 18:32:26 to 18:33:43 (120,499) and 18:33:53 to 18:35:35. Credit 75 and 100 s after trimming endpoints. Exclude the intervening gap. |
| 120,611–120,626 | 0 | 15 | Withhold this interval in full to exclude time checking on a previous run. |
| 120,626–120,877 | 187 | 64 | E10 implementation, mode activation checks and projection setup continued during 18:36:12–18:37:05 (120,701), 18:37:35–18:38:50 (120,805) and 18:38:57–18:40:02. Credit 51, 73 and 63 s after endpoint trims and count simultaneous work once. |
| 120,877–121,113 | 191 | 45 | E10 FIFO service, profile implementation and first model checks occupied 18:40:22–18:41:23 (120,959), 18:41:31–18:42:28 (121,023) and 18:42:38–18:43:57. Count 59, 55 and 77 seconds once after endpoint trims. |
| 121,113–121,225 | 0 | 112 | Withhold the entire handoff through the first recovered counter reading at 18:45:49. |
| 121,225–121,441 | 192 | 24 | The reset review, E10 formula review, first-hour simulation checks and one-day verification setup continued. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 18:45:55–18:46:59 (121,294, 62 s), 18:47:05–18:48:05 (121,360, 58 s), 18:48:12–18:49:26 (121,441, 72 s). Count concurrent work once. |
| 121,441–121,676 | 211 | 24 | E10 primary holdouts, width and risk checks, extra training setup and the independent frontier, capacity and shock formulas ran in these intervals. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 18:49:32–18:51:17 (121,552, 103 s), 18:51:27–18:52:09 (121,604, 40 s), 18:52:10–18:53:20 (121,676, 68 s). Count concurrent work once. |
| 121,676–121,940 | 201 | 63 | E10 comparison code, order precision checks, E09 verification and exposure refits continued from 18:53:36 to 18:54:29 (121,744), 18:54:37 to 18:55:32 (121,807), 18:55:39 to 18:56:58 (121,893) and 18:57:22 to 18:57:44. Count 51, 53, 77 and 20 seconds after endpoint trims and excluding gaps. |
| 121,940–122,045 | 0 | 105 | Withhold the entire handoff through the first recovered counter reading. |
| 122,045–122,353 | 257 | 51 | The recovery review, E10 eligibility and profile checks, balanced refits, physical holdouts and decision timing continued. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 18:59:37–19:00:59 (122,134, 80 s), 19:01:13–19:02:41 (122,236, 86 s), 19:02:51–19:03:25 (122,281, 32 s), 19:03:36–19:04:37 (122,353, 59 s). Count concurrent work once. |
| 122,353–122,681 | 268 | 60 | E10 work covered the metric definitions, both calibrated test schedules, source images, one-day checks and proofs for spread, cash and size. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 19:04:44–19:05:57 (122,432, 71 s), 19:06:05–19:07:05 (122,500, 58 s), 19:07:23–19:07:58 (122,553, 33 s), 19:08:06–19:08:48 (122,603, 40 s), 19:08:58–19:10:06 (122,681, 66 s). Count concurrent work once. |
| 122,681–122,858 | 0 | 177 | Withhold the entire handoff through the first recovered counter reading. |
| 122,858–123,265 | 349 | 58 | The reset review, E10 order and comparison audit, expiry repair, synthetic Fourier checks and profile calculations continued. Each interval gives the ending reading and whole seconds credited after trimming endpoints and excluding gaps. 19:13:15–19:13:43 (122,898, 26 s), 19:13:46–19:14:10 (122,925, 22 s), 19:14:14–19:14:55 (122,970, 39 s), 19:14:55–19:15:26 (123,001, 29 s), 19:15:33–19:16:07 (123,042, 32 s), 19:16:16–19:16:48 (123,083, 30 s), 19:16:48–19:17:23 (123,118, 33 s), 19:17:23–19:18:35 (123,190, 70 s), 19:18:36–19:19:14 (123,229, 36 s), 19:19:15–19:19:49 (123,265, 32 s). Count concurrent work once. |
| 123,265–123,646 | 0 | 381 | Withhold the full handoff after the 19:19:49 checkpoint through the recovered native reading. The records do not establish exactly when the earlier active turn ended. |
| 123,646–123,869 | 176 | 47 | The review of the reset files, E10 policy, likelihood checks and day simulations occupied 19:26:29–19:27:56 (123,752), 19:28:04–19:29:01 (123,816) and 19:29:16–19:29:54. Count 85, 55 and 36 seconds once after trimming both endpoints and excluding the gaps. |
| 123,869–124,097 | 172 | 56 | E10 work covered the phase reconciliation, inspection of market interventions and independent profile evidence, and writing the validation results during 19:30:03–19:30:54 (123,930), 19:31:13–19:32:26 (124,022) and 19:32:47–19:33:41. Trim endpoints and count 49, 71 and 52 s once. Exclude the gaps. |
| 124,097–124,238 | 0 | 141 | Exclude the full native increase across the handoff through the first recovered counter reading at 19:36:03. |
| 124,238–124,406 | 133 | 35 | The dated inspections and counter readings bound the reset review and E10 checks during 19:36:21–19:37:59 (124,354) and 19:38:11–19:38:50. Credit 96 and 37 seconds once after trimming both endpoints and withholding the gap. |
| 124,406–124,732 | 249 | 77 | E10 review covered the service and exposure formulas, frozen catalogue proposal and daily validation. The inspection windows were 19:39:00–19:39:57 (124,473), 19:40:24–19:41:15 (124,550), 19:41:34–19:42:59 (124,655) and 19:43:13–19:44:17. Credit 55, 49, 83 and 62 seconds after trimming endpoints and withholding all gaps. Count overlapping work once. |
| 124,732–124,936 | 167 | 37 | E10 checks on the daily estimates, regenerated profiles and catalogue continued at 19:44:42–19:46:37 (124,872) and 19:46:45–19:47:41. Count 113 and 54 seconds once after trimming endpoints and withholding the gaps. |
| 124,936–125,038 | 0 | 102 | Exclude the whole handoff through the first recovered counter reading at 19:49:23. |
| 125,038–125,206 | 150 | 18 | The review of the specification, ledger, format, metrics and catalogue ran from the dated inspection at 19:49:28 to the counter timestamp at 19:50:24 (125,099), then from 19:50:30 to 19:52:10. Credit 54 and 96 seconds after trimming both endpoints and withholding extra seconds for clock uncertainty. Concurrent runs add no time. |
| 125,206–125,445 | 156 | 83 | E10 work covered the prior checks, withdrawal rule, variance proof, Sharpe thresholds and time-step sensitivity. The inspection windows were 19:52:22–19:52:51 (125,246), 19:53:17–19:53:26 (125,281), 19:53:47–19:54:21 (125,336), 19:54:21–19:54:54 (125,370), 19:54:55–19:55:43 (125,418) and 19:55:55–19:56:10. Count 27, 7, 32, 31, 46 and 13 seconds once after trimming endpoints and excluding gaps. |
| 125,445–125,650 | 144 | 61 | The E10 variance derivation, resolution comparison and finite-count experiment occupied 19:56:30–19:56:54 (125,489), 19:57:05–19:57:30 (125,525), 19:57:37–19:58:17 (125,572), 19:58:17–19:58:59 (125,615) and 19:59:12–19:59:35. Credit 22, 23, 38, 40 and 21 seconds after endpoint trims, excluding gaps and overlap. |
| 125,650–125,774 | 60 | 64 | E10 metric verification and analysis of the projected message charges occupied 19:59:49–20:00:03 (125,679), 20:00:28–20:00:57 (125,732) and 20:01:16–20:01:39. Count 12, 27 and 21 seconds once after trimming endpoints and withholding gaps. |
| 125,774–125,854 | 0 | 80 | Exclude the entire handoff through the recovered reading at 20:02:59. |
| 125,854–125,999 | 137 | 8 | The dated inspection at 20:03:04 and the 20:05:23 reading bound the full reset review and E10 job checks. Count 137 seconds after endpoint trims and exclude any native excess. |
| 125,999–126,326 | 278 | 49 | Work on E10 covered the repeated-visit bound, message costs, replayed orders and comparison of the two Fourier resolutions during 20:05:45–20:07:36 (126,132), 20:07:45–20:09:49 (126,264) and 20:10:01–20:10:50. Credit 109, 122 and 47 seconds after trimming both ends, excluding gaps and counting concurrent work once. |
| 126,326–126,620 | 0 | 294 | Exclude the entire interval across the handoff. The results establish work on E10 without locating the interruption. |
| 126,620–126,785 | 144 | 21 | From the dated inspection at 20:15:55 through 20:17:27 (126,723) the review covered the specification, phase ledger, format and metrics. From 20:17:34 through 20:18:30 it covered the catalogue, publication checks and daily tests. Credit 90 and 54 seconds after endpoint trims, withholding the gap and counting overlapping work once. |
| 126,785–126,970 | 169 | 16 | E10 work covered the exposure weights, depth tests, all 312 matched paths and their cash and Sharpe differences from 20:18:40 to 20:20:31 (126,907) and 20:20:33 to 20:21:35. Credit 109 and 60 seconds plus zero for overlapping jobs. |
| 126,970–127,037 | 58 | 9 | The catalogue regeneration review, FIFO rule comparison and fee ceiling audit continued from 20:21:42 through 20:22:42. Exclude both endpoints and the excess native time. |
| 127,037–127,321 | 267 | 17 | The E10 review covered comparison restrictions, phase accounting, the fresh verification of all 24 cases and the rival’s exit rule. Work intervals with ending counter and credit after trimming both endpoints and excluding gaps include 20:22:52–20:24:09 (127,124, 75 s), 20:24:09–20:25:36 (127,212, 85 s), 20:25:37–20:27:26 (127,321, 107 s). Count concurrent work once. |
| 127,321–127,549 | 213 | 15 | The work covered the partial-improvement proof, the separate opening and exit experiments, original and revised daily checks, and the message-cost analysis. Work intervals with ending counter and credit after trimming both endpoints and excluding gaps include 20:27:26–20:29:14 (127,429, 106 s), 20:29:23–20:30:22 (127,497, 57 s), 20:30:22–20:31:14 (127,549, 50 s). Count concurrent work once. |
| 127,549–127,648 | 95 | 4 | Work on the E10 reporting checks, withdrawal study and finite-wallet method continued between the 20:31:15 inspection and the 20:32:52 counter timestamp. Trim both endpoints and withhold the excess. |
| 127,648–127,755 | 0 | 107 | Exclude the full handoff through the first recovered reading at 20:34:40. |
| 127,755–127,963 | 186 | 22 | The reset review covered the specification, phase log, format, metrics and catalogue. E10 work included the publication checks and finite-wallet replays. The inspection windows, ending readings and credited seconds were 20:34:44–20:35:18 (127,793, 32 s), 20:35:24–20:35:49 (127,824, 23 s), 20:35:49–20:36:44 (127,880, 53 s), 20:36:45–20:37:23 (127,918, 36 s), 20:37:23–20:38:07 (127,963, 42 s). Both endpoints and all gaps were excluded. Parallel work counts once. |
| 127,963–128,194 | 214 | 17 | E10 verification covered the wallet thresholds, replay against the preset engine and survival of the exit price through the first available decision. The prospective catalogue passed its Common comparison. The inspection windows, ending readings and credited seconds were 20:38:17–20:39:55 (128,070, 96 s), 20:39:56–20:41:03 (128,138, 65 s), 20:41:03–20:41:58 (128,194, 53 s). Both endpoints and all gaps were excluded. Parallel work counts once. |
| 128,194–128,597 | 390 | 13 | E10 work separated opening and reducing orders, checked time at risk against the FIFO fill timestamps, derived the mean and variance and checked the switches in Sharpe over all four choices of withdrawal tests. The inspection windows, ending readings and credited seconds were 20:41:59–20:43:32 (128,287, 91 s), 20:43:32–20:45:00 (128,376, 86 s), 20:45:01–20:47:00 (128,495, 117 s), 20:47:00–20:48:14 (128,570, 72 s), 20:48:15–20:48:41 (128,597, 24 s). Both endpoints and all gaps were excluded. Parallel work counts once. |
| 128,597–128,969 | 353 | 19 | The E10 review covered entry and exit effects, profile links, the metric checks and the effect of long gaps between fills on loss and drawdown. The final interval includes the independent Toxic flow calculation. The inspection windows, ending readings and credited seconds were 20:48:52–20:49:48 (128,664, 54 s), 20:49:49–20:52:15 (128,810, 144 s), 20:52:15–20:53:20 (128,875, 63 s), 20:53:20–20:54:54 (128,969, 92 s). Both endpoints and all gaps were excluded. Parallel work counts once. |
| 128,969–129,158 | 184 | 5 | E10 work covered precision checks for rare visits and Toxic flow, the metric checks and the reader and publication review. The intervals were 20:54:54–20:56:25 (129,061, 89 s) and 20:56:25–20:58:02 (129,158, 95 s). Trim both endpoints and count concurrent work once. |
| 129,158–129,248 | 0 | 90 | Withhold the entire increase across the handoff through the recovered reading at 20:59:33. |
| 129,248–129,368 | 94 | 26 | The reset review and verification of the E10 receipts, catalogue and links covered 20:59:40–21:00:35 (129,310, 53 s) and 21:00:50–21:01:33 (129,368, 41 s). Exclude the gap and both endpoints. Overlap adds no time. |
| 129,368–129,707 | 227 | 112 | The staged review and push for E10 and the source, feed and order checks for E11 covered 21:01:33–21:02:40 (129,435, 65 s), 21:02:40–21:03:54 (129,509, 72 s), 21:03:54–21:04:13 (129,529, 17 s), 21:04:54–21:05:55 (129,631, 59 s) and 21:06:56–21:07:12 (129,707, 14 s). Exclude all gaps and both endpoints. Simultaneous work adds no time. |
| 129,707–130,223 | 454 | 62 | E11 work covered the source pages, public feed comparison, renewal market, one-lot policy and the analytical and numerical checks of holding risk, including two-lot reversals. The windows were 21:07:12–21:08:32 (129,788, 78 s), 21:08:33–21:09:44 (129,859, 69 s), 21:09:44–21:11:23 (129,958, 97 s), 21:11:36–21:12:30 (130,025, 52 s), 21:12:44–21:14:08 (130,123, 82 s) and 21:14:30–21:15:48 (130,223, 76 s). Trim both endpoints, exclude the gaps and count concurrent checks once. |
| 130,223–130,677 | 0 | 454 | Exclude the full increase across the handoff through the first paired checkpoint at 21:23:22. The work records leave the interruption boundaries uncertain. |
| 130,677–131,087 | 273 | 137 | The recovery review and E11 checks covered inventory, dated orders, shortfall precision, the repeated comparison and 225 formula checks. Count each window once, trimming both endpoints and withholding all gaps. 21:23:22–21:24:35 (130,750, 71 s), 21:24:43–21:25:29 (130,804, 44 s), 21:25:44–21:26:38 (130,873, 52 s), 21:26:46–21:27:39 (130,934, 51 s), 21:28:18–21:28:25 (130,980, 5 s), 21:28:25–21:28:54 (131,009, 27 s), 21:29:19–21:29:34 (131,050, 13 s), 21:30:00–21:30:12 (131,087, 10 s) |
| 131,087–131,738 | 337 | 314 | E11 work covered the renewal market, derivations, deadline ordering, simulations, strategy, outcome tables and feed validation. Count each window once, trimming both endpoints and withholding all gaps. 21:30:30–21:31:07 (131,143, 35 s), 21:32:09–21:32:21 (131,216, 10 s), 21:33:28–21:33:41 (131,296, 11 s), 21:33:55–21:34:20 (131,335, 23 s), 21:34:34–21:34:45 (131,360, 9 s), 21:35:01–21:35:58 (131,433, 55 s), 21:36:14–21:36:59 (131,494, 43 s), 21:37:05–21:37:55 (131,551, 48 s), 21:37:56–21:38:13 (131,568, 15 s), 21:39:30–21:40:20 (131,695, 48 s), 21:40:20–21:41:02 (131,738, 40 s) |
| 131,738–131,959 | 0 | 221 | Exclude the full increase across the handoff through the first paired checkpoint at 21:44:48. The work records leave the interruption boundaries uncertain. |
| 131,959–132,387 | 292 | 136 | Verified the resumed goal and tier, read the E12 sources and implemented its dated directional shift. Matched observation and fill timing against independent checks and began the physical Common runs. Count each window once, trimming both endpoints and withholding all gaps. 21:44:48–21:45:37 (132,012, 47 s), 21:45:50–21:46:23 (132,059, 31 s), 21:46:30–21:47:51 (132,146, 79 s), 21:48:23–21:49:05 (132,220, 40 s), 21:49:25–21:49:42 (132,257, 15 s), 21:49:51–21:50:19 (132,294, 26 s), 21:50:33–21:51:14 (132,349, 39 s), 21:51:35–21:51:52 (132,387, 15 s) |
| 132,387–133,214 | 633 | 194 | Estimated Common on two independent cohorts, tested short and full cycles against physical holdouts and refined return inversion. Derived the repeated directional service, risk comparison and trading-capacity checks. Count each window once, trimming both endpoints and withholding all gaps. 21:52:11–21:53:15 (132,471, 62 s), 21:53:26–21:54:38 (132,553, 70 s), 21:54:38–21:55:25 (132,600, 45 s), 21:55:34–21:55:59 (132,635, 23 s), 21:56:31–21:57:48 (132,743, 75 s), 21:57:48–21:58:28 (132,783, 38 s), 21:58:28–21:59:56 (132,872, 86 s), 22:00:13–22:00:37 (132,913, 22 s), 22:01:03–22:01:53 (132,989, 48 s), 22:02:23–22:02:51 (133,046, 26 s), 22:03:06–22:04:20 (133,135, 72 s), 22:04:31–22:05:39 (133,214, 66 s) |
| 133,214–133,968 | 409 | 345 | Prepared E12 tables, verified analytical rates, started the independent unit check and derived the repeated risk comparison. Count each window once, trimming both endpoints and withholding all gaps. 22:05:57–22:06:47 (133,282, 48 s), 22:08:25–22:08:44 (133,399, 17 s), 22:11:02–22:11:38 (133,574, 34 s), 22:11:52–22:12:42 (133,637, 48 s), 22:12:50–22:13:40 (133,696, 48 s), 22:14:09–22:14:47 (133,762, 36 s), 22:15:00–22:16:37 (133,872, 95 s), 22:16:48–22:18:13 (133,968, 83 s) |
| 133,968–134,128 | 0 | 160 | Exclude the full increase across the handoff through the first paired checkpoint at 22:20:57. The work records leave the interruption boundaries uncertain. |
| 134,128–134,420 | 248 | 44 | Resumed E12, reconciled work intervals, checked source timing and the terminal exposure construction and varied the inversion range independently. Count each window once, trimming both endpoints and withholding all gaps. 22:20:57–22:22:21 (134,217, 82 s), 22:22:22–22:22:40 (134,235, 16 s), 22:22:51–22:23:26 (134,281, 33 s), 22:23:26–22:23:58 (134,313, 30 s), 22:24:12–22:24:38 (134,353, 24 s), 22:24:38–22:25:38 (134,413, 58 s), 22:25:38–22:25:45 (134,420, 5 s) |
| 134,420–134,972 | 460 | 92 | Finished the E12 derivations and verification notes, checked the wider forecast region and all four books at the terminal cutoff, and verified the shared calculator. Count each window once, trimming both endpoints and withholding all gaps. 22:25:59–22:26:45 (134,481, 44 s), 22:26:52–22:29:23 (134,638, 149 s), 22:29:30–22:30:12 (134,688, 40 s), 22:30:29–22:30:59 (134,734, 28 s), 22:30:59–22:31:55 (134,791, 54 s), 22:32:01–22:32:42 (134,837, 39 s), 22:32:49–22:33:47 (134,903, 56 s), 22:33:56–22:34:27 (134,942, 29 s), 22:34:34–22:34:57 (134,972, 21 s) |
| 134,972–135,360 | 301 | 87 | Derived and tested the Common taker fee cutoff, checked independent profile and headline reproduction, and verified the drafted E12 row against both outputs. Count each window once, trimming both endpoints and withholding all gaps. 22:35:07–22:36:14 (135,049, 65 s), 22:36:36–22:37:17 (135,113, 39 s), 22:37:29–22:37:53 (135,148, 22 s), 22:37:59–22:38:28 (135,183, 27 s), 22:38:39–22:39:34 (135,250, 53 s), 22:39:35–22:40:04 (135,279, 27 s), 22:40:13–22:40:44 (135,319, 29 s), 22:40:44–22:41:25 (135,360, 39 s) |
| 135,360–135,591 | 0 | 231 | Exclude the full increase across the handoff through the first paired checkpoint at 22:45:24. The work records leave the interruption boundaries uncertain. |
| 135,591–136,890 | 595 | 704 | Read E13 sources, implemented the anchored mark, compared executions, corrected timing boundaries and verified risk identities, distributions and timer effects. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 22:45:24–22:46:16 (135,646, 50 s), 22:50:58–22:52:35 (136,022, 95 s), 22:56:50–22:58:33 (136,377, 101 s), 22:58:33–23:00:16 (136,474, 97 s), 23:00:16–23:01:07 (136,528, 49 s), 23:03:36–23:05:17 (136,775, 94 s), 23:05:17–23:06:12 (136,824, 49 s), 23:06:12–23:07:14 (136,890, 60 s) |
| 136,890–137,304 | 0 | 414 | Exclude the full increase across the handoff through the first paired checkpoint at 23:13:48. The work records leave the interruption boundaries uncertain. |
| 137,304–137,598 | 236 | 58 | Rechecked E13 on reset, tested absolute expiry, wrote the strategy and reproduced all profiles and the Common comparison. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 23:13:48–23:14:37 (137,346, 42 s), 23:14:37–23:15:19 (137,394, 40 s), 23:16:07–23:16:51 (137,478, 42 s), 23:16:51–23:17:29 (137,516, 36 s), 23:17:29–23:18:04 (137,553, 33 s), 23:18:04–23:18:33 (137,581, 27 s), 23:18:33–23:18:51 (137,598, 16 s) |
| 137,598–138,518 | 322 | 598 | Pushed E13, read E14 sources, built the shared FIFO service, implemented the policy and started verification. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 23:18:51–23:20:10 (137,678, 77 s), 23:20:10–23:21:20 (137,755, 68 s), 23:28:50–23:30:28 (138,291, 96 s), 23:30:28–23:31:51 (138,386, 81 s) |
| 138,518–138,597 | 0 | 79 | Exclude the full increase across the handoff through the first paired checkpoint at 23:35:46. The work records leave the interruption boundaries uncertain. |
| 138,597–138,720 | 50 | 73 | Checked E14 trial completion and reconciled the continuation law with the calculator. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 23:36:59–23:37:59 (138,720, 50 s) |
| 138,720–138,820 | 0 | 100 | Exclude the full increase across the handoff through the first paired checkpoint at 23:39:29. The work records leave the interruption boundaries uncertain. |
| 138,820–139,337 | 429 | 88 | Verified the E14 recovery, FIFO service, cash and risk identities, price cells, paired timers, release timing, private receipt guards and return distributions. Wrote the service definition and regenerated the profiles. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 23:39:29–23:40:19 (138,870, 48 s), 23:40:19–23:40:52 (138,903, 31 s), 23:40:52–23:42:17 (138,979, 76 s), 23:42:17–23:42:46 (139,010, 27 s), 23:42:46–23:43:39 (139,051, 41 s), 23:43:39–23:44:21 (139,103, 40 s), 23:44:21–23:45:33 (139,171, 68 s), 23:46:26–23:48:06 (139,337, 98 s) |
| 139,337–140,136 | 329 | 470 | Completed E14 policy and profile, verified the repeated preference bounds, checked all eight cash channels and tested eligibility, decision times and fee thresholds. The final windows cross midnight into December 14. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 23:50:13–23:51:04 (139,510, 46 s), 23:51:04–23:52:10 (139,575, 64 s), 23:57:47–23:58:45 (139,965, 56 s), 23:58:45–23:59:30 (140,006, 41 s), 23:59:30–00:00:11 (140,053, 39 s), 00:00:11–00:00:52 (140,092, 39 s), 00:00:52–00:01:40 (140,136, 44 s) |
| 140,136–140,180 | 44 | 0 | Verified the staged catalogue diff, the independent rankings and Common headlines. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:01:40–00:02:26 (140,180, 44 s) |
| 140,180–140,242 | 0 | 62 | Exclude the full increase across the handoff through the first paired checkpoint at 00:03:21. The work records leave the interruption boundaries uncertain. |
| 140,242–140,329 | 73 | 14 | Verified E14 publication and read the E15 contract sources on December 14. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:03:21–00:03:48 (140,270, 25 s), 00:03:48–00:04:38 (140,329, 48 s) |
| 140,329–140,412 | 0 | 83 | Exclude the full increase across the handoff through the first paired checkpoint at 00:06:01. The work records leave the interruption boundaries uncertain. |
| 140,412–141,062 | 527 | 123 | Verified the goal, phase ledger and reset documents. Checked E15 contract sources, fee and date rules, implemented the policy and FIFO visit laws, and started histories and validation on eight markets. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:06:01–00:06:42 (140,448, 36 s), 00:06:42–00:07:42 (140,513, 58 s), 00:07:42–00:09:26 (140,617, 102 s), 00:09:26–00:10:24 (140,675, 56 s), 00:10:24–00:11:03 (140,702, 27 s), 00:11:03–00:12:07 (140,778, 62 s), 00:13:40–00:14:22 (140,913, 40 s), 00:14:22–00:14:53 (140,944, 29 s), 00:14:53–00:16:52 (141,062, 117 s) |
| 141,062–141,763 | 661 | 40 | Verified E15 projections, independent evidence, exposure, analytical claims and FIFO mode frontier. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:16:52–00:17:54 (141,124, 60 s), 00:17:54–00:18:26 (141,157, 30 s), 00:18:26–00:19:18 (141,209, 50 s), 00:19:18–00:20:14 (141,264, 54 s), 00:20:14–00:20:46 (141,296, 30 s), 00:20:46–00:21:38 (141,348, 50 s), 00:21:38–00:22:16 (141,386, 36 s), 00:22:16–00:23:00 (141,430, 42 s), 00:23:00–00:23:42 (141,473, 40 s), 00:23:42–00:24:40 (141,531, 56 s), 00:24:40–00:25:18 (141,569, 36 s), 00:25:18–00:25:58 (141,609, 38 s), 00:25:58–00:26:40 (141,640, 31 s), 00:26:40–00:27:37 (141,707, 55 s), 00:27:37–00:28:32 (141,763, 53 s) |
| 141,763–141,851 | 0 | 88 | Exclude the full increase across the handoff through the first paired checkpoint at 00:30:00. The work records leave the interruption boundaries uncertain. |
| 141,851–141,976 | 121 | 4 | Reread the specification, ledger, format, metrics and catalogue. Confirmed the 1,152 E15 histories and began checking the independent paths. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:30:00–00:30:33 (141,878, 27 s), 00:30:33–00:31:57 (141,964, 82 s), 00:31:57–00:32:16 (141,976, 12 s) |
| 141,976–142,422 | 209 | 237 | Tested Large-tick and Funding carry retries, reviewed timing and calibration and derived inventory, paid risk and mode switches for E15. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:32:16–00:33:23 (142,035, 59 s), 00:34:13–00:34:56 (142,131, 32 s), 00:37:31–00:37:54 (142,318, 21 s), 00:37:54–00:38:33 (142,353, 35 s), 00:38:33–00:39:03 (142,388, 28 s), 00:39:03–00:39:40 (142,422, 34 s) |
| 142,422–142,829 | 294 | 113 | Proved the preference region with funded spot alternatives, checked both return horizons and the funding variance decomposition, and verified the calculator and sources. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:39:40–00:40:41 (142,471, 49 s), 00:40:41–00:40:51 (142,493, 8 s), 00:40:51–00:41:23 (142,534, 30 s), 00:41:23–00:42:16 (142,577, 43 s), 00:42:16–00:42:41 (142,607, 23 s), 00:42:41–00:43:13 (142,644, 30 s), 00:44:19–00:44:51 (142,732, 30 s), 00:44:51–00:45:32 (142,771, 39 s), 00:45:32–00:45:58 (142,809, 24 s), 00:45:58–00:46:18 (142,829, 18 s) |
| 142,829–143,215 | 269 | 117 | Tested all local entry classes and committed-capital risk, aligned the physical model notation and prepared full profile reproduction and same-trade valuation checks. Exclude windows longer than 120 s or differing from local elapsed time by more than 12 s. Count each window once, trimming both endpoints and withholding all gaps. 00:47:07–00:47:53 (142,914, 44 s), 00:47:53–00:48:25 (142,944, 30 s), 00:48:25–00:49:26 (143,000, 56 s), 00:49:26–00:50:10 (143,040, 40 s), 00:50:10–00:50:29 (143,062, 17 s), 00:50:29–00:51:15 (143,112, 44 s), 00:51:15–00:51:57 (143,150, 38 s) |
| 143,215–143,593 | 0 | 378 | Withhold the full increase to the first paired reading after recovery at 00:59:18. Work through the handoff is unverified. |
| 143,593–143,881 | 215 | 73 | Completed the reset reread and reviewed the E15 sources, ledger and fee branches. Rebuilt the 600 profile cells and tested one-day Toxic maker gains. Started independent training and the fourfold retry after the compensated comparison missed. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 00:59:18–00:59:47 (143,634, 27 s), 00:59:47–01:00:19 (143,661, 27 s), 01:00:19–01:00:57 (143,694, 33 s), 01:00:57–01:01:22 (143,718, 23 s), 01:01:22–01:01:45 (143,750, 21 s), 01:02:27–01:03:15 (143,833, 46 s), 01:03:15–01:03:55 (143,881, 38 s) |
| 143,881–144,271 | 368 | 22 | Checked new training and holdout seeds, the two projection clocks, local entry choices, citation pages and the executable two-window comparison. Prepared E15 formal sections and independent verification of the expanded fit. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 01:03:55–01:04:29 (143,912, 31 s), 01:04:29–01:05:00 (143,942, 29 s), 01:05:00–01:05:47 (143,981, 39 s), 01:05:47–01:06:37 (144,041, 48 s), 01:06:37–01:07:34 (144,094, 53 s), 01:07:34–01:08:40 (144,161, 64 s), 01:08:40–01:09:29 (144,212, 47 s), 01:09:29–01:10:28 (144,271, 57 s) |
| 144,271–144,784 | 434 | 79 | Checked E15 fixed-band alternatives, prepared expanded-clock audits and derived the passive fee interval. Repriced the original executions, tested the same orders on all six isolated books and checked the independent integration results. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 01:10:28–01:11:24 (144,329, 54 s), 01:11:24–01:12:17 (144,373, 44 s), 01:12:17–01:13:30 (144,435, 62 s), 01:13:30–01:14:53 (144,514, 79 s), 01:14:53–01:15:41 (144,562, 46 s), 01:16:20–01:17:17 (144,661, 45 s), 01:17:17–01:18:02 (144,711, 43 s), 01:18:02–01:19:05 (144,784, 61 s) |
| 144,784–145,113 | 306 | 23 | Compared physical taker rates with both fitted samples and documented the Funding carry ranking uncertainty. Reconciled all 23 unchanged profiles, checked the one-day volume and fee equations and verified 223 closed-form comparisons and 30 citations. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 01:19:05–01:20:00 (144,836, 52 s), 01:20:00–01:20:34 (144,871, 32 s), 01:20:34–01:21:41 (144,943, 65 s), 01:21:41–01:22:33 (144,987, 44 s), 01:22:33–01:23:13 (145,030, 38 s), 01:23:13–01:23:47 (145,070, 32 s), 01:23:47–01:24:36 (145,113, 43 s) |
| 145,113–145,289 | 0 | 176 | Withhold the full increase to the first paired reading after recovery at 01:27:25. Work through the handoff is unverified. |
| 145,289–145,652 | 321 | 42 | On reset verified the phase ledger and required documents. Rebuilt the E15 Toxic maker projection, checked rate precision, fee and terminal accounting, and compared full days. Documented the rejected trial, prepared the revised tables and started the independent unit check and the new 96-day retry. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 01:27:25–01:27:59 (145,322, 32 s), 01:27:59–01:28:23 (145,348, 22 s), 01:28:23–01:29:05 (145,387, 39 s), 01:29:05–01:30:15 (145,449, 62 s), 01:30:15–01:31:18 (145,514, 61 s), 01:31:18–01:31:57 (145,543, 29 s), 01:31:57–01:32:55 (145,595, 52 s), 01:33:05–01:33:31 (145,652, 24 s) |
| 145,652–146,249 | 306 | 291 | Verified the E15 timing and first fee boundaries and compared the funded spot alternatives with imperfect sign information. Refit after whole-history deletions, checked the source of passive executions, and started independent backward verification of all fixed-start results. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 01:33:31–01:34:36 (145,716, 63 s), 01:34:36–01:35:30 (145,758, 42 s), 01:35:30–01:36:07 (145,795, 35 s), 01:36:43–01:37:17 (145,888, 32 s), 01:37:50–01:38:36 (145,948, 44 s), 01:41:44–01:42:15 (146,169, 24 s), 01:42:15–01:42:46 (146,201, 29 s), 01:42:46–01:43:25 (146,249, 37 s) |
| 146,249–146,535 | 0 | 286 | Withhold the full increase to the first paired reading after recovery at 01:48:09. Work through the handoff is unverified. |
| 146,535–146,773 | 220 | 18 | E15 reset and recovery. Verified source identities, reread the required files, reconciled passive fills on both cohorts and checked the slower IOC integral, backward recursion and whole-history errors. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 01:48:09–01:48:53 (146,579, 42 s), 01:48:53–01:49:22 (146,606, 27 s), 01:49:22–01:49:48 (146,632, 24 s), 01:49:48–01:50:20 (146,660, 28 s), 01:50:20–01:51:06 (146,716, 44 s), 01:51:06–01:51:26 (146,736, 18 s), 01:51:26–01:52:09 (146,773, 37 s) |
| 146,773–147,148 | 252 | 123 | E15 checks of fee and fill attribution, delayed reports and entry controls, independent trial receipts, matched clock windows and split-sample tail calculations. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 01:52:09–01:52:42 (146,805, 31 s), 01:52:42–01:53:37 (146,854, 49 s), 01:53:37–01:54:22 (146,894, 40 s), 01:54:22–01:55:01 (146,943, 37 s), 01:55:01–01:55:41 (146,992, 38 s), 01:57:19–01:58:04 (147,134, 43 s), 01:58:04–01:58:25 (147,148, 14 s) |
| 147,148–147,543 | 140 | 255 | E15 analysis of operating fee limits and inventory. Checked four refits of the loss law, direct integration of changing order limits, rare fills against actual executions, and variance on the payment calendar. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 02:00:40–02:01:42 (147,343, 60 s), 02:01:42–02:02:13 (147,374, 29 s), 02:04:10–02:04:33 (147,513, 21 s), 02:04:33–02:05:06 (147,543, 30 s) |
| 147,543–148,021 | 238 | 240 | E15 cross-checks of fee-limit scaling, conditional funding and the eigenvalue expansion, matched horizon comparisons in all modes, and independent verification of daily transforms and lower-tail rank intervals. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 02:06:53–02:07:37 (147,707, 42 s), 02:08:04–02:08:32 (147,748, 26 s), 02:08:32–02:09:08 (147,782, 34 s), 02:09:08–02:09:55 (147,834, 45 s), 02:09:55–02:10:36 (147,875, 39 s), 02:10:36–02:11:02 (147,902, 24 s), 02:12:32–02:13:02 (148,021, 28 s) |
| 148,021–148,192 | 0 | 171 | Withhold the full increase to the first paired reading after recovery at 02:15:51. Work through the handoff is unverified. |
| 148,192–148,505 | 136 | 177 | After reset verified the goal and E14 publication, reread the required documents, reconciled E15 histories and expiry changes, and computed the first order-delay boundaries. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 02:15:51–02:16:25 (148,228, 32 s), 02:16:25–02:16:55 (148,262, 28 s), 02:18:27–02:18:47 (148,365, 12 s), 02:18:47–02:19:25 (148,409, 36 s), 02:20:33–02:21:03 (148,505, 28 s) |
| 148,505–149,035 | 377 | 153 | Derived E15 taker execution-delay limits, checked all 5,244 timings against the physical error bound, compared fixed-start cumulants with an independent transform and began checking the distribution shift. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 02:21:03–02:21:43 (148,540, 35 s), 02:22:46–02:23:45 (148,659, 49 s), 02:23:45–02:24:24 (148,697, 37 s), 02:24:24–02:25:16 (148,755, 50 s), 02:25:16–02:25:57 (148,801, 39 s), 02:25:57–02:26:38 (148,848, 39 s), 02:27:39–02:28:08 (148,920, 27 s), 02:28:08–02:29:05 (148,988, 55 s), 02:29:05–02:29:53 (149,035, 46 s) |
| 149,035–149,307 | 0 | 272 | Withhold the full increase to the first paired reading after recovery at 02:34:22. Work through the handoff is unverified. |
| 149,307–149,630 | 236 | 87 | After reset, checked E15 against the required files, validated the revised Toxic maker on the independent 96 days, reconciled 600 cells and tested the direct return and loss calculations. Count concurrent work once. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 02:34:22–02:34:51 (149,334, 27 s), 02:34:51–02:35:30 (149,372, 37 s), 02:35:30–02:36:03 (149,404, 31 s), 02:36:03–02:36:39 (149,434, 30 s), 02:36:39–02:37:00 (149,464, 19 s), 02:37:00–02:37:43 (149,497, 33 s), 02:38:38–02:38:53 (149,571, 11 s), 02:38:53–02:39:15 (149,593, 20 s), 02:39:15–02:39:38 (149,620, 21 s), 02:39:38–02:39:47 (149,630, 7 s) |
| 149,630–150,218 | 457 | 131 | E15 direct integration checks covered both return horizons, full loss and drawdown exponents and three price-law sensitivities. The revised day evidence, 90 short and hourly comparisons and the document checks were reconciled. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 02:39:47–02:40:09 (149,654, 20 s), 02:40:09–02:40:58 (149,701, 47 s), 02:40:58–02:41:17 (149,710, 9 s), 02:41:17–02:42:08 (149,770, 49 s), 02:42:08–02:42:44 (149,794, 24 s), 02:42:44–02:43:05 (149,826, 19 s), 02:43:05–02:43:22 (149,837, 11 s), 02:43:22–02:43:52 (149,874, 28 s), 02:43:52–02:44:23 (149,897, 23 s), 02:44:23–02:44:45 (149,924, 20 s), 02:44:45–02:45:35 (149,971, 47 s), 02:45:35–02:46:20 (150,021, 43 s), 02:46:20–02:46:44 (150,043, 22 s), 02:46:44–02:47:10 (150,066, 23 s), 02:47:10–02:47:46 (150,106, 34 s), 02:48:46–02:49:17 (150,197, 20 s), 02:49:17–02:49:37 (150,218, 18 s) |
| 150,218–150,651 | 0 | 433 | Withhold the full increase to the first paired reading after recovery at 02:56:47. Work through the handoff is unverified. |
| 150,651–150,948 | 264 | 33 | After reset, reread the specification and required files, checked E15 execution and timing evidence, reconciled the Common incentive history and verified the regenerated profiles and catalogue. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 02:56:47–02:57:24 (150,687, 35 s), 02:57:24–02:57:50 (150,712, 24 s), 02:57:50–02:58:25 (150,749, 33 s), 02:58:25–02:58:52 (150,778, 25 s), 02:58:52–02:59:25 (150,801, 23 s), 02:59:25–02:59:57 (150,841, 30 s), 02:59:57–03:00:25 (150,866, 25 s), 03:00:25–03:00:57 (150,898, 30 s), 03:00:57–03:01:24 (150,934, 25 s), 03:01:24–03:01:47 (150,948, 14 s) |
| 150,948–151,621 | 341 | 332 | Published E15 and verified its push. For E16, checked references and the risk constraint, implemented the mark history and sizing, ran the physical and order-level checks and reconciled both FIFO comparisons. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 03:01:47–03:02:18 (150,984, 29 s), 03:02:18–03:03:04 (151,027, 43 s), 03:03:04–03:03:46 (151,061, 34 s), 03:05:56–03:06:49 (151,221, 51 s), 03:08:56–03:09:35 (151,396, 33 s), 03:09:35–03:10:06 (151,437, 29 s), 03:10:06–03:10:20 (151,458, 12 s), 03:10:20–03:10:53 (151,486, 28 s), 03:11:26–03:12:24 (151,564, 56 s), 03:12:31–03:12:49 (151,602, 7 s), 03:12:49–03:13:13 (151,621, 19 s) |
| 151,621–152,014 | 0 | 393 | Withhold the full increase to the first paired reading after recovery at 03:19:27. Work through the handoff is unverified. |
| 152,014–152,238 | 196 | 28 | Reset reading, E16 allowance and preference checks, contour precision and sparse Jump-prone state diagnosis. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 03:19:27–03:20:13 (152,056, 42 s), 03:20:13–03:20:46 (152,092, 31 s), 03:20:46–03:21:39 (152,139, 47 s), 03:21:39–03:22:09 (152,168, 28 s), 03:22:09–03:22:35 (152,206, 24 s), 03:22:35–03:23:06 (152,230, 24 s) |
| 152,238–152,628 | 267 | 123 | Resolved the small fourth cumulant on Calm and calibrated the Jump-prone taker on eleven states. Checked all 24 short trials and the two physical terminal sizes, implemented the profile definitions, tested policy timing under load and specified both FIFO experiments. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 03:23:34–03:24:10 (152,286, 34 s), 03:24:10–03:24:38 (152,322, 26 s), 03:25:30–03:25:50 (152,381, 18 s), 03:25:50–03:26:12 (152,412, 20 s), 03:26:12–03:26:41 (152,443, 27 s), 03:26:41–03:27:29 (152,487, 44 s), 03:27:49–03:28:23 (152,554, 32 s), 03:28:23–03:28:41 (152,563, 9 s), 03:28:41–03:29:03 (152,583, 20 s), 03:29:03–03:29:29 (152,608, 24 s), 03:29:29–03:29:44 (152,628, 13 s) |
| 152,628–153,336 | 584 | 124 | Checked the exact paired cash and risk frontiers, diagnosed the Slow block one-hour failure, refitted on 192 paths and validated fresh starts. Reconciled all 72 physical checks, Common tier payments and the rare one-lot mark event. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 03:29:44–03:30:32 (152,683, 46 s), 03:30:32–03:31:17 (152,728, 43 s), 03:31:17–03:31:57 (152,758, 30 s), 03:31:57–03:32:14 (152,774, 15 s), 03:32:14–03:32:35 (152,797, 19 s), 03:32:35–03:33:23 (152,846, 46 s), 03:33:23–03:33:51 (152,872, 26 s), 03:33:51–03:34:17 (152,897, 24 s), 03:34:17–03:34:46 (152,928, 27 s), 03:34:46–03:35:17 (152,958, 29 s), 03:35:17–03:35:49 (152,985, 27 s), 03:36:26–03:36:54 (153,057, 26 s), 03:37:30–03:38:01 (153,121, 29 s), 03:38:01–03:38:32 (153,147, 26 s), 03:38:32–03:39:13 (153,189, 39 s), 03:39:13–03:39:53 (153,224, 35 s), 03:39:53–03:40:13 (153,245, 18 s), 03:40:13–03:41:08 (153,310, 53 s), 03:41:08–03:41:36 (153,336, 26 s) |
| 153,336–153,705 | 0 | 369 | Withhold the full increase to the first paired reading after recovery at 03:47:39. Work through the handoff is unverified. |
| 153,705–153,880 | 164 | 11 | E16 reset. Reconcile the source files and active jobs, review the cash tests and prepare a passive execution audit. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 03:47:39–03:48:13 (153,740, 32 s), 03:48:13–03:48:38 (153,763, 23 s), 03:48:38–03:49:01 (153,781, 18 s), 03:49:01–03:49:44 (153,826, 41 s), 03:49:44–03:50:36 (153,880, 50 s) |
| 153,880–154,262 | 323 | 59 | E16. Audit both maker cohorts by execution event, check the allowance integration and the infeasible exposure constraints, and start an independent precision study. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 03:50:36–03:51:41 (153,943, 63 s), 03:51:41–03:52:06 (153,966, 23 s), 03:52:06–03:52:40 (153,998, 32 s), 03:52:40–03:53:33 (154,056, 51 s), 03:53:33–03:54:11 (154,094, 36 s), 03:54:11–03:54:46 (154,129, 33 s), 03:54:46–03:55:28 (154,159, 30 s), 03:55:28–03:56:30 (154,214, 55 s) |
| 154,262–155,033 | 619 | 152 | E16. Validate revised Jump-prone maker training and the fresh day distribution, verify all 600 profile cells and rerun the decision benchmark. Begin the external strategy check and derive the first IOC test. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 03:57:00–03:57:42 (154,312, 40 s), 03:57:42–03:58:29 (154,360, 45 s), 03:58:29–03:59:11 (154,402, 40 s), 03:59:11–04:00:00 (154,446, 44 s), 04:00:00–04:00:36 (154,487, 34 s), 04:00:36–04:01:17 (154,528, 39 s), 04:01:17–04:02:14 (154,579, 51 s), 04:02:14–04:03:23 (154,647, 67 s), 04:03:23–04:04:00 (154,691, 35 s), 04:04:00–04:04:34 (154,717, 26 s), 04:04:34–04:05:03 (154,745, 27 s), 04:05:03–04:05:49 (154,789, 44 s), 04:06:50–04:07:43 (154,875, 51 s), 04:07:43–04:08:46 (154,950, 61 s), 04:09:25–04:09:42 (155,033, 15 s) |
| 155,033–155,445 | 0 | 412 | Withhold the full increase to the first paired reading after recovery at 04:16:37. Work through the handoff is unverified. |
| 155,445–155,535 | 82 | 8 | E16 reset. Verified the active goal, reread the phase ledger, specification, format and catalogue, and reconciled the first independently rebuilt case. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 04:16:37–04:17:05 (155,473, 26 s), 04:17:05–04:17:36 (155,504, 29 s), 04:17:36–04:18:04 (155,534, 26 s), 04:18:04–04:18:11 (155,535, 1 s) |
| 155,535–155,989 | 324 | 130 | E16. Verified both first-order probability integrals and physical execution branches, checked the updated framework and timing evidence, reproduced the Common cases, measured basis sensitivity and derived stationary inventory flows. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 04:18:11–04:18:40 (155,559, 24 s), 04:18:40–04:19:31 (155,615, 49 s), 04:19:31–04:20:10 (155,651, 36 s), 04:20:10–04:20:39 (155,681, 27 s), 04:21:22–04:21:45 (155,743, 21 s), 04:21:45–04:22:22 (155,776, 33 s), 04:22:22–04:22:47 (155,793, 17 s), 04:23:37–04:24:07 (155,890, 28 s), 04:24:07–04:25:22 (155,959, 69 s), 04:25:22–04:25:44 (155,989, 20 s) |
| 155,989–156,628 | 342 | 297 | E16. Derived the limiting inventory and duration ranges, checked the tick integrals and exposure balances independently, verified the documentation and bounded the execution costs near the inactivity fee. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 04:27:02–04:27:55 (156,109, 43 s), 04:27:55–04:28:20 (156,143, 23 s), 04:28:20–04:28:57 (156,184, 35 s), 04:30:11–04:30:42 (156,286, 29 s), 04:30:42–04:31:13 (156,324, 29 s), 04:31:13–04:32:00 (156,359, 35 s), 04:32:00–04:32:30 (156,388, 28 s), 04:33:27–04:34:26 (156,510, 57 s), 04:34:26–04:35:01 (156,547, 33 s), 04:35:01–04:35:29 (156,580, 26 s), 04:36:17–04:36:23 (156,628, 4 s) |
| 156,628–156,846 | 0 | 218 | Withhold the full increase to the first paired reading after recovery at 04:40:00. Work through the handoff is unverified. |
| 156,846–157,011 | 147 | 18 | E16 reset. Verified the active goal, reread the required files and checked the independent receipts through 20 market and mode cases. Reviewed the single-customer loss calculation. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 04:40:00–04:40:33 (156,877, 31 s), 04:40:33–04:40:52 (156,900, 17 s), 04:40:52–04:41:34 (156,935, 35 s), 04:41:34–04:42:16 (156,969, 34 s), 04:42:16–04:42:40 (157,003, 22 s), 04:42:40–04:42:57 (157,011, 8 s) |
| 157,011–157,607 | 211 | 385 | E16. Replayed the paid sizing comparison under forecast errors, checked all 600 independently rebuilt cells, derived the two-mesh depth conditions and computed conditional price and volume bounds. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 04:42:57–04:43:53 (157,076, 54 s), 04:43:53–04:44:17 (157,094, 18 s), 04:44:17–04:44:54 (157,140, 35 s), 04:44:54–04:45:40 (157,179, 39 s), 04:45:40–04:46:17 (157,210, 31 s), 04:46:17–04:46:53 (157,253, 34 s) |
| 157,607–158,316 | 416 | 293 | E16. Verified five depth conditions on both markets, checked the last fee limits by two independent integrations and tested the five-position holding risk and funding variance formulas against high-precision solves. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 04:52:36–04:53:56 (157,686, 78 s), 04:53:56–04:54:31 (157,710, 24 s), 04:54:31–04:55:04 (157,744, 31 s), 04:55:04–04:55:39 (157,780, 33 s), 04:55:39–04:56:02 (157,813, 21 s), 04:57:27–04:58:05 (157,930, 36 s), 04:58:05–04:58:31 (157,962, 24 s), 04:59:02–04:59:30 (158,010, 26 s), 04:59:30–04:59:56 (158,039, 24 s), 04:59:56–05:00:25 (158,056, 17 s), 05:00:25–05:01:20 (158,099, 43 s), 05:01:47–05:02:12 (158,172, 23 s), 05:03:32–05:04:10 (158,301, 36 s). Exclude 05:04:10–05:04:25 in full because it included a check of the running command. |
| 158,316–158,656 | 0 | 340 | Withhold the full increase to the first paired reading after recovery at 05:10:11. Work through the handoff is unverified. |
| 158,656–158,772 | 109 | 7 | E16 reset. Verified the active goal and working tree, reread the required files, reconciled the 600 cells and traced the wallet and order rules. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:10:11–05:10:42 (158,690, 29 s), 05:10:42–05:10:55 (158,703, 11 s), 05:10:55–05:11:27 (158,731, 28 s), 05:11:27–05:11:50 (158,752, 21 s), 05:11:50–05:12:12 (158,772, 20 s) |
| 158,772–159,100 | 171 | 157 | E16. Checked collateral on 384 simulated histories, replayed the two sides of each threshold, verified the 5,885 rejected orders and the FIFO charge times and reconciled the independent profile with the published tables. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:12:12–05:13:09 (158,819, 47 s), 05:13:41–05:14:04 (158,885, 19 s), 05:15:01–05:15:32 (158,982, 29 s), 05:16:15–05:16:42 (159,040, 25 s), 05:16:42–05:17:03 (159,068, 19 s), 05:17:03–05:17:39 (159,100, 32 s) |
| 159,100–159,184 | 61 | 23 | E16. Verified 1,248 budget and order cases, reconciled both calculator commands with the stored tables and checked the drafted row, source links and decision timings. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:17:39–05:18:15 (159,126, 26 s), 05:18:15–05:18:46 (159,169, 29 s), 05:18:46–05:18:54 (159,184, 6 s) |
| 159,184–159,410 | 0 | 226 | Withhold the full increase to the first paired reading after recovery at 05:22:45. Work through the handoff is unverified. |
| 159,410–159,608 | 126 | 72 | E17 reset. Verified the active goal and phase ledger, reread the required documents, checked the source and service contracts and specified the timing of the two offsets. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:23:52–05:24:30 (159,506, 28 s), 05:24:30–05:26:10 (159,608, 98 s) |
| 159,608–160,097 | 149 | 340 | E17. Checked printed sign and latency formulas, derived consecutive-pair covariance, solved three mode comparisons and implemented the side rule and price guard. Replayed all nine active cases and measured the full Costly immediacy return distribution. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:28:17–05:29:06 (159,780, 47 s), 05:29:06–05:29:58 (159,824, 44 s), 05:29:58–05:31:02 (159,882, 58 s) |
| 160,097–160,618 | 63 | 458 | E17. Derived and verified the conditional cash reduction and calendar regressions, tested all active profiles and compared 174 exact identities against the shared engine. Exclude unmeasured verification and result collection. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:37:00–05:38:12 (160,324, 63 s) |
| 160,618–160,994 | 314 | 62 | E17. Documented the four-slot FIFO market, consecutive-gain and convexity proofs, checked 18 return laws and the rival control menus, and reconciled the timer and decision tests. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:43:43–05:44:42 (160,723, 57 s), 05:44:42–05:45:38 (160,772, 49 s), 05:45:38–05:46:28 (160,828, 48 s), 05:46:28–05:47:31 (160,890, 61 s), 05:47:31–05:49:02 (160,984, 89 s), 05:49:02–05:49:18 (160,994, 10 s) |
| 160,994–161,183 | 0 | 189 | Withhold the full increase to the first paired reading after recovery at 05:52:17. Work through the handoff is unverified. |
| 161,183–161,323 | 123 | 17 | E17 reset. Verified the active goal and publication, reread the specification and required files, and compared the draft with the feed, cash, timing and exposure calculations. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:52:17–05:52:41 (161,212, 22 s), 05:52:41–05:52:59 (161,227, 15 s), 05:52:59–05:53:37 (161,264, 36 s), 05:53:37–05:53:59 (161,276, 12 s), 05:53:59–05:54:31 (161,315, 30 s), 05:54:31–05:54:45 (161,323, 8 s) |
| 161,323–161,532 | 115 | 94 | E17. Resolved the public score, fee and capacity notation, assembled the three profiles, and verified the planned and drafted versions. Reconciled all 297 fixed-start comparisons, mode rankings, links and calculator checks. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:54:45–05:55:22 (161,353, 30 s), 05:55:53–05:56:23 (161,419, 21 s), 05:56:23–05:57:05 (161,456, 37 s), 05:57:05–05:57:21 (161,476, 14 s), 05:57:47–05:58:02 (161,532, 13 s) |
| 161,532–162,662 | 355 | 775 | E18 reset. Reviewed the sources, reread the specification and required files, traced actual sweep and renewal orders, and derived signal thresholds and three mode regions. Exclude all handoff and unverified intervals. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 05:58:02–05:58:25 (161,556, 21 s), 05:58:25–05:59:07 (161,590, 34 s), 05:59:07–05:59:42 (161,626, 33 s), 06:00:53–06:01:11 (161,705, 16 s), 06:11:27–06:11:44 (162,352, 15 s), 06:11:44–06:12:06 (162,372, 20 s), 06:12:06–06:12:27 (162,393, 19 s), 06:12:27–06:12:51 (162,412, 19 s), 06:12:51–06:13:07 (162,422, 10 s), 06:13:07–06:13:34 (162,450, 25 s), 06:13:34–06:13:49 (162,465, 13 s), 06:13:49–06:14:16 (162,491, 25 s), 06:14:16–06:14:37 (162,507, 16 s), 06:14:37–06:15:21 (162,558, 42 s), 06:15:21–06:15:54 (162,588, 30 s), 06:15:54–06:16:13 (162,617, 17 s) |
| 162,662–163,135 | 394 | 79 | E18. Implemented the shared sweep service and signal policy, verified all fixed starts and the independent return distributions, and corrected report handling and decimal ties. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 06:17:01–06:18:13 (162,737, 70 s), 06:18:13–06:19:04 (162,785, 48 s), 06:19:04–06:19:40 (162,824, 34 s), 06:20:02–06:20:58 (162,896, 54 s), 06:20:58–06:21:44 (162,932, 36 s), 06:22:00–06:22:33 (162,999, 31 s), 06:22:33–06:22:59 (163,025, 24 s), 06:22:59–06:23:55 (163,076, 51 s), 06:23:55–06:24:31 (163,117, 34 s), 06:24:31–06:24:45 (163,135, 12 s) |
| 163,135–163,579 | 419 | 25 | E18. Verified 264 formula comparisons, the revised callback and scaled grids, the independent rival and fee bounds, and all 33 profiles. Wrote the derivations and reproduced the planned and drafted catalogue results. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 06:24:45–06:25:29 (163,173, 38 s), 06:25:29–06:26:02 (163,205, 31 s), 06:26:02–06:26:40 (163,245, 36 s), 06:26:40–06:27:30 (163,295, 48 s), 06:27:30–06:28:17 (163,341, 45 s), 06:28:17–06:28:56 (163,378, 37 s), 06:28:56–06:29:49 (163,431, 51 s), 06:29:49–06:30:34 (163,477, 43 s), 06:30:34–06:31:06 (163,503, 26 s), 06:31:06–06:31:35 (163,537, 27 s), 06:31:35–06:32:08 (163,567, 30 s), 06:32:08–06:32:17 (163,579, 7 s) |
| 163,579–163,733 | 0 | 154 | Withhold the full increase to the first paired reading after recovery at 06:35:43. Work through the handoff is unverified. |
| 163,733–164,089 | 217 | 139 | E19 reset. Rechecked the goal, phase ledger and required documents, verified participation, principal and FIFO sources and clarified which E18 sale predicts news. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 06:35:58–06:36:18 (163,820, 16 s), 06:36:18–06:36:47 (163,852, 27 s), 06:37:41–06:37:57 (163,920, 14 s), 06:37:57–06:38:18 (163,940, 19 s), 06:38:18–06:38:48 (163,972, 28 s), 06:38:48–06:39:43 (164,025, 53 s), 06:39:43–06:40:05 (164,045, 20 s), 06:40:05–06:40:47 (164,089, 40 s) |
| 164,089–164,559 | 266 | 204 | E18 and E19. Retested decision timing, verified publication and derived release quantities, cash, mode comparisons and an independent shortfall bound. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 06:40:47–06:41:06 (164,107, 17 s), 06:41:06–06:41:54 (164,157, 46 s), 06:41:54–06:42:02 (164,173, 6 s), 06:42:26–06:42:57 (164,208, 26 s), 06:43:31–06:43:55 (164,262, 22 s), 06:43:55–06:44:46 (164,325, 49 s), 06:45:29–06:46:26 (164,415, 55 s), 06:48:04–06:48:28 (164,535, 22 s), 06:48:28–06:48:53 (164,559, 23 s) |
| 164,559–164,928 | 0 | 369 | Withhold the full increase to the first paired reading after recovery at 06:56:03. Work through the handoff is unverified. |
| 164,928–165,206 | 163 | 115 | E19 reset. Verified the native goal and files, reread the specification and recovery documents, traced the actual partial-fill and delayed report histories and corrected rounding of the marked price on decimal grids. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 06:56:29–06:56:48 (165,051, 15 s), 06:56:48–06:57:36 (165,100, 46 s), 06:57:36–06:58:05 (165,131, 27 s), 06:58:05–06:58:29 (165,143, 12 s), 06:58:29–06:59:43 (165,206, 63 s) |
| 165,206–165,709 | 161 | 342 | E19. Reconciled slice and ticket histories, checked scaled prices and malformed bundles, implemented the three profiles and verified 304 formula comparisons, 297 fixed-start tests and the independently calculated returns. Exclude unmeasured checks. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:00:13–07:00:32 (165,271, 8 s), 07:00:32–07:00:59 (165,296, 25 s), 07:01:34–07:02:09 (165,380, 33 s), 07:03:31–07:04:20 (165,510, 47 s), 07:06:44–07:07:20 (165,679, 24 s), 07:07:20–07:07:46 (165,709, 24 s) |
| 165,709–166,466 | 331 | 426 | E19. Checked consecutive services and the shortfall comparison, wrote the entry and derivations, diagnosed wall-time overruns and verified the calculator output. Withhold the full interval from native 166,263 through 166,429 including timed checks. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:07:46–07:08:12 (165,742, 24 s), 07:08:12–07:08:50 (165,781, 36 s), 07:10:07–07:11:00 (165,911, 51 s), 07:13:00–07:13:24 (166,045, 15 s), 07:13:24–07:14:28 (166,119, 62 s), 07:14:28–07:15:07 (166,157, 37 s), 07:15:07–07:15:45 (166,196, 36 s), 07:15:45–07:16:09 (166,220, 22 s), 07:16:09–07:16:38 (166,237, 17 s), 07:19:50–07:20:23 (166,466, 31 s) |
| 166,466–166,542 | 0 | 76 | Withhold the full increase to the first paired reading after recovery at 07:21:39. Work through the handoff is unverified. |
| 166,542–166,689 | 75 | 72 | E20 reset after E19 publication. Verified clean synchronization, reread the block and full-size instruction sources, checked prior strategy comparisons, the protected execution logic and the distinction between announced demand and actual fills. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:21:39–07:22:07 (166,570, 26 s), 07:22:07–07:22:35 (166,599, 26 s), 07:22:35–07:23:07 (166,622, 23 s) |
| 166,689–167,431 | 0 | 742 | Withhold the full increase to the first paired reading after recovery at 07:36:24. Work through the handoff is unverified. |
| 167,431–167,629 | 153 | 45 | E20 reset. Verified goal identity and cumulative accounting, reread the strategy requirements, traced whole-order execution and tested both endpoints of the early size law. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:36:24–07:36:55 (167,459, 28 s), 07:36:55–07:38:21 (167,539, 80 s), 07:38:21–07:38:47 (167,563, 24 s), 07:39:38–07:40:01 (167,629, 21 s) |
| 167,629–168,036 | 139 | 268 | E20. Checked the fee and date contracts, implemented the conditional lot allocation and matched all 432 physical paths to independent cash, price and holding records. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:40:37–07:41:40 (167,720, 61 s), 07:44:39–07:45:59 (167,985, 78 s) |
| 168,036–168,224 | 44 | 144 | E20. Computed conditional return moments, fee breaks and calendar exposure. Verified the E19 regression and identical profile. Exclude 168,108 to 168,182 including result collection. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:46:35–07:47:21 (168,091, 44 s) |
| 168,224–168,529 | 215 | 90 | E20. Derived the three profile tables, tightened report and print checks, removed zero-mass keys beyond reachable inventory and compared 297 fixed-start statistics. Recorded the timing overrun and checked thread compute independently. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:49:33–07:50:04 (168,254, 29 s), 07:50:40–07:51:10 (168,301, 28 s), 07:51:10–07:51:28 (168,321, 16 s), 07:51:59–07:52:17 (168,382, 12 s), 07:52:17–07:52:48 (168,419, 29 s), 07:52:48–07:53:24 (168,455, 34 s), 07:53:24–07:53:43 (168,474, 17 s), 07:53:43–07:54:01 (168,482, 8 s), 07:54:01–07:54:45 (168,529, 42 s) |
| 168,529–168,856 | 254 | 73 | E20. Defined the scheduled market, conditional cash, finite returns and exposure law. Verified the corrected receipt check on fractional timers, scaled grids and consecutive accounts. Reconciled fee limits and the rival action proof. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 07:54:45–07:55:04 (168,536, 7 s), 07:55:04–07:55:34 (168,571, 28 s), 07:56:05–07:56:28 (168,639, 21 s), 07:56:28–07:57:27 (168,698, 57 s), 07:57:27–07:58:27 (168,758, 58 s), 07:58:27–07:58:34 (168,765, 5 s), 07:58:34–07:59:28 (168,819, 52 s), 07:59:28–07:59:48 (168,829, 10 s), 07:59:48–08:00:06 (168,856, 16 s) |
| 168,856–169,209 | 274 | 79 | E20. Wrote and verified the strategy and preference region, tested clock boundaries and generated the three tables and Common comparison. The planned strategy check passed all seven formula families. Use only consecutive active checkpoints within 120 seconds and at most 12 seconds apart in elapsed duration. Trim both local endpoints, cap at native duration and withhold every gap. 08:00:06–08:00:38 (168,889, 30 s), 08:00:38–08:01:21 (168,932, 41 s), 08:01:21–08:02:27 (168,998, 64 s), 08:02:27–08:02:52 (169,016, 18 s), 08:02:52–08:03:18 (169,049, 24 s), 08:03:18–08:04:13 (169,104, 53 s), 08:04:13–08:04:52 (169,143, 37 s), 08:04:52–08:05:00 (169,151, 6 s), 08:05:58–08:06:06 (169,209, 1 s) |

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

At native 63,605 the cumulative counter was 75,126. Phase 3 had 37,604 credited seconds (63,605 − 21,779 − 4,222).

At native 64,306 the cumulative counter was 75,827. Phase 3 had 38,303 credited seconds (64,306 − 21,779 − 4,224).

At native 64,634 the cumulative counter was 76,155. Phase 3 had 38,303 credited seconds (64,634 − 21,779 − 4,552).

At native 65,243 the cumulative counter was 76,764. Phase 3 had 38,910 credited seconds (65,243 − 21,779 − 4,554).

At native 65,916 the cumulative counter was 77,437. Phase 3 had 39,581 credited seconds (65,916 − 21,779 − 4,556).

At native 66,790 the cumulative counter was 78,311. Phase 3 had 40,453 credited seconds (66,790 − 21,779 − 4,558).

At native 67,329 the cumulative counter was 78,850. Phase 3 had 40,635 credited seconds (67,329 − 21,779 − 4,915).

At native 68,097 the cumulative counter was 79,618. Phase 3 had 41,388 credited seconds (68,097 − 21,779 − 4,930).

At native 68,501 the cumulative counter was 80,022. Phase 3 had 41,790 credited seconds (68,501 − 21,779 − 4,932).

At native 69,106 the cumulative counter was 80,627. Phase 3 had 42,391 credited seconds (69,106 − 21,779 − 4,936).

At native 70,012 the cumulative counter was 81,533. Phase 3 had 43,293 credited seconds (70,012 − 21,779 − 4,940).

At native 70,550 the cumulative counter was 82,071. Phase 3 had 43,829 credited seconds (70,550 − 21,779 − 4,942).

At native 71,086 the cumulative counter was 82,607. Phase 3 had 44,363 credited seconds (71,086 − 21,779 − 4,944).

At native 71,757 the cumulative counter was 83,278. Phase 3 had 45,030 credited seconds (71,757 − 21,779 − 4,948).

At native 72,210 the cumulative counter was 83,731. Phase 3 had 45,480 credited seconds (72,210 − 21,779 − 4,951).

At native 72,705 the cumulative counter was 84,226. Phase 3 had 45,973 credited seconds (72,705 − 21,779 − 4,953).

At native 73,027 the cumulative counter was 84,548. Phase 3 had 46,289 credited seconds (73,027 − 21,779 − 4,959).

At native 73,326 the cumulative counter was 84,847. Phase 3 had 46,508 credited seconds (73,326 − 21,779 − 5,039).

At native 73,680 the cumulative counter was 85,201. Phase 3 had 46,837 credited seconds (73,680 − 21,779 − 5,064).

At native 74,336 the cumulative counter was 85,857. Phase 3 had 47,465 credited seconds (74,336 − 21,779 − 5,092).

At native 74,896 the cumulative counter was 86,417. Phase 3 had 47,995 credited seconds (74,896 − 21,779 − 5,122).

At native 75,715 the cumulative counter was 87,236. Phase 3 had 48,752 credited seconds (75,715 − 21,779 − 5,184).

At native 76,295 the cumulative counter was 87,816. Phase 3 had 49,275 credited seconds (76,295 − 21,779 − 5,241).

At native 77,168 the cumulative counter was 88,689. Phase 3 had 50,033 credited seconds (77,168 − 21,779 − 5,356).

At native 77,696 the cumulative counter was 89,217. Phase 3 had 50,498 credited seconds (77,696 − 21,779 − 5,419).

At native 78,444 the cumulative counter was 89,965. Phase 3 had 51,203 credited seconds (78,444 − 21,779 − 5,462).

At native 78,815 the cumulative counter was 90,336. Phase 3 had 51,477 credited seconds (78,815 − 21,779 − 5,559).

At native 79,124 the cumulative counter was 90,645. Phase 3 had 51,704 credited seconds (79,124 − 21,779 − 5,641).

At native 79,773 the cumulative counter was 91,294. Phase 3 had 52,230 credited seconds (79,773 − 21,779 − 5,764).

At native 79,956 the cumulative counter was 91,477. Phase 3 had 52,347 credited seconds (79,956 − 21,779 − 5,830).

At native 80,548 the cumulative counter was 92,069. Phase 3 had 52,765 credited seconds (80,548 − 21,779 − 6,004).

At native 81,145 the cumulative counter was 92,666. Phase 3 had 53,360 credited seconds (81,145 − 21,779 − 6,006).

At native 81,719 the cumulative counter was 93,240. Phase 3 had 53,930 credited seconds (81,719 − 21,779 − 6,010).

At native 82,403 the cumulative counter was 93,924. Phase 3 had 54,612 credited seconds (82,403 − 21,779 − 6,012).

At native 82,802 the cumulative counter was 94,323. Phase 3 had 55,003 credited seconds (82,802 − 21,779 − 6,020).

At native 83,344 the cumulative counter was 94,865. Phase 3 had 55,543 credited seconds (83,344 − 21,779 − 6,022).

At native 83,870 the cumulative counter was 95,391. Phase 3 had 56,057 credited seconds (83,870 − 21,779 − 6,034).

At native 84,382 the cumulative counter was 95,903. Phase 3 had 56,558 credited seconds (84,382 − 21,779 − 6,045).

At native 85,040 the cumulative counter was 96,561. Phase 3 had 57,213 credited seconds (85,040 − 21,779 − 6,048).

At native 85,554 the cumulative counter was 97,075. Phase 3 had 57,696 credited seconds (85,554 − 21,779 − 6,079).

At native 86,065 the cumulative counter was 97,586. Phase 3 had 58,202 credited seconds (86,065 − 21,779 − 6,084).

At native 86,606 the cumulative counter was 98,127. Phase 3 had 58,741 credited seconds (86,606 − 21,779 − 6,086).

At native 87,018 the cumulative counter was 98,539. Phase 3 had 59,147 credited seconds (87,018 − 21,779 − 6,092).

At native 87,566 the cumulative counter was 99,087. Phase 3 had 59,687 credited seconds (87,566 − 21,779 − 6,100).

At native 88,174 the cumulative counter was 99,695. Phase 3 had 60,278 credited seconds (88,174 − 21,779 − 6,117).

At native 93,121 the cumulative counter was 104,642. Phase 3 had 64,733 credited seconds (93,121 − 21,779 − 6,609).

At native 104,377 the cumulative counter was 115,898. Phase 3 had 74,133 credited seconds (104,377 − 21,779 − 8,465).

At native 104,753 the cumulative counter was 116,274. Phase 3 had 74,448 credited seconds (104,753 − 21,779 − 8,526).

At native 105,216 the cumulative counter was 116,737. Phase 3 had 74,864 credited seconds (105,216 − 21,779 − 8,573).

At native 105,859 the cumulative counter was 117,380. Phase 3 had 75,489 credited seconds (105,859 − 21,779 − 8,591).

At native 106,226 the cumulative counter was 117,747. Phase 3 had 75,845 credited seconds (106,226 − 21,779 − 8,602).

At native 106,965 the cumulative counter was 118,486. Phase 3 had 76,531 credited seconds (106,965 − 21,779 − 8,655).

At native 107,503 the cumulative counter was 119,024. Phase 3 had 77,006 credited seconds (107,503 − 21,779 − 8,718).

At native 107,667 the cumulative counter was 119,188. Phase 3 had 77,006 credited seconds (107,667 − 21,779 − 8,882).

At native 107,809 the cumulative counter was 119,330. Phase 3 had 77,086 credited seconds (107,809 − 21,779 − 8,944).

At native 108,446 the cumulative counter was 119,967. Phase 3 had 77,123 credited seconds (108,446 − 21,779 − 9,544).

At native 108,701 the cumulative counter was 120,222. Phase 3 had 77,302 credited seconds (108,701 − 21,779 − 9,620).

At native 109,243 the cumulative counter was 120,764. Phase 3 had 77,842 credited seconds (109,243 − 21,779 − 9,622).

At native 109,510 the cumulative counter was 121,031. Phase 3 had 78,098 credited seconds (109,510 − 21,779 − 9,633).

At native 109,758 the cumulative counter was 121,279. Phase 3 had 78,343 credited seconds (109,758 − 21,779 − 9,636).

At native 110,031 the cumulative counter was 121,552. Phase 3 had 78,600 credited seconds (110,031 − 21,779 − 9,652).

At native 110,347 the cumulative counter was 121,868. Phase 3 had 78,907 credited seconds (110,347 − 21,779 − 9,661).

At native 110,728 the cumulative counter was 122,249. Phase 3 had 79,277 credited seconds (110,728 − 21,779 − 9,672).

At native 111,286 the cumulative counter was 122,807. Phase 3 had 79,815 credited seconds (111,286 − 21,779 − 9,692).

At native 111,698 the cumulative counter was 123,219. Phase 3 had 80,164 credited seconds (111,698 − 21,779 − 9,755).

At native 112,130 the cumulative counter was 123,651. Phase 3 had 80,393 credited seconds (112,130 − 21,779 − 9,958).

At native 112,913 the cumulative counter was 124,434. Phase 3 had 80,623 credited seconds (112,913 − 21,779 − 10,511).

At native 113,565 the cumulative counter was 125,086. Phase 3 had 81,248 credited seconds (113,565 − 21,779 − 10,538).

At native 113,976 the cumulative counter was 125,497. Phase 3 had 81,466 credited seconds (113,976 − 21,779 − 10,731).

At native 114,885 the cumulative counter was 126,406. Phase 3 had 82,236 credited seconds (114,885 − 21,779 − 10,870).

At native 115,069 the cumulative counter was 126,590. Phase 3 had 82,408 credited seconds (115,069 − 21,779 − 10,882).

At native 115,308 the cumulative counter was 126,829. Phase 3 had 82,408 credited seconds (115,308 − 21,779 − 11,121).

At native 115,451 the cumulative counter was 126,972. Phase 3 had 82,540 credited seconds (115,451 − 21,779 − 11,132).

At native 115,896 the cumulative counter was 127,417. Phase 3 had 82,921 credited seconds (115,896 − 21,779 − 11,196).

At native 116,408 the cumulative counter was 127,929. Phase 3 had 82,921 credited seconds (116,408 − 21,779 − 11,708).

At native 116,684 the cumulative counter was 128,205. Phase 3 had 83,153 credited seconds (116,684 − 21,779 − 11,752).

At native 116,840 the cumulative counter was 128,361. Phase 3 had 83,283 credited seconds (116,840 − 21,779 − 11,778).

At native 117,145 the cumulative counter was 128,666. Phase 3 had 83,283 credited seconds (117,145 − 21,779 − 12,083).

At native 117,244 the cumulative counter was 128,765. Phase 3 had 83,375 credited seconds (117,244 − 21,779 − 12,090).

At native 117,617 the cumulative counter was 129,138. Phase 3 had 83,720 credited seconds (117,617 − 21,779 − 12,118).

At native 117,817 the cumulative counter was 129,338. Phase 3 had 83,842 credited seconds (117,817 − 21,779 − 12,196).

At native 118,170 the cumulative counter was 129,691. Phase 3 had 84,143 credited seconds (118,170 − 21,779 − 12,248).

At native 118,345 the cumulative counter was 129,866. Phase 3 had 84,312 credited seconds (118,345 − 21,779 − 12,254).

At native 118,469 the cumulative counter was 129,990. Phase 3 had 84,312 credited seconds (118,469 − 21,779 − 12,378).

At native 118,576 the cumulative counter was 130,097. Phase 3 had 84,410 credited seconds (118,576 − 21,779 − 12,387).

At native 118,743 the cumulative counter was 130,264. Phase 3 had 84,570 credited seconds (118,743 − 21,779 − 12,394).

At native 119,001 the cumulative counter was 130,522. Phase 3 had 84,792 credited seconds (119,001 − 21,779 − 12,430).

At native 119,329 the cumulative counter was 130,850. Phase 3 had 85,110 credited seconds (119,329 − 21,779 − 12,440).

At native 119,479 the cumulative counter was 131,000. Phase 3 had 85,255 credited seconds (119,479 − 21,779 − 12,445).

At native 119,572 the cumulative counter was 131,093. Phase 3 had 85,255 credited seconds (119,572 − 21,779 − 12,538).

At native 119,876 the cumulative counter was 131,397. Phase 3 had 85,512 credited seconds (119,876 − 21,779 − 12,585).

At native 120,116 the cumulative counter was 131,637. Phase 3 had 85,711 credited seconds (120,116 − 21,779 − 12,626).

At native 120,326 the cumulative counter was 131,847. Phase 3 had 85,910 credited seconds (120,326 − 21,779 − 12,637).

At native 120,417 the cumulative counter was 131,938. Phase 3 had 85,910 credited seconds (120,417 − 21,779 − 12,728).

At native 120,611 the cumulative counter was 132,132. Phase 3 had 86,085 credited seconds (120,611 − 21,779 − 12,747).

At native 120,626 the cumulative counter was 132,147. Phase 3 had 86,085 credited seconds (120,626 − 21,779 − 12,762).

At native 120,877 the cumulative counter was 132,398. Phase 3 had 86,272 credited seconds (120,877 − 21,779 − 12,826).

At native 121,113 the cumulative counter was 132,634. Phase 3 had 86,463 credited seconds (121,113 − 21,779 − 12,871).

At native 121,225 the cumulative counter was 132,746. Phase 3 had 86,463 credited seconds (121,225 − 21,779 − 12,983).

At native 121,441 the cumulative counter was 132,962. Phase 3 had 86,655 credited seconds (121,441 − 21,779 − 13,007).

At native 121,676 the cumulative counter was 133,197. Phase 3 had 86,866 credited seconds (121,676 − 21,779 − 13,031).

At native 121,940 the cumulative counter was 133,461. Phase 3 had 87,067 credited seconds (121,940 − 21,779 − 13,094).

At native 122,045 the cumulative counter was 133,566. Phase 3 had 87,067 credited seconds (122,045 − 21,779 − 13,199).

At native 122,353 the cumulative counter was 133,874. Phase 3 had 87,324 credited seconds (122,353 − 21,779 − 13,250).

At native 122,681 the cumulative counter was 134,202. Phase 3 had 87,592 credited seconds (122,681 − 21,779 − 13,310).

At native 122,858 the cumulative counter was 134,379. Phase 3 had 87,592 credited seconds (122,858 − 21,779 − 13,487).

At native 123,265 the cumulative counter was 134,786. Phase 3 had 87,941 credited seconds (123,265 − 21,779 − 13,545).

At native 123,869 the cumulative counter was 135,390. Phase 3 had 88,117 credited seconds (123,869 − 21,779 − 13,973).

At native 124,097 the cumulative counter was 135,618. Phase 3 had 88,289 credited seconds (124,097 − 21,779 − 14,029).

At native 124,406 the cumulative counter was 135,927. Phase 3 had 88,422 credited seconds (124,406 − 21,779 − 14,205).

At native 124,732 the cumulative counter was 136,253. Phase 3 had 88,671 credited seconds (124,732 − 21,779 − 14,282).

At native 125,206 the cumulative counter was 136,727. Phase 3 had 88,988 credited seconds (125,206 − 21,779 − 14,439).

At native 125,445 the cumulative counter was 136,966. Phase 3 had 89,144 credited seconds (125,445 − 21,779 − 14,522).

At native 125,650 the cumulative counter was 137,171. Phase 3 had 89,288 credited seconds (125,650 − 21,779 − 14,583).

At native 125,999 the cumulative counter was 137,520. Phase 3 had 89,485 credited seconds (125,999 − 21,779 − 14,735).

At native 126,326 the cumulative counter was 137,847. Phase 3 had 89,763 credited seconds (126,326 − 21,779 − 14,784).

At native 126,785 the cumulative counter was 138,306. Phase 3 had 89,907 credited seconds (126,785 − 21,779 − 15,099).

At native 126,970 the cumulative counter was 138,491. Phase 3 had 90,076 credited seconds (126,970 − 21,779 − 15,115).

At native 127,037 the cumulative counter was 138,558. Phase 3 had 90,134 credited seconds (127,037 − 21,779 − 15,124).

At native 127,321 the cumulative counter was 138,842. Phase 3 had 90,401 credited seconds (127,321 − 21,779 − 15,141).

At native 127,549 the cumulative counter was 139,070. Phase 3 had 90,614 credited seconds (127,549 − 21,779 − 15,156).

At native 127,963 the cumulative counter was 139,484. Phase 3 had 90,895 credited seconds (127,963 − 21,779 − 15,289).

At native 128,194 the cumulative counter was 139,715. Phase 3 had 91,109 credited seconds (128,194 − 21,779 − 15,306).

At native 128,597 the cumulative counter was 140,118. Phase 3 had 91,499 credited seconds (128,597 − 21,779 − 15,319).

At native 128,969 the cumulative counter was 140,490. Phase 3 had 91,852 credited seconds (128,969 − 21,779 − 15,338).

At native 129,368 the cumulative counter was 140,889. Phase 3 had 92,130 credited seconds (129,368 − 21,779 − 15,459).

At native 129,707 the cumulative counter was 141,228. Phase 3 had 92,357 credited seconds (129,707 − 21,779 − 15,571).

At native 130,223 the cumulative counter was 141,744. Phase 3 had 92,811 credited seconds (130,223 − 21,779 − 15,633).

At native 131,087 the cumulative counter was 142,608. Phase 3 had 93,084 credited seconds (131,087 − 21,779 − 16,224).

At native 131,738 the cumulative counter was 143,259. Phase 3 had 93,421 credited seconds (131,738 − 21,779 − 16,538).

At native 132,387 the cumulative counter was 143,908. Phase 3 had 93,713 credited seconds (132,387 − 21,779 − 16,895).

At native 133,214 the cumulative counter was 144,735. Phase 3 had 94,346 credited seconds (133,214 − 21,779 − 17,089).

At native 133,968 the cumulative counter was 145,489. Phase 3 had 94,755 credited seconds (133,968 − 21,779 − 17,434).

At native 134,420 the cumulative counter was 145,941. Phase 3 had 95,003 credited seconds (134,420 − 21,779 − 17,638).

At native 134,972 the cumulative counter was 146,493. Phase 3 had 95,463 credited seconds (134,972 − 21,779 − 17,730).

At native 135,360 the cumulative counter was 146,881. Phase 3 had 95,764 credited seconds (135,360 − 21,779 − 17,817).

At native 136,890 the cumulative counter was 148,411. Phase 3 had 96,359 credited seconds (136,890 − 21,779 − 18,752).

At native 137,598 the cumulative counter was 149,119. Phase 3 had 96,595 credited seconds (137,598 − 21,779 − 19,224).

At native 138,518 the cumulative counter was 150,039. Phase 3 had 96,917 credited seconds (138,518 − 21,779 − 19,822).

At native 138,720 the cumulative counter was 150,241. Phase 3 had 96,967 credited seconds (138,720 − 21,779 − 19,974).

At native 139,337 the cumulative counter was 150,858. Phase 3 had 97,396 credited seconds (139,337 − 21,779 − 20,162).

At native 140,136 the cumulative counter was 151,657. Phase 3 had 97,725 credited seconds (140,136 − 21,779 − 20,632).

At native 140,180 the cumulative counter was 151,701. Phase 3 had 97,769 credited seconds (140,180 − 21,779 − 20,632).

At native 140,329 the cumulative counter was 151,850. Phase 3 had 97,842 credited seconds (140,329 − 21,779 − 20,708).

At native 141,062 the cumulative counter was 152,583. Phase 3 had 98,369 credited seconds (141,062 − 21,779 − 20,914).

At native 141,763 the cumulative counter was 153,284. Phase 3 had 99,030 credited seconds (141,763 − 21,779 − 20,954).

At native 141,976 the cumulative counter was 153,497. Phase 3 had 99,151 credited seconds (141,976 − 21,779 − 21,046).

At native 142,422 the cumulative counter was 153,943. Phase 3 had 99,360 credited seconds (142,422 − 21,779 − 21,283).

At native 142,829 the cumulative counter was 154,350. Phase 3 had 99,654 credited seconds (142,829 − 21,779 − 21,396).

At native 143,215 the cumulative counter was 154,736. Phase 3 had 99,923 credited seconds (143,215 − 21,779 − 21,513).

At native 143,881 the cumulative counter was 155,402. Phase 3 had 100,138 credited seconds (143,881 − 21,779 − 21,964).

At native 144,271 the cumulative counter was 155,792. Phase 3 had 100,506 credited seconds (144,271 − 21,779 − 21,986).

At native 144,784 the cumulative counter was 156,305. Phase 3 had 100,940 credited seconds (144,784 − 21,779 − 22,065).

At native 145,113 the cumulative counter was 156,634. Phase 3 had 101,246 credited seconds (145,113 − 21,779 − 22,088).

At native 145,652 the cumulative counter was 157,173. Phase 3 had 101,567 credited seconds (145,652 − 21,779 − 22,306).

At native 146,249 the cumulative counter was 157,770. Phase 3 had 101,873 credited seconds (146,249 − 21,779 − 22,597).

At native 146,773 the cumulative counter was 158,294. Phase 3 had 102,093 credited seconds (146,773 − 21,779 − 22,901).

At native 147,148 the cumulative counter was 158,669. Phase 3 had 102,345 credited seconds (147,148 − 21,779 − 23,024).

At native 147,543 the cumulative counter was 159,064. Phase 3 had 102,485 credited seconds (147,543 − 21,779 − 23,279).

At native 148,021 the cumulative counter was 159,542. Phase 3 had 102,723 credited seconds (148,021 − 21,779 − 23,519).

At native 148,505 the cumulative counter was 160,026. Phase 3 had 102,859 credited seconds (148,505 − 21,779 − 23,867).

At native 149,035 the cumulative counter was 160,556. Phase 3 had 103,236 credited seconds (149,035 − 21,779 − 24,020).

At native 149,630 the cumulative counter was 161,151. Phase 3 had 103,472 credited seconds (149,630 − 21,779 − 24,379).

At native 150,218 the cumulative counter was 161,739. Phase 3 had 103,929 credited seconds (150,218 − 21,779 − 24,510).

At native 150,948 the cumulative counter was 162,469. Phase 3 had 104,193 credited seconds (150,948 − 21,779 − 24,976).

At native 151,621 the cumulative counter was 163,142. Phase 3 had 104,534 credited seconds (151,621 − 21,779 − 25,308).

At native 152,238 the cumulative counter was 163,759. Phase 3 had 104,730 credited seconds (152,238 − 21,779 − 25,729).

At native 152,628 the cumulative counter was 164,149. Phase 3 had 104,997 credited seconds (152,628 − 21,779 − 25,852).

At native 153,336 the cumulative counter was 164,857. Phase 3 had 105,581 credited seconds (153,336 − 21,779 − 25,976).

At native 153,880 the cumulative counter was 165,401. Phase 3 had 105,745 credited seconds (153,880 − 21,779 − 26,356).

At native 154,262 the cumulative counter was 165,783. Phase 3 had 106,068 credited seconds (154,262 − 21,779 − 26,415).

At native 155,033 the cumulative counter was 166,554. Phase 3 had 106,687 credited seconds (155,033 − 21,779 − 26,567).

At native 155,535 the cumulative counter was 167,056. Phase 3 had 106,769 credited seconds (155,535 − 21,779 − 26,987).

At native 155,989 the cumulative counter was 167,510. Phase 3 had 107,093 credited seconds (155,989 − 21,779 − 27,117).

At native 156,628 the cumulative counter was 168,149. Phase 3 had 107,435 credited seconds (156,628 − 21,779 − 27,414).

At native 157,011 the cumulative counter was 168,532. Phase 3 had 107,582 credited seconds (157,011 − 21,779 − 27,650).

At native 157,607 the cumulative counter was 169,128. Phase 3 had 107,793 credited seconds (157,607 − 21,779 − 28,035).

At native 158,316 the cumulative counter was 169,837. Phase 3 had 108,209 credited seconds (158,316 − 21,779 − 28,328).

At native 158,772 the cumulative counter was 170,293. Phase 3 had 108,318 credited seconds (158,772 − 21,779 − 28,675).

At native 159,100 the cumulative counter was 170,621. Phase 3 had 108,489 credited seconds (159,100 − 21,779 − 28,832).

At native 159,184 the cumulative counter was 170,705. Phase 3 had 108,550 credited seconds (159,184 − 21,779 − 28,855).

At native 159,608 the cumulative counter was 171,129. Phase 3 had 108,676 credited seconds (159,608 − 21,779 − 29,153).

At native 160,097 the cumulative counter was 171,618. Phase 3 had 108,825 credited seconds (160,097 − 21,779 − 29,493).

At native 160,618 the cumulative counter was 172,139. Phase 3 had 108,888 credited seconds (160,618 − 21,779 − 29,951).

At native 160,994 the cumulative counter was 172,515. Phase 3 had 109,202 credited seconds (160,994 − 21,779 − 30,013).

At native 161,323 the cumulative counter was 172,844. Phase 3 had 109,325 credited seconds (161,323 − 21,779 − 30,219).

At native 161,532 the cumulative counter was 173,053. Phase 3 had 109,440 credited seconds (161,532 − 21,779 − 30,313).

At native 162,662 the cumulative counter was 174,183. Phase 3 had 109,795 credited seconds (162,662 − 21,779 − 31,088).

At native 163,135 the cumulative counter was 174,656. Phase 3 had 110,189 credited seconds (163,135 − 21,779 − 31,167).

At native 163,579 the cumulative counter was 175,100. Phase 3 had 110,608 credited seconds (163,579 − 21,779 − 31,192).

At native 164,089 the cumulative counter was 175,610. Phase 3 had 110,825 credited seconds (164,089 − 21,779 − 31,485).

At native 164,559 the cumulative counter was 176,080. Phase 3 had 111,091 credited seconds (164,559 − 21,779 − 31,689).

At native 165,206 the cumulative counter was 176,727. Phase 3 had 111,254 credited seconds (165,206 − 21,779 − 32,173).

At native 165,709 the cumulative counter was 177,230. Phase 3 had 111,415 credited seconds (165,709 − 21,779 − 32,515).

At native 166,466 the cumulative counter was 177,987. Phase 3 had 111,746 credited seconds (166,466 − 21,779 − 32,941).

At native 166,689 the cumulative counter was 178,210. Phase 3 had 111,821 credited seconds (166,689 − 21,779 − 33,089).

At native 167,629 the cumulative counter was 179,150. Phase 3 had 111,974 credited seconds (167,629 − 21,779 − 33,876).

At native 168,036 the cumulative counter was 179,557. Phase 3 had 112,113 credited seconds (168,036 − 21,779 − 34,144).

At native 168,224 the cumulative counter was 179,745. Phase 3 had 112,157 credited seconds (168,224 − 21,779 − 34,288).

At native 168,529 the cumulative counter was 180,050. Phase 3 had 112,372 credited seconds (168,529 − 21,779 − 34,378).

At native 168,856 the cumulative counter was 180,377. Phase 3 had 112,626 credited seconds (168,856 − 21,779 − 34,451).

At native 169,209 the cumulative counter was 180,730. Phase 3 had 112,900 credited seconds (169,209 − 21,779 − 34,530).

For the E02, E04, E05, E06 and E07 numerical checkers, thread CPU time provides a lower bound when individual path timestamps are unavailable. Within each sampling interval, use the largest verified execution-time increase of any one numerical thread. Match thread and process identities at both endpoints, subtract sampling time and timing uncertainty, and withhold gaps. Add only work beyond already covered path intervals. Supervisors, the monitor and blocked workers earn no credit.

</details>

## Revision log

| Local time | Change |
|---|---|
| 2026-12-11 12:05:41 IST | Began the source reading and rule inventory on repository commit `8cc7219`. |
| 2026-12-12 16:26 IST | Revised E02 before drafting. Under its original rule an adverse move could leave the dealer waiting indefinitely for its opening cost plus a margin. E02 now targets that margin until a fixed inventory age. It then works a reducing order in its permitted mode and carries the lot until execution. The late exit can lose money. |
| 2026-12-13 03:15 IST | [Corrected periodic cumulants](framework/metrics.md#accuracy-of-a-numerical-profile) and added checks for reachable states lost to numerical underflow. Ten kurtosis times changed in the last displayed digits across E01, E02 and E04. Their orders, cash paths and other displayed profile values stayed the same. |
