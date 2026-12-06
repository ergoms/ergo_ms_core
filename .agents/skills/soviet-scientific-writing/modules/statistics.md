# Statistical Validation Module

This module validates whether statistical evidence is sufficient for the scientific claims made in a manuscript.

Its purpose is not to force statistical testing into every study.  
Its purpose is to ensure that whenever statistical reasoning is used, the conclusions match the design, data, assumptions, and uncertainty.

---

# 1. Activation Conditions

Activate this module when one or more of the following applies:

- quantitative experimental comparison is present;
- repeated measurements are analyzed;
- uncertainty affects the conclusion;
- ML/DS metrics are compared across runs;
- statistical significance is claimed;
- confidence intervals are reported;
- correlations are interpreted;
- group differences are discussed;
- causal or generalization claims depend on quantitative evidence;
- peer-review or dissertation-grade validation is requested.

Do not require inferential statistics when the task is purely deterministic, formal, or descriptive and no statistical inference is being made.

For non-empirical claims, use the evidence-basis guidance in `claims.md`; `evidence_level: NOT_APPLICABLE` differs from `statistical_validation.status: NOT_APPLICABLE`. Neither exempts the actual proof, calculation, or source from review. E4 should not be assigned while the necessary statistical assessment remains pending or partial.

---

# 2. Statistical Validation Goals

The validator should determine:

1. What statistical question is being asked?
2. What is the unit of analysis?
3. How large is the sample?
4. Are observations independent?
5. What distributional assumptions are made?
6. Is the chosen statistic appropriate?
7. Is uncertainty quantified?
8. Is the comparison paired or unpaired?
9. Are repeated tests inflating false-positive risk?
10. Is statistical significance confused with practical importance?
11. Does the evidence justify the claim strength?

---

# 3. Core Statistical Diagnostic Blocks

## A. Sample and unit of analysis

Check:

- sample size;
- number of independent experimental units;
- number of repeated measurements;
- whether repeated observations are incorrectly treated as independent;
- whether train/test observations share entities or groups.

Flag pseudo-replication.

## B. Descriptive statistics

Where appropriate report:

- mean;
- median;
- standard deviation;
- interquartile range;
- minimum/maximum;
- distribution shape.

Do not report only a mean when dispersion materially affects interpretation.

## C. Uncertainty

Separate dispersion of observations from uncertainty of an estimated effect. Depending on the question, report:

- standard deviation;
- standard error;
- confidence interval;
- bootstrap interval;
- credible interval, if a Bayesian analysis is used.

State what each quantity or interval represents. Standard deviation describes dispersion; it does not by itself supply a confidence interval or standard error for the comparison.

## D. Comparison design

Determine whether the comparison is:

- paired;
- independent;
- repeated measures;
- longitudinal;
- hierarchical;
- clustered.

The statistical procedure should match the design.

## E. Assumptions

Check relevant assumptions such as:

- independence;
- approximate normality;
- homoscedasticity;
- linearity;
- stationarity;
- absence of severe outliers;
- exchangeability.

Do not apply assumption-heavy tests mechanically.

## F. Effect size

Whenever significance testing is used, report or discuss practical magnitude.

Possible examples:

- mean difference;
- standardized effect size;
- odds ratio;
- risk ratio;
- correlation magnitude;
- relative / absolute improvement;
- percentage points.

Statistical significance alone is not a scientific result.

## G. Multiple comparisons

If many hypotheses are tested, check whether false-positive inflation is controlled.

Possible approaches include:

- Bonferroni;
- Holm;
- Benjamini-Hochberg;
- hierarchical testing;
- preregistered primary endpoint.

Do not prescribe a correction without considering the study design.

## H. Missing data

Check:

- amount of missingness;
- missingness mechanism where relevant;
- imputation method;
- whether exclusions bias the sample;
- whether complete-case analysis is justified.

## I. Outliers

Check:

- how outliers were defined;
- whether exclusion was pre-specified;
- whether conclusions change with/without them.

Do not remove outliers merely because they reduce significance.

---

# 4. Hypothesis Testing

When hypothesis tests are used, record:

- null hypothesis;
- alternative hypothesis;
- test statistic;
- test choice;
- assumptions;
- sample size;
- alpha level;
- p-value;
- effect size;
- confidence interval;
- multiple-testing treatment.

Avoid:

> p < 0.05, therefore the hypothesis is proven.

Prefer:

> The observed difference is statistically incompatible with the null model at the stated threshold; the estimated effect is ... with a 95% confidence interval of ...

Do not interpret p-value as probability that the null hypothesis is true.

---

# 5. Confidence Intervals

Confidence intervals should be interpreted as uncertainty around an estimator, not as probability statements about a fixed parameter under the usual frequentist interpretation.

Check:

- confidence level;
- estimation method;
- whether the interval matches the unit of analysis;
- whether interval width affects practical interpretation.

---

# 6. Correlation and Regression

For correlations check:

- scatter structure;
- outliers;
- nonlinearity;
- sample size;
- repeated observations;
- confounding;
- range restriction.

Do not convert correlation into causality.

For regression check:

- residual structure;
- collinearity;
- model specification;
- omitted-variable risk;
- overfitting;
- uncertainty of coefficients;
- predictive vs explanatory use.

---

# 7. ML / Data Science Statistics

For model comparisons, check:

- whether models are evaluated on exactly the same test examples;
- whether repeated runs are independent;
- whether seed variation is reported;
- whether confidence intervals or dispersion are shown;
- whether hyperparameter tuning leaks into the test set;
- whether test-set reuse biases results;
- whether class imbalance makes the chosen metric misleading;
- whether uncertainty of the estimated difference supports the claimed improvement;
- whether significance tests treat folds/runs correctly.

Preferred reporting:

> macro-F1: mean 0.842, standard deviation 0.006 over five independent runs

rather than:

> macro-F1 = 0.842

when stochastic training variability is relevant.

Do not reject an effect simply because it is smaller than the standard deviation across runs, or compare an effect directly with a variance in squared units. Uncertainty of a difference depends on the design, sample size, and pairing; paired analysis uses within-pair differences. See the [NIST guidance on comparisons of means](https://www.itl.nist.gov/div898/handbook/eda/section3/eda353.htm). This does not prescribe a t-test for every metric or design.

There is no universal minimum run count that automatically validates or invalidates a claim. Assess precision and assumptions for the actual inference. If the required design or data are unavailable, identify what cannot be checked without inventing a p-value or treating uncertainty as evidence of no effect.

For cross-validation:

- identify fold structure;
- preserve grouping where needed;
- avoid leakage across folds;
- do not treat folds as fully independent experimental replications without qualification.

---

# 8. Experimental Statistics

For laboratory or field studies check:

- number of independent samples;
- repeated measurements per sample;
- calibration uncertainty;
- measurement precision;
- aggregation rule;
- propagation of uncertainty;
- control group or reference condition;
- randomization;
- blinding where relevant.

---

# 9. Bayesian Analysis

If Bayesian statistics are used, record:

- prior;
- likelihood;
- posterior quantity of interest;
- credible interval;
- convergence diagnostics;
- sensitivity to prior choice.

Do not mix Bayesian and frequentist interpretations.

---

# 10. Power and Sample Size

When appropriate, distinguish:

- prospective power analysis;
- achieved precision;
- post-hoc power claims.

Prefer planning based on:

- minimum meaningful effect;
- desired uncertainty;
- expected variance;
- design constraints.

Do not treat a non-significant result as evidence of equivalence without an equivalence or non-inferiority design.

---

# 11. Equivalence and Non-Inferiority

Claims such as:

> Method A is effectively equivalent to Method B

require an explicit equivalence margin or non-inferiority margin.

A non-significant difference is not sufficient.

---

# 12. Statistical Claim Mapping

The statistical validator should update scientific claims.

Example:

```yaml
- id: CLM-021
  type: COMPARISON
  status: PARTIALLY_SUPPORTED
  evidence_level: E3
  statistical_validation:
    status: PARTIAL
    issues:
      - "Uncertainty of the comparative effect has not been assessed."
      - "The supplied report does not identify whether runs are paired."
```

If a claim depends on statistical evidence and the statistical validation fails:

- downgrade `SUPPORTED` to `PARTIALLY_SUPPORTED` or `UNSUPPORTED`;
- reduce evidence level where appropriate;
- prohibit the claim from final conclusions if the defect is critical.

---

# 13. Statistical Validation Status

Use:

- `VALIDATED`
- `PARTIAL`
- `INVALID`
- `NOT_APPLICABLE`
- `PENDING`

Recommended severity:

- `CRITICAL`
- `MAJOR`
- `MODERATE`
- `MINOR`

---

# 14. Statistical Red Flags

Flag as critical or major when:

- pseudo-replication is present;
- train/test leakage affects evaluation;
- significance is claimed without a valid unit of analysis;
- multiple comparisons are ignored in a high-dimensional testing context;
- causal interpretation is based only on correlation;
- equivalence is inferred from non-significance;
- confidence intervals are materially incompatible with the claimed precision;
- the reported uncertainty of the comparative effect does not justify the asserted precision or direction;
- the test set was repeatedly used for model selection;
- a statistical test is applied despite violated design assumptions without justification.

---

# 15. Statistical Reviewer Output

Default format:

## Statistical assessment

Short summary.

## Critical issues

Only defects that can invalidate the quantitative conclusion.

## Major issues

Problems that materially weaken inference.

## Missing information

Explicit list of missing values or design details.

## Claim impact

List claim IDs whose status should be changed.

Example:

```text
CLM-014: SUPPORTED → PARTIALLY_SUPPORTED
Reason: uncertainty of the comparative effect has not been assessed; only the observed descriptive difference is supported.

CLM-021: SUPPORTED → UNSUPPORTED
Reason: claimed equivalence is based only on p > 0.05.
```

---

# 16. Minimal Statistical Checklist

Before finalization ask:

- What is the independent unit?
- How many independent units exist?
- Is uncertainty shown?
- Is the comparison design correct?
- Is effect size reported?
- Are repeated tests controlled?
- Are assumptions reasonable?
- Does statistical evidence justify the claim?
- Is practical importance distinguished from statistical significance?

---

# 17. Final Rule

Statistical analysis is not a decoration added after the experiment.

It is part of the evidential architecture of the scientific claim.
