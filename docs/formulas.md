# Formulas

## SUS

Odd items (q1, q3, q5, q7, q9) contribute r - 1. Even items (q2, q4, q6, q8, q10) contribute 5 - r.
SUS = 2.5 x (sum of the ten contributions).

Learnability = 12.5 x (c4 + c10). Usability = 3.125 x (sum of the other eight contributions).
SUS = 0.2 x learnability + 0.8 x usability.

Worked example: answers [4,2,5,1,4,2,5,2,4,1] give contributions 3,3,4,4,3,3,4,3,3,4 = 34, so
SUS = 85.0, learnability = 12.5 x (4 + 4) = 100 and usability = 3.125 x 26 = 81.25.

## NASA-TLX

Raw TLX = mean of the six ratings. Weighted TLX = sum(rating x weight) / 15, where the six weights
count wins in the 15 pairwise comparisons and sum to 15.

Worked example (p1): ratings 70, 20, 60, 40, 80, 50 give raw 320 / 6 = 53.3333. With weights
5, 0, 3, 2, 4, 1 the weighted sum is 980, so weighted TLX = 980 / 15 = 65.3333.

## Confidence interval

se = sd / sqrt(n); half-width = t(1 - (1 - confidence) / 2, n - 1) x se. For [2, 4, 6, 8]:
sd = 2.581989, se = 1.290994, t = 3.182446, interval [0.8915, 9.1085]. Scores are clipped to
0 to 100 for display; the report states this.

## Student t distribution

The CDF uses the exact finite series of Abramowitz and Stegun 26.7.3 and 26.7.4 with
theta = atan(t / sqrt(df)). For df 1 it equals 0.5 + atan(t) / pi; for df 2 it equals
0.5 + t / (2 sqrt(2 + t^2)). The quantile is found by bisection to 1e-12.
