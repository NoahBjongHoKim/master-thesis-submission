# Evaluation Metrics Cheatsheet

This cheatsheet explains all metrics used in the classification evaluation pipeline, from foundational concepts to specialized measures.

---

## Table of Contents

1. [Basic Classification Metrics](#basic-classification-metrics)
2. [Binary Classification Metrics](#binary-classification-metrics)
3. [Multiclass Classification Metrics](#multiclass-classification-metrics)
4. [Multilabel Classification Metrics](#multilabel-classification-metrics)
5. [Set-Based Overlap Metrics](#set-based-overlap-metrics)
6. [Domain-Specific Metrics](#domain-specific-metrics)

---

## Basic Classification Metrics

### Confusion Matrix

A table showing the relationship between actual (true) and predicted labels.

**For Binary Classification:**
```
                 Predicted: 0    Predicted: 1
Actual: 0        TN              FP
Actual: 1        FN              TP
```

- **True Positive (TP)**: Correctly predicted positive class
- **True Negative (TN)**: Correctly predicted negative class
- **False Positive (FP)**: Incorrectly predicted positive (Type I error)
- **False Negative (FN)**: Incorrectly predicted negative (Type II error)

**When to use**: Always! It's the foundation for understanding classifier behavior.

---

## Binary Classification Metrics

### Precision

**Formula**: `Precision = TP / (TP + FP)`

**Interpretation**: Of all items the classifier flagged as positive, what fraction are actually positive?

**Example**: Classifier flags 100 projects as climate-related; 80 truly are.
→ Precision = 80/100 = 0.80

**When to care about high precision**:
- When false positives are costly (e.g., wasting annotation time on irrelevant projects)
- Quality over quantity: you want to be sure that flagged items are correct

---

### Recall (Sensitivity, True Positive Rate)

**Formula**: `Recall = TP / (TP + FN)`

**Interpretation**: Of all truly positive items, what fraction did the classifier find?

**Example**: There are 120 climate-related projects; classifier finds 80.
→ Recall = 80/120 = 0.67

**When to care about high recall**:
- When missing positives is costly (e.g., missing important adaptation projects)
- Completeness matters: you want to find all relevant items

---

### F1-Score

**Formula**: `F1 = 2 × (Precision × Recall) / (Precision + Recall)`

**Interpretation**: Harmonic mean of precision and recall. Balances both concerns.

**Why harmonic mean?** It penalizes extreme values. If either precision or recall is very low, F1 will be low.

**Example**:
- Precision = 0.80, Recall = 0.67 → F1 = 2 × (0.80 × 0.67) / (0.80 + 0.67) = 0.73
- Precision = 0.90, Recall = 0.10 → F1 = 0.18 (heavily penalized!)

**When to use**: When you care about both precision and recall equally.

---

### Accuracy

**Formula**: `Accuracy = (TP + TN) / (TP + TN + FP + FN)`

**Interpretation**: What fraction of all predictions are correct?

**Caution**: Misleading with imbalanced classes!

**Example**: 95% of projects are NOT climate-related. A classifier that always predicts "not climate-related" achieves 95% accuracy but is useless.

**When to use**: Only when classes are roughly balanced (e.g., 40-60% split).

---

---

### Support

**Definition**: The number of actual occurrences of each class in the dataset.

**Example**: In your evaluation set:
- `food=1`: support=45 (45 projects truly have food sector flagged)
- `food=0`: support=155 (155 projects don't)

**Why it matters**: Metrics on low-support classes may be unreliable. An F1-score of 0.80 based on 5 samples is less trustworthy than one based on 100 samples.

---

## Multiclass Classification Metrics

### Macro-Averaged Metrics

**Calculation**: Compute metric for each class separately, then average.

**Example** (3 classes):
- Class A: F1 = 0.90 (support=100)
- Class B: F1 = 0.60 (support=100)
- Class C: F1 = 0.40 (support=10)

Macro F1 = (0.90 + 0.60 + 0.40) / 3 = 0.63

**When to use**: When all classes are equally important, regardless of frequency. Treats rare classes the same as common ones.

---

### Micro-Averaged Metrics

**Calculation**: Aggregate TP, FP, FN across all labels (sectors), then compute precision/recall/F1.

**Example** (3 sectors):
- food: TP=40, FP=10, FN=5
- water: TP=30, FP=5, FN=8
- health: TP=50, FP=12, FN=3

**Totals**: TP=120, FP=27, FN=16

**Micro-averaged metrics**:
- Micro Precision = 120 / (120 + 27) = 0.816
- Micro Recall = 120 / (120 + 16) = 0.882
- Micro F1 = 2 × (0.816 × 0.882) / (0.816 + 0.882) = 0.848

**When to use**:
- Overall multilabel performance across all sectors
- Sectors with more samples (higher support) naturally contribute more to the metric
- Complements macro-averaging (which treats all sectors equally)

**In our pipeline**: Computed across all child sectors (food, water, health, ecosystem, human_habitat, infrastructure, other) to give a single performance measure for the multilabel classification task.

---

### Weighted-Averaged Metrics

**Calculation**: Compute metric for each class, then average weighted by support.

**Example** (3 classes):
- Class A: F1 = 0.90, support=100
- Class B: F1 = 0.60, support=100
- Class C: F1 = 0.40, support=10

Weighted F1 = (0.90×100 + 0.60×100 + 0.40×10) / 210 = 0.76

**When to use**: When you want to account for class imbalance but still care about all classes.

---

### Primary Sector Classification

In our pipeline, the **primary sector** is a single-label multiclass problem:
- Each project is assigned ONE primary sector (food, water, health, ecosystem, human_habitat, infrastructure, other)
- Evaluated using multiclass classification metrics

**Key metrics**:
- **Per-class precision/recall/F1**: How well does the classifier identify each sector as primary?
- **Confusion matrix**: Which sectors are commonly confused? (e.g., does "health" get mislabeled as "water"?)
- **Macro/weighted F1**: Overall performance across all sectors

**NEW: Climate-Linked Primary Sector Metrics**:
- Same as above, but **filtered to projects where the annotator flagged at least one climate link**
- Why? Performance on climate-relevant projects is more important than on non-climate projects
- Answers: "For projects that actually matter (climate-related), how well do we identify the primary sector?"

---

## Multilabel Classification Metrics

### Hamming Loss

**Formula**: `Hamming Loss = (# of incorrect labels) / (# of total labels)`

**Interpretation**: The fraction of labels that are incorrectly predicted (either FP or FN).

**Example**: 3 labels per sample, 100 samples = 300 total labels
- 30 labels are incorrectly predicted
- Hamming Loss = 30/300 = 0.10

**Perfect score**: 0.0 (all labels correct)

**Our context**: Applied to all child sector flags together (food, water, health, ecosystem, human_habitat, infrastructure, other). Measures overall multilabel prediction accuracy.

**When to use**: Quick single-number summary of multilabel performance. Lower is better.

---

### Subset Accuracy (Exact Match)

**Definition**: Fraction of samples where ALL labels are predicted correctly.

**Example**: 100 projects, 20 have every sector flag predicted exactly right.
→ Subset Accuracy = 0.20

**Interpretation**: Very strict! Even one wrong label per sample counts as complete failure.

**Our context**: Not currently computed, but could be added. Useful if you need perfect sector predictions.

---

## Set-Based Overlap Metrics

These metrics measure **how similar two sets are** — in our case, the set of sectors flagged by the annotator vs. the classifier.

### Jaccard Index (Jaccard Similarity)

**Formula**: `Jaccard = |A ∩ B| / |A ∪ B|`

**Interpretation**: What fraction of all mentioned sectors (union) are shared (intersection)?

**Example**:
- Annotator flags: {health, food}
- Classifier flags: {health, food, ecosystem}
- Intersection: {health, food} → size = 2
- Union: {health, food, ecosystem} → size = 3
- Jaccard = 2/3 = 0.67

**Range**: 0.0 (no overlap) to 1.0 (perfect match)

**When to use**:
- Symmetric measure: treats annotator and classifier equally
- Standard choice for set similarity
- Penalizes both missing sectors (FN) and extra sectors (FP)

---

### Precision-Style Overlap

**Formula**: `Precision-style = |A ∩ B| / |B|`

where A = annotator's flagged sectors, B = classifier's flagged sectors

**Interpretation**: Of all sectors the classifier flagged, what fraction are correct?

**Example** (same as above):
- Precision-style = 2/3 = 0.67

**When to use**: When you care more about the quality of classifier predictions. Asks: "Is the classifier flagging spurious sectors?"

---

### Recall-Style Overlap

**Formula**: `Recall-style = |A ∩ B| / |A|`

where A = annotator's flagged sectors, B = classifier's flagged sectors

**Interpretation**: Of all sectors the annotator flagged, what fraction did the classifier find?

**Example** (same as above):
- Recall-style = 2/2 = 1.0

**When to use**: When you care more about completeness. Asks: "Is the classifier missing important sectors?"

---

### Why Report All Three?

Different metrics answer different questions:

| Metric | Question Answered | Use Case |
|--------|-------------------|----------|
| **Jaccard** | Overall set similarity? | Balanced view of agreement |
| **Precision-style** | Are predicted sectors correct? | Minimize false sector flags |
| **Recall-style** | Are true sectors found? | Ensure no important sectors missed |

In practice:
- **High Jaccard** (e.g., > 0.70): Strong overall agreement
- **High Precision, Low Recall**: Classifier is conservative (flags few sectors, mostly correct)
- **Low Precision, High Recall**: Classifier is liberal (flags many sectors, some spurious)

---

## Domain-Specific Metrics

### Any Climate Link (Binary)

**What it measures**: Does the project have ANY climate adaptation relevance?

**How computed**:
- Predicted: 1 if ANY child sector is flagged, else 0
- Ground truth: From `true_any_climate_link` column (or derived from OR of all child annotations)

**Why it matters**: This is the "top-level" filter. If this fails, the project won't be considered climate-relevant at all, regardless of sector classification accuracy.

**Key metrics**: Precision, Recall, F1, AUC-ROC (standard binary classification)

---

### n_annotated

**Definition**: Number of projects with ground-truth annotations for this metric.

**Why it matters**:
- Rows with `NaN` in ground truth are excluded from evaluation
- If `n_annotated` is low (e.g., < 30), metrics may be unreliable due to small sample size

**Our context**: Some child sectors may have fewer annotations than others. Always check `n_annotated` when interpreting per-sector metrics.

---

### n_positive_true vs n_positive_pred

**Definitions**:
- `n_positive_true`: Number of projects where annotator flagged the sector
- `n_positive_pred`: Number of projects where classifier flagged the sector

**What it reveals**:
- **n_pred >> n_true**: Classifier is over-flagging (many false positives)
- **n_pred << n_true**: Classifier is under-flagging (many false negatives)
- **n_pred ≈ n_true**: Balanced (but doesn't mean they're the *same* projects!)

**Example**:
- `food`: n_true=40, n_pred=65 → Classifier flags food too often
- `ecosystem`: n_true=50, n_pred=30 → Classifier misses ecosystem projects

---

## How to Read the Evaluation Report

### 1. Start with "Any Climate Link"
- Check precision/recall/F1
- If recall is low, you're missing climate-relevant projects (bad!)
- If precision is low, you're flagging non-climate projects (wastes annotation time)

### 2. Check Multilabel Aggregate Metrics
- **Hamming Loss**: Overall error rate across all sector labels (aim for < 0.10)
- **Micro-averaged F1**: Overall performance weighted by frequency (aim for > 0.70)
- These give you a quick single-number summary of multilabel performance

### 3. Check Primary Sector (ALL PROJECTS)
- Confusion matrix: which sectors are confused?
- Macro/weighted F1: overall primary sector identification quality

### 4. Check Primary Sector (CLIMATE-LINKED ONLY)
- Same as above, but filtered to projects that matter
- This is usually more important than the "all projects" metric
- Lower performance here means you're misidentifying sectors for relevant projects

### 5. Review Sector Overlap Metrics
- Jaccard: overall set agreement (aim for > 0.60)
- Precision-style: are flagged sectors mostly correct? (aim for > 0.70)
- Recall-style: are true sectors being found? (aim for > 0.70)

### 6. Inspect Per-Child Binary Metrics
- Identify weak sectors (low F1)
- Check n_annotated: is sample size sufficient?
- Compare n_true vs n_pred: over/under-flagging?

---

## Practical Thresholds and Benchmarks

### What's "Good"?

These are rough guidelines, not strict rules:

| Metric | Weak | Acceptable | Good | Excellent |
|--------|------|------------|------|-----------|
| **Precision** | < 0.50 | 0.50-0.70 | 0.70-0.85 | > 0.85 |
| **Recall** | < 0.50 | 0.50-0.70 | 0.70-0.85 | > 0.85 |
| **F1-Score** | < 0.50 | 0.50-0.70 | 0.70-0.85 | > 0.85 |
| **Jaccard** | < 0.40 | 0.40-0.60 | 0.60-0.80 | > 0.80 |
| **Hamming Loss** | > 0.20 | 0.10-0.20 | 0.05-0.10 | < 0.05 |

**Context matters**:
- Climate adaptation is subjective → lower inter-annotator agreement → lower ceiling on metrics
- High-stakes decisions (e.g., funding allocation) → demand higher precision
- Exploratory research (e.g., trend analysis) → can tolerate lower recall

---

## Common Pitfalls

### 1. Ignoring Class Imbalance
**Problem**: Accuracy looks great (95%) but classifier just predicts majority class.
**Solution**: Focus on F1, AUC-ROC, and per-class metrics.

### 2. Overfitting to Rare Classes
**Problem**: Perfect F1 (1.0) on a class with support=2.
**Solution**: Check support; don't trust metrics on tiny samples.

### 3. Confusing Micro and Macro Averages
**Problem**: Macro F1 = 0.60, Micro F1 = 0.85. Which is better?
**Solution**: Depends on your goal. Macro treats all classes equally; micro weights by frequency.

### 4. Ignoring the Confusion Matrix
**Problem**: F1 = 0.70 looks OK, but confusion matrix shows systematic errors (e.g., "water" always misclassified as "infrastructure").
**Solution**: Always inspect the confusion matrix for patterns.

### 5. Cherry-Picking Metrics
**Problem**: Reporting only the best-looking metric.
**Solution**: Report precision, recall, F1 together. They tell different parts of the story.

---

## Summary: Metric Decision Tree

```
START: What are you evaluating?

├─ Binary classification (one label, yes/no)
│  ├─ Balanced classes? → Accuracy, F1, AUC-ROC
│  └─ Imbalanced classes? → Precision, Recall, F1, AUC-ROC (ignore Accuracy)
│
├─ Multiclass classification (one label, multiple choices)
│  ├─ All classes equally important? → Macro-averaged F1
│  ├─ Frequent classes more important? → Weighted-averaged F1
│  └─ Want to see per-class performance? → Confusion matrix + per-class precision/recall
│
├─ Multilabel classification (multiple labels per sample)
│  ├─ Quick overall summary? → Hamming Loss
│  ├─ Per-label performance? → Per-label precision/recall/F1
│  └─ Need perfect predictions? → Subset Accuracy
│
└─ Set similarity (comparing flagged items)
   ├─ Symmetric comparison? → Jaccard Index
   ├─ Focus on prediction quality? → Precision-style overlap
   └─ Focus on finding all true items? → Recall-style overlap
```

---

## Further Reading

- **Precision-Recall Trade-off**: [scikit-learn guide](https://scikit-learn.org/stable/auto_examples/model_selection/plot_precision_recall.html)
- **Multilabel Classification**: [A survey (Madjarov et al., 2012)](https://link.springer.com/article/10.1007/s10994-012-5275-x)
- **Micro vs Macro Averaging**: [scikit-learn documentation](https://scikit-learn.org/stable/modules/model_evaluation.html#from-binary-to-multiclass-and-multilabel)
- **Inter-Annotator Agreement**: See `iaa.py` and Cohen's Kappa / Krippendorff's Alpha

---

**Last Updated**: 2026-02-26