# ML_DS Mode

Use for machine learning, deep learning, LLMs, computer vision, NLP, recommendation systems, and Data Science.

## Structure for applicable empirical claims

Select the checks relevant to the task and contribution. A theoretical analysis or local edit need not include a new dataset, trained model, or ablation experiment. For empirical comparisons, missing necessary evaluation details limit the claims they support; do not invent them to complete this outline.

1. Problem statement.
2. Dataset.
3. Sampling and inclusion criteria.
4. Preprocessing.
5. Train / validation / test split.
6. Baselines.
7. Proposed method.
8. Hyperparameters.
9. Metrics.
10. Experimental protocol.
11. Repeatability.
12. Results.
13. Statistical stability.
14. Ablation study.
15. Error analysis.
16. Limitations.
17. Reproducibility.

## Dataset discipline

Specify when known:
- source;
- size;
- class distribution;
- missing values;
- balancing;
- transformations;
- entity separation;
- temporal separation;
- leakage risks.

## Metric discipline

Avoid:
> Модель показала высокую точность.

Prefer:
> Значение macro-F1 составило 0.842 против 0.801 у базового метода.

For imbalance, accuracy alone usually requires justification.

## Language-model calls

When a language-model call is part of the method, the paragraph names the decision that changes the result. Write the model name together with the word «модель». If the call sets them, state the temperature, the response length, or the context window, and state the constraint of the system instruction in the author's words or as a short quotation. Say what the model is not allowed to do and why the call is shaped that way. Do not paste the full JSON schema, the code, or the run log. Do not omit such a parameter when it is set. A list of model names does not replace the paragraph.

## Reproducibility

Record where relevant:
- random seed;
- number of runs;
- mean;
- standard deviation;
- confidence interval;
- batch size;
- learning rate;
- epochs;
- early stopping;
- hardware;
- software versions.

## Ablation

If the contribution consists of several components, test them separately where feasible.

## Error analysis

Report:
- frequent error types;
- weak classes;
- failure cases;
- condition-dependent degradation;
- distribution shift sensitivity.

Never manufacture omitted settings or metrics.
