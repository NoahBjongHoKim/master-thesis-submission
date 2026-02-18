import pandas as pd
from mt_module.pipeline import pipeline_utils
from sklearn.metrics import classification_report, confusion_matrix, hamming_loss, roc_auc_score
import numpy as np
import os
import sys
from loguru import logger

# --- Configuration ---
# This file name will be SET BY pipeline_coordinator.py
REHYDRATED_EVAL_FILE = ""

# Classification dimensions (includes all dimension configs)
CLASSIFICATION_DIMENSIONS = {}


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

    # Clean up labels
    y_true = df[true_col].fillna(dim_config.categories[0] if dim_config.categories else 'UNKNOWN')
    y_pred = df[pred_col].fillna(dim_config.categories[0] if dim_config.categories else 'UNKNOWN')

    # Strip and uppercase
    y_true = y_true.astype(str).str.strip().str.upper()
    y_pred = y_pred.astype(str).str.strip().str.upper()

    # Get all labels
    all_labels = sorted(list(set(y_true) | set(y_pred)))

    # Generate metrics
    report = classification_report(y_true, y_pred, labels=all_labels, zero_division=0, output_dict=True)
    cm = confusion_matrix(y_true, y_pred, labels=all_labels)

    return {
        'type': 'label',
        'report': report,
        'confusion_matrix': cm,
        'labels': all_labels,
        'y_true': y_true,
        'y_pred': y_pred
    }


def evaluate_prompt_chain_dimension(df, dim_name, dim_config, true_col_prefix, pred_col_prefix):
    """
    Evaluate a prompt_chain dimension.  The primary label is evaluated as a
    single-label classification; each child column is evaluated as an
    independent binary classifier.

    Returns:
        Dictionary with 'primary' and per-child evaluation results.
    """
    logger.info(f"Evaluating prompt_chain dimension: {dim_name}")

    results = {}

    # --- primary label (single-label) ---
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

    # --- per-child binary columns ---
    child_true_vectors = []
    child_pred_vectors = []

    for child_name in dim_config.children:
        true_col = f"{true_col_prefix}{child_name}"
        pred_col = f"{pred_col_prefix}{child_name}"
        if true_col not in df.columns or pred_col not in df.columns:
            logger.warning(f"Missing child columns for '{dim_name}.{child_name}': {true_col}, {pred_col}")
            continue

        y_true = df[true_col].fillna(0).astype(int)
        y_pred = df[pred_col].fillna(0).astype(int)
        all_labels = sorted(set(y_true) | set(y_pred))
        report = classification_report(y_true, y_pred, labels=all_labels, zero_division=0, output_dict=True)
        cm = confusion_matrix(y_true, y_pred, labels=all_labels)

        # AUC-ROC (only meaningful when both classes are present in ground truth)
        try:
            auc = roc_auc_score(y_true, y_pred) if y_true.nunique() > 1 else None
        except Exception:
            auc = None

        results[child_name] = {
            'type': 'binary',
            'report': report,
            'confusion_matrix': cm,
            'labels': all_labels,
            'auc_roc': auc,
        }

        child_true_vectors.append(y_true.values)
        child_pred_vectors.append(y_pred.values)

    # --- multilabel Hamming loss across all children ---
    if len(child_true_vectors) > 1:
        Y_true = np.column_stack(child_true_vectors)
        Y_pred = np.column_stack(child_pred_vectors)
        results['_hamming_loss'] = float(hamming_loss(Y_true, Y_pred))
    else:
        results['_hamming_loss'] = None

    return results


def print_evaluation_report(results):
    """
    Print a comprehensive evaluation report for all dimensions.

    Args:
        results: Dictionary mapping dimension names to their evaluation results
    """
    print("\n" + "="*80)
    print("EVALUATION REPORT")
    print("="*80)

    for dim_name, metrics in results.items():
        if metrics is None:
            continue

        print(f"\n{'─'*80}")

        if metrics.get('type') == 'label':
            # Plain single-label dimension
            print(f"DIMENSION: {dim_name} (LABEL)")
            print(f"{'─'*80}")
            print("\n--- Classification Report ---")
            report_df = pd.DataFrame(metrics['report']).transpose()
            print(report_df.to_string())
            print("\n--- Confusion Matrix ---")
            cm_df = pd.DataFrame(
                metrics['confusion_matrix'],
                index=[f"True_{label}" for label in metrics['labels']],
                columns=[f"Pred_{label}" for label in metrics['labels']]
            )
            print(cm_df.to_string())

        elif metrics.get('type') == 'prompt_chain':
            # prompt_chain: metrics is a dict of sub-results keyed by 'primary' and child names
            print(f"DIMENSION: {dim_name} (PROMPT_CHAIN)")
            print(f"{'─'*80}")

            # Print Hamming loss if available
            hl = metrics.get('_hamming_loss')
            if hl is not None:
                print(f"\n  Hamming Loss (all children): {hl:.4f}")

            for sub_name, sub_metrics in metrics.items():
                if sub_name in ('type', '_hamming_loss') or sub_metrics is None:
                    continue
                label = f"primary ({sub_metrics.get('column', sub_name)})" if sub_name == 'primary' else sub_name
                print(f"\n  --- {label} ({sub_metrics['type'].upper()}) ---")
                report_df = pd.DataFrame(sub_metrics['report']).transpose()
                print(report_df.to_string())
                if sub_metrics.get('auc_roc') is not None:
                    print(f"  AUC-ROC: {sub_metrics['auc_roc']:.3f}")
                print(f"\n  --- Confusion Matrix: {label} ---")
                cm_df = pd.DataFrame(
                    sub_metrics['confusion_matrix'],
                    index=[f"True_{l}" for l in sub_metrics['labels']],
                    columns=[f"Pred_{l}" for l in sub_metrics['labels']]
                )
                print(cm_df.to_string())

    print("\n" + "="*80)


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

        # 2. Detect column prefixes
        # Assume ground truth columns have "true_" or "gt_" prefix
        # and predicted columns have "pred_" or no special prefix

        # Simple heuristic: look for columns with common prefixes
        all_cols = df.columns.tolist()

        # Try to detect prefixes
        if any(col.startswith('true_') for col in all_cols):
            true_prefix = 'true_'
            pred_prefix = 'pred_' if any(col.startswith('pred_') for col in all_cols) else ''
        elif any(col.startswith('gt_') for col in all_cols):
            true_prefix = 'gt_'
            pred_prefix = 'pred_' if any(col.startswith('pred_') for col in all_cols) else ''
        else:
            # Assume no prefix for predictions, need to specify ground truth prefix
            logger.warning("Could not detect ground truth column prefix. Assuming 'true_' for ground truth.")
            true_prefix = 'true_'
            pred_prefix = ''

        logger.info(f"Using column prefixes - Ground truth: '{true_prefix}', Predictions: '{pred_prefix}'")

        # 3. Evaluate each dimension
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
                chain_results['type'] = 'prompt_chain'  # tag for the printer
                results[dim_name] = chain_results
            else:
                logger.warning(f"Unknown dimension type '{dim_config.type}' for dimension '{dim_name}'")
                results[dim_name] = None

        # 4. Print comprehensive report
        print_evaluation_report(results)

        logger.info("Evaluation complete!")

    except Exception as e:
        logger.error(f"Evaluation error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    # This allows running the script directly for testing
    # You would need to manually set REHYDRATED_EVAL_FILE and CLASSIFICATION_DIMENSIONS
    logger.info("Running evaluation script directly")
    evaluate_performance()