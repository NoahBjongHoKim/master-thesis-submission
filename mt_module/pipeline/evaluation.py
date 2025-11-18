import pandas as pd
from mt_module.pipeline import pipeline_utils
from sklearn.metrics import classification_report, confusion_matrix
import os
import sys

# --- Configuration ---
# This file name will be SET BY main.py
REHYDRATED_EVAL_FILE = "default_evaluation_rehydrated.parquet"

TRUE_LABEL_COL = "HandClassified"
PRED_LABEL_COL = "classification"

# Define all possible class labels
LABELS = []

def evaluate_performance():
    """
    Reads the final rehydrated evaluation file and calculates
    multi-class performance metrics.
    """
    print(f"Starting evaluation of: {REHYDRATED_EVAL_FILE}")

    if not os.path.exists(REHYDRATED_EVAL_FILE):
        print(f"Error: Evaluation file not found: {REHYDRATED_EVAL_FILE}")
        sys.exit(1)

    try:
        # 1. Load the data
        df = pipeline_utils.read_data(REHYDRATED_EVAL_FILE)
        print(f"Loaded {len(df)} rows for evaluation.")

        # 2. Clean up labels
        # Ensure no NaN values in truth or prediction columns
        # (Default to 'OTHER' if missing)
        df[TRUE_LABEL_COL] = df[TRUE_LABEL_COL].fillna('OTHER')
        df[PRED_LABEL_COL] = df[PRED_LABEL_COL].fillna('OTHER')

        # Strip whitespace just in case
        df[TRUE_LABEL_COL] = df[TRUE_LABEL_COL].str.strip().str.upper()
        df[PRED_LABEL_COL] = df[PRED_LABEL_COL].str.strip().str.upper()

        y_true = df[TRUE_LABEL_COL]
        y_pred = df[PRED_LABEL_COL]

        # 3. Handle unknown labels
        # Find all labels present in the data (in case of typos)
        present_labels = sorted(list(set(y_true) | set(y_pred)))

        # Check for labels in our data that we didn't define
        unknown_labels = [L for L in present_labels if L not in LABELS]
        if unknown_labels:
            print(f"\n--- WARNING ---")
            print(f"Found unexpected labels in data: {unknown_labels}")
            print(f"Metrics will include these, but check your hand-labels and system prompt.")
            all_labels = sorted(list(set(LABELS) | set(unknown_labels)))
        else:
            all_labels = LABELS

        print(f"\nEvaluating with labels: {all_labels}")

        # 4. Generate Classification Report
        print("\n--- Classification Report ---")
        report = classification_report(y_true, y_pred, labels=all_labels, zero_division=0)
        print(report)

        # 5. Generate Confusion Matrix
        print("\n--- Confusion Matrix ---")
        print("(Rows: True Label, Columns: Predicted Label)\n")

        cm = confusion_matrix(y_true, y_pred, labels=all_labels)
        # Display it nicely with pandas
        cm_df = pd.DataFrame(cm,
                             index=[f"True_{label}" for label in all_labels],
                             columns=[f"Pred_{label}" for label in all_labels])

        print(cm_df.to_string())  # .to_string() ensures it prints fully

    except Exception as e:
        print(f"\n--- ERROR during evaluation ---")
        print(f"An error occurred: {e}")
        sys.exit(1)


if __name__ == "__main__":
    # This allows running the script directly for testing
    # You would need to manually set REHYDRATED_EVAL_FILE
    print("Running evaluation script directly...")
    evaluate_performance()

