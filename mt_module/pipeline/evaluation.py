import pandas as pd
from mt_module.pipeline import pipeline_utils
from sklearn.metrics import classification_report, confusion_matrix, hamming_loss
import numpy as np
import os
import sys
from loguru import logger

# --- Configuration ---
# This file name will be SET BY pipeline_coordinator.py
REHYDRATED_EVAL_FILE = ""

# Classification dimensions (includes all dimension configs)
CLASSIFICATION_DIMENSIONS = {}

# Prompt debug settings (set by pipeline_coordinator.py)
PROMPT_DEBUG = False
PROMPT_DEBUG_SAMPLE_SIZE = 10


# ---------------------------------------------------------------------------
# Column preparation
# ---------------------------------------------------------------------------

def add_any_climate_link_columns(df, dim_config, true_prefix):
    """
    Add 'any_climate_link' (predicted) and 'true_any_climate_link' (ground
    truth) binary columns to df, derived from the children of a prompt_chain
    dimension.

    Predicted  : 1 if the sum of all child prediction columns > 0, else 0.
                 Child prediction columns carry no prefix by convention.
    Ground truth: uses {true_prefix}overall_adaptation when present; otherwise
                  1 if the sum of true child columns > 0.  Rows where no child
                  true column is annotated get NaN (= excluded from evaluation).

    Returns df (columns added in-place).
    """
    # --- predicted ---
    child_pred_cols = [c for c in dim_config.children if c in df.columns]
    if child_pred_cols:
        df['any_climate_link'] = (
            df[child_pred_cols].fillna(0).sum(axis=1) > 0
        ).astype(int)
    else:
        logger.warning("No child prediction columns found — skipping any_climate_link pred column.")

    # --- ground truth ---
    overall_col = f"{true_prefix}overall_adaptation"
    if overall_col in df.columns:
        df['true_any_climate_link'] = df[overall_col]
        logger.info(f"any_climate_link ground truth sourced from '{overall_col}'.")
    else:
        child_true_cols = [
            f"{true_prefix}{c}" for c in dim_config.children
            if f"{true_prefix}{c}" in df.columns
        ]
        if child_true_cols:
            child_true_df = df[child_true_cols]
            any_annotated = child_true_df.notna().any(axis=1)
            df['true_any_climate_link'] = np.where(
                any_annotated,
                (child_true_df.fillna(0).sum(axis=1) > 0).astype(int),
                np.nan,
            )
            logger.info("any_climate_link ground truth sourced from OR of true child columns.")
        else:
            logger.warning("No ground truth columns found — skipping any_climate_link true column.")

    return df


# ---------------------------------------------------------------------------
# Per-dimension evaluators
# ---------------------------------------------------------------------------

def evaluate_binary_dimension(df, dim_name, true_col, pred_col):
    """
    Evaluate a binary (0/1) classification dimension.

    Rows where true_col is NaN are treated as unannotated and excluded from all
    metrics.  n_annotated reflects the count before exclusion.

    Args:
        df: DataFrame with evaluation data
        dim_name: Name used for logging
        true_col: Column name for ground truth (NaN = unannotated)
        pred_col: Column name for predictions

    Returns:
        Dictionary with evaluation metrics, or None if no annotated rows.
    """
    logger.info(f"Evaluating binary dimension: {dim_name}")

    if true_col not in df.columns or pred_col not in df.columns:
        logger.error(f"Missing columns for binary dimension '{dim_name}': {true_col}, {pred_col}")
        return None

    y_true_raw = df[true_col]
    n_annotated = int(y_true_raw.notna().sum())

    if n_annotated == 0:
        logger.warning(f"[{dim_name}] No annotated rows — skipping binary metrics.")
        return None

    mask = y_true_raw.notna()
    y_true = y_true_raw[mask].astype(int)
    y_pred = df[pred_col][mask].fillna(0).astype(int)

    all_labels = sorted(set(y_true) | set(y_pred))
    report = classification_report(y_true, y_pred, labels=all_labels, zero_division=0, output_dict=True)
    cm = confusion_matrix(y_true, y_pred, labels=all_labels)

    return {
        'type': 'binary',
        'report': report,
        'confusion_matrix': cm,
        'labels': all_labels,
        'n_annotated': n_annotated,
        'n_positive_true': int(y_true.sum()),
        'n_positive_pred': int(y_pred.sum()),
    }


def evaluate_label_dimension(df, dim_name, dim_config, true_col_prefix, pred_col_prefix):
    """
    Evaluate a single-label classification dimension.

    Args:
        df: DataFrame with evaluation data
        dim_name: Name of the dimension
        dim_config: Configuration for this dimension
        true_col_prefix: Prefix for ground truth columns
        pred_col_prefix: Prefix for predicted columns

    Returns:
        Dictionary with evaluation metrics
    """
    logger.info(f"Evaluating single-label dimension: {dim_name}")

    true_col = f"{true_col_prefix}{dim_name}"
    pred_col = f"{pred_col_prefix}{dim_name}"

    if true_col not in df.columns or pred_col not in df.columns:
        logger.error(f"Missing columns for dimension '{dim_name}': {true_col}, {pred_col}")
        return None

    y_true = df[true_col].fillna(dim_config.categories[0] if dim_config.categories else 'UNKNOWN')
    y_pred = df[pred_col].fillna(dim_config.categories[0] if dim_config.categories else 'UNKNOWN')

    y_true = y_true.astype(str).str.strip().str.upper()
    y_pred = y_pred.astype(str).str.strip().str.upper()

    all_labels = sorted(list(set(y_true) | set(y_pred)))
    report = classification_report(y_true, y_pred, labels=all_labels, zero_division=0, output_dict=True)
    cm = confusion_matrix(y_true, y_pred, labels=all_labels)

    return {
        'type': 'label',
        'report': report,
        'confusion_matrix': cm,
        'labels': all_labels,
        'y_true': y_true,
        'y_pred': y_pred,
    }


def compute_sector_overlap_metrics(df, dim_config, true_col_prefix, pred_col_prefix):
    """
    Compute per-project sector overlap metrics between annotator and classifier.

    For each project, compares the set of flagged sectors (where value == 1):
    - Jaccard: |intersection| / |union|
    - Precision-style: |intersection| / |predicted|
    - Recall-style: |intersection| / |annotated|

    Args:
        df: DataFrame with evaluation data
        dim_config: PromptChainDimension config
        true_col_prefix: Prefix for ground truth columns
        pred_col_prefix: Prefix for predicted columns

    Returns:
        Dictionary with mean overlap metrics across all projects
    """
    jaccard_scores = []
    precision_scores = []
    recall_scores = []

    for idx, row in df.iterrows():
        # Collect flagged sectors from annotator
        ann_flagged = set()
        for child_name in dim_config.children:
            true_col = f"{true_col_prefix}{child_name}"
            if true_col in df.columns and pd.notna(row[true_col]) and int(row[true_col]) == 1:
                ann_flagged.add(child_name)

        # Collect flagged sectors from classifier
        llm_flagged = set()
        for child_name in dim_config.children:
            pred_col = f"{pred_col_prefix}{child_name}"
            if pred_col in df.columns and pd.notna(row[pred_col]) and int(row[pred_col]) == 1:
                llm_flagged.add(child_name)

        # Skip if annotator flagged nothing (unannotated row)
        if len(ann_flagged) == 0:
            continue

        # Compute set metrics
        intersection = ann_flagged & llm_flagged
        union = ann_flagged | llm_flagged

        # Jaccard index
        if len(union) > 0:
            jaccard_scores.append(len(intersection) / len(union))

        # Precision-style: what fraction of predicted sectors are correct
        if len(llm_flagged) > 0:
            precision_scores.append(len(intersection) / len(llm_flagged))
        else:
            # Classifier predicted nothing; perfect if annotator also flagged nothing
            precision_scores.append(1.0 if len(ann_flagged) == 0 else 0.0)

        # Recall-style: what fraction of true sectors were found
        if len(ann_flagged) > 0:
            recall_scores.append(len(intersection) / len(ann_flagged))

    return {
        'jaccard_mean': float(np.mean(jaccard_scores)) if jaccard_scores else None,
        'jaccard_std': float(np.std(jaccard_scores)) if jaccard_scores else None,
        'precision_mean': float(np.mean(precision_scores)) if precision_scores else None,
        'precision_std': float(np.std(precision_scores)) if precision_scores else None,
        'recall_mean': float(np.mean(recall_scores)) if recall_scores else None,
        'recall_std': float(np.std(recall_scores)) if recall_scores else None,
        'n_projects': len(jaccard_scores),
    }


def evaluate_prompt_chain_dimension(df, dim_name, dim_config, true_col_prefix, pred_col_prefix):
    """
    Evaluate a prompt_chain dimension.

    The primary label is evaluated as single-label classification.  Each child
    column is evaluated as an independent binary classifier via
    evaluate_binary_dimension.  A multilabel Hamming loss across all children
    is also computed.

    Note: the end-to-end any_climate_link metric is evaluated separately as a
    top-level binary dimension (see add_any_climate_link_columns /
    evaluate_binary_dimension in evaluate_performance).

    Returns:
        Dictionary with 'primary', per-child, '_hamming_loss', '_sector_overlap',
        and 'primary_climate_linked_only' results.
    """
    logger.info(f"Evaluating prompt_chain dimension: {dim_name}")

    results = {}

    # --- primary label (single-label) for ALL projects ---
    store_as = dim_config.parent.store_primary_as
    true_col = f"{true_col_prefix}{store_as}"
    pred_col = f"{pred_col_prefix}{store_as}"

    if true_col in df.columns and pred_col in df.columns:
        y_true = df[true_col].fillna("other").astype(str).str.strip().str.lower()
        y_pred = df[pred_col].fillna("other").astype(str).str.strip().str.lower()
        all_labels = sorted(set(y_true) | set(y_pred))
        report = classification_report(y_true, y_pred, labels=all_labels, zero_division=0, output_dict=True)
        cm = confusion_matrix(y_true, y_pred, labels=all_labels)
        results['primary'] = {
            'type': 'label',
            'column': store_as,
            'report': report,
            'confusion_matrix': cm,
            'labels': all_labels,
        }
    else:
        logger.warning(f"Missing primary columns for '{dim_name}': {true_col}, {pred_col}")

    # --- primary label for CLIMATE-LINKED projects only ---
    true_any_climate = f"{true_col_prefix}any_climate_link"
    if true_any_climate in df.columns or 'true_any_climate_link' in df.columns:
        # Use the column name that exists
        climate_col = 'true_any_climate_link' if 'true_any_climate_link' in df.columns else true_any_climate

        # Filter to projects with at least one climate link flagged by annotator
        df_climate = df[df[climate_col].notna() & (df[climate_col] == 1)].copy()

        if len(df_climate) > 0 and true_col in df.columns and pred_col in df.columns:
            y_true_climate = df_climate[true_col].fillna("other").astype(str).str.strip().str.lower()
            y_pred_climate = df_climate[pred_col].fillna("other").astype(str).str.strip().str.lower()
            all_labels_climate = sorted(set(y_true_climate) | set(y_pred_climate))
            report_climate = classification_report(
                y_true_climate, y_pred_climate, labels=all_labels_climate, zero_division=0, output_dict=True
            )
            cm_climate = confusion_matrix(y_true_climate, y_pred_climate, labels=all_labels_climate)
            results['primary_climate_linked_only'] = {
                'type': 'label',
                'column': store_as,
                'report': report_climate,
                'confusion_matrix': cm_climate,
                'labels': all_labels_climate,
                'n_projects': len(df_climate),
            }
            logger.info(f"Evaluated primary sector for {len(df_climate)} climate-linked projects")
        else:
            logger.warning("No climate-linked projects found for filtered primary sector evaluation")
    else:
        logger.warning("true_any_climate_link column not found — skipping climate-linked primary evaluation")

    # --- per-child binary columns ---
    # Also collect full-df vectors (fillna(0)) for multilabel Hamming loss.
    child_true_vectors = []
    child_pred_vectors = []

    for child_name in dim_config.children:
        true_col = f"{true_col_prefix}{child_name}"
        pred_col = f"{pred_col_prefix}{child_name}"

        child_result = evaluate_binary_dimension(df, f"{dim_name}.{child_name}", true_col, pred_col)
        if child_result is None:
            continue

        results[child_name] = child_result

        # Collect for Hamming loss using the full df (fillna(0) so arrays are aligned)
        child_true_vectors.append(df[true_col].fillna(0).astype(int).values)
        child_pred_vectors.append(df[pred_col].fillna(0).astype(int).values)

    # --- multilabel Hamming loss across all children ---
    if len(child_true_vectors) > 1:
        Y_true = np.column_stack(child_true_vectors)
        Y_pred = np.column_stack(child_pred_vectors)
        results['_hamming_loss'] = float(hamming_loss(Y_true, Y_pred))
    else:
        results['_hamming_loss'] = None

    # --- micro-averaged metrics across all children ---
    # Aggregate TP, FP, FN across all child sectors
    total_tp = sum(
        int(((results[child]['report'].get(1, {}) or results[child]['report'].get('1', {})).get('support', 0) *
             (results[child]['report'].get(1, {}) or results[child]['report'].get('1', {})).get('recall', 0)))
        for child in dim_config.children
        if child in results and results[child] is not None and 'report' in results[child]
    )
    total_fp = sum(
        results[child]['n_positive_pred'] - int(((results[child]['report'].get(1, {}) or results[child]['report'].get('1', {})).get('support', 0) *
             (results[child]['report'].get(1, {}) or results[child]['report'].get('1', {})).get('recall', 0)))
        for child in dim_config.children
        if child in results and results[child] is not None and 'report' in results[child]
    )
    total_fn = sum(
        results[child]['n_positive_true'] - int(((results[child]['report'].get(1, {}) or results[child]['report'].get('1', {})).get('support', 0) *
             (results[child]['report'].get(1, {}) or results[child]['report'].get('1', {})).get('recall', 0)))
        for child in dim_config.children
        if child in results and results[child] is not None and 'report' in results[child]
    )

    micro_precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) > 0 else 0.0
    micro_recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) > 0 else 0.0
    micro_f1 = 2 * (micro_precision * micro_recall) / (micro_precision + micro_recall) if (micro_precision + micro_recall) > 0 else 0.0

    results['_micro_avg'] = {
        'precision': float(micro_precision),
        'recall': float(micro_recall),
        'f1': float(micro_f1),
        'total_tp': total_tp,
        'total_fp': total_fp,
        'total_fn': total_fn,
    }

    # --- sector overlap metrics ---
    overlap_metrics = compute_sector_overlap_metrics(df, dim_config, true_col_prefix, pred_col_prefix)
    results['_sector_overlap'] = overlap_metrics
    logger.info(f"Computed sector overlap metrics for {overlap_metrics.get('n_projects', 0)} projects")

    return results


# ---------------------------------------------------------------------------
# Reporting helpers
# ---------------------------------------------------------------------------

def _get_positive_class_stats(report: dict) -> dict:
    """
    Extract precision/recall/f1 for the positive class (label == 1) from a
    classification_report dict.  sklearn may key the entry as int 1, np.int64,
    or string '1' depending on the input dtype — this helper checks all three.
    """
    for key in (1, '1'):
        if key in report:
            return report[key]
    for key, val in report.items():
        if str(key) == '1' and isinstance(val, dict):
            return val
    return {}


def _print_binary_metrics(metrics, indent=""):
    """Print classification report and confusion matrix for a binary result dict."""
    print(f"{indent}n_annotated={metrics.get('n_annotated', '—')}  "
          f"n_pos_true={metrics.get('n_positive_true', '—')}  "
          f"n_pos_pred={metrics.get('n_positive_pred', '—')}")
    print(f"\n{indent}--- Classification Report ---")
    print(pd.DataFrame(metrics['report']).transpose().to_string())
    print(f"\n{indent}--- Confusion Matrix ---")
    print(pd.DataFrame(
        metrics['confusion_matrix'],
        index=[f"True_{l}" for l in metrics['labels']],
        columns=[f"Pred_{l}" for l in metrics['labels']],
    ).to_string())


def print_evaluation_report(results):
    """
    Print a comprehensive evaluation report for all dimensions.

    Args:
        results: Dictionary mapping dimension names to their evaluation results
    """
    print("\n" + "=" * 80)
    print("EVALUATION REPORT")
    print("=" * 80)

    for dim_name, metrics in results.items():
        if metrics is None:
            continue

        print(f"\n{'─' * 80}")

        if metrics.get('type') == 'label':
            print(f"DIMENSION: {dim_name} (LABEL)")
            print(f"{'─' * 80}")
            print("\n--- Classification Report ---")
            print(pd.DataFrame(metrics['report']).transpose().to_string())
            print("\n--- Confusion Matrix ---")
            print(pd.DataFrame(
                metrics['confusion_matrix'],
                index=[f"True_{l}" for l in metrics['labels']],
                columns=[f"Pred_{l}" for l in metrics['labels']],
            ).to_string())

        elif metrics.get('type') == 'binary':
            print(f"DIMENSION: {dim_name} (BINARY)")
            print(f"{'─' * 80}")
            _print_binary_metrics(metrics)

        elif metrics.get('type') == 'prompt_chain':
            print(f"DIMENSION: {dim_name} (PROMPT_CHAIN)")
            print(f"{'─' * 80}")

            # --- Hamming loss ---
            hl = metrics.get('_hamming_loss')
            if hl is not None:
                print(f"\n  Hamming Loss (children, multilabel): {hl:.4f}  (0=perfect)")

            # --- Micro-averaged metrics ---
            micro = metrics.get('_micro_avg')
            if micro is not None:
                print(f"\n  --- Micro-Averaged Metrics (All Children) ---")
                print(f"  Precision: {micro['precision']:.3f}")
                print(f"  Recall   : {micro['recall']:.3f}")
                print(f"  F1-Score : {micro['f1']:.3f}")
                print(f"  (TP={micro['total_tp']}, FP={micro['total_fp']}, FN={micro['total_fn']})")

            # --- Sector overlap metrics ---
            overlap = metrics.get('_sector_overlap')
            if overlap is not None and overlap.get('n_projects', 0) > 0:
                print(f"\n  --- Sector Overlap Metrics (Set Similarity) ---")
                print(f"  Projects analyzed: {overlap['n_projects']}")
                print(f"  Jaccard Index    : {overlap['jaccard_mean']:.3f} ± {overlap['jaccard_std']:.3f}  (|intersection| / |union|)")
                print(f"  Precision-style  : {overlap['precision_mean']:.3f} ± {overlap['precision_std']:.3f}  (|intersection| / |predicted|)")
                print(f"  Recall-style     : {overlap['recall_mean']:.3f} ± {overlap['recall_std']:.3f}  (|intersection| / |annotated|)")

            # --- Primary sector report (ALL projects) ---
            if 'primary' in metrics and metrics['primary'] is not None:
                sub = metrics['primary']
                label = f"primary ({sub.get('column', 'primary_sector')}) — ALL PROJECTS"
                print(f"\n  --- {label} (LABEL) ---")
                print(pd.DataFrame(sub['report']).transpose().to_string())
                print(f"\n  --- Confusion Matrix: {label} ---")
                print(pd.DataFrame(
                    sub['confusion_matrix'],
                    index=[f"True_{l}" for l in sub['labels']],
                    columns=[f"Pred_{l}" for l in sub['labels']],
                ).to_string())

            # --- Primary sector report (CLIMATE-LINKED projects only) ---
            if 'primary_climate_linked_only' in metrics and metrics['primary_climate_linked_only'] is not None:
                sub_climate = metrics['primary_climate_linked_only']
                label_climate = f"primary ({sub_climate.get('column', 'primary_sector')}) — CLIMATE-LINKED ONLY"
                print(f"\n  --- {label_climate} (LABEL) ---")
                print(f"  Projects with climate link: {sub_climate['n_projects']}")
                print(pd.DataFrame(sub_climate['report']).transpose().to_string())
                print(f"\n  --- Confusion Matrix: {label_climate} ---")
                print(pd.DataFrame(
                    sub_climate['confusion_matrix'],
                    index=[f"True_{l}" for l in sub_climate['labels']],
                    columns=[f"Pred_{l}" for l in sub_climate['labels']],
                ).to_string())

            # --- Per-child summary table ---
            child_keys = [
                k for k in metrics
                if k not in ('type', '_hamming_loss', '_micro_avg', '_sector_overlap', 'primary', 'primary_climate_linked_only')
                and isinstance(metrics[k], dict)
            ]
            if child_keys:
                print(f"\n  --- Per-child binary summary ---")
                summary_rows = []
                for child_name in child_keys:
                    sm = metrics[child_name]
                    pos = _get_positive_class_stats(sm['report'])
                    summary_rows.append({
                        'child':       child_name,
                        'n_annotated': sm.get('n_annotated', '—'),
                        'n_pos_true':  sm.get('n_positive_true', '—'),
                        'n_pos_pred':  sm.get('n_positive_pred', '—'),
                        'precision':   round(pos.get('precision', 0), 3),
                        'recall':      round(pos.get('recall', 0), 3),
                        'f1':          round(pos.get('f1-score', 0), 3),
                    })

                # Compute macro-average (unweighted mean across children)
                precisions = [row['precision'] for row in summary_rows]
                recalls = [row['recall'] for row in summary_rows]
                f1s = [row['f1'] for row in summary_rows]

                summary_rows.append({
                    'child':       '─────────────',
                    'n_annotated': '',
                    'n_pos_true':  '',
                    'n_pos_pred':  '',
                    'precision':   '',
                    'recall':      '',
                    'f1':          '',
                })
                summary_rows.append({
                    'child':       'macro-avg',
                    'n_annotated': '',
                    'n_pos_true':  sum(row['n_pos_true'] for row in summary_rows[:-1] if isinstance(row['n_pos_true'], int)),
                    'n_pos_pred':  sum(row['n_pos_pred'] for row in summary_rows[:-1] if isinstance(row['n_pos_pred'], int)),
                    'precision':   round(np.mean(precisions), 3),
                    'recall':      round(np.mean(recalls), 3),
                    'f1':          round(np.mean(f1s), 3),
                })

                # Compute weighted-average (weighted by support = n_pos_true)
                supports = [row['n_pos_true'] for row in summary_rows[:-2] if isinstance(row['n_pos_true'], int)]
                total_support = sum(supports)

                if total_support > 0:
                    weighted_precision = sum(
                        summary_rows[i]['precision'] * supports[i]
                        for i in range(len(supports))
                    ) / total_support
                    weighted_recall = sum(
                        summary_rows[i]['recall'] * supports[i]
                        for i in range(len(supports))
                    ) / total_support
                    weighted_f1 = sum(
                        summary_rows[i]['f1'] * supports[i]
                        for i in range(len(supports))
                    ) / total_support

                    summary_rows.append({
                        'child':       'weighted-avg',
                        'n_annotated': '',
                        'n_pos_true':  total_support,
                        'n_pos_pred':  '',
                        'precision':   round(weighted_precision, 3),
                        'recall':      round(weighted_recall, 3),
                        'f1':          round(weighted_f1, 3),
                    })

                print(pd.DataFrame(summary_rows).to_string(index=False))

    print("\n" + "=" * 80)


# ---------------------------------------------------------------------------
# Prompt debug report
# ---------------------------------------------------------------------------

def _print_project_details(row, idx, df, dim_config, true_prefix, pred_prefix, text_col="text"):
    """
    Helper function to print detailed information for a single project row.
    Reused across different sections of the prompt debug report.
    """
    store_as = dim_config.parent.store_primary_as
    cot_col = f"{store_as}_cot"
    sec_col = f"{store_as}_secondaries"

    text = str(row.get(text_col, "")) if text_col in df.columns else "(text not available)"

    # Annotator info
    ann_primary_col = f"{true_prefix}{store_as}"
    ann_primary = str(row[ann_primary_col]) if ann_primary_col in df.columns else "N/A"
    ann_flagged = [
        child_name for child_name in dim_config.children
        if f"{true_prefix}{child_name}" in df.columns
        and pd.notna(row[f"{true_prefix}{child_name}"])
        and int(row[f"{true_prefix}{child_name}"]) == 1
    ]

    # LLM info
    llm_primary_col = f"{pred_prefix}{store_as}"
    llm_primary = str(row[llm_primary_col]) if llm_primary_col in df.columns else "N/A"
    llm_secondaries = str(row.get(sec_col, "")) if sec_col in df.columns else ""
    llm_flagged = [
        child_name for child_name in dim_config.children
        if f"{pred_prefix}{child_name}" in df.columns
        and pd.notna(row[f"{pred_prefix}{child_name}"])
        and int(row[f"{pred_prefix}{child_name}"]) == 1
    ]

    # Get all mentioned sectors (primary + secondaries) for reasoning display
    llm_mentioned = [llm_primary.strip().lower()]
    if llm_secondaries:
        secondary_list = [s.strip().lower() for s in llm_secondaries.split("|") if s.strip()]
        llm_mentioned.extend(secondary_list)
    # Filter to only include sectors that have child configs
    llm_mentioned = [s for s in llm_mentioned if s in dim_config.children]

    cot = str(row.get(cot_col, "")) if cot_col in df.columns else "(cot not stored)"

    print(f"\n  [Row {idx}]")
    print(f"  ANNOTATOR:")
    print(f"    Primary : {ann_primary}")
    print(f"    Flagged : {', '.join(ann_flagged) if ann_flagged else '(none)'}")
    print(f"  LLM:")
    print(f"    Primary    : {llm_primary}")
    print(f"    Secondaries: {llm_secondaries if llm_secondaries else '(none)'}")
    print(f"    Flagged    : {', '.join(llm_flagged) if llm_flagged else '(none)'}")
    print(f"  COT: {cot if cot else '(empty)'}")

    # Show reasoning for all mentioned children (primary + secondaries)
    if llm_mentioned:
        print(f"  PER-CHILD REASONING (for mentioned sectors):")
        for cn in llm_mentioned:
            r_col = f"{cn}_reasoning"
            reasoning = str(row.get(r_col, "")) if r_col in df.columns else "(not stored)"
            flag_status = "FLAGGED" if cn in llm_flagged else "NOT FLAGGED"
            print(f"    [{cn}] ({flag_status}) {reasoning if reasoning else '(empty)'}")

    print(f"  TEXT:")
    for line in text.splitlines():
        print(f"    {line}")


def print_prompt_debug_report(df, dim_name, dim_config, true_prefix, pred_prefix, sample_size, text_col="text"):
    """
    Print a Prompt Debug Report for a prompt_chain dimension.

    For primary_sector and each child category, samples up to `sample_size`
    misaligned rows and prints full context:
      - Annotator: primary + all flagged categories
      - LLM: primary + secondaries + all flagged sectors + CoT + per-child reasoning

    Args:
        df: DataFrame with evaluation data (must include text column and debug columns)
        dim_name: Name of the prompt_chain dimension
        dim_config: PromptChainDimension config object
        true_prefix: Column prefix for ground-truth labels (e.g. 'true_')
        pred_prefix: Column prefix for predicted labels (e.g. '')
        sample_size: Maximum misaligned samples to show per category
        text_col: Name of the column containing the raw project text
    """
    store_as = dim_config.parent.store_primary_as

    print("\n" + "=" * 80)
    print("PROMPT DEBUG REPORT")
    print(f"Dimension: {dim_name}  |  sample_size={sample_size}")
    print("=" * 80)

    # ── primary_sector ────────────────────────────────────────────────────────
    true_col = f"{true_prefix}{store_as}"
    pred_col = f"{pred_prefix}{store_as}"

    if true_col in df.columns and pred_col in df.columns:
        y_true = df[true_col].astype(str).str.strip().str.lower()
        y_pred = df[pred_col].astype(str).str.strip().str.lower()
        misaligned = df[y_true != y_pred]
        sample = misaligned.sample(n=min(sample_size, len(misaligned)), random_state=42) if len(misaligned) > 0 else misaligned

        print(f"\n{'─' * 80}")
        print(f"  PRIMARY SECTOR  —  {len(misaligned)} misaligned rows  (showing {len(sample)})")
        print(f"{'─' * 80}")

        for idx, row in sample.iterrows():
            _print_project_details(row, idx, df, dim_config, true_prefix, pred_prefix, text_col)
    else:
        print(f"\n  [primary_sector] columns missing: {true_col}, {pred_col}")

    # ── per-child categories ──────────────────────────────────────────────────
    for child_name in dim_config.children:
        true_col = f"{true_prefix}{child_name}"
        pred_col = f"{pred_prefix}{child_name}"

        if true_col not in df.columns or pred_col not in df.columns:
            print(f"\n  [child: {child_name}] columns missing: {true_col}, {pred_col}")
            continue

        y_true = df[true_col].fillna(0).astype(int)
        y_pred = df[pred_col].fillna(0).astype(int)
        misaligned = df[y_true != y_pred]
        sample = misaligned.sample(n=min(sample_size, len(misaligned)), random_state=42) if len(misaligned) > 0 else misaligned

        print(f"\n{'─' * 80}")
        print(f"  CHILD: {child_name.upper()}  —  {len(misaligned)} misaligned rows  (showing {len(sample)})")
        print(f"{'─' * 80}")

        for idx, row in sample.iterrows():
            _print_project_details(row, idx, df, dim_config, true_prefix, pred_prefix, text_col)

    # ── any_climate_link false positives ──────────────────────────────────────
    if 'any_climate_link' in df.columns and 'true_any_climate_link' in df.columns:
        # Find false positives: predicted=1, true=0
        fp_mask = (df['any_climate_link'] == 1) & (df['true_any_climate_link'] == 0)
        fp_df = df[fp_mask]

        print(f"\n{'─' * 80}")
        print(f"  FALSE POSITIVES: any_climate_link  —  {len(fp_df)} projects")
        print(f"  (predicted climate link = 1, true climate link = 0)")
        print(f"{'─' * 80}")

        if len(fp_df) > 0:
            for idx, row in fp_df.iterrows():
                _print_project_details(row, idx, df, dim_config, true_prefix, pred_prefix, text_col)
        else:
            print(f"\n  No false positives found!")

    # ── any_climate_link false negatives ──────────────────────────────────────
    if 'any_climate_link' in df.columns and 'true_any_climate_link' in df.columns:
        # Find false negatives: predicted=0, true=1
        fn_mask = (df['any_climate_link'] == 0) & (df['true_any_climate_link'] == 1)
        fn_df = df[fn_mask]

        print(f"\n{'─' * 80}")
        print(f"  FALSE NEGATIVES: any_climate_link  —  {len(fn_df)} projects")
        print(f"  (predicted climate link = 0, true climate link = 1)")
        print(f"{'─' * 80}")

        if len(fn_df) > 0:
            for idx, row in fn_df.iterrows():
                _print_project_details(row, idx, df, dim_config, true_prefix, pred_prefix, text_col)
        else:
            print(f"\n  No false negatives found!")

    print("\n" + "=" * 80)


# ---------------------------------------------------------------------------
# Main coordinator
# ---------------------------------------------------------------------------

def evaluate_performance():
    """
    Coordinator function that evaluates all classification dimensions.
    """
    logger.info(f"Starting evaluation: {REHYDRATED_EVAL_FILE}")

    if not os.path.exists(REHYDRATED_EVAL_FILE):
        logger.error(f"Evaluation file not found: {REHYDRATED_EVAL_FILE}")
        sys.exit(1)

    try:
        # 1. Load the data
        df = pipeline_utils.read_data(REHYDRATED_EVAL_FILE)
        logger.info(f"Loaded {len(df)} rows for evaluation")

        # 1a. Fill NaN values in prediction columns (→ 0) and debug string
        #     columns (→ "").  True/annotation columns are intentionally left
        #     with their NaN values so that n_annotated counts stay accurate.
        for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
            if dim_config.type == 'prompt_chain':
                store_as = dim_config.parent.store_primary_as
                for child_name in dim_config.children:
                    if child_name in df.columns:
                        df[child_name] = df[child_name].fillna(0)
                if PROMPT_DEBUG:
                    cot_col = f"{store_as}_cot"
                    if cot_col in df.columns:
                        df[cot_col] = df[cot_col].fillna("")
                    sec_col = f"{store_as}_secondaries"
                    if sec_col in df.columns:
                        df[sec_col] = df[sec_col].fillna("")
                    for child_name in dim_config.children:
                        r_col = f"{child_name}_reasoning"
                        if r_col in df.columns:
                            df[r_col] = df[r_col].fillna("")

        # 2. Detect column prefixes
        all_cols = df.columns.tolist()
        if any(col.startswith('true_') for col in all_cols):
            true_prefix = 'true_'
            pred_prefix = 'pred_' if any(col.startswith('pred_') for col in all_cols) else ''
        elif any(col.startswith('ann_') for col in all_cols):
            true_prefix = 'ann_'
            pred_prefix = 'pred_' if any(col.startswith('pred_') for col in all_cols) else ''
        else:
            logger.warning("Could not detect ground truth column prefix. Assuming 'true_' for ground truth.")
            true_prefix = 'true_'
            pred_prefix = ''

        logger.info(f"Using column prefixes — ground truth: '{true_prefix}', predictions: '{pred_prefix}'")

        # 2b. Compute any_climate_link columns early so they are available as a
        #     plain binary column before evaluation begins.
        for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
            if dim_config.type == 'prompt_chain':
                df = add_any_climate_link_columns(df, dim_config, true_prefix)
                break  # only one prompt_chain dimension expected

        # 3. Evaluate each configured dimension
        results = {}

        for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
            logger.info(f"\nEvaluating dimension: {dim_name} (type: {dim_config.type})")

            if dim_config.type == 'label':
                results[dim_name] = evaluate_label_dimension(
                    df, dim_name, dim_config, true_prefix, pred_prefix
                )
            elif dim_config.type == 'prompt_chain':
                chain_results = evaluate_prompt_chain_dimension(
                    df, dim_name, dim_config, true_prefix, pred_prefix
                )
                chain_results['type'] = 'prompt_chain'
                results[dim_name] = chain_results
            else:
                logger.warning(f"Unknown dimension type '{dim_config.type}' for dimension '{dim_name}'")
                results[dim_name] = None

        # 3b. Evaluate any_climate_link as a standalone top-level binary dimension
        if 'true_any_climate_link' in df.columns and 'any_climate_link' in df.columns:
            results['any_climate_link'] = evaluate_binary_dimension(
                df, 'any_climate_link', 'true_any_climate_link', 'any_climate_link'
            )


        # 5. Print Prompt Debug Report (only in prompt_debug mode)
        if PROMPT_DEBUG:
            for dim_name, dim_config in CLASSIFICATION_DIMENSIONS.items():
                if dim_config.type == 'prompt_chain':
                    print_prompt_debug_report(
                        df, dim_name, dim_config,
                        true_prefix, pred_prefix,
                        PROMPT_DEBUG_SAMPLE_SIZE
                    )

        # 4. Print comprehensive report
        print_evaluation_report(results)

        logger.info("Evaluation complete!")

    except Exception as e:
        logger.error(f"Evaluation error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    logger.info("Running evaluation script directly")
    evaluate_performance()
