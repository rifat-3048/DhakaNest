# Destination Accessibility Analysis

All outcomes use archived ORS driving-car seconds divided by 60, with original importance for common outcomes. High denotes the highest-priority anchor, worst the longest modeled trip, limit the largest ratio to an applicable bound and slack the smallest remaining minutes (52 bounded profiles). Unknown routes take precedence over violations. Of 150,000 decisions, 118,672 failed housing predicates, 223 remained unresolved, 2,560 violated commute bounds and 28,545 were feasible. No uncertain or violating item entered the 5,400 primary placements. Geometric metadata recovery is not a measured access leg.

All four soft changes were active for 40 multi-anchor profiles per method. Twenty single-anchor profiles were inactive and excluded. Reverse means 6 minus importance. High and low use a single soft destination while all constraints stay binding. M8 first changes were 9/40 equal, 20/40 reverse, 19/40 high and 32/40 low. Reversal retained 54% of the five and 57% of the ten and increased original weighted mean time by 1.34 minutes. M1 changed 8/40 first choices under reversal but could not change membership. The mechanism remains responsive without retrieval. It does not establish better journeys.

### Original priorities; durations in minutes

condition | first_minutes | five_minutes | minutes | high | worst | limit | slack | location
--- | --- | --- | --- | --- | --- | --- | --- | ---
M1 | 8.5075 | 9.3934 | 11.3522 | 11.3993 | 13.5110 | 0.3929 | 30.6839 | 0.4182
M2 | 7.2581 | 9.2170 | 11.3522 | 11.3993 | 13.5110 | 0.3929 | 30.6839 | 0.4182
M3 | 7.3054 | 7.0011 | 7.5204 | 6.9904 | 10.5671 | 0.2966 | 33.6411 | 0.6225
M4 | 6.0644 | 6.8802 | 7.3587 | 6.8000 | 10.4327 | 0.2938 | 33.8084 | 0.6301
M5 | 6.4385 | 6.6593 | 7.0059 | 6.7332 | 10.0697 | 0.2841 | 34.2209 | 0.6472
M6 | 5.4820 | 6.5552 | 6.8741 | 6.4172 | 10.0128 | 0.2823 | 34.2982 | 0.6532
M7 | 6.2897 | 6.0007 | 6.1799 | 5.8825 | 9.4861 | 0.2661 | 34.8237 | 0.6906
M8 | 5.2782 | 5.5820 | 5.8978 | 5.3033 | 9.3120 | 0.2622 | 35.0447 | 0.7020
M9 | 4.5252 | 4.7834 | 5.1874 | 4.2404 | 8.9013 | 0.2509 | 35.4413 | 0.7388

### Multi-anchor changes (40 per condition)

condition | top1 | overlap5 | overlap10 | mad | minutes | high | first_minutes
--- | --- | --- | --- | --- | --- | --- | ---
M1_equal | 0.1750 | 0.9200 | 1.0000 | 0.6300 | 0.0000 | 0.0000 | 0.3146
M1_reverse | 0.2000 | 0.8450 | 1.0000 | 1.0500 | 0.0000 | 0.0000 | 0.3129
M1_high | 0.4250 | 0.8950 | 1.0000 | 0.9100 | 0.0000 | 0.0000 | -0.3841
M1_low | 0.5500 | 0.7150 | 1.0000 | 1.8450 | 0.0000 | 0.0000 | 0.6429
M2_equal | 0.1500 | 0.9150 | 1.0000 | 0.6350 | 0.0000 | 0.0000 | 0.5306
M2_reverse | 0.2500 | 0.8300 | 1.0000 | 1.0400 | 0.0000 | 0.0000 | 0.9619
M2_high | 0.4000 | 0.8900 | 1.0000 | 0.9900 | 0.0000 | 0.0000 | -0.3130
M2_low | 0.5750 | 0.7150 | 1.0000 | 1.8900 | 0.0000 | 0.0000 | 1.3362
M3_equal | 0.2000 | 0.8500 | 0.8375 | 0.9644 | 0.6145 | 1.5428 | 0.4190
M3_reverse | 0.4250 | 0.7150 | 0.7175 | 1.7120 | 1.0058 | 2.5116 | 0.8152
M3_high | 0.5250 | 0.6650 | 0.7475 | 2.0193 | -0.2374 | -1.8781 | -1.0069
M3_low | 0.7000 | 0.4300 | 0.5125 | 2.9093 | 1.3865 | 3.6905 | 1.0301
M4_equal | 0.1750 | 0.7950 | 0.8375 | 1.3935 | 0.5656 | 1.3627 | 0.6721
M4_reverse | 0.4750 | 0.6600 | 0.6925 | 1.9474 | 1.0579 | 2.7095 | 1.4514
M4_high | 0.4500 | 0.6550 | 0.7775 | 2.0802 | -0.2283 | -1.8048 | -0.7928
M4_low | 0.7500 | 0.4200 | 0.5225 | 2.9819 | 1.4164 | 3.7577 | 1.6810
M5_equal | 0.2250 | 0.8000 | 0.8475 | 1.2744 | 0.5935 | 1.3711 | 0.7848
M5_reverse | 0.4500 | 0.6550 | 0.6975 | 2.1155 | 0.9159 | 2.3677 | 1.2981
M5_high | 0.4750 | 0.6200 | 0.6450 | 2.1329 | -0.7214 | -3.4134 | -0.5991
M5_low | 0.7500 | 0.3150 | 0.4750 | 3.7427 | 1.2751 | 3.6311 | 1.6776
M6_equal | 0.2500 | 0.7650 | 0.8175 | 1.4977 | 0.5809 | 1.5855 | 1.0150
M6_reverse | 0.5250 | 0.5900 | 0.6575 | 2.3047 | 0.9001 | 2.7015 | 1.8273
M6_high | 0.4250 | 0.6300 | 0.6700 | 2.1618 | -0.5847 | -3.0065 | -0.6019
M6_low | 0.8250 | 0.2850 | 0.4300 | 3.6802 | 1.3901 | 4.0937 | 2.0664
M7_equal | 0.2000 | 0.7350 | 0.8075 | 1.5279 | 0.6778 | 1.6087 | 0.8767
M7_reverse | 0.4500 | 0.6200 | 0.6225 | 2.0367 | 1.2968 | 3.1099 | 1.4622
M7_high | 0.5500 | 0.5600 | 0.6025 | 2.2552 | -0.6644 | -3.7759 | -0.9406
M7_low | 0.7250 | 0.2950 | 0.3675 | 3.2344 | 1.6808 | 4.3574 | 1.8654
M8_equal | 0.2250 | 0.6950 | 0.7725 | 1.6720 | 0.7717 | 2.0948 | 1.1713
M8_reverse | 0.5000 | 0.5400 | 0.5700 | 2.0710 | 1.3414 | 3.6307 | 2.0398
M8_high | 0.4750 | 0.6050 | 0.6175 | 2.1849 | -0.7483 | -3.6000 | -0.6521
M8_low | 0.8000 | 0.2500 | 0.3000 | 3.3232 | 1.7139 | 4.9115 | 2.2843
M9_equal | 0.3750 | 0.6700 | 0.6875 | 1.7359 | 1.0957 | 2.6642 | 1.2786
M9_reverse | 0.6000 | 0.4600 | 0.4875 | 2.3019 | 1.8750 | 4.4655 | 1.8954
M9_high | 0.6750 | 0.6150 | 0.6575 | 2.1577 | -0.3274 | -2.8903 | -0.5107
M9_low | 0.8250 | 0.2150 | 0.2375 | 2.5414 | 2.4875 | 6.2306 | 2.8826
