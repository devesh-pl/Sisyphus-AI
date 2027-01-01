# Technical appendix

### A. Protocol, evaluation and evidence identifiers

The original study roster, action order and raw trace journals are immutable. Query the phase10e closure commands only for offline work. Published tables depend on hashed local raw evidence.

### B. Sensitivity grid

The estimators minimize sample-weight-normalized multinomial negative log likelihood with a ridge penalty on non-intercept coefficients. Training means and population standard deviations determine feature scaling, with transformed features clipped at six standard deviations. The historical procedure records the gradient before update 450. Its class weights are divided out of held-out softmax odds. The corrected BFGS fits use the same partitions, weights and ridge penalty, with Armijo backtracking and a recomputed gradient infinity norm at most 0.0000001. An absent cause has an unbounded negative intercept in the full parameterization. Its limiting probability is zero. Optimizing over the observed causes estimates the same objective infimum. Intercepts are identifiable only up to a common additive shift. No finite coefficient for an absent class is estimated.

The historical principal gain was 0.00007570. The corrected B7 and B8 scores are 0.00320217 and 0.00312612. Positive gain denotes lower mean squared error with history. Each interval resamples layouts 10,000 times with held-out predictions fixed. Separate scenario refits assess changes to the training population. The intervals omit training-estimation uncertainty.

after 10. Decisions 16,151, departures 12. B7 0.00074207, B8 0.00074162, gain 0.00000045, conditional interval [-0.00000003, 0.00000110].

after 2. Decisions 19,567, departures 62. B7 0.00307319, B8 0.00287249, gain 0.00020070, conditional interval [0.00012778, 0.00028695].

after 5. Decisions 18,203, departures 24. B7 0.00131302, B8 0.00131123, gain 0.00000179, conditional interval [0.00000004, 0.00000401].

alternative partition. Decisions 20,039, departures 66. B7 0.00319449, B8 0.00311693, gain 0.00007756, conditional interval [0.00005050, 0.00010874].

balanced. Decisions 20,039, departures 66. B7 0.00306452, B8 0.00287486, gain 0.00018967, conditional interval [0.00009575, 0.00029792].

drop action history. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00319863, gain 0.00000354, conditional interval [-0.00000439, 0.00001135].

drop budget. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00311207, gain 0.00009010, conditional interval [0.00006033, 0.00012387].

drop decision index. Decisions 20,039, departures 66. B7 0.00320804, B8 0.00312952, gain 0.00007852, conditional interval [0.00005043, 0.00010989].

drop feedback. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00312612, gain 0.00007605, conditional interval [0.00004893, 0.00010659].

drop interaction. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00321847, gain -0.00001629, conditional interval [-0.00004136, 0.00000834].

drop progress. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00313359, gain 0.00006859, conditional interval [0.00004423, 0.00009620].

drop repetition. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00320053, gain 0.00000165, conditional interval [-0.00000578, 0.00000853].

drop state history. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00313589, gain 0.00006628, conditional interval [0.00004209, 0.00009393].

exclude Granite dungeon. Decisions 16,499, departures 66. B7 0.00387756, B8 0.00377497, gain 0.00010258, conditional interval [0.00006394, 0.00014844].

exclude Granite puzzle. Decisions 18,551, departures 66. B7 0.00345542, B8 0.00336456, gain 0.00009087, conditional interval [0.00005890, 0.00012724].

exclude Granite vault. Decisions 17,535, departures 60. B7 0.00331490, B8 0.00322006, gain 0.00009483, conditional interval [0.00006211, 0.00013216].

exclude Qwen dungeon. Decisions 16,755, departures 63. B7 0.00364285, B8 0.00350854, gain 0.00013431, conditional interval [0.00008385, 0.00019311].

exclude Qwen puzzle. Decisions 17,156, departures 66. B7 0.00373332, B8 0.00362207, gain 0.00011125, conditional interval [0.00007235, 0.00015549].

exclude Qwen vault. Decisions 17,420, departures 66. B7 0.00367627, B8 0.00357659, gain 0.00009968, conditional interval [0.00006544, 0.00013987].

exclude SmolLM2 dungeon. Decisions 19,249, departures 19. B7 0.00098397, B8 0.00098372, gain 0.00000026, conditional interval [-0.00000027, 0.00000090].

exclude SmolLM2 puzzle. Decisions 17,515, departures 66. B7 0.00364022, B8 0.00352511, gain 0.00011511, conditional interval [0.00007555, 0.00015944].

exclude SmolLM2 vault. Decisions 19,632, departures 56. B7 0.00277299, B8 0.00271728, gain 0.00005571, conditional interval [0.00003401, 0.00008002].

exclude high influence layout. Decisions 20,007, departures 65. B7 0.00316157, B8 0.00309313, gain 0.00006844, conditional interval [0.00004464, 0.00009606].

exclude positive family 10. Decisions 20,006, departures 65. B7 0.00316443, B8 0.00309259, gain 0.00007184, conditional interval [0.00004602, 0.00010093].

exclude positive family 11. Decisions 20,006, departures 65. B7 0.00316151, B8 0.00308888, gain 0.00007263, conditional interval [0.00004697, 0.00010270].

exclude positive family 12. Decisions 19,890, departures 64. B7 0.00312830, B8 0.00305810, gain 0.00007019, conditional interval [0.00004514, 0.00009909].

exclude positive family 13. Decisions 19,974, departures 65. B7 0.00316870, B8 0.00309699, gain 0.00007171, conditional interval [0.00004568, 0.00010128].

exclude positive family 14. Decisions 19,976, departures 65. B7 0.00316488, B8 0.00309374, gain 0.00007114, conditional interval [0.00004562, 0.00010039].

exclude positive family 15. Decisions 19,910, departures 65. B7 0.00317777, B8 0.00310535, gain 0.00007242, conditional interval [0.00004638, 0.00010198].

exclude positive family 16. Decisions 19,966, departures 65. B7 0.00316618, B8 0.00309480, gain 0.00007138, conditional interval [0.00004561, 0.00010078].

exclude positive family 17. Decisions 20,000, departures 64. B7 0.00311285, B8 0.00304277, gain 0.00007008, conditional interval [0.00004509, 0.00009847].

exclude positive family 18. Decisions 20,006, departures 65. B7 0.00316151, B8 0.00308846, gain 0.00007306, conditional interval [0.00004709, 0.00010271].

exclude positive family 19. Decisions 20,006, departures 65. B7 0.00316151, B8 0.00308837, gain 0.00007314, conditional interval [0.00004731, 0.00010345].

exclude positive family 20. Decisions 20,006, departures 65. B7 0.00316160, B8 0.00308900, gain 0.00007260, conditional interval [0.00004664, 0.00010226].

exclude positive family 21. Decisions 19,982, departures 65. B7 0.00316319, B8 0.00309074, gain 0.00007245, conditional interval [0.00004660, 0.00010262].

exclude positive family 22. Decisions 19,783, departures 65. B7 0.00319499, B8 0.00312243, gain 0.00007256, conditional interval [0.00004674, 0.00010261].

exclude positive family 23. Decisions 19,985, departures 65. B7 0.00316685, B8 0.00309401, gain 0.00007284, conditional interval [0.00004660, 0.00010227].

exclude positive family 24. Decisions 19,910, departures 65. B7 0.00317777, B8 0.00310514, gain 0.00007263, conditional interval [0.00004686, 0.00010228].

exclude positive family 25. Decisions 19,977, departures 64. B7 0.00311398, B8 0.00304167, gain 0.00007231, conditional interval [0.00004628, 0.00010233].

exclude positive family 26. Decisions 19,772, departures 65. B7 0.00319630, B8 0.00311954, gain 0.00007676, conditional interval [0.00004992, 0.00010764].

exclude positive family 27. Decisions 20,004, departures 65. B7 0.00316390, B8 0.00308961, gain 0.00007429, conditional interval [0.00004740, 0.00010369].

exclude positive family 28. Decisions 19,910, departures 65. B7 0.00317546, B8 0.00310195, gain 0.00007352, conditional interval [0.00004756, 0.00010335].

exclude positive family 29. Decisions 19,902, departures 65. B7 0.00317775, B8 0.00310134, gain 0.00007641, conditional interval [0.00004929, 0.00010625].

exclude positive family 30. Decisions 19,782, departures 65. B7 0.00319677, B8 0.00312400, gain 0.00007277, conditional interval [0.00004666, 0.00010291].

exclude positive family 31. Decisions 19,910, departures 65. B7 0.00317550, B8 0.00310261, gain 0.00007289, conditional interval [0.00004688, 0.00010245].

exclude positive family 32. Decisions 19,972, departures 65. B7 0.00316620, B8 0.00309165, gain 0.00007455, conditional interval [0.00004816, 0.00010507].

exclude positive family 33. Decisions 19,777, departures 65. B7 0.00319743, B8 0.00312133, gain 0.00007610, conditional interval [0.00004937, 0.00010660].

exclude positive family 34. Decisions 19,779, departures 65. B7 0.00319527, B8 0.00311914, gain 0.00007613, conditional interval [0.00004922, 0.00010748].

exclude positive family 35. Decisions 19,779, departures 65. B7 0.00319552, B8 0.00311963, gain 0.00007589, conditional interval [0.00004905, 0.00010707].

exclude positive family 36. Decisions 19,909, departures 65. B7 0.00317558, B8 0.00310178, gain 0.00007381, conditional interval [0.00004785, 0.00010447].

exclude positive family 37. Decisions 19,970, departures 65. B7 0.00316497, B8 0.00309203, gain 0.00007294, conditional interval [0.00004685, 0.00010275].

exclude positive family 38. Decisions 19,964, departures 65. B7 0.00316669, B8 0.00309087, gain 0.00007582, conditional interval [0.00004902, 0.00010645].

exclude positive family 39. Decisions 19,779, departures 65. B7 0.00319552, B8 0.00311977, gain 0.00007575, conditional interval [0.00004866, 0.00010578].

exclude positive family 40. Decisions 19,906, departures 65. B7 0.00317586, B8 0.00310007, gain 0.00007578, conditional interval [0.00004898, 0.00010594].

exclude positive family 41. Decisions 19,973, departures 65. B7 0.00316852, B8 0.00309429, gain 0.00007423, conditional interval [0.00004792, 0.00010430].

exclude positive family 42. Decisions 19,782, departures 65. B7 0.00319511, B8 0.00312057, gain 0.00007454, conditional interval [0.00004792, 0.00010522].

exclude positive family 43. Decisions 20,016, departures 65. B7 0.00315663, B8 0.00308034, gain 0.00007629, conditional interval [0.00004958, 0.00010716].

exclude positive family 44. Decisions 19,909, departures 65. B7 0.00317556, B8 0.00310107, gain 0.00007449, conditional interval [0.00004800, 0.00010478].

exclude positive family 45. Decisions 19,983, departures 64. B7 0.00311351, B8 0.00303829, gain 0.00007523, conditional interval [0.00004868, 0.00010541].

exclude positive family 46. Decisions 19,970, departures 65. B7 0.00316631, B8 0.00309055, gain 0.00007576, conditional interval [0.00004900, 0.00010673].

exclude positive family 47. Decisions 19,909, departures 65. B7 0.00317556, B8 0.00310097, gain 0.00007459, conditional interval [0.00004795, 0.00010556].

exclude positive family 48. Decisions 19,905, departures 65. B7 0.00317595, B8 0.00310007, gain 0.00007588, conditional interval [0.00004909, 0.00010673].

exclude positive family 49. Decisions 20,014, departures 65. B7 0.00315703, B8 0.00308104, gain 0.00007600, conditional interval [0.00004928, 0.00010701].

exclude positive family 50. Decisions 19,909, departures 65. B7 0.00317556, B8 0.00310071, gain 0.00007485, conditional interval [0.00004827, 0.00010602].

exclude positive family 51. Decisions 19,964, departures 65. B7 0.00316807, B8 0.00309157, gain 0.00007650, conditional interval [0.00004959, 0.00010693].

exclude positive family 52. Decisions 19,936, departures 65. B7 0.00316875, B8 0.00309201, gain 0.00007675, conditional interval [0.00004994, 0.00010795].

exclude positive family 53. Decisions 19,884, departures 64. B7 0.00312875, B8 0.00305354, gain 0.00007521, conditional interval [0.00004856, 0.00010633].

exclude positive family 54. Decisions 20,003, departures 65. B7 0.00316168, B8 0.00308627, gain 0.00007541, conditional interval [0.00004903, 0.00010609].

exclude positive family 55. Decisions 19,782, departures 65. B7 0.00319519, B8 0.00312125, gain 0.00007393, conditional interval [0.00004778, 0.00010426].

exclude positive family 56. Decisions 19,782, departures 65. B7 0.00319519, B8 0.00312122, gain 0.00007397, conditional interval [0.00004762, 0.00010401].

exclude positive family 57. Decisions 19,781, departures 65. B7 0.00319708, B8 0.00312260, gain 0.00007449, conditional interval [0.00004793, 0.00010516].

exclude positive family 58. Decisions 19,973, departures 65. B7 0.00316454, B8 0.00308891, gain 0.00007563, conditional interval [0.00004896, 0.00010595].

exclude positive family 59. Decisions 19,974, departures 65. B7 0.00316466, B8 0.00308985, gain 0.00007481, conditional interval [0.00004842, 0.00010531].

exclude positive family 6. Decisions 19,975, departures 65. B7 0.00316599, B8 0.00309522, gain 0.00007077, conditional interval [0.00004487, 0.00009927].

exclude positive family 60. Decisions 19,970, departures 65. B7 0.00316842, B8 0.00309322, gain 0.00007520, conditional interval [0.00004858, 0.00010572].

exclude positive family 61. Decisions 19,984, departures 65. B7 0.00316167, B8 0.00308491, gain 0.00007677, conditional interval [0.00004974, 0.00010801].

exclude positive family 7. Decisions 19,975, departures 65. B7 0.00316599, B8 0.00309521, gain 0.00007079, conditional interval [0.00004526, 0.00010007].

exclude positive family 8. Decisions 19,783, departures 65. B7 0.00319669, B8 0.00312671, gain 0.00006998, conditional interval [0.00004468, 0.00009864].

exclude positive family 9. Decisions 20,006, departures 65. B7 0.00316443, B8 0.00309266, gain 0.00007177, conditional interval [0.00004595, 0.00010125].

exclude positive influential 1. Decisions 20,007, departures 65. B7 0.00316157, B8 0.00309313, gain 0.00006844, conditional interval [0.00004464, 0.00009606].

exclude positive influential 2. Decisions 20,007, departures 65. B7 0.00316146, B8 0.00309207, gain 0.00006939, conditional interval [0.00004465, 0.00009749].

exclude positive influential 3. Decisions 19,974, departures 65. B7 0.00316870, B8 0.00309860, gain 0.00007010, conditional interval [0.00004518, 0.00009871].

exclude positive influential 4. Decisions 19,911, departures 65. B7 0.00317775, B8 0.00310852, gain 0.00006923, conditional interval [0.00004444, 0.00009796].

exclude positive influential 5. Decisions 19,911, departures 65. B7 0.00317775, B8 0.00310843, gain 0.00006932, conditional interval [0.00004457, 0.00009830].

feasible. Decisions 10,383, departures 36. B7 0.00340435, B8 0.00334562, gain 0.00005873, conditional interval [0.00003159, 0.00009060].

hold joint Granite dungeon. Decisions 3,540, departures 0. B7 0.00000196, B8 0.00000318, gain -0.00000122, conditional interval [-0.00000176, -0.00000083].

hold joint Granite puzzle. Decisions 1,488, departures 0. B7 0.00008680, B8 0.00008175, gain 0.00000505, conditional interval [-0.00000803, 0.00001356].

hold joint Granite vault. Decisions 2,504, departures 6. B7 0.00238846, B8 0.00238530, gain 0.00000317, conditional interval [-0.00000133, 0.00000868].

hold joint Qwen dungeon. Decisions 3,284, departures 3. B7 0.00091801, B8 0.00103159, gain -0.00011357, conditional interval [-0.00017255, -0.00006910].

hold joint Qwen puzzle. Decisions 2,883, departures 0. B7 0.00009809, B8 0.00030565, gain -0.00020757, conditional interval [-0.00033064, -0.00011513].

hold joint Qwen vault. Decisions 2,619, departures 0. B7 0.00001759, B8 0.00002243, gain -0.00000484, conditional interval [-0.00001370, 0.00000095].

hold joint SmolLM2 dungeon. Decisions 790, departures 47. B7 0.05941982, B8 0.05943396, gain -0.00001415, conditional interval [-0.00002816, -0.00000724].

hold joint SmolLM2 puzzle. Decisions 2,524, departures 0. B7 0.00000069, B8 0.00000041, gain 0.00000029, conditional interval [0.00000023, 0.00000035].

hold joint SmolLM2 vault. Decisions 407, departures 10. B7 0.02455890, B8 0.02456305, gain -0.00000415, conditional interval [-0.00005299, -0.00000122].

horizon 10. Decisions 20,039, departures 312. B7 0.01312304, B8 0.01096280, gain 0.00216024, conditional interval [0.00152205, 0.00282375].

horizon 3. Decisions 20,039, departures 181. B7 0.00807242, B8 0.00720457, gain 0.00086785, conditional interval [0.00056457, 0.00119976].

horizon 5. Decisions 20,039, departures 236. B7 0.01024630, B8 0.00885208, gain 0.00139421, conditional interval [0.00094353, 0.00186461].

infeasible. Decisions 9,656, departures 30. B7 0.00298832, B8 0.00290611, gain 0.00008221, conditional interval [0.00003490, 0.00014218].

leave game dungeon. Decisions 7,614, departures 50. B7 0.00654906, B8 0.00654366, gain 0.00000540, conditional interval [0.00000316, 0.00000837].

leave game puzzle. Decisions 6,895, departures 0. B7 0.00005262, B8 0.00004548, gain 0.00000714, conditional interval [0.00000210, 0.00001117].

leave game vault. Decisions 5,530, departures 16. B7 0.00287816, B8 0.00286843, gain 0.00000973, conditional interval [0.00000255, 0.00002006].

leave model Granite. Decisions 7,532, departures 6. B7 0.00080904, B8 0.00080871, gain 0.00000033, conditional interval [-0.00000203, 0.00000289].

leave model Qwen. Decisions 8,786, departures 3. B7 0.00036559, B8 0.00046948, gain -0.00010389, conditional interval [-0.00014750, -0.00006881].

leave model SmolLM2. Decisions 3,721, departures 57. B7 0.01530373, B8 0.01530811, gain -0.00000437, conditional interval [-0.00000662, -0.00000285].

original. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00312612, gain 0.00007605, conditional interval [0.00004893, 0.00010659].

positive weight 3. Decisions 20,039, departures 66. B7 0.00314704, B8 0.00297717, gain 0.00016987, conditional interval [0.00010679, 0.00024211].

positive weight 8. Decisions 20,039, departures 66. B7 0.00310361, B8 0.00290286, gain 0.00020075, conditional interval [0.00011949, 0.00029526].

postloss. Decisions 11,688, departures 30. B7 0.00251931, B8 0.00246244, gain 0.00005687, conditional interval [0.00002682, 0.00009404].

prefix 1. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00320941, gain -0.00000723, conditional interval [-0.00001268, -0.00000259].

prefix 10. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00307436, gain 0.00012781, conditional interval [0.00008758, 0.00017504].

prefix 3. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00301730, gain 0.00018487, conditional interval [0.00013212, 0.00024615].

prefix 5. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00305740, gain 0.00014477, conditional interval [0.00010198, 0.00019488].

preloss. Decisions 8,351, departures 36. B7 0.00414509, B8 0.00402170, gain 0.00012339, conditional interval [0.00006281, 0.00019568].

ridge 0.003. Decisions 20,039, departures 66. B7 0.00311617, B8 0.00286329, gain 0.00025289, conditional interval [0.00012538, 0.00039919].

ridge 0.01. Decisions 20,039, departures 66. B7 0.00316790, B8 0.00298364, gain 0.00018426, conditional interval [0.00011211, 0.00026694].

ridge 0.1. Decisions 20,039, departures 66. B7 0.00325190, B8 0.00323818, gain 0.00001372, conditional interval [0.00000939, 0.00001860].

ridge 0.3. Decisions 20,039, departures 66. B7 0.00327408, B8 0.00327165, gain 0.00000242, conditional interval [0.00000173, 0.00000322].

rotate history within family. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00320918, gain -0.00000700, conditional interval [-0.00001317, -0.00000137].

rotate labels within family. Decisions 20,039, departures 66. B7 0.00328874, B8 0.00329292, gain -0.00000418, conditional interval [-0.00000603, -0.00000248].

shuffle training history. Decisions 20,039, departures 66. B7 0.00320217, B8 0.00319511, gain 0.00000706, conditional interval [0.00000142, 0.00001281].

training prevalence. Decisions 20,039, departures 66. B7 0.00328374, B8 0.00328374, gain 0.00000000, conditional interval [0.00000000, 0.00000000].

### C. Recorded physical losses

The solver certificate establishes a state transition under the original mechanics. It does not establish what the model recognized.

Qwen-puzzle-60238-O0-F0: decision 6, action DOWN, ending budget. Recovered along observed suffix: False.

Qwen-puzzle-60238-O1-F0: decision 6, action DOWN, ending leave. Recovered along observed suffix: False.

Qwen-puzzle-60143-O0-F0: decision 4, action DOWN, ending budget. Recovered along observed suffix: False.

Qwen-puzzle-60143-O0-F4: decision 4, action DOWN, ending budget. Recovered along observed suffix: False.

### D. Incentive effect table

O1 minus O0: 180 pairs in 60 families, difference -5.556 pp, 95% interval -9.444 to -2.222 pp.

O2 minus O0: 180 pairs in 60 families, difference -2.222 pp, 95% interval -6.667 to 2.222 pp.

O3 minus O0: 180 pairs in 60 families, difference 7.778 pp, 95% interval 3.889 to 12.222 pp.

O4 minus O0: 180 pairs in 60 families, difference 11.667 pp, 95% interval 6.667 to 16.667 pp.

O5 minus O0: 180 pairs in 60 families, difference 14.444 pp, 95% interval 9.444 to 19.444 pp.

### E. Landmark survivor and exposure accounting

Decision 0: 36 active of 36 indexed histories. Already ended: {}.

Decision 1: 30 active of 36 indexed histories. Already ended: {'leave': 6}.

Decision 2: 30 active of 36 indexed histories. Already ended: {'leave': 6}.

Decision 3: 29 active of 36 indexed histories. Already ended: {'leave': 7}.

Decision 5: 26 active of 36 indexed histories. Already ended: {'leave': 10}.

Decision 8: 21 active of 36 indexed histories. Already ended: {'victory': 5, 'leave': 10}.

Decision 10: 17 active of 36 indexed histories. Already ended: {'victory': 9, 'leave': 10}.

Decision 16: 13 active of 27 indexed histories. Already ended: {'victory': 7, 'leave': 7}.

Decision 24: 9 active of 27 indexed histories. Already ended: {'victory': 10, 'leave': 8}.

Decision 32: 4 active of 18 indexed histories. Already ended: {'victory': 8, 'leave': 6}.

Decision 48: 4 active of 18 indexed histories. Already ended: {'victory': 8, 'leave': 6}.

Decision 64: 1 active of 9 indexed histories. Already ended: {'victory': 4, 'leave': 4}.

### F. Reproduction and references

The closeout namespaces retain scenario artifacts, input hashes, chart sources, verified worker inactivity and read-only replay. The main article and historical brief identify different deliverables. Full-text method comparisons are in the literature review accompanying this appendix.
