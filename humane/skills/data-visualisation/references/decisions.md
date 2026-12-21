# Decisions and worked cases

| Reader operation | First candidate | Failure to test |
| --- | --- | --- |
| Compare close values | Dots on a common axis with direct values | Can two marks coincide at final resolution? Offset across rows while preserving the measured coordinate. |
| Judge magnitude | Aligned bars starting at zero | A cut baseline exaggerates the ratio. For small differences use labelled points or a clearly defined deviation from reference. |
| Follow change | Line with elapsed time mapped to distance | Irregular samples drawn at equal intervals distort rate. Mark gaps and forecast boundaries. |
| Assess spread | Strip plot for small samples, histogram for larger ones | Try another bin origin and width. Show sample sizes and label any density normalisation. |
| Examine association | Scatterplot with explicit units | Inspect overplotting and subgroup reversals. Identify what a fitted line assumes. |
| Compare shares | Aligned proportions with counts | Verify parts are exclusive and exhaustive before stacking to 100%. A survey with multiple responses may exceed it. |
| Locate a pattern | Map if geography matters | Area fills for counts can hide population differences. Consider rates with exposure or proportional symbols for totals. |

For multiplicative readings, label log ticks in source units and account for
zero and negative observations explicitly. For bubbles encoding quantity by
area, radius varies with its square root. A physical diameter drawn to scale
instead varies linearly with diameter. State which quantity the reader should
compare. For intervals, identify their kind and coverage, keep them attached
to estimates and avoid treating overlap as a significance test.

## Two ways to be close

For illustrative values 10, 12, 100 and 105, enumerate the six unordered
pairs. The smallest absolute gap is 2. Relative to the larger member, that
pair differs by 16.7%, while the gap of 5 is only 4.8% of 105. A chart of
gap lengths cannot answer both questions without a change of units. Label
each axis and denominator. A zero reference leaves this ratio undefined.
For signed data reconsider whether this definition is meaningful at all.

## A missing month

For sales of 5, unknown, 0 and 8, draw a January point and a March–April
segment. Retain February in the table with the reason if known. A total of
13 covers three reported months. A four-month average would be unsupported.

## Research behind the choices

- [Munzner, A Nested Model](https://www.cs.ubc.ca/labs/imager/tr/2009/NestedModel/) separates task validity, representation and implementation. Testing geometry cannot validate the original question.
- [Heer and Bostock, graphical perception](https://idl.uw.edu/papers/crowdsourcing-graphical-perception) motivates testing the accuracy of spatial judgements. Prefer aligned comparisons when small differences matter.
- [UK Analysis Function, charts](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-charts/) informs axes, annotation and source treatment.
- [W3C WAI, complex images](https://www.w3.org/WAI/tutorials/images/complex/) informs the short identification and fuller equivalent description. A table alone may omit the trend.
